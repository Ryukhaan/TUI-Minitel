"""Les commandes et la légende de la carte ; pendant un combat, celles du combat."""
from minitel.tui.core import Color, GraphicState
from minitel.tui.keyboard import Key
from minitel.tui.window.ops import draw_text

from ..contenu.fiches import Employable
from ..contenu.objets import OBJETS
from ..contenu.textes import texte
from ..regles.combat import Combat
from ..regles.heros import MAINS_NUES
from .carte import MOTIF_BRASERO, MOTIF_COFFRE, MOTIF_PORTE
from .dessin import mosaique
from .fenetre import EcranPage

COLONNE_DROITE = 26
LEGENDE = ((11, MOTIF_COFFRE, texte('aide.coffre')), (12, MOTIF_PORTE, texte('aide.porte')))


class EcranAide(EcranPage):

    def touche(self, touche):
        if touche in (Key.RETOUR, Key.GUIDE, Key.ENTER):
            self.jeu.fermer()
            return True
        return False

    def _commandes(self):
        yield 2, 'ZQSD', texte('aide.marcher')
        raccourcis = [(t, OBJETS[nom]) for t, nom in self.partie.heros.touches.items()
                      if nom and isinstance(OBJETS[nom], Employable)]
        for y, (touche, fiche) in enumerate(raccourcis, 3):
            yield y, touche.upper(), fiche.verbe
        # La suite descend si tous les emplacements sont pris
        y = max(8, 3 + len(raccourcis))
        yield y, 'REPETITION', texte('aide.redessiner')
        yield y + 1, 'SOMMAIRE', texte('aide.quitter')
        yield 15, 'RETOUR', texte('aide.revenir')

    def _combat(self):
        """Une ligne par touche ; les raccourcis remplis seulement."""
        yield 'ZQSD', texte('aide.viser')
        yield 'SUITE', texte('aide.viser_suivante')
        arme = (self.partie.heros.arme() or MAINS_NUES).competence
        yield 'E', self._decrire(arme) if arme else texte('aide.frapper')
        for touche, nom in self.partie.heros.touches.items():
            fiche = OBJETS.get(nom)
            if isinstance(fiche, Employable):
                yield touche.upper(), fiche.verbe
            elif fiche and touche != 'e' and (fiche.competence or fiche.frappe):
                yield touche.upper(), (self._decrire(fiche.competence) if fiche.competence
                                       else texte('aide.frapper'))
        yield 'P', texte('aide.parler')
        yield 'RETOUR', texte('aide.reculer')
        yield 'M', texte('aide.menu')

    @staticmethod
    def _decrire(competence) -> str:
        if not competence.effet:
            return competence.nom
        return texte('equipement.competence', nom=competence.nom, effet=competence.effet)

    def _corps_combat(self):
        mixels = []
        for y, (touche, action) in enumerate(self._combat(), 2):
            mixels += draw_text(2, y, touche, GraphicState(invert=True))
            mixels += draw_text(9, y, action)
        for y, signe, sens in ((14, '<', texte('aide.cible')), (15, '!', texte('aide.alerte'))):
            mixels += draw_text(2, y, signe, GraphicState(invert=True)) + draw_text(9, y, sens)
        return mixels

    def corps(self):
        if isinstance(self.partie.echange, Combat):
            return self._corps_combat()
        mixels = []
        for y, touche, action in self._commandes():
            mixels += draw_text(2, y, touche, GraphicState(invert=True))
            mixels += draw_text(3 + len(touche), y, action)
        for y, motif, nom in LEGENDE:
            mixels += [mosaique(2, y, motif, Color.WHITE)] + draw_text(4, y, nom)
        mixels += [mosaique(14, 11, MOTIF_BRASERO, Color.WHITE, Color.GRAY_2)]
        mixels += draw_text(16, 11, texte('aide.brasero'))
        mixels += draw_text(2, 13, texte('aide.passage'))
        for y, touche, action in ((2, 'E', texte('aide.agir')), (3, 'M', texte('aide.menu'))):
            mixels += draw_text(COLONNE_DROITE, y, touche, GraphicState(invert=True))
            mixels += draw_text(COLONNE_DROITE + 2, y, action)
        mixels += draw_text(COLONNE_DROITE, 5, texte('aide.dans_equipement'), GraphicState(fg=Color.GRAY_4))
        for y, touche, action in ((6, 'E', texte('aide.porter')), (7, 'T', texte('aide.a')),
                                  (8, 'P', texte('aide.poser')), (9, 'H', texte('aide.decrire'))):
            mixels += draw_text(COLONNE_DROITE, y, touche, GraphicState(invert=True))
            mixels += draw_text(COLONNE_DROITE + len(touche) + 1, y, action)
        mixels += draw_text(COLONNE_DROITE + 4, 7, 'V', GraphicState(invert=True))
        mixels += draw_text(COLONNE_DROITE + 6, 7, texte('aide.placer'))
        for y, couleur, nom in ((11, Color.WHITE, texte('aide.voit')), (12, Color.GRAY_4, texte('aide.ignore'))):
            mixels += draw_text(COLONNE_DROITE, y, 'G', GraphicState(fg=couleur, invert=True))
            mixels += draw_text(COLONNE_DROITE + 2, y, nom)
        return mixels
