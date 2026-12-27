"""Le personnage du joueur : un personnage, avec son sac et sa torche."""
from collections import Counter

from ..contenu.fiches import BAGUE, CORPS, DROITE, GAUCHE, JAMBES, LAMPE, TETE, Piece
from ..contenu.objets import OBJETS
from ..contenu.personnages import DEXTERITE, FORCE, PERSONNAGES
from .lumiere import Torche
from .personnage import Personnage

TAILLE_SAC = 9          # cases
PAR_CASE = 9            # objets semblables dans une case ; une pièce prend la sienne
EMPLACEMENTS = (TETE, CORPS, DROITE, GAUCHE, JAMBES, BAGUE, LAMPE)

MAINS_NUES = Piece(nom='', phrase='', detail='', emplacement=DROITE, puissance=(1, 3))


class Heros(Personnage):

    def __init__(self, x, y):
        super().__init__(PERSONNAGES['heros'], x, y)
        self.torche = Torche()              # celle qui brûle
        self.objets = Counter(potion=1, torche=1)          # clés d'OBJETS
        self.equipement = dict.fromkeys(EMPLACEMENTS)      # clé d'OBJETS, ou None
        self.equipement[DROITE] = 'epee'
        self.recharges = {}                 # compétence : tours d'attente
        self.carnet = set()                 # ce qu'il a appris en parlant
        # Les touches laissées au joueur : clé d'OBJETS, ou None
        self.raccourcis = {'t': 'potion', 'f': 'ether', 'w': None, 'x': None, 'v': None}

    @property
    def touches(self) -> dict:
        """Tous les raccourcis, dans l'ordre de l'écran : les deux mains et la torche
        ont toujours les leurs."""
        return {'a': self.equipement[GAUCHE], 'e': self.equipement[DROITE], 'r': 'torche',
                **self.raccourcis}

    def placer(self, nom, touche):
        """Met l'objet sur cette touche libre, ou l'en retire s'il y est déjà."""
        y_etait = self.raccourcis[touche] == nom
        for autre, present in self.raccourcis.items():
            if present == nom:
                self.raccourcis[autre] = None
        self.raccourcis[touche] = None if y_etait else nom

    # ------------------------------------------------------------------
    # Équipement
    # ------------------------------------------------------------------

    @property
    def _pieces(self) -> list:
        """Les fiches portées."""
        return [OBJETS[nom] for nom in self.equipement.values() if nom]

    def trait(self, mot):
        return super().trait(mot) + sum(piece.traits.get(mot, 0) for piece in self._pieces)

    def arme(self, main=DROITE) -> Piece:
        """Ce qui frappe dans cette main, ou None. La droite frappe même vide."""
        if nom := self.equipement[main]:
            return OBJETS[nom] if OBJETS[nom].frappe else None
        return MAINS_NUES if main == DROITE else None

    @property
    def attaque(self) -> tuple:
        return self.degats(self.arme() or MAINS_NUES)

    def degats(self, arme) -> tuple:
        """Dégâts d'un coup de cette arme, au moins et au plus."""
        bonus = 1 + self.trait('attaque') / 100
        return tuple(round((5 * self.niveaux[FORCE] + points) * bonus)
                     for points in arme.puissance)

    @property
    def defense(self) -> int:
        total = sum(piece.defense for piece in self._pieces)
        return round(total * (1 + self.trait('protection') / 100))

    @property
    def adresse(self) -> int:
        return self.niveaux[DEXTERITE] + self.trait('adresse')

    def possede(self, nom) -> bool:
        """L'a-t-il sur lui, dans son sac ou porté ?"""
        return self.objets[nom] > 0 or nom in self.equipement.values()

    def apercu(self, nom) -> tuple:
        """(attaque moyenne, défense) s'il portait cette pièce."""
        if nom is None or not isinstance(OBJETS[nom], Piece):
            return self._totaux()
        place = OBJETS[nom].emplacement
        portee, self.equipement[place] = self.equipement[place], nom
        resultat = self._totaux()
        self.equipement[place] = portee
        return resultat

    def _totaux(self):
        return sum(self.attaque) // 2, self.defense

    # Porter, retirer, poser et prendre retournent False, sans rien changer, si
    # le sac déborderait.

    def porter(self, nom) -> bool:
        place = OBJETS[nom].emplacement
        sac = Counter({nom: -1})
        sac[self.equipement[place]] += 1        # peut-être la même pièce
        return self._echanger(sac, {place: nom})

    def retirer(self, place) -> bool:
        return self._echanger({self.equipement[place]: 1}, {place: None})

    # ------------------------------------------------------------------
    # Sac
    # ------------------------------------------------------------------

    @property
    def taille_sac(self) -> int:
        return TAILLE_SAC + self.trait('sac')

    def cases(self) -> list:
        """Le contenu du sac, case par case : (clé, nombre)."""
        cases = []
        for nom, nombre in self.objets.items():
            fiche = OBJETS[nom]
            if isinstance(fiche, Piece):
                taille = 1
            elif fiche.important:
                continue
            else:
                taille = PAR_CASE
            while nombre > 0:
                cases.append((nom, min(nombre, taille)))
                nombre -= taille
        return cases

    def importants(self) -> list:
        """Les objets importants, rangés à part."""
        return [nom for nom in +self.objets if getattr(OBJETS[nom], 'important', False)]

    def prendre(self, nom, nombre=1) -> bool:
        return self._echanger({nom: nombre})

    def poser(self, nom, nombre=1, place=None) -> bool:
        """Se défait d'un objet du sac, ou de la pièce portée à cette `place`."""
        if place:
            return self._echanger({}, {place: None})
        return self._echanger({nom: -nombre})

    def _echanger(self, sac, equipement=()) -> bool:
        """Applique ces changements, sauf si le sac débordait ensuite."""
        avant = self.objets.copy(), self.equipement.copy()
        for nom, nombre in sac.items():
            if nom:
                self.objets[nom] += nombre
        self.equipement.update(equipement)
        if len(self.cases()) <= self.taille_sac:
            return True
        self.objets, self.equipement = avant
        return False

    @property
    def blesse(self) -> bool:
        return self.vie < 0.4 * self.vie_max
