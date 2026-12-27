"""Les objets : ce qu'ils font, leurs textes, et où on les trouve."""
import json
import textwrap

from minitel.tui.text import displayable

from ..contenu.fiches import (CARTE, COMBAT, DROITE, GAUCHE, PARTOUT,
                              TRAITS, Competence, Objet)
from ..contenu.objets import OBJETS, objet
from ..contenu.personnages import PERSONNAGES
from ..ecrans.equipement import LARGEUR_CHIFFRES, LARGEUR_DETAIL, LIGNES_DETAIL, chiffres
from ..regles.effets import EFFETS
from ..regles.heros import EMPLACEMENTS, Heros
from . import fichiers
from .fichiers import NOM, Refus

NOM_MAXIMUM, LEGENDE_MAXIMUM = 16, 34
VERBE_MAXIMUM, COMPETENCE_MAXIMUM, LIGNES_CHIFFRES = 21, 8, 2
TEXTES = ('nom', 'phrase', 'detail')
# Les nombres d'une compétence, et ceux des objets : (minimum, maximum)
COMPETENCE = {'adresse': (0, 9), 'facteur': (1, 5), 'risque': (1, 5), 'defense': (0, 200), 'recharge': (1, 9)}
EFFET_MAXIMUM = {'soin': 999, 'mana': 999, 'flamme': 1}
CHAMPS = {'nom', 'phrase', 'detail', 'verbe', 'prix', 'emplacement', 'puissance', 'defense', 'trait',
          'competence', 'effet', 'consommable', 'important', 'occasion'}


def _fichiers():
    return fichiers.chemin('objets.json'), fichiers.chemin('langues', 'fr.ini')


def _icone(cle):
    return fichiers.chemin('dessins', f'icone_{cle}.txt')


def lister() -> dict:
    return {'fiches': {cle: {**_a_plat(cle, fiche), 'ou': _ou(cle), 'garder': _pourquoi_garder(cle)}
                       for cle, fiche in _toutes().items()},
            'emplacements': EMPLACEMENTS, 'traits': TRAITS, 'effets': list(EFFETS),
            'occasions': [PARTOUT, CARTE, COMBAT], 'version': fichiers.version(*_fichiers())}


def _toutes() -> dict:
    return fichiers.lire_json('objets.json')


def _a_plat(cle, fiche) -> dict:
    """La fiche comme la page la modifie : tous les champs, un trait et un effet au plus."""
    textes = fichiers.lire_textes()
    noms = {nom: valeur.replace('\n', ' ') for nom, valeur in textes[f'objet.{cle}'].items()}
    competence = dict(fiche.get('competence') or {})
    if competence:
        competence['nom'] = textes[f"competence.{competence.pop('texte')}"]['nom']
        competence = {**{champ: getattr(Competence, champ) for champ in COMPETENCE}, **competence}
    return {**{nom: noms.get(nom, '') for nom in (*TEXTES, 'verbe')}, 'prix': fiche.get('prix', 0),
            'emplacement': fiche.get('emplacement'), 'puissance': fiche.get('puissance', [0, 0]),
            'defense': fiche.get('defense', 0), 'competence': competence or None,
            'trait': next(iter(map(list, fiche.get('traits', {}).items())), None),
            'effet': next(iter(map(list, fiche.get('effets', {}).items())), None),
            'consommable': fiche.get('consommable', Objet.consommable),
            'important': fiche.get('important', Objet.important),
            'occasion': fiche.get('occasion', Objet.occasion)}


