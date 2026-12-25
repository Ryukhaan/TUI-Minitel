"""Donjon Vidéotex : écran de jeu.

Le bas de l'écran (groupe et journal) est commun à tous les modes, pour ne pas
le renvoyer en passant de l'un à l'autre. L'aide ne remplace que l'image.

     1      bandeau
     2-15   scène : image du lieu (colonnes 1-26) et carte (28-40)
    16      nom du lieu et position
    17      filet
    18-21   groupe
    22-24   journal
"""
from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.mosaique import caractere, dessiner
from minitel.tui.scene.base import SceneBase
from minitel.tui.scene.manager import SceneManager
from minitel.tui.window.ops import draw_text

from .dessin import filet, image, jauge, page
from .monde import LIEUX, Partie

DIRECTIONS = {'z': (0, -1), 's': (0, 1), 'q': (-1, 0), 'd': (1, 0),
              Key.UP: (0, -1), Key.DOWN: (0, 1), Key.LEFT: (-1, 0), Key.RIGHT: (1, 0)}

RANGEES_IMAGE = range(2, 16)
COLONNES_IMAGE = range(1, 27)
# Partie visible de la carte, en points : 13 x 14 cases d'écran
VUE_L, VUE_H = 26, 42
MARGE = 3
GRIS_CARTE = {' ': 0, '#': 4, 'D': 7, **{sol: 1 for sol in LIEUX}}

LIGNES_JOURNAL = 3

AIDE = (
    (3, 'Z', 'nord'), (4, 'S', 'sud'), (5, 'Q', 'ouest'), (6, 'D', 'est'),
    (9, 'REPETITION', 'redessiner'),
    (10, 'SOMMAIRE', 'quitter'),
    (14, 'RETOUR', 'revenir au jeu'),
)


def _cadrer(debut, position, taille, total, pas):
    """Début de la vue, décalé d'environ une demi-vue près d'un bord.

    `pas` est un nombre entier de cases d'écran, pour que la carte reste
    alignée sur la mosaïque.
    """
    while position < debut + MARGE and debut > 0:
        debut -= pas
    while position >= debut + taille - MARGE and debut + taille < total:
        debut += pas
    return debut


