"""État de la partie et règles de déplacement, sans aucun affichage."""
from dataclasses import dataclass

from .dessin import lire


@dataclass(frozen=True)
class Lieu:
    nom: str       # 31 caractères au plus
    image: str     # fichier de dessins/, 52 x 42 points
    arrivee: str   # message de la première visite, 38 caractères au plus


# Sol de la carte -> lieu. Une porte (D) appartient au lieu que l'on quitte.
LIEUX = {
    '.': Lieu('COULOIR', 'couloir', "Un courant d'air vient du fond."),
    'c': Lieu('CRYPTE DES GISANTS', 'crypte', 'Les gisants semblent dormir.'),
    'g': Lieu('LE LAC NOIR', 'grotte', 'Une eau immobile sous la voûte.'),
    't': Lieu('TEMPLE OUBLIE', 'temple', "L'idole vous suit du regard."),
}
SOLS = set(LIEUX) | {'D'}


@dataclass
class Heros:
    nom: str       # 6 lettres au plus
    pv: int
    pv_max: int

    @property
    def en_danger(self) -> bool:
        return self.pv < 0.4 * self.pv_max


class Partie:

    def __init__(self, niveau='niveau1'):
        self.carte = lire(niveau)
        self.y = next(y for y, rangee in enumerate(self.carte) if '@' in rangee)
        self.x = self.carte[self.y].index('@')
        # Le départ est posé sur le même sol que la case voisine
        sol = self.carte[self.y][self.x - 1]
        self.carte[self.y] = self.carte[self.y].replace('@', sol)
        self.lieu = LIEUX[sol]
        self.visites = {self.lieu}
        self.groupe = [Heros('ALDRIC', 32, 40), Heros('BRUNE', 18, 22),
                       Heros('SILAS', 9, 25), Heros('MAEL', 27, 27)]
        self.journal = ['La touche GUIDE affiche les commandes.', self.lieu.arrivee]

    def deplacer(self, dx: int, dy: int) -> bool:
        """Avance d'une case, sauf si un mur l'empêche."""
        sol = self.carte[self.y + dy][self.x + dx]
        if sol not in SOLS:
            return False
        self.x += dx
        self.y += dy
        self.lieu = LIEUX.get(sol, self.lieu)
        if self.lieu not in self.visites:
            self.visites.add(self.lieu)
            self.journal.append(self.lieu.arrivee)
        return True
