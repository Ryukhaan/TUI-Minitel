"""La torche, et ce que la lumière laisse voir."""
from .zone import OPAQUES

TORCHE_NEUVE = 240   # pas dans une zone sombre
# Portée de la lumière selon le niveau de la torche, de éteinte à vive
PORTEES = (1.5, 2.5, 4.2, 5.5)
PORTEE_JOUR = 7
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


def cases_eclairees(zone, x, y, portee) -> set:
    """Cases visibles depuis (x, y), jusqu'à `portee` cases."""
    n = int(portee)
    return {(i, j) for j in range(y - n, y + n + 1) for i in range(x - n, x + n + 1)
            if (i - x) ** 2 + (j - y) ** 2 <= portee ** 2
            and zone.case(i, j) != ' ' and _visible(zone, x, y, i, j)}


def _visible(zone, x, y, i, j) -> bool:
    """Aucun mur ne coupe la ligne entre ces deux cases."""
    n = max(abs(i - x), abs(j - y))
    return all(zone.case(round(x + (i - x) * k / n),
                         round(y + (j - y) * k / n)) not in OPAQUES
               for k in range(1, n))
