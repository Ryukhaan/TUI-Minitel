"""Une zone : son plan, ses coffres et ce que le héros en a vu.

Chaque plan est un fichier de contenu/zones/, une lettre par case :

    #          mur (ou arbre)
    %          pierre, dans une zone d'arbres
    .  c g t   sol ; la lettre désigne le lieu
    +          porte
    :          chemin
    "          blé : on le traverse, on ne voit pas au travers
    ~ =        eau, et pont
    C          coffre
    ^ v < >    porte verrouillée, qui ne s'ouvre qu'en marchant dans ce sens
    k          porte qui demande un objet, une clé par exemple
    d m        escalier : on descend, ou l'on monte, sans changer de place
               une case blanche ne fait pas partie de la zone
    b B        brasero allumé, qui éclaire autour de lui, ou éteint
    @          départ du jeu
    P          personnage
    H          place d'un habitant qui viendra s'installer
"""
from ..contenu.monde import ECRAN_H, ECRAN_L, MONDE, ZONES
from ..contenu.personnages import PERSONNAGES
from .personnage import Personnage

MUR, PORTE, COFFRE, DEPART, PERSONNAGE = '#', '+', 'C', '@', 'P'
BRASERO, BRASERO_ETEINT = 'b', 'B'
SERRURE, PLACE = 'k', 'H'
PIERRE, CHEMIN, BLE, EAU, PONT = '%', ':', '"', '~', '='
DESCENTE, MONTEE = 'd', 'm'
ESCALIERS = {DESCENTE: -1, MONTEE: 1}
VERROUS = {'^': (0, -1), 'v': (0, 1), '<': (-1, 0), '>': (1, 0)}
# Un chemin, un pont ou du blé ne disent pas de quel lieu il s'agit
SOLS = {sol for zone in MONDE.values() for sol in zone.lieux} | {CHEMIN, BLE, PONT}
TRAVERSABLES = SOLS | {PORTE, *ESCALIERS}
OPAQUES = {MUR, PIERRE, PORTE, SERRURE, BLE, ' ', *VERROUS}
VOISINS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Zone:

    def __init__(self, nom):
        self.nom = nom
        self.type = MONDE[nom]
        texte = (ZONES / f'{nom}.txt').read_text(encoding='ascii')
        self.cases = [list(rangee) for rangee in texte.splitlines()]
        self.vues = set()     # cases déjà découvertes
        # Ce qu'on en sait avant d'y entrer
        self.connues = (self.toutes() if not self.type.sombre else
                        set(self.trouver(EAU)) if self.type.mer else set())
        self.coffres = dict(zip(self.trouver(COFFRE), self.type.coffres))
        self.serrures = dict(zip(self.trouver(SERRURE), self.type.cles))    # place : objet
        self.sol = {}         # (x, y) : tas posés là, des Counter d'objets et d'or
        self.personnages = []
        self.places = self.trouver(PLACE)       # où s'installer
        for x, y in self.places:
            self.changer(x, y, self.sol_voisin(x, y))
        for (x, y), cle in zip(self.trouver(PERSONNAGE), self.type.personnages):
            self.changer(x, y, self.sol_voisin(x, y))
            self.personnages.append(Personnage(PERSONNAGES[cle], x, y))

    @property
    def largeur(self):
        return len(self.cases[0])

    @property
    def hauteur(self):
        return len(self.cases)

    @property
    def dessinee(self) -> bool:
        """Faux tant qu'on n'y a mis aucun sol."""
        return any(case in SOLS for rangee in self.cases for case in rangee)

    def trouver(self, signe):
        return [(x, y) for y, rangee in enumerate(self.cases)
                for x, case in enumerate(rangee) if case == signe]

    def toutes(self) -> set:
        return {(x, y) for y, rangee in enumerate(self.cases)
                for x, case in enumerate(rangee) if case != ' '}

    def case(self, x, y):
        if 0 <= x < self.largeur and 0 <= y < self.hauteur:
            return self.cases[y][x]
        return ' '

    def occupant(self, x, y):
        """Le personnage qui se tient ici, héros excepté, ou None."""
        return next((p for p in self.personnages if (p.x, p.y) == (x, y)), None)

    def changer(self, x, y, case):
        self.cases[y][x] = case

    def sol_voisin(self, x, y):
        """Sol qui borde cette case, donc le lieu dont elle fait partie."""
        return next((case for i, j in VOISINS
                     if (case := self.case(x + i, y + j)) in SOLS), '.')

    def lieu_en(self, x, y):
        """Le lieu dont cette case fait partie."""
        lieux = self.type.lieux
        case = self.case(x, y)
        return lieux.get(case if case in lieux else self.sol_voisin(x, y), lieux['.'])

    def poser(self, x, y, tas):
        self.sol.setdefault((x, y), []).append(tas)

    def enlever(self, tas):
        """Fait disparaître ce tas, où qu'il soit."""
        self.sol = {place: restants for place, presents in self.sol.items()
                    if (restants := [autre for autre in presents if autre is not tas])}

    def ouvrir_coffre(self, x, y):
        """Retire le coffre et retourne son contenu : (objet, nombre)."""
        self.changer(x, y, self.sol_voisin(x, y))
        return self.coffres.pop((x, y))


def ailleurs(zones, zone, x, y, etage=0):
    """La même place du monde, dans une autre zone ou à un autre niveau : (zone, x, y).

    None si aucune zone ne s'y trouve.
    """
    colonne, rangee, niveau = zone.type.place
    for autre in zones:
        c, r, n = autre.type.place
        ici = x + (colonne - c) * ECRAN_L, y + (rangee - r) * ECRAN_H
        if n == niveau + etage and autre.case(*ici) != ' ':
            return autre, *ici
    return None
