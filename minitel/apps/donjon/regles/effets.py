"""Ce que font les objets qu'on emploie.

Une fonction par effet nommé dans contenu/objets.py. Elle reçoit la partie et la
force de l'effet, et retourne True s'il a servi : sinon, rien n'est dépensé.
"""
from ..contenu.textes import texte
from .lumiere import VIVE, Torche


def _soin(partie, points):
    heros = partie.heros
    if heros.vie == heros.vie_max:
        partie.dire(texte('message.pas_blesse'))
        return False
    partie.dire(texte('message.soin', points=heros.soigner(points)))
    return True


def _mana(partie, points):
    heros = partie.heros
    gain = min(points, heros.mana_max - heros.mana)
    if not gain:
        partie.dire(texte('message.mana_pleine'))
        return False
    heros.mana += gain
    partie.dire(texte('message.mana', points=gain))
    return True


def _flamme(partie, _):
    if partie.heros.torche.flamme == VIVE:
        partie.dire(texte('message.torche_vive'))
        return False
    partie.heros.torche = Torche()
    partie.dire(texte('message.torche_neuve'))
    partie.eclairer()
    return True


EFFETS = {'soin': _soin, 'mana': _mana, 'flamme': _flamme}
