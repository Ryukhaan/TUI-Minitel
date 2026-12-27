"""Le dialogue et la boutique : quelqu'un devant le héros, et des réponses.

     1-16   son portrait
    18-39   réplique et réponses, ou articles et prix

Autour, les coins de la carte (coins.py), et les messages entre ceux du bas.

Une discussion qui tourne mal laisse la place à l'écran de combat.
"""
import textwrap

from minitel.tui.core import Color, GraphicState
from minitel.tui.keyboard import Key
from minitel.tui.mosaique import dessiner
from minitel.tui.window.ops import draw_text

from ..contenu.textes import texte
from ..regles.combat import Combat
from ..regles.commerce import Boutique
from .combat import EcranCombat
from .dessin import image, page
from .menu import Menu
from .portrait import RANGEES_FACE, EcranPortrait

COLONNE_TEXTE, LARGEUR_TEXTE = 18, 22
ARTICLES, LARGEUR_ARTICLE = 6, 17      # lignes de la boutique, et place à côté de l'icône
COTES = ('q', 'd', Key.LEFT, Key.RIGHT)
HAUT = RANGEES_FACE[0]
CLAIR, NEGATIF = GraphicState(fg=Color.GRAY_4), GraphicState(invert=True)


class EcranFace(EcranPortrait):

    menu = None

    def scene(self):
        coins = self._coins.dialogue(self.nom, self.partie.echange.etat)
        return [m for m in {**page(), **self._centre(), **coins}.values() if m]

    def _suivre(self):
        """Ferme l'écran si l'échange est fini, ou passe au combat."""
        echange = self.partie.echange
        if echange is None:
            self.jeu.fermer()
        elif isinstance(echange, Combat):
            self.jeu.fermer()
            self.jeu.ouvrir(EcranCombat(self.jeu))

    def repondre(self, touche):
        ancien, self.partie.annonce = self.partie.annonce, ''
        if touche == Key.RETOUR:
            change = self.partie.echange.revenir()
        elif self._boutique and touche in COTES:
            self.partie.echange.basculer()
            self.menu = None
            change = True
        else:
            avant = self.partie.echange
            change = self.menu.touche(touche)
            if self.partie.echange is not avant:
                self.menu = None
        if not change:
            self.partie.annonce = ancien
        self._suivre()
        return change

    def devant(self):
        return self._etal() if self._boutique else self._replique() + self._choix()

    def _replique(self):
        mixels = []
        paroles = self.partie.echange.texte
        for y, ligne in enumerate(textwrap.wrap(paroles, LARGEUR_TEXTE), HAUT + 1):
            mixels += draw_text(COLONNE_TEXTE, y, ligne)
        return mixels

    @property
    def _boutique(self) -> bool:
        return isinstance(self.partie.echange, Boutique)

    def _etal(self):
        """Les articles et leur prix ; sous la liste, celui du curseur."""
        boutique, x = self.partie.echange, COLONNE_TEXTE
        mixels = draw_text(x, HAUT, f" {texte('boutique.acheter')} ",
                           CLAIR if boutique.vente else NEGATIF)
        mixels += draw_text(x + 10, HAUT, f" {texte('boutique.vendre')} ",
                            NEGATIF if boutique.vente else CLAIR)
        # Le curseur garde sa ligne, même si l'objet vendu disparaît
        self.menu = Menu(x, HAUT + 2, LARGEUR_TEXTE, boutique.options(), self.partie.repondre,
                         index=self.menu.index if self.menu else 0, hauteur=ARTICLES)
        self.menu.active = True
        mixels += self.menu.render()
        if nom := boutique.article(self.menu.index):
            phrase, detail = boutique.detail(self.menu.index)
            mixels += dessiner(image(f'icone_{nom}'), x, HAUT + 9)
            lignes = textwrap.wrap(phrase, LARGEUR_ARTICLE)
            for y, ligne in enumerate(lignes, HAUT + 9):
                mixels += draw_text(x + 5, y, ligne)
            mixels += draw_text(x + 5, HAUT + 9 + len(lignes), detail, CLAIR)
        return (mixels + draw_text(x, RANGEES_FACE[-1], 'RETOUR', NEGATIF)
                + draw_text(x + 7, RANGEES_FACE[-1], texte('boutique.partir')))

    def _choix(self):
        """Le menu, dont le curseur ne bouge pas tant que les choix restent."""
        echange, ancien = self.partie.echange, self.menu
        options = echange.options()
        memes = ancien and [o.texte for o in ancien.items] == [o.texte for o in options]
        self.menu = Menu(COLONNE_TEXTE, RANGEES_FACE[-1] - len(options) + 1, LARGEUR_TEXTE,
                         options, self.partie.repondre, index=ancien.index if memes else 0)
        self.menu.active = True
        return self.menu.render()
