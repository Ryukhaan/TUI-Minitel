#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests du rendu 80 colonnes : python -m unittest minitel.test.testtelinfo"""

import random
import unittest

from minitel.simulateur import MinitelVirtuel
from minitel.tui.telinfo import COLS, ROWS, TeleinformatiqueRenderer


class FauxMinitel:
    """Remet immédiatement les octets au Minitel virtuel."""

    def __init__(self):
        self.terminal = MinitelVirtuel()
        self.terminal._initialiser_mode('TELEINFORMATIQUE')
        self.octets = 0

    def send(self, octets):
        for octet in octets:
            self.terminal.recevoir(octet)
        self.octets += len(octets)


class TestRendu(unittest.TestCase):

    def setUp(self):
        self.minitel = FauxMinitel()
        self.rendu = TeleinformatiqueRenderer(self.minitel)
        self.rendu.clear()

    def afficher(self, lignes, saisie):
        """Même rendu que TerminalScene. Retourne le nombre d'octets envoyés."""
        avant = self.minitel.octets
        self.rendu.render_lines(lignes, start_row=1)
        self.rendu.separator(ROWS - 1)
        self.rendu.render_input(ROWS, '$ ', saisie)
        return self.minitel.octets - avant

    def verifier(self, lignes, saisie):
        attendu = [l[:COLS].ljust(COLS) for l in lignes]
        attendu.append('-' * COLS)
        attendu.append(('$ ' + saisie[-(COLS - 4):] + '_').ljust(COLS))
        self.assertEqual(self.minitel.terminal.texte()[1:], attendu)

    def test_une_lettre_coute_quelques_octets(self):
        lignes = ['x' * COLS] * (ROWS - 2)
        self.afficher(lignes, 'l')
        self.assertEqual(self.afficher(lignes, 'l'), 0)
        self.assertLessEqual(self.afficher(lignes, 'ls'), 6)
        self.verifier(lignes, 'ls')
        self.assertLessEqual(self.afficher(lignes, 'l'), 6)
        self.verifier(lignes, 'l')

    def test_ecran_exact_apres_des_modifications_aleatoires(self):
        alea = random.Random(1)
        lignes = [''] * (ROWS - 2)
        for _ in range(300):
            if alea.random() < 0.3:   # défilement
                lignes = lignes[1:] + ['']
            for _ in range(alea.randrange(4)):
                longueur = alea.choice([0, 3, 40, COLS])
                lignes[alea.randrange(len(lignes))] = \
                    ''.join(alea.choices('ab ', k=longueur))
            saisie = ''.join(alea.choices('ab ', k=alea.randrange(120)))
            self.afficher(lignes, saisie)
            self.verifier(lignes, saisie)

    def test_effacer_oublie_le_contenu(self):
        self.rendu.write_at(1, 1, 'abc')
        self.rendu.clear()
        self.rendu.write_at(1, 1, 'abc')
        self.assertEqual(self.minitel.terminal.texte()[1].rstrip(), 'abc')

    def test_sequences_ansi_filtrees(self):
        self.rendu.render_lines(['\x1b[31mrouge\x1b[0m\té'])
        self.assertEqual(self.minitel.terminal.texte()[1].rstrip(), 'rouge?')


if __name__ == '__main__':
    unittest.main()
