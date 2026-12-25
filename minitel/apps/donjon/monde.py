"""Le monde et les règles du jeu, sans aucun affichage.

Chaque zone est un fichier de zones/, une lettre par case :

    #          mur (ou arbre)
    .  c g t e sol ; la lettre désigne le lieu
    +          porte
    C          coffre
    ^ v < >    porte verrouillée, qui ne s'ouvre qu'en marchant dans ce sens
    1 2        passage vers une autre zone
    @          départ du jeu
"""
from dataclasses import dataclass
from pathlib import Path

ZONES = Path(__file__).parent / 'zones'

VERROUS = {'^': (0, -1), 'v': (0, 1), '<': (-1, 0), '>': (1, 0)}


@dataclass(frozen=True)
class Lieu:
    nom: str            # 28 caractères au plus
    image: str          # fichier de dessins/, 52 x 42 points
    arrivee: str        # message de la première visite, 38 caractères au plus
    sources: tuple = () # parties de l'image qui éclairent par elles-mêmes
    presente: bool = True   # montrer l'image en y entrant


@dataclass(frozen=True)
class TypeZone:
    lieux: dict
    sombre: bool = True     # la torche y est nécessaire, et s'y use
    arbres: bool = False    # les murs sont des arbres
    coffres: tuple = ()     # contenus, dans l'ordre de lecture de la carte


CIERGES = ((22, 17, 30, 25), (5, 27, 11, 37), (41, 27, 47, 37))

MONDE = {
    'village': TypeZone({
        '.': Lieu('VILLAGE DE SALM', 'village', 'Les volets se ferment à votre passage.'),
        'e': Lieu('EGLISE', 'eglise', 'Un air froid monte par les dalles.'),
    }, sombre=False, coffres=(('torches', 2), ('potions', 1))),
    'foret': TypeZone({
        '.': Lieu('FORET', 'foret', 'Entre les troncs, deux yeux brillent.'),
    }, sombre=False, arbres=True, coffres=(('or', 30), ('potions', 1))),
    'grotte': TypeZone({
        '.': Lieu('GROTTE', 'grotte', "L'eau goutte, quelque part.", ((20, 0, 33, 33),)),
        'g': Lieu('LE LAC NOIR', 'grotte', 'Une eau immobile sous la voûte.', ((20, 0, 33, 38),)),
    }, coffres=(('or', 45), ('torches', 1))),
    'catacombes': TypeZone({
        '.': Lieu('GALERIE', 'couloir', "Un courant d'air vient du fond.",
                  presente=False),
        'c': Lieu('CRYPTE DES GISANTS', 'crypte', 'Les gisants semblent dormir.', CIERGES),
        't': Lieu('TEMPLE OUBLIE', 'temple', "L'idole vous suit du regard.",
                  ((0, 20, 5, 28), (47, 20, 51, 28))),
    }, coffres=(('or', 25), ('torches', 1), ('potions', 1), ('or', 80), ('torches', 1))),
}

_LIAISONS = (
    (('village', '1'), ('catacombes', '1')),
    (('village', '2'), ('foret', '1')),
    (('foret', '2'), ('grotte', '1')),
    (('grotte', '2'), ('catacombes', '2')),   # raccourci, verrouillé côté catacombes
)
PASSAGES = {**dict(_LIAISONS), **{b: a for a, b in _LIAISONS}}

SOLS = {sol for zone in MONDE.values() for sol in zone.lieux}
TRAVERSABLES = SOLS | {'+', '1', '2'}
OPAQUES = {'#', '+', ' ', *VERROUS}


class Zone:

    def __init__(self, nom):
        self.nom = nom
        self.type = MONDE[nom]
        texte = (ZONES / f'{nom}.txt').read_text(encoding='ascii')
        self.cases = [list(rangee) for rangee in texte.splitlines()]
        self.vues = set()     # cases déjà éclairées
        self.coffres = dict(zip(self.trouver('C'), self.type.coffres))

    @property
    def largeur(self):
        return len(self.cases[0])

    @property
    def hauteur(self):
        return len(self.cases)

    def trouver(self, signe):
        return [(x, y) for y, rangee in enumerate(self.cases)
                for x, case in enumerate(rangee) if case == signe]

    def case(self, x, y):
        if 0 <= x < self.largeur and 0 <= y < self.hauteur:
            return self.cases[y][x]
        return ' '


@dataclass
class Heros:
    vie: int = 32
    vie_max: int = 40
    mana: int = 9
    mana_max: int = 15
    or_: int = 0
    potions: int = 1
    torches: int = 1

    @property
    def blesse(self) -> bool:
        return self.vie < 0.4 * self.vie_max


TORCHE_NEUVE = 240   # pas dans une zone sombre
SOIN = 15
# Portée de la lumière selon le niveau de la torche, de éteinte à vive
PORTEES = (1.5, 2.5, 4.2, 5.5)
PORTEE_JOUR = 7


