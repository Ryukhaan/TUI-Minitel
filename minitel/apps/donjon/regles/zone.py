"""Une zone : son plan, ses coffres et ce que le héros en a vu.

Chaque plan est un fichier de contenu/zones/, une lettre par case :

    #          mur (ou arbre)
    .  c g t e sol ; la lettre désigne le lieu
    +          porte
    C          coffre
    ^ v < >    porte verrouillée, qui ne s'ouvre qu'en marchant dans ce sens
    1 2        passage vers une autre zone
    @          départ du jeu
"""
from pathlib import Path

from ..contenu.monde import MONDE

PLANS = Path(__file__).parent.parent / 'contenu' / 'zones'

MUR, PORTE, COFFRE, DEPART = '#', '+', 'C', '@'
VERROUS = {'^': (0, -1), 'v': (0, 1), '<': (-1, 0), '>': (1, 0)}
SOLS = {sol for zone in MONDE.values() for sol in zone.lieux}
TRAVERSABLES = SOLS | {PORTE, '1', '2'}
OPAQUES = {MUR, PORTE, ' ', *VERROUS}
VOISINS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Zone:

    def __init__(self, nom):
        self.nom = nom
        self.type = MONDE[nom]
        texte = (PLANS / f'{nom}.txt').read_text(encoding='ascii')
        self.cases = [list(rangee) for rangee in texte.splitlines()]
        self.vues = set()     # cases déjà éclairées
        self.coffres = dict(zip(self.trouver(COFFRE), self.type.coffres))

    @property
    def largeur(self):
        return len(self.cases[0])

    @property
    def hauteur(self):
        return len(self.cases)

    def trouver(self, signe):
        return [(x, y) for y, rangee in enumerate(self.cases)
                for x, case in enumerate(rangee) if case == signe]

    def case(self, x, y):
        if 0 <= x < self.largeur and 0 <= y < self.hauteur:
            return self.cases[y][x]
        return ' '

    def changer(self, x, y, case):
        self.cases[y][x] = case

    def sol_voisin(self, x, y):
        """Sol qui borde cette case, donc le lieu dont elle fait partie."""
        return next(case for i, j in VOISINS
                    if (case := self.case(x + i, y + j)) in SOLS)

    def ouvrir_coffre(self, x, y):
        """Retire le coffre et retourne son contenu : (objet, nombre)."""
        self.changer(x, y, self.sol_voisin(x, y))
        return self.coffres.pop((x, y))
