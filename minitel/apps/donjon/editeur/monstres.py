"""Les fiches de combat des monstres, et des combats simulés pour les régler."""
import random
import re
import textwrap
import unicodedata
from collections import Counter

from minitel.tui.text import displayable

from ..contenu.fiches import GAUCHE
from ..contenu.objets import OBJETS
from ..contenu.personnages import (BETE, CORPS, EFFET_HABITUEL, EFFETS, HOSTILE, OMBRE,
                                   PERSONNAGES, TETE, TUE, VISIBILITES, Attaque, Membre, Modele,
                                   decoupe, monstre)
from ..ecrans.coins import LARGEUR_LIEU, LIGNES_ANNONCE
from ..regles.combat import Combat
from ..regles.partie import Partie
from ..regles.personnage import Personnage
from . import fichiers, images
from .fichiers import NOM, Refus

PARTIES = tuple(EFFET_HABITUEL)
# (champ, minimum, maximum) ; les absents prennent la valeur de Modele
NOMBRES = {'vitalite': (1, 20), 'esquive': (0, 10), 'or_': (0, 999), 'vue': (1, 15)}
MEMBRE = {'vie': (1, 999), 'defense': (0, 99)}
ATTAQUE = {'puissance': (1, 300), 'difficulte': (0, 12), 'poids': (1, 9)}
BUTIN_MAXIMUM = 3
LONGUEUR_NOM, LONGUEUR_ANNONCE = 12, 27        # l'annonce : deux lignes sous le nom
LONGUEUR_PARTIE = 11
BRISES = ('brisé', 'brisée', 'brisés', 'brisées')


def _fichiers():
    return fichiers.chemin('monstres.json'), fichiers.chemin('langues', 'fr.ini')


def _version() -> str:
    return fichiers.version(*_fichiers(), *sorted(fichiers.chemin('dessins', 'decoupes').glob('*.txt')))


def _decoupe(dessin, partie):
    return fichiers.chemin('dessins', 'decoupes', f'{decoupe(dessin, partie)}.txt')


def _decoupes(dessin) -> dict:
    """{partie: rangées} : ce que chaque partie laisse voir une fois brisée."""
    return {partie: fichier.read_text('ascii').splitlines() for partie in PARTIES
            if (fichier := _decoupe(dessin, partie)).exists()}


def _defaut(champ):
    return getattr(Modele, champ)


def _membre_habituel(partie) -> dict:
    return {'effet': EFFET_HABITUEL[partie], 'sens': Membre.sens}


def lister() -> dict:
    textes = fichiers.lire_textes()
    fiches = {}
    for cle, fiche in fichiers.lire_json('monstres.json').items():
        noms = textes[f'personnage.{cle}']
        complete = {champ: _defaut(champ) for champ in (*NOMBRES, 'butin', 'errant')}
        fiches[cle] = {
            **complete, **fiche, 'nom': noms['nom'], 'pronom': noms.get('pronom', Modele.pronom),
            'parle': bool(PERSONNAGES[cle].dialogue) if cle in PERSONNAGES else False,
            'supprimable': _pourquoi_garder(cle) is None,
            'membres': {partie: {**_membre_habituel(partie), **textes[f"membre.{membre['texte']}"],
                                 **{c: v for c, v in membre.items() if c != 'texte'}}
                        for partie, membre in fiche['membres'].items()},
            'attaques': [{'visibilite': Attaque.visibilite, **a, 'annonce': textes['annonce'][a['annonce']].replace('\n', ' ')}
                         for a in fiche['attaques']]}
    return {'fiches': fiches, 'version': _version(),
            'brises': BRISES,
            'lettres_prises': sorted({m.lettre for c, m in PERSONNAGES.items() if c not in fiches}),
            'dessins_pris': sorted(f.stem for f in fichiers.chemin('dessins').glob('*.txt')),
            'decoupes': {fiche['dessin']: _decoupes(fiche['dessin']) for fiche in fiches.values()},
            'parties': PARTIES, 'visibilites': list(VISIBILITES)}


