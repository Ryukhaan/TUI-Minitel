"""Donjon Vidéotex : écran de jeu.

     1      lieu et or
     2-15   scène : la carte, l'aide, ou l'image du lieu où l'on arrive
    16      filet
    17-18   journal, entre la carte et le héros pour qu'on le voie changer
    19-24   héros : portrait, vie, mana, raccourcis et torche

L'image d'un lieu s'affiche en changeant de zone et à sa première visite. Une
touche la remplace par la carte. Les rangées 16 à 24 sont communes à tous les
modes, pour ne pas les renvoyer en passant de l'un à l'autre.
"""
from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.mosaique import caractere, dessiner
from minitel.tui.scene.base import SceneBase
from minitel.tui.scene.manager import SceneManager
from minitel.tui.window.ops import draw_text

from .dessin import eclairer, image, jauge, page
from .monde import SOLS, VERROUS, Partie

DIRECTIONS = {'z': (0, -1), 's': (0, 1), 'q': (-1, 0), 'd': (1, 0),
              Key.UP: (0, -1), Key.DOWN: (0, 1), Key.LEFT: (-1, 0), Key.RIGHT: (1, 0)}
# touche : (icône, action de Partie, attribut du héros à compter)
RACCOURCIS = {
    'a': ('epee', 'frapper', None),
    'e': ('botte', 'pousser', None),
    'r': ('potion', 'boire', 'potions'),
    'f': ('torche', 'allumer', 'torches'),
    'w': ('vide', None, None),
    'x': ('vide', None, None),
}

RANGEES_SCENE = range(2, 16)
VUE_L, VUE_H = 40, 14    # partie visible de la carte, en cases
COLONNE_IMAGE = 8        # l'image, large de 26 cases, est centrée
MARGE = 2

AIDE = (
    (2, 'ZQSD', 'marcher'), (3, 'A', 'frapper'), (4, 'E', 'pousser'),
    (5, 'R', 'boire une potion'), (6, 'F', 'allumer une torche'),
    (8, 'REPETITION', 'redessiner'), (9, 'SOMMAIRE', 'quitter'),
    (15, 'RETOUR', 'revenir au jeu'),
)
LEGENDE = ((11, 0b111100, 'coffre'), (12, 0b110011, 'porte'))


