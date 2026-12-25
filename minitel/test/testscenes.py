#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests de navigation : python -m unittest minitel.test.testscenes

MoDEM tourne en entier sur le simulateur. Les boucles et l'écran étant des
singletons, tout le parcours tient dans un seul test.
"""

import tempfile
import threading
import time
import unittest
from pathlib import Path

import main
from minitel.apps.dekstop.desktop import Desktop
from minitel.apps.launcher.launcher import LauncherScene
from minitel.apps.terminal.terminal import TerminalScene
from minitel.Minitel import Minitel
from minitel.simulateur import SerieSimulee
from minitel.tui.scene.manager import SceneManager

SOMMAIRE, ENTREE, ECHAP, BAS = [0x13, 0x46], [0x0d], [0x1b], [0x1b, 0x5b, 0x42]


class TestNavigation(unittest.TestCase):

    def attendre(self, condition, message):
        limite = time.monotonic() + 10
        while not condition():
            self.assertTrue(self.programme.is_alive(), "MoDEM s'est arrêté")
            self.assertLess(time.monotonic(), limite, message)
            self.serie.avancer()
            time.sleep(0.01)

    def aller(self, touche, scene, texte):
        self.serie.touche(touche)
        self.attendre(
            lambda: isinstance(SceneManager._scene, scene)
            and any(texte in ligne for ligne in self.serie.terminal.texte()),
            f"{scene.__name__} / {texte!r} n'est pas apparu")

    def test_echap_depuis_le_sommaire(self):
        with tempfile.TemporaryDirectory() as dossier:
            for nom in ('alpha', 'beta'):
                (Path(dossier) / nom).mkdir()
            self.serie = SerieSimulee()
            self.programme = threading.Thread(
                target=lambda: main.demarrer(Minitel(serie=self.serie), Path(dossier)),
                daemon=True)
            self.programme.start()
            terminal = self.serie.terminal
            self.attendre(lambda: 'Sommaire' in terminal.texte()[24], "pas de bureau")
            bureau = SceneManager._scene

            for _ in range(2):   # le parcours doit pouvoir être refait
                self.aller(SOMMAIRE, LauncherScene, 'ANNUL: retour')
                self.aller(ENTREE, TerminalScene, '$ _')
                self.assertEqual(terminal.mode, 'TELEINFORMATIQUE')
                self.aller(ECHAP, Desktop, 'Sommaire')
                self.assertIs(SceneManager._scene, bureau)
                self.assertEqual(terminal.mode, 'VIDEOTEX')

            # Le bureau répond de nouveau au clavier
            index = bureau.windows['menu'].index
            self.serie.touche(BAS)
            self.attendre(lambda: bureau.windows['menu'].index != index,
                          "le bureau ne répond plus")

            # Sommaire puis Échap, sans ouvrir d'application
            self.aller(SOMMAIRE, LauncherScene, 'ANNUL: retour')
            self.aller(ECHAP, Desktop, 'Sommaire')


if __name__ == '__main__':
    unittest.main()