def _ou(cle) -> list:
    """Où le joueur peut l'avoir, ou s'en sert, en phrases."""
    textes, monstres, lieux = fichiers.lire_textes(), fichiers.lire_json('monstres.json'), []

    def titre(section):
        nom = textes[section]['nom'] if section in textes else section.partition('.')[2]
        return nom[0].upper() + nom[1:].lower() if section.startswith('lieu.') else nom[0].upper() + nom[1:]
    heros = Heros(0, 0)
    if heros.possede(cle):
        lieux.append('Sur le héros, au départ')
    lieux += [f'{titre(f"personnage.{qui}")} en vend' for qui, modele in PERSONNAGES.items() if cle in modele.articles]
    for qui, fiche in monstres.items():
        lieux += [f'{titre(f"personnage.{qui}")} en laisse, {chance} %' for nom, chance in fiche.get('butin', ())
                  if nom == cle]
    for zone in fichiers.lire_json('monde.json'):
        contenu = fichiers.lire_json('zones', f'{zone}.json')
        if nombre := sum(nom == cle for nom, _ in contenu['coffres']):
            lieux.append(f'{titre(f"lieu.{zone}")} : {nombre} coffre{"s" * (nombre > 1)}')
        if nombre := contenu['cles'].count(cle):
            lieux.append(f'{titre(f"lieu.{zone}")} : ouvre {nombre} porte{"s" * (nombre > 1)}')
    return lieux


def _pourquoi_garder(cle):
    """La raison de ne pas supprimer cet objet, ou None."""
    from .monstres import EQUIPEMENTS
    if cle in ('torche', 'ether') or any(cle in pieces.values() for _, pieces in EQUIPEMENTS.values()):
        return "Le jeu ou l'essai des monstres en a besoin."
    if ou := _ou(cle):
        return f"Il sert encore. {' ; '.join(ou)}."
    return None


# ----------------------------------------------------------------------
# Vérifier
# ----------------------------------------------------------------------

def verifier(fiche) -> list:
    """Les problèmes de cette fiche, en phrases."""
    if not isinstance(fiche, dict) or set(fiche) != CHAMPS:
        raise Refus('Fiche illisible.')
    erreurs = []

    def court(texte, maximum, quoi):
        if not isinstance(texte, str) or not texte.strip() or texte != texte.strip():
            erreurs.append(f'{quoi} : un texte, sans espace autour.')
        elif maximum and len(texte) > maximum:
            erreurs.append(f'{quoi} : {maximum} caractères au plus.')
        elif displayable(texte) != texte or set(texte) & set('{}\n'):
            erreurs.append(f'{quoi} : le Minitel ne sait pas afficher un des caractères.')
        else:
            return True
        return False

    def entre(valeur, moins, plus, quoi, genres=(int,)):
        if type(valeur) not in genres or not moins <= valeur <= plus:
            erreurs.append(f'{quoi} : un nombre de {moins} à {plus}.')

    if court(fiche['nom'], NOM_MAXIMUM, 'Nom') & court(fiche['phrase'], None, 'Phrase'):
        if len(fiche['nom'] + fiche['phrase']) > LEGENDE_MAXIMUM:
            erreurs.append(f'Nom et phrase : {LEGENDE_MAXIMUM} caractères au plus à eux deux.')
    if court(fiche['detail'], None, 'Description'):
        if len(textwrap.wrap(fiche['detail'], LARGEUR_DETAIL)) > LIGNES_DETAIL:
            erreurs.append(f'Description : {LIGNES_DETAIL} lignes de {LARGEUR_DETAIL} caractères au plus.')
    entre(fiche['prix'], 0, 999, 'Prix')
    if fiche['emplacement'] is None:
        if fiche['effet']:
            mot, force = fiche['effet']
            if mot not in EFFETS:
                erreurs.append('Effet inconnu.')
            else:
                entre(force, 1, EFFET_MAXIMUM[mot], 'Effet')
            court(fiche['verbe'], VERBE_MAXIMUM, "Dans l'aide")
        if fiche['occasion'] not in (PARTOUT, CARTE, COMBAT):
            erreurs.append('Occasion inconnue.')
        return erreurs
    place, competence = fiche['emplacement'], fiche['competence']
    if place not in EMPLACEMENTS:
        return erreurs + ['Emplacement inconnu.']
    puissance = fiche['puissance']
    if not (isinstance(puissance, list) and len(puissance) == 2 and all(type(n) is int for n in puissance)
            and 0 <= puissance[0] <= puissance[1] <= 200):
        erreurs.append('Dégâts : deux nombres de 0 à 200, le plus petit en premier.')
    elif any(puissance) and place not in (DROITE, GAUCHE):
        erreurs.append('Seule une arme, tenue en main, a des dégâts.')
    entre(fiche['defense'], 0, 200, 'Défense')
    if fiche['trait']:
        mot, points = fiche['trait']
        if mot not in TRAITS:
            erreurs.append('Trait inconnu.')
        entre(points, 1, 100, 'Trait')
    if competence:
        if place not in (DROITE, GAUCHE):
            erreurs.append('Seul ce qu’on tient en main a une compétence.')
        court(competence.get('nom'), COMPETENCE_MAXIMUM, 'Nom de la compétence')
        if set(competence) != {'nom', *COMPETENCE}:
            raise Refus('Compétence illisible.')
        for champ, bornes in COMPETENCE.items():
            entre(competence[champ], *bornes, f'Compétence, {champ}',
                  (int, float) if champ in ('facteur', 'risque') else (int,))
        if competence['defense'] and place == DROITE:
            erreurs.append('La main droite attaque : elle ne peut pas seulement protéger.')
        if sum((competence['defense'] > 0, competence['facteur'] > 1, competence['adresse'] > 0)) > 1:
            erreurs.append('Un seul effet par compétence.')
    if not erreurs:
        lignes = chiffres(_construire(fiche))
        if len(lignes) > LIGNES_CHIFFRES:
            erreurs.append(f'{len(lignes)} choses à montrer dans le jeu ({" ; ".join(lignes)}) : il y a place pour '
                           f'{LIGNES_CHIFFRES}.')
        elif trop := [ligne for ligne in lignes if len(ligne) > LARGEUR_CHIFFRES]:
            erreurs.append(f'« {trop[0]} » est trop long pour le jeu.')
    return erreurs


