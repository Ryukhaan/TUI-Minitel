"""Lire et écrire les fichiers de contenu/ sans rien perdre.

Avant d'être remplacé pour la première fois, un fichier est copié dans COPIES.
Un fichier modifié ailleurs depuis qu'on l'a lu n'est jamais écrasé.
"""
import hashlib
import json
import os
import re
import time
from pathlib import Path

from ..contenu import DOSSIER
from ..contenu.textes import lire

CONTENU = DOSSIER
COPIES = Path.home() / '.modem' / 'editeur' / time.strftime('%Y-%m-%d_%Hh%M')
NOM = re.compile(r'[a-z][a-z0-9_]{0,23}')


class Refus(ValueError):
    """Ce qui empêche d'enregistrer, une phrase par problème."""

    def __init__(self, *erreurs):
        super().__init__(*erreurs)
        self.erreurs = list(erreurs)


class Conflit(Refus):
    pass


CHANGE_AILLEURS = ("Ce fichier a changé ailleurs depuis l'ouverture de la page. "
                   "Recharge la page pour repartir de la nouvelle version.")


def chemin(*parties) -> Path:
    return CONTENU.joinpath(*parties)


def lire_json(*parties):
    return json.loads(chemin(*parties).read_text(encoding='utf8'))


def lire_textes():
    return lire('fr', chemin('langues'))


def version(*chemins) -> str:
    """Change dès que l'un de ces fichiers change."""
    somme = hashlib.sha1()
    for fichier in chemins:
        somme.update(fichier.read_bytes() if fichier.exists() else b'absent')
    return somme.hexdigest()


def verifier_version(attendue, *chemins):
    if attendue != version(*chemins):
        raise Conflit(CHANGE_AILLEURS)


def ecrire(contenus):
    """{chemin: texte} : tous sont préparés avant de remplacer le premier. None supprime."""
    # Le nom entier : le plan et le contenu d'une zone ne diffèrent que par leur extension
    prets = {fichier: fichier.with_name(fichier.name + '.tmp') for fichier in contenus}
    for fichier, texte in contenus.items():
        copie = COPIES / fichier.relative_to(CONTENU)
        if fichier.exists() and not copie.exists():
            copie.parent.mkdir(parents=True, exist_ok=True)
            copie.write_bytes(fichier.read_bytes())
        if texte is not None:
            fichier.parent.mkdir(exist_ok=True)
            prets[fichier].write_text(texte, encoding='utf8')
    for fichier, pret in prets.items():
        if contenus[fichier] is None:
            fichier.unlink(missing_ok=True)
        else:
            os.replace(pret, fichier)


def en_json(valeur, retrait=0) -> str:
    """Du JSON lisible : ce qui tient sur une ligne y reste."""
    court = json.dumps(valeur, ensure_ascii=False)
    if not isinstance(valeur, (dict, list)) or len(court) + retrait <= 100:
        return court
    marge = '\n' + ' ' * (retrait + 2)
    if isinstance(valeur, dict):
        lignes = [f'{json.dumps(cle, ensure_ascii=False)}: {en_json(v, retrait + 2)}'
                  for cle, v in valeur.items()]
        ouvre, ferme = '{', '}'
    else:
        lignes = [en_json(v, retrait + 2) for v in valeur]
        ouvre, ferme = '[', ']'
    return ouvre + marge + f',{marge}'.join(lignes) + '\n' + ' ' * retrait + ferme


def changer_texte(source, section, nom, valeur) -> str:
    """Le fichier de langue, avec ce texte changé ou ajouté. Le reste ne bouge pas."""
    lignes = source.splitlines()
    titres = [i for i, ligne in enumerate(lignes) if re.fullmatch(r'\[.+\]\s*', ligne)]
    debut = next((i for i in titres if lignes[i].strip() == f'[{section}]'), None)
    if debut is None:       # après la dernière section de la même famille
        famille = f"[{section.split('.')[0]}."
        voisine = max((i for i in titres if lignes[i].startswith(famille)), default=titres[-1])
        fin = _fin(lignes, voisine)
        lignes[fin:fin] = ['', f'[{section}]', f'{nom} = {valeur}']
        return '\n'.join(lignes) + '\n'
    fin = _fin(lignes, debut)
    for i in range(debut + 1, fin):
        if re.match(rf'{re.escape(nom)}\s*=', lignes[i]):
            suite = i + 1           # un texte peut continuer, décalé
            while suite < fin and lignes[suite][:1] in (' ', '\t') and lignes[suite].strip():
                suite += 1
            lignes[i:suite] = [f'{nom} = {valeur}']
            break
    else:
        lignes[fin:fin] = [f'{nom} = {valeur}']
    return '\n'.join(lignes) + '\n'


def retirer_section(source, section) -> str:
    """Le fichier de langue sans cette section, ni la ligne blanche qui la précède."""
    lignes = source.splitlines()
    if f'[{section}]' not in lignes:
        return source
    debut = lignes.index(f'[{section}]')
    fin = _fin(lignes, debut)
    if debut and not lignes[debut - 1].strip():
        debut -= 1
    return '\n'.join(lignes[:debut] + lignes[fin:]) + '\n'


def _fin(lignes, debut) -> int:
    """Après la dernière ligne de texte de la section qui commence là."""
    fin = debut + 1
    for i in range(debut + 1, len(lignes)):
        if lignes[i].startswith('['):
            break
        if lignes[i].strip() and not lignes[i].startswith('#'):
            fin = i + 1
    return fin
