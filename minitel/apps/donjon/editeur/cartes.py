"""Le monde : la place et le plan de chaque zone, ses coffres et ses habitants.

Une case du monde se repère par (x, y, niveau), à partir du coin de l'écran (0, 0).
"""
import json
import unicodedata
from collections import deque

from ..contenu.monde import ECRAN_H, ECRAN_L
from ..contenu.objets import OBJETS
from ..contenu.personnages import PERSONNAGES
from ..regles.heros import Heros
from ..regles.partie import OR
from ..regles.zone import (BLE, BRASERO, BRASERO_ETEINT, CHEMIN, COFFRE, DEPART, EAU, ESCALIERS,
                           MUR, PERSONNAGE, PIERRE, PLACE, PONT, PORTE, SERRURE, VERROUS, VOISINS)
from . import fichiers
from .fichiers import Refus

ECRANS_MAXIMUM, LOIN, NIVEAUX = 60, 40, 3      # par zone ; écrans et niveaux autour du départ
OBSTACLES = {MUR, PIERRE, EAU, BRASERO, BRASERO_ETEINT}
SIGNES = OBSTACLES | {CHEMIN, BLE, PONT, PORTE, SERRURE, COFFRE, PERSONNAGE, PLACE, DEPART,
                      *ESCALIERS, *VERROUS}
CHAMPS = {'nom', 'titre', 'arbres', 'village', 'place', 'plan', 'coffres', 'personnages', 'cles'}
NOM_MAXIMUM = 18            # en haut de la carte


def _fiches() -> dict:
    """monde.json tel qu'il est maintenant : l'éditeur y ajoute et en retire des zones."""
    return fichiers.lire_json('monde.json')


def _neuve(nom) -> dict:
    return {'lieux': {'.': {'texte': nom}}}


def _est_village(fiche) -> bool:
    return not fiche.get('sombre', True) and fiche.get('abri', False)


def _affichable(titre) -> str:
    """Le nom d'une zone comme le Minitel l'écrit : en capitales, sans accents."""
    simple = unicodedata.normalize('NFD', titre.replace('’', "'"))
    return ' '.join(''.join(c for c in simple if not unicodedata.combining(c)).upper().split())


def _fichiers(nom):
    return fichiers.chemin('zones', f'{nom}.txt'), fichiers.chemin('zones', f'{nom}.json')


def _version():
    return fichiers.version(*_tous())


def _tous() -> list:
    return [fichiers.chemin('monde.json'), *(f for nom in _fiches() for f in _fichiers(nom))]


def lister() -> dict:
    textes, zones = fichiers.lire_textes(), []

    def nommer(lieu):
        return textes[f"lieu.{lieu['texte']}"]['nom'].capitalize()
    for nom, fiche in _fiches().items():
        zones.append({
            'nom': nom, 'titre': _titre(nom, textes), 'place': fiche['place'],
            'plan': _fichiers(nom)[0].read_text('ascii').splitlines(),
            **fichiers.lire_json('zones', f'{nom}.json'), 'arbres': fiche.get('arbres', False),
            'village': _est_village(fiche),
            'lieux': {signe: nommer(lieu) for signe, lieu in fiche['lieux'].items()}})
    pris = sorted({section.partition('.')[2] for section in textes.sections()
                   if section.startswith('lieu.')} | {z['nom'] for z in zones})
    return {'zones': zones, 'niveaux': NIVEAUX, 'pris': pris,
            'version': _version()}


def _titre(nom, textes) -> str:
    """Les catacombes n'ont pas de nom à elles : le jeu y montre celui de chaque sol."""
    return (textes[f'lieu.{nom}']['nom'] if f'lieu.{nom}' in textes else nom).capitalize()


def habitants() -> list:
    """Ceux qu'on peut placer sur une carte."""
    textes, monstres = fichiers.lire_textes(), fichiers.lire_json('monstres.json')
    lettres = {cle: modele.lettre for cle, modele in PERSONNAGES.items()
               if modele.dialogue and cle not in _arrivants()}
    lettres.update({cle: fiche['lettre'] for cle, fiche in monstres.items()})
    resultat = []
    for cle, lettre in lettres.items():
        nom = textes[f'personnage.{cle}']['nom'] if cle in monstres else PERSONNAGES[cle].nom
        resultat.append({'cle': cle, 'nom': nom[0].upper() + nom[1:], 'lettre': lettre})
    return resultat


