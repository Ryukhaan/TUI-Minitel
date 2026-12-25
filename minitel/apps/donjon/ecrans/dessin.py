"""Outils de dessin communs aux écrans du jeu."""
from pathlib import Path

from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.mosaique import caractere

DESSINS = Path(__file__).parent.parent / 'contenu' / 'dessins'


def lire(nom):
    return (DESSINS / f'{nom}.txt').read_text(encoding='ascii').splitlines()


def image(nom):
    return [[int(c) for c in ligne] for ligne in lire(nom)]


def mosaique(x, y, motif, couleur, fond=Color.BLACK):
    return Mixel(x, y, caractere(motif),
                 GraphicState(fg=couleur, bg=fond, semigraphic=True))


def eclairer(points, niveau, sources=()):
    """Image d'un lieu selon la torche : 3 pour vive, 0 pour éteinte.

    La lumière vient du bas, au centre, et faiblit avec la distance. Les
    `sources` (x0, y0, x1, y1) éclairent par elles-mêmes et restent visibles.
    """
    if niveau == 3:
        return points
    portee = (0, 20, 34)[niveau]
    resultat = []
    for y, rangee in enumerate(points):
        ligne = []
        for x, gris in enumerate(rangee):
            # Un point est 1,25 fois plus large que haut
            distance = (((x - 26) * 1.25) ** 2 + (y - 40) ** 2) ** 0.5
            if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in sources):
                perte = (3, 2, 1)[niveau]
            elif niveau:
                perte = max(0, round((distance / portee - 0.45) * 5))
            else:
                perte = 4 + round(distance / 20)
            ligne.append(max(0, gris - perte))
        resultat.append(ligne)
    return resultat


def jauge(x, y, longueur, valeur, maximum, couleur=Color.WHITE):
    """Barre de `longueur` cases, précise à la demi-case."""
    demis = round(valeur / maximum * longueur * 2)
    mixels = []
    for i in range(longueur):
        reste = max(0, min(2, demis - 2 * i))
        mixels.append(Mixel(x + i, y, caractere((48, 52, 60)[reste]), GraphicState(
            fg=couleur if reste else Color.GRAY_1, semigraphic=True)))
    return mixels


def filet(y):
    return [Mixel(x, y, caractere(48), GraphicState(fg=Color.GRAY_2, semigraphic=True))
            for x in range(1, 41)]


def page(*mixels):
    """Écran complet : les cases non dessinées sont vides."""
    cases = {(x, y): Mixel(x, y) for y in range(1, 25) for x in range(1, 41)
             if (x, y) != (40, 24)}   # cette case ferait défiler l'écran
    cases.update({(m.x, m.y): m for m in mixels})
    return cases
