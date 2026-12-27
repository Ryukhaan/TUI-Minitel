#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests du jeu : python -m unittest minitel.test.testdonjon"""

import ast
import json
import random
import re
import tempfile
import textwrap
import unittest
from collections import Counter, deque
from dataclasses import replace
from pathlib import Path
from unittest import mock

from minitel.apps.donjon import jeu
from minitel.apps.donjon.contenu import textes
from minitel.apps.donjon.ecrans import combat as ecran_combat
from minitel.apps.donjon.contenu.fiches import TRAITS, Competence, Employable, Objet, Piece
from minitel.apps.donjon.contenu.monde import ECRAN_H, ECRAN_L, MONDE
from minitel.apps.donjon.contenu.objets import OBJETS
from minitel.apps.donjon.contenu.personnages import (BRAS1, BRAS2, CARACTERISTIQUES, CONFIANT,
                                                     CORPS, HOSTILE, JAMBES, Membre,
                                                     MEFIANT, PERSONNAGES, TETE, VISIBILITES, decoupe)
from minitel.apps.donjon.ecrans.carte import EcranCarte
from minitel.apps.donjon.ecrans.coins import LARGEUR_LIEU, LIGNES_ANNONCE
from minitel.apps.donjon.ecrans.combat import EcranCombat
from minitel.apps.donjon.ecrans.dessin import DESSINS, briser, image
from minitel.apps.donjon.ecrans.equipement import (LARGEUR_CHIFFRES, LARGEUR_DETAIL, LIGNES_DETAIL,
                                                    EcranEquipement, chiffres)
from minitel.apps.donjon.ecrans.face import ARTICLES, LARGEUR_ARTICLE, LARGEUR_TEXTE, EcranFace
from minitel.apps.donjon.ecrans.portrait import DESCENTE, RANGEES_FACE
from minitel.apps.donjon.ecrans.titre import EcranTitre
from minitel.apps.donjon.regles import sauvegarde
from minitel.apps.donjon.regles.combat import Combat
from minitel.apps.donjon.regles.commerce import Boutique
from minitel.apps.donjon.regles.deplacement import remarque
from minitel.apps.donjon.regles.dialogue import Dialogue
from minitel.apps.donjon.regles.lumiere import COUT_BRASERO, TORCHE_NEUVE, feux
from minitel.apps.donjon.regles.effets import EFFETS
from minitel.apps.donjon.regles.partie import Partie
from minitel.apps.donjon.regles.personnage import Personnage
from minitel.apps.donjon.regles.zone import (ESCALIERS, PORTE, SERRURE, SOLS, TRAVERSABLES,
                                              VERROUS, ailleurs)
from minitel.simulateur.ecran import dessiner
from minitel.test.testessai import FauxMinitel
from minitel.tui.buffer import MinitelBuffer
from minitel.tui.encoder import MinitelEncoder
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.scene.manager import SceneManager

PAS = {'z': (0, -1), 's': (0, 1), 'q': (-1, 0), 'd': (1, 0)}
# Octets envoyés en 1,65 s, la plus longue attente notée « acceptable »
LIMITE_LIEU = 792
REPERES = range(2, 16)     # rangées où l'éditeur pose les repères d'un monstre
LARGEUR_NOM = 12           # d'un monstre, pour que ses messages tiennent sous son nom


def chemin(partie, but):
    """Touches menant de la position du héros à la case `but`, ou None."""
    zone, depart = partie.zone, (partie.heros.x, partie.heros.y)
    if but == depart:
        return []
    venu, file = {depart: None}, deque([depart])
    while file:
        x, y = file.popleft()
        for touche, (dx, dy) in PAS.items():
            suivant = x + dx, y + dy
            case = zone.case(*suivant)
            if suivant in venu:
                continue
            if suivant == but or (case in SOLS or case == '+'
                                  or VERROUS.get(case) == (dx, dy)):
                venu[suivant] = (x, y), touche
                if suivant == but:
                    touches = []
                    while venu[but]:
                        but, touche = venu[but]
                        touches.append(touche)
                    return touches[::-1]
                file.append(suivant)
    return None


def sorties(partie, zone=None) -> list:
    """Où la zone touche une autre : (case, pas pour la quitter ou None, zone d'arrivée)."""
    zone, trouvees = zone or partie.zone, []
    for x, y in sorted(zone.toutes()):
        case = zone.case(x, y)
        if case in ESCALIERS and (arrivee := partie._escalier(x, y, case) if zone is partie.zone
                                  else ailleurs(partie.zones.values(), zone, x, y, ESCALIERS[case])):
            trouvees.append(((x, y), None, arrivee[0].nom))
        elif case in TRAVERSABLES:
            for touche, (dx, dy) in PAS.items():
                voisine = zone.case(x + dx, y + dy) == ' ' and ailleurs(
                    partie.zones.values(), zone, x + dx, y + dy)
                if voisine and voisine[0].case(*voisine[1:]) in TRAVERSABLES:
                    trouvees.append(((x, y), touche, voisine[0].nom))
    return trouvees


def aller(partie, zone, jouer=None):
    """Marche jusque dans cette zone voisine."""
    jouer = jouer or (lambda t: partie.deplacer(*PAS[t]))
    but, sortie = next((case, pas) for case, pas, nom in sorties(partie)
                       if nom == zone and chemin(partie, case) is not None)
    touches = chemin(partie, but) + ([sortie] if sortie else [])
    if not touches:       # déjà sur l'escalier : un pas à côté, puis on y revient
        x, y = but
        pas = next(t for t, (dx, dy) in PAS.items() if partie.zone.case(x + dx, y + dy) in SOLS)
        touches = [pas, {'z': 's', 's': 'z', 'q': 'd', 'd': 'q'}[pas]]
    for touche in touches:
        jouer(touche)


def arriver(partie, zone, depuis):
    """Pose le héros là où l'on entre dans cette zone depuis une autre."""
    partie.zone = partie.zones[zone]
    partie.heros.x, partie.heros.y = next(case for case, _, nom in sorties(partie) if nom == depuis)
    partie.lieu = partie.zone.lieu_en(partie.heros.x, partie.heros.y)
    partie.eclairer()


def salle(partie, nom):
    """Fait de cette zone une grande salle vide, quelle que soit sa carte dans le jeu."""
    zone = partie.zone = partie.zones[nom]
    zone.cases = [list('#' * ECRAN_L)] + [list('#' + '.' * (ECRAN_L - 2) + '#')
                                          for _ in range(ECRAN_H - 2)] + [list('#' * ECRAN_L)]
    zone.vues, zone.coffres, zone.sol = set(), {}, {}
    zone.personnages.clear()
    partie.feux[zone] = {}
    partie.heros.x, partie.heros.y = 3, 3
    return zone


def refaire(partie) -> Partie:
    """La même, enregistrée puis reprise, sans toucher au fichier."""
    return sauvegarde.relire(json.loads(json.dumps(sauvegarde.decrire(partie))))


def partie_deserte():
    """Une partie sans personne sur les chemins."""
    partie = Partie(random.Random(3))
    for zone in partie.zones.values():
        zone.personnages.clear()
    return partie


def plaine_d_essai():
    """Une partie dans une plaine qui ne change pas quand on retouche celle du jeu."""
    partie = partie_deserte()
    plaine = partie.zones['plaine']
    plan = Path(__file__).with_name('plaine.txt').read_text(encoding='ascii')
    plaine.cases = [list(rangee) for rangee in plan.splitlines()]
    partie.feux[plaine] = feux(plaine)
    partie.zone, partie.heros.x, partie.heros.y = plaine, 7, 21
    partie.eclairer()
    return partie