class Partie:

    def __init__(self):
        self.zones = {nom: Zone(nom) for nom in MONDE}
        self.zone = self.zones['village']
        (self.x, self.y), = self.zone.trouver('@')
        self.zone.cases[self.y][self.x] = '.'
        self.lieu = self.zone.type.lieux['.']
        self.heros = Heros()
        self.torche = TORCHE_NEUVE
        self.lieux_visites = {self.lieu}
        self.a_presenter = True     # l'image du lieu est à montrer
        self.journal = ['La touche GUIDE affiche les commandes.', self.lieu.arrivee]
        self._eclairer()

    # ------------------------------------------------------------------
    # Lumière
    # ------------------------------------------------------------------

    @property
    def flamme(self) -> int:
        """Niveau de la torche : 3 vive, 2 baisse, 1 faible, 0 éteinte."""
        part = self.torche / TORCHE_NEUVE
        return 3 if part > 0.6 else 2 if part > 0.25 else 1 if part > 0 else 0

    @property
    def lumiere(self) -> int:
        """Niveau d'éclairage du lieu, de 0 à 3."""
        return self.flamme if self.zone.type.sombre else 3

    def _eclairer(self):
        """Cases éclairées depuis la position du héros."""
        portee = PORTEES[self.flamme] if self.zone.type.sombre else PORTEE_JOUR
        n = int(portee)
        self.eclairees = {
            (x, y) for y in range(self.y - n, self.y + n + 1)
            for x in range(self.x - n, self.x + n + 1)
            if (x - self.x) ** 2 + (y - self.y) ** 2 <= portee ** 2
            and self.zone.case(x, y) != ' ' and self._visible(x, y)}
        self.zone.vues |= self.eclairees

    def _visible(self, x, y) -> bool:
        """Aucun mur ne coupe la ligne entre le héros et cette case."""
        n = max(abs(x - self.x), abs(y - self.y))
        return all(self.zone.case(round(self.x + (x - self.x) * i / n),
                                  round(self.y + (y - self.y) * i / n)) not in OPAQUES
                   for i in range(1, n))

    # ------------------------------------------------------------------
    # Actions : retournent True si quelque chose a changé
    # ------------------------------------------------------------------

    def dire(self, message):
        self.journal.append(message)

    def deplacer(self, dx: int, dy: int) -> bool:
        x, y = self.x + dx, self.y + dy
        case = self.zone.case(x, y)
        if case == 'C':
            self._ouvrir_coffre(x, y)
            return True
        if case in VERROUS:
            if VERROUS[case] != (dx, dy):
                message = "Verrouillée de l'autre côté."
                if self.journal[-1] == message:
                    return False
                self.dire(message)
                return True
            self.zone.cases[y][x] = case = '+'
            self.dire('Le verrou cède. Un raccourci !')
        if case not in TRAVERSABLES:
            return False

        self.x, self.y = x, y
        if self.zone.type.sombre and self.torche:
            avant, self.torche = self.flamme, self.torche - 1
            if self.flamme < avant:
                self.dire(('Le noir. Quelque chose respire.',
                           'Vous distinguez à peine les murs.',
                           'La flamme baisse.')[self.flamme])
        if (self.zone.nom, case) in PASSAGES:
            self.a_presenter = True
            nom, passage = PASSAGES[self.zone.nom, case]
            self.zone = self.zones[nom]
            (self.x, self.y), = self.zone.trouver(passage)
            # Le passage est dans le même lieu que le sol qui le borde
            case = next(c for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if (c := self.zone.case(self.x + i, self.y + j)) in SOLS)
        # Une porte appartient au lieu que l'on quitte
        self.lieu = self.zone.type.lieux.get(case, self.lieu)
        if self.lieu not in self.lieux_visites:
            self.lieux_visites.add(self.lieu)
            self.a_presenter |= self.lieu.presente
            self.dire(self.lieu.arrivee)
        self._eclairer()
        return True

    def _ouvrir_coffre(self, x, y):
        contenu, nombre = self.zone.coffres.pop((x, y))
        voisins = (self.zone.case(x + i, y + j)
                   for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        self.zone.cases[y][x] = next(c for c in voisins if c in SOLS)
        if contenu == 'or':
            self.heros.or_ += nombre
            self.dire(f"Dans le coffre : {nombre} pièces d'or.")
        else:
            setattr(self.heros, contenu, getattr(self.heros, contenu) + nombre)
            nom = contenu if nombre > 1 else contenu[:-1]
            self.dire(f'Dans le coffre : {nombre} {nom}.')

    def frapper(self) -> bool:
        self.dire('Votre épée fend le vide.')
        return True

    def pousser(self) -> bool:
        self.dire('Personne à pousser.')
        return True

    def boire(self) -> bool:
        heros = self.heros
        if not heros.potions:
            self.dire('Plus de potion.')
        elif heros.vie == heros.vie_max:
            self.dire("Vous n'êtes pas blessé.")
        else:
            gain = min(SOIN, heros.vie_max - heros.vie)
            heros.potions -= 1
            heros.vie += gain
            self.dire(f'La potion vous rend {gain} PV.')
        return True

    def allumer(self) -> bool:
        if not self.heros.torches:
            self.dire('Plus de torche.')
        elif self.flamme == 3:
            self.dire('Votre torche brûle encore bien.')
        else:
            self.heros.torches -= 1
            self.torche = TORCHE_NEUVE
            self.dire('Une torche neuve. Les ombres reculent.')
            self._eclairer()
        return True