class Donjon(SceneBase):

    _partie = None   # conservée tant que MoDEM tourne

    def __init__(self):
        super().__init__()
        if Donjon._partie is None:
            Donjon._partie = Partie()
        self.partie = Donjon._partie
        self.images = {lieu.image: image(lieu.image) for lieu in LIEUX.values()}
        self.vue_x = self.vue_y = 0
        self.aide = False
        self._lieu_affiche = None
        self._rangees_en_attente = []   # rangées de l'image encore à envoyer

    def on_enter(self):
        pass

    def on_resume(self):
        pass

    def on_exit(self):
        pass

    # ------------------------------------------------------------------
    # Clavier
    # ------------------------------------------------------------------

    def update(self):
        _, touche = KeyboardController.poll()
        if touche is None:
            # L'image arrive rangée par rangée quand le joueur ne fait rien :
            # il n'est jamais bloqué, et un lieu traversé vite est abandonné
            if self._rangees_en_attente:
                Graphics.update(self._rangees_en_attente.pop(0))
            return False
        return self._traiter(touche)

    def _traiter(self, touche) -> bool:
        """Retourne True s'il faut réafficher."""
        if isinstance(touche, str):
            touche = touche.lower()
        if touche in (Key.SOMMAIRE, Key.CANCEL):
            SceneManager.return_to_caller()
            return True
        if touche == Key.REPETITION:
            Graphics.clear()
            Graphics.clear_buffer()
            self._lieu_affiche = None
            return True
        if self.aide:
            if touche in (Key.RETOUR, Key.GUIDE, Key.ENTER):
                self.aide = False
                return True
            return False
        if touche == Key.GUIDE:
            self.aide = True
            return True
        if touche in DIRECTIONS:
            return self.partie.deplacer(*DIRECTIONS[touche])
        return False

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------

    def render(self):
        if SceneManager._scene != self:
            return
        if self.aide:
            self._lieu_affiche = None
            self._rangees_en_attente = []
            Graphics.update(self._texte_aide())
        elif self.partie.lieu != self._lieu_affiche:
            self._lieu_affiche = self.partie.lieu
            cases = dessiner(self.images[self.partie.lieu.image], 1, 2)
            largeur = len(COLONNES_IMAGE)
            self._rangees_en_attente = [cases[i:i + largeur]
                                        for i in range(0, len(cases), largeur)]
        # Le plus utile d'abord : le nom du lieu et la carte
        Graphics.update(self._nom())
        Graphics.update(self._bandeau('CRYPTE DE SALM - NIVEAU 1')
                        + self._separateur() + self._carte())
        Graphics.update(self._bas())

    @staticmethod
    def _bandeau(titre):
        return draw_text(1, 1, f' {titre}'.ljust(34) + 'GUIDE ', GraphicState(invert=True))

    def _nom(self):
        position = f'X{self.partie.x:02} Y{self.partie.y:02}'
        return (draw_text(1, 16, self.partie.lieu.nom.ljust(32))
                + draw_text(33, 16, position + ' ', GraphicState(fg=Color.GRAY_6)))

    @staticmethod
    def _separateur():
        return [Mixel(27, y, caractere(21), GraphicState(fg=Color.GRAY_2, semigraphic=True))
                for y in RANGEES_IMAGE]

    def _carte(self):
        carte, x, y = self.partie.carte, self.partie.x, self.partie.y
        self.vue_x = _cadrer(self.vue_x, x, VUE_L, len(carte[0]), 12)
        self.vue_y = _cadrer(self.vue_y, y, VUE_H, len(carte), 21)
        points = []
        for r in range(self.vue_y, self.vue_y + VUE_H):
            rangee = carte[r] if r < len(carte) else ''
            rangee = rangee[self.vue_x:self.vue_x + VUE_L].ljust(VUE_L)
            points.append([GRIS_CARTE[c] for c in rangee])
        mixels = dessiner(points, 28, 2, contexte=(4, 1))

        # Une case d'écran n'a que deux gris : autour du joueur, qui
        # clignote, on ne garde que le sol
        px, py = x - self.vue_x, y - self.vue_y
        case = py // 3 * (VUE_L // 2) + px // 2
        mixels[case] = Mixel(
            28 + px // 2, 2 + py // 3, caractere(1 << py % 3 * 2 + px % 2),
            GraphicState(fg=Color.WHITE, bg=Color.GRAY_1, blink=True, semigraphic=True))
        return mixels

    @staticmethod
    def _texte_aide():
        mixels = []
        for y, touche, action in AIDE:
            mixels += draw_text(2, y, touche, GraphicState(invert=True))
            mixels += draw_text(3 + len(touche), y, action)
        return [m for (x, y), m in page(*mixels).items()
                if x in COLONNES_IMAGE and y in RANGEES_IMAGE]

    def _bas(self):
        return filet(17) + self._groupe() + self._journal()

    def _groupe(self):
        mixels = []
        for i, heros in enumerate(self.partie.groupe):
            x, y = 1 + i % 2 * 21, 18 + i // 2 * 2
            mixels += draw_text(x, y, f'{heros.nom:7}{heros.pv:2}/{heros.pv_max:<2}',
                                GraphicState(blink=heros.en_danger))
            mixels += jauge(x, y + 1, 18, heros.pv, heros.pv_max,
                            Color.GRAY_6 if heros.en_danger else Color.WHITE)
        return mixels

    def _journal(self):
        """Chaque message remplace le plus ancien, sans faire défiler.

        Seuls une ligne et le repère du dernier message sont renvoyés.
        """
        journal, mixels = self.partie.journal, []
        for ligne in range(LIGNES_JOURNAL):
            dernier = len(journal) - 1
            i = dernier - (dernier - ligne) % LIGNES_JOURNAL
            texte = journal[i] if i >= 0 else ''
            # 39 colonnes : écrire la case 24/40 ferait défiler l'écran
            mixels += draw_text(1, 22 + ligne, '>' if i == dernier else ' ')
            mixels += draw_text(2, 22 + ligne, texte[:38].ljust(38),
                                GraphicState(fg=Color.GRAY_5))
        return mixels
