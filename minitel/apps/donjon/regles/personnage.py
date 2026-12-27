"""Le personnage commun au héros, aux habitants et aux ennemis."""
from ..contenu.personnages import (CARACTERISTIQUES, CONFIANT, HOSTILE, HUMAIN,
                                   MEFIANT, VITALITE)

LECONS_PAR_POINT = 25
SEUIL_VITALITE = 0.1       # part de la vie qu'un coup doit ôter pour instruire
HUMEURS = (HOSTILE, MEFIANT, CONFIANT)


class Personnage:

    def __init__(self, modele, x=0, y=0):
        self.modele = modele
        self.x, self.y = x, y
        self.poste = x, y             # où il revient
        self.niveaux = {nom: getattr(modele, nom) for nom in CARACTERISTIQUES}
        self.lecons = dict.fromkeys(CARACTERISTIQUES, 0.0)
        self.or_ = modele.or_
        self.humeur = CONFIANT if modele.famille == HUMAIN else HOSTILE
        self.mensonges = set()        # déjà tentés sur lui
        self.retablir()

    def retablir(self):
        """Tout est soigné, et il ne poursuit plus personne."""
        self.x, self.y = self.poste
        self.vie, self.mana = self.vie_max, self.mana_max
        self.membres = {partie: membre.vie for partie, membre in self.modele.membres.items()}
        self.alerte = False           # il a remarqué le héros
        self.pause = 0                # tours sans bouger, sur la carte
        self.regard = 1, 0

    # ------------------------------------------------------------------
    # Fiche
    # ------------------------------------------------------------------

    @property
    def nom(self) -> str:
        """Son nom, pour commencer une phrase."""
        return self.modele.nom[0].upper() + self.modele.nom[1:]

    @property
    def vie_max(self) -> int:
        return 100 + 25 * self.niveaux['vitalite']

    @property
    def mana_max(self) -> int:
        return 25 * self.niveaux['magie']

    def trait(self, mot) -> int:
        """Total de ce trait (voir contenu/fiches.py) sur ce personnage."""
        return self.modele.traits.get(mot, 0)

    @property
    def hostile(self) -> bool:
        return self.humeur == HOSTILE

    # ------------------------------------------------------------------
    # Vie et blessures
    # ------------------------------------------------------------------

    def soigner(self, points) -> int:
        """Retourne les points de vie réellement rendus."""
        gain = min(points, self.vie_max - self.vie)
        self.vie += gain
        return gain

    def encaisser(self, degats):
        self.vie = max(0, self.vie - degats)

    def reste(self, partie) -> int:
        """Ce qu'il reste de vie à cette partie."""
        return self.membres[partie]

    def blesser(self, partie, degats) -> bool:
        """Retourne True si la partie cède."""
        self.membres[partie] = max(0, self.membres[partie] - degats)
        return not self.membres[partie]

    # ------------------------------------------------------------------
    # Humeur et progrès
    # ------------------------------------------------------------------

    def changer_humeur(self, crans, plancher=HOSTILE):
        rang = HUMEURS.index(self.humeur) + crans
        self.humeur = HUMEURS[max(HUMEURS.index(plancher), min(len(HUMEURS) - 1, rang))]

    def apprendre(self, caracteristique, difficulte, lecons=1.0) -> bool:
        """Une leçon, trois fois moindre par niveau d'avance sur la difficulté.

        Retourne True si la caractéristique gagne un point.
        """
        ecart = difficulte - self.niveaux[caracteristique]
        valeur = 3.0 ** ecart if ecart < 0 else min(1.5, 1 + ecart / 4)
        return self._gagner(caracteristique, lecons * valeur)

    def endurer(self, part) -> bool:
        """Leçon de vitalité : `part` de la vie maximale perdue."""
        return self._gagner(VITALITE, part / SEUIL_VITALITE)

    def _gagner(self, caracteristique, lecons):
        self.lecons[caracteristique] += lecons
        if self.lecons[caracteristique] < LECONS_PAR_POINT:
            return False
        self.lecons[caracteristique] -= LECONS_PAR_POINT
        self.niveaux[caracteristique] += 1
        return True

    def part_instructive(self, degats) -> float:
        """Part de vie ôtée par ce coup, nulle pour une égratignure."""
        part = degats / self.vie_max
        return part if part >= SEUIL_VITALITE else 0.0
