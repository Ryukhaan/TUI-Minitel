from __future__ import annotations
from pathlib import Path
import argparse
import time

from minitel.Minitel import Minitel
from minitel.tui.keyboard import KeyboardController
from minitel.tui.graphics import Graphics
from minitel.tui.scene.manager import SceneManager
from minitel.tui.widget.widget import *

from minitel.apps.terminal.terminal import TerminalScene
from minitel.apps.dekstop.desktop import Desktop as SceneDesktop
from minitel.apps.donjon.jeu import Donjon

PERIPHERIQUE = '/dev/cu.usbserial-A5069RR4'   # sous Windows : 'COM6'


def demarrer(minitel: Minitel, dossier: Path, donjon=False):
    minitel.deviner_vitesse()
    minitel.identifier()

    # Switch to fast mode
    minitel.definir_vitesse(4800)
    minitel.send([0x13, 0x5e])
    minitel.definir_mode('VIDEOTEX')
    minitel.flush()
    minitel.flush_echo()
    minitel.configurer_clavier(etendu = True, curseur = False, minuscule = True)
    minitel.echo(False)
    minitel.curseur(False)
    minitel.efface('tout')

    # minitel.send([0x40, 0x41, 0x42])
    KeyboardController.init(minitel)
    Graphics.init(minitel)
    Graphics.reset_attributes()
    SceneManager.run(Donjon() if donjon else SceneDesktop(start_path=dossier.resolve()))
    # Sans cela, la dernière image resterait et on croirait le programme bloqué
    minitel.efface('tout')
    minitel.flush()
    #SceneManager.run(TerminalScene(Path(".").resolve()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MoDEM, un bureau pour Minitel")
    parser.add_argument('--simulateur', action='store_true',
                        help="affiche un Minitel 1B simulé au lieu du vrai")
    parser.add_argument('--latence', type=float, default=0, metavar='MS',
                        help="simulateur : attente ajoutée à chaque envoi, en ms")
    parser.add_argument('--peripherique', default=PERIPHERIQUE,
                        help="port série du Minitel (défaut : %(default)s)")
    parser.add_argument('--donjon', action='store_true',
                        help="lance directement le jeu ; le quitter ferme MoDEM")
    parser.add_argument('--editeur', action='store_true',
                        help="ouvre l'éditeur du jeu dans le navigateur, sans Minitel")
    parser.add_argument('dossier', nargs='?', type=Path, default=Path("assets"),
                        help="dossier ouvert au démarrage (défaut : assets)")
    args = parser.parse_args()

    if args.editeur:
        from minitel.apps.donjon.editeur.serveur import lancer
        lancer()
    elif args.simulateur:
        from minitel.simulateur import SerieSimulee
        from minitel.simulateur.fenetre import Fenetre
        serie = SerieSimulee(latence=args.latence / 1000)
        Fenetre(serie).executer(
            lambda: demarrer(Minitel(serie=serie), args.dossier, args.donjon))
    else:
        demarrer(Minitel(args.peripherique), args.dossier, args.donjon)
