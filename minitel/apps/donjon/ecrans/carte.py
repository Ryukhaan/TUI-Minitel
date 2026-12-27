"""L'exploration : la carte vue du dessus, sur tout l'écran, sous les coins (coins.py).

La vue ne suit pas le héros : elle saute d'un cran quand il approche du haut ou du
bas, ou qu'il passe à l'écran d'à côté. La carte arrive alors depuis le héros, et une
touche n'attend pas la fin.
"""
from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.keyboard import Key
from minitel.tui.mosaique import caractere

from ..contenu.monde import ECRAN_H, ECRAN_L
from ..contenu.personnages import HUMAIN
from ..regles.zone import (BLE, BRASERO, BRASERO_ETEINT, CHEMIN, COFFRE, DESCENTE, EAU, MUR,
                           MONTEE, PIERRE, PONT, PORTE, SERRURE, SOLS, VERROUS)
from .base import Ecran
from .coins import Coins
from .dessin import mosaique

DIRECTIONS = {'z': (0, -1), 's': (0, 1), 'q': (-1, 0), 'd': (1, 0),
              Key.UP: (0, -1), Key.DOWN: (0, 1), Key.LEFT: (-1, 0), Key.RIGHT: (1, 0)}

MOTIF_COFFRE, MOTIF_PORTE, MOTIF_ARBRE = 0b111100, 0b110011, 0b011110
MOTIF_BRASERO = 0b001101
# motif, couleur éclairée, couleur une fois vu
TERRAINS = {CHEMIN: (0b000100, Color.GRAY_4, Color.GRAY_1),
            PONT: (0b110011, Color.GRAY_5, Color.GRAY_2),
            EAU: (0b011001, Color.GRAY_2, Color.GRAY_1),
            BLE: (0b111010, Color.GRAY_3, Color.GRAY_1)}
# Le tracé d'un chemin rejoint ses voisins ; à gauche, il touche déjà le bord
BRANCHES = {(0, -1): 0b000001, (0, 1): 0b010000, (1, 0): 0b001000}
SUITES = {CHEMIN, PONT, PORTE, MONTEE, DESCENTE}
LARGEUR, HAUTEUR = 40, 24
LIBRES = range(4, 20)       # rangées que les coins ne cachent jamais
CONFORT = range(5, 19)      # au-delà, la vue saute si une autre convient mieux
MILIEU = 11.5
PRES = 1                    # rangées envoyées d'abord, de chaque côté du héros


def cadrages(hauteur) -> list:
    """Où peut commencer la vue dans une zone de cette hauteur : une place par écran."""
    ecrans = hauteur // ECRAN_H
    if ecrans == 1:
        return [-4]                       # la zone entière, sans jamais sauter
    premier, dernier = 1 - LIBRES[0], hauteur - LIBRES[-1]
    return [round(premier + i * (dernier - premier) / (ecrans - 1)) for i in range(ecrans)]


