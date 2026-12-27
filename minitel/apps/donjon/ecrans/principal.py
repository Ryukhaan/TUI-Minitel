"""Le menu, ouvert par M : une fenêtre par-dessus l'écran d'où l'on vient."""
from minitel.tui.keyboard import Key

from ..contenu.textes import texte
from ..regles.echange import Option
from .dessin import fenetre
from .fenetre import EcranFenetre
from .menu import Menu

X, Y, LARGEUR = 1, 3, 22


class EcranMenu(EcranFenetre):

    def __init__(self, jeu, choix):
        """`choix` : (nom dans [menu], action) ; la fenêtre se ferme avant l'action."""
        super().__init__(jeu)
        self._actions = [action for _, action in choix]
        options = [Option(' ' + texte(f'menu.{nom}'), espace=i > 0) for i, (nom, _) in enumerate(choix)]
        self.menu = Menu(X + 2, Y + 2, LARGEUR - 4, options, self._valider)
        self.menu.active = True
        self._cadre = fenetre(X, Y, LARGEUR, 2 * len(choix) + 3)

    def _valider(self, numero):
        self.jeu.fermer()
        self._actions[numero]()

    def touche(self, touche):
        if touche in (Key.RETOUR, 'm'):
            self.jeu.fermer()
            return True
        return self.menu.touche(touche)

    def devant(self):
        return self._cadre + self.menu.render()