def essayer(fiche) -> dict:
    """Pour la page : ce qui ne va pas, et ce que le jeu montrera."""
    erreurs = verifier(fiche)
    if erreurs:
        return {'erreurs': erreurs, 'chiffres': [], 'detail': []}
    return {'erreurs': [], 'chiffres': chiffres(_construire(fiche)),
            'detail': textwrap.wrap(fiche['detail'], LARGEUR_DETAIL)}


# ----------------------------------------------------------------------
# Enregistrer
# ----------------------------------------------------------------------

def _ranger(fiche, texte) -> dict:
    """Ce que dit objets.json : ce qui est habituel n'y est pas écrit. `texte` : le nom de sa
    compétence dans le fichier de langue."""
    if fiche['emplacement'] is None:
        rangee = {'important': fiche['important'], 'prix': fiche['prix'],
                  'effets': dict([fiche['effet']] if fiche['effet'] else ()),
                  'consommable': fiche['consommable'], 'occasion': fiche['occasion']}
        habituels = {'important': False, 'prix': 0, 'effets': {}, 'consommable': True, 'occasion': PARTOUT}
    else:
        competence = fiche['competence'] and {'texte': texte, **{
            champ: fiche['competence'][champ] for champ in COMPETENCE if champ != 'recharge'
            and fiche['competence'][champ] != getattr(Competence, champ)}}
        if competence and 'defense' in competence:      # une arme sert à chaque tour
            competence['recharge'] = fiche['competence']['recharge']
        rangee = {'emplacement': fiche['emplacement'], 'prix': fiche['prix'], 'puissance': fiche['puissance'],
                  'defense': fiche['defense'], 'traits': dict([fiche['trait']] if fiche['trait'] else ()),
                  'competence': competence}
        habituels = {'prix': 0, 'puissance': [0, 0], 'defense': 0, 'traits': {}, 'competence': None}
    return {champ: valeur for champ, valeur in rangee.items() if champ not in habituels or valeur != habituels[champ]}


