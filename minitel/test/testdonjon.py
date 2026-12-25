#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests du jeu : python -m unittest minitel.test.testdonjon"""

import random
import unittest
from collections import deque
from unittest import mock

from minitel.apps.donjon import jeu
from minitel.apps.donjon.dessin import eclairer, image
from minitel.apps.donjon.monde import (MONDE, PASSAGES, SOLS, TORCHE_NEUVE,
                                       TRAVERSABLES, VERROUS, Partie)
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


def chemin(partie, but):
    """Touches menant de la position du héros à la case `but`, ou None."""
    zone, depart = partie.zone, (partie.x, partie.y)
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


def aller(partie, signe, jouer=None):
    but, = partie.zone.trouver(signe)
    for touche in chemin(partie, but):
        (jouer or (lambda t: partie.deplacer(*PAS[t])))(touche)


class TestMonde(unittest.TestCase):

    def test_zones_valides(self):
        partie = Partie()
        for nom, zone in partie.zones.items():
            self.assertEqual({len(r) for r in zone.cases}, {zone.largeur}, nom)
            bord = zone.cases[0] + zone.cases[-1] + [c for r in zone.cases for c in (r[0], r[-1])]
            self.assertEqual(set(bord), {'#'}, nom)
            self.assertEqual(len(zone.coffres), len(zone.type.coffres), nom)
            self.assertEqual(len(zone.trouver('C')), len(zone.coffres), nom)
            signes = {c for r in zone.cases for c in r}
            self.assertLessEqual(signes & SOLS, set(zone.type.lieux), nom)
            self.assertLessEqual(signes, TRAVERSABLES | {'#', 'C'} | set(VERROUS))
        for (nom, passage), arrivee in PASSAGES.items():
            self.assertEqual(len(partie.zones[nom].trouver(passage)), 1, (nom, passage))
            self.assertEqual(PASSAGES[arrivee], (nom, passage))

    def test_tout_est_accessible(self):
        partie = Partie()
        for (nom, passage), _ in PASSAGES.items():
            zone = partie.zone = partie.zones[nom]
            if (nom, passage) == ('catacombes', '2'):
                continue    # derrière la porte verrouillée
            (partie.x, partie.y), = zone.trouver(passage)
            for y, rangee in enumerate(zone.cases):
                for x, case in enumerate(rangee):
                    if case in SOLS | {'C'} and (x, y) != (partie.x, partie.y):
                        # Au-delà du verrou, on passe par l'autre zone
                        if nom == 'catacombes' and (x, y) in ((28, 12), (27, 11), (28, 11)):
                            continue
                        self.assertIsNotNone(chemin(partie, (x, y)), (nom, x, y))

    def test_textes_et_images_aux_dimensions(self):
        for zone in MONDE.values():
            for lieu in zone.lieux.values():
                self.assertLessEqual(len(lieu.nom), 28)
                self.assertLessEqual(len(lieu.arrivee), 38)
                points = image(lieu.image)
                self.assertEqual((len(points), {len(r) for r in points}), (42, {52}))

    def test_boucle_du_monde_et_raccourci(self):
        partie = Partie()
        # Par l'église, la porte du raccourci est fermée
        aller(partie, '1')
        self.assertEqual(partie.zone.nom, 'catacombes')
        self.assertEqual(partie.lieu.image, 'crypte')
        (x, y), = partie.zone.trouver('v')
        self.assertIsNone(chemin(partie, (x, y - 1)))
        for touche in chemin(partie, (x, y + 1)):
            partie.deplacer(*PAS[touche])
        partie.deplacer(0, -1)
        self.assertEqual(partie.journal[-1], "Verrouillée de l'autre côté.")
        self.assertFalse(partie.deplacer(0, -1))
        # Par la forêt et la grotte, on l'ouvre
        aller(partie, '1')
        for zone in ('foret', 'grotte', 'catacombes'):
            aller(partie, '2')
            self.assertEqual(partie.zone.nom, zone)
        aller(partie, '1')
        self.assertEqual(partie.zone.nom, 'village')
        self.assertIn('Le verrou cède. Un raccourci !', partie.journal)
        # Elle reste ouverte, dans les deux sens
        partie.deplacer(-1, 0)     # descend de l'escalier pour le reprendre
        aller(partie, '1')
        aller(partie, '2')
        self.assertEqual(partie.zone.nom, 'grotte')

    def test_torche(self):
        partie = Partie()
        aller(partie, '2')
        self.assertEqual(partie.torche, TORCHE_NEUVE, 'usée au grand jour')
        partie = Partie()
        aller(partie, '1')
        partie.deplacer(-1, 0)     # s'écarte de l'escalier
        partie.deplacer(-1, 0)
        niveaux, vues = [partie.lumiere], [len(partie.eclairees)]
        for i in range(TORCHE_NEUVE + 5):
            sens = 1 if i % 2 else -1
            self.assertTrue(partie.deplacer(sens, 0))
            if partie.lumiere != niveaux[-1]:
                niveaux.append(partie.lumiere)
                vues.append(len(partie.eclairees))
        self.assertEqual(niveaux, [3, 2, 1, 0])
        self.assertEqual(vues, sorted(vues, reverse=True))
        partie.allumer()
        self.assertEqual((partie.lumiere, partie.heros.torches), (3, 0))
        partie.torche = 0
        partie.allumer()
        self.assertEqual((partie.flamme, partie.journal[-1]), (0, 'Plus de torche.'))

    def test_potion(self):
        partie = Partie()
        partie.boire()
        self.assertEqual((partie.heros.vie, partie.heros.potions), (40, 0))
        partie.boire()
        self.assertEqual(partie.journal[-1], 'Plus de potion.')

    def test_coffre(self):
        partie = Partie()
        x, y = partie.zone.trouver('C')[0]
        touches = chemin(partie, (x, y))
        for touche in touches:
            partie.deplacer(*PAS[touche])
        self.assertEqual(partie.heros.torches, 3)
        self.assertNotEqual((partie.x, partie.y), (x, y))
        self.assertTrue(partie.deplacer(*PAS[touches[-1]]))
        self.assertEqual((partie.x, partie.y), (x, y))

    def test_image_plus_sombre_quand_la_torche_baisse(self):
        for zone in MONDE.values():
            for lieu in zone.lieux.values():
                sommes = [sum(map(sum, eclairer(image(lieu.image), n, lieu.sources)))
                          for n in range(4)]
                self.assertEqual(sommes, sorted(set(sommes)))


