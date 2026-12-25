"""Simulateur de Minitel 1B, pour tester MoDEM sans matériel.

    from minitel.simulateur import SerieSimulee
    minitel = Minitel(serie=SerieSimulee())

Voir main.py --simulateur pour la version avec fenêtre.
"""
from .serie import SerieSimulee
from .terminal import MinitelVirtuel
