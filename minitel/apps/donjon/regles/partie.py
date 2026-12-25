"""Une partie en cours : le monde, le héros et ce qu'il peut y faire."""
from ..contenu.monde import MONDE, PASSAGES
from .evenements import Arrivee
from .heros import Heros
from .lumiere import PORTEE_JOUR, PORTEES, VIVE, cases_eclairees
from .objets import OBJETS
from .zone import COFFRE, DEPART, PORTE, TRAVERSABLES, VERROUS, Zone

ZONE_DE_DEPART = 'village'
# Selon le niveau que la flamme vient d'atteindre
MESSAGES_FLAMME = ('Le noir. Quelque chose respire.',
                   'Vous distinguez à peine les murs.',
                   'La flamme baisse.')


class Partie:

    def __init__(self):
        self.zones = {nom: Zone(nom) for nom in MONDE}
        self.zone = self.zones[ZONE_DE_DEPART]
        (x, y), = self.zone.trouver(DEPART)
        self.zone.changer(x, y, self.zone.sol_voisin(x, y))
        self.heros = Heros(x, y)
        self.lieu = self.zone.type.lieux[self.zone.case(x, y)]
        self.lieux_visites = {self.lieu}
        self.journal = ['La touche GUIDE affiche les commandes.', self.lieu.arrivee]
        self._evenements = [Arrivee(self.lieu)]
        self.eclairer()

    def dire(self, message):
        self.journal.append(message)

    def prendre_evenements(self) -> list:
        """Événements survenus depuis le dernier appel."""
        evenements, self._evenements = self._evenements, []
        return evenements

    # ------------------------------------------------------------------
    # Lumière
    # ------------------------------------------------------------------

    @property
    def lumiere(self) -> int:
        """Niveau d'éclairage du lieu, de 0 à 3."""
        return self.heros.torche.flamme if self.zone.type.sombre else VIVE

    def eclairer(self):
        """Recalcule ce que le héros voit d'où il est."""
        portee = PORTEES[self.lumiere] if self.zone.type.sombre else PORTEE_JOUR
        self.eclairees = cases_eclairees(self.zone, self.heros.x, self.heros.y, portee)
        self.zone.vues |= self.eclairees

    # ------------------------------------------------------------------
    # Actions du joueur : retournent True si quelque chose a changé
    # ------------------------------------------------------------------

    def deplacer(self, dx: int, dy: int) -> bool:
        x, y = self.heros.x + dx, self.heros.y + dy
        case = self.zone.case(x, y)
        if case == COFFRE:
            self._ouvrir_coffre(x, y)
            return True
        if case in VERROUS:
            if VERROUS[case] != (dx, dy):
                return self._buter_sur_le_verrou()
            self.zone.changer(x, y, PORTE)
            self.dire('Le verrou cède. Un raccourci !')
            case = PORTE
        if case not in TRAVERSABLES:
            return False

        self.heros.x, self.heros.y = x, y
        if self.zone.type.sombre:
            self._user_la_torche()
        self._entrer(case)
        self.eclairer()
        return True

    def utiliser(self, touche) -> bool:
        """Utilise l'objet de cet emplacement de raccourci."""
        nom = self.heros.raccourcis.get(touche)
        if nom is None:
            return False
        objet = OBJETS[nom]
        if objet.consommable and not self.heros.objets[nom]:
            self.dire(f'Plus de {nom}.')
        elif objet.effet(self) and objet.consommable:
            self.heros.objets[nom] -= 1
        return True

    # ------------------------------------------------------------------
    # Conséquences
    # ------------------------------------------------------------------

    def _buter_sur_le_verrou(self) -> bool:
        message = "Verrouillée de l'autre côté."
        if self.journal[-1] == message:
            return False
        self.dire(message)
        return True

    def _user_la_torche(self):
        if self.heros.torche.user():
            self.dire(MESSAGES_FLAMME[self.heros.torche.flamme])

    def _entrer(self, case):
        """Suit le passage s'il y en a un, et change de lieu si besoin."""
        arrivee = (self.zone.nom, case) in PASSAGES
        if arrivee:
            nom, passage = PASSAGES[self.zone.nom, case]
            self.zone = self.zones[nom]
            (self.heros.x, self.heros.y), = self.zone.trouver(passage)
            case = self.zone.sol_voisin(self.heros.x, self.heros.y)
        # Une porte appartient au lieu que l'on quitte
        self.lieu = self.zone.type.lieux.get(case, self.lieu)
        if self.lieu not in self.lieux_visites:
            self.lieux_visites.add(self.lieu)
            self.dire(self.lieu.arrivee)
            arrivee |= self.lieu.presente
        if arrivee:
            self._evenements.append(Arrivee(self.lieu))

    def _ouvrir_coffre(self, x, y):
        contenu, nombre = self.zone.ouvrir_coffre(x, y)
        if contenu == 'or':
            self.heros.or_ += nombre
            self.dire(f"Dans le coffre : {nombre} pièces d'or.")
        else:
            self.heros.objets[contenu] += nombre
            self.dire(f"Dans le coffre : {nombre} {contenu}{'s' * (nombre > 1)}.")
