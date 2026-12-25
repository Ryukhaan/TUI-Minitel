"""Dessins en mosaïque : 2 x 3 points par case, deux gris au plus par case."""
from minitel.tui.core import Color, GraphicState, Mixel

LUMINANCES = (0, 40, 50, 60, 70, 80, 90, 100)


def caractere(motif: int) -> str:
    """Caractère des 6 points, bit 0 en haut à gauche, dans l'ordre de lecture."""
    return chr(0x20 | motif & 31 | (motif & 32) << 1)


def dessiner(points, x: int, y: int, contexte=None) -> list[Mixel]:
    """Convertit des rangées de gris (0 à 7) en Mixels placés en (x, y).

    Au-delà de deux gris dans une case, les moins fréquents sont ramenés au
    plus proche des deux autres.

    :param contexte: couple (dessin, fond) attendu. À donner quand une partie
        du dessin change souvent : une case ne dépend alors plus de ses
        voisines, et seules les cases modifiées sont renvoyées.
    """
    mixels = []
    for r in range(len(points) // 3):
        dessin, fond = contexte or (7, 0)
        for c in range(len(points[0]) // 2):
            case = [points[3 * r + i // 2][2 * c + i % 2] for i in range(6)]
            gris = sorted(set(case), key=lambda g: (-case.count(g), g))
            if len(gris) == 1:
                a, b, motif = gris[0], dessin, 0
            else:
                a, b = gris[:2]
                motif = sum(1 << i for i, g in enumerate(case)
                            if abs(LUMINANCES[g] - LUMINANCES[b])
                            < abs(LUMINANCES[g] - LUMINANCES[a]))
                # Inverser le motif s'il évite des changements de couleur
                if (b != fond) + (a != dessin) < (a != fond) + (b != dessin):
                    a, b, motif = b, a, 63 - motif
            mixels.append(Mixel(x + c, y + r, caractere(motif), GraphicState(
                fg=Color(b), bg=Color(a), semigraphic=True)))
            if contexte is None:
                dessin, fond = b, a
    return mixels
