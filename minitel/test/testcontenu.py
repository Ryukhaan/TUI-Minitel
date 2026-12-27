#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Contrôle du vrai contenu, celui que l'éditeur écrit : le jeu peut-il tourner avec ?
python -m unittest minitel.test.testcontenu

Une clé introuvable ou une zone inachevée ne sont pas des erreurs : l'éditeur les signale."""

import os
import subprocess
import sys
import unittest

from minitel.test import VRAI

DONJON = 'minitel.test.testdonjon'
CONTROLES = (f'{DONJON}.TestMonde.test_zones_valides',
             f'{DONJON}.TestMonde.test_objets_connus_et_dessines',
             f'{DONJON}.TestMonde.test_textes_et_images_aux_dimensions',
             f'{DONJON}.TestPersonnage.test_textes_et_dessins',
             f'{DONJON}.TestPersonnage.test_une_lettre_par_personnage',
             f'{DONJON}.TestTextes.test_langues_completes',
             f'{DONJON}.TestTextes.test_messages_assez_courts')


class TestContenu(unittest.TestCase):

    def test_le_vrai_contenu(self):
        """Dans un autre processus : celui-ci a déjà chargé le contenu figé."""
        fin = subprocess.run([sys.executable, '-m', 'unittest', *CONTROLES], text=True,
                             capture_output=True, env={**os.environ, 'DONJON_CONTENU': str(VRAI)})
        self.assertEqual(fin.returncode, 0, fin.stderr)


if __name__ == '__main__':
    unittest.main()
