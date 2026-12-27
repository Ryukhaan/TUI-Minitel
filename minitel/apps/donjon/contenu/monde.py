"""Le monde : des zones posées sur une même grille d'écrans, sur plusieurs niveaux.

monde.json dit où se trouve chaque zone et à quoi elle ressemble ; zones/<nom>.txt est
son plan, zones/<nom>.json ses coffres, ses habitants et ce que demandent ses portes. L'éditeur
écrit ces fichiers.

La `place` d'une zone est celle de son coin en haut à gauche : colonne et rangée d'écran,
puis niveau (0 en surface, -1 dessous). Un plan fait un nombre entier d'écrans ; ceux que
la zone n'occupe pas sont blancs, et une autre peut s'y trouver.
"""
import json
from dataclasses import dataclass

from . import DOSSIER
from .textes import textes

ZONES = DOSSIER / 'zones'
ECRAN_L, ECRAN_H = 40, 14       # un écran, en cases


@dataclass(frozen=True)
class Lieu:
    nom: str            # 19 caractères au plus
    arrivee: str = ''   # message de la première visite, 38 caractères au plus
    image: str = None   # fichier de contenu/dessins/ ; le jeu ne la montre pas pour le moment


@dataclass(frozen=True)
class TypeZone:
    place: tuple            # colonne, rangée, niveau
    lieux: dict             # signe du sol : Lieu
    sombre: bool = True     # la torche s'y use ; faux dans les villages, connus d'avance
    mer: bool = False       # son eau est la mer : on la voit dès l'arrivée
    arbres: bool = False    # les murs sont des arbres
    abri: bool = False      # on n'y tire pas l'arme, et l'on s'y réveille après la mort
    coffres: tuple = ()     # (objet ou 'or', nombre), dans l'ordre de lecture de la carte
    personnages: tuple = () # clés de PERSONNAGES, dans le même ordre
    cles: tuple = ()        # objet que demande chaque porte à clé, dans le même ordre


def _zone(nom, fiche) -> TypeZone:
    contenu = json.loads((ZONES / f'{nom}.json').read_text(encoding='utf8'))
    lieux = {signe: Lieu(**textes(f"lieu.{lieu['texte']}"), image=lieu.get('image'))
             for signe, lieu in fiche['lieux'].items()}
    return TypeZone(**{**fiche, 'place': tuple(fiche['place']), 'lieux': lieux},
                    coffres=tuple(map(tuple, contenu['coffres'])),
                    personnages=tuple(contenu['personnages']), cles=tuple(contenu['cles']))


MONDE = {nom: _zone(nom, fiche) for nom, fiche in
         json.loads((DOSSIER / 'monde.json').read_text(encoding='utf8')).items()}
