"""Outils de dessin communs aux écrans du jeu."""
from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.mosaique import caractere, dessiner

from ..contenu import DOSSIER

DESSINS = DOSSIER / 'dessins'


def lire(nom):
    return (DESSINS / f'{nom}.txt').read_text(encoding='ascii').splitlines()


def image(nom):
    return [[int(c) for c in ligne] for ligne in lire(nom)]


def briser(points, decoupe):
    """Le dessin sans cette partie ; inchangé si elle n'est pas découpée à sa taille."""
    if not (DESSINS / 'decoupes' / f'{decoupe}.txt').exists():
        return points
    rangees = lire(f'decoupes/{decoupe}')
    if [len(rangee) for rangee in rangees] != [len(rangee) for rangee in points]:
        return points
    return [[gris if dessous == '.' else int(dessous) for gris, dessous in zip(*paire)]
            for paire in zip(points, rangees)]


def mosaique(x, y, motif, couleur, fond=Color.BLACK):
    return Mixel(x, y, caractere(motif),
                 GraphicState(fg=couleur, bg=fond, semigraphic=True))


def jauge(x, y, longueur, valeur, maximum, couleur=Color.WHITE):
    """Barre de `longueur` cases, précise à la demi-case."""
    demis = round(valeur / maximum * longueur * 2)
    mixels = []
    for i in range(longueur):
        reste = max(0, min(2, demis - 2 * i))
        mixels.append(Mixel(x + i, y, caractere((48, 52, 60)[reste]), GraphicState(
            fg=couleur if reste else Color.GRAY_1, semigraphic=True)))
    return mixels


ANNEAU = ('###.',
          '#.#.',
          '###.')


def fenetre(x, y, largeur, hauteur):
    """Un cadre, vide à l'intérieur : un trait fin, un anneau à chaque angle."""
    l, h = 2 * largeur, 3 * hauteur
    points = [[0] * l for _ in range(h)]
    for j in range(h):
        for i in range(l):
            a, b = min(i, l - 1 - i), min(j, h - 1 - j)     # distances aux bords
            trait = ANNEAU[b][a] == '#' if a < 4 and b < 3 else a == 1 or b == 1
            points[j][i] = Color.WHITE.value * trait
    bords = [m for m in dessiner(points, x, y)
             if m.x in (x, x + 1, x + largeur - 2, x + largeur - 1) or m.y in (y, y + hauteur - 1)]
    return [Mixel(i, j) for j in range(y, y + hauteur) for i in range(x, x + largeur)] + bords


def filet(y):
    return [Mixel(x, y, caractere(48), GraphicState(fg=Color.GRAY_2, semigraphic=True))
            for x in range(1, 41)]


def page(*mixels):
    """Écran complet : les cases non dessinées sont vides."""
    cases = {(x, y): Mixel(x, y) for y in range(1, 25) for x in range(1, 41)
             if (x, y) != (40, 24)}   # cette case ferait défiler l'écran
    cases.update({(m.x, m.y): m for m in mixels})
    return cases
