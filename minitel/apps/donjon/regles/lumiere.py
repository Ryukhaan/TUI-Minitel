"""La torche, et ce que la lumière laisse voir."""
from .zone import BRASERO, OPAQUES

TORCHE_NEUVE = 240   # pas dans une zone sombre
# Portée de la lumière selon le niveau de la torche, de éteinte à vive
PORTEES = (1.7, 2.8, 4.6, 5.9)
PORTEE_BRASERO = 8.5    # plus loin que la torche la plus vive
HAUTEUR_CASE = 1.25     # une case est plus haute que large : sans elle, le rond est un ovale
VU_DE_LOIN = 20         # distance d'où l'on aperçoit un brasero allumé
COUT_BRASERO = 20       # pas de torche pour en rallumer un
VIVE = 3


class Torche:

    def __init__(self):
        self.reste = TORCHE_NEUVE

    @property
    def flamme(self) -> int:
        """Niveau de la torche : 3 vive, 2 baisse, 1 faible, 0 éteinte."""
        part = self.reste / TORCHE_NEUVE
        return VIVE if part > 0.6 else 2 if part > 0.25 else 1 if part > 0 else 0

    def user(self) -> bool:
        """Brûle un pas. Retourne True si la flamme change de niveau."""
        avant = self.flamme
        self.reste = max(0, self.reste - 1)
        return self.flamme < avant


def distance2(dx, dy) -> float:
    """Carré de la distance telle qu'on la voit à l'écran, en largeurs de case."""
    return dx ** 2 + (HAUTEUR_CASE * dy) ** 2


def cases_eclairees(zone, x, y, portee) -> set:
    """Cases visibles depuis (x, y), jusqu'à `portee` cases."""
    n = int(portee)
    return {(i, j) for j in range(y - n, y + n + 1) for i in range(x - n, x + n + 1)
            if distance2(i - x, j - y) <= portee ** 2
            and zone.case(i, j) != ' ' and visible(zone, x, y, i, j)}


def feux(zone) -> dict:
    """Pour chaque brasero allumé, les cases qu'il éclaire."""
    return {(x, y): cases_eclairees(zone, x, y, PORTEE_BRASERO)
            for x, y in zone.trouver(BRASERO)}


def apercu(zone, x, y, i, j) -> bool:
    """Voit-on d'ici le brasero qui brûle là-bas ?"""
    return ((i - x) ** 2 + (j - y) ** 2 <= VU_DE_LOIN ** 2
            and visible(zone, x, y, i, j))


def visible(zone, x, y, i, j) -> bool:
    """Aucun mur ne coupe la ligne entre ces deux cases."""
    n = max(abs(i - x), abs(j - y))
    return all(zone.case(round(x + (i - x) * k / n),
                         round(y + (j - y) * k / n)) not in OPAQUES
               for k in range(1, n))
