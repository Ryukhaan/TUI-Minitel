"""Le héros en détail : caractéristiques et carnet."""
import textwrap

from minitel.tui.core import Color, GraphicState
from minitel.tui.keyboard import Key
from minitel.tui.mosaique import dessiner
from minitel.tui.window.ops import draw_text

from ..contenu.objets import OBJETS
from ..contenu.personnages import CARACTERISTIQUES
from ..contenu.textes import texte
from ..regles.personnage import LECONS_PAR_POINT
from .dessin import image, jauge
from .fenetre import EcranPage

GRIS = GraphicState(fg=Color.GRAY_4)


class EcranFiche(EcranPage):

    titre = texte('ecran.fiche')

    def __init__(self, jeu):
        super().__init__(jeu)
        self._portraits = image('portrait'), image('portrait_blesse')

    def touche(self, touche):
        if touche == Key.RETOUR:
            self.jeu.fermer()
            return True
        return False

    def corps(self):
        heros = self.partie.heros
        mixels = draw_text(2, 3, texte('fiche.titre'), GRIS)
        for y, nom in enumerate(CARACTERISTIQUES, 4):
            mixels += draw_text(2, y, texte(f'caracteristique.{nom}')) + draw_text(12, y, f'{heros.niveaux[nom]:2}')
            mixels += jauge(16, y, 7, heros.lecons[nom], LECONS_PAR_POINT, Color.GRAY_4)
        mixels += draw_text(2, 9, texte('fiche.vie', vie=heros.vie, vie_max=heros.vie_max,
                                          mana=heros.mana, mana_max=heros.mana_max))
        moins, plus = heros.attaque
        mixels += draw_text(2, 10, texte('fiche.degats', moins=moins, plus=plus))
        mixels += draw_text(2, 11, texte('fiche.defense', defense=heros.defense,
                                           flamme=texte(f'flamme.{heros.torche.flamme}')))
        mixels += dessiner(self._portraits[heros.blesse], 33, 9)
        objets = [OBJETS[nom].nom for nom in heros.importants()]
        notes = sorted(texte(f'note.{note}') for note in heros.carnet) + objets
        notes = textwrap.wrap(', '.join(notes) or texte('fiche.vide'), 22)[:2]
        mixels += draw_text(2, 13, texte('fiche.carnet'), GRIS)
        for y, ligne in enumerate(notes, 13):
            mixels += draw_text(10, y, ligne)
        mixels += draw_text(2, 15, 'RETOUR', GraphicState(invert=True))
        return mixels