def _pourquoi_garder(cle):
    """La raison de ne pas supprimer ce monstre, ou None."""
    if cle in PERSONNAGES and PERSONNAGES[cle].dialogue:
        return 'Ce personnage a un dialogue.'
    if any(modele.devient == cle for modele in PERSONNAGES.values()):
        return 'Un habitant se transforme en ce monstre.'
    zones = [zone for zone in fichiers.lire_json('monde.json') if cle in fichiers.lire_json('zones', f'{zone}.json')['personnages']]
    return f"Ce monstre est encore sur la carte : {', '.join(zones)}." if zones else None


# ----------------------------------------------------------------------
# Vérifier
# ----------------------------------------------------------------------

def verifier(cle, fiche) -> list:
    """Les problèmes de cette fiche, en phrases."""
    erreurs = []

    def nombre(valeurs, champ, bornes, ou=''):
        valeur, (moins, plus) = valeurs.get(champ), bornes
        if type(valeur) is not int or not moins <= valeur <= plus:
            noms = {'or_': 'or laissé', 'vitalite': 'vitalité', 'esquive': 'tête dure à toucher',
                    'defense': 'défense', 'puissance': 'dégâts', 'difficulte': 'dure à arrêter',
                    'poids': 'fréquence'}
            erreurs.append(f'{ou}{noms.get(champ, champ)} : un nombre de {moins} à {plus}.')

    def court(texte, maximum, quoi):
        if not isinstance(texte, str) or not texte.strip() or texte != texte.strip():
            erreurs.append(f'{quoi} : un texte, sans espace autour.')
        elif len(texte) > maximum:
            erreurs.append(f'{quoi} : {maximum} caractères au plus.')
        elif displayable(texte) != texte or set(texte) & set('{}\n'):
            erreurs.append(f'{quoi} : le Minitel ne sait pas afficher un des caractères.')

    court(fiche.get('nom'), LONGUEUR_NOM, 'Nom')
    if fiche.get('pronom') not in ('Il', 'Elle'):
        erreurs.append('Pronom : Il ou Elle.')
    autres = {c: f['lettre'] for c, f in fichiers.lire_json('monstres.json').items() if c != cle}
    autres.update({c: m.lettre for c, m in PERSONNAGES.items() if c not in autres and c != cle})
    lettre = fiche.get('lettre')
    if not (isinstance(lettre, str) and len(lettre) == 1 and 'A' <= lettre <= 'Z'):
        erreurs.append('Lettre sur la carte : une majuscule.')
    elif lettre in autres.values():
        erreurs.append(f'La lettre {lettre} est déjà prise.')
    dessin = fiche.get('dessin')
    largeur = hauteur = 0
    if fiche.get('image'):              # importée, pas encore enregistrée
        largeur, hauteur = images.verifier(fiche['image'].get('points'))
    elif not (isinstance(dessin, str) and NOM.fullmatch(dessin)
            and (fichier := fichiers.chemin('dessins', f'{dessin}.txt')).exists()):
        erreurs.append('Image introuvable.')
    else:
        rangees = fichier.read_text('ascii').splitlines()
        largeur, hauteur = len(rangees[0]), len(rangees)
    if largeur > 48 or hauteur > 42:
        erreurs.append('Image trop grande pour un combat.')
    for champ, bornes in NOMBRES.items():
        nombre(fiche, champ, bornes)
    butin = fiche.get('butin') or []
    if len(butin) > BUTIN_MAXIMUM or len({objet for objet, _ in butin}) < len(butin):
        erreurs.append(f'Objets laissés : {BUTIN_MAXIMUM} au plus, tous différents.')
    for objet, chance in butin:
        if objet not in OBJETS:
            erreurs.append('Objet laissé inconnu.')
        if type(chance) is not int or not 1 <= chance <= 100:
            erreurs.append('Objet laissé : une chance de 1 à 100 %.')

    membres = fiche.get('membres') or {}
    if not {CORPS} <= set(membres) <= set(PARTIES):
        erreurs.append('Il faut au moins un corps.')
    if all(m.get('effet') != TUE for m in membres.values()):
        erreurs.append('Au moins une partie doit le tuer en cédant.')
    if len({str(m.get('nom')).lower() for m in membres.values()}) < len(membres):
        erreurs.append('Deux parties du corps portent le même nom.')
    for partie, membre in membres.items():
        court(membre.get('nom'), LONGUEUR_PARTIE, f'{partie.capitalize()}, nom')
        if membre.get('brise') not in BRISES:
            erreurs.append(f'{partie.capitalize()} : accord inconnu.')
        for champ, bornes in MEMBRE.items():
            nombre(membre, champ, bornes, f'{partie.capitalize()}, ')
        if membre.get('effet') not in EFFETS or membre.get('sens') not in ('<', '>'):
            erreurs.append(f'{partie.capitalize()} : effet ou flèche inconnu.')
        place = membre.get('place')
        if place is not None and not (len(place) == 2 and all(type(v) is int for v in place)
                                      and 1 <= place[0] < max(2, largeur // 2) and 2 <= place[1] <= 15):
            erreurs.append(f"{partie.capitalize()} : repère hors de l'image.")
    for partie, rangees in (fiche.get('decoupe') or {}).items():
        if partie not in PARTIES or partie == CORPS:
            erreurs.append('Découpe : partie inconnue.')
        elif [len(r) for r in rangees] != [largeur] * hauteur or set(''.join(rangees)) - set('.01234567'):
            erreurs.append(f"{partie.capitalize()} : la découpe ne va pas avec l'image.")
    if not fiche.get('attaques'):
        erreurs.append('Il faut au moins une attaque.')
    for i, attaque in enumerate(fiche.get('attaques') or (), 1):
        ou = f'Attaque {i}, '
        if attaque.get('partie') not in membres:
            erreurs.append(f'{ou}elle vient d’une partie que ce monstre n’a pas.')
        for champ, bornes in ATTAQUE.items():
            nombre(attaque, champ, bornes, ou)
        annonce = attaque.get('annonce')
        if not isinstance(annonce, str) or annonce.count('*') != 2 or not annonce.split('*')[1].strip():
            erreurs.append(f'{ou}annonce : mets un mot, un seul, entre *étoiles*.')
            continue
        # Après le pronom et une espace ; les deux étoiles ne s'affichent pas
        place = LONGUEUR_ANNONCE - len(f"{fiche.get('pronom')} ") + 2
        court(annonce, place, f'{ou}annonce (étoiles comprises)')
        entiere = f"{fiche.get('pronom')} {annonce}".replace('*', '')
        if len(textwrap.wrap(entiere, LARGEUR_LIEU)) > LIGNES_ANNONCE:
            erreurs.append(f'{ou}annonce : elle ne tient pas sur {LIGNES_ANNONCE} lignes de {LARGEUR_LIEU} caractères.')
        if attaque.get('visibilite') not in VISIBILITES:
            erreurs.append(f'{ou}visibilité inconnue.')
    return erreurs


# ----------------------------------------------------------------------
# Enregistrer
# ----------------------------------------------------------------------

def enregistrer(cle, fiche, version, nouveau=False):
    """La fiche et, si on vient de l'importer, son image : tout ou rien."""
    fichier, langue = _fichiers()
    toutes, textes = fichiers.lire_json('monstres.json'), fichiers.lire_textes()
    if not NOM.fullmatch(cle or ''):
        raise Refus('Un nom simple : des lettres et des chiffres.')
    if nouveau and (cle in toutes or cle in PERSONNAGES or f'personnage.{cle}' in textes):
        raise Refus(f'« {cle} » existe déjà.')
    if not nouveau and cle not in toutes:
        raise Refus('Ce monstre n’existe pas.')
    if erreurs := verifier(cle, fiche):
        raise Refus(*erreurs)
    if version != _version():
        raise fichiers.Conflit(fichiers.CHANGE_AILLEURS)
    dessin = {}
    if image := fiche.get('image'):
        dessin = images.preparer(fiche['dessin'], image['points'], image.get('version'), image.get('nouvelle', False),
                                 (images.TAILLES[images.MONSTRE], images.TAILLES[images.PORTRAIT]))
    if fiche.get('decoupe') is not None:
        for partie in set(PARTIES) - {CORPS}:
            rangees = fiche['decoupe'].get(partie, ())
            peinte = set(''.join(rangees)) - {'.'}
            dessin[_decoupe(fiche['dessin'], partie)] = '\n'.join(rangees) + '\n' if peinte else None

    source = langue.read_text(encoding='utf8')
    noms = textes[f'personnage.{cle}'] if not nouveau else {}
    if noms.get('nom') != fiche['nom']:
        source = fichiers.changer_texte(source, f'personnage.{cle}', 'nom', fiche['nom'])
    if noms.get('pronom', Modele.pronom) != fiche['pronom']:
        source = fichiers.changer_texte(source, f'personnage.{cle}', 'pronom', fiche['pronom'])

    annonces = {nom: valeur.replace('\n', ' ') for nom, valeur in textes['annonce'].items()}
    prises = Counter(a['annonce'] for c, f in toutes.items() if c != cle for a in f['attaques'])
    anciennes = [a['annonce'] for a in toutes.get(cle, {'attaques': ()})['attaques']]
    prises['desarme'] += 1              # commune à tous les monstres
    attaques = []
    for attaque in fiche['attaques']:
        nom = _cle_annonce(cle, attaque['annonce'], annonces, prises, anciennes)
        if annonces.get(nom) != attaque['annonce']:
            annonces[nom] = attaque['annonce']
            source = fichiers.changer_texte(source, 'annonce', nom, attaque['annonce'])
        prises[nom] += 1
        attaques.append({'partie': attaque['partie'], **{c: attaque[c] for c in ATTAQUE},
                         'visibilite': attaque['visibilite'], 'annonce': nom})

    # Un habitant sans dialogue n'aurait rien à dire : sa copie est une ombre
    famille = BETE if fiche.get('famille') == BETE else OMBRE
    avant = toutes.get(cle, {'famille': famille})
    nouvelle = {**avant, 'lettre': fiche['lettre'], 'dessin': fiche['dessin']}
    for champ in (*NOMBRES, 'butin', 'errant'):
        valeur = fiche[champ] if champ in (*NOMBRES, 'butin') else bool(fiche.get(champ))
        nouvelle.pop(champ, None)
        if valeur != _defaut(champ) and valeur != []:
            nouvelle[champ] = valeur
    nouvelle.pop('membres', None), nouvelle.pop('attaques', None)
    source, cles = _nommer(source, textes, fiche['membres'], toutes, cle)
    nouvelle['membres'] = {
        partie: {'texte': cles[partie], **{c: membre.get(c) for c in ('vie', 'defense', 'place')}}
        | {c: membre[c] for c, habituel in _membre_habituel(partie).items() if membre[c] != habituel}
        for partie in PARTIES if (membre := fiche['membres'].get(partie))}
    nouvelle['attaques'] = attaques
    toutes[cle] = nouvelle
    fichiers.ecrire({**dessin, langue: source, fichier: fichiers.en_json(toutes) + '\n'})


def _nommer(source, textes, membres, toutes, cle) -> tuple:
    """Les noms des parties, dans le fichier de langue. Deux monstres peuvent partager un nom ;
    celui qui ne sert plus à personne s'en va. Retourne aussi {partie: clé du nom}."""
    connus = {s.partition('.')[2]: (textes[s]['nom'], textes[s]['brise'])
              for s in textes.sections() if s.startswith('membre.')}
    avant = {m['texte'] for m in toutes.get(cle, {'membres': {}})['membres'].values()}
    cles = {}
    for partie, membre in membres.items():
        noms = membre['nom'], membre['brise']
        if (nom := next((c for c, valeur in connus.items() if valeur == noms), None)) is None:
            simple = unicodedata.normalize('NFD', noms[0].lower()).encode('ascii', 'ignore').decode()
            base = nom = re.sub('[^a-z0-9]+', '_', simple).strip('_') or 'partie'
            numero = 1
            while nom in connus:
                numero += 1
                nom = f'{base}_{numero}'
            connus[nom] = noms
            for champ, valeur in zip(('nom', 'brise'), noms):
                source = fichiers.changer_texte(source, f'membre.{nom}', champ, valeur)
        cles[partie] = nom
    ailleurs = {m['texte'] for c, f in toutes.items() if c != cle for m in f['membres'].values()}
    for nom in sorted(avant - ailleurs - set(cles.values())):
        source = fichiers.retirer_section(source, f'membre.{nom}')
    return source, cles


def _cle_annonce(cle, texte, annonces, prises, anciennes) -> str:
    """Le nom de cette annonce, sans jamais changer celle d'un autre monstre."""
    for nom, valeur in annonces.items():
        if valeur == texte and nom != 'desarme':
            return nom
    for nom in anciennes:               # la sienne, réécrite
        if not prises[nom]:
            return nom
    numero = 1
    while f'{cle}_{numero}' in annonces:
        numero += 1
    return f'{cle}_{numero}'


def supprimer(cle, version):
    fichier, langue = _fichiers()
    toutes = fichiers.lire_json('monstres.json')
    if cle not in toutes:
        raise Refus('Ce monstre n’existe pas.')
    if raison := _pourquoi_garder(cle):
        raise Refus(raison)
    if version != _version():
        raise fichiers.Conflit(fichiers.CHANGE_AILLEURS)
    del toutes[cle]
    fichiers.ecrire({fichier: fichiers.en_json(toutes) + '\n'})


# ----------------------------------------------------------------------
# Combats simulés
# ----------------------------------------------------------------------

EQUIPEMENTS = {
    'epee': ('Épée seule', {}),
    'bouclier': ('Épée et bouclier', {'main gauche': 'bouclier'}),
    'cuir': ('Épée, bouclier et cuir', {'main gauche': 'bouclier', 'corps': 'cuir'}),
    'hache': ('Hache seule', {'main droite': 'hache'}),
}
TOURS_MAXIMUM = 60


GROS_COUP = 40              # au-delà, mieux vaut lever le bouclier


def _frapper(combat, partie):
    """Cette partie ; si elle manque, la première qui reste."""
    restes = [p for p in combat.membres if combat.autre.reste(p)]
    combat.frapper(partie if partie in restes else restes[0])


def _corps(combat):
    _frapper(combat, CORPS)


def _gestes(combat):
    """Lève le bouclier contre un gros coup, s'il en a un. Sinon, frappe la partie qui
    attaque, pour l'arrêter."""
    attaque, heros = combat.attaque, combat.heros
    bouclier = heros.equipement[GAUCHE]
    if bouclier and attaque.puissance >= GROS_COUP and not heros.recharges.get(
            OBJETS[bouclier].competence):
        combat.employer(bouclier, CORPS)
    else:
        _frapper(combat, attaque.partie)


def _tete(combat):
    _frapper(combat, TETE)


TACTIQUES = {'Frappe toujours le corps': _corps, 'Lit bien les gestes': _gestes,
             'Vise toujours la tête': _tete}


def simuler(cle, fiche, equipement='epee', combats=1000) -> list:
    """Ce que donnent ces réglages, pour chaque façon de jouer, avec un héros neuf."""
    if erreurs := verifier(cle, fiche):
        raise Refus(*erreurs)
    if equipement not in EQUIPEMENTS:
        raise Refus('Équipement inconnu.')
    simple = {champ: valeur for champ, valeur in fiche.items()
              if champ in (*NOMBRES, 'famille', 'lettre', 'dessin')}
    simple['membres'] = fiche['membres']
    simple['attaques'] = [{'partie': a['partie'], **{c: a[c] for c in ATTAQUE}, 'annonce': 'crocs'}
                          for a in fiche['attaques']]
    modele = monstre(simple, {'nom': fiche['nom'], 'pronom': fiche['pronom']})
    partie = Partie(random.Random())
    return [{'tactique': nom, **_moyenne(partie, modele, tactique, equipement, combats)}
            for nom, tactique in TACTIQUES.items()]


def _moyenne(partie, modele, tactique, equipement, combats) -> dict:
    gagnes = vie = tours = 0
    for graine in range(combats):
        partie.alea.seed(graine)
        heros, autre = _preparer(partie, modele, equipement)
        partie.echange = combat = Combat(partie, autre)
        joues = 0
        while partie.echange is combat and heros.vie and joues < TOURS_MAXIMUM:
            tactique(combat)
            combat.poursuivre()
            joues += 1
        tours += joues
        if autre not in partie.zone.personnages:
            gagnes += 1
            vie += heros.vie
    return {'victoires': round(100 * gagnes / combats), 'vie': round(vie / max(gagnes, 1)),
            'tours': round(tours / combats, 1)}


def _preparer(partie, modele, equipement):
    """Un héros neuf face à ce monstre, sans rien garder du combat précédent."""
    from ..regles.heros import Heros
    heros = partie.heros = Heros(partie.heros.x, partie.heros.y)
    heros.equipement.update(EQUIPEMENTS[equipement][1])
    autre = Personnage(modele, heros.x, heros.y)
    autre.humeur = HOSTILE
    partie.zone.personnages = [autre]
    partie.chronique.clear()
    del partie.journal[:-1]
    return heros, autre
