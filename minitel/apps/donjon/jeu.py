"""Donjon Vidéotex : la boucle du jeu.

Le jeu est une pile d'écrans devant une partie. Seul l'écran du dessus reçoit
les touches et s'affiche ; le fermer rend la main à celui du dessous. Le
premier est la carte, qui ne se ferme pas.
"""
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.scene.base import SceneBase
from minitel.tui.scene.manager import SceneManager

from .ecrans.aide import EcranAide
from .ecrans.arrivee import EcranArrivee
from .ecrans.bandeau import Bandeau
from .ecrans.carte import EcranCarte
from .regles.evenements import Arrivee
from .regles.partie import Partie


class Donjon(SceneBase):

    _partie = None   # conservée tant que MoDEM tourne

    def __init__(self):
        super().__init__()
        if Donjon._partie is None:
            Donjon._partie = Partie()
        self.partie = Donjon._partie
        self.bandeau = Bandeau(self.partie)
        self.ecrans = [EcranCarte(self)]
        self._suivre_evenements()

    def on_enter(self):
        pass

    def on_resume(self):
        pass

    def on_exit(self):
        pass

    # ------------------------------------------------------------------
    # Pile d'écrans
    # ------------------------------------------------------------------

    @property
    def ecran(self):
        return self.ecrans[-1]

    def ouvrir(self, ecran):
        self.ecrans.append(ecran)

    def fermer(self):
        self.ecrans.pop()

    def ouvrir_aide(self):
        self.ouvrir(EcranAide(self))

    def _suivre_evenements(self):
        for evenement in self.partie.prendre_evenements():
            if isinstance(evenement, Arrivee):
                self.ouvrir(EcranArrivee(self, evenement.lieu))
                # Une touche frappée en marchant ne doit pas passer l'image
                while KeyboardController.poll()[1] is not None:
                    pass

    # ------------------------------------------------------------------
    # Boucle
    # ------------------------------------------------------------------

    def update(self) -> bool:
        """Traite une touche. Retourne True s'il faut réafficher."""
        _, touche = KeyboardController.poll()
        if touche is None:
            if mixels := self.ecran.patienter():
                Graphics.update(mixels)
            return False
        if isinstance(touche, str):
            touche = touche.lower()
        if touche in (Key.SOMMAIRE, Key.CANCEL):
            SceneManager.return_to_caller()
            return True
        if touche == Key.REPETITION:
            Graphics.clear()
            Graphics.clear_buffer()
            self.ecran.effacer()
            return True
        change = self.ecran.touche(touche)
        self._suivre_evenements()
        return change

    def render(self):
        if SceneManager._scene != self:
            return
        if scene := self.ecran.scene():
            Graphics.update(scene)
        # Les messages d'abord : c'est ce que le joueur attend
        Graphics.update(self.bandeau.journal())
        Graphics.update(self.bandeau.cadre(self.ecran.droite))
