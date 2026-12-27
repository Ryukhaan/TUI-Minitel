"""Une partie en cours : le monde, le héros et ce qu'il peut y faire."""
import random
from collections import Counter, deque

from ..contenu.fiches import CARTE, PARTOUT, Piece
from ..contenu.monde import MONDE
from ..contenu.objets import OBJETS
from ..contenu.personnages import PERSONNAGES, VITALITE
from ..contenu.textes import texte, textes
from .combat import Combat
from .deplacement import jouer, libre
from .dialogue import Dialogue
from .effets import EFFETS
from .evenements import FaceAFace
from .heros import Heros
from .lumiere import COUT_BRASERO, PORTEES, VIVE, Torche, apercu, cases_eclairees, feux
from .personnage import Personnage
from .zone import (BRASERO, BRASERO_ETEINT, COFFRE, DEPART, ESCALIERS, PORTE,
                   SERRURE, TRAVERSABLES, VERROUS, VOISINS, Zone, ailleurs)

MEMOIRE = 500    # entrées gardées dans la chronique
ACTIONS = {COFFRE, BRASERO_ETEINT, SERRURE, *VERROUS}
OR = 'or'        # dans un coffre ou un tas, à côté des objets


class Partie:

    def __init__(self, alea=random):
        self.alea = alea
        self.zones = {nom: Zone(nom) for nom in MONDE}
        self.feux = {zone: feux(zone) for zone in self.zones.values()}
        self.zone, = (zone for zone in self.zones.values() if zone.trouver(DEPART))
        (x, y), = self.zone.trouver(DEPART)
        self.zone.changer(x, y, self.zone.sol_voisin(x, y))
        self.heros = Heros(x, y)
        self.refuge = self.zone.nom, x, y     # où il se réveille après la mort
        self.depouille = None                 # tas laissé en mourant, posé dans une zone
        self.installes = {}                   # personnage : zone où il est venu vivre
        self.echange = None                   # Combat ou Dialogue en cours
        self.lieu = self.zone.type.lieux[self.zone.case(x, y)]
        self.lieux_visites = {self.lieu}
        self.journal = [message for message in (texte('message.debut'), self.lieu.arrivee) if message]
        # Tout, paroles comprises : (texte, est-ce une parole)
        self.chronique = deque([(message, False) for message in self.journal], maxlen=MEMOIRE)
        self.annonce = self.journal[-1]       # ce que la carte montre, jusqu'au pas suivant
        self._evenements = []
        self.eclairer()

    def dire(self, message):
        self.annonce = message
        self.journal.append(message)
        self.chronique.append((message, False))

    def parole(self, qui, paroles):
        """Une phrase prononcée : dans la chronique seulement."""
        self.chronique.append((texte('message.parole', nom=qui, texte=paroles), True))

    def prendre_evenements(self) -> list:
        """Événements survenus depuis le dernier appel."""
        evenements, self._evenements = self._evenements, []
        return evenements

    # ------------------------------------------------------------------
    # Lumière
    # ------------------------------------------------------------------

    @property
    def lumiere(self) -> int:
        """Niveau d'éclairage autour du héros, de 0 à 3."""
        return self.heros.torche.flamme if self.zone.type.sombre else VIVE

    def illuminee(self, case) -> bool:
        """Un brasero éclaire-t-il cette case ?"""
        return any(case in cases for cases in self.feux[self.zone].values())

    def eclairer(self):
        """Recalcule ce que le héros voit d'où il est."""
        portee = PORTEES[self.lumiere] + self.heros.trait('portee')
        self.eclairees = cases_eclairees(self.zone, self.heros.x, self.heros.y, portee)
        nouvelles = (self.eclairees | self.zone.connues) - self.zone.vues
        if any(self.zone.case(*case) == BRASERO_ETEINT for case in nouvelles):
            self.dire(texte('message.brasero_eteint'))
        self.zone.vues |= nouvelles
        for brasero, cases in self.feux[self.zone].items():
            if apercu(self.zone, self.heros.x, self.heros.y, *brasero):
                self.zone.vues |= cases

    # ------------------------------------------------------------------
    # Actions du joueur : retournent True si quelque chose a changé
    # ------------------------------------------------------------------

    def deplacer(self, dx: int, dy: int) -> bool:
        self.heros.regard = dx, dy
        x, y = self.heros.x + dx, self.heros.y + dy
        if autre := self.zone.occupant(x, y):
            self._aborder(autre)
            self._constater_la_mort()
            return True
        case = self.zone.case(x, y)
        if case == COFFRE:
            self._ouvrir_coffre(x, y)
            return True
        if case == BRASERO_ETEINT:
            return self._rallumer(x, y)
        if case == ' ':
            return self._franchir(x, y)
        if case in ESCALIERS and not self._escalier(x, y, case):
            return self._buter(texte('message.barre.autre'))
        if case == SERRURE:
            return self._ouvrir(x, y)
        if case in VERROUS:
            if VERROUS[case] != (dx, dy):
                return self._buter(texte('message.verrouille'))
            self.zone.changer(x, y, PORTE)
            self.dire(texte('message.verrou_cede'))
            case = PORTE
        if case not in TRAVERSABLES:
            return False

        self.heros.x, self.heros.y = x, y
        if self.zone.type.sombre:
            self._user_la_torche()
        zone = self.zone
        self._entrer(case)
        self._ramasser()
        if self.zone is zone:
            self._laisser_jouer()
        self.eclairer()
        self._constater_la_mort()
        return True

    def agir(self) -> bool:
        """Parle, ouvre ou allume : ce qui est devant le héros, sinon à côté de lui."""
        for dx, dy in (self.heros.regard, *VOISINS):
            x, y = self.heros.x + dx, self.heros.y + dy
            if self.zone.occupant(x, y) or self.zone.case(x, y) in ACTIONS:
                return self.deplacer(dx, dy)
        return self._buter(texte('message.rien_ici'))

    def utiliser(self, touche) -> bool:
        """Utilise l'objet de cet emplacement de raccourci."""
        nom = self.heros.touches.get(touche)
        if nom is None:
            return False
        self.employer_du_sac(nom)
        return True

    def employer_du_sac(self, nom):
        """Emploie un objet hors combat : un geste prend un tour."""
        if self.employer(nom):
            self._laisser_jouer()
            self._constater_la_mort()

    def employer(self, nom, occasion=CARTE) -> bool:
        """Retourne True si l'objet a servi."""
        objet = OBJETS[nom]
        if isinstance(objet, Piece):
            self.dire(texte('message.en_combat'))
            return False
        if not self.heros.objets[nom]:
            self.dire(texte('message.plus_de', nom=objet.nom))
            return False
        if objet.occasion not in (PARTOUT, occasion):
            self.dire(texte('message.pas_maintenant'))
            return False
        # Une liste : tous les effets agissent, même si le premier a suffi
        servi = any([EFFETS[mot](self, force) for mot, force in objet.effets.items()])
        if servi and objet.consommable:
            self.heros.objets[nom] -= 1
        return servi

    def porter(self, nom):
        if self.heros.porter(nom):
            self.dire(texte('message.porte', nom=OBJETS[nom].nom))
            self._finir_geste()
        else:
            self.dire(texte('message.sac_plein'))

    def retirer(self, place):
        nom = self.heros.equipement[place]
        if self.heros.retirer(place):
            self.dire(texte('message.range', nom=OBJETS[nom].nom))
            self._finir_geste()
        else:
            self.dire(texte('message.sac_plein'))

    def poser(self, nom, nombre=1, place=None):
        """Laisse au sol un objet du sac, ou la pièce portée à cette `place`."""
        if self.heros.poser(nom, nombre, place):
            self.zone.poser(self.heros.x, self.heros.y, Counter({nom: nombre}))
            self.dire(texte('message.pose', nom=OBJETS[nom].nom))
            self._finir_geste()
        else:
            self.dire(texte('message.sac_plein'))

    def _finir_geste(self):
        """Un geste d'inventaire prend un tour."""
        self._laisser_jouer()
        self.eclairer()
        self._constater_la_mort()

    def repondre(self, numero) -> bool:
        """Une réponse à l'échange en cours, à partir de 0."""
        return self.echange.choisir(numero)

    def poursuivre(self):
        """Après la pause, l'autre répond."""
        self.echange.poursuivre()
        self._constater_la_mort()

    # ------------------------------------------------------------------
    # Rencontres
    # ------------------------------------------------------------------

    def _affronter(self, echange):
        self.echange = echange
        self._evenements.append(FaceAFace())

    def _aborder(self, autre):
        """Le héros marche sur quelqu'un."""
        if autre.hostile:
            self._affronter(Combat(self, autre))
        else:
            self._affronter(Dialogue(self, autre))

    def _laisser_jouer(self):
        """Chacun joue un tour, jusqu'à ce que l'un atteigne le héros."""
        for autre in list(self.zone.personnages):
            resultat = jouer(self.zone, autre, self.heros, self.alea)
            if resultat == 'remarque':
                self.dire(texte('message.remarque', nom=autre.nom))
            elif resultat == 'contact':
                return self._affronter(Combat(self, autre))

    def transformer(self, autre) -> Personnage:
        """Il montre ce qu'il est vraiment, sans changer de place."""
        vrai = Personnage(PERSONNAGES[autre.modele.devient], *autre.poste)
        vrai.x, vrai.y, vrai.alerte = autre.x, autre.y, True
        self.zone.personnages[self.zone.personnages.index(autre)] = vrai
        return vrai

    def installer(self, autre, nom):
        """Il quitte cette zone et s'installe dans celle qui porte ce nom."""
        self.zone.personnages.remove(autre)
        self.installes[autre.modele.devient] = nom
        self.loger(autre.modele.devient)

    def loger(self, cle):
        zone = self.zones[self.installes[cle]]
        place = next(place for place in zone.places
                     if all(p.poste != place for p in zone.personnages))
        zone.personnages.append(Personnage(PERSONNAGES[cle], *place))

    def apprendre(self, caracteristique, difficulte):
        if self.heros.apprendre(caracteristique, difficulte):
            self._annoncer_progres(caracteristique)

    def endurer(self, part):
        if self.heros.endurer(part):
            self._annoncer_progres(VITALITE)

    def _annoncer_progres(self, caracteristique):
        self.dire(texte(f'message.progres.{caracteristique}',
                        sigle=texte(f'caracteristique.{caracteristique}')[:3].upper(),
                        niveau=self.heros.niveaux[caracteristique]))

    # ------------------------------------------------------------------
    # Mort
    # ------------------------------------------------------------------

    def _constater_la_mort(self):
        if self.heros.vie:
            return
        heros = self.heros
        self.echange = None
        self._evenements.clear()
        for zone in self.zones.values():      # une seule chance de reprendre le précédent
            zone.enlever(self.depouille)
        gardes = heros.importants()
        self.depouille = Counter({nom: nombre for nom, nombre in heros.objets.items()
                                  if nom not in gardes}, **{OR: heros.or_})
        self.zone.poser(heros.x, heros.y, self.depouille)
        heros.or_ = 0
        heros.objets = Counter({nom: heros.objets[nom] for nom in gardes})
        for zone in self.zones.values():
            for autre in zone.personnages:
                autre.retablir()
        nom, *heros.poste = self.refuge
        heros.retablir()
        heros.torche = Torche()
        self.zone = self.zones[nom]
        self.lieu = self.zone.lieu_en(heros.x, heros.y)
        self.dire(texte('message.mort'))
        self.eclairer()

    def _ramasser(self):
        """Prend ce qui est au sol sous le héros, autant que le sac le permet."""
        for tas in self.zone.sol.get((self.heros.x, self.heros.y), ()):
            self.heros.or_ += tas.pop(OR, 0)
            nom = next(iter(+tas), None)
            for objet in list(tas.elements()):
                if self.heros.prendre(objet):
                    tas[objet] -= 1
            if +tas:
                reste = OBJETS[next(iter(+tas))].nom
                self.dire(texte('message.sac_plein_sol', nom=reste))
                continue
            self.zone.enlever(tas)
            if tas is self.depouille:
                self.depouille = None
                self.dire(texte('message.sac_repris'))
            elif nom:
                self.dire(texte('message.ramasse', nom=OBJETS[nom].nom))

    # ------------------------------------------------------------------
    # Conséquences
    # ------------------------------------------------------------------

    def _buter(self, message) -> bool:
        """Dit pourquoi on ne passe pas, sans remplir le journal si l'on insiste."""
        if self.annonce == message:
            return False
        if self.journal[-1] == message:
            self.annonce = message
        else:
            self.dire(message)
        return True

    def _ouvrir(self, x, y) -> bool:
        """Il faut avoir sur soi l'objet que cette porte demande ; on le garde."""
        objet = self.zone.serrures[x, y]
        if not self.heros.possede(objet):
            messages = textes('message.serrure')
            return self._buter(messages.get(objet, messages['autre']))
        self.zone.changer(x, y, PORTE)
        self.dire(texte('message.cle_tourne'))
        self._finir_geste()
        return True

    def _rallumer(self, x, y) -> bool:
        """Le héros donne une part de sa torche ; le brasero ne s'éteint plus."""
        if self.heros.torche.reste <= COUT_BRASERO:
            return self._buter(texte('message.brasero_impossible'))
        self.heros.torche.reste -= COUT_BRASERO
        self.zone.changer(x, y, BRASERO)
        self.feux[self.zone] = feux(self.zone)
        self.dire(texte('message.brasero'))
        self._finir_geste()
        return True

    def _user_la_torche(self):
        if self.heros.torche.user():
            self.dire(texte(f'message.flamme.{self.heros.torche.flamme}'))

    def _escalier(self, x, y, case):
        """Où mène cet escalier : au même endroit, un niveau plus haut ou plus bas."""
        arrivee = ailleurs(self.zones.values(), self.zone, x, y, ESCALIERS[case])
        if arrivee and ESCALIERS.get(arrivee[0].case(*arrivee[1:])) == -ESCALIERS[case]:
            return arrivee
        return None

    def _franchir(self, x, y) -> bool:
        """Le bord de la zone : le monde continue dans celle d'à côté."""
        voisine = ailleurs(self.zones.values(), self.zone, x, y)
        if voisine is None:
            return False
        zone, i, j = voisine
        if zone.case(i, j) not in TRAVERSABLES:
            if zone.dessinee:
                return False
            barres = textes('message.barre')
            return self._buter(barres.get(zone.nom, barres['autre']))
        if autre := zone.occupant(i, j):            # il s'écarte
            libres = [(i + dx, j + dy) for dx, dy in VOISINS if libre(zone, i + dx, j + dy)]
            if not libres:
                return False
            autre.x, autre.y = libres[0]
        if self.zone.type.sombre:
            self._user_la_torche()
        self._changer_de_zone(zone, i, j)
        self._ramasser()
        self.eclairer()
        return True

    def _changer_de_zone(self, zone, x, y):
        for autre in self.zone.personnages:
            autre.retablir()      # personne ne suit le héros dans une autre zone
        self.zone, self.heros.x, self.heros.y = zone, x, y
        if zone.type.abri:
            self.refuge = zone.nom, x, y
        self._visiter(zone.lieu_en(x, y))

    def _entrer(self, case):
        """Prend l'escalier s'il y en a un, et change de lieu si besoin."""
        if case in ESCALIERS:
            self._changer_de_zone(*self._escalier(self.heros.x, self.heros.y, case))
        else:       # une porte appartient au lieu que l'on quitte
            self._visiter(self.zone.type.lieux.get(case, self.lieu))

    def _visiter(self, lieu):
        self.lieu = lieu
        if lieu not in self.lieux_visites:
            self.lieux_visites.add(lieu)
            if lieu.arrivee:
                self.dire(lieu.arrivee)

    def _ouvrir_coffre(self, x, y):
        contenu, nombre = self.zone.coffres[x, y]
        if contenu != OR and not self.heros.prendre(contenu, nombre):
            self.dire(texte('message.sac_plein_coffre'))
            return
        self.zone.ouvrir_coffre(x, y)
        if contenu == OR:
            self.heros.or_ += nombre
            self.dire(texte('message.coffre_or', nombre=nombre))
        else:
            self.dire(texte(f"message.coffre_{'un' if nombre == 1 else 'plusieurs'}",
                            nom=OBJETS[contenu].nom, nombre=nombre))
