"""Outils de dessin communs aux écrans du jeu."""
from pathlib import Path

from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.mosaique import caractere

DESSINS = Path(__file__).parent / 'dessins'


def lire(nom):
    return (DESSINS / f'{nom}.txt').read_text(encoding='ascii').splitlines()


def image(nom):
    return [[int(c) for c in ligne] for ligne in lire(nom)]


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