def _choix():
    return ((cle, choix) for cle, modele in PERSONNAGES.items()
            for replique in modele.dialogue.values() for choix in replique.choix)


def _arrivants() -> set:
    """Ceux qui n'existent qu'une fois installés : le jeu les place lui-même."""
    return {PERSONNAGES[cle].devient for cle, choix in _choix() if choix.rejoint}


# ----------------------------------------------------------------------
# Vérifier
# ----------------------------------------------------------------------

def _lisible(zones):
    """Refuse ce que la page n'envoie jamais ; la suite peut s'y fier."""
    if not (isinstance(zones, list) and all(isinstance(z, dict) and set(z) == CHAMPS for z in zones)
            and all(isinstance(z['nom'], str) and fichiers.NOM.fullmatch(z['nom'])
                    and isinstance(z['titre'], str) and type(z['arbres']) is type(z['village']) is bool
                    for z in zones)
            and len({z['nom'] for z in zones}) == len(zones)):
        raise Refus('Zones illisibles.')
    for z in zones:
        plan, place = z['plan'], z['place']
        if not (isinstance(plan, list) and plan and all(isinstance(r, str) for r in plan)):
            raise Refus('Plan illisible.')
        largeur, hauteur = len(plan[0]), len(plan)
        if ({len(r) for r in plan} != {largeur} or not largeur or largeur % ECRAN_L or hauteur % ECRAN_H
                or largeur // ECRAN_L * (hauteur // ECRAN_H) > ECRANS_MAXIMUM):
            raise Refus(f'Une zone est faite d\'écrans entiers de {ECRAN_L} × {ECRAN_H} cases, '
                        f'{ECRANS_MAXIMUM} au plus.')
        if not (isinstance(place, list) and len(place) == 3 and all(type(n) is int for n in place)
                and max(map(abs, place[:2])) <= LOIN and abs(place[2]) <= NIVEAUX):
            raise Refus('Cette zone est trop loin.')


def _assembler(zones):
    """Toutes les cases du monde, la zone de chaque écran, et les écrans pris deux fois."""
    cases, ecrans, doubles = {}, {}, []
    for z in zones:
        colonne, rangee, niveau = z['place']
        for r in range(len(z['plan']) // ECRAN_H):
            for c in range(len(z['plan'][0]) // ECRAN_L):
                bloc = [ligne[c * ECRAN_L:(c + 1) * ECRAN_L]
                        for ligne in z['plan'][r * ECRAN_H:(r + 1) * ECRAN_H]]
                blanches = sum(ligne.count(' ') for ligne in bloc)
                if blanches == ECRAN_L * ECRAN_H:
                    continue
                if blanches:
                    raise Refus("Un écran d'une zone ne peut pas avoir de case blanche.")
                ecran = colonne + c, rangee + r, niveau
                if ecran in ecrans:
                    doubles.append((ecran[0] * ECRAN_L, ecran[1] * ECRAN_H, niveau))
                    continue
                ecrans[ecran] = z['nom']
                cases.update(((ecran[0] * ECRAN_L + x, ecran[1] * ECRAN_H + y, niveau), case)
                             for y, ligne in enumerate(bloc) for x, case in enumerate(ligne))
        if z['nom'] not in ecrans.values() and not doubles:
            raise Refus('Une zone a au moins un écran.')
    return cases, ecrans, doubles


def _zone_de(ecrans, case):
    x, y, niveau = case
    return ecrans.get((x // ECRAN_L, y // ECRAN_H, niveau))


def _en_face(cases, case):
    """L'autre bout de cet escalier, ou None."""
    x, y, niveau = case
    sens = ESCALIERS[cases[case]]
    autre = x, y, niveau + sens
    return autre if ESCALIERS.get(cases.get(autre)) == -sens else None


def atteintes(cases, depart, fermees=frozenset()) -> set:
    """Les cases où l'on peut aller depuis `depart` ; `fermees` : cases infranchissables."""
    file, vues = deque([depart]), {depart}
    while file:
        x, y, n = ici = file.popleft()
        voisins = [((x + dx, y + dy, n), (dx, dy)) for dx, dy in VOISINS]
        if cases[ici] in ESCALIERS and (autre := _en_face(cases, ici)):
            voisins.append((autre, None))
        for suivante, pas in voisins:
            case = cases.get(suivante)
            if (suivante not in vues and case is not None and case not in OBSTACLES
                    and suivante not in fermees and VERROUS.get(case, pas) == pas):
                vues.add(suivante)
                file.append(suivante)
    return vues


def verifier(zones) -> dict:
    """Erreurs (le jeu planterait), alertes (à regarder) et ce qui va bien."""
    erreurs, alertes, bien = [], [], []

    def signaler(ou, texte, cases=()):
        ou.append({'texte': texte, 'cases': [list(case) for case in cases]})

    _lisible(zones)
    cases, ecrans, doubles = _assembler(zones)
    if doubles:
        signaler(erreurs, 'Deux zones sont au même endroit.', doubles)
    titres = {z['nom']: z['titre'] for z in zones}
    fiches = _fiches()
    lieux = {nom: set(fiches.get(nom, _neuve(nom))['lieux']) for nom in titres}
    for z in zones:
        nom = _affichable(z['titre'])
        if not (nom.isascii() and nom.isprintable() and 1 <= len(nom) <= NOM_MAXIMUM):
            signaler(erreurs, f"« {z['titre']} » : le nom d'une zone fait de 1 à {NOM_MAXIMUM} "
                              "lettres, chiffres ou signes simples.")
    for qui, choix in _choix():
        if choix.rejoint and choix.rejoint not in titres:
            signaler(erreurs, f"{PERSONNAGES[qui].nom.capitalize()} doit venir habiter dans une zone "
                              "qui n'existe plus.")
    trouver = {}
    for case, signe in sorted(cases.items(), key=lambda c: (c[0][2], c[0][1], c[0][0])):
        trouver.setdefault(signe, []).append(case)

    inconnues = [case for case, signe in cases.items()
                 if signe not in SIGNES and signe not in lieux[_zone_de(ecrans, case)]]
    if inconnues:
        signaler(erreurs, "Ce sol n'existe pas dans cette zone.", inconnues)
    departs = trouver.get(DEPART, [])
    if len(departs) != 1:
        signaler(erreurs, 'Il faut un départ, et un seul.', departs)
    monstres = fichiers.lire_json('monstres.json')
    donneurs, portes = _verifier_contenus(zones, monstres, titres, erreurs, alertes, signaler)
    if erreurs:
        return {'erreurs': erreurs, 'alertes': alertes, 'bien': bien}

    vues = atteintes(cases, departs[0])
    perdues = [case for case, signe in cases.items() if signe not in OBSTACLES and case not in vues]
    if perdues:
        signaler(alertes, "On ne peut pas aller jusqu'ici.", perdues)
    else:
        signaler(bien, 'On peut aller partout.')
    seuls = [case for signe in ESCALIERS for case in trouver.get(signe, []) if not _en_face(cases, case)]
    if seuls:
        signaler(alertes, "Cet escalier n'a pas d'autre bout, au même endroit de l'autre niveau.", seuls)
    elif any(signe in trouver for signe in ESCALIERS):
        signaler(bien, 'Les escaliers se répondent.')
    _verifier_bords(cases, ecrans, titres, lieux, alertes, bien, signaler)
    _verifier_portes(cases, departs[0], portes, donneurs, alertes, bien, signaler)
    return {'erreurs': erreurs, 'alertes': alertes, 'bien': bien}


def _verifier_portes(cases, depart, portes, donneurs, alertes, bien, signaler):
    """Peut-on avoir l'objet de chaque porte avant d'y arriver ? Un objet en ouvre d'autres."""
    if not portes:
        return
    heros = Heros(0, 0)

    def fermees(sur) -> set:
        """Ce qui reste fermé quand on ne compte que ce qu'on trouve `sur`ement, ou non."""
        reste = {case: objet for case, objet in portes.items() if not heros.possede(objet)}
        while reste:
            vues = atteintes(cases, depart, set(reste))
            ouvertes = {case for case, objet in reste.items()
                        if any(ou in vues and (certain or not sur) for ou, certain in donneurs.get(objet, ()))}
            if not ouvertes:
                break
            reste = {case: objet for case, objet in reste.items() if case not in ouvertes}
        return set(reste)
    jamais = fermees(False)
    peut_etre = fermees(True) - jamais
    if jamais:
        signaler(alertes, "On ne trouve nulle part l'objet qui ouvre cette porte, avant d'y arriver.", jamais)
    if peut_etre:
        signaler(alertes, "L'objet qui ouvre cette porte peut ne jamais tomber.", peut_etre)
    if not jamais | peut_etre:
        signaler(bien, "On trouve de quoi ouvrir chaque porte.")


def _verifier_contenus(zones, monstres, titres, erreurs, alertes, signaler) -> tuple:
    """Coffres, habitants et portes de chaque zone. Retourne {objet: [(case où on le trouve,
    à coup sûr ?)]} et {porte: objet qu'elle demande}."""
    connues, donneurs, places, portes = {h['cle'] for h in habitants()}, {}, {}, {}
    porteurs = {qui: fiche['butin'] for qui, fiche in monstres.items() if fiche.get('butin')}
    porteurs.update({qui: porteurs[modele.devient] for qui, modele in PERSONNAGES.items()
                     if modele.devient in porteurs})
    for z in zones:
        colonne, rangee, niveau = z['place']

        def poses(signe):
            return [(colonne * ECRAN_L + x, rangee * ECRAN_H + y, niveau)
                    for y, ligne in enumerate(z['plan']) for x, case in enumerate(ligne) if case == signe]
        coffres = poses(COFFRE)
        if len(coffres) != len(z['coffres']):
            signaler(erreurs, 'Chaque coffre doit avoir un contenu.', coffres)
        for case, (objet, nombre) in zip(coffres, z['coffres']):
            donneurs.setdefault(objet, []).append((case, True))
            if objet != OR and objet not in OBJETS:
                signaler(erreurs, 'Ce coffre contient un objet inconnu.', [case])
            if type(nombre) is not int or not 1 <= nombre <= (999 if objet == OR else 9):
                signaler(erreurs, "De 1 à 9 objets, ou de 1 à 999 pièces d'or.", [case])
        postes = poses(PERSONNAGE)
        if len(postes) != len(z['personnages']) or not set(z['personnages']) <= connues:
            signaler(erreurs, 'Chaque personnage doit être choisi dans la liste.', postes)
        for case, qui in zip(postes, z['personnages']):
            places.setdefault(qui, []).append(case)
            for objet, chance in porteurs.get(qui, ()):
                donneurs.setdefault(objet, []).append((case, chance == 100))
            for objet in PERSONNAGES[qui].articles if qui in PERSONNAGES else ():
                donneurs.setdefault(objet, []).append((case, True))
        attendus = {PERSONNAGES[qui].devient for qui, choix in _choix() if choix.rejoint == z['nom']}
        if len(poses(PLACE)) < len(attendus):
            signaler(erreurs, f"{titres[z['nom']]} : il faut {len(attendus)} place(s) d'habitant à venir, "
                              "pour ceux qui s'installent ici.", poses(PLACE))
        serrures = poses(SERRURE)
        if len(serrures) != len(z['cles']):
            signaler(erreurs, "Chaque porte à clé doit demander un objet.", serrures)
        for case, objet in zip(serrures, z['cles']):
            portes[case] = objet
            if objet not in OBJETS:
                signaler(erreurs, "Choisis l'objet qui ouvre cette porte.", [case])
    for qui, cases in places.items():
        if len(cases) > 1 and qui in PERSONNAGES and PERSONNAGES[qui].dialogue:
            signaler(alertes, 'Le même habitant est placé deux fois.', cases)
    return donneurs, portes


def _verifier_bords(cases, ecrans, titres, lieux, alertes, bien, signaler):
    """Un chemin qui sort d'une zone doit continuer dans celle d'à côté."""
    sols = set().union(*lieux.values()) | {CHEMIN, BLE, PONT}
    dessinees = {_zone_de(ecrans, case) for case, signe in cases.items() if signe in sols}
    passants = sols | {PORTE, PERSONNAGE, PLACE, DEPART, *ESCALIERS}
    coupees, a_venir = [], set()
    for case, signe in cases.items():
        x, y, n = case
        if signe not in passants or 0 < x % ECRAN_L < ECRAN_L - 1 and 0 < y % ECRAN_H < ECRAN_H - 1:
            continue
        for dx, dy in VOISINS:
            autre = x + dx, y + dy, n
            zone = _zone_de(ecrans, autre)
            if zone == _zone_de(ecrans, case) or cases.get(autre) in passants:
                continue
            if zone and zone not in dessinees:
                a_venir.add(titres[zone])
            else:
                coupees.append(case)
    if coupees:
        signaler(alertes, "Ce passage ne continue pas de l'autre côté.", coupees)
    if a_venir:
        signaler(bien, f"Fermé tant que ce n'est pas dessiné : {', '.join(sorted(a_venir))}.")


# ----------------------------------------------------------------------
# Enregistrer
# ----------------------------------------------------------------------

def enregistrer(zones, version):
    if erreurs := verifier(zones)['erreurs']:
        raise Refus(*(erreur['texte'] for erreur in erreurs))
    fichiers.verifier_version(version, *_tous())
    langue = fichiers.chemin('langues', 'fr.ini')
    textes, source = fichiers.lire_textes(), langue.read_text(encoding='utf8')
    avant, fiches, contenus = _fiches(), {}, {}
    for z in zones:
        nom, titre = z['nom'], _affichable(z['titre'])
        neuve = nom not in avant
        if neuve and f'lieu.{nom}' in textes:
            raise Refus(f'Le nom « {nom} » sert déjà.')
        if neuve or f'lieu.{nom}' in textes and titre != _affichable(_titre(nom, textes)):
            source = fichiers.changer_texte(source, f'lieu.{nom}', 'nom', titre)
        fiches[nom] = _fiche(avant.get(nom, _neuve(nom)), z)
        plan, contenu = _fichiers(nom)
        contenus[plan] = '\n'.join(z['plan']) + '\n'
        contenus[contenu] = fichiers.en_json({
            'coffres': z['coffres'], 'personnages': z['personnages'],
            'cles': z['cles']}) + '\n'
    gardes = _textes_de(fiches)
    for nom in avant.keys() - fiches.keys():
        contenus.update(dict.fromkeys(_fichiers(nom)))
        for texte in _textes_de({nom: avant[nom]}) - gardes:
            source = fichiers.retirer_section(source, f'lieu.{texte}')
    contenus[langue] = source
    contenus[fichiers.chemin('monde.json')] = '{\n' + ',\n'.join(     # une zone par ligne
        f'  {json.dumps(nom)}: {json.dumps(fiche, ensure_ascii=False)}'
        for nom, fiche in fiches.items()) + '\n}\n'
    fichiers.ecrire({fichier: texte for fichier, texte in contenus.items()
                     if texte is None or not fichier.exists()
                     or fichier.read_text(encoding='utf8') != texte})


def _textes_de(fiches) -> set:
    return {lieu['texte'] for fiche in fiches.values() for lieu in fiche['lieux'].values()} | set(fiches)


def _fiche(avant, z) -> dict:
    """Ce que monde.json dit de cette zone. Ce qui est habituel n'y est pas écrit."""
    sombre, abri = avant.get('sombre', True), avant.get('abri', False)
    if z['village'] != _est_village(avant):
        sombre, abri = not z['village'], z['village']
    return {'place': z['place'], **({} if sombre else {'sombre': False}),
            **({'mer': True} if avant.get('mer') else {}),
            **({'arbres': True} if z['arbres'] else {}), **({'abri': True} if abri else {}),
            'lieux': avant['lieux']}
