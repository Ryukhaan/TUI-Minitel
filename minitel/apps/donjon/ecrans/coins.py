"""Les quatre coins de la carte, du combat et du dialogue, et ce qui les sépare.

     1-3    vie à gauche ; au milieu, le lieu et l'or, ou l'ennemi et ce qu'il
            annonce ; mana à droite
    20-24   torche à gauche, message du moment au milieu, raccourcis à droite

Vie, mana, torche et objets ont toujours la même place : passer de la carte au
combat, ou ouvrir l'inventaire, ne les renvoie pas. En combat, les objets des touches W, X et V sont au milieu.
"""
import textwrap

from minitel.tui.core import Color, GraphicState
from minitel.tui.mosaique import dessiner
from minitel.tui.window.ops import draw_text

from ..contenu.fiches import Employable
from ..contenu.objets import OBJETS
from ..contenu.textes import texte
from ..regles.heros import MAINS_NUES
from .dessin import image

BLANC, NEGATIF = GraphicState(), GraphicState(invert=True)
GRIS = GraphicState(fg=Color.GRAY_4)
EPUISE, TOUCHE_EPUISEE = GraphicState(fg=Color.GRAY_2), GraphicState(fg=Color.GRAY_2, invert=True)
LARGEUR_COIN, RANGEE_BAS = 11, 20
LARGEUR_LIEU, LIGNES_ANNONCE = 18, 2
LARGEUR_NOM = 6                 # d'un objet, à côté de son nombre
COLONNE_MESSAGE, LARGEUR_MESSAGE = 13, 17
OBJETS_MONTRES, ICONES = 'tf', 'wxv'
LARGEUR_ICONE = 6             # la touche, puis quatre cases de dessin
COIN_INTERDIT = 40, 24          # y écrire ferait défiler l'écran


def boite(x, y, largeur, hauteur, cotes) -> list:
    """Un fond noir, bordé d'un trait fin des côtés donnés (h, b, g, d)."""
    l, h = 2 * largeur, 3 * hauteur
    gauche, droite = int('g' in cotes), l - 1 - ('d' in cotes)
    haut, bas = int('h' in cotes), h - 1 - ('b' in cotes)
    points = [[0] * l for _ in range(h)]
    for i in range(gauche, droite + 1):
        for cote, j in (('h', haut), ('b', bas)):
            points[j][i] = 7 * (cote in cotes) or points[j][i]
    for j in range(haut, bas + 1):
        for cote, i in (('g', gauche), ('d', droite)):
            points[j][i] = 7 * (cote in cotes) or points[j][i]
    return [m for m in dessiner(points, x, y) if (m.x, m.y) != COIN_INTERDIT]


def barre(x, longueur, valeur, maximum, teinte, a_droite=False) -> list:
    """Une barre fine sur la rangée 1, précise au point ; elle se vide vers le bord."""
    plein = round(2 * longueur * valeur / max(1, maximum)) or (valeur > 0)
    ligne = [teinte.value] * plein + [Color.GRAY_1.value] * (2 * longueur - plein)
    if a_droite:
        ligne.reverse()
    return dessiner([ligne, ligne, [0] * len(ligne)], x, 1)