def _cadrer(debut, position, taille, total):
    """Début de la vue, recentrée quand la position approche d'un bord."""
    if total <= taille:
        return -((taille - total) // 2)
    if MARGE <= position - debut < taille - MARGE:
        return debut
    return max(0, min(total - taille, position - taille // 2))


def _mosaique(x, y, motif, couleur, fond=Color.BLACK):
    return Mixel(x, y, caractere(motif),
                 GraphicState(fg=couleur, bg=fond, semigraphic=True))


class Donjon(SceneBase):

    _partie = None   # conservée tant que MoDEM tourne

    def __init__(self):
        super().__init__()
        if Donjon._partie is None:
            Donjon._partie = Partie()
        self.partie = Donjon._partie
        self.icones = {touche: image(f'icone_{icone}')
                       for touche, (icone, *_) in RACCOURCIS.items()}
        self.portraits = image('portrait'), image('portrait_blesse')
        self.torches = [image(f'torche{niveau}') for niveau in range(4)]
        self.vue_x = self.vue_y = -100    # sera recentrée
        self.aide = False
        self.presentation = False         # l'image du lieu est affichée
        self._zone_affichee = None
        self._rangees_en_attente = []     # rangées de l'image encore à envoyer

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
            # L'image arrive rangée par rangée : une touche l'interrompt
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
            if self.presentation:
                self._preparer_image()
            return True
        if self.presentation:
            self.presentation = False
            self._rangees_en_attente = []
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
        action = RACCOURCIS.get(touche, (None, None))[1]
        return getattr(self.partie, action)() if action else False

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------

    def render(self):
        if SceneManager._scene != self:
            return
        if self.partie.a_presenter:
            self.partie.a_presenter = False
            self.presentation = True
            self._preparer_image()
            # Une touche frappée en marchant ne doit pas passer l'image
            while KeyboardController.poll()[1] is not None:
                pass
        if self.aide:
            Graphics.update(self._texte_aide())
        elif not self.presentation:
            Graphics.update(self._carte())
        # Les messages d'abord : c'est ce que le joueur attend
        Graphics.update(self._journal())
        Graphics.update(self._titre() + self._filet() + self._heros())

    def _preparer_image(self):
        partie = self.partie
        points = eclairer(image(partie.lieu.image), partie.lumiere, partie.lieu.sources)
        cases = page(*dessiner(points, COLONNE_IMAGE, RANGEES_SCENE[0]))
        self._rangees_en_attente = [[cases[x, y] for x in range(1, 41)]
                                    for y in RANGEES_SCENE]

    def _titre(self):
        droite = ('une touche >' if self.presentation
                  else f'{self.partie.heros.or_} or') + ' '
        return draw_text(1, 1, f' {self.partie.lieu.nom}'.ljust(40 - len(droite)) + droite,
                         GraphicState(invert=True))

    @staticmethod
    def _filet():
        return [_mosaique(x, 16, 0b001100, Color.GRAY_2) for x in range(1, 41)]

    def _carte(self):
        partie, zone = self.partie, self.partie.zone
        if zone is not self._zone_affichee:
            self._zone_affichee = zone
            self.vue_x = self.vue_y = -100
        self.vue_x = _cadrer(self.vue_x, partie.x, VUE_L, zone.largeur)
        self.vue_y = _cadrer(self.vue_y, partie.y, VUE_H, zone.hauteur)
        return [self._case(1 + i, RANGEES_SCENE[0] + j, self.vue_x + i, self.vue_y + j)
                for j in range(VUE_H) for i in range(VUE_L)]

    def _case(self, colonne, rangee, x, y) -> Mixel:
        """Une case de la carte : claire si elle est éclairée, foncée si elle
        a seulement été vue, vide sinon."""
        partie, zone = self.partie, self.partie.zone
        if (x, y) == (partie.x, partie.y):
            return Mixel(colonne, rangee, '@')
        if (x, y) not in zone.vues:
            return Mixel(colonne, rangee)
        clair = (x, y) in partie.eclairees
        case = zone.case(x, y)
        if case == '#':
            if zone.type.arbres:
                return _mosaique(colonne, rangee, 0b011110,
                                 Color.GRAY_3 if clair else Color.GRAY_1)
            return _mosaique(colonne, rangee, 0, Color.WHITE,
                             Color.GRAY_4 if clair else Color.GRAY_1)
        if case in SOLS:
            return Mixel(colonne, rangee)
        if case == 'C':
            return _mosaique(colonne, rangee, 0b111100,
                             Color.GRAY_6 if clair else Color.GRAY_2)
        if case == '+' or case in VERROUS:
            return _mosaique(colonne, rangee, 0b110011,
                             Color.WHITE if clair else Color.GRAY_2)
        # Passage vers une autre zone
        return Mixel(colonne, rangee, '>', GraphicState(
            fg=Color.WHITE if clair else Color.GRAY_4))

    def _journal(self):
        """Les deux derniers messages, le plus récent en bas et en blanc."""
        ancien, dernier = self.partie.journal[-2:]
        return (draw_text(1, 17, f' {ancien}'.ljust(40), GraphicState(fg=Color.GRAY_3))
                + draw_text(1, 18, f'>{dernier}'.ljust(40)))

    def _heros(self):
        heros = self.partie.heros
        mixels = dessiner(self.portraits[heros.blesse], 1, 19)
        # Colonnes 33 à 39 : écrire la case 24/40 ferait défiler l'écran
        mixels += dessiner(self.torches[self.partie.flamme], 33, 19)
        for y, nom, valeur, maximum, couleur in (
                (20, 'VIE', heros.vie, heros.vie_max, Color.WHITE),
                (21, 'MANA', heros.mana, heros.mana_max, Color.GRAY_4)):
            mixels += draw_text(9, y, nom, GraphicState(fg=Color.GRAY_5))
            mixels += jauge(14, y, 12, valeur, maximum, couleur)
            mixels += draw_text(27, y, f'{valeur:2}/{maximum}')
        for i, (touche, (_, _, compte)) in enumerate(RACCOURCIS.items()):
            x = 9 + 4 * i
            nombre = f' {min(getattr(heros, compte), 9)}' if compte else '  '
            mixels += draw_text(x, 22, touche.upper(), GraphicState(invert=True))
            mixels += draw_text(x + 1, 22, nombre, GraphicState(fg=Color.GRAY_6))
            mixels += dessiner(self.icones[touche], x, 23)
        return mixels

    @staticmethod
    def _texte_aide():
        mixels = []
        for y, touche, action in AIDE:
            mixels += draw_text(2, y, touche, GraphicState(invert=True))
            mixels += draw_text(3 + len(touche), y, action)
        for y, motif, nom in LEGENDE:
            mixels += [_mosaique(2, y, motif, Color.WHITE)] + draw_text(4, y, nom)
        mixels += draw_text(2, 13, '> vers une autre zone')
        return [m for (_, y), m in page(*mixels).items() if y in RANGEES_SCENE]
