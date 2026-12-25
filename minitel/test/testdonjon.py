#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests du jeu : python -m unittest minitel.test.testdonjon"""

import random
import unittest
from unittest import mock

from minitel.apps.donjon import jeu
from minitel.apps.donjon.dessin import image
from minitel.apps.donjon.monde import LIEUX, SOLS, Partie
from minitel.simulateur.ecran import dessiner
from minitel.test.testessai import FauxMinitel
from minitel.tui.buffer import MinitelBuffer
from minitel.tui.encoder import MinitelEncoder
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.scene.manager import SceneManager

# Octets envoyés en 1,65 s, la plus longue attente notée « acceptable »
LIMITE_LIEU = 792


class TestMonde(unittest.TestCase):

    def test_niveau_valide(self):
        partie = Partie()
        carte = partie.carte
        self.assertEqual({len(r) for r in carte}, {len(carte[0])})
        self.assertEqual((len(carte[0]) % 2, len(carte) % 3), (0, 0))
        # Tout le sol est accessible depuis le départ, et entouré de murs
        vus, a_voir = set(), [(partie.x, partie.y)]
        while a_voir:
            x, y = a_voir.pop()
            if (x, y) in vus or carte[y][x] == '#':
                continue
            self.assertIn(carte[y][x], SOLS)
            vus.add((x, y))
            a_voir += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        self.assertEqual(len(vus), sum(c in SOLS for r in carte for c in r))

    def test_textes_et_images_aux_dimensions(self):
        for lieu in LIEUX.values():
            self.assertLessEqual(len(lieu.nom), 31)
            self.assertLessEqual(len(lieu.arrivee), 38)
            points = image(lieu.image)
            self.assertEqual((len(points), {len(r) for r in points}), (42, {52}))

    def test_deplacement(self):
        partie = Partie()
        self.assertEqual(partie.lieu.image, 'crypte')
        depart = partie.x, partie.y
        self.assertTrue(partie.deplacer(1, 0))
        self.assertEqual((partie.x, partie.y), (depart[0] + 1, depart[1]))
        while partie.deplacer(0, -1):
            pass
        self.assertEqual(partie.carte[partie.y - 1][partie.x], '#')
        self.assertFalse(partie.deplacer(0, -1))

    def test_message_a_la_premiere_visite_seulement(self):
        partie = Partie()
        for dx in [1] * 9 + [-1] * 9 + [1] * 9:
            partie.deplacer(dx, 0)
        self.assertEqual(partie.lieu.image, 'couloir')
        self.assertEqual(partie.journal.count(LIEUX['.'].arrivee), 1)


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

    def remplacer(self, cible, nom, valeur):
        patch = mock.patch.object(cible, nom, valeur)
        patch.start()
        self.addCleanup(patch.stop)

    def finir(self):
        while self.scene._rangees_en_attente:
            self.scene.update()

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

    def test_cout_d_un_pas(self):
        # Limite « fluide » notée par le joueur : 0,25 s, soit 120 octets
        for touche in 'dqddqqzs':
            self.assertLess(self.touche(touche), 40)

    def test_mur_sans_envoi(self):
        for _ in range(10):
            octets = self.touche('z')
        self.assertEqual(octets, 0)

    def test_cout_d_un_nouveau_lieu(self):
        for _ in range(8):
            octets = self.touche('d')
            self.assertLess(octets, LIMITE_LIEU)
        self.assertEqual(self.partie.lieu.image, 'couloir')
        self.assertIn('COULOIR', self.minitel.terminal.texte()[16])

    def test_l_aide_ne_remplace_que_l_image(self):
        avant = self.ecran()
        cases = list(map(list, self.minitel.terminal.ecran))
        self.touche(Key.GUIDE)
        self.assertIn('nord', self.minitel.terminal.texte()[3])
        for y, rangee in enumerate(self.minitel.terminal.ecran):
            debut = 26 if y in jeu.RANGEES_IMAGE else 0
            self.assertEqual(rangee[debut:], cases[y][debut:])
        self.assertLess(self.touche(Key.RETOUR), LIMITE_LIEU)
        self.assertEqual(self.ecran(), avant)

    def test_un_message_n_en_renvoie_pas_d_autre(self):
        for i in range(7):
            self.partie.journal.append(f'Aldric frappe : {i} PV en moins.')
            avant = self.minitel.octets
            self.scene.render()
            self.assertLess(self.minitel.octets - avant, 60)
            lignes = self.minitel.terminal.texte()[22:25]
            self.assertEqual([l for l in lignes if l.startswith('>')],
                             [f'>Aldric frappe : {i} PV en moins.'.ljust(40)])

    def test_ecran_exact_en_jouant_au_hasard(self):
        alea = random.Random(5)
        lieux, vues = set(), set()
        for _ in range(500):
            touche = alea.choices(['z', 'q', 's', 'd', Key.GUIDE, Key.RETOUR],
                                  [8, 8, 8, 8, 1, 3])[0]
            for _ in range(alea.randint(1, 8) if isinstance(touche, str) else 1):
                self.touche(touche, finir=False)
                self.assertIn(self.partie.carte[self.partie.y][self.partie.x], SOLS)
                self.assertTrue(0 <= self.partie.x - self.scene.vue_x < jeu.VUE_L)
                self.assertTrue(0 <= self.partie.y - self.scene.vue_y < jeu.VUE_H)
                lieux.add(self.partie.lieu)
                vues.add((self.scene.vue_x, self.scene.vue_y))
            for _ in range(alea.randrange(16)):
                self.scene.update()
        self.assertGreater(len(lieux), 1)
        self.assertGreater(len(vues), 1)
        self.finir()
        obtenu = self.ecran()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.ecran())

    def test_partie_conservee_en_quittant(self):
        self.touche('d')
        self.assertIs(jeu.Donjon().partie, self.partie)


if __name__ == '__main__':
    unittest.main()
