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

PERIPHERIQUE = '/dev/cu.usbserial-A5069RR4'   # sous Windows : 'COM6'


def demarrer(minitel: Minitel, dossier: Path):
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
    desktop = SceneDesktop(start_path=dossier.resolve())
    SceneManager.run(desktop)
    #SceneManager.run(TerminalScene(Path(".").resolve()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MoDEM, un bureau pour Minitel")
    parser.add_argument('--simulateur', action='store_true',
                        help="affiche un Minitel 1B simulé au lieu du vrai")
    parser.add_argument('--latence', type=float, default=0, metavar='MS',
                        help="simulateur : attente ajoutée à chaque envoi, en ms")
    parser.add_argument('--peripherique', default=PERIPHERIQUE,
                        help="port série du Minitel (défaut : %(default)s)")
    parser.add_argument('dossier', nargs='?', type=Path, default=Path("assets"),
                        help="dossier ouvert au démarrage (défaut : assets)")
    args = parser.parse_args()

    if args.simulateur:
        from minitel.simulateur import SerieSimulee
        from minitel.simulateur.fenetre import Fenetre
        serie = SerieSimulee(latence=args.latence / 1000)
        Fenetre(serie).executer(
            lambda: demarrer(Minitel(serie=serie), args.dossier))
    else:
        demarrer(Minitel(args.peripherique), args.dossier)
