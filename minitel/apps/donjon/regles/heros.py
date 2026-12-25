"""Le personnage du joueur."""
from collections import Counter
from dataclasses import dataclass, field

from .lumiere import Torche


@dataclass
class Heros:
    x: int
    y: int
    vie: int = 32
    vie_max: int = 40
    mana: int = 9
    mana_max: int = 15
    or_: int = 0
    torche: Torche = field(default_factory=Torche)     # celle qui brûle
    objets: Counter = field(default_factory=lambda: Counter(potion=1, torche=1))
    # touche : nom de l'objet dans OBJETS, ou None si l'emplacement est vide
    raccourcis: dict = field(default_factory=lambda: {
        'a': 'epee', 'e': 'botte', 'r': 'potion', 'f': 'torche', 'w': None, 'x': None})

    @property
    def blesse(self) -> bool:
        return self.vie < 0.4 * self.vie_max

    def soigner(self, points) -> int:
        """Retourne les points de vie réellement rendus."""
        gain = min(points, self.vie_max - self.vie)
        self.vie += gain
        return gain