class EcranCarte(Ecran):

    outils = True

    def __init__(self, jeu):
        super().__init__(jeu)
        self.vue = None              # zone, et case en haut à gauche de l'écran
        self.rangees = []            # celles qui restent à envoyer
        self._coins = Coins(self.partie)
        self._devant = {}

    def touche(self, touche):
        # Le message disparaît au premier geste qui change quelque chose
        ancien, self.partie.annonce = self.partie.annonce, ''
        if touche in DIRECTIONS:
            change = self.partie.deplacer(*DIRECTIONS[touche])
        elif touche == 'e':
            change = self.partie.agir()
        else:
            change = self.partie.utiliser(touche)
        if not change:
            self.partie.annonce = ancien
        return change

    # ------------------------------------------------------------------
    # La vue
    # ------------------------------------------------------------------

    def _cadrer(self):
        """Ne change la vue que si le héros en sort, ou s'approche trop du bord."""
        heros, zone = self.partie.heros, self.partie.zone
        gauche = heros.x - heros.x % ECRAN_L
        if self.vue and self.vue[:2] == (zone, gauche) and heros.y - self.vue[2] + 1 in CONFORT:
            return
        haut = min(cadrages(zone.hauteur), key=lambda haut: abs(heros.y - haut + 1 - MILIEU))
        if self.vue != (zone, gauche, haut):
            self.vue = zone, gauche, haut
            self.effacer()

    def effacer(self):
        """Tout est à renvoyer, en commençant près du héros."""
        if self.vue:
            ici = self.partie.heros.y - self.vue[2] + 1
            self.rangees = sorted(range(1, HAUTEUR + 1), key=lambda y: abs(y - ici))
            del self.rangees[:2 * PRES + 1]

    def patienter(self):
        return self._rangee(self.rangees.pop(0)) if self.rangees else []

    def scene(self):
        return self.sous(self._coins.carte())

    def sous(self, devant) -> list:
        """La carte sous ces cases, place -> mixel ; None pour une case à ne pas envoyer."""
        self._devant = devant
        self._cadrer()
        self._preparer()
        if self.rangees:             # même si le joueur ne s'arrête pas
            self.rangees.pop(0)
        attendues = set(self.rangees)
        return [m for m in devant.values() if m] + [
            m for y in range(1, HAUTEUR + 1) if y not in attendues for m in self._rangee(y)]

    def _preparer(self):
        """Ce qui sert à toutes les cases."""
        partie, zone = self.partie, self.partie.zone
        self._illuminees = set().union(*partie.feux[zone].values())
        self._presents = {(p.x, p.y): p for p in zone.personnages}

    def _rangee(self, y):
        _, gauche, haut = self.vue
        return [self._case(x, y, gauche + x - 1, haut + y - 1) for x in range(1, LARGEUR + 1)
                if (x, y) not in self._devant and (x, y) != (LARGEUR, HAUTEUR)]

    def _case(self, colonne, rangee, x, y) -> Mixel:
        """Une case de la carte : claire si elle est éclairée, foncée si elle
        a seulement été vue, vide sinon."""
        partie, zone = self.partie, self.partie.zone
        if (x, y) == (partie.heros.x, partie.heros.y):
            return Mixel(colonne, rangee, '@')
        if (x, y) not in zone.vues:
            return Mixel(colonne, rangee)
        clair = (x, y) in partie.eclairees
        autre = self._presents.get((x, y))
        if autre and (clair or not zone.type.sombre):
            # En négatif pour sauter aux yeux ; gris tant qu'il ignore le héros
            vif = autre.alerte or autre.modele.famille == HUMAIN
            clair |= (x, y) in self._illuminees
            return Mixel(colonne, rangee, autre.modele.lettre, GraphicState(
                fg=Color.GRAY_2 if not clair else Color.WHITE if vif else Color.GRAY_4, invert=True))
        if (x, y) in zone.sol:
            return Mixel(colonne, rangee, '$')
        case = zone.case(x, y)
        clair |= (x, y) in self._illuminees       # un brasero éclaire comme la torche
        if case in TERRAINS:
            motif, eclaire, vu = TERRAINS[case]
            if case == CHEMIN:
                motif |= sum(branche for (i, j), branche in BRANCHES.items()
                             if zone.case(x + i, y + j) in SUITES)
            return mosaique(colonne, rangee, motif, eclaire if clair else vu)
        if case in (MUR, PIERRE):
            if zone.type.arbres and case == MUR:
                return mosaique(colonne, rangee, MOTIF_ARBRE,
                                Color.GRAY_3 if clair else Color.GRAY_1)
            return mosaique(colonne, rangee, 0, Color.WHITE,
                            Color.GRAY_4 if clair else Color.GRAY_1)
        if case in SOLS:
            return Mixel(colonne, rangee)
        if case == BRASERO:           # la flamme sur son socle
            return mosaique(colonne, rangee, MOTIF_BRASERO, Color.WHITE, Color.GRAY_2)
        if case == BRASERO_ETEINT:
            # La même flamme, qui clignote : le Minitel s'en charge seul
            return Mixel(colonne, rangee, caractere(MOTIF_BRASERO), GraphicState(
                fg=Color.WHITE if clair else Color.GRAY_4,
                bg=Color.GRAY_2 if clair else Color.GRAY_1, semigraphic=True, blink=True))
        if case == COFFRE:
            return mosaique(colonne, rangee, MOTIF_COFFRE,
                            Color.GRAY_6 if clair else Color.GRAY_2)
        if case in (PORTE, SERRURE) or case in VERROUS:
            return mosaique(colonne, rangee, MOTIF_PORTE,
                            Color.WHITE if clair else Color.GRAY_2)
        # Un escalier
        return Mixel(colonne, rangee, '<' if case == MONTEE else '>', GraphicState(
            fg=Color.WHITE if clair else Color.GRAY_4))
