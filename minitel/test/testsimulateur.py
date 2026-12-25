#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests du simulateur : python -m unittest minitel.test.testsimulateur"""

import time
import unittest

from minitel.Minitel import Minitel
from minitel.simulateur import MinitelVirtuel, SerieSimulee
from minitel.simulateur.ecran import dessiner


def terminal(*octets):
    t = MinitelVirtuel()
    for morceau in octets:
        for octet in (morceau if isinstance(morceau, bytes) else [morceau]):
            t.recevoir(octet)
    return t


class TestTerminal(unittest.TestCase):

    def test_position_et_texte(self):
        t = terminal(b'\x0c\x1f\x45\x4aBonjour')
        self.assertEqual(t.texte()[5][9:16], 'Bonjour')
        self.assertEqual((t.x, t.y), (17, 5))

    def test_passage_a_la_ligne(self):
        t = terminal(b'\x0c' + b'a' * 41)
        self.assertEqual((t.x, t.y), (2, 2))

    def test_repetition(self):
        self.assertEqual(terminal(b'\x0c-\x12\x44').texte()[1].rstrip(), '-----')

    def test_position_remet_les_attributs(self):
        t = terminal(b'\x0c\x1b\x5dA\x1f\x42\x41B')
        self.assertTrue(t.ecran[1][0].inverse)
        self.assertFalse(t.ecran[2][0].inverse)

    def test_fond_de_zone_attend_un_espace(self):
        t = terminal(b'\x0c\x1b\x54A B')
        self.assertEqual([c.fond for c in t.ecran[1][:3]], [0, 4, 4])

    def test_effacement_de_ligne(self):
        t = terminal(b'\x0cabcdef\x1f\x41\x43\x1b[K')
        self.assertEqual(t.texte()[1].rstrip(), 'ab')

    def test_double_taille(self):
        t = terminal(b'\x0c\x1f\x43\x41\x1b\x4fA')
        self.assertEqual((t.ecran[2][0].partie_y, t.ecran[3][1].partie_y), (0, 1))
        self.assertEqual((t.x, t.y), (3, 3))

    def test_accent(self):
        self.assertEqual(dessiner(terminal(b'\x0c\x19\x42e')).size, (640, 500))
        self.assertFalse(terminal(b'\x0c\x19\x42e').anomalies)

    def test_9600_bauds_refuses(self):
        t = terminal(b'\x1b\x3a\x6b\x7f')
        self.assertEqual(t.vitesse, 1200)
        self.assertTrue(t.anomalies)


class TestAvecMinitel(unittest.TestCase):
    """La classe Minitel doit dialoguer avec le simulateur sans le savoir."""

    def setUp(self):
        self.serie = SerieSimulee()
        self.minitel = Minitel(serie=self.serie)
        self.addCleanup(self.minitel.close)

    def test_negociation_et_debit(self):
        m, t = self.minitel, self.serie.terminal
        self.assertEqual(m.deviner_vitesse(), 1200)
        m.identifier()
        self.assertEqual(m.capacite['nom'], 'Minitel 1B')
        m.definir_vitesse(4800)
        self.assertEqual((m.vitesse, t.vitesse), (4800, 4800))
        self.assertTrue(m.configurer_clavier(etendu=True, minuscule=True))
        self.assertTrue(m.echo(False))

        debut = time.monotonic()
        m.send('x' * 240)
        m.flush()
        self.assertGreaterEqual(time.monotonic() - debut, 0.49)

        self.assertTrue(m.definir_mode('TELEINFORMATIQUE'))
        self.assertEqual(t.colonnes, 80)
        self.assertTrue(m.definir_mode('VIDEOTEX'))
        self.assertEqual(t.colonnes, 40)

        self.serie.touche([0x13, 0x41])
        self.assertEqual(m.recevoir_sequence(attente=1).valeurs, [0x13, 0x41])


if __name__ == '__main__':
    unittest.main()
