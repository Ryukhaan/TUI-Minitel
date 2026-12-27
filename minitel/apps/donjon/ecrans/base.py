"""Ce qu'est un écran du jeu. Chacun dessine tout l'écran ; ce qui n'a pas changé n'est pas renvoyé."""


class Ecran:

    outils = False     # l'aide et le menu s'ouvrent d'ici

    def __init__(self, jeu):
        self.jeu = jeu            # pour ouvrir ou fermer un écran
        self.partie = jeu.partie

    def touche(self, touche) -> bool:
        """Traite une touche. Retourne True s'il faut réafficher."""
        return False

    def scene(self) -> list:
        """Mixels de l'écran, coins compris."""
        return []

    def patienter(self) -> list:
        """Mixels à envoyer pendant que le joueur ne fait rien."""
        return []

    def avancer(self) -> bool:
        """Appelé quand il n'y a ni touche ni mixel à envoyer. Retourne True
        si quelque chose a changé."""
        return False

    def effacer(self):
        """L'affichage vient d'être effacé : tout est à renvoyer."""
