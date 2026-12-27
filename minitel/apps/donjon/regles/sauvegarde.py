"""La partie enregistrée : un seul fichier JSON, remplacé à chaque étape.

Une zone dont le plan a changé depuis repart à neuf ; le héros garde tout ce
qu'il a, et récupère ce qu'il y avait laissé au sol. Un échange en cours n'est
pas enregistré : on reprend sur la carte.
"""
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

from ..contenu.fiches import raccourcissable
from ..contenu.monde import MONDE, ZONES
from ..contenu.objets import OBJETS
from ..contenu.personnages import PERSONNAGES
from ..contenu.textes import textes
from .lumiere import TORCHE_NEUVE, feux
from .partie import OR, Partie
from .personnage import Personnage

FICHIER = Path(os.environ.get('DONJON_SAUVEGARDE', Path.home() / '.modem' / 'donjon.json'))
VERSION = 2
# Les touches de départ de la version 1, avant l'éther
TOUCHES_V1 = {'t': None, 'f': 'potion', 'w': None, 'x': None, 'v': None}

CLES = {id(modele): cle for cle, modele in PERSONNAGES.items()}
SIMPLES = ('x', 'y', 'vie', 'mana', 'or_', 'humeur', 'alerte', 'pause')


def enregistrer(partie):
    """Peut lever OSError. L'ancien fichier reste entier tant que le nouveau n'est pas écrit."""
    FICHIER.parent.mkdir(parents=True, exist_ok=True)
    nouveau = FICHIER.with_suffix('.tmp')
    with nouveau.open('w', encoding='utf8') as fichier:
        json.dump(decrire(partie), fichier, ensure_ascii=False)
        fichier.flush()
        os.fsync(fichier.fileno())
    os.replace(nouveau, FICHIER)


def reprendre():
    """La partie enregistrée, ou None. Un fichier illisible est mis de côté."""
    try:
        contenu = FICHIER.read_text(encoding='utf8')
    except FileNotFoundError:
        return None
    try:
        return relire(json.loads(contenu))
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        os.replace(FICHIER, FICHIER.with_suffix('.illisible'))
        return None


# ----------------------------------------------------------------------
# De la partie au fichier
# ----------------------------------------------------------------------

def decrire(partie) -> dict:
    heros = partie.heros
    return {
        'version': VERSION,
        'zone': partie.zone.nom,
        'lieu': _nommer(partie.lieu),
        'lieux_visites': sorted(_nommer(lieu) for lieu in partie.lieux_visites),
        'refuge': partie.refuge,
        'installes': partie.installes,
        'journal': partie.journal[-1],
        'chronique': list(partie.chronique),
        'heros': {**_decrire_personnage(heros),
                  'torche': heros.torche.reste, 'objets': +heros.objets,
                  'equipement': heros.equipement, 'raccourcis': heros.raccourcis,
                  'carnet': sorted(heros.carnet)},
        'zones': {nom: _decrire_zone(zone, partie.depouille)
                  for nom, zone in partie.zones.items()},
    }


def _nommer(lieu) -> list:
    """La zone de ce lieu et la lettre qui l'y désigne."""
    return next([nom, signe] for nom, zone in MONDE.items()
                for signe, autre in zone.lieux.items() if autre is lieu)


def _decrire_personnage(personnage) -> dict:
    return {**{nom: getattr(personnage, nom) for nom in SIMPLES},
            'poste': tuple(personnage.poste), 'regard': personnage.regard,
            'niveaux': personnage.niveaux, 'lecons': personnage.lecons,
            'mensonges': sorted(personnage.mensonges), 'membres': personnage.membres}


def _decrire_zone(zone, depouille) -> dict:
    return {
        'empreinte': _empreinte(zone.nom),
        'cases': [''.join(rangee) for rangee in zone.cases],
        'vues': [''.join('x' if (x, y) in zone.vues else ' ' for x in range(zone.largeur))
                 for y in range(zone.hauteur)],
        'coffres': list(zone.coffres),
        'sol': [{'place': place, 'contenu': +tas, 'depouille': tas is depouille}
                for place, presents in zone.sol.items() for tas in presents],
        'personnages': [{'cle': CLES[id(p.modele)], **_decrire_personnage(p)}
                        for p in zone.personnages],
    }


def _empreinte(nom) -> str:
    """Change avec le plan de la zone, ses coffres ou ses habitants."""
    zone = MONDE[nom]
    source = (ZONES / f'{nom}.txt').read_text(encoding='ascii')
    return hashlib.sha1(f'{source}{zone.coffres}{zone.personnages}'.encode()).hexdigest()


# ----------------------------------------------------------------------
# Du fichier à la partie
# ----------------------------------------------------------------------

