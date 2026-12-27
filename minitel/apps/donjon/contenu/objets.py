"""Tous les objets du jeu, lus dans objets.json, que l'éditeur écrit.

La clé est aussi le nom du dessin, icone_<cle>.txt. Une fiche qui a un `emplacement` est une
pièce d'équipement. Les textes sont dans contenu/langues/.
"""
import json

from . import DOSSIER
from .fiches import Competence, Fiche, Objet, Piece
from .textes import textes


def objet(cle, fiche, textes=textes) -> Fiche:
    """La fiche complète. `textes` : ce qui donne les textes d'une section."""
    fiche, noms = dict(fiche), textes(f'objet.{cle}')
    if 'emplacement' not in fiche:
        return Objet(**noms, **fiche)
    if competence := dict(fiche.pop('competence', {})):
        competence = Competence(**textes(f"competence.{competence.pop('texte')}"), **competence)
    puissance = tuple(fiche.pop('puissance', (0, 0)))
    return Piece(**noms, **fiche, puissance=puissance, competence=competence or None)


OBJETS = {cle: objet(cle, fiche) for cle, fiche in
          json.loads((DOSSIER / 'objets.json').read_text(encoding='utf8')).items()}
