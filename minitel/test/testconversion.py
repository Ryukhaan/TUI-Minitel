#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests des images : python -m unittest minitel.test.testconversion"""

import unittest

import numpy as np
from PIL import Image

from minitel.simulateur import MinitelVirtuel
from minitel.simulateur.ecran import dessiner
from minitel.tui.core import image as conversion
from minitel.tui.core.image import convertir_image


def afficher(sequence):
    """Écran obtenu, à partir d'attributs quelconques."""
    terminal = MinitelVirtuel()
    for octet in [0x0c, 0x0e, 0x1b, 0x53, 0x1b, 0x46] + sequence:
        terminal.recevoir(octet)
    assert not terminal.anomalies, terminal.anomalies
    return terminal


def lumiere(terminal):
    """Lumière moyenne de chaque pavé affiché, en 72 x 80."""
    pixels = np.asarray(dessiner(terminal))[20:, :][::2, ::2] / 255
    pixels = conversion._vers_lumiere(pixels)
    paves = np.zeros((72, 80))
    for y in range(72):
        haut = y // 3 * 10 + (0, 3, 7)[y % 3]
        paves[y] = pixels[haut:haut + 3].mean(axis=0).reshape(80, 4).mean(axis=1)
    return paves


class TestConversion(unittest.TestCase):

    def test_ecran_conforme_aux_blocs_choisis(self):
        alea = np.random.default_rng(3)
        choix = alea.integers(0, len(conversion._BLOCS), (24, 40))
        # Des suites identiques et des aplats, pour le code de répétition
        choix[5] = choix[5, 0]
        choix[6, 10:30] = 3
        attendu = conversion._VALEURS[choix].reshape(24, 40, 3, 2)
        attendu = attendu.transpose(0, 2, 1, 3).reshape(72, 80)
        obtenu = lumiere(afficher(conversion._encoder(choix)))
        np.testing.assert_allclose(obtenu, attendu, atol=0.01)

    def test_gris_moyens_respectes(self):
        # 20 % n'existe pas sur le Minitel : il doit être simulé
        for gris in (0, 20, 45, 75, 100):
            unie = Image.new('L', (320, 240), round(gris * 2.55))
            moyenne = lumiere(afficher(convertir_image(unie)))[6:-6, 6:-6].mean()
            self.assertAlmostEqual(
                float(conversion._vers_pixel(moyenne)), gris / 100, delta=0.05)

    def test_formats_et_tailles(self):
        for mode, taille in (('RGB', (640, 200)), ('RGBA', (50, 400)),
                             ('P', (3, 3)), ('1', (80, 72)), ('LA', (1, 1))):
            image = Image.new(mode, taille)
            self.assertEqual(len(afficher(convertir_image(image)).texte()), 25)

    def test_image_entiere_visible(self):
        # Un cadre blanc au bord de l'image doit être visible sur ses 4 côtés
        for taille in ((300, 600), (800, 300), (400, 300)):
            image = Image.new('L', taille, 255)
            bord = max(taille) // 15
            image.paste(0, (bord, bord, taille[0] - bord, taille[1] - bord))
            vu = lumiere(afficher(convertir_image(image))) > 0.5
            ys, xs = np.nonzero(vu)
            hauteur, largeur = np.ptp(ys) + 1, np.ptp(xs) + 1
            self.assertTrue(hauteur == 72 or largeur == 80)
            rapport = largeur * 1.2 / hauteur   # 80 x 72 pavés en 4:3
            self.assertAlmostEqual(rapport / (taille[0] / taille[1]), 1, delta=0.06)
            cadre = vu[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            for cote in (cadre[0], cadre[-1], cadre[:, 0], cadre[:, -1]):
                self.assertGreater(cote.mean(), 0.9)
            self.assertFalse(cadre[hauteur // 2, largeur // 2])

    def test_duree_limitee(self):
        degrade = Image.linear_gradient('L')
        rapide = convertir_image(degrade, duree_max=0)
        self.assertLess(len(rapide), 5 * 24 * 40)
        ecart = np.abs(np.diff(lumiere(afficher(rapide)).mean(axis=1)))
        self.assertGreater(ecart.max(), 0)


if __name__ == '__main__':
    unittest.main()
