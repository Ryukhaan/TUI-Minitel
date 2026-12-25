"""L'image du lieu où l'on arrive. Une touche la remplace par la carte."""
from minitel.tui.mosaique import dessiner

from .base import RANGEES_SCENE, Ecran
from .dessin import eclairer, image, page

COLONNE_IMAGE = 8     # l'image, large de 26 cases, est centrée


class EcranArrivee(Ecran):

    droite = 'une touche >'

    def __init__(self, jeu, lieu):
        super().__init__(jeu)
        self.lieu = lieu
        self.effacer()

    def effacer(self):
        points = eclairer(image(self.lieu.image), self.partie.lumiere, self.lieu.sources)
        cases = page(*dessiner(points, COLONNE_IMAGE, RANGEES_SCENE[0]))
        self.rangees = [[cases[x, y] for x in range(1, 41)] for y in RANGEES_SCENE]

    def patienter(self):
        # Rangée par rangée, pour qu'une touche puisse interrompre l'image
        return self.rangees.pop(0) if self.rangees else []

    def touche(self, touche):
        self.jeu.fermer()
        return True
