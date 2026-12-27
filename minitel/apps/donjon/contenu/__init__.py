"""Le contenu du jeu : des données, sans règles ni affichage.

Les cartes, monstres, objets, dessins et textes se lisent dans DOSSIER. Les tests en
désignent un autre par DONJON_CONTENU, pour ne pas dépendre de ce que l'éditeur change.
"""
import os
from pathlib import Path

DOSSIER = Path(os.environ.get('DONJON_CONTENU') or Path(__file__).parent)