class TestJeu(unittest.TestCase):

    def setUp(self):
        self.minitel = FauxMinitel()
        graphics = object.__new__(Graphics)
        graphics.__init__(self.minitel, buffer=MinitelBuffer(), encoder=MinitelEncoder())
        self.touches = []
        self.remplacer(Graphics, '_instance', graphics)
        self.remplacer(jeu.Donjon, '_partie', None)
        self.remplacer(KeyboardController, 'poll', lambda: (
            False, self.touches.pop(0) if self.touches else None))
        self.scene = jeu.Donjon()
        self.partie = self.scene.partie
        self.remplacer(SceneManager, '_scene', self.scene)
        self.scene.render()
        self.finir()
        self.arrivee = self.minitel.terminal.texte()
        self.touche(Key.ENTER)

    def remplacer(self, cible, nom, valeur):
        patch = mock.patch.object(cible, nom, valeur)
        patch.start()
        self.addCleanup(patch.stop)

    def finir(self):
        while self.scene._rangees_en_attente:
            self.scene.update()

    def touche(self, touche, finir=True, passer=True):
        """Frappe une touche et retourne le nombre d'octets envoyés.

        :param passer: ferme l'image du lieu si elle apparaît
        """
        avant = self.minitel.octets
        self.touches.append(touche)
        if self.scene.update():
            self.scene.render()
        if finir:
            self.finir()
        if passer and self.scene.presentation:
            self.touche(Key.ENTER)
        return self.minitel.octets - avant

    def ecran(self):
        self.assertFalse(self.minitel.terminal.anomalies)
        return dessiner(self.minitel.terminal).tobytes()

    def test_cout_des_pas(self):
        """Limite « fluide » notée par le joueur : 0,25 s, soit 120 octets."""
        alea = random.Random(7)
        for passage in (None, '1'):
            if passage:
                aller(self.partie, passage, self.touche)
            couts = []
            for _ in range(300):
                vue = self.scene.vue_x, self.scene.vue_y
                messages, lieu = len(self.partie.journal), self.partie.lieu
                zone, lumiere = self.partie.zone, self.partie.lumiere
                octets = self.touche(alea.choice('zqsd'))
                if (vue == (self.scene.vue_x, self.scene.vue_y)
                        and (messages, lieu) == (len(self.partie.journal), self.partie.lieu)
                        and (zone, lumiere) == (self.partie.zone, self.partie.lumiere)):
                    couts.append(octets)
            couts.sort()
            self.assertLess(couts[len(couts) * 9 // 10], 120)

    def test_cout_d_une_action(self):
        for touche in 'aerfaer':
            self.assertLess(self.touche(touche), 120)

    def test_baisse_de_la_torche(self):
        aller(self.partie, '1', self.touche)
        self.touche('q')     # s'écarte de l'escalier
        self.touche('q')
        for part, touche in ((0.6, 'q'), (0.25, 'd'), (0, 'q')):
            self.partie.torche = int(TORCHE_NEUVE * part) + 1
            flamme = self.partie.flamme
            octets = self.touche(touche)
            self.assertEqual(self.partie.flamme, flamme - 1)
            self.assertLess(octets, 240)     # la carte et la flamme seulement
        self.assertIn('Le noir', self.minitel.terminal.texte()[18])

    def test_l_aide_ne_remplace_que_la_carte(self):
        avant = self.ecran()
        cases = list(map(list, self.minitel.terminal.ecran))
        self.touche(Key.GUIDE)
        self.assertIn('marcher', self.minitel.terminal.texte()[2])
        for y, rangee in enumerate(self.minitel.terminal.ecran):
            if y not in jeu.RANGEES_SCENE:
                self.assertEqual(rangee, cases[y])
        self.assertLess(self.touche(Key.RETOUR), LIMITE_LIEU)
        self.assertEqual(self.ecran(), avant)

    def test_image_a_l_arrivee_puis_carte_seule(self):
        self.assertIn('VILLAGE DE SALM', self.arrivee[1])
        self.assertIn('une touche', self.arrivee[1])
        self.assertIn('0 or', self.minitel.terminal.texte()[1])
        self.assertIn('@', ''.join(self.minitel.terminal.texte()[2:16]))

        # L'église : à la première visite seulement
        porte = self.partie.zone.trouver('+')
        but = next(p for p in porte if self.partie.zone.case(p[0], p[1] - 1) == 'e')
        touches = chemin(self.partie, (but[0], but[1] - 1))
        for touche in touches[:-1]:
            self.touche(touche)
        position = self.partie.x, self.partie.y
        # Les touches déjà frappées ne ferment pas l'image ; la suivante ne
        # fait que la fermer
        self.touches.append(touches[-1])
        self.touche('z', passer=False)
        self.assertTrue(self.scene.presentation)
        self.assertEqual(self.partie.lieu.image, 'eglise')
        self.assertNotIn('@', ''.join(self.minitel.terminal.texte()[2:16]))
        self.touche('z', passer=False)
        self.assertFalse(self.scene.presentation)
        self.assertEqual((self.partie.x, self.partie.y), (position[0], position[1] - 1))
        self.touche('s')
        self.touche('s')
        self.touche('z')
        self.touche('z', passer=False)
        self.assertFalse(self.scene.presentation)

    def test_messages_entre_le_monde_et_le_heros(self):
        self.touche('a')
        texte = self.minitel.terminal.texte()
        self.assertTrue(texte[17].startswith(' Les volets'))
        self.assertTrue(texte[18].startswith('>Votre epee fend le vide.'))

    def test_ecran_exact_en_jouant_au_hasard(self):
        alea = random.Random(5)
        zones = set()
        for tour in range(12):
            # Un passage au hasard, puis une errance, en coupant les images
            sorties = [s for z, s in PASSAGES if z == self.partie.zone.nom
                       and self.partie.zone.case(self.partie.x, self.partie.y) != s
                       and chemin(self.partie, self.partie.zone.trouver(s)[0])]
            if sorties:
                aller(self.partie, alea.choice(sorties), lambda t: self.touche(t, False))
            for _ in range(60):
                touche = alea.choices([*'zqsd', *'aerfwx', Key.GUIDE, Key.RETOUR],
                                      [8] * 4 + [1] * 6 + [1, 4])[0]
                self.touche(touche, finir=False, passer=alea.random() < 0.5)
                zones.add(self.partie.zone.nom)
                if not self.scene.presentation and not self.scene.aide:
                    self.assertTrue(0 <= self.partie.x - self.scene.vue_x < jeu.VUE_L)
                    self.assertTrue(0 <= self.partie.y - self.scene.vue_y < jeu.VUE_H)
                for _ in range(alea.randrange(6)):
                    self.scene.update()
            self.scene.presentation = self.scene.aide = False
            self.finir()
            self.scene.render()
            obtenu = self.ecran()
            self.touche(Key.REPETITION)
            self.assertEqual(obtenu, self.ecran(), tour)
        self.assertGreaterEqual(len(zones), 3)

    def test_partie_conservee_en_quittant(self):
        self.touche('d')
        self.assertIs(jeu.Donjon().partie, self.partie)


if __name__ == '__main__':
    unittest.main()