class TestMonde(unittest.TestCase):

    def test_les_regles_n_affichent_rien(self):
        """contenu/ et regles/ ignorent les écrans et le Minitel."""
        dossier = Path(jeu.__file__).parent
        fichiers = [*dossier.glob('contenu/*.py'), *dossier.glob('regles/*.py')]
        self.assertGreater(len(fichiers), 5)
        for fichier in fichiers:
            importes = set()
            for noeud in ast.walk(ast.parse(fichier.read_text(encoding='utf8'))):
                if isinstance(noeud, ast.Import):
                    importes |= {alias.name for alias in noeud.names}
                elif isinstance(noeud, ast.ImportFrom):
                    importes.add(noeud.module or '')
            for module in importes:
                self.assertFalse(module.startswith(('minitel', 'ecrans', 'jeu')),
                                 (fichier.name, module))

    def test_objets_connus_et_dessines(self):
        for nom, fiche in OBJETS.items():
            points = image(f'icone_{nom}')
            self.assertEqual((len(points), {len(r) for r in points}), (9, {8}), nom)
        self.assertLessEqual(set(filter(None, Partie().heros.raccourcis.values())),
                             set(OBJETS))
        for zone in MONDE.values():
            self.assertLessEqual({nom for nom, _ in zone.coffres}, {'or', *OBJETS})
        for nom, fiche in OBJETS.items():
            self.assertLessEqual(len(fiche.nom), 16)
            self.assertLessEqual(len(fiche.nom) + len(fiche.phrase), 34, nom)
            self.assertLessEqual(len(textwrap.wrap(fiche.detail, LARGEUR_DETAIL)), LIGNES_DETAIL, nom)
            self.assertLessEqual(len(chiffres(fiche)), 2, nom)
            self.assertLessEqual(max(map(len, chiffres(fiche)), default=0), LARGEUR_CHIFFRES)
            self.assertLessEqual(set(fiche.traits), set(TRAITS), nom)
            if isinstance(fiche, Employable):
                self.assertLessEqual(set(fiche.effets), set(EFFETS), nom)

    def test_zones_valides(self):
        partie = Partie()
        for nom, zone in partie.zones.items():
            self.assertEqual({len(r) for r in zone.cases}, {zone.largeur}, nom)
            self.assertEqual((zone.largeur % ECRAN_L, zone.hauteur % ECRAN_H), (0, 0), nom)
            self.assertEqual(len(zone.coffres), len(zone.type.coffres), nom)
            self.assertEqual(len(zone.trouver('C')), len(zone.coffres), nom)
            signes = {c for r in zone.cases for c in r}
            self.assertLessEqual((signes & SOLS) - {':', '=', '"'}, set(zone.type.lieux), nom)
            self.assertLessEqual(signes, TRAVERSABLES | {' ', '#', '%', 'C', 'b', 'B', '~', SERRURE} | set(VERROUS))
            self.assertEqual(bool(zone.trouver(SERRURE)), bool(zone.type.cles), nom)
            self.assertEqual(len(zone.trouver(SERRURE)), len(zone.type.cles), nom)
            self.assertLessEqual(set(zone.type.cles), set(OBJETS), nom)
            for x, y in [case for signe in ESCALIERS for case in zone.trouver(signe)]:
                self.assertTrue(ailleurs(partie.zones.values(), zone, x, y,
                                         ESCALIERS[zone.case(x, y)]), (nom, x, y))
        # Deux zones ne se partagent jamais un écran
        occupes = Counter((colonne + x // ECRAN_L, rangee + y // ECRAN_H, niveau)
                          for zone in partie.zones.values()
                          for colonne, rangee, niveau in [zone.type.place]
                          for y in range(0, zone.hauteur, ECRAN_H)
                          for x in range(0, zone.largeur, ECRAN_L) if zone.case(x, y) != ' ')
        self.assertEqual(set(occupes.values()), {1})

    def test_tout_est_accessible(self):
        """Du départ, verrous et serrures ouverts, on atteint chaque sol et chaque coffre."""
        partie = partie_deserte()
        for zone in partie.zones.values():
            for x, y in [case for signe in (SERRURE, *VERROUS) for case in zone.trouver(signe)]:
                zone.changer(x, y, PORTE)
        a_voir, vues = [(partie.zone, partie.heros.x, partie.heros.y)], set()
        while a_voir:
            zone, x, y = a_voir.pop()
            if zone.nom in vues:
                continue
            vues.add(zone.nom)
            partie.zone, partie.heros.x, partie.heros.y = zone, x, y
            for y, rangee in enumerate(zone.cases):
                for x, case in enumerate(rangee):
                    if case in SOLS | {'C'} and (x, y) != (partie.heros.x, partie.heros.y):
                        self.assertIsNotNone(chemin(partie, (x, y)), (zone.nom, x, y))
            for (x, y), pas, _ in sorties(partie):
                i, j = PAS.get(pas, (0, 0))
                a_voir.append(ailleurs(partie.zones.values(), zone, x + i, y + j,
                                       0 if pas else ESCALIERS[zone.case(x, y)]))
        self.assertEqual(vues, {nom for nom, zone in partie.zones.items() if zone.dessinee})

    def test_textes_et_images_aux_dimensions(self):
        for zone in MONDE.values():
            for lieu in zone.lieux.values():
                self.assertLessEqual(len(lieu.nom), 18, 'en haut de la carte')
                self.assertLessEqual(len(lieu.arrivee), 38)
                if not lieu.image:
                    continue
                points = image(lieu.image)
                self.assertEqual(len(points), 42)
                self.assertIn({len(r) for r in points}, ({52}, {64}))

    def test_boucle_du_monde_et_raccourci(self):
        partie = partie_deserte()
        # Dans l'église, le passage est fermé
        (x, y), = partie.zone.trouver('^')
        self.assertIsNone(chemin(partie, (x, y + 1)))
        for touche in chemin(partie, (x, y - 1)):
            partie.deplacer(*PAS[touche])
        self.assertEqual(partie.lieu.image, 'village')
        partie.deplacer(0, 1)
        self.assertEqual(partie.journal[-1], "Verrouillée de l'autre côté.")
        self.assertFalse(partie.deplacer(0, 1))
        # Par la forêt, la grotte et la crypte, on l'ouvre
        for zone in ('plaine', 'foret', 'grotte', 'catacombes'):
            aller(partie, zone)
            self.assertEqual(partie.zone.nom, zone)
        aller(partie, 'village')
        self.assertEqual(partie.zone.nom, 'village')
        for _ in range(3):
            partie.deplacer(0, -1)
        self.assertIn('Le verrou cède. Un raccourci !', partie.journal)
        self.assertFalse(partie.zone.trouver('v'))
        # Il reste ouvert, dans les deux sens
        aller(partie, 'catacombes')
        self.assertEqual(partie.zone.nom, 'catacombes')
        aller(partie, 'grotte')
        self.assertEqual(partie.zone.nom, 'grotte')

    def test_torche(self):
        partie = partie_deserte()
        aller(partie, 'plaine')
        self.assertEqual(partie.zone.nom, 'plaine')
        self.assertEqual(partie.heros.torche.reste, TORCHE_NEUVE, 'usée au village')
        aller(partie, 'foret')
        self.assertLess(partie.heros.torche.reste, TORCHE_NEUVE)
        for zone in partie.zones.values():
            self.assertEqual(zone.type.sombre, not zone.type.abri, zone.nom)
        partie = partie_deserte()
        salle(partie, 'catacombes')
        partie.eclairer()
        niveaux, vues = [partie.lumiere], [len(partie.eclairees)]
        for i in range(TORCHE_NEUVE + 5):
            sens = 1 if i % 2 else -1
            self.assertTrue(partie.deplacer(sens, 0))
            if partie.lumiere != niveaux[-1]:
                niveaux.append(partie.lumiere)
                vues.append(len(partie.eclairees))
        self.assertEqual(niveaux, [3, 2, 1, 0])
        self.assertEqual(vues, sorted(vues, reverse=True))
        partie.utiliser('r')
        self.assertEqual((partie.lumiere, partie.heros.objets['torche']), (3, 0))
        partie.heros.torche.reste = 0
        partie.utiliser('r')
        self.assertEqual((partie.heros.torche.flamme, partie.journal[-1]), (0, "Torche : vous n'en avez plus."))

    def test_la_mer_se_voit_de_loin(self):
        partie = partie_deserte()
        plaine = partie.zones['plaine']
        eau = set(plaine.trouver('~'))
        self.assertTrue(eau)
        self.assertFalse(plaine.connues, 'une rivière se découvre')
        with mock.patch.dict(MONDE, plaine=replace(plaine.type, mer=True)):
            cote = type(plaine)('plaine')
        self.assertEqual(cote.connues, eau)

    def test_braseros_du_village(self):
        partie = partie_deserte()
        village, foret = partie.zones['village'], partie.zones['foret']
        self.assertTrue(village.trouver('b'))
        self.assertFalse(partie.feux[foret])
        braseros = set().union(*partie.feux[village].values())
        x, y = village.trouver('b')[-1]
        # Tout le village est connu dès le départ, mais la lumière s'arrête comme ailleurs
        self.assertEqual(village.vues, village.toutes())
        self.assertLess(len(partie.eclairees), len(village.toutes()) / 4)
        self.assertEqual(partie.heros.torche.reste, TORCHE_NEUVE)
        self.assertIn((x - 1, y), braseros)
        partie.heros.x, partie.heros.y = x - 1, y
        self.assertFalse(partie.deplacer(1, 0), 'on le contourne')
        sols = [(i, j) for j in range(village.hauteur) for i in range(village.largeur)
                if village.case(i, j) == '.']
        dans_la_rue = [case for case in sols if case in braseros]
        self.assertGreater(len(dans_la_rue), len(sols) / 2)

    def test_passer_d_une_zone_a_l_autre(self):
        partie = partie_deserte()
        for depart, arrivee in (('village', 'plaine'), ('plaine', 'ferme'), ('plaine', 'grotte')):
            arriver(partie, depart, arrivee)
            aller(partie, arrivee)
            self.assertEqual(partie.zone.nom, arrivee)
            c, r, _ = partie.zone.type.place
            ici = c * ECRAN_L + partie.heros.x, r * ECRAN_H + partie.heros.y
            aller(partie, depart)
            c, r, _ = partie.zone.type.place
            la = c * ECRAN_L + partie.heros.x, r * ECRAN_H + partie.heros.y
            # À côté par le bord, au même endroit par un escalier
            self.assertLessEqual(abs(ici[0] - la[0]) + abs(ici[1] - la[1]), 1, arrivee)

    def test_quelqu_un_au_bord_s_ecarte(self):
        partie = partie_deserte()
        arriver(partie, 'plaine', 'village')
        loup = Personnage(PERSONNAGES['loup'], partie.heros.x, partie.heros.y)
        plaine = partie.zone
        plaine.personnages.append(loup)
        arriver(partie, 'village', 'plaine')
        partie.deplacer(0, -1)
        self.assertIs(partie.zone, plaine)
        self.assertNotEqual((loup.x, loup.y), (partie.heros.x, partie.heros.y))
        self.assertIsNone(partie.echange)

    def test_zone_pas_dessinee(self):
        """On s'arrête au bord, et le jeu dit pourquoi, une fois."""
        partie = partie_deserte()
        partie.zone = partie.zones['ferme']
        for zone in partie.zones.values():
            if zone.nom != 'ferme':
                zone.cases = [['#' if c != ' ' else c for c in r] for r in zone.cases]
        partie.heros.x, partie.heros.y = ECRAN_L - 1, 8
        self.assertTrue(partie.deplacer(1, 0))
        self.assertIn(partie.journal[-1], textes.textes('message.barre').values())
        self.assertFalse(partie.deplacer(1, 0), 'dit une seule fois')
        self.assertEqual((partie.zone.nom, partie.heros.x), ('ferme', ECRAN_L - 1))

    def test_ble_et_feux(self):
        partie = plaine_d_essai()
        plaine, heros = partie.zone, partie.heros
        self.assertFalse(plaine.trouver('b'), 'au joueur de les allumer')
        carrefour, = [feu for feu in plaine.trouver('B') if feu[0] == 29]
        plaine.changer(*carrefour, 'b')
        partie.feux[plaine] = feux(plaine)
        self.assertNotIn(carrefour, plaine.vues)
        heros.x, heros.y = 40, 14                  # à onze cases, sur le chemin
        partie.eclairer()
        self.assertIn(carrefour, plaine.vues)
        self.assertNotIn(carrefour, partie.eclairees)
        # Au milieu du blé, on n'est vu que de tout près
        loup = Personnage(PERSONNAGES['loup'], 9, 12)
        heros.x, heros.y = 9, 15
        loup.regard = 0, 1
        self.assertFalse(remarque(plaine, loup, heros))
        loup.y = 14
        self.assertTrue(remarque(plaine, loup, heros))

    def test_rallumer_un_brasero(self):
        # Celui de l'entrée se découvre en quelques pas, et dit comment l'allumer
        partie = plaine_d_essai()
        plaine, heros = partie.zone, partie.heros
        messages = []
        for _ in range(3):
            messages.append(partie.journal[-1])
            partie.deplacer(0, -1)
        self.assertNotIn('brasero', messages[0])
        self.assertIn("Un brasero éteint. E pour l'allumer.", partie.journal)
        x, y = plaine.trouver('B')[-1]
        heros.x, heros.y = x - 1, y
        heros.torche.reste = COUT_BRASERO
        self.assertTrue(partie.deplacer(1, 0))
        self.assertEqual((plaine.case(x, y), heros.torche.reste), ('B', COUT_BRASERO))
        heros.torche.reste = TORCHE_NEUVE
        self.assertTrue(partie.deplacer(1, 0))
        self.assertEqual((plaine.case(x, y), heros.torche.reste),
                         ('b', TORCHE_NEUVE - COUT_BRASERO))
        self.assertTrue(partie.illuminee((x - 1, y)))
        self.assertFalse(partie.deplacer(1, 0))
        self.assertEqual((heros.x, heros.y), (x - 1, y))

    def test_potion(self):
        partie = partie_deserte()
        partie.heros.vie = 160
        partie.utiliser('t')
        self.assertEqual((partie.heros.vie, partie.heros.objets['potion']), (200, 0))
        partie.utiliser('t')
        self.assertEqual(partie.journal[-1], "Potion : vous n'en avez plus.")

    def test_ether(self):
        partie = partie_deserte()
        heros = partie.heros
        heros.objets['ether'] = 2
        partie.utiliser('f')
        self.assertEqual((heros.objets['ether'], partie.annonce), (2, 'Votre esprit est déjà clair.'))
        heros.mana = 10
        partie.utiliser('f')
        self.assertEqual((heros.objets['ether'], heros.mana), (1, 60))
        partie.utiliser('f')
        self.assertEqual((heros.objets['ether'], heros.mana), (0, heros.mana_max))

    def test_agir(self):
        """E : ce qui est devant le héros, ou à défaut à côté."""
        partie = partie_deserte()
        foret, heros = salle(partie, 'foret'), partie.heros
        self.assertTrue(partie.agir())
        self.assertEqual((partie.annonce, heros.x, heros.y), ('Rien à faire ici.', 3, 3))
        foret.changer(3, 2, 'B')
        foret.changer(4, 3, 'C')
        foret.coffres[4, 3] = 'potion', 1
        heros.regard = 0, -1
        partie.agir()
        self.assertEqual((foret.case(3, 2), foret.case(4, 3)), ('b', 'C'))
        partie.agir()                         # plus rien devant : le coffre, à côté
        self.assertEqual((foret.case(4, 3), heros.objets['potion']), ('.', 2))
        foret.personnages.append(Personnage(PERSONNAGES['maire'], 3, 4))
        partie.agir()
        self.assertIsInstance(partie.echange, Dialogue)
        self.assertEqual((heros.x, heros.y), (3, 3))

    def test_lumiere_ronde(self):
        """Une case est plus haute que large : il en faut moins en hauteur."""
        partie = partie_deserte()
        salle(partie, 'foret')
        partie.heros.x, partie.heros.y = 20, 7
        partie.eclairer()
        largeur = max(x for x, _ in partie.eclairees) - 20
        hauteur = max(y for _, y in partie.eclairees) - 7
        self.assertEqual((largeur, hauteur), (5, 4))
        self.assertGreater(sum(y == 11 for _, y in partie.eclairees), 3, 'pas de pointe')

    def test_coffre(self):
        partie = partie_deserte()
        x, y = partie.zone.trouver('C')[0]
        contenu, nombre = partie.zone.coffres[x, y]
        avant = partie.heros.objets[contenu]
        touches = chemin(partie, (x, y))
        for touche in touches:
            partie.deplacer(*PAS[touche])
        self.assertEqual(partie.heros.objets[contenu], avant + nombre)
        self.assertNotEqual((partie.heros.x, partie.heros.y), (x, y))
        self.assertTrue(partie.deplacer(*PAS[touches[-1]]))
        self.assertEqual((partie.heros.x, partie.heros.y), (x, y))


class TestTextes(unittest.TestCase):

    dossier = Path(jeu.__file__).parent

    def test_aucun_texte_dans_le_code(self):
        """Une phrase ou un mot accentué va dans contenu/langues/."""
        cles = {'tête', 'méfiant'}            # des clés, jamais affichées telles quelles
        for fichier in [*self.dossier.glob('regles/*.py'), *self.dossier.glob('ecrans/*.py'),
                        *self.dossier.glob('contenu/*.py')]:
            arbre = ast.parse(fichier.read_text(encoding='utf8'))
            docs = {id(n.value) for n in ast.walk(arbre) if isinstance(n, ast.Expr)}
            for noeud in ast.walk(arbre):
                if (isinstance(noeud, ast.Constant) and isinstance(noeud.value, str)
                        and id(noeud) not in docs and noeud.value not in cles
                        and not noeud.value.startswith('main ')):
                    self.assertNotRegex(noeud.value, r'[a-zà-ÿ]{2,} [a-zà-ÿ]|[à-ÿ]',
                                        (fichier.name, noeud.lineno))

    def test_langues_completes(self):
        """Mêmes noms et mêmes accolades dans toutes les langues."""
        fr = textes.lire('fr')
        for fichier in textes.LANGUES.glob('*.ini'):
            autre = textes.lire(fichier.stem)
            for section in autre.sections():
                for nom, valeur in autre[section].items():
                    ou = fichier.name, section, nom
                    self.assertIn(nom, fr[section], ou)
                    self.assertTrue(valeur, ou)
                    self.assertEqual(*(sorted(re.findall(r'{(\w+)}', v))
                                       for v in (valeur, fr[section][nom])), ou)

    def test_messages_assez_courts(self):
        objet = max((fiche.nom for fiche in OBJETS.values()), key=len)
        personne = max((modele.nom for modele in PERSONNAGES.values()), key=len)
        pires = dict(nombre=999, points=200, degats=105, sigle='DEX', niveau=99, effet='-105.',
                     brise='brisées', texte='', note='ferme', prix=99)
        for section in textes._TEXTES:
            if section.startswith('message'):
                for nom, valeur in textes.textes(section).items():
                    for qui in (objet, personne):
                        ligne = valeur.format(nom=qui, **pires)
                        self.assertLessEqual(len(ligne), 38, (section, nom, ligne))
        for nom in ('attaque', 'protege', 'tombe', 'refuse', 'recule'):      # à la place de l'annonce
            ligne = textes.texte(f'message.combat.{nom}', nom='x' * LARGEUR_NOM)
            self.assertLessEqual(len(textwrap.wrap(ligne, LARGEUR_LIEU)), LIGNES_ANNONCE, ligne)

    def test_langue_incomplete(self):
        """Ce qui n'est pas traduit s'affiche en français."""
        with tempfile.TemporaryDirectory() as dossier:
            for nom, contenu in (('fr', '[a]\nun = premier\ndeux = long\n  texte\n'),
                                 ('en', '[a]\nun = first\n')):
                (Path(dossier) / f'{nom}.ini').write_text(contenu, encoding='utf8')
            with mock.patch.object(textes, 'LANGUES', Path(dossier)):
                self.assertEqual(textes.charger('en'), {'a': {'un': 'first', 'deux': 'long texte'}})


class TestSauvegarde(unittest.TestCase):

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        patch = mock.patch.object(sauvegarde, 'FICHIER', Path(dossier.name) / 'donjon.json')
        patch.start()
        self.addCleanup(patch.stop)

    def refaire(self, partie) -> Partie:
        sauvegarde.enregistrer(partie)
        return sauvegarde.reprendre()

    def test_sans_fichier(self):
        self.assertIsNone(sauvegarde.reprendre())

    def test_parties_au_hasard(self):
        """Reprise, la partie est la même, et la suite se déroule pareil."""
        for graine in range(12):
            alea = random.Random(graine)
            partie = Partie(random.Random(graine))
            partie.zone = alea.choice([zone for zone in partie.zones.values() if zone.dessinee])
            partie.heros.x, partie.heros.y = alea.choice(sorted(
                case for case in partie.zone.toutes() if partie.zone.case(*case) == '.'
                and not partie.zone.occupant(*case)))
            partie.lieu = partie.zone.type.lieux['.']
            partie.eclairer()

            def jouer(partie, alea, tours):
                for _ in range(tours):
                    if partie.echange:
                        if isinstance(partie.echange, Combat):
                            if partie.echange.suite:
                                partie.poursuivre()
                            elif alea.random() < .2:
                                partie.echange.employer(alea.choice(('potion', 'epee')), CORPS)
                            else:
                                partie.echange.frapper(alea.choice(list(partie.echange.membres)))
                        elif not partie.echange.revenir():
                            partie.repondre(alea.randrange(3))
                    elif alea.random() < .1:
                        partie.utiliser(alea.choice('efr'))
                    else:
                        partie.deplacer(*alea.choice(list(PAS.values())))
            jouer(partie, alea, 250)
            while partie.echange:
                jouer(partie, alea, 1)
            reprise = self.refaire(partie)
            self.assertEqual(sauvegarde.decrire(reprise), sauvegarde.decrire(partie))
            self.assertEqual(reprise.eclairees, partie.eclairees)
            self.assertEqual(reprise.feux[reprise.zone], partie.feux[partie.zone])
            for suite in (partie, reprise):
                suite.alea = random.Random(99)
                jouer(suite, random.Random(7), 60)
            self.assertEqual(sauvegarde.decrire(reprise), sauvegarde.decrire(partie))

    def test_depouille(self):
        partie = partie_deserte()
        arriver(partie, 'plaine', 'village')
        partie.heros.or_, partie.heros.vie = 40, 0
        partie._constater_la_mort()
        reprise = self.refaire(partie)
        self.assertEqual(reprise.depouille['or'], 40)
        self.assertEqual(reprise.zone.nom, 'village')
        # Une seule chance de la reprendre
        reprise.heros.vie = 0
        reprise._constater_la_mort()
        self.assertFalse(reprise.zones['plaine'].sol)

    def test_zone_modifiee_depuis(self):
        partie = partie_deserte()
        arriver(partie, 'plaine', 'village')
        partie.heros.or_, partie.heros.niveaux['force'] = 7, 6
        partie.zone.poser(3, 3, Counter({'potion': 2, 'or': 5}))
        sauvegarde.enregistrer(partie)
        with mock.patch.dict(MONDE, plaine=replace(MONDE['plaine'], coffres=(('or', 1),) * 3)):
            reprise = sauvegarde.reprendre()
            self.assertEqual(reprise.zone.nom, 'village')
            self.assertEqual((reprise.heros.x, reprise.heros.y), reprise.refuge[1:])
            self.assertTrue(reprise.zones['plaine'].personnages, 'la plaine repart à neuf')
            self.assertFalse(reprise.zones['foret'].personnages, 'pas les autres')
        heros = reprise.heros
        self.assertEqual((heros.or_, heros.niveaux['force'], heros.objets['potion']), (12, 6, 3))

    def test_objet_disparu(self):
        partie = partie_deserte()
        partie.heros.objets['relique'] = 2
        partie.heros.raccourcis['x'] = partie.heros.equipement[TETE] = 'relique'
        heros = self.refaire(partie).heros
        self.assertNotIn('relique', heros.objets)
        self.assertIsNone(heros.raccourcis['x'])
        self.assertIsNone(heros.equipement[TETE])

    def test_anciens_raccourcis(self):
        """Une partie d'avant : la potion était en A, la torche en E et l'épée en R."""
        donnees = sauvegarde.decrire(partie_deserte())
        donnees['heros']['raccourcis'] = {'a': 'potion', 'e': 'torche', 'r': 'epee',
                                          'f': None, 'w': None, 'x': None}
        heros = sauvegarde.relire(donnees).heros
        self.assertEqual({t: n for t, n in heros.touches.items() if n},
                         {'e': 'epee', 'r': 'torche', 't': 'potion'})
        # La version 1, jamais réglée, prend les nouvelles touches ; réglée, elle les garde
        depart = {'t': None, 'f': 'potion', 'w': None, 'x': None, 'v': None}
        for raccourcis, attendu in ((depart, ('potion', 'ether')),
                                    ({**depart, 'w': 'potion', 'f': None}, (None, None))):
            donnees.update(version=1)
            donnees['heros']['raccourcis'] = raccourcis
            heros = sauvegarde.relire(donnees).heros
            self.assertEqual((heros.raccourcis['t'], heros.raccourcis['f']), attendu)

    def test_fichier_illisible(self):
        sauvegarde.enregistrer(partie_deserte())
        entier = sauvegarde.FICHIER.read_text(encoding='utf8')
        for contenu in ('', '[]', '{}', entier[:500], entier.replace('"version": 2', '"version": 0')):
            sauvegarde.FICHIER.write_text(contenu, encoding='utf8')
            self.assertIsNone(sauvegarde.reprendre(), contenu[:20])
            self.assertFalse(sauvegarde.FICHIER.exists())
            mis_de_cote = sauvegarde.FICHIER.with_suffix('.illisible')
            self.assertEqual(mis_de_cote.read_text(encoding='utf8'), contenu)

    def test_ecriture_interrompue(self):
        """L'ancien fichier reste entier si l'écriture du nouveau échoue."""
        sauvegarde.enregistrer(partie_deserte())
        avant = sauvegarde.FICHIER.read_text(encoding='utf8')
        with mock.patch.object(sauvegarde.os, 'fsync', side_effect=OSError):
            self.assertRaises(OSError, sauvegarde.enregistrer, Partie())
        self.assertEqual(sauvegarde.FICHIER.read_text(encoding='utf8'), avant)


class JeuSimule(unittest.TestCase):
    """Le jeu devant un Minitel simulé."""

    desert = True     # personne sur les chemins

    def setUp(self):
        self.minitel = FauxMinitel()
        graphics = object.__new__(Graphics)
        graphics.__init__(self.minitel, buffer=MinitelBuffer(), encoder=MinitelEncoder())
        self.touches = []
        self.remplacer(Graphics, '_instance', graphics)
        self.remplacer(jeu.Donjon, '_partie', None)
        dossier = tempfile.TemporaryDirectory()     # jamais la vraie sauvegarde
        self.addCleanup(dossier.cleanup)
        self.remplacer(sauvegarde, 'FICHIER', Path(dossier.name) / 'jeu' / 'donjon.json')
        self.remplacer(ecran_combat, 'PAUSE', 0)
        self.remplacer(KeyboardController, 'poll', lambda: (
            False, self.touches.pop(0) if self.touches else None))
        self.scene = jeu.Donjon()
        self.scene.commencer(Partie(), nouvelle=True)
        self.partie = self.scene.partie
        if self.desert:
            for zone in self.partie.zones.values():
                zone.personnages.clear()
        self.carte = self.scene.ecrans[0]
        self.remplacer(SceneManager, '_scene', self.scene)
        self.scene.render()
        self.finir()

    def remplacer(self, cible, nom, valeur):
        patch = mock.patch.object(cible, nom, valeur)
        patch.start()
        self.addCleanup(patch.stop)

    def vue(self):
        """La case montrée en haut à gauche de l'écran."""
        return self.carte.vue[1:]

    def signe(self, qui) -> str:
        """Ce que la carte montre à la place de ce personnage."""
        gauche, haut = self.vue()
        return self.minitel.terminal.texte()[1 + qui.y - haut][qui.x - gauche]

    def outil(self, nom):
        """Ouvre cet écran par le menu, et retourne ce qu'il a coûté."""
        self.touche('m')
        self.scene.ecran.menu.select(list(jeu.OUTILS).index(nom))
        return self.touche(Key.ENTER)

    def finir(self):
        """Laisse se dérouler tout ce qui n'attend pas de touche."""
        while True:
            ecran = self.scene.ecran
            en_cours = bool(getattr(ecran, 'rangees', None)
                            or isinstance(getattr(ecran, '_dessous', ecran), EcranCombat)
                            and self.carte.rangees)
            if self.scene.update():
                self.scene.render()
            elif not en_cours:
                return

    def choisir(self, numero):
        """Valide au curseur la réponse `numero`, à partir de 1."""
        self.scene.ecran.menu.select(numero - 1)
        return self.touche(Key.ENTER)

    def touche(self, touche, finir=True):
        """Frappe une touche et retourne le nombre d'octets envoyés."""
        avant = self.minitel.octets
        self.touches.append(touche)
        if self.scene.update():
            self.scene.render()
        if finir:
            self.finir()
        return self.minitel.octets - avant

    def ecran(self):
        self.assertFalse(self.minitel.terminal.anomalies)
        return dessiner(self.minitel.terminal).tobytes()


class TestJeu(JeuSimule):

    def test_cout_des_pas(self):
        """Limite « fluide » notée par le joueur : 0,25 s, soit 120 octets."""
        alea = random.Random(7)
        for zone in (None, 'catacombes', 'plaine'):
            if zone:
                arriver(self.partie, zone, 'village')
                self.touche(Key.REPETITION)
            couts = []
            for _ in range(300):
                vue = self.vue()
                messages, lieu = len(self.partie.journal), self.partie.lieu
                zone, lumiere = self.partie.zone, self.partie.lumiere
                octets = self.touche(alea.choice('zqsd'))
                if (vue == self.vue()
                        and (messages, lieu) == (len(self.partie.journal), self.partie.lieu)
                        and (zone, lumiere) == (self.partie.zone, self.partie.lumiere)):
                    couts.append(octets)
            couts.sort()
            self.assertLess(couts[len(couts) * 9 // 10], 120)

    def test_cout_d_une_action(self):
        for touche in 'frefre':
            self.assertLess(self.touche(touche), 120)

    def test_baisse_de_la_torche(self):
        salle(self.partie, 'catacombes')
        self.touche('d')
        for part, touche in ((0.6, 'd'), (0.25, 'q'), (0, 'd')):
            self.partie.heros.torche.reste = int(TORCHE_NEUVE * part) + 1
            flamme = self.partie.heros.torche.flamme
            octets = self.touche(touche)
            self.assertEqual(self.partie.heros.torche.flamme, flamme - 1)
            self.assertLess(octets, 240)     # la carte et la flamme seulement
        self.assertIn('Le noir', ''.join(self.minitel.terminal.texte()[20:]))

    def test_l_aide(self):
        avant = self.ecran()
        self.touche(Key.GUIDE)
        self.assertIn('marcher', self.minitel.terminal.texte()[4])
        self.touche(Key.RETOUR)
        self.assertEqual(self.ecran(), avant)

    def test_menu(self):
        avant = self.ecran()
        self.assertLess(self.touche('m'), 300)
        for mot in ('Inventaire', 'Journal', 'Quitter', 'PV'):
            self.assertIn(mot, '\n'.join(self.minitel.terminal.texte()))
        self.touche('d')                      # la carte ne bouge pas dessous
        self.touche('m')
        self.assertEqual(self.ecran(), avant)
        for nom, ecran in jeu.OUTILS.items():
            self.outil(nom)
            self.assertIsInstance(self.scene.ecran, ecran)
            self.touche(Key.RETOUR)
            self.assertIs(self.scene.ecran, self.carte)
            self.assertEqual(self.ecran(), avant, nom)
        self.touche('m')
        self.touche(Key.REPETITION)
        self.assertIn('Inventaire', '\n'.join(self.minitel.terminal.texte()))
        with mock.patch.object(SceneManager, 'return_to_caller') as sortie:
            self.touche('z')                  # la dernière entrée
            self.touche(Key.ENTER)
        sortie.assert_called_once()

    def test_la_vue_ne_cache_jamais_le_heros(self):
        """Elle saute rarement, et jamais d'avant en arrière."""
        for zone in self.partie.zones.values():
            self.partie.zone = zone
            for x in range(0, zone.largeur, ECRAN_L):
                for sens in (1, -1):
                    vues = []
                    for y in range(zone.hauteur)[::sens]:
                        self.partie.heros.x, self.partie.heros.y = x, y
                        self.carte._cadrer()
                        self.assertIn(y - self.vue()[1] + 1, range(4, 20), (zone.nom, y))
                        vues.append(self.vue())
                    self.assertEqual(len([1 for a, b in zip(vues, vues[1:]) if a != b]),
                                     zone.hauteur // ECRAN_H - 1, zone.nom)

    def test_la_carte_n_attend_pas(self):
        """Au pire, une vue nouvelle rend la main en moins de 0,9 s, et finit d'arriver après."""
        # Le plan des tests : celui du jeu peut changer
        plaine = self.partie.zone = self.partie.zones['plaine']
        plaine.cases = plaine_d_essai().zone.cases
        plaine.vues = plaine.toutes()
        self.partie.heros.x, self.partie.heros.y = 7, 21
        self.touche(Key.REPETITION)
        vue, octets = self.vue(), 0
        haut = min((c for c in plaine.toutes() if chemin(self.partie, c)), key=lambda c: c[1])
        for touche in chemin(self.partie, haut):
            octets = self.touche(touche, finir=False)
            if self.vue() != vue:
                break
            self.finir()
        self.assertNotEqual(self.vue(), vue)
        self.assertLess(octets, 432)
        self.assertTrue(self.carte.rangees)
        self.finir()
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran())

    def test_objets_epuises(self):
        vive = lambda x, y: self.minitel.terminal.ecran[y][x - 1].texte == 7
        self.assertEqual((vive(33, 21), vive(33, 22), vive(1, 21)), (True, False, True))
        self.partie.heros.objets.clear()
        self.touche(Key.REPETITION)
        self.assertEqual((vive(33, 21), vive(33, 22), vive(1, 21)), (False, False, False))
        self.assertIn('Potion 0', self.minitel.terminal.texte()[21])

    def test_changer_d_ecran(self):
        """Le nom de la zone en haut, le héros à sa place, et la main rendue vite."""
        for depart, arrivee in (('village', 'plaine'), ('plaine', 'village'), ('plaine', 'foret'),
                                ('plaine', 'grotte'), ('ferme', 'plaine')):
            arriver(self.partie, depart, arrivee)
            self.partie.zones[arrivee].vues |= self.partie.zones[arrivee].toutes()    # au pire
            octets = []
            aller(self.partie, arrivee, lambda t: octets.append(self.touche(t, finir=False)))
            self.assertLess(octets[-1], LIMITE_LIEU // 2, (depart, arrivee))
            self.finir()
            self.assertIn(self.partie.lieu.nom, self.minitel.terminal.texte()[1])
            self.assertEqual(self.signe(self.partie.heros), '@')

    def test_le_message_dure_un_pas(self):
        bas = lambda: ' '.join(' '.join(l[11:29] for l in self.minitel.terminal.texte()[20:]).split())
        self.touche('t')
        self.assertIn("Vous n'etes pas blesse.", bas())
        self.touche('d')
        self.assertEqual(bas().strip('# '), '')
        self.assertIn("Vous n'êtes pas blessé.", self.partie.journal)

    def test_ecran_exact_en_jouant_au_hasard(self):
        alea = random.Random(5)
        zones = set()
        for tour in range(12):
            # Un passage au hasard, puis une errance, en coupant les images
            voisines = [nom for case, _, nom in sorties(self.partie)
                        if chemin(self.partie, case) is not None]
            if voisines:
                aller(self.partie, alea.choice(voisines), lambda t: self.touche(t, False))
            for _ in range(60):
                touche = alea.choices([*'zqsd', *'aertfm', Key.GUIDE, Key.RETOUR],
                                      [8] * 4 + [1] * 6 + [1, 4])[0]
                self.touche(touche, finir=False)
                zones.add(self.partie.zone.nom)
                for _ in range(alea.randrange(6)):
                    self.scene.update()
            del self.scene.ecrans[1:]
            self.finir()
            self.scene.render()
            obtenu = self.ecran()
            self.touche(Key.REPETITION)
            self.assertEqual(obtenu, self.ecran(), tour)
        self.assertGreaterEqual(len(zones), 3)

    def test_echap_ne_quitte_pas(self):
        """Échap et Annulation reviennent en arrière ; seul Sommaire quitte."""
        with mock.patch.object(SceneManager, 'return_to_caller') as sortie:
            self.touche(Key.CANCEL)
            self.assertIs(self.scene.ecran, self.carte)
            for touche in (Key.GUIDE, 'm'):
                self.touche(touche)
                self.assertIsNot(self.scene.ecran, self.carte)
                self.touche(Key.CANCEL)
                self.assertIs(self.scene.ecran, self.carte)
            # Chez la marchande, après deux achats
            self.partie.heros.or_ = 40
            self.partie.echange = Boutique(self.partie, Personnage(PERSONNAGES['marchande'], 0, 0))
            self.scene.ouvrir(EcranFace(self.scene))
            self.finir()
            self.scene.render()
            self.touche(Key.ENTER)
            self.touche(Key.ENTER)
            self.assertEqual(self.partie.heros.or_, 0)
            self.touche(Key.CANCEL)
            self.assertIs(self.scene.ecran, self.carte)
            x, y = self.partie.heros.x, self.partie.heros.y
            self.touche('d'), self.touche('s')
            self.assertNotEqual((x, y), (self.partie.heros.x, self.partie.heros.y))
        sortie.assert_not_called()

    def quitter(self):
        with mock.patch.object(SceneManager, 'return_to_caller') as retour:
            self.touches.append(Key.SOMMAIRE)
            self.scene.update()
        retour.assert_called_once()

    def test_quitter_et_reprendre(self):
        self.touche('d')
        avant = sauvegarde.decrire(self.partie)
        self.quitter()
        self.relancer()
        self.assertIsInstance(self.scene.ecran, EcranTitre)
        self.assertLess(self.minitel.octets - self.avant, 792)
        self.assertIn('Continuer', self.minitel.terminal.texte()[20])
        self.assertIn('VILLAGE', self.minitel.terminal.texte()[20])
        self.touche(Key.ENTER)
        self.assertIsNot(self.scene.partie, self.partie)
        self.assertEqual(sauvegarde.decrire(self.scene.partie), avant)
        self.assertIs(self.scene.ecran, self.scene.ecrans[0], 'sur la carte, sans image')
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran(), 'rien ne reste du titre')

    def relancer(self):
        Graphics.clear()
        Graphics.clear_buffer()
        self.avant = self.minitel.octets
        self.scene = jeu.Donjon()
        self.remplacer(SceneManager, '_scene', self.scene)
        self.scene.render()

    def test_nouvelle_partie(self):
        self.partie.heros.or_ = 77
        self.quitter()
        enregistree = sauvegarde.FICHIER.read_text(encoding='utf8')
        self.relancer()
        self.touche('s')
        self.touche(Key.ENTER)
        self.assertIn('Effacer', self.minitel.terminal.texte()[18])
        for renoncer in (Key.ENTER, Key.RETOUR):     # le curseur est sur « Non »
            self.touche(renoncer)
            self.assertNotIn('Effacer', self.minitel.terminal.texte()[18])
            self.touche('s')
            self.touche(Key.ENTER)
        self.quitter()                               # sans avoir choisi : rien ne change
        self.assertEqual(sauvegarde.FICHIER.read_text(encoding='utf8'), enregistree)
        self.touche('s')
        self.touche(Key.ENTER)
        self.assertIsInstance(self.scene.ecran, EcranCarte)
        self.assertEqual(self.scene.partie.heros.or_, 0)
        self.assertEqual(sauvegarde.reprendre().heros.or_, 0)

    def test_premier_lancement(self):
        sauvegarde.FICHIER.unlink()
        self.relancer()
        ecran = '\n'.join(self.minitel.terminal.texte())
        self.assertNotIn('Continuer', ecran)
        self.quitter()
        self.assertFalse(sauvegarde.FICHIER.exists())
        self.touche(Key.ENTER)
        self.assertTrue(sauvegarde.FICHIER.exists())
        self.assertIsNotNone(self.scene.partie)

    def test_enregistre_a_chaque_etape(self):
        def position():
            heros = json.loads(sauvegarde.FICHIER.read_text(encoding='utf8'))['heros']
            return heros['x'], heros['y'], heros['vie']
        aller(self.partie, 'plaine', self.touche)
        heros = self.partie.heros
        self.assertEqual(self.partie.zone.nom, 'plaine')
        self.assertEqual(position(), (heros.x, heros.y, heros.vie))
        # Un combat : son début, puis sa fin ; le quitter ramène à son début
        gisant = Personnage(PERSONNAGES['gisant'], heros.x, heros.y - 1)
        self.partie.zone.personnages.append(gisant)
        self.touche('z')
        debut = position()
        heros.vie = 50
        self.quitter()
        self.assertEqual(position(), debut)
        reprise = sauvegarde.reprendre()
        self.assertIsNone(reprise.echange)
        self.assertEqual(reprise.heros.vie, debut[2])
        gisant.membres[CORPS] = 1
        self.partie.echange.frapper(CORPS)
        while self.partie.echange:
            self.partie.poursuivre()
        self.scene._suivre_evenements()
        self.assertEqual(position()[2], heros.vie)
        self.assertFalse(sauvegarde.reprendre().zone.personnages)

    def test_enregistrement_impossible(self):
        self.touche('d')
        with mock.patch.object(sauvegarde, 'enregistrer', side_effect=OSError):
            self.quitter()
        self.assertIn("Impossible d'enregistrer", self.partie.journal[-1])
        self.relancer()
        self.touche(Key.ENTER)
        self.assertIs(self.scene.partie, self.partie, 'gardée en mémoire')


class Tirage:
    """Un hasard dont on choisit le résultat."""

    def __init__(self, valeur):
        self.valeur = valeur

    def choice(self, suite):
        return self.valeur if self.valeur in suite else suite[0]


class TestPersonnage(unittest.TestCase):

    def test_tous_ont_la_meme_fiche(self):
        heros, gisant = Partie().heros, Personnage(PERSONNAGES['gisant'])
        for qui in (heros, gisant):
            self.assertEqual(set(qui.niveaux), set(CARACTERISTIQUES))
            self.assertEqual(qui.vie, 200)
        self.assertEqual((heros.attaque, heros.defense, heros.mana_max), ((23, 27), 0, 75))

    def test_la_lecon(self):
        heros = Partie().heros        # force 3
        self.assertFalse(any(heros.apprendre('force', 3) for _ in range(24)))
        self.assertTrue(heros.apprendre('force', 3))
        self.assertEqual(heros.niveaux['force'], 4)
        # Trois niveaux plus bas, 27 fois moins
        self.assertFalse(any(heros.apprendre('force', 1) for _ in range(600)))

    def test_une_egratignure_n_endurcit_pas(self):
        heros = Partie().heros
        self.assertEqual(heros.part_instructive(19), 0)
        self.assertEqual(heros.part_instructive(20), 0.1)

    def test_une_lettre_par_personnage(self):
        # Celui qui s'installe ailleurs reste la même personne
        lettres = [modele.lettre for cle, modele in PERSONNAGES.items() if cle != 'refugie']
        self.assertEqual(len(set(lettres)), len(lettres))

    def test_textes_et_dessins(self):
        for cle, modele in PERSONNAGES.items():
            if modele.dessin:
                points = image(modele.dessin)
                (largeur,), hauteur = {len(r) for r in points}, len(points)
                self.assertEqual((largeur % 2, hauteur % 3), (0, 0), cle)
                if modele.dialogue:
                    self.assertEqual((largeur, hauteur), (32, 42), cle)
                self.assertLessEqual(largeur, 48, cle)
                self.assertLessEqual({attaque.partie for attaque in modele.attaques},
                                     set(modele.membres), cle)
                self.assertEqual(bool(modele.membres), bool(modele.attaques), cle)
                for membre in modele.membres.values():
                    x, y = membre.place or (1, REPERES[0])
                    self.assertLessEqual(len(membre.nom), 11)
                    self.assertTrue(1 <= x < largeur // 2 and y in REPERES, membre)
                for attaque in modele.attaques:
                    self.assertEqual(attaque.annonce.count('*'), 2, 'un mot clé, un seul')
                    annonce = f'{modele.pronom} {attaque.annonce}'.replace('*', '')
                    self.assertLessEqual(len(textwrap.wrap(annonce, LARGEUR_LIEU)), LIGNES_ANNONCE, attaque)
                    self.assertIn(attaque.visibilite, VISIBILITES)
                if modele.attaques:
                    self.assertLessEqual(len(modele.nom), LARGEUR_NOM, cle)
                self.assertLessEqual(hauteur, 42, cle)
            if modele.dialogue:
                self.assertLessEqual({'debut', 'mefiant'}, set(modele.dialogue))
            for replique in modele.dialogue.values():
                lignes = textwrap.wrap(replique.texte, LARGEUR_TEXTE)
                self.assertLessEqual(len(lignes) + len(replique.choix), 12, replique)
                self.assertTrue(replique.choix)
                for choix in replique.choix:
                    self.assertLessEqual(len(choix.texte), LARGEUR_TEXTE - 2, choix)
                    self.assertLessEqual({choix.suite, choix.echec} - {None},
                                         set(modele.dialogue))


class TestEquipement(unittest.TestCase):

    def test_echanger_puis_retirer(self):
        heros = Partie().heros
        heros.prendre('hache')
        self.assertEqual(heros.apercu('hache'), (25, 0))
        heros.porter('hache')
        self.assertEqual((heros.equipement['main droite'], heros.objets['epee'], heros.objets['hache']),
                         ('hache', 1, 0))
        self.assertTrue(heros.retirer('main droite'))
        self.assertEqual((heros.equipement['main droite'], heros.attaque), (None, (16, 18)))

    def test_une_seule_bague(self):
        heros = Partie().heros
        heros.prendre('bague', 2)
        heros.porter('bague')
        heros.porter('bague')
        self.assertEqual((heros.equipement['bague'], heros.objets['bague'], heros.adresse),
                         ('bague', 1, 4))

    def test_sac_plein(self):
        partie = partie_deserte()
        heros = partie.heros
        self.assertTrue(heros.prendre('potion', 8))
        self.assertEqual(len(heros.cases()), 2, 'neuf potions tiennent dans une case')
        self.assertTrue(heros.prendre('hache', 7))
        self.assertFalse(heros.prendre('potion'))
        self.assertTrue(heros.prendre('torche'), 'elle rejoint sa pile')
        partie.retirer('main droite')
        self.assertEqual((heros.equipement['main droite'], partie.journal[-1]),
                         ('epee', 'Votre sac est plein.'))
        heros.porter('hache')                 # un échange reste possible
        self.assertEqual(len(heros.cases()), 9)
        # Le coffre garde ce qui n'entre pas
        zone, place = partie.zone, next(iter(partie.zone.coffres))
        zone.coffres[place] = 'cuir', 1
        partie._ouvrir_coffre(*place)
        self.assertEqual((zone.case(*place), zone.coffres[place]), ('C', ('cuir', 1)))
        heros.objets['hache'] -= 1
        partie._ouvrir_coffre(*place)
        self.assertEqual((heros.objets['cuir'], zone.case(*place) == 'C'), (1, False))

    def test_reprendre_un_sac_trop_plein(self):
        partie = partie_deserte()
        heros = partie.heros
        heros.prendre('hache', 7)
        heros.or_, heros.vie = 5, 0
        x, y, zone = heros.x, heros.y, partie.zone
        partie._constater_la_mort()
        self.assertEqual(heros.equipement['main droite'], 'epee', 'on garde ce qu\'on porte')
        heros.prendre('cuir', 3)
        heros.x, heros.y, partie.zone = x, y, zone
        partie._ramasser()
        self.assertEqual((heros.or_, len(heros.cases())), (5, 9))
        reste = sum(partie.depouille.values())
        self.assertEqual(reste + sum(heros.objets.values()), 9 + 3)
        heros.objets.clear()
        partie._ramasser()
        self.assertEqual((heros.or_, partie.depouille), (5, None))

    def test_poser_et_reprendre(self):
        partie = partie_deserte()
        heros, zone = partie.heros, partie.zone
        depart = heros.x, heros.y
        heros.prendre('potion', 2)
        partie.poser('potion', 3)
        partie.poser('epee', 1, 'main droite')             # directement, même portée
        self.assertEqual((heros.objets['potion'], heros.equipement['main droite']), (0, None))
        self.assertEqual(sum(map(sum, (tas.values() for tas in zone.sol[depart]))), 4)
        pas = next(p for p in PAS.values() if partie.deplacer(*p) and (heros.x, heros.y) != depart)
        heros.prendre('hache', 8)
        partie.deplacer(-pas[0], -pas[1])           # plus de place
        self.assertEqual(partie.journal[-1], 'Sac plein. Au sol : Epée usée.')
        partie.poser('hache', 1)
        partie.poser('hache', 1)
        partie.deplacer(*pas)
        partie.deplacer(-pas[0], -pas[1])
        self.assertEqual((heros.objets['potion'], heros.objets['epee']), (3, 1))
        self.assertEqual(len(heros.cases()), 9)

    def test_une_seule_depouille(self):
        partie = partie_deserte()
        heros = partie.heros
        ou = heros.x, heros.y, partie.zone
        for tour in range(2):
            heros.x, heros.y, partie.zone = ou
            partie.zone.poser(1, 1, Counter({'hache': 1}))     # posée, elle reste
            heros.objets['potion'], heros.vie = tour + 1, 0
            partie._constater_la_mort()
        self.assertEqual(ou[2].sol[ou[:2]], [partie.depouille])
        self.assertEqual((partie.depouille['potion'], len(ou[2].sol[1, 1])), (2, 2))

    def test_objet_important(self):
        cor = Objet(nom='Cor', phrase='', detail='', effets={'soin': 1}, consommable=False,
                    important=True, occasion='carte')
        with mock.patch.dict(OBJETS, cor=cor):
            partie = partie_deserte()
            heros = partie.heros
            heros.prendre('cor')
            self.assertEqual((len(heros.cases()), heros.importants()), (2, ['cor']))
            heros.vie = 20
            self.assertFalse(partie.employer('cor', 'combat'))
            self.assertTrue(partie.employer('cor'))
            self.assertEqual((heros.vie, heros.objets['cor']), (21, 1))
            heros.vie = 0
            partie._constater_la_mort()
            self.assertEqual(+heros.objets, {'cor': 1})

    def test_agrandir_le_sac(self):
        sacoche = Piece(nom='Sacoche', phrase='', detail='', emplacement='corps', traits={'sac': 3})
        with mock.patch.dict(OBJETS, sacoche=sacoche):
            heros = Partie().heros
            heros.prendre('sacoche')
            self.assertTrue(heros.porter('sacoche'))
            self.assertEqual(heros.taille_sac, 12)
            self.assertTrue(heros.prendre('hache', 7))
            self.assertFalse(heros.retirer('corps'), 'le sac déborderait')
            self.assertTrue(heros.prendre('hache', 3))
            self.assertFalse(heros.poser('sacoche', 1, 'corps'))
            self.assertEqual((heros.equipement['corps'], len(heros.cases())), ('sacoche', 12))

    def test_discretion_et_lanterne(self):
        partie = Partie()
        heros = partie.heros
        salle(partie, 'grotte')
        heros.x, heros.y = 10, 7
        partie.eclairer()
        avant = len(partie.eclairees)
        heros.equipement['lampe'] = 'lanterne'
        partie.eclairer()
        self.assertGreater(len(partie.eclairees), avant)

        # À la limite de sa vue, dans la lumière du village
        zone = partie_deserte().zone
        autre = Personnage(PERSONNAGES['gisant'], 0, 0)
        places = [(x, y) for y in range(zone.hauteur) for x in range(zone.largeur)
                  if zone.case(x, y) in SOLS]
        def vu_de():
            total = 0
            for autre.x, autre.y in places:
                for autre.regard in PAS.values():
                    total += remarque(zone, autre, heros)
            return total
        heros.x, heros.y = places[len(places) // 2]
        avant = vu_de()
        heros.equipement['tête'] = 'capuche'
        self.assertLess(vu_de(), avant)


class TestRencontres(unittest.TestCase):

    def setUp(self):
        """Des armes à elles : celles du jeu se règlent dans l'éditeur."""
        parer, fendre = Competence('Parer', adresse=2), Competence('Fendre', facteur=1.5, risque=1.5)
        patch = mock.patch.dict(
            OBJETS, hache=replace(OBJETS['hache'], puissance=(8, 12), competence=fendre),
            epee=replace(OBJETS['epee'], puissance=(8, 12), competence=None),
            bouclier=replace(OBJETS['bouclier'], defense=0, competence=Competence('Brandir', defense=40)),
            cuir=replace(OBJETS['cuir'], defense=5, competence=None),
            dague=replace(OBJETS['epee'], emplacement='main gauche', puissance=(1, 1), competence=parer))
        patch.start()
        self.addCleanup(patch.stop)

    def face_a(self, cle, tirage=0, **options):
        """Le héros au milieu de la forêt, avec quelqu'un en face."""
        partie = partie_deserte()
        partie.alea = Tirage(tirage)
        salle(partie, 'foret')
        autre = Personnage(PERSONNAGES[cle], 5, 3)
        partie.zone.personnages.append(autre)
        partie.echange = (Dialogue if autre.modele.dialogue else Combat)(partie, autre, **options)
        return partie, autre

    @staticmethod
    def repondre(partie, numero):
        """Répond, puis laisse l'autre attaquer si cela tourne mal."""
        change = partie.repondre(numero)
        if isinstance(partie.echange, Combat) and partie.echange.suite:
            partie.poursuivre()
        return change

    def tour(self, partie, geste, menace=None, tirage=0):
        """Joue un tour contre l'attaque que porte `menace`. `geste` : une partie à frapper,
        ou (objet, partie) pour s'en servir."""
        combat = partie.echange
        if menace:
            combat.attaque = next(a for a in combat.autre.modele.attaques if a.partie == menace)
        partie.alea = Tirage(tirage)
        self.assertTrue(combat.employer(*geste) if isinstance(geste, tuple)
                        else combat.frapper(geste), geste)
        marques = combat.marques
        if combat.suite:
            partie.poursuivre()
        return marques

    def test_arreter_une_attaque(self):
        for tirage, vie in ((0, 200), (99, 175)):      # réussi, puis raté
            partie, gisant = self.face_a('gisant')
            partie.heros.equipement['main droite'] = None      # trop faible pour briser
            self.assertEqual(partie.echange.chance(BRAS1), 50)
            mots = self.tour(partie, BRAS1, BRAS1, tirage)[BRAS1]
            self.assertEqual(mots[0], 'trop lent' if tirage else 'paré')
            self.assertLess(gisant.reste(BRAS1), 25, 'blessée dans les deux cas')
            self.assertEqual(partie.heros.vie, vie)
            self.assertEqual(partie.echange.bilan, '-25' if tirage else '')
        # À côté : rien ne dit qu'il fallait viser ailleurs
        self.assertEqual(self.tour(partie, CORPS, BRAS1), {CORPS: ('-16',)})

    def test_briser_emporte_les_attaques(self):
        partie, gisant = self.face_a('gisant')
        gisant.membres[BRAS1] = 1
        partie.echange.attaque = gisant.modele.attaques[0]
        self.assertEqual(partie.echange.chance(BRAS1), 100, 'elle va céder')
        self.assertEqual(self.tour(partie, BRAS1, BRAS1, 99)[BRAS1][0], 'brisé')
        self.assertEqual((partie.heros.vie, gisant.reste(BRAS1)), (200, 0))
        self.assertFalse(partie.echange.frapper(BRAS1))
        gisant.membres.update({BRAS2: 0, JAMBES: 0, TETE: 0})
        partie.echange._choisir_attaque()
        self.assertIsNone(partie.echange.attaque.partie, 'il ne lui reste que son corps')

    def test_tete_et_jambes(self):
        partie, gisant = self.face_a('gisant')
        self.assertEqual(partie.echange.chance(TETE), 30)
        self.assertEqual(self.tour(partie, TETE, BRAS1, 99), {TETE: ('raté',)})
        self.assertEqual(gisant.reste(TETE), 75, 'manqué')
        gisant.membres[JAMBES] = 0
        self.assertEqual(partie.echange.chance(TETE), 100)
        while partie.echange:
            self.tour(partie, TETE, BRAS1)
        self.assertNotIn(gisant, partie.zone.personnages)
        self.assertEqual(partie.heros.or_, 25)

    def test_entraver(self):
        """Les pattes brisées, tout réussit : la tête, et arrêter l'attaque visée."""
        partie, gisant = self.face_a('gisant')
        gisant.membres[JAMBES] = 0
        self.assertEqual([partie.echange.chance(p) for p in (CORPS, TETE, BRAS1, BRAS2)], [100] * 4)
        self.assertEqual(self.tour(partie, BRAS2, BRAS2, 99)[BRAS2][0], 'paré')
        self.assertEqual(partie.heros.vie, 200)

    def test_effet_d_une_partie(self):
        """Un ennemi peut survivre sans tête, ou n'avoir qu'un corps."""
        partie, gisant = self.face_a('gisant')
        combat = partie.echange
        combat.membres = {**combat.membres, TETE: replace(combat.membres[TETE], effet='rien')}
        gisant.membres[TETE] = 1
        combat.frapper(TETE)
        partie.poursuivre()
        self.assertIs(partie.echange, combat)
        self.assertFalse(combat.frapper(TETE))
        modele = replace(gisant.modele, membres={CORPS: gisant.modele.membres[CORPS]},
                         attaques=(replace(gisant.modele.attaques[0], partie=CORPS),))
        partie.echange = Combat(partie, Personnage(modele, 5, 3))
        partie.echange.reculer()
        partie.poursuivre()
        self.assertIsNone(partie.echange)

    def test_brandir(self):
        partie, _ = self.face_a('gisant')
        combat, heros = partie.echange, partie.heros
        heros.equipement.update({'corps': 'cuir', 'main gauche': 'bouclier'})
        self.tour(partie, ('bouclier', CORPS), BRAS2)
        self.assertEqual((heros.vie, combat.bilan), (200 - (70 - 5 - 40), '-25'))
        for _ in range(2):              # pas prêt : le tour n'est pas perdu
            combat.employer('bouclier', CORPS)
            self.assertEqual((combat.avis, combat.suite), ('Brandir : pas encore prêt.', None))
            self.tour(partie, CORPS, BRAS1)
        self.tour(partie, ('bouclier', CORPS), BRAS1)
        self.assertEqual(combat.bilan, 'bloqué')

    def test_parer_et_fendre(self):
        partie, gisant = self.face_a('gisant')
        combat = partie.echange
        combat.attaque = gisant.modele.attaques[1]
        self.assertEqual((combat.chance(BRAS2), combat.chance(BRAS2, OBJETS['dague'])), (10, 20))
        # L'autre main frappe avec sa propre arme
        self.assertFalse(combat.frapper(CORPS, 'main gauche'))
        partie.heros.equipement['main gauche'] = 'dague'
        self.tour(partie, ('dague', CORPS), BRAS2)
        self.assertEqual(gisant.reste(CORPS), 125 - 16)
        self.tour(partie, ('epee', CORPS), BRAS1)
        self.assertEqual(gisant.reste(CORPS), 125 - 16 - 23)
        partie, gisant = self.face_a('gisant')
        partie.heros.equipement['main droite'] = 'hache'
        self.tour(partie, ('hache', CORPS), BRAS2)
        self.assertEqual((gisant.reste(CORPS), partie.heros.vie), (125 - 34, 200 - 105))

    def test_voir_venir(self):
        """Le « ! » dépend de la torche et de l'attaque, jamais du hasard."""
        partie, gisant = self.face_a('gisant')
        combat, torche = partie.echange, partie.heros.torche
        for part, flamme in ((1, 3), (0.5, 2), (0.2, 1), (0, 0)):
            torche.reste = int(TORCHE_NEUVE * part)
            self.assertEqual(partie.lumiere, flamme)
            for attaque in gisant.modele.attaques:
                for visibilite, minimum in VISIBILITES.items():
                    combat.attaque = replace(attaque, visibilite=visibilite)
                    vue = minimum is not None and flamme >= minimum
                    self.assertEqual(combat.alerte, attaque.partie if vue else None)
        torche.reste = TORCHE_NEUVE
        combat.attaque = replace(attaque, visibilite='evidente')
        combat.frapper(CORPS)
        self.assertIsNone(combat.alerte, 'pas pendant la pause')

    def test_un_progres_se_lit_en_combat(self):
        partie, _ = self.face_a('gisant')
        partie.heros.lecons['force'] = 24.9
        partie.echange.frapper(CORPS)
        self.assertIn('FOR', partie.echange.avis)
        partie.poursuivre()
        self.assertIn('FOR', partie.echange.avis, 'encore lisible après la pause')
        partie.echange.frapper(CORPS)
        self.assertEqual(partie.echange.avis, '')

    def test_une_armure_arrete_tout(self):
        partie, gisant = self.face_a('gisant')
        cuirasse = Membre('Corps', 125, (12, 10), defense=99)
        partie.echange.membres = {**partie.echange.membres, CORPS: cuirasse}
        self.assertEqual(self.tour(partie, CORPS, BRAS1), {CORPS: ('glisse',)})
        self.assertEqual(gisant.reste(CORPS), 125)
        self.assertIn("Votre lame glisse sur l'armure.", partie.journal)

    def test_mourir_puis_reprendre_son_sac(self):
        partie, gisant = self.face_a('gisant')
        heros = partie.heros
        heros.or_, heros.vie, gisant.membres[CORPS] = 12, 20, 60
        self.tour(partie, CORPS, BRAS1)
        self.assertEqual((partie.zone.nom, heros.vie, heros.or_), ('village', 200, 0))
        self.assertFalse(+heros.objets)
        self.assertEqual(partie.zones['foret'].personnages[0].reste(CORPS), 125, 'il se remet')
        partie.zones['foret'].personnages.clear()
        partie.zone, heros.x, heros.y = partie.zones['foret'], 2, 3
        partie.deplacer(1, 0)
        self.assertEqual((heros.or_, heros.objets['potion'], partie.depouille), (12, 1, None))

    def test_reculer(self):
        partie, autre = self.face_a('gisant')
        partie.echange.attaque = autre.modele.attaques[0]
        self.assertTrue(partie.echange.reculer())
        partie.poursuivre()
        self.assertIsNone(partie.echange)
        self.assertTrue(autre.alerte and autre.pause)
        self.assertEqual(partie.heros.vie, 175)

    def test_mentir(self):
        """Charisme égal : réussi deux fois sur trois."""
        for tirage, humeur, texte in ((0, CONFIANT, 'maire'), (-1, MEFIANT, 'sot')):
            partie, luna = self.face_a('luna', tirage)
            self.repondre(partie, 1)
            self.assertEqual(luna.humeur, humeur)
            self.assertIn(texte, partie.echange.texte)
            partie.echange.revenir()
            partie.echange = Dialogue(partie, luna)
            self.assertNotIn('Le maire m\'envoie', [o.texte for o in partie.echange.options()])

    def test_un_dialogue_tourne_au_combat(self):
        partie, luna = self.face_a('luna')
        self.repondre(partie, 2)
        self.assertEqual(luna.humeur, MEFIANT)
        self.repondre(partie, 1)
        self.assertEqual(luna.humeur, HOSTILE)
        self.assertIsInstance(partie.echange, Combat)
        self.assertEqual(partie.heros.vie, 200 - 35, 'frappe en premier')

    def test_argument_et_offre(self):
        partie, luna = self.face_a('luna')
        self.assertEqual([o.possible for o in partie.echange.options()], [False, True, True])
        self.assertFalse(self.repondre(partie, 0), 'sans argent')
        partie.heros.carnet.add('ferme')
        partie.heros.or_ = 10
        self.assertIn('La ferme ?', [o.texte for o in partie.echange.options()])
        self.assertTrue(self.repondre(partie, 0))
        self.assertEqual((partie.heros.or_, luna.or_), (0, 50))

    def test_acheter_et_vendre(self):
        partie, _ = self.face_a('marchande')
        heros = partie.heros
        self.repondre(partie, 0)
        boutique = partie.echange
        self.assertIsInstance(boutique, Boutique)
        self.assertTrue(all(option.terne for option in boutique.options()))
        self.assertTrue(boutique.choisir(0))
        self.assertEqual((heros.objets['potion'], partie.journal[-1]),
                         (1, "Vous n'avez pas assez d'or."))
        heros.or_ = 30
        boutique.choisir(0)
        self.assertEqual((heros.objets['potion'], heros.or_), (2, 10))
        boutique.basculer()
        self.assertEqual(boutique.articles(), ['potion', 'torche'])
        boutique.choisir(1)
        self.assertEqual((heros.objets['torche'], heros.or_), (0, 10 + 7))
        boutique.choisir(0)
        boutique.choisir(0)
        self.assertEqual((heros.objets['potion'], heros.or_), (0, 37))
        self.assertFalse(boutique.options()[0].possible, 'rien à vendre')
        self.assertFalse(boutique.choisir(0))
        # Sac plein : ni l'objet, ni l'or ne changent
        boutique.basculer()
        heros.or_ = 500
        heros.prendre('hache', 9)
        boutique.choisir(0)
        self.assertEqual((heros.objets['potion'], heros.or_), (0, 500))
        boutique.revenir()
        self.assertIsNone(partie.echange)

    def test_marchands(self):
        for cle, modele in PERSONNAGES.items():
            ouvre = any(choix.boutique for replique in modele.dialogue.values()
                        for choix in replique.choix)
            self.assertEqual(ouvre, bool(modele.articles), cle)
            self.assertLessEqual(len(modele.articles), ARTICLES)
            if not modele.articles:
                continue
            partie, _ = self.face_a(cle)
            self.repondre(partie, 0)
            for numero, nom in enumerate(modele.articles):
                self.assertGreaterEqual(OBJETS[nom].prix, 2)
                phrase, detail = partie.echange.detail(numero)
                self.assertLessEqual(len(textwrap.wrap(phrase, LARGEUR_ARTICLE)), 3, nom)
                self.assertLessEqual(len(detail), LARGEUR_ARTICLE, nom)

    def test_pas_de_combat_dans_un_abri(self):
        partie = Partie(Tirage(0))
        *_, maire = partie.zone.personnages
        maire.changer_humeur(-5, MEFIANT)
        self.assertFalse(maire.hostile)

    def test_poursuite(self):
        partie = partie_deserte()
        partie.alea = Tirage((1, 0))
        salle(partie, 'catacombes')
        partie.heros.x, partie.heros.y = 5, 5
        gisant = Personnage(PERSONNAGES['gisant'], 7, 5)
        partie.zone.personnages.append(gisant)
        for _ in range(8):
            partie.deplacer(1, 0)
            if partie.echange:
                break
        self.assertIsInstance(partie.echange, Combat)

    def test_chaque_rencontre_est_un_combat(self):
        """Qu'on l'aborde ou qu'il attaque, bête ou non, vu ou non."""
        for cle, modele in PERSONNAGES.items():
            if not modele.attaques or modele.dialogue:
                continue
            for aborde in (True, False):
                partie = partie_deserte()
                salle(partie, 'foret')
                autre = Personnage(modele, 4, 3)
                autre.alerte = not aborde
                partie.zone.personnages += [autre, Personnage(PERSONNAGES['loup'], 5, 3)]
                vie = partie.heros.vie
                if aborde:
                    partie.deplacer(1, 0)
                else:
                    partie._laisser_jouer()
                self.assertIsInstance(partie.echange, Combat)
                self.assertIs(partie.echange.autre, autre)
                self.assertEqual(partie.heros.vie, vie, 'rien ne se perd sur la carte')
                self.assertIsNotNone(partie.echange.attaque)
                autre.membres[CORPS] = 1
                self.tour(partie, CORPS)
                self.assertIsNone(partie.echange, 'un seul adversaire')


class TestFerme(unittest.TestCase):

    def setUp(self):
        # Ce que laisse la goule se règle dans l'éditeur
        goule = replace(PERSONNAGES['goule'], butin=(('cle_grange', 100),))
        for patch in (mock.patch.dict(PERSONNAGES, goule=goule),
                      mock.patch.dict(sauvegarde.CLES, {id(goule): 'goule'})):
            patch.start()
            self.addCleanup(patch.stop)
        self.partie = Partie()
        self.partie.alea = random.Random(1)
        arriver(self.partie, 'ferme', 'plaine')
        self.zone = self.partie.zone

    def habitant(self, cle, zone=None):
        return next((p for p in (zone or self.zone).personnages
                     if p.modele is PERSONNAGES[cle]), None)

    def dire(self, *choix):
        for cle in choix:
            textes_ = [option.texte for option in self.partie.echange.options()]
            self.assertTrue(self.partie.repondre(textes_.index(textes.texte(cle))))

    def parler(self, cle):
        self.partie.echange = Dialogue(self.partie, self.habitant(cle))

    def test_croire_ou_demasquer(self):
        for choix, elle_commence in ((('qui', 'croire'), True), (('baisser',), True),
                                     (('lever',), False), (('qui', 'mains'), False)):
            self.setUp()
            fermiere = self.habitant('fermiere')
            place = fermiere.x, fermiere.y
            self.parler('fermiere')
            self.dire(*(f'fermiere.choix.{nom}' for nom in choix))
            combat = self.partie.echange
            self.assertIsInstance(combat, Combat)
            self.assertIs(combat.autre, self.habitant('goule'))
            self.assertEqual((combat.autre.x, combat.autre.y), place)
            self.assertIsNone(self.habitant('fermiere'))
            self.assertEqual(combat.suite is not None, elle_commence, choix)

    def test_luna_met_en_garde(self):
        accuser = textes.texte('fermiere.choix.accuser')
        self.parler('fermiere')
        self.assertNotIn(accuser, [o.texte for o in self.partie.echange.options()])
        self.partie.heros.carnet.add('goule')
        self.assertIn(accuser, [o.texte for o in self.partie.echange.options()])

    def test_on_ne_l_epargne_pas(self):
        self.parler('fermiere')
        self.dire('fermiere.choix.lever')
        self.assertFalse(PERSONNAGES['goule'].dialogue)
        self.assertFalse(self.partie.echange.parler())

    def test_cle_puis_guerisseur(self):
        partie, heros = self.partie, self.partie.heros
        (x, y), = self.zone.trouver(SERRURE)
        self.zone.personnages.remove(self.habitant('loup'))
        heros.x, heros.y = x + 1, y
        partie.deplacer(-1, 0)
        self.assertEqual((heros.x, self.zone.case(x, y)), (x + 1, SERRURE))
        # Vaincue, elle laisse la clé, même à un sac plein
        self.parler('fermiere')
        self.dire('fermiere.choix.lever')
        partie.echange.autre.membres[CORPS] = 1
        partie.echange.frapper(CORPS)
        while partie.echange:
            partie.poursuivre()
        self.assertEqual(heros.importants(), ['cle_grange'])
        self.assertIsNone(self.habitant('goule'))
        partie = self.partie = refaire(partie)
        self.zone, heros = partie.zone, partie.heros
        partie.deplacer(-1, 0)
        self.assertEqual(self.zone.case(x, y), PORTE)
        self.assertEqual(heros.importants(), ['cle_grange'], 'elle reste sur lui')
        # Libéré, il part au village et y reste
        self.parler('refugie')
        self.dire('refugie.choix.morte', 'refugie.choix.venir')
        self.assertIsNone(partie.echange)
        for partie in (partie, refaire(partie)):
            self.assertFalse(partie.zones['ferme'].personnages)
            self.assertIsNotNone(self.habitant('guerisseur', partie.zones['village']))
        # Même si le plan d'une des deux zones change ensuite
        for nom in ('village', 'ferme'):
            donnees = json.loads(json.dumps(sauvegarde.decrire(partie)))
            donnees['zones'][nom]['empreinte'] = 'ancienne'
            reprise = sauvegarde.relire(donnees)
            tous = [p.modele for zone in reprise.zones.values() for p in zone.personnages]
            self.assertEqual(tous.count(PERSONNAGES['guerisseur']), 1, nom)
            self.assertNotIn(PERSONNAGES['refugie'], tous, nom)

    def test_objets_laisses_selon_leur_chance(self):
        """Chacun se joue à part ; à 100 %, il tombe toujours."""
        for tirage, attendu in ((0, {'bague': 1, 'cuir': 1}), (29, {'bague': 1, 'cuir': 1}),
                                (30, {'bague': 1}), (99, {'bague': 1})):
            partie = refaire(self.partie)
            heros, loup = partie.heros, self.habitant('loup', partie.zone)
            avant = Counter(heros.objets)
            loup.modele = replace(loup.modele, butin=(('bague', 100), ('cuir', 30)))
            loup.membres[CORPS] = 1
            partie.echange = Combat(partie, loup)
            partie.alea = Tirage(tirage)
            partie.echange.frapper(CORPS)
            while partie.echange:
                partie.poursuivre()
            self.assertEqual(Counter(heros.objets) - avant, Counter(attendu), tirage)

    def test_chaque_porte_a_son_objet(self):
        """N'importe quel objet du sac ouvre la porte qui le demande, et il y reste."""
        partie, heros, zone = self.partie, self.partie.heros, self.zone
        (x, y), = zone.trouver(SERRURE)
        zone.personnages.remove(self.habitant('loup'))
        zone.serrures[x, y] = 'bague'
        heros.prendre('cle_grange')
        heros.x, heros.y = x + 1, y
        partie.deplacer(-1, 0)
        self.assertEqual(zone.case(x, y), SERRURE, 'ce n\'est pas la bonne clé')
        heros.prendre('bague')
        partie.deplacer(-1, 0)
        self.assertEqual(zone.case(x, y), PORTE)
        self.assertTrue(heros.possede('bague'))

    def test_objet_laisse_sac_plein(self):
        partie, heros = self.partie, self.partie.heros
        while heros.prendre('cuir'):
            pass
        loup = self.habitant('loup')
        loup.modele = replace(loup.modele, butin=(('bague', 100),))
        loup.membres[CORPS] = 1
        partie.echange = Combat(partie, loup)
        partie.echange.frapper(CORPS)
        while partie.echange:
            partie.poursuivre()
        self.assertEqual(self.zone.sol[loup.x, loup.y], [Counter({'bague': 1})])

    def test_soin(self):
        partie, heros = self.partie, self.partie.heros
        partie.installer(self.habitant('refugie'), 'village')
        self.zone = partie.zone = partie.zones['village']
        for or_, vie, attendu in ((50, 30, (30, heros.vie_max)), (50, heros.vie_max, (50, heros.vie_max)),
                                  (19, 30, (19, 30))):
            heros.or_, heros.vie = or_, vie
            self.parler('guerisseur')
            partie.repondre(0)
            self.assertEqual((heros.or_, heros.vie), attendu)


class TestFace(JeuSimule):
    """L'écran de face, et le jeu avec ses habitants."""

    desert = False

    def aborder(self, zone, cle):
        partie = self.partie
        partie.zone = partie.zones[zone]
        autre = next(p for p in partie.zone.personnages if p.modele is PERSONNAGES[cle])
        for dx, dy in PAS.values():
            if partie.zone.case(autre.x + dx, autre.y + dy) in SOLS:
                partie.heros.x, partie.heros.y = autre.x + dx, autre.y + dy
                self.touche(Key.REPETITION)
                octets = self.touche({v: k for k, v in PAS.items()}[-dx, -dy])
                self.assertIsInstance(self.scene.ecran, (EcranFace, EcranCombat))
                return autre, octets
        self.fail()

    def lignes(self):
        return self.minitel.terminal.texte()

    def face(self):
        """L'intérieur du cadre où se tient le monstre."""
        return ''.join(self.lignes()[y][7:33] for y in RANGEES_FACE)

    def test_dialogue_a_l_ecran(self):
        _, octets = self.aborder('village', 'maire')
        self.assertLess(octets, 1000)
        self.assertIn('LE MAIRE', self.lignes()[1])
        self.assertIn('Encore debout', ''.join(self.lignes()))
        self.assertLess(self.choisir(1), 240)
        self.assertIn('ferme', self.partie.heros.carnet)
        self.touche(Key.RETOUR)
        self.assertIs(self.scene.ecran, self.carte)

    def test_boutique_a_l_ecran(self):
        self.aborder('village', 'armurier')
        heros = self.partie.heros
        heros.or_ = 45
        portrait = [ligne[:16] for ligne in self.minitel.terminal.ecran[5:19]]
        self.choisir(3)                       # au revoir
        self.assertIs(self.scene.ecran, self.carte)
        self.aborder('village', 'armurier')
        self.assertLess(self.choisir(1), 480)
        self.assertEqual(portrait, [ligne[:16] for ligne in self.minitel.terminal.ecran[5:19]])
        for _ in range(3):
            self.assertLess(self.touche('s'), 178)
        self.assertEqual(self.scene.ecran.menu.index, 3)
        self.assertIn('Defense 0>5', ''.join(self.lignes()))
        self.assertLess(self.touche(Key.ENTER), 178)
        self.assertEqual((heros.objets['cuir'], heros.or_), (1, 5))
        self.assertIn('5 or', self.lignes()[2])
        self.touche('d')                      # vendre
        self.touche('z')
        self.assertIn('sac : 1', ''.join(self.lignes()))
        self.touche(Key.ENTER)
        self.assertEqual((heros.objets['cuir'], heros.or_), (0, 25))
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran(), 'un ancien dessin reste')
        # Une liste plus longue que l'écran se tourne comme une page
        for nom in ('hache', 'bouclier', 'cuir', 'capuche', 'bague', 'lanterne'):
            heros.prendre(nom)
        for _ in range(9):
            self.touche('s')
            obtenu = self.ecran()
            self.touche(Key.REPETITION)
            self.assertEqual(obtenu, self.ecran())
        self.touche(Key.RETOUR)
        self.assertIs(self.scene.ecran, self.carte)

    def test_du_dialogue_au_combat(self):
        self.aborder('foret', 'luna')
        self.choisir(3)
        self.choisir(2)
        self.assertIsInstance(self.scene.ecran, EcranCombat)
        self.assertEqual(len(self.scene.ecrans), 2)
        self.assertIn(' LUNA ', self.lignes()[1])
        self.assertIn('<', self.face())
        self.assertNotIn('Le maire m', ''.join(self.lignes()), "l'ancien menu reste")
        for _ in range(5):                    # chaque partie a sa place au bord du portrait
            self.touche(Key.SUITE)
            self.assertEqual(self.face().count('<'), 1)

    def test_combat_a_l_ecran(self):
        self.aborder('catacombes', 'gisant')
        couts = []
        while self.partie.echange:
            self.partie.heros.vie = 200
            couts.append(self.touche('e'))
        self.assertLess(max(couts[:-1]), 2 * 178)     # les deux temps d'un tour
        self.assertIs(self.scene.ecran, self.carte)

    def test_les_coins_ne_bougent_pas(self):
        """De la carte au combat : vie, mana, torche et objets restent, la carte reste autour."""
        gisant = next(p for p in self.partie.zones['catacombes'].personnages
                      if p.modele is PERSONNAGES['gisant'])
        self.partie.zone = self.partie.zones['catacombes']
        zone = self.partie.zone
        zone.vues |= zone.toutes()
        pas, (dx, dy) = next((t, p) for t, p in PAS.items()
                             if zone.case(gisant.x - p[0], gisant.y - p[1]) in SOLS)
        self.partie.heros.x, self.partie.heros.y = gisant.x - dx, gisant.y - dy
        self.partie.annonce = ''
        self.touche(Key.REPETITION)
        def fixes():
            # Ce qui se voit : une case vide n'a pas de couleur de texte
            ecran = [[(case.code, case.fond, case.code != 32 and case.texte) for case in rangee]
                     for rangee in self.minitel.terminal.ecran]
            return ([ecran[y][x] for y in (1, 2) for x in (*range(10), *range(30, 40))]
                    + [ecran[y][x] for y in range(20, 25) for x in range(10)]
                    + [ecran[y][x] for y in (20, 21, 22) for x in range(30, 40)]
                    + [ecran[y][x] for y in range(4, 20) for x in (*range(6), *range(34, 40))])
        avant, carte = fixes(), self.ecran()
        self.assertLess(self.touche(pas), 750)          # la carte autour comprise
        self.assertIsInstance(self.scene.ecran, EcranCombat)
        self.assertEqual(fixes(), avant)
        self.outil('equipement')
        self.touche(Key.RETOUR)
        self.assertEqual(fixes(), avant)
        self.partie.echange._survivre()
        self.scene.ecran._suivre()
        self.scene.render()
        self.finir()
        self.partie.annonce = ''
        self.scene.render()
        self.assertEqual(self.ecran(), carte)

    def test_objets_au_milieu_du_combat(self):
        heros = self.partie.heros
        heros.raccourcis.update(t=None, w='potion', x='ether')
        self.aborder('catacombes', 'gisant')
        lignes = self.lignes()
        self.assertEqual(lignes[24][11:23], 'PotionEther ')
        self.assertEqual((lignes[21][11], lignes[21][17], lignes[21][23]), ('W', 'X', 'V'))
        self.assertEqual((lignes[22][11], lignes[22][17]), ('1', '0'))
        heros.vie = 100
        self.touche('w')
        self.touche(Key.SUITE)                # le message lu, les objets reviennent
        self.assertEqual((heros.objets['potion'], self.lignes()[22][11]), (0, '0'))
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran())

    def test_le_portrait_puis_le_texte(self):
        *_, maire = self.partie.zone.personnages
        self.partie.heros.x, self.partie.heros.y = maire.x, maire.y + 1
        self.touche('z', finir=False)
        ecran = self.scene.ecran
        while ecran.rangees:
            self.assertNotIn('Encore debout', ''.join(self.lignes()))
            self.scene.update()
        self.finir()
        fini = self.ecran()
        self.assertIn('Encore debout', ''.join(self.lignes()))
        # Une touche montre le texte tout de suite, et le portrait finit
        self.touche(Key.RETOUR)
        self.touche('z', finir=False)
        self.scene.update()
        self.touche(Key.ENTER, finir=False)
        self.assertIn('Encore debout', ''.join(self.lignes()))
        self.finir()
        self.assertEqual(self.ecran(), fini)

    def annoncer(self, partie):
        """L'ennemi annonce maintenant l'attaque de cette partie."""
        combat = self.partie.echange
        combat.attaque = next(a for a in combat.autre.modele.attaques if a.partie == partie)
        self.touche(Key.REPETITION)

    def viser(self, partie):
        while self.scene.ecran.cible != partie:
            self.touche(Key.SUITE)

    def test_le_heros_agit_puis_l_ennemi(self):
        gisant, _ = self.aborder('catacombes', 'gisant')
        self.annoncer(BRAS1)
        self.remplacer(ecran_combat, 'PAUSE', 3600)
        self.viser(BRAS2)
        self.assertLess(self.touche('e'), 120)
        scene = self.face()
        self.assertRegex(scene, r'-2\d')
        self.assertNotRegex(scene, '[<!]')
        self.assertIn(' LE GISANT ', self.lignes()[1])
        self.assertEqual(self.lignes()[2][11:29].strip(), '', "l'annonce s'efface")
        self.assertEqual(self.partie.heros.vie, 200)
        self.touche('z')                      # une touche abrège la pause
        self.assertEqual((self.partie.heros.vie, self.lignes()[3][:3]), (175, '-25'))
        # Sous le nom, et seul le mot clé en négatif
        combat, rangees = self.partie.echange, self.minitel.terminal.ecran[2:4]
        annonce = ' '.join(ligne[11:29].strip() for ligne in self.lignes()[2:4]).strip()
        self.assertEqual(len(annonce), len(combat.texte))
        inverses = sum(case.inverse for rangee in rangees for case in rangee[11:29])
        self.assertEqual(inverses, len(combat.mot_cle))

    def test_viser(self):
        gisant, _ = self.aborder('catacombes', 'gisant')
        ecran, membres = self.scene.ecran, gisant.modele.membres
        case = lambda x, y: self.lignes()[y][x - 1]
        for touche, partie in (('q', BRAS1), ('d', CORPS), ('d', BRAS2), ('z', TETE)):
            self.assertLess(self.touche(touche), 60)
            self.assertEqual(ecran.cible, partie)
            x, y = membres[partie].place
            self.assertEqual(case(x + 1 + ecran._decalage, y + DESCENTE), '<')
            self.assertEqual(self.face().count('<'), 1)
        self.annoncer(BRAS1)
        x, y = membres[BRAS1].place
        self.assertEqual(case(x + ecran._decalage, y + DESCENTE), '!')
        self.partie.heros.torche.reste = 1
        self.touche('s')
        self.assertNotIn('!', self.face())
        self.assertNotIn('%', ''.join(self.lignes()))
        vues = set()
        for _ in membres:
            self.touche(Key.SUITE)
            vues.add(ecran.cible)
        self.assertEqual(vues, set(membres))
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran(), 'un ancien repère reste')
        gisant.membres[ecran.cible] = 1       # une partie brisée ne se vise plus
        ecran.cible != CORPS and self.touche('e')
        self.assertEqual(ecran.cible, CORPS)

    def test_une_partie_brisee_disparait(self):
        gisant, _ = self.aborder('catacombes', 'gisant')
        self.assertFalse(self.scene.ecran._brisees)
        x, y = gisant.modele.membres[BRAS1].place
        x += self.scene.ecran._decalage
        case = lambda: self.minitel.terminal.ecran[y + DESCENTE][x - 2]
        self.annoncer(BRAS2)
        self.partie.alea = Tirage(0)
        avant = case()
        gisant.membres[BRAS1] = 1
        self.viser(BRAS1)
        self.assertLess(self.touche('e'), 240)
        self.assertNotEqual(case(), avant)
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran(), 'un morceau reste')
        # Elle manque encore la fois suivante
        self.partie.echange = None
        del self.scene.ecrans[1:]
        self.aborder('catacombes', 'gisant')
        self.assertEqual(self.scene.ecran._brisees, [BRAS1])

    def test_briser_toutes_les_parties(self):
        """La dernière partie entière est celle qui le tue : plus rien à viser."""
        for pause in (0, 3600):
            self.remplacer(ecran_combat, 'PAUSE', pause)
            gisant, _ = self.aborder('catacombes', 'gisant')
            gisant.membres.update(dict.fromkeys(gisant.membres, 0))
            gisant.membres[CORPS] = 1
            self.partie.zone.personnages.append(Personnage(gisant.modele, gisant.x, gisant.y))
            self.viser(CORPS)
            self.touche('e')
            if pause:
                self.assertIn('tombe', ' '.join(self.lignes()[2:4]))
                self.touche(Key.SUITE)
            self.assertIsNone(self.partie.echange)
            self.assertIs(self.scene.ecran, self.carte)

    def test_decoupes(self):
        """Chaque découpe va avec son dessin, et une absente ne change rien."""
        for cle, modele in PERSONNAGES.items():
            if modele.attaques:
                points = image(modele.dessin)
                for partie in modele.membres:
                    fichier = DESSINS / 'decoupes' / f'{decoupe(modele.dessin, partie)}.txt'
                    self.assertEqual(briser(points, fichier.stem) != points, fichier.exists(), fichier)

    def test_sens_de_la_fleche(self):
        gisant, _ = self.aborder('catacombes', 'gisant')
        ecran = self.scene.ecran
        x, y = gisant.modele.membres[CORPS].place
        for sens, colonne in (('<', x + 1), ('>', x - 1)):
            ecran.combat.membres = {**ecran.combat.membres,
                                    CORPS: replace(gisant.modele.membres[CORPS], sens=sens)}
            self.touche(Key.REPETITION)
            self.assertEqual(self.lignes()[y + DESCENTE][colonne + ecran._decalage - 1], sens)

    def test_toutes_les_parties_sont_atteignables(self):
        """Aux flèches seules, depuis n'importe où."""
        for cle, modele in PERSONNAGES.items():
            if not modele.attaques:
                continue
            self.partie.echange = Combat(self.partie, Personnage(modele, 1, 1))
            ecran = EcranCombat(self.scene)
            for depart in modele.membres:
                vues, file = {depart}, [depart]
                while file:
                    ici = file.pop()
                    for pas in PAS.values():
                        ecran.cible = ici
                        ecran._viser(*pas)
                        if ecran.cible not in vues:
                            vues.add(ecran.cible)
                            file.append(ecran.cible)
                self.assertEqual(vues, set(modele.membres), (cle, depart))
        self.partie.echange = None

    def test_aide_du_combat(self):
        self.partie.heros.equipement['main gauche'] = 'bouclier'
        self.aborder('catacombes', 'gisant')
        avant = self.ecran()
        self.touche(Key.GUIDE)
        texte = ''.join(self.lignes()[2:20])
        for attendu in ('viser', 'Parer', 'Brandir', 'potion', 'fuir'):
            self.assertIn(attendu, texte)
        self.touche(Key.RETOUR)
        self.assertEqual(self.ecran(), avant)

    def test_raccourci_d_une_piece(self):
        """A et E suivent ce que tiennent les mains."""
        heros = self.partie.heros
        self.assertEqual((heros.touches['a'], heros.touches['e'], heros.touches['r']),
                         (None, 'epee', 'torche'))
        self.assertFalse(self.touche('a'))
        heros.equipement['main gauche'] = 'bouclier'
        self.touche('a')
        self.assertEqual(self.partie.journal[-1], 'Seulement en combat.')
        self.aborder('catacombes', 'gisant')
        self.annoncer(BRAS1)
        self.touche('a')
        self.assertEqual((heros.vie, self.lignes()[24][30:]), (200, 'A2Brandir '))
        self.assertEqual(self.lignes()[3][:6], 'bloque')

    def test_curseur(self):
        self.aborder('foret', 'luna')
        menu = lambda: self.scene.ecran.menu.index
        self.assertEqual(menu(), 1, 'sans or, on ne peut pas payer')
        self.assertLess(self.touche('s'), 120)
        self.assertEqual(menu(), 2)
        self.touche('s')
        self.assertEqual(menu(), 1)
        self.touche(Key.UP)
        self.assertEqual(menu(), 2)

    def test_cout_d_un_pas_poursuivi(self):
        """Limite « acceptable » pour un coup : 0,37 s, soit 178 octets."""
        partie = self.partie
        salle(partie, 'foret')
        partie.heros.x, partie.heros.y = 7, 4
        for i, autre in enumerate(partie.zone.personnages[1:]):
            autre.x, autre.y, autre.alerte = 10 + i, 8 + i, True
        self.touche(Key.REPETITION)
        self.touche('q')     # découvre les environs
        couts = [self.touche(touche) for touche in 'dqd']
        self.assertIsNone(partie.echange, 'la mesure porte sur la carte')
        self.assertLess(max(couts), 178)

    def test_personnages_voyants_sur_la_carte(self):
        *_, maire = self.partie.zone.personnages
        self.partie.heros.x, self.partie.heros.y = maire.x, maire.y + 2
        self.touche('z')
        case = self.vue()
        self.touche('q')
        self.assertEqual(case, self.vue())
        self.assertEqual(self.signe(maire), 'M')
        for modele in PERSONNAGES.values():
            self.assertTrue(modele.lettre.isupper() or modele.lettre == '@')

    def test_le_maire_rallume_la_torche(self):
        """Gratuit, et l'on reste avec lui."""
        heros = self.partie.heros
        heros.torche.reste, heros.or_ = 0, 0
        self.aborder('village', 'maire')
        self.assertLess(self.choisir(3), 178)
        self.assertEqual((heros.torche.reste, heros.objets['torche'], heros.or_), (TORCHE_NEUVE, 1, 0))
        self.assertIsInstance(self.partie.echange, Dialogue)
        self.touche(Key.ENTER)                # déjà neuve : il ne se passe rien
        self.assertEqual(self.partie.journal[-1], textes.texte('message.torche_vive'))

    def test_journal_complet(self):
        self.aborder('village', 'maire')
        self.choisir(1)
        dialogue = self.ecran()
        self.outil('journal')                 # même en pleine discussion
        texte = '\n'.join(self.lignes())
        self.assertIn('JOURNAL', texte)
        self.assertIn('Vous : La ferme ?', texte)
        self.assertIn('Le maire : Encore debout', texte)
        self.touche(Key.RETOUR)
        self.assertEqual(self.ecran(), dialogue)
        for i in range(40):
            self.partie.dire(f'Ligne {i}.')
        self.outil('journal')
        self.assertIn('Ligne 39.', '\n'.join(self.lignes()))
        while self.scene.ecran.numero > 1:
            self.assertLess(self.touche('z'), 800)
        self.assertIn('GUIDE affiche', '\n'.join(self.lignes()))

    def test_equipement(self):
        heros = self.partie.heros
        heros.vie, heros.or_ = 100, 7
        self.assertLess(self.outil('equipement'), 720)     # 1,5 s
        texte = '\n'.join(self.lignes())
        for attendu in ('INVENTAIRE', '7 or', 'Deg 25', 'Def 0', 'Sac 2/9', 'Potion',
                        'rend 75 PV.', 'E Utiliser', 'P Poser', 'RETOUR'):
            self.assertIn(attendu, texte)
        self.touche(Key.ENTER)
        self.assertEqual((heros.vie, heros.objets['potion']), (175, 0))
        heros.prendre('cuir')
        self.touche(Key.REPETITION)
        self.assertLess(self.touche('d'), 178)       # la potion partie, le cuir est second
        self.assertIn('Def 0>5', '\n'.join(self.lignes()))
        self.touche(Key.ENTER)
        self.assertEqual((heros.equipement['corps'], heros.defense), ('cuir', 5))
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran(), 'un ancien dessin reste')
        self.touche(Key.RETOUR)
        self.assertIs(self.scene.ecran, self.carte)

    def test_la_fenetre_laisse_voir_le_heros(self):
        """Elle se met de l'autre côté, et ne change ni les coins ni la carte autour."""
        salle(self.partie, 'foret')
        for x in (3, ECRAN_L - 4):
            self.partie.heros.x, self.partie.heros.y = x, 7
            self.touche(Key.REPETITION)
            carte, lignes = self.ecran(), self.lignes()
            self.outil('equipement')
            self.assertIsInstance(self.scene.ecran, EcranEquipement)
            self.assertEqual(self.signe(self.partie.heros), '@')
            self.assertEqual([ligne[:10] for ligne in self.lignes()[20:]],
                             [ligne[:10] for ligne in lignes[20:]])
            self.touche('m')
            self.assertEqual(self.ecran(), carte)

    def test_e_porte_retire_et_utilise(self):
        heros = self.partie.heros
        heros.vie = 100
        self.outil('equipement')
        self.touche('e')
        self.assertEqual((heros.vie, heros.objets['potion']), (175, 0))
        self.scene.ecran.place = 0, 1
        self.touche('e')
        self.assertEqual((heros.equipement['main droite'], heros.objets['epee']), (None, 1))

    def test_fenetre_et_poser(self):
        self.partie.heros.prendre('hache')
        self.outil('equipement')
        for touche in 'dd':
            self.touche(touche)
        avant = self.ecran()
        self.assertLess(self.touche('h'), 400)
        # La description se coupe à la largeur de la fenêtre
        texte = ' '.join(' '.join(ligne[2:20].split()) for ligne in self.lignes()[5:18])
        texte = texte.replace('#', '')
        for attendu in ("Celle d'un bucheron", 'Degats +8 a +12', 'Fendre : degats x'):
            self.assertIn(attendu, texte)
        self.assertLess(self.touche('h'), 400)
        self.assertEqual(self.ecran(), avant)
        self.touche('p')
        self.assertEqual(self.partie.heros.objets['hache'], 0)
        self.assertEqual(self.partie.journal[-1], 'Vous posez : Hache.')
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran(), 'un ancien dessin reste')
        self.assertFalse(self.touche('h'), 'case vide')

    def test_curseur_de_l_equipement(self):
        self.outil('equipement')
        ecran, vues = self.scene.ecran, set()
        for touche in 'qqqqqqsqqqqqqsqqqqqqs':
            page = ecran.place[0] < 3
            octets = self.touche(touche)
            # D'une page à l'autre, tout l'intérieur de la fenêtre change
            self.assertLess(octets, 178 if page == (ecran.place[0] < 3) else 300)
            vues.add(ecran.place)
        self.assertEqual(len(vues), 7 + 9)

    def test_fiche(self):
        self.assertLess(self.outil('fiche'), 1300)
        texte = '\n'.join(self.lignes())
        for attendu in ('FICHE', 'Force', 'Charisme', 'Degats 23 a 27', 'Defense 0', 'Torche vive', 'CARNET'):
            self.assertIn(attendu, texte)
        self.touche(Key.RETOUR)
        self.assertIs(self.scene.ecran, self.carte)

    def test_placer_un_raccourci(self):
        raccourcis = self.partie.heros.raccourcis
        self.outil('equipement')
        self.assertLess(self.touche('x'), 178)
        self.assertEqual((raccourcis['t'], raccourcis['x']), (None, 'potion'))
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran(), 'un ancien dessin reste')
        for touche in 'ar':                   # celles-ci ne se changent pas
            self.touche(touche)
        self.assertEqual(raccourcis['x'], 'potion')
        self.touche('x')                      # une seconde fois : retiré
        self.touche('d')
        self.touche('x')                      # la torche a déjà sa touche
        self.assertEqual(+Counter(filter(None, raccourcis.values())), Counter(ether=1))
        self.assertEqual(self.partie.heros.objets['torche'], 1)

    def test_raccourci_en_combat(self):
        self.aborder('catacombes', 'gisant')
        self.annoncer(BRAS1)
        heros = self.partie.heros
        self.touche('t')                      # pas blessé : le tour n'est pas perdu
        self.assertEqual((heros.vie, heros.objets['potion']), (200, 1))
        bas = lambda: ' '.join(ligne[11:29].strip() for ligne in self.lignes()[21:])
        self.assertIn('pas blesse', bas())
        self.touche(Key.SUITE)                # lu : les places W, X et V reviennent
        self.assertRegex(bas(), 'W +X +V')
        heros.vie = 100
        self.touche('t')
        self.assertEqual((heros.vie, heros.objets['potion']), (100 + 75 - 25, 0))
        self.annoncer(BRAS1)
        heros.torche.reste = 10
        self.touche('r')                      # prendre un coup pour y voir clair
        self.assertEqual((heros.torche.flamme, heros.vie), (3, 125))
        self.touche(Key.ENTER)                # on n'attaque qu'avec son arme
        self.assertEqual(heros.vie, 125)
        self.assertFalse(self.touche('a'), 'main gauche vide')
        self.touche('e')
        self.assertFalse(heros.recharges, 'une arme sert à chaque tour')
        self.assertFalse(self.touche('w'), 'emplacement vide')
        self.assertIsInstance(self.scene.ecran, EcranCombat)

    def test_inventaire_en_combat_ne_sert_qu_a_regarder(self):
        self.aborder('catacombes', 'gisant')
        self.partie.heros.vie = 20
        self.outil('equipement')
        self.touche(Key.ENTER)
        self.touche('x')
        self.assertIsNone(self.partie.heros.raccourcis['x'])
        self.assertEqual(self.partie.heros.vie, 20)
        self.touche(Key.RETOUR)
        self.assertIsInstance(self.scene.ecran, EcranCombat)

    def test_partie_au_hasard(self):
        """Aucun plantage, aucun message trop long, l'écran toujours exact."""
        alea, vus = random.Random(11), set()
        self.partie.alea = random.Random(4)
        for tour in range(400):
            if not tour % 40:
                self.partie.zone = self.partie.zones[alea.choice(('foret', 'catacombes', 'village'))]
                zone = self.partie.zone
                pres = [(p.x + dx, p.y + dy) for p in zone.personnages for dx, dy in PAS.values()
                        if zone.case(p.x + dx, p.y + dy) in SOLS
                        and not zone.occupant(p.x + dx, p.y + dy)]
                self.partie.heros.x, self.partie.heros.y = alea.choice(
                    pres or [sorties(self.partie)[0][0]])
                self.partie.heros.vie = max(self.partie.heros.vie, 1)
                del self.scene.ecrans[1:]
                self.partie.echange = None
                self.scene.render()
            touches = ([*'zqsdafrp', Key.SUITE, Key.ENTER, *'eeeeee', Key.RETOUR]
                       if isinstance(self.partie.echange, Combat)
                       else ['s', 'z', Key.ENTER] if self.partie.echange else 'zqsdzqsdzqsdae')
            for autre in self.partie.zone.personnages:
                voisin = {v: k for k, v in PAS.items()}.get(
                    (autre.x - self.partie.heros.x, autre.y - self.partie.heros.y))
                if voisin and not self.partie.echange:
                    touches = voisin
            self.touche(alea.choice(touches))
            vus.add(type(self.partie.echange).__name__)
            if not tour % 10:
                obtenu = self.ecran()
                self.touche(Key.REPETITION)
                self.assertEqual(obtenu, self.ecran(), tour)
        self.assertLessEqual({'NoneType', 'Combat', 'Dialogue'}, vus)
        self.assertLessEqual(max(map(len, self.partie.journal)), 38)


if __name__ == '__main__':
    unittest.main()
