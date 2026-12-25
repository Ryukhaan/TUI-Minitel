"""Ce qui entoure la scène et reste commun à tous les écrans.

     1      titre
    16      filet
    17-18   journal, entre la scène et le héros pour qu'on le voie changer
    19-24   héros : portrait, vie, mana, raccourcis et torche
"""
from minitel.tui.core import Color, GraphicState
from minitel.tui.mosaique import dessiner
from minitel.tui.window.ops import draw_text

from ..regles.objets import OBJETS
from .dessin import image, jauge, mosaique


class Bandeau:

    def __init__(self, partie):
        self.partie = partie
        self.icones = {nom: image(f'icone_{nom}') for nom in OBJETS}
        self.icones[None] = image('icone_vide')
        self.portraits = image('portrait'), image('portrait_blesse')
        self.torches = [image(f'torche{niveau}') for niveau in range(4)]

    def journal(self):
        """Les deux derniers messages, le plus récent en bas et en blanc."""
        ancien, dernier = self.partie.journal[-2:]
        return (draw_text(1, 17, f' {ancien}'.ljust(40), GraphicState(fg=Color.GRAY_3))
                + draw_text(1, 18, f'>{dernier}'.ljust(40)))

    def cadre(self, droite):
        """Tout sauf le journal."""
        return self._titre(droite) + self._filet() + self._heros()

    def _titre(self, droite):
        gauche = f' {self.partie.lieu.nom}'
        return draw_text(1, 1, gauche.ljust(39 - len(droite)) + droite + ' ',
                         GraphicState(invert=True))

    @staticmethod
    def _filet():
        return [mosaique(x, 16, 0b001100, Color.GRAY_2) for x in range(1, 41)]

    def _heros(self):
        heros = self.partie.heros
        mixels = dessiner(self.portraits[heros.blesse], 1, 19)
        # Colonnes 33 à 39 : écrire la case 24/40 ferait défiler l'écran
        mixels += dessiner(self.torches[heros.torche.flamme], 33, 19)
        for y, nom, valeur, maximum, couleur in (
                (20, 'VIE', heros.vie, heros.vie_max, Color.WHITE),
                (21, 'MANA', heros.mana, heros.mana_max, Color.GRAY_4)):
            mixels += draw_text(9, y, nom, GraphicState(fg=Color.GRAY_5))
            mixels += jauge(14, y, 12, valeur, maximum, couleur)
            mixels += draw_text(27, y, f'{valeur:2}/{maximum}')
        for i, (touche, nom) in enumerate(heros.raccourcis.items()):
            x = 9 + 4 * i
            compte = nom and OBJETS[nom].consommable
            nombre = f' {min(heros.objets[nom], 9)}' if compte else '  '
            mixels += draw_text(x, 22, touche.upper(), GraphicState(invert=True))
            mixels += draw_text(x + 1, 22, nombre, GraphicState(fg=Color.GRAY_6))
            mixels += dessiner(self.icones[nom], x, 23)
        return mixels
