"""Tout ce qui s'est passé et tout ce qui s'est dit, page par page."""
import textwrap

from minitel.tui.core import Color, GraphicState
from minitel.tui.keyboard import Key
from minitel.tui.window.ops import draw_text

from ..contenu.textes import texte
from .fenetre import EcranPage

LARGEUR = 38
LIGNES = 15                  # la dernière rangée rappelle les touches
PRECEDENTE = ('z', Key.UP)
SUIVANTE = ('s', Key.DOWN, Key.SUITE)


class EcranJournal(EcranPage):

    titre = texte('ecran.journal')

    def __init__(self, jeu):
        super().__init__(jeu)
        self.lignes = []
        for phrase, parole in self.partie.chronique:
            for ligne in textwrap.wrap(phrase, LARGEUR, subsequent_indent='  '):
                self.lignes.append((ligne, parole))
        self.pages = max(1, -(-len(self.lignes) // LIGNES))
        self.numero = self.pages       # le plus récent d'abord

    @property
    def dessous(self):
        return texte('ecran.page', numero=self.numero, total=self.pages)

    def touche(self, touche):
        if touche in (Key.RETOUR, Key.ENTER):
            self.jeu.fermer()
            return True
        avant = self.numero
        if touche in PRECEDENTE:
            self.numero = max(1, self.numero - 1)
        elif touche in SUIVANTE:
            self.numero = min(self.pages, self.numero + 1)
        return self.numero != avant

    def corps(self):
        mixels = []
        # La dernière page est pleine : c'est la première qui peut être courte
        fin = len(self.lignes) - (self.pages - self.numero) * LIGNES
        for y, (ligne, parole) in enumerate(self.lignes[max(0, fin - LIGNES):fin], 2):
            mixels += draw_text(2, y, ligne, GraphicState(
                fg=Color.WHITE if parole else Color.GRAY_4))
        x = 2
        for touche, action in (('Z', texte('journal.avant')), ('S', texte('journal.apres')),
                               ('RETOUR', texte('journal.revenir'))):
            mixels += draw_text(x, LIGNES + 2, touche, GraphicState(invert=True))
            mixels += draw_text(x + len(touche) + 1, LIGNES + 2, action)
            x += len(touche) + len(action) + 3
        return mixels