def _construire(fiche):
    """L'objet du jeu que donne cette fiche."""
    noms = {nom: fiche[nom] for nom in TEXTES}
    if fiche['emplacement'] is None and fiche['verbe']:
        noms['verbe'] = fiche['verbe']
    return objet('', _ranger(fiche, ''), lambda section: (
        noms if section.startswith('objet.') else {'nom': fiche['competence']['nom']}))


def recharger():
    """Le serveur garde les objets en mémoire : ils suivent ce qu'on vient d'enregistrer."""
    neufs = {cle: _construire(_a_plat(cle, fiche)) for cle, fiche in _toutes().items()}
    OBJETS.clear()
    OBJETS.update(neufs)


def enregistrer(cle, fiche, version, copie=None):
    """`copie` : pour un nouvel objet, celui dont il reprend l'icône."""
    fichier, langue = _fichiers()
    toutes, textes = _toutes(), fichiers.lire_textes()
    if not NOM.fullmatch(cle or '') or cle == 'or':
        raise Refus('Un nom simple : des lettres et des chiffres.')
    if copie is None and cle not in toutes:
        raise Refus("Cet objet n'existe pas.")
    if copie is not None and (cle in toutes or f'objet.{cle}' in textes or copie not in toutes):
        raise Refus(f'« {cle} » existe déjà.')
    if erreurs := verifier(fiche):
        raise Refus(*erreurs)
    fichiers.verifier_version(version, *_fichiers())
    avant = toutes.get(cle, {})
    if avant and ('emplacement' in avant) != (fiche['emplacement'] is not None):
        raise Refus("Un objet ne devient pas une pièce d'équipement, ni l'inverse.")

    source = langue.read_text(encoding='utf8')
    anciens = _a_plat(cle, avant) if avant else {}
    for nom in (*TEXTES, *(['verbe'] if fiche['emplacement'] is None and fiche['verbe'] else [])):
        if anciens.get(nom) != fiche[nom]:
            source = fichiers.changer_texte(source, f'objet.{cle}', nom, fiche[nom])
    texte = avant.get('competence', {}).get('texte')
    if fiche['competence']:
        if texte is None:
            texte = cle
        if (anciens.get('competence') or {}).get('nom') != fiche['competence']['nom']:
            source = fichiers.changer_texte(source, f'competence.{texte}', 'nom', fiche['competence']['nom'])
    elif texte:
        source = fichiers.retirer_section(source, f'competence.{texte}')
    toutes[cle] = _ranger(fiche, texte)
    icone = {_icone(cle): _icone(copie).read_text('ascii')} if copie and not _icone(cle).exists() else {}
    fichiers.ecrire({**icone, langue: source, fichier: _en_lignes(toutes)})
    recharger()


def _en_lignes(toutes) -> str:
    """Un objet par ligne."""
    lignes = (f'  {json.dumps(cle)}: {json.dumps(fiche, ensure_ascii=False)}' for cle, fiche in toutes.items())
    return '{\n' + ',\n'.join(lignes) + '\n}\n'


def supprimer(cle, version):
    fichier, langue = _fichiers()
    toutes = _toutes()
    if cle not in toutes:
        raise Refus("Cet objet n'existe pas.")
    if raison := _pourquoi_garder(cle):
        raise Refus(raison)
    fichiers.verifier_version(version, *_fichiers())
    source = fichiers.retirer_section(langue.read_text(encoding='utf8'), f'objet.{cle}')
    if competence := toutes.pop(cle).get('competence'):
        source = fichiers.retirer_section(source, f"competence.{competence['texte']}")
    fichiers.ecrire({_icone(cle): None, langue: source, fichier: _en_lignes(toutes)})
    recharger()
