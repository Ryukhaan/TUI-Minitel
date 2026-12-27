"""Ce que les règles annoncent aux écrans, sans savoir ce qu'ils en font."""
from dataclasses import dataclass


@dataclass(frozen=True)
class FaceAFace:
    """Quelqu'un se tient devant le héros : voir Partie.echange."""
