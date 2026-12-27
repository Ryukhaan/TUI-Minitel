"""Tous les textes du jeu, un fichier par langue dans contenu/langues/.

    texte('message.pose', nom='Hache')      un texte, ses {trous} remplis
    **textes('objet.potion')                toute une section, pour une fiche

La langue se choisit avant de lancer : DONJON_LANGUE=en. Un texte absent de cette
langue s'affiche en français.
"""
import os
from configparser import ConfigParser

from . import DOSSIER

LANGUES = DOSSIER / 'langues'
REFERENCE = 'fr'


def lire(langue, dossier=None) -> ConfigParser:
    fichier = ConfigParser(delimiters=('=',), comment_prefixes=('#',), interpolation=None)
    fichier.optionxform = str        # garde les majuscules et les accents
    with open((dossier or LANGUES) / f'{langue}.ini', encoding='utf8') as flux:
        fichier.read_file(flux)
    return fichier


def charger(langue) -> dict:
    """{section: {nom: texte}}, complété par la langue de référence."""
    resultat = {}
    for fichier in (lire(REFERENCE), lire(langue)):
        for section in fichier.sections():
            # Un texte écrit sur plusieurs lignes n'en fait qu'une
            resultat.setdefault(section, {}).update(
                (nom, valeur.replace('\n', ' ')) for nom, valeur in fichier[section].items())
    return resultat


_TEXTES = charger(os.environ.get('DONJON_LANGUE', REFERENCE))


def texte(cle, **valeurs) -> str:
    section, _, nom = cle.rpartition('.')
    return _TEXTES[section][nom].format(**valeurs)


def textes(section) -> dict:
    return _TEXTES[section]
