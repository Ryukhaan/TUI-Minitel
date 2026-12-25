"""Banc d'essai : à partir de quand l'attente devient-elle énervante ?

Le joueur essaie des situations de jeu dont l'affichage est de plus en plus
lourd, et note chacune. Les durées ne sont montrées qu'à la fin, pour ne pas
influencer la note. Chaque note est ajoutée à FICHIER.
"""
import csv
import statistics
import time
from collections import namedtuple
from datetime import datetime
from pathlib import Path

from minitel.tui.core import Color, GraphicState, Mixel
from minitel.tui.graphics import Graphics
from minitel.tui.keyboard import Key, KeyboardController
from minitel.tui.mosaique import caractere, dessiner
from minitel.tui.scene.base import SceneBase
from minitel.tui.scene.manager import SceneManager
from minitel.tui.window.ops import draw_text

FICHIER = Path('essais_latence.csv')
DESSINS = Path(__file__).parent / 'dessins'
NOTES = {'1': 'fluide', '2': 'acceptable', '3': 'énervant'}
DIRECTIONS = {'z': (0, -1), 's': (0, 1), 'q': (-1, 0), 'd': (1, 0),
              Key.UP: (0, -1), Key.DOWN: (0, 1), Key.LEFT: (-1, 0), Key.RIGHT: (1, 0)}
GRIS_CARTE = {' ': 0, '#': 4, '.': 1, 'D': 7}
DEPART = (11, 13)
LIEUX = (('LA CRYPTE', 'crypte'), ('LE LAC NOIR', 'grotte'), ('LE TEMPLE', 'temple'))

TOUT = 99   # le cran le plus lourd : tout l'écran, ou une image sans rapport

# niveaux : nombre de rangées redessinées (voir les méthodes de même nom)
Essai = namedtuple('Essai', 'code titre consigne niveaux')
ESSAIS = (
    Essai('pas', 'UN PAS', 'Marche avec ZQSD', (0, 1, 2, 4, 7, 14, TOUT)),
    Essai('lieu', 'CHANGER DE LIEU', 'ENVOI : changer de lieu', (4, 7, 14)),
    Essai('lieu_libre', 'LIEU SANS ATTENDRE', 'ENVOI, puis marche aussitôt (ZQSD)', (14,)),
    Essai('coup', 'COUP PORTE', 'ENVOI : frapper', (0, 4, 8, 12)),
    Essai('ecran', 'CHANGER D\'ECRAN', 'ENVOI : changer d\'écran, et revenir', (8, 15, 22, TOUT)),
)

INTRO = (
    (3, "Jusqu'où peut-on charger l'écran"),
    (4, "avant que l'attente soit énervante ?"),
    (7, "Joue plusieurs fois chaque situation,"),
    (8, "comme dans une vraie partie."),
    (9, "Puis note ce que tu ressens :"),
    (11, "  1  fluide, je n'y pense pas"),
    (12, "  2  acceptable, mais je le remarque"),
    (13, "  3  énervant, j'arrêterais de jouer"),
    (15, "Une note 3 passe à la situation"),
    (16, "suivante. RETOUR : essai précédent."),
    (17, "SOMMAIRE : quitter."),
    (20, "ENVOI pour commencer"),
)


def _lire(nom):
    return (DESSINS / f'{nom}.txt').read_text(encoding='ascii').splitlines()


def _image(nom):
    return [[int(c) for c in ligne] for ligne in _lire(nom)]


def _jauge(x, y, longueur, valeur, maximum):
    demis = round(valeur / maximum * longueur * 2)
    mixels = []
    for i in range(longueur):
        reste = max(0, min(2, demis - 2 * i))
        mixels.append(Mixel(x + i, y, caractere((48, 52, 60)[reste]), GraphicState(
            fg=Color.WHITE if reste else Color.GRAY_1, semigraphic=True)))
    return mixels


def _filet(y):
    return [Mixel(x, y, caractere(48), GraphicState(fg=Color.GRAY_2, semigraphic=True))
            for x in range(1, 41)]


def _page(*mixels):
    """Écran complet : les cases non dessinées sont vides."""
    cases = {(x, y): Mixel(x, y) for y in range(1, 25) for x in range(1, 41)
             if (x, y) != (40, 24)}   # cette case ferait défiler l'écran
    cases.update({(m.x, m.y): m for m in mixels})
    return cases