class Coins:
    """Chaque méthode publique retourne les cases couvertes : place -> mixel."""

    def __init__(self, partie):
        self.partie = partie
        bas, droite = RANGEE_BAS, 41 - LARGEUR_COIN
        self._cadres = (boite(1, 1, LARGEUR_COIN, 2, 'bd') + boite(droite, 1, LARGEUR_COIN, 2, 'bg')
                        + boite(1, bas, LARGEUR_COIN, 5, 'hd') + boite(droite, bas, LARGEUR_COIN, 5, 'hg'))
        # Le manche est coupé par le bas de l'écran
        self._torches = [dessiner((points[:1] + points[2:])[:12], 3, bas + 1)
                         for points in (image(f'torche{niveau}') for niveau in range(4))]

    def carte(self) -> dict:
        lieu, or_ = self.partie.lieu.nom, texte('ecran.or', nombre=self.partie.heros.or_)
        return self._assembler(self._haut(lieu, or_), self._actions(), self.message(self.partie.annonce))

    def dialogue(self, nom, etat) -> dict:
        return self._assembler(self._haut(nom, etat), self._actions(), self.message(self.partie.annonce))

    def outil(self, titre, dessous='', actions=(), lignes=()) -> dict:
        """Pour un écran du menu. `actions` : (touche, nom, possible), deux au plus ;
        `lignes` : entre les coins du bas, la première plus claire."""
        morceaux = [self._haut(titre, dessous)]
        for y, (touche, nom, possible) in enumerate(actions, RANGEE_BAS + 3):
            morceaux.append(draw_text(42 - LARGEUR_COIN, y, touche, NEGATIF if possible else TOUCHE_EPUISEE)
                            + draw_text(44 - LARGEUR_COIN, y, nom, BLANC if possible else EPUISE))
        if actions:              # vide si rien n'est à dire
            morceaux.append(boite(LARGEUR_COIN + 1, RANGEE_BAS, LARGEUR_LIEU, 5, 'h'))
        for i, ligne in enumerate(lignes[:4]):
            morceaux.append(draw_text(COLONNE_MESSAGE, RANGEE_BAS + 1 + i, ligne, GRIS if i else BLANC))
        return self._assembler(*morceaux)

    def combat(self, nom, annonce='', mot='', bilan='') -> dict:
        heros = self.partie.heros
        x, y = 42 - LARGEUR_COIN, RANGEE_BAS + 3
        gauche = OBJETS.get(heros.touches['a'])
        return self._assembler(self._annonce(nom, annonce, mot), draw_text(1, 3, bilan, NEGATIF),
                               self._geste(x, y, 'E', heros.arme() or MAINS_NUES),
                               self._geste(x, y + 1, 'A', gauche))

    def _assembler(self, *morceaux) -> dict:
        heros = self.partie.heros
        mixels = [*self._cadres, *self._torches[heros.torche.flamme]]
        mixels += draw_text(1, 1, texte('carte.vie')) + draw_text(39, 1, texte('carte.mana'), GRIS)
        mixels += barre(3, 8, heros.vie, heros.vie_max, Color.WHITE)
        mixels += barre(31, 8, heros.mana, heros.mana_max, Color.GRAY_5, True)
        mixels += self._objets()
        for morceau in morceaux:
            mixels += morceau
        return {(m.x, m.y): m for m in mixels if (m.x, m.y) != COIN_INTERDIT}

    # ------------------------------------------------------------------
    # En haut, au milieu
    # ------------------------------------------------------------------

    @staticmethod
    def _haut(nom, dessous):
        return (boite(LARGEUR_COIN, 1, LARGEUR_LIEU + 2, 3, 'gdb')
                + draw_text(LARGEUR_COIN + 1, 1, nom[:LARGEUR_LIEU].center(LARGEUR_LIEU))
                + draw_text(LARGEUR_COIN + 1, 2, dessous.center(LARGEUR_LIEU), GRIS))

    @staticmethod
    def _annonce(nom, annonce, mot):
        """Deux lignes sous le nom, ouvertes sur le cadre du monstre ; le mot en négatif."""
        mixels = boite(LARGEUR_COIN, 1, LARGEUR_LIEU + 2, 3, 'gd')
        mixels += draw_text(LARGEUR_COIN + 1, 1, nom[:LARGEUR_LIEU].center(LARGEUR_LIEU))
        for y, ligne in enumerate(textwrap.wrap(annonce, LARGEUR_LIEU)[:LIGNES_ANNONCE], 2):
            x = LARGEUR_COIN + 1 + (LARGEUR_LIEU - len(ligne)) // 2
            mixels += draw_text(x, y, ligne)
            if mot and mot in ligne:
                mixels += draw_text(x + ligne.rindex(mot), y, mot, NEGATIF)
        return mixels

    # ------------------------------------------------------------------
    # En bas
    # ------------------------------------------------------------------

    def _objets(self):
        heros, x, y = self.partie.heros, 42 - LARGEUR_COIN, RANGEE_BAS + 1
        torches = heros.objets['torche']
        mixels = draw_text(1, y, 'R', NEGATIF if torches else TOUCHE_EPUISEE)
        mixels += draw_text(1, y + 1, str(min(torches, 9)), GRIS if torches else EPUISE)
        for y, touche in enumerate(OBJETS_MONTRES, y):
            nom, fiche, reste, nombre = self._contenu(touche)
            mixels += draw_text(x, y, touche.upper(), NEGATIF if reste else TOUCHE_EPUISEE)
            mixels += draw_text(x + 2, y, nom, BLANC if reste else EPUISE)
            mixels += draw_text(40, y, nombre, GRIS if reste else EPUISE)
        return mixels

    def _contenu(self, touche) -> tuple:
        """(nom court, fiche, ce qu'il en reste, ce qu'on en écrit) pour cette touche."""
        cle = self.partie.heros.touches[touche]
        if cle not in OBJETS:
            return '', None, 0, ''
        fiche, reste = OBJETS[cle], self.partie.heros.objets[cle]
        return (fiche.nom[:LARGEUR_NOM], fiche, reste,
                str(min(reste, 9)) if isinstance(fiche, Employable) and fiche.consommable else '')

    @staticmethod
    def _actions():
        x, y = 42 - LARGEUR_COIN, RANGEE_BAS + 3
        return (draw_text(x, y, 'E', NEGATIF) + draw_text(x + 2, y, texte('carte.agir'))
                + draw_text(x, y + 1, 'M', NEGATIF) + draw_text(x + 2, y + 1, texte('carte.menu')))

    def _geste(self, x, y, touche, piece):
        """Ce que fait cette main ; grisé, avec les tours à attendre, s'il n'est pas prêt."""
        if not (piece and (piece.competence or piece.frappe)):
            return draw_text(x, y, touche, TOUCHE_EPUISEE)
        attente = self.partie.heros.recharges.get(piece.competence, '')
        nom = piece.competence.nom if piece.competence else texte('carte.frapper')
        return (draw_text(x, y, touche, TOUCHE_EPUISEE if attente else NEGATIF)
                + draw_text(x + 1, y, str(attente), GRIS)
                + draw_text(x + 2, y, nom, EPUISE if attente else BLANC))

    def icones(self) -> dict:
        """Les objets des touches W, X et V, entre les deux coins du bas."""
        haut = RANGEE_BAS + 1
        mixels = boite(LARGEUR_COIN + 1, RANGEE_BAS, LARGEUR_LIEU, 5, 'h')
        for i, touche in enumerate(ICONES):
            x = LARGEUR_COIN + 1 + LARGEUR_ICONE * i
            nom, fiche, reste, nombre = self._contenu(touche)
            mixels += draw_text(x, haut, touche.upper(), NEGATIF if reste else TOUCHE_EPUISEE)
            if fiche:
                points = image(f'icone_{self.partie.heros.touches[touche]}')
                if not reste:
                    points = [[min(gris, Color.GRAY_2.value) for gris in rangee] for rangee in points]
                mixels += dessiner(points, x + 1, haut)
                mixels += draw_text(x, haut + 1, nombre, GRIS if reste else EPUISE)
                mixels += draw_text(x, haut + 3, nom, GRIS if reste else EPUISE)
        return {(m.x, m.y): m for m in mixels}

    @staticmethod
    def message(phrase, plein=False) -> list:
        """Au milieu, sur autant de lignes qu'il faut, ou sur toute la hauteur."""
        lignes = textwrap.wrap(phrase, LARGEUR_MESSAGE)
        if not lignes:
            return []
        haut = RANGEE_BAS if plein else 24 - len(lignes)
        mixels = boite(LARGEUR_COIN + 1, haut, LARGEUR_LIEU, 25 - haut, 'h')
        for y, ligne in enumerate(lignes, haut + 1):
            mixels += draw_text(COLONNE_MESSAGE, y, ligne)
        return mixels
