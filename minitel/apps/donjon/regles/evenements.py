"""Ce que les règles annoncent aux écrans, sans savoir ce qu'ils en font."""
from dataclasses import dataclass

from ..contenu.monde import Lieu


@dataclass(frozen=True)
class Arrivee:
    """Le héros entre dans une zone, ou dans un lieu pour la première fois."""
    lieu: Lieu
