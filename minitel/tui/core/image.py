# -*- coding: utf-8 -*-
"""Conversion d'une image PIL en mosaïque Vidéotex.

L'écran compte 40 x 24 blocs de 2 x 3 pavés, et chaque bloc ne peut contenir
que deux gris parmi huit, irrégulièrement répartis (rien entre 0 et 40 %).

Pour chaque bloc, on essaie toutes les paires de gris et tous les motifs. On
garde ce qui minimise l'écart avec l'original, les deux images étant vues
floues, comme par l'œil à distance (« direct binary search »). Le mélange de
pavés clairs et foncés qui en résulte simule les gris manquants. Le nombre
d'octets à envoyer entre aussi dans le choix.
"""
import time

import numpy as np
from PIL import Image, ImageOps

from minitel.constantes import COULEURS_MINITEL, DC2, ESC, RS, SO

COLONNES, RANGEES = 40, 24
LARGEUR, HAUTEUR = 2 * COLONNES, 3 * RANGEES

# Gris affichés par le Minitel, du noir au blanc (0 à 1). Valeurs théoriques :
# à ajuster si les tons paraissent faux sur un écran donné.
NIVEAUX = (0, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1)
# Un pavé affiché est 1,25 fois plus large que haut
RAPPORT_PAVE = 1.25
# Importance donnée au nombre d'octets : 0 pour la meilleure qualité
ECONOMIE = 0.0015
FLOU_OEIL = 0.8
ITERATIONS = 6


# ----------------------------------------------------------------------
# Lumière et flou
# ----------------------------------------------------------------------

def _vers_lumiere(v):
    """Valeur de pixel (0 à 1) -> intensité lumineuse."""
    v = np.asarray(v, dtype=float)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def _vers_pixel(v):
    return np.where(v <= 0.0031308, v * 12.92,
                    1.055 * np.clip(v, 0, None) ** (1 / 2.4) - 0.055)


def _noyau(sigma):
    d = np.arange(-3, 4)
    noyau = np.outer(np.exp(-(d / sigma) ** 2 / 2),
                     np.exp(-(d * RAPPORT_PAVE / sigma) ** 2 / 2))
    return noyau / noyau.sum()


def _filtrer(a, noyau, mode='edge'):
    """Convolution par un noyau symétrique de taille impaire."""
    r = noyau.shape[0] // 2
    bord = np.pad(a, r, mode=mode)
    h, l = a.shape
    resultat = np.zeros_like(a)
    for (i, j), poids in np.ndenumerate(noyau):
        resultat += poids * bord[i:i + h, j:j + l]
    return resultat


# ----------------------------------------------------------------------
# Blocs possibles
# ----------------------------------------------------------------------

def _lister_blocs():
    """Tous les blocs possibles : (gris foncé, gris clair, motif).

    Les bits du motif, du poids faible au poids fort, suivent l'ordre de
    lecture des 6 pavés ; à 1, le pavé prend le gris clair.
    """
    n = len(NIVEAUX)
    blocs = [(a, a, 0) for a in range(n)]
    blocs += [(a, b, motif) for a in range(n) for b in range(a + 1, n)
              for motif in range(1, 63)]
    return blocs


_BLOCS = _lister_blocs()
_LUMIERES = _vers_lumiere(NIVEAUX)
# Lumière des 6 pavés de chaque bloc possible
_VALEURS = np.array([[_LUMIERES[b if motif >> bit & 1 else a] for bit in range(6)]
                     for a, b, motif in _BLOCS])
_PAIRES = sorted({(a, b) for a, b, _ in _BLOCS})
_PAIRE_DU_BLOC = np.array([_PAIRES.index((a, b)) for a, b, _ in _BLOCS])
# Octets de changement de couleur entre deux blocs voisins
_TRANSITIONS = np.array([[2 * len(set(apres) - set(avant)) for apres in _PAIRES]
                         for avant in _PAIRES], dtype=float)


# ----------------------------------------------------------------------
# Étapes de la conversion
# ----------------------------------------------------------------------

