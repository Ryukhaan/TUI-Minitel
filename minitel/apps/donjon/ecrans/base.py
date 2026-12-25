"""Ce qu'est un écran du jeu.

     1      titre : lieu, et `droite`
     2-15   scène : la seule partie propre à chaque écran
    16-24   bandeau commun à tous les écrans (bandeau.py)

Ainsi, passer d'un écran à l'autre n'envoie que la scène.
"""

RANGEES_SCENE = range(2, 16)


class Ecran:

    def __init__(self, jeu):
        self.jeu = jeu            # pour ouvrir ou fermer un écran
        self.partie = jeu.partie

    @property
    def droite(self) -> str:
        """Texte à droite du titre."""
        return f'{self.partie.heros.or_} or'

    def touche(self, touche) -> bool:
        """Traite une touche. Retourne True s'il faut réafficher."""
        return False

    def scene(self) -> list:
        """Mixels des rangées 2 à 15."""
        return []

    def patienter(self) -> list:
        """Mixels à envoyer pendant que le joueur ne fait rien."""
        return []

    def effacer(self):
        """L'affichage vient d'être effacé : tout est à renvoyer."""