def relire(donnees) -> Partie:
    if donnees['version'] not in (1, VERSION):
        raise ValueError('version')
    if donnees['version'] == 1 and donnees['heros']['raccourcis'] == TOUCHES_V1:
        donnees['heros']['raccourcis'] = {}         # jamais réglées : les nouvelles
    partie = Partie()
    intactes = {nom for nom, zone in donnees['zones'].items()
                if nom in MONDE and zone['empreinte'] == _empreinte(nom)}
    _relire_heros(partie.heros, donnees['heros'])
    for nom, zone in donnees['zones'].items():
        if nom in intactes:
            _relire_zone(partie, partie.zones[nom], zone)
        else:
            for tas in zone['sol']:
                _rendre(partie.heros, tas['contenu'])

    partie.installes = {cle: nom for cle, nom in donnees.get('installes', {}).items()
                        if cle in PERSONNAGES and nom in MONDE}
    _reloger(partie, intactes)
    if donnees['refuge'][0] in intactes:
        partie.refuge = tuple(donnees['refuge'])
    partie.lieux_visites |= {MONDE[nom].lieux[signe] for nom, signe in donnees['lieux_visites']
                             if nom in MONDE and signe in MONDE[nom].lieux}
    heros, (nom, signe) = partie.heros, donnees['lieu']
    if donnees['zone'] in intactes:
        partie.zone, partie.lieu = partie.zones[donnees['zone']], MONDE[nom].lieux[signe]
    else:
        nom, heros.x, heros.y = partie.refuge
        partie.zone = partie.zones[nom]
        partie.lieu = partie.zone.lieu_en(heros.x, heros.y)
    partie.journal = [donnees['journal']]
    partie.annonce = donnees['journal']
    partie.chronique.clear()
    partie.chronique.extend((message, parole) for message, parole in donnees['chronique'])
    partie.prendre_evenements()     # on reprend sur la carte, sans revoir l'image du lieu
    partie.eclairer()
    return partie


def _relire_personnage(personnage, donnees):
    for nom in SIMPLES:
        setattr(personnage, nom, donnees[nom])
    personnage.poste, personnage.regard = tuple(donnees['poste']), tuple(donnees['regard'])
    for table in ('niveaux', 'lecons', 'membres'):
        # Une caractéristique ou une partie ajoutée depuis garde sa valeur de départ
        actuelle = getattr(personnage, table)
        actuelle.update((cle, valeur) for cle, valeur in donnees[table].items()
                        if cle in actuelle)
    personnage.mensonges = set(donnees['mensonges'])
    personnage.vie = min(personnage.vie, personnage.vie_max)
    personnage.mana = min(personnage.mana, personnage.mana_max)


def _relire_heros(heros, donnees):
    _relire_personnage(heros, donnees)
    heros.torche.reste = min(donnees['torche'], TORCHE_NEUVE)
    heros.objets = _connus(donnees['objets'])
    for table in ('equipement', 'raccourcis'):
        actuelle = getattr(heros, table)
        actuelle.update((cle, nom if nom in OBJETS else None)
                        for cle, nom in donnees[table].items() if cle in actuelle)
    # Une ancienne partie avait d'autres touches : ce qui s'y trouvait retrouve une place
    for touche, nom in donnees['raccourcis'].items():
        if (touche not in heros.raccourcis and nom in OBJETS and raccourcissable(OBJETS[nom])
                and nom not in heros.raccourcis.values()):
            libre = next((t for t in 'tfwxv' if heros.raccourcis[t] is None), None)
            if libre:
                heros.raccourcis[libre] = nom
    heros.carnet = set(donnees['carnet']) & set(textes('note'))


def _relire_zone(partie, zone, donnees):
    zone.cases = [list(rangee) for rangee in donnees['cases']]
    zone.vues = {(x, y) for y, rangee in enumerate(donnees['vues'])
                 for x, vue in enumerate(rangee) if vue == 'x'}
    zone.coffres = {tuple(place): zone.coffres[tuple(place)] for place in donnees['coffres']}
    for tas in donnees['sol']:
        contenu = _connus(tas['contenu'])
        zone.poser(*tas['place'], contenu)
        if tas['depouille']:
            partie.depouille = contenu
    zone.personnages = []
    for fiche in donnees['personnages']:
        personnage = Personnage(PERSONNAGES[fiche['cle']])
        _relire_personnage(personnage, fiche)
        zone.personnages.append(personnage)
    partie.feux[zone] = feux(zone)


def _reloger(partie, intactes):
    """Dans une zone repartie à neuf : ceux qui s'y sont installés, sans ceux qui l'ont quittée."""
    partis = {cle for cle, modele in PERSONNAGES.items() if modele.devient in partie.installes}
    for nom, zone in partie.zones.items():
        if nom not in intactes:
            zone.personnages = [p for p in zone.personnages if CLES[id(p.modele)] not in partis]
    for cle, nom in partie.installes.items():
        if nom not in intactes:
            partie.loger(cle)


def _connus(contenu) -> Counter:
    """Sans les objets qui n'existent plus dans le jeu."""
    return Counter({nom: nombre for nom, nombre in contenu.items() if nom in OBJETS or nom == OR})


def _rendre(heros, contenu):
    tas = _connus(contenu)
    heros.or_ += tas.pop(OR, 0)
    heros.objets += tas
