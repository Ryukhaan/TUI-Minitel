"""L'écran de lancement : reprendre la partie enregistrée, ou en commencer une."""
from minitel.tui.keyboard import Key
from minitel.tui.mosaique import dessiner
from minitel.tui.window.ops import draw_text

from ..contenu.textes import texte
from ..regles.echange import Option
from ..regles.partie import Partie
from .base import Ecran
from .dessin import image, page
from .menu import GRIS, Menu

COLONNE, LARGEUR = 6, 30
RANGEE_QUESTION, RANGEE_MENU, RANGEE_ETAT = 18, 20, 24


class EcranTitre(Ecran):

    def __init__(self, jeu, enregistree=None):
        super().__init__(jeu)
        self.enregistree = enregistree
        self._decor = (dessiner(image('titre'), 5, 3) + dessiner(image('torche3'), 18, 11)
                       + draw_text(13, 9, texte('titre.sous_titre'), GRIS))
        self._accueillir()

    def _accueillir(self):
        self.confirme = False
        choix = [(Option(texte('titre.nouvelle'), espace=True), self._recommencer)]
        if self.enregistree:
            lieu = self.enregistree.lieu.nom
            choix.insert(0, (Option(texte('titre.continuer'), note=lieu), self._continuer))
        self._proposer(choix)

    def _proposer(self, choix):
        options, actions = zip(*choix)
        self.menu = Menu(COLONNE, RANGEE_MENU, LARGEUR, options, lambda i: actions[i]())

    def _continuer(self):
        self.jeu.commencer(self.enregistree)

    def _recommencer(self):
        if not self.enregistree:
            return self._effacer_tout()
        self.confirme = True
        self._proposer([(Option(texte('titre.garder')), self._accueillir),
                        (Option(texte('titre.effacer'), espace=True), self._effacer_tout)])

    def _effacer_tout(self):
        self.jeu.commencer(Partie(), nouvelle=True)

    def touche(self, touche):
        if touche == Key.RETOUR and self.confirme:
            self._accueillir()
            return True
        return self.menu.touche(touche)

    def scene(self):
        mixels = self._decor + self.menu.render()
        if self.confirme:
            mixels += draw_text(COLONNE, RANGEE_QUESTION, texte('titre.question'))
        elif self.enregistree:
            heros = self.enregistree.heros
            mixels += draw_text(COLONNE, RANGEE_ETAT, texte(
                'titre.etat', vie=heros.vie, vie_max=heros.vie_max, nombre=heros.or_), GRIS)
        return list(page(*mixels).values())
