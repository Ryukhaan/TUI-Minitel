"""Donjon Vidéotex : la boucle du jeu.

Le jeu est une pile d'écrans devant une partie. Seul l'écran du dessus reçoit
les touches et s'affiche ; le fermer rend la main à celui du dessous. Le
premier est la carte, qui ne se ferme pas. Avant elle vient l'écran de
lancement, seul, tant qu'aucune partie n'a commencé.
"""
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.scene.base import SceneBase
from minitel.tui.scene.manager import SceneManager

from .contenu.textes import texte
from .ecrans.aide import EcranAide
from .ecrans.carte import EcranCarte
from .ecrans.combat import EcranCombat
from .ecrans.equipement import EcranEquipement
from .ecrans.face import EcranFace
from .ecrans.fiche import EcranFiche
from .ecrans.journal import EcranJournal
from .ecrans.principal import EcranMenu
from .ecrans.titre import EcranTitre
from .regles import sauvegarde
from .regles.combat import Combat
from .regles.evenements import FaceAFace

# Écrans que le joueur ouvre par le menu, depuis la carte ou la vue de face
OUTILS = {'equipement': EcranEquipement, 'fiche': EcranFiche, 'journal': EcranJournal,
          'aide': EcranAide}


class Donjon(SceneBase):

    _partie = None   # gardée après avoir quitté, si l'enregistrement a échoué

    def __init__(self):
        super().__init__()
        self.partie = None
        self.ecrans = [EcranTitre(self, Donjon._partie or sauvegarde.reprendre())]

    def commencer(self, partie, nouvelle=False):
        """Quitte l'écran de lancement. Une nouvelle partie est enregistrée aussitôt."""
        Donjon._partie = None
        self.partie = partie
        self._etape = None if nouvelle else self._reperer()
        self.ecrans = [EcranCarte(self)]
        Graphics.clear()
        Graphics.clear_buffer()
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
        self.ecran.effacer()

    def _ouvrir_menu(self):
        choix = [(nom, lambda outil=outil: self.ouvrir(outil(self))) for nom, outil in OUTILS.items()]
        self.ouvrir(EcranMenu(self, [*choix, ('quitter', self._quitter)]))

    def _suivre_evenements(self):
        if not self.partie:
            return
        self._enregistrer_etape()
        for evenement in self.partie.prendre_evenements():
            if isinstance(evenement, FaceAFace):
                en_combat = isinstance(self.partie.echange, Combat)
                self.ouvrir((EcranCombat if en_combat else EcranFace)(self))
            # Une touche frappée en marchant ne doit pas agir sur cet écran
            while KeyboardController.poll()[1] is not None:
                pass

    # ------------------------------------------------------------------
    # Sauvegarde
    # ------------------------------------------------------------------

    def _reperer(self):
        """Ce qui change quand il faut enregistrer : la zone, ou le combat en cours."""
        echange = self.partie.echange
        return self.partie.zone, echange if isinstance(echange, Combat) else None

    def _enregistrer(self) -> bool:
        try:
            sauvegarde.enregistrer(self.partie)
            return True
        except OSError:
            self.partie.dire(texte('message.sauvegarde_impossible'))
            return False

    def _enregistrer_etape(self):
        if (etape := self._reperer()) != self._etape:
            self._etape = etape
            self._enregistrer()

    def _quitter(self):
        # En plein combat, le fichier garde l'instant où il a commencé
        if self.partie and not self._etape[1] and not self._enregistrer():
            Donjon._partie = self.partie
        SceneManager.return_to_caller()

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
            change = self.ecran.avancer()
            self._suivre_evenements()
            return change
        if isinstance(touche, str):
            touche = touche.lower()
        if touche == Key.CANCEL:      # Annulation, ou Échap : comme Retour
            touche = Key.RETOUR
        if touche == Key.SOMMAIRE:
            self._quitter()
            return True
        if touche == Key.REPETITION:
            Graphics.clear()
            Graphics.clear_buffer()
            self.ecran.effacer()
            return True
        if self.ecran.outils and touche == Key.GUIDE:
            self.ouvrir(EcranAide(self))
            return True
        if self.ecran.outils and touche == 'm':
            self._ouvrir_menu()
            return True
        change = self.ecran.touche(touche)
        self._suivre_evenements()
        return change

    def render(self):
        if SceneManager._scene != self:
            return
        if scene := self.ecran.scene():
            Graphics.update(scene)
