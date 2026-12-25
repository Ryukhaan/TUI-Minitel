"""Les objets : tout ce qui tient dans un emplacement de raccourci.

Une fonction par effet. Elle reçoit la partie et retourne True si l'objet a
servi : un objet consommable est alors dépensé.
"""
from dataclasses import dataclass
from typing import Callable

from .lumiere import VIVE, Torche

SOIN = 15


def _frapper(partie):
    partie.dire('Votre épée fend le vide.')
    return True


def _pousser(partie):
    partie.dire('Personne à pousser.')
    return True


def _boire(partie):
    heros = partie.heros
    if heros.vie == heros.vie_max:
        partie.dire("Vous n'êtes pas blessé.")
        return False
    partie.dire(f'La potion vous rend {heros.soigner(SOIN)} PV.')
    return True


def _allumer(partie):
    if partie.heros.torche.flamme == VIVE:
        partie.dire('Votre torche brûle encore bien.')
        return False
    partie.heros.torche = Torche()
    partie.dire('Une torche neuve. Les ombres reculent.')
    partie.eclairer()
    return True


@dataclass(frozen=True)
class Objet:
    verbe: str          # pour l'aide
    effet: Callable
    consommable: bool = False


# Le nom d'un objet est aussi celui de son dessin, icone_<nom>.txt
OBJETS = {
    'epee': Objet('frapper', _frapper),
    'botte': Objet('pousser', _pousser),
    'potion': Objet('boire une potion', _boire, consommable=True),
    'torche': Objet('allumer une torche', _allumer, consommable=True),
}
