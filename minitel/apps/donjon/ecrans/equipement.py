"""Ce que le héros porte, et son sac, dans une fenêtre du côté où il n'est pas.

Une grille de six colonnes, dont la fenêtre montre la moitié où est le curseur :
trois pour l'équipement, trois pour le sac. Les totaux montrent d'avance l'effet d'un
échange. H remplace les icônes par la description ; n'importe quelle touche les ramène.
"""
import textwrap

from minitel.tui.core import Color, GraphicState
from minitel.tui.keyboard import Key
from minitel.tui.mosaique import dessiner
from minitel.tui.window.ops import draw_text

from ..contenu.fiches import (BAGUE, CORPS, DROITE, GAUCHE, JAMBES, LAMPE, TETE,
                              Employable, Piece, raccourcissable)
from ..contenu.objets import OBJETS
from ..contenu.textes import texte
from ..regles.combat import Combat
from ..regles.heros import TAILLE_SAC
from .carte import DIRECTIONS, LARGEUR as LARGEUR_ECRAN
from .coins import LARGEUR_MESSAGE
from .combat import CADRE_H, CADRE_L, CADRE_X, CADRE_Y
from .dessin import fenetre, image
from .fenetre import EcranFenetre

HAUT, LARGEUR, HAUTEUR = 4, 22, 16
LARGEUR_CASE, HAUTEUR_CASE = 6, 4
RANGEE_TOTAUX = HAUT + HAUTEUR - 2
# Emplacement montré à chaque place de la grille, à gauche
PORTES = {(0, 0): BAGUE, (1, 0): TETE, (2, 0): LAMPE,
          (0, 1): DROITE, (1, 1): CORPS, (2, 1): GAUCHE, (1, 2): JAMBES}
