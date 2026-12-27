"""Ce que le combat, le dialogue et la boutique ont en commun : quelqu'un en face du
héros. Les deux derniers proposent des réponses numérotées.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Option:
    texte: str
    note: str = ''          # à droite, en gris
    vive: bool = False      # la note vient de changer
    possible: bool = True
    terne: bool = False     # en gris, mais le curseur s'y arrête
    espace: bool = False    # une ligne vide avant


class Echange:

    def __init__(self, partie, autre):
        self.partie = partie
        self.heros = partie.heros
        self.autre = autre

    @property
    def etat(self) -> str:
        """Quelques mots sur l'autre, à droite du titre."""
        return ''

    @property
    def texte(self) -> str:
        """Ce que dit l'autre, ou rien."""
        return ''

    def options(self) -> list:
        return []

    def choisir(self, numero) -> bool:
        """Répond, à partir de 0. Retourne True si quelque chose a changé."""
        return False

    def revenir(self) -> bool:
        """Touche RETOUR."""
        return False
