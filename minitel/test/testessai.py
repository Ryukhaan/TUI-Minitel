#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests du banc d'essai : python -m unittest minitel.test.testessai"""

import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from minitel.apps.donjon import essai
from minitel.simulateur import MinitelVirtuel
from minitel.simulateur.ecran import dessiner
from minitel.tui.buffer import MinitelBuffer
from minitel.tui.encoder import MinitelEncoder
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.scene.manager import SceneManager


class FauxMinitel:
    _minitel = None

    def __init__(self):
        self.terminal = MinitelVirtuel()
        self.octets = 0

    def send(self, octets):
        self.octets += len(octets)
        for octet in octets:
            self.terminal.recevoir(octet)

    def flush(self):
        pass

    def efface(self, portee):
        self.send([0x0c])


class TestEssai(unittest.TestCase):

    def setUp(self):
        self.minitel = FauxMinitel()
        graphics = object.__new__(Graphics)
        graphics.__init__(self.minitel, buffer=MinitelBuffer(), encoder=MinitelEncoder())
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.fichier = Path(dossier.name) / 'notes.csv'
        for cible, nom, valeur in ((Graphics, '_instance', graphics),
                                   (essai, 'FICHIER', self.fichier),
                                   (KeyboardController, 'poll', lambda: (False, None))):
            patch = mock.patch.object(cible, nom, valeur)
            patch.start()
            self.addCleanup(patch.stop)
        self.scene = essai.EssaiLatence()
        patch = mock.patch.object(SceneManager, '_scene', self.scene)
        patch.start()
        self.addCleanup(patch.stop)
        self.scene.render()

    def touche(self, touche, finir=True):
        """Frappe une touche et retourne le nombre d'octets envoyés."""
        avant = self.minitel.octets
        self.scene._en_attente = touche
        if self.scene.update():
            self.scene.render()
        while finir and self.scene._reste:
            self.scene.update()
        return self.minitel.octets - avant

    def image(self):
        self.assertFalse(self.minitel.terminal.anomalies)
        return dessiner(self.minitel.terminal).tobytes()

    def essayer(self):
        return self.touche('d' if self.scene.essai.code == 'pas' else Key.ENTER)

    def test_parcours_complet(self):
        self.touche(Key.ENTER)
        self.touche('2')
        self.assertFalse(self.fichier.exists(), "noté sans avoir essayé")
        for numero, situation in enumerate(essai.ESSAIS):
            precedent = 0
            for niveau in range(len(situation.niveaux)):
                self.assertEqual((self.scene.numero, self.scene.niveau), (numero, niveau))
                if situation.code == 'pas':
                    self.scene.x, self.scene.y = 6, 10
                    self.touche(Key.REPETITION)
                octets = self.essayer()
                self.assertGreater(octets, precedent, (situation.code, niveau))
                precedent = octets
                self.touche('1')
        self.assertEqual(self.scene.phase, 'bilan')
        self.assertIn('BILAN', self.minitel.terminal.texte()[1])
        nombre = sum(len(e.niveaux) for e in essai.ESSAIS)
        self.assertEqual(len(self.fichier.read_text(encoding='utf-8').splitlines()), nombre + 1)

    def test_enervant_passe_a_la_suite_et_retour_revient(self):
        self.touche(Key.ENTER)
        self.scene.x, self.scene.y = 6, 10
        self.touche('d')
        self.touche('3')
        self.assertEqual(self.scene.essai.code, 'lieu')
        self.touche(Key.RETOUR)
        self.assertEqual((self.scene.essai.code, self.scene.niveau), ('pas', 0))

    def test_un_pas_simple_reste_leger(self):
        self.touche(Key.ENTER)
        self.scene.x, self.scene.y = 6, 10
        self.touche(Key.REPETITION)
        for _ in range(8):
            self.assertLess(self.touche('d'), 40)

    def test_murs(self):
        self.touche(Key.ENTER)
        alea = random.Random(1)
        for _ in range(400):
            self.touche(alea.choice('zqsd'))
            self.assertIn(self.scene.carte[self.scene.y][self.scene.x], '.D')

    def test_ecran_exact_en_jouant_au_hasard(self):
        alea = random.Random(4)
        self.touche(Key.ENTER)
        for _ in range(150):
            touche = alea.choice(['z', 'q', 's', 'd', Key.ENTER, Key.ENTER, '1', '2'])
            if self.scene.numero == len(essai.ESSAIS) - 1 and touche in ('1', '2'):
                touche = Key.RETOUR
            # Sur le lieu sans attente, l'image est interrompue en route
            self.touche(touche, finir=alea.random() < 0.5)
            while self.scene._reste and alea.random() < 0.7:
                self.scene.update()
        while self.scene._reste:
            self.scene.update()
        obtenu = self.image()
        self.touche(Key.REPETITION)
        self.assertEqual(obtenu, self.image())


if __name__ == '__main__':
    unittest.main()
