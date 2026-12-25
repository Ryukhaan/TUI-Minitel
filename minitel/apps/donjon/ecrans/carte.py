"""L'exploration : la carte vue du dessus."""
from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.keyboard import Key

from ..regles.zone import COFFRE, MUR, PORTE, SOLS, VERROUS
from .base import RANGEES_SCENE, Ecran
from .dessin import mosaique

DIRECTIONS = {'z': (0, -1), 's': (0, 1), 'q': (-1, 0), 'd': (1, 0),
              Key.UP: (0, -1), Key.DOWN: (0, 1), Key.LEFT: (-1, 0), Key.RIGHT: (1, 0)}
VUE_L, VUE_H = 40, 14    # partie visible de la carte, en cases
MARGE = 2
HORS_CARTE = -100        # force le recentrage de la vue

MOTIF_COFFRE, MOTIF_PORTE, MOTIF_ARBRE = 0b111100, 0b110011, 0b011110


def cadrer(debut, position, taille, total):
    """Début de la vue, recentrée quand la position approche d'un bord."""
    if total <= taille:
        return -((taille - total) // 2)
    if MARGE <= position - debut < taille - MARGE:
        return debut
    return max(0, min(total - taille, position - taille // 2))


class EcranCarte(Ecran):

    def __init__(self, jeu):
        super().__init__(jeu)
        self.vue_x = self.vue_y = HORS_CARTE
        self._zone_affichee = None

    def touche(self, touche):
        if touche == Key.GUIDE:
            self.jeu.ouvrir_aide()
            return True
        if touche in DIRECTIONS:
            return self.partie.deplacer(*DIRECTIONS[touche])
        return self.partie.utiliser(touche)

    def scene(self):
        heros, zone = self.partie.heros, self.partie.zone
        if zone is not self._zone_affichee:
            self._zone_affichee = zone
            self.vue_x = self.vue_y = HORS_CARTE
        self.vue_x = cadrer(self.vue_x, heros.x, VUE_L, zone.largeur)
        self.vue_y = cadrer(self.vue_y, heros.y, VUE_H, zone.hauteur)
        return [self._case(1 + i, RANGEES_SCENE[0] + j, self.vue_x + i, self.vue_y + j)
                for j in range(VUE_H) for i in range(VUE_L)]

    def _case(self, colonne, rangee, x, y) -> Mixel:
        """Une case de la carte : claire si elle est éclairée, foncée si elle
        a seulement été vue, vide sinon."""
        partie, zone = self.partie, self.partie.zone
        if (x, y) == (partie.heros.x, partie.heros.y):
            return Mixel(colonne, rangee, '@')
        if (x, y) not in zone.vues:
            return Mixel(colonne, rangee)
        clair = (x, y) in partie.eclairees
        case = zone.case(x, y)
        if case == MUR:
            if zone.type.arbres:
                return mosaique(colonne, rangee, MOTIF_ARBRE,
                                Color.GRAY_3 if clair else Color.GRAY_1)
            return mosaique(colonne, rangee, 0, Color.WHITE,
                            Color.GRAY_4 if clair else Color.GRAY_1)
        if case in SOLS:
            return Mixel(colonne, rangee)
        if case == COFFRE:
            return mosaique(colonne, rangee, MOTIF_COFFRE,
                            Color.GRAY_6 if clair else Color.GRAY_2)
        if case == PORTE or case in VERROUS:
            return mosaique(colonne, rangee, MOTIF_PORTE,
                            Color.WHITE if clair else Color.GRAY_2)
        # Passage vers une autre zone
        return Mixel(colonne, rangee, '>', GraphicState(
            fg=Color.WHITE if clair else Color.GRAY_4))
