"""Dessine l'écran du Minitel virtuel dans une image PIL."""
from functools import lru_cache

import numpy as np
from PIL import Image

from .police import GLYPHES
from .terminal import Case, MinitelVirtuel

# Niveaux de gris du Minitel monochrome, indexés par couleur :
# noir, rouge, vert, jaune, bleu, magenta, cyan, blanc
GRIS = [round(255 * n / 100) for n in (0, 50, 70, 90, 40, 60, 80, 100)]
TAILLE = (640, 500)


@lru_cache(maxsize=None)
def _motif(code: int, jeu: str, disjoint: bool) -> np.ndarray:
    """Matrice 10x8 de booléens d'un caractère."""
    motif = np.zeros((10, 8), dtype=bool)
    if jeu != 'G1':
        octets = np.frombuffer(GLYPHES[code * 10:code * 10 + 10], dtype=np.uint8)
        return np.unpackbits(octets[:, None], axis=1).astype(bool)
    # Mosaïque : 2 x 3 pavés, hauts de 3, 4 et 3 pixels
    for bit, haut, bas, gauche in ((0, 0, 3, 0), (1, 0, 3, 4), (2, 3, 7, 0),
                                   (3, 3, 7, 4), (4, 7, 10, 0), (6, 7, 10, 4)):
        if code >> bit & 1:
            motif[haut:bas - disjoint, gauche + disjoint:gauche + 4] = True
    return motif


@lru_cache(maxsize=4096)
def _dessiner_case(case: Case, eteint: bool) -> np.ndarray:
    motif = _motif(case.code, case.jeu, case.jeu == 'G1' and case.souligne)
    if case.souligne and case.jeu != 'G1':
        motif = motif.copy()
        motif[9] = True
    if case.haut:
        motif = motif.repeat(2, axis=0)[case.partie_y * 10:case.partie_y * 10 + 10]
    if case.large:
        motif = motif.repeat(2, axis=1)[:, case.partie_x * 8:case.partie_x * 8 + 8]
    if case.masque or (case.clignote and eteint):
        motif = np.zeros_like(motif)
    if case.inverse:
        motif = ~motif
    return np.where(motif, GRIS[case.texte], GRIS[case.fond]).astype(np.uint8)


def dessiner(terminal: MinitelVirtuel, eteint: bool = False) -> Image.Image:
    """Image de l'écran. `eteint` : phase éteinte du clignotement."""
    lignes = [np.hstack([_dessiner_case(case, eteint) for case in rangee])
              for rangee in terminal.ecran]
    pixels = np.vstack(lignes)
    if terminal.curseur_visible and not eteint:
        y, x = terminal.y * 10, (terminal.x - 1) * 8
        pixels[y:y + 10, x:x + 8] = 255 - pixels[y:y + 10, x:x + 8]
    return Image.fromarray(pixels).resize(TAILLE, Image.Resampling.NEAREST)