class EssaiLatence(SceneBase):

    def __init__(self):
        super().__init__()
        self.images = {nom: _image(nom) for _, nom in LIEUX}
        self.images['couloir'] = _image('couloir')
        # Vue suivante du couloir : la même, retournée
        self.images['couloir2'] = [ligne[::-1] for ligne in self.images['couloir']]
        self.squelette = _image('squelette')
        self.carte = _lire('carte')
        self.phase = 'intro'
        self.numero = self.niveau = 0
        self.notes = {}       # (numéro d'essai, niveau) -> (note, secondes)
        self._en_attente = None   # touche reçue pendant un affichage
        self._recommencer()

    # ------------------------------------------------------------------
    # Déroulement
    # ------------------------------------------------------------------

    @property
    def essai(self):
        return ESSAIS[self.numero]

    def _recommencer(self):
        """Remet la situation à son début, sans mesure."""
        self.x, self.y = DEPART
        self.actions = 0
        self.durees = []
        self._debut = None
        self._reste = []          # étapes d'affichage à envoyer plus tard

    def on_enter(self):
        pass

    def on_resume(self):
        pass

    def on_exit(self):
        pass

    def update(self):
        if self._en_attente is not None:
            touche, self._en_attente = self._en_attente, None
        else:
            _, touche = KeyboardController.poll()
        if touche is None:
            if self._reste:
                self._envoyer(self._reste.pop(0))
                if not self._reste:
                    self._chronometrer()
            return False
        return self._traiter(touche)

    def _traiter(self, touche) -> bool:
        if isinstance(touche, str):
            touche = touche.lower()
        if touche in (Key.SOMMAIRE, Key.CANCEL):
            SceneManager.return_to_caller()
            return True
        if touche == Key.REPETITION:
            Graphics.clear()
            Graphics.clear_buffer()
            self._debut = None
            return True
        if self.phase == 'intro':
            if touche == Key.ENTER:
                self.phase = 'essai'
                return True
            return False
        if self.phase == 'bilan':
            return False

        if touche in NOTES:
            # Rien à noter tant que la situation n'a pas été essayée
            if self.durees:
                self._noter(touche)
                return True
        elif touche == Key.RETOUR:
            return self._reculer()
        elif touche in DIRECTIONS and self.essai.code in ('pas', 'lieu', 'lieu_libre'):
            return self._marcher(*DIRECTIONS[touche])
        elif touche == Key.ENTER and self.essai.code != 'pas':
            self._debut = time.monotonic()
            self.actions += 1
            return True
        return False

    def _marcher(self, dx, dy) -> bool:
        if self.carte[self.y + dy][self.x + dx] not in '.D':
            return False
        self.x += dx
        self.y += dy
        if self.essai.code == 'pas':
            self._debut = time.monotonic()
            self.actions += 1
        elif self._reste:
            # L'image continue d'arriver : on n'envoie que le joueur
            self._envoyer(self._carte())
            return False
        return True

    def _noter(self, touche):
        duree = statistics.median(self.durees)
        self.notes[self.numero, self.niveau] = NOTES[touche], duree
        self._enregistrer(NOTES[touche], duree)
        if touche == '3' or self.niveau + 1 == len(self.essai.niveaux):
            # Écarte d'éventuelles notes plus loin, données avant un retour
            for niveau in range(self.niveau + 1, len(self.essai.niveaux)):
                self.notes.pop((self.numero, niveau), None)
            if self.numero + 1 == len(ESSAIS):
                self.phase = 'bilan'
            else:
                self.numero, self.niveau = self.numero + 1, 0
        else:
            self.niveau += 1
        self._recommencer()

    def _reculer(self) -> bool:
        precedents = [n for n in self.notes if n < (self.numero, self.niveau)]
        if not precedents:
            return False
        self.numero, self.niveau = max(precedents)
        self._recommencer()
        return True

    def _enregistrer(self, note, duree):
        nouveau = not FICHIER.exists()
        liaison = type(Graphics._instance.minitel._minitel).__name__
        with FICHIER.open('a', newline='', encoding='utf-8') as fichier:
            sortie = csv.writer(fichier)
            if nouveau:
                sortie.writerow(['date', 'liaison', 'essai', 'rangees', 'secondes', 'note'])
            sortie.writerow([datetime.now().isoformat(timespec='seconds'), liaison,
                             self.essai.code, self.essai.niveaux[self.niveau],
                             f'{duree:.2f}', note])

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------

    def render(self):
        if SceneManager._scene != self:
            return
        if self.phase == 'intro':
            etapes = [self._page_texte('ESSAI DE LATENCE', INTRO)]
        elif self.phase == 'bilan':
            etapes = [self._page_texte('BILAN', self._bilan())]
        else:
            etapes = getattr(self, '_' + self.essai.code)(
                self.essai.niveaux[self.niveau])

        if self.essai.code == 'lieu_libre' and self._debut:
            self._reste = etapes[1:]
            self._envoyer(etapes[0])
            return
        self._reste = []
        for etape in etapes:
            self._envoyer(etape)
        self._chronometrer()
        # Les touches frappées pendant l'affichage ne s'accumulent pas : seule
        # la dernière compte
        while (touche := KeyboardController.poll()[1]) is not None:
            self._en_attente = touche

    @staticmethod
    def _envoyer(mixels):
        Graphics.update(mixels)

    def _chronometrer(self):
        if self._debut is not None:
            self.durees.append(time.monotonic() - self._debut)
            self._debut = None

    @staticmethod
    def _page_texte(titre, lignes):
        mixels = draw_text(1, 1, f' {titre}'.ljust(40), GraphicState(invert=True))
        for y, texte in lignes:
            mixels += draw_text(2, y, texte)
        return list(_page(*mixels).values())

    def _bilan(self):
        lignes, y = [], 3
        for numero, essai in enumerate(ESSAIS):
            lignes.append((y, essai.titre))
            for note in NOTES.values():
                durees = [d for (n, _), (v, d) in self.notes.items()
                          if n == numero and v == note]
                if durees:
                    y += 1
                    texte = f'{min(durees):.1f}'
                    if len(durees) > 1:
                        texte += f' à {max(durees):.1f}'
                    texte = texte.replace('.', ',')
                    lignes.append((y, f' {note} : {texte} s'))
            y += 1
        # Au plus 5 titres et 3 lignes de notes chacun : jusqu'à la rangée 22
        return lignes + [(24, 'SOMMAIRE : quitter')]

    def _cadre(self):
        """Titre, consigne et notes, communs à toutes les situations."""
        numero = f'{self.niveau + 1}/{len(self.essai.niveaux)} '
        mixels = draw_text(1, 1, f' {self.essai.titre}'.ljust(40 - len(numero)) + numero,
                           GraphicState(invert=True))
        mixels += draw_text(1, 23, self.essai.consigne, GraphicState(fg=Color.GRAY_6))
        x = 1
        for touche, note in NOTES.items():
            mixels += draw_text(x, 24, touche, GraphicState(invert=True))
            mixels += draw_text(x + 2, 24, note)
            x += len(note) + 4
        return mixels

    def _carte(self):
        points = [[GRIS_CARTE[c] for c in ligne] for ligne in self.carte]
        mixels = dessiner(points, 28, 2, contexte=(4, 1))
        # Case du joueur : son point clignote sur le gris du sol
        colonne, rangee = self.x // 2, self.y // 3
        motif = 1 << (self.y % 3 * 2 + self.x % 2)
        mixels[rangee * 13 + colonne] = Mixel(
            28 + colonne, 2 + rangee, caractere(motif),
            GraphicState(fg=Color.WHITE, bg=Color.GRAY_1, blink=True, semigraphic=True))
        mixels += draw_text(33, 17, f'X{self.x:02} Y{self.y:02}',
                            GraphicState(fg=Color.GRAY_6))
        return mixels

    def _exploration(self, nom, image, rangees=14):
        """Étapes d'affichage : textes et carte d'abord, puis l'image par rangée."""
        page = _page(*self._cadre(), *draw_text(1, 17, nom), *_filet(18), *self._carte(),
                     *(Mixel(27, y, caractere(21), GraphicState(
                         fg=Color.GRAY_2, semigraphic=True)) for y in range(2, 16)))
        for i, (heros, pv, maximum) in enumerate(
                (('ALDRIC', 32, 40), ('BRUNE', 18, 22), ('SILAS', 9, 25), ('MAEL', 27, 27))):
            x, y = 1 + i % 2 * 21, 19 + i // 2 * 2
            for m in draw_text(x, y, f'{heros:7}{pv:2}/{maximum}') + _jauge(x, y + 1, 18, pv, maximum):
                page[m.x, m.y] = m

        haut = (14 - rangees) // 2
        for m in dessiner(self.images[image][haut * 3:(haut + rangees) * 3], 1, 2 + haut):
            page[m.x, m.y] = m
        etapes = [[m for (x, y), m in page.items() if x > 26 or not 2 <= y <= 15]]
        return etapes + [[page[x, y] for x in range(1, 27)] for y in range(2, 16)]

    def _pas(self, rangees):
        """La vue change à chaque pas sur ce nombre de rangées ; 0 : image fixe."""
        if not rangees:
            return self._exploration('LA CRYPTE', 'crypte')
        if rangees == TOUT:
            return self._exploration(*LIEUX[self.actions % len(LIEUX)])
        return self._exploration('UN COULOIR', ('couloir', 'couloir2')[self.actions % 2], rangees)

    def _lieu(self, rangees):
        """Image du lieu, de cette hauteur."""
        return self._exploration(*LIEUX[self.actions % len(LIEUX)], rangees)

    _lieu_libre = _lieu

    def _combat(self, pv=14, message='Le squelette vous barre la route.', visible=(0, 12)):
        """:param visible: rangées du squelette affichées, le reste étant vide"""
        mixels = self._cadre()
        mixels += [m for m in dessiner(self.squelette, 1, 2)
                   if visible[0] <= m.y - 2 < visible[1]]
        mixels += draw_text(26, 2, 'ENNEMIS', GraphicState(fg=Color.GRAY_6))
        for i, (nom, vie, maximum) in enumerate(
                (('SQUELETTE', pv, 20), ('SQUELETTE', 6, 20), ('RAT GEANT', 9, 9))):
            y = 3 + 2 * i
            mixels += draw_text(26, y, 'ABC'[i], GraphicState(invert=True))
            mixels += draw_text(28, y, f'{nom} {vie:2}') + _jauge(28, y + 1, 13, vie, maximum)
        mixels += _filet(14) + _filet(19)
        for i, (heros, vie, maximum) in enumerate(
                (('ALDRIC', 32, 40), ('BRUNE', 18, 22), ('SILAS', 9, 25), ('MAEL', 27, 27))):
            y = 15 + i
            mixels += draw_text(1, y, f'{i + 1} {heros:6}', GraphicState(invert=i == 0))
            mixels += _jauge(14, y, 10, vie, maximum) + draw_text(25, y, f'{vie:2}/{maximum}')
        mixels += draw_text(1, 21, message)
        return _page(*mixels)

    def _coup(self, rangees):
        """Le squelette disparaît un instant, sur ce nombre de rangées."""
        if not self.actions:
            return [list(self._combat().values())]
        pv = (14 - 2 * self.actions) % 20 or 20
        message = ('Aldric frappe : 2 PV en moins.',
                   'Brune touche la cible : 2 PV en moins.')[self.actions % 2]
        etapes = [list(self._combat(pv, message).values())]
        if rangees and self._debut is not None:
            etapes.insert(0, list(self._combat(pv, message, (rangees, 12)).values()))
        return etapes

    def _ecran(self, rangees):
        """Passe de l'exploration au combat sur ce nombre de rangées."""
        if rangees == TOUT:
            # Arrivée dans un nouveau niveau : tout est effacé puis renvoyé
            if self._debut is not None:
                Graphics.clear()
                Graphics.clear_buffer()
            return self._exploration(*LIEUX[self.actions % len(LIEUX)])
        exploration = [m for etape in self._exploration('LA CRYPTE', 'crypte') for m in etape]
        page = {(m.x, m.y): m for m in exploration}
        if self.actions % 2:
            page.update({k: m for k, m in self._combat().items() if k[1] <= rangees})
        return [list(page.values())]
