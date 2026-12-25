"""Les commandes et la légende de la carte."""
from minitel.tui.core import Color, GraphicState
from minitel.tui.keyboard import Key
from minitel.tui.window.ops import draw_text

from ..regles.objets import OBJETS
from .base import RANGEES_SCENE, Ecran
from .carte import MOTIF_COFFRE, MOTIF_PORTE
from .dessin import mosaique, page

LEGENDE = ((11, MOTIF_COFFRE, 'coffre'), (12, MOTIF_PORTE, 'porte'))


class EcranAide(Ecran):

    def touche(self, touche):
        if touche in (Key.RETOUR, Key.GUIDE, Key.ENTER):
            self.jeu.fermer()
            return True
        return False

    def _commandes(self):
        yield 2, 'ZQSD', 'marcher'
        raccourcis = [(t, nom) for t, nom in self.partie.heros.raccourcis.items() if nom]
        for y, (touche, nom) in enumerate(raccourcis, 3):
            yield y, touche.upper(), OBJETS[nom].verbe
        # La suite descend si tous les emplacements sont pris
        y = max(8, 3 + len(raccourcis))
        yield y, 'REPETITION', 'redessiner'
        yield y + 1, 'SOMMAIRE', 'quitter'
        yield 15, 'RETOUR', 'revenir au jeu'

    def scene(self):
        mixels = []
        for y, touche, action in self._commandes():
            mixels += draw_text(2, y, touche, GraphicState(invert=True))
            mixels += draw_text(3 + len(touche), y, action)
        for y, motif, nom in LEGENDE:
            mixels += [mosaique(2, y, motif, Color.WHITE)] + draw_text(4, y, nom)
        mixels += draw_text(2, 13, '> vers une autre zone')
        return [m for (_, y), m in page(*mixels).items() if y in RANGEES_SCENE]
