"""Quelqu'un devant le héros : son dessin arrive d'abord, rangée par rangée.

Le dialogue (face.py) et le combat (combat.py) ajoutent ensuite ce qui leur est propre.
"""
from minitel.tui.mosaique import dessiner

from .base import Ecran
from .coins import Coins
from .dessin import image, page

LARGEUR = 40
RANGEES_FACE = range(5, 19)     # celles du dessin
DESCENTE = 3                    # les repères des monstres comptent depuis la rangée 2


class EcranPortrait(Ecran):

    colonnes = range(1, LARGEUR + 1)     # ce qui revient au dessin et à ce qui l'accompagne
    centre = False       # au milieu de l'écran, plutôt qu'à gauche

    def __init__(self, jeu):
        super().__init__(jeu)
        self._coins = Coins(self.partie)
        self._autre = self.partie.echange.autre
        largeur = len(self._points()[0]) // 2
        self._decalage = (LARGEUR - largeur) // 2 if self.centre else 0
        self._dessiner()
        self._limite = LARGEUR if self.centre else largeur
        self._parle = self._complet = False
        self._remplir()

    def _points(self):
        return image(self._autre.modele.dessin)

    def _dessiner(self):
        self._dessin = dessiner(self._points(), 1 + self._decalage, RANGEES_FACE[0])

    def _remplir(self):
        cases = page(*self._dessin)
        self.rangees = [[cases[x, y] for x in self.colonnes] for y in RANGEES_FACE]

    @property
    def outils(self):
        return self._parle and not self.rangees

    @property
    def nom(self):
        return self._autre.modele.nom.upper()

    def patienter(self):
        if not self.rangees:
            return []
        rangee = self.rangees.pop(0)
        return [m for m in rangee if m.x <= self._limite] if self._parle else rangee

    def avancer(self):
        if self._complet:
            return False
        self._parle = self._complet = True
        return True

    def touche(self, touche):
        if self._parle:
            return self.repondre(touche)
        self._parle = True            # passe au texte ; le dessin finit ensuite
        return True

    def repondre(self, touche) -> bool:
        """Une touche, une fois l'autre présenté."""
        return False

    def effacer(self):
        if self.rangees or not self._parle:
            self._remplir()

    def _centre(self) -> dict:
        """Le dessin et ce qui l'accompagne : place -> mixel, ou None s'il arrive encore."""
        if not self._parle:
            return {(x, y): None for x in self.colonnes for y in RANGEES_FACE}
        cases = page(*([] if self.rangees else self._dessin), *self.devant())
        return {(x, y): cases[x, y] if x > self._limite or not self.rangees else None
                for x in self.colonnes for y in RANGEES_FACE}

    def devant(self) -> list:
        """Ce qui s'ajoute au dessin."""
        return []