SAC = {(3 + i % 3, i // 3): i for i in range(TAILLE_SAC)}
GRIS = GraphicState(fg=Color.GRAY_3)
CLAIR, NEGATIF = GraphicState(fg=Color.GRAY_4), GraphicState(invert=True)
LARGEUR_DETAIL, LIGNES_DETAIL = 18, 6
LARGEUR_CHIFFRES = 23           # d'un nombre, qui peut prendre deux lignes


def chiffres(fiche) -> list:
    """Les nombres d'une fiche, un par ligne."""
    lignes = []
    if isinstance(fiche, Piece):
        if any(fiche.puissance):
            moins, plus = fiche.puissance
            lignes.append(texte('equipement.bonus_degats', moins=moins, plus=plus))
        if fiche.defense:
            lignes.append(texte('equipement.bonus_defense', points=fiche.defense))
        if fiche.competence and fiche.competence.effet:
            lignes.append(texte('equipement.competence', nom=fiche.competence.nom,
                                effet=fiche.competence.effet))
    return lignes + [texte('equipement.trait', points=points, trait=texte(f'trait.{mot}'))
                     for mot, points in fiche.traits.items()]


class EcranEquipement(EcranFenetre):

    def __init__(self, jeu):
        super().__init__(jeu)
        self.place = 3, 0
        self.detail = False
        # La fenêtre laisse voir le héros ; pendant un échange, elle prend la place du menu
        a_droite = not self.partie.echange and self.partie.heros.x % LARGEUR_ECRAN < LARGEUR_ECRAN // 2
        self._gauche = LARGEUR_ECRAN - LARGEUR + 1 if a_droite else 1
        bas = HAUT + HAUTEUR - 1
        self._cadre = (fenetre(self._gauche, HAUT, LARGEUR, HAUTEUR)
                       + draw_text(self._gauche + 2, bas, 'H', NEGATIF)
                       + draw_text(self._gauche + 3, bas, f" {texte('equipement.details')} ")
                       + draw_text(self._gauche + LARGEUR - 8, bas, 'RETOUR', NEGATIF))
        if isinstance(self.partie.echange, Combat):       # le reste de « RETOUR Fuir »
            self._cadre += [m for m in fenetre(CADRE_X, CADRE_Y, CADRE_L, CADRE_H)
                            if m.y == bas and LARGEUR < m.x < CADRE_X + CADRE_L - 2]
        self.icones = {nom: image(f'icone_{nom}') for nom in OBJETS}

    @property
    def _objet(self):
        """Clé de l'objet sous le curseur, ou None."""
        return self._contenu(self.place)[0]

    def _contenu(self, place):
        """(clé, nombre) à cette place."""
        heros = self.partie.heros
        if place in PORTES:
            return heros.equipement[PORTES[place]], 1
        cases = heros.cases()
        return cases[SAC[place]] if SAC[place] < len(cases) else (None, 0)

    # ------------------------------------------------------------------
    # Touches
    # ------------------------------------------------------------------

    def touche(self, touche):
        if self.detail:
            self.detail = False
            return True
        if touche in (Key.RETOUR, 'm'):
            self.jeu.fermer()
            return True
        if touche in DIRECTIONS:
            return self._deplacer(*DIRECTIONS[touche])
        if self._objet is None:
            return False
        if touche == 'h':
            self.detail = True
            return True
        # Pendant un échange, on regarde sans toucher
        if self.partie.echange:
            return False
        if touche in self.partie.heros.raccourcis:
            if not raccourcissable(OBJETS[self._objet]):
                return False
            self.partie.heros.placer(self._objet, touche)
            return True
        if touche in (Key.ENTER, 'e'):
            return self._agir(self._valider)
        if touche == 'p':
            return self._agir(self._poser)
        return False

    def _deplacer(self, dx, dy):
        x, y = self.place
        for _ in range(6):         # saute les coins sans emplacement
            x, y = (x + dx) % 6, (y + dy) % 3
            if (x, y) in PORTES or (x, y) in SAC:
                break
        change, self.place = (x, y) != self.place, (x, y)
        return change

    def _valider(self):
        if self.place in PORTES:
            self.partie.retirer(PORTES[self.place])
        elif isinstance(OBJETS[self._objet], Piece):
            self.partie.porter(self._objet)
        else:
            self.partie.employer_du_sac(self._objet)

    def _poser(self):
        """Toute la case, pour la libérer."""
        self.partie.poser(*self._contenu(self.place), PORTES.get(self.place))

    def _agir(self, geste):
        partie, zone = self.partie, self.partie.zone
        geste()
        # Un ennemi a pu en profiter pour attaquer, ou pour tuer
        if partie.echange or partie.zone is not zone:
            self.jeu.fermer()
        return True

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------

    def devant(self):
        heros, porte = self.partie.heros, self.place in PORTES
        sac = texte('equipement.sac', pris=len(heros.cases()), total=heros.taille_sac)
        mixels = self._cadre + self._totaux()
        for x, nom, montre in ((4, 'porte', porte), (12, 'dans_le_sac', not porte)):
            mixels += draw_text(self._gauche + x, HAUT, f" {texte(f'equipement.{nom}')} ",
                                NEGATIF if montre else CLAIR)
        if self.detail:
            mixels += self._detail()
        else:
            for place in PORTES if porte else SAC:
                mixels += self._case(place)
        coins = self._coins.outil(texte('ecran.equipement'),
                                  f"{sac}  {texte('ecran.or', nombre=heros.or_)}",
                                  self._actions(), self._legende())
        return mixels + list(coins.values())

    def _actions(self):
        """Ce que font E et P ; grisés quand on ne peut que regarder."""
        nom = self._objet
        verbe = ('' if nom is None else 'retirer' if self.place in PORTES
                 else 'porter' if isinstance(OBJETS[nom], Piece) else 'utiliser')
        possible = nom is not None and not self.partie.echange
        return (('E', verbe and texte(f'equipement.{verbe}'), possible),
                ('P', texte('equipement.poser'), possible))

    def _legende(self):
        """Entre les coins : son nom, sa phrase, et ses nombres s'ils tiennent."""
        if self._objet is None:
            return ()
        fiche = OBJETS[self._objet]
        return [fiche.nom, *textwrap.wrap(fiche.phrase, LARGEUR_MESSAGE),
                *(ligne for ligne in chiffres(fiche) if len(ligne) <= LARGEUR_MESSAGE)]

    def _detail(self):
        """À la place des icônes : tout ce qu'on sait de l'objet."""
        fiche, mixels = OBJETS[self._objet], []
        lignes = textwrap.wrap(fiche.detail, LARGEUR_DETAIL)
        nombres = [bout for ligne in chiffres(fiche) for bout in textwrap.wrap(ligne, LARGEUR_DETAIL)]
        for y, ligne in enumerate(lignes, HAUT + 2):
            mixels += draw_text(self._gauche + 2, y, ligne)
        for y, ligne in enumerate(nombres, HAUT + 3 + len(lignes)):
            mixels += draw_text(self._gauche + 2, y, ligne, CLAIR)
        return mixels

    def _totaux(self):
        """Ce que valent ses coups et son armure, et ce qu'ils vaudraient avec l'objet choisi."""
        heros = self.partie.heros
        futurs = heros.apercu(self._objet if self.place in SAC else None)
        mixels, x = [], self._gauche + 2
        for nom, actuel, futur in ((texte('equipement.degats'), sum(heros.attaque) // 2, futurs[0]),
                                   (texte('equipement.defense'), heros.defense, futurs[1])):
            avant, apres = f'{nom} {actuel}', f'>{futur}' if futur != actuel else ''
            mixels += draw_text(x, RANGEE_TOTAUX, avant, CLAIR)
            mixels += draw_text(x + len(avant), RANGEE_TOTAUX, apres)
            x += max(10, len(avant + apres) + 1)
        return mixels

    def _case(self, place):
        x = self._gauche + 2 + LARGEUR_CASE * (place[0] % 3)
        y = HAUT + 2 + HAUTEUR_CASE * place[1]
        nom, nombre = self._contenu(place)
        choisi = place == self.place
        if nom is None:
            vide = texte(f'emplacement.{PORTES[place]}') if place in PORTES else ' .  '
            return draw_text(x, y + 1, vide, NEGATIF if choisi else GRIS)
        points = self.icones[nom]
        if choisi:       # en négatif
            points = [[7 - gris for gris in rangee] for rangee in points]
        mixels = dessiner(points, x, y)
        if raccourcissable(OBJETS[nom]):
            if isinstance(OBJETS[nom], Employable):
                mixels += draw_text(x + 4, y, str(nombre))
            touche = next((t for t, n in self.partie.heros.touches.items()
                           if n == nom), None)
            if touche:
                mixels += draw_text(x + 4, y + 2, touche.upper(), GRIS)
        return mixels