def _recadrer(image: Image.Image) -> Image.Image:
    """Coupe les bords pour obtenir une image 4:3, comme l'écran."""
    l, h = image.size
    if l * 3 > h * 4:
        l2 = max(1, h * 4 // 3)
        x = (l - l2) // 2
        return image.crop((x, 0, x + l2, h))
    # Sur une photo en hauteur, le sujet est plutôt en haut
    h2 = max(1, l * 3 // 4)
    y = (h - h2) // 4
    return image.crop((0, y, l, y + h2))


def _dimensions(l: int, h: int) -> tuple[int, int]:
    """Taille en pavés de l'image entière, sans la déformer.

    Arrondie à des blocs complets, pour que les bandes noires soient nettes
    et ne coûtent presque rien à envoyer.
    """
    rapport = (l / h) / (4 / 3)   # l'écran est au format 4:3
    colonnes = max(1, round(COLONNES * min(1, rapport)))
    rangees = max(1, round(RANGEES * min(1, 1 / rapport)))
    return colonnes * 2, rangees * 3


def _preparer(image: Image.Image, remplir: bool) -> np.ndarray:
    """Réduit l'image et renforce son contraste. Retourne la lumière."""
    image = ImageOps.exif_transpose(image)
    if 'A' in image.getbands() or 'transparency' in image.info:
        image = image.convert('RGBA')
        image = Image.alpha_composite(Image.new('RGBA', image.size, 'black'), image)
    image = image.convert('L')

    if remplir:
        image = _recadrer(image)
    largeur, hauteur = _dimensions(*image.size)

    lumiere = _vers_lumiere(np.asarray(image) / 255).astype(np.float32)
    reduite = Image.fromarray(lumiere).resize(
        (largeur, hauteur), Image.Resampling.LANCZOS)
    pixels = _vers_pixel(np.asarray(reduite, dtype=float).clip(0, 1))

    bas, haut = np.percentile(pixels, [1, 99])
    if haut - bas > 0.05:   # sinon image presque unie : rien à étaler
        pixels = ((pixels - bas) / (haut - bas)).clip(0, 1)
    nettete = pixels - _filtrer(pixels, _noyau(1.5))

    # Centre l'image sur l'écran, bandes noires autour
    ecran = np.zeros((HAUTEUR, LARGEUR))
    y = (HAUTEUR - hauteur) // 6 * 3
    x = (LARGEUR - largeur) // 4 * 2
    ecran[y:y + hauteur, x:x + largeur] = _vers_lumiere(
        (pixels + 0.5 * nettete).clip(0, 1))
    return ecran


def _choisir_blocs(cible, economie, duree_max) -> np.ndarray:
    """Indice dans _BLOCS du bloc retenu pour chaque case de l'écran."""
    limite = None if duree_max is None else time.monotonic() + duree_max

    # L'erreur perçue est ||flou * erreur||². La développer fait apparaître
    # l'autocorrélation du flou, ce qui permet de chiffrer un changement de
    # bloc sans refiltrer l'image.
    flou = _noyau(FLOU_OEIL)
    auto = np.zeros((13, 13))
    for (i, j), poids in np.ndenumerate(flou):
        auto[i:i + 7, j:j + 7] += poids * flou
    paves = [(y, x) for y in range(3) for x in range(2)]
    interne = np.array([[auto[6 + ya - yb, 6 + xa - xb] for yb, xb in paves]
                        for ya, xa in paves])

    # Départ : le bloc le plus proche, sans tenir compte des voisins
    par_bloc = cible.reshape(RANGEES, 3, COLONNES, 2).transpose(0, 2, 1, 3)
    par_bloc = par_bloc.reshape(RANGEES, COLONNES, 1, 6)
    choix = ((_VALEURS - par_bloc) ** 2).sum(axis=3).argmin(axis=2)
    rendu = _VALEURS[choix].reshape(RANGEES, COLONNES, 3, 2)
    rendu = rendu.transpose(0, 2, 1, 3).reshape(HAUTEUR, LARGEUR)
    erreur = _filtrer(np.pad(rendu - cible, 6), auto, mode='constant')

    # L'œil est plus sensible aux écarts dans les zones sombres
    poids = 1 / (_filtrer(cible, _noyau(2)) + 0.06) ** 1.3

    for _ in range(ITERATIONS):
        modifie = False
        for r in range(RANGEES):
            if limite is not None and time.monotonic() > limite:
                return choix
            for c in range(COLONNES):
                y, x = r * 3 + 6, c * 2 + 6
                actuel = choix[r, c]
                ecarts = _VALEURS - _VALEURS[actuel]
                cout = ((ecarts @ interne) * ecarts).sum(axis=1)
                cout += 2 * ecarts @ erreur[y:y + 3, x:x + 2].ravel()
                cout *= poids[r * 3 + 1, c * 2]
                if economie:
                    octets = np.zeros(len(_PAIRES))
                    if c > 0:
                        gauche = choix[r, c - 1]
                        octets += _TRANSITIONS[_PAIRE_DU_BLOC[gauche]]
                        cout[gauche] -= 0.9 * economie   # code de répétition
                    if c < COLONNES - 1:
                        droite = choix[r, c + 1]
                        octets += _TRANSITIONS[:, _PAIRE_DU_BLOC[droite]]
                        cout[droite] -= 0.9 * economie
                    cout += economie * octets[_PAIRE_DU_BLOC]

                meilleur = cout.argmin()
                if cout[meilleur] < cout[actuel] - 1e-12:
                    choix[r, c] = meilleur
                    modifie = True
                    for (dy, dx), ecart in zip(paves, ecarts[meilleur]):
                        if ecart:
                            erreur[y + dy - 6:y + dy + 7,
                                   x + dx - 6:x + dx + 7] += ecart * auto
        if not modifie:
            break
    return choix


def _encoder(choix) -> list[int]:
    """Séquence Vidéotex affichant les blocs, à partir du coin supérieur."""
    sequence = [RS]
    for rangee in choix:
        # Rien n'est supposé sur les couleurs en début de rangée
        sequence.append(SO)
        fond = texte = precedent = None
        repetitions = 0

        def vider():
            if repetitions == 1:
                sequence.append(precedent)
            elif repetitions:
                sequence.extend([DC2, 0x40 + repetitions])

        for indice in rangee:
            a, b, motif = _BLOCS[indice]
            couleurs = []
            if a == b:
                if a == fond:
                    motif = 0
                elif a == texte:
                    motif = 63
                else:
                    motif, fond = 0, a
                    couleurs = [ESC, 0x50 + COULEURS_MINITEL[a]]
            else:
                # Inverser le motif échange fond et texte : on garde le sens
                # qui change le moins de couleurs
                if (b != fond) + (a != texte) < (a != fond) + (b != texte):
                    a, b, motif = b, a, 63 - motif
                if a != fond:
                    fond = a
                    couleurs += [ESC, 0x50 + COULEURS_MINITEL[a]]
                if b != texte:
                    texte = b
                    couleurs += [ESC, 0x40 + COULEURS_MINITEL[b]]

            # Bits 0 à 4 et 6 pour les pavés, bit 5 toujours à 1
            caractere = 0x20 | motif & 31 | (motif & 32) << 1
            if caractere == precedent and not couleurs:
                repetitions += 1
            else:
                vider()
                repetitions = 0
                sequence += couleurs + [caractere]
                precedent = caractere
        vider()
    return sequence


def convertir_image(image: Image.Image, economie: float = ECONOMIE,
                    duree_max: float | None = None,
                    remplir: bool = False) -> list[int]:
    """Convertit une image en séquence Vidéotex occupant tout l'écran.

    :param economie: importance donnée au nombre d'octets ; 0 pour la
        meilleure qualité.
    :param duree_max: temps de recherche maximal en secondes. L'image obtenue
        est toujours complète, simplement moins fine.
    :param remplir: True pour remplir l'écran en coupant les bords, False
        pour voir l'image entière avec des bandes noires si nécessaire.
    """
    return _encoder(_choisir_blocs(_preparer(image, remplir),
                                   economie, duree_max))
