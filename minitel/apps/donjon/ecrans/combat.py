"""Le combat : l'ennemi dans un cadre posé sur la carte, et tout se passe sur lui.

     1-3    son nom, et ce qu'il annonce ; sous la vie du héros, ce qu'il vient de perdre
     4-19   l'ennemi ; « < » ou « > » montre la partie visée, « ! » celle qui va frapper, si
            la lumière la laisse voir ; après un coup, le résultat s'écrit dessus, et
            une partie brisée disparaît ; sur le bord du bas, parler et fuir
    20-24   torche, objets et gestes (coins.py) ; au milieu, les objets des touches W, X et V,
            ou un progrès jusqu'à la touche suivante

E frappe avec l'arme, A avec celle de l'autre main, SUITE vise la partie suivante.
Le monstre et son annonce arrivent d'abord, puis les objets, puis la carte autour.
"""
import time

from minitel.tui.core import GraphicState
from minitel.tui.keyboard import Key
from minitel.tui.window.ops import draw_text

from ..contenu.personnages import BRAS1, BRAS2, CORPS, JAMBES, TETE, decoupe
from ..contenu.textes import texte
from .carte import DIRECTIONS
from .dessin import briser, fenetre
from .portrait import DESCENTE, RANGEES_FACE, EcranPortrait

NEGATIF = GraphicState(invert=True)
PAUSE = 0.8          # secondes entre l'action du héros et la réponse de l'autre
CADRE_X, CADRE_Y, CADRE_L, CADRE_H = 7, 4, 28, 16
# Sur un portrait, on ne voit qu'un visage : le reste est au bord
AU_BORD = {TETE: (8, 6), CORPS: (8, 13), BRAS1: (1, 11), BRAS2: (15, 11), JAMBES: (8, 15)}


class EcranCombat(EcranPortrait):

    centre = True
    colonnes = range(CADRE_X + 1, CADRE_X + CADRE_L - 1)

    def __init__(self, jeu):
        self._brisees = ()
        super().__init__(jeu)
        self.combat = self.partie.echange
        self.cible = self._cibles()[0]
        self._reprise = None      # fin de la pause en cours
        self._icones = False      # montrées, une fois le monstre et l'annonce arrivés
        self._carte = jeu.ecrans[0]
        bas = CADRE_Y + CADRE_H - 1
        cadre = fenetre(CADRE_X, CADRE_Y, CADRE_L, CADRE_H)
        if self._autre.modele.dialogue:
            cadre += draw_text(CADRE_X + 2, bas, 'P', NEGATIF)
            cadre += draw_text(CADRE_X + 3, bas, f" {texte('carte.parler')} ")
        fuir = f" {texte('carte.fuir')}"
        x = CADRE_X + CADRE_L - 2 - len(fuir)
        cadre += draw_text(x - 6, bas, 'RETOUR', NEGATIF) + draw_text(x, bas, fuir)
        self._cadre = {(m.x, m.y): m for m in cadre}

    def _points(self):
        points, autre = super()._points(), self._autre
        self._brisees = [partie for partie in autre.membres if not autre.reste(partie)]
        for partie in self._brisees:
            points = briser(points, decoupe(autre.modele.dessin, partie))
        return points

    def _place(self, partie):
        x, y = self.combat.membres[partie].place or AU_BORD[partie]
        return x + self._decalage, y + DESCENTE

    def _cibles(self) -> list:
        return [partie for partie in self.combat.membres if self._autre.reste(partie)]

    # ------------------------------------------------------------------
    # La pause, puis l'autre répond
    # ------------------------------------------------------------------

    def avancer(self):
        if super().avancer():
            return True
        if not self.combat.suite:
            return False
        if self._reprise is None:
            self._reprise = time.monotonic() + PAUSE
        return time.monotonic() >= self._reprise and self._poursuivre()

    def _poursuivre(self):
        self._reprise = None
        self.partie.poursuivre()
        self._suivre()
        return True

    def _suivre(self):
        if len(self._cibles()) + len(self._brisees) < len(self._autre.membres):
            self._dessiner()
        if self.partie.echange is None:
            self.jeu.fermer()
        elif not self._autre.reste(self.cible) and (cibles := self._cibles()):
            self.cible = cibles[0]        # aucune, s'il tombe avec sa dernière partie

    # ------------------------------------------------------------------
    # Touches
    # ------------------------------------------------------------------

    def repondre(self, touche):
        combat, change = self.combat, False
        if combat.suite:                   # abrège la pause
            return self._poursuivre()
        avis, combat.avis = combat.avis, ''       # lu : les objets reviennent
        if touche in DIRECTIONS:
            return self._viser(*DIRECTIONS[touche]) or bool(avis)
        if touche == Key.SUITE:
            cibles = self._cibles()
            self.cible = cibles[(cibles.index(self.cible) + 1) % len(cibles)]
            return True
        if touche == 'e':                  # même sans arme
            change = combat.frapper(self.cible)
        elif touche == Key.RETOUR:
            change = combat.reculer()
        elif touche == 'p':
            change = combat.parler()
        elif nom := self.partie.heros.touches.get(touche):
            change = combat.employer(nom, self.cible)
        self._suivre()
        return change or bool(avis)

    def _viser(self, dx, dy):
        """La partie la plus proche de ce côté, d'abord parmi celles qui sont plutôt en face."""
        x, y = self._place(self.cible)
        choix = []
        for partie in self._cibles():
            i, j = self._place(partie)
            i, j = i - x, 2 * (j - y)            # une rangée est haute comme deux colonnes
            avance, ecart = i * dx + j * dy, abs(i * dy) + abs(j * dx)
            if avance > 0:
                choix.append((ecart > avance, avance + ecart, partie))
        if not choix:
            return False
        self.cible = min(choix)[-1]
        return True

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------

    def scene(self):
        combat = self.combat
        annonce = (combat.texte, combat.mot_cle) if self._parle else ()
        coins = self._coins.combat(self.nom, *annonce, bilan=combat.bilan)
        return self._carte.sous({**self._cadre, **self._centre(), **self._milieu(), **coins})

    def _milieu(self) -> dict:
        if self.combat.avis:
            return {(m.x, m.y): m for m in self._coins.message(self.combat.avis, plein=True)}
        icones = self._coins.icones()
        return icones if self._icones else dict.fromkeys(icones)

    def patienter(self):
        if self.rangees or not self._complet:
            return super().patienter()
        if not self._icones:
            self._icones = True
            return list(self._milieu().values())
        return self._carte.patienter()

    def effacer(self):
        super().effacer()
        self._icones = False
        self._carte.effacer()

    def devant(self):
        if self.rangees:
            return []
        if self.combat.suite:
            return [m for partie, mots in self.combat.marques.items()
                    for m in self._mots(partie, mots)]
        mixels = []
        if alerte := self.combat.alerte:
            mixels += draw_text(*self._place(alerte), '!', NEGATIF)
        x, y = self._place(self.cible)
        sens = self.combat.membres[self.cible].sens
        return mixels + draw_text(x + 1 if sens == '<' else x - 1, y, sens, NEGATIF)

    def _mots(self, partie, mots):
        """Une ligne par mot, centrées sur la partie sans sortir de la scène."""
        x, y = self._place(partie)
        haut = max(RANGEES_FACE[0], min(RANGEES_FACE[-1] + 1, y + 1) - len(mots))
        large = max(map(len, mots))
        gauche = max(self.colonnes[0], min(self.colonnes[-1] + 1 - large, x + 1 - large // 2))
        return [m for i, mot in enumerate(mots)
                for m in draw_text(gauche, haut + i, mot.center(large), NEGATIF)]
