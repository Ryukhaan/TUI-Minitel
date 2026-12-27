"""Ce qui s'ouvre par-dessus un autre écran, entre les coins de la carte.

Vie, mana, torche et objets restent en place : rien de tout cela n'est renvoyé.
"""
from minitel.tui.core import Mixel

from .base import Ecran
from .coins import Coins
from .dessin import page

DESCENTE = 2        # le corps d'une page se compte depuis la rangée 2, et se montre à la 4


class EcranFenetre(Ecran):
    """Une fenêtre : l'écran du dessous reste visible, et continue d'arriver, autour."""

    def __init__(self, jeu):
        super().__init__(jeu)
        self._dessous = jeu.ecran
        self._coins = Coins(self.partie)
        self._couvertes = set()

    def devant(self) -> list:
        """Mixels de la fenêtre."""
        return []

    def _autour(self, mixels):
        return [m for m in mixels if (m.x, m.y) not in self._couvertes]

    def scene(self):
        devant = {(m.x, m.y): m for m in self.devant()}
        self._couvertes = set(devant)
        return [*devant.values(), *self._autour(self._dessous.scene())]

    def patienter(self):
        return self._autour(self._dessous.patienter())

    @property
    def rangees(self):
        return getattr(self._dessous, 'rangees', None)

    def effacer(self):
        self._dessous.effacer()


class EcranPage(Ecran):
    """Une page entière, sur fond noir : le journal, l'aide, les caractéristiques."""

    dessous = ''        # sous le titre

    def __init__(self, jeu):
        super().__init__(jeu)
        self._coins = Coins(self.partie)

    @property
    def titre(self) -> str:
        return self.partie.lieu.nom

    def corps(self) -> list:
        """Mixels, rangées 2 à 17."""
        return []

    def scene(self):
        corps = [Mixel(m.x, m.y + DESCENTE, m.character, m.state) for m in self.corps()]
        return list({**page(*corps), **self._coins.outil(self.titre, self.dessous)}.values())
