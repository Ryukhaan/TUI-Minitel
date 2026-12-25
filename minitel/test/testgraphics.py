#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests du rendu Vidéotex : python -m unittest minitel.test.testgraphics"""

import random
import unicodedata
import unittest

from minitel.simulateur import MinitelVirtuel
from minitel.simulateur.ecran import dessiner
from minitel.tui.buffer import MinitelBuffer
from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.encoder import MinitelEncoder
from minitel.tui.graphics import Graphics
from minitel.tui.text import ascii_only, displayable
from minitel.tui.window.ops import draw_line, draw_text


class FauxMinitel:

    def __init__(self):
        self.terminal = MinitelVirtuel()
        self.octets = 0

    def send(self, octets):
        self.octets += len(octets)
        for octet in octets:
            self.terminal.recevoir(octet)

    def flush(self):
        pass


def ecran_de_reference(mixels):
    """Écran obtenu en écrivant chaque case séparément, sans optimisation."""
    minitel = FauxMinitel()
    minitel.send([0x0c])
    for m in mixels:
        for run in MinitelEncoder().encode([m]):
            minitel.send(run)
    return minitel.terminal


class TestRendu(unittest.TestCase):

    def setUp(self):
        # Graphics est un singleton : on en fabrique un neuf pour chaque test
        self.graphics = object.__new__(Graphics)
        self.minitel = FauxMinitel()
        self.graphics.__init__(self.minitel, buffer=MinitelBuffer(),
                               encoder=MinitelEncoder())
        precedent, Graphics._instance = Graphics._instance, self.graphics
        self.addCleanup(setattr, Graphics, '_instance', precedent)
        self.minitel.send([0x0c])
        self.cases = {}

    def afficher(self, mixels):
        """Affiche, vérifie l'écran et retourne le nombre d'octets envoyés."""
        avant = self.minitel.octets
        Graphics.update(mixels)
        self.cases.update({(m.x, m.y): m for m in mixels})
        attendu = ecran_de_reference(self.cases.values())
        self.assertEqual(dessiner(self.minitel.terminal).tobytes(),
                         dessiner(attendu).tobytes())
        self.assertFalse(self.minitel.terminal.anomalies)
        return self.minitel.octets - avant

    def test_espaces_non_envoyes_sur_ecran_vide(self):
        self.assertEqual(self.afficher(draw_text(1, 5, ' ' * 40)), 0)
        self.assertGreater(self.afficher(draw_text(
            1, 5, ' ' * 40, GraphicState(invert=True))), 0)

    def test_un_espace_efface_un_caractere(self):
        self.afficher(draw_text(1, 5, 'abc'))
        self.assertGreater(self.afficher(draw_text(1, 5, '   ')), 0)

    def test_clignotement(self):
        self.afficher(draw_text(1, 1, 'ab', GraphicState(blink=True)))
        self.afficher(draw_text(3, 1, 'cd'))
        rangee = self.minitel.terminal.ecran[1]
        self.assertEqual([c.clignote for c in rangee[:4]],
                         [True, True, False, False])

    def test_texte_apres_un_dessin_a_fond_gris(self):
        mur = GraphicState(bg=Color.GRAY_4, semigraphic=True)
        self.afficher(draw_text(1, 1, '  ', mur) + draw_text(3, 1, '@')
                      + draw_text(4, 1, ' ', mur))
        self.assertEqual([c.fond for c in self.minitel.terminal.ecran[1][:4]],
                         [2, 2, 0, 2])

    def test_repetition(self):
        self.assertLessEqual(self.afficher(draw_line(1, 5, 40)), 7)

    def test_accents(self):
        for forme in ('NFC', 'NFD'):   # NFD : noms de fichiers sous macOS
            self.afficher(draw_text(1, 1, unicodedata.normalize(forme, 'été ça.')))
            rangee = self.minitel.terminal.ecran[1]
            self.assertEqual([c.jeu for c in rangee[:7]],
                             ['G2', 'G0', 'G2', 'G0', 'G2', 'G0', 'G0'])
            self.assertEqual(self.minitel.terminal.texte()[1].rstrip(), 'ete ca.')

    def test_accents_consecutifs(self):
        self.afficher(draw_text(1, 1, 'éééééa'))
        self.assertEqual(self.minitel.terminal.texte()[1].rstrip(), 'eeeeea')

    def test_caracteres_absents_du_minitel(self):
        self.assertEqual(displayable('École l’été… 日\n'), "Ecole l'été. ??")
        self.assertEqual(ascii_only('E\u0301té'), 'Ete')

    def test_titre_defilant(self):
        titre = '/home/pi/Documents/projets/minitel/images/noel'
        self.afficher(draw_text(1, 1, titre[:40]))
        for i in range(1, 6):
            self.assertLessEqual(
                self.afficher(draw_text(1, 1, titre[i:i + 40])), 11)

    def test_ecran_exact_apres_des_modifications_aleatoires(self):
        alea = random.Random(2)
        for _ in range(150):
            mixels = []
            for _ in range(alea.randrange(1, 6)):
                x, y = alea.randint(1, 40), alea.randint(1, 24)
                texte = ''.join(alea.choices('ab  -', k=alea.randint(1, 41 - x)))
                mosaique = alea.random() < 0.2
                etat = GraphicState(
                    fg=alea.choice([Color.WHITE, Color.GRAY_4]),
                    bg=alea.choice([Color.BLACK, Color.GRAY_2]) if mosaique else Color.BLACK,
                    invert=not mosaique and alea.random() < 0.3,
                    blink=alea.random() < 0.2,
                    semigraphic=mosaique)
                mixels += draw_text(x, y, texte, etat)
            self.afficher(mixels)


if __name__ == '__main__':
    unittest.main()
