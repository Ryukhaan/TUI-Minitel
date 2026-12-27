"""Le combat de face, chacun son tour.

L'ennemi annonce une attaque, que porte une partie de son corps. Le héros agit,
puis l'attaque a lieu, sauf s'il l'a arrêtée : en frappant cette partie avec assez
d'adresse, ou en la brisant. Une partie brisée emporte ses attaques ; selon sa fiche,
elle le tue ou l'entrave : tous les coups du héros réussissent alors.

Le hasard choisit l'annonce et les réussites. Les chances ne sont jamais montrées. La
partie qui attaque ne l'est que si la torche éclaire assez, et si l'attaque n'est pas
masquée : sinon, le joueur lit l'annonce, essaie et apprend.

Un tour se joue en deux temps, pour qu'on voie chacun : le héros agit, puis, après
une pause (`suite`), l'ennemi agit et annonce. Ce que l'écran montre alors est ici :

     phrase, mot_cle   l'annonce, ou ce qui vient de se passer
     marques           les mots à poser sur chaque partie touchée
     bilan             ce que le héros vient de perdre ou de reprendre
     avis              le reste : un progrès, un bouclier pas encore prêt

Tous les réglages sont ici ou dans les fiches de contenu/.
"""
from collections import Counter

from ..contenu.fiches import COMBAT, DROITE, Piece
from ..contenu.objets import OBJETS
from ..contenu.personnages import (CHARISME, DEXTERITE, FORCE, MASQUEE, MEFIANT, SURS, TETE, TUE,
                                   VISIBILITES, VITALITE, Attaque)
from ..contenu.textes import texte
from .echange import Echange
from .heros import MAINS_NUES

# Chances, en pour cent : à égalité, par point d'écart, et leurs limites
CHANCE_EGALE, CHANCE_PAR_POINT = 50, 10
CHANCE_MIN, CHANCE_MAX = 10, 90
AVANCE_EN_RECULANT = 3      # tours d'avance sur la carte
AVANCE_ENTRAVE = 12         # s'il est entravé
# Quand toutes ses attaques sont brisées
DESARME = Attaque(None, 10, visibilite=MASQUEE, annonce=texte('annonce.desarme'))


class Combat(Echange):

    def __init__(self, partie, autre, il_commence=False):
        super().__init__(partie, autre)
        self.membres = autre.modele.membres
        self.attaque = None         # celle qu'il annonce
        self.arretee = False        # le héros vient de l'annuler
        self.suite = None           # ce qui se passera après la pause
        self.marques = {}
        self.bilan = self.avis = self.phrase = ''
        self._dits = []             # messages déjà montrés autrement que par `avis`
        self.endure = 0.0           # part de vie perdue, apprise si l'on survit
        self.heros.recharges = {}
        if il_commence:
            self._choisir_attaque()
            self._raconter(texte('message.combat.attaque', nom=autre.nom))
            self.suite = self._tour_adverse
        else:
            self.dire(self._annoncer())

    def dire(self, message):
        """Pour la chronique : l'écran le montre déjà à sa façon."""
        self._dits.append(message)
        self.partie.dire(message)

    def _raconter(self, message):
        """À la place de l'annonce, le temps de la pause."""
        self.phrase = message
        self.dire(message)

    def _marquer(self, partie, *mots):
        self.marques[partie] = mots

    # ------------------------------------------------------------------
    # Ce que voit le joueur
    # ------------------------------------------------------------------

    @property
    def annonce(self) -> str:
        if self.attaque is None:
            return ''
        return f'{self.autre.modele.pronom} {self.attaque.annonce}'.replace('*', '')

    @property
    def texte(self) -> str:
        return self.phrase if self.suite else self.annonce

    @property
    def mot_cle(self) -> str:
        """Le mot de l'annonce qui dit d'où viendra le coup."""
        return self.attaque.annonce.split('*')[1] if self.attaque and not self.suite else ''

    @property
    def alerte(self):
        """La partie que le joueur voit prête à frapper, ou None."""
        if self.suite or self.attaque is None:
            return None
        flamme = VISIBILITES[self.attaque.visibilite]
        return self.attaque.partie if flamme and self.partie.lumiere >= flamme else None

    # ------------------------------------------------------------------
    # Chances
    # ------------------------------------------------------------------

    @property
    def entrave(self) -> bool:
        """Il ne peut plus se dérober : une partie qui le permettait est brisée."""
        return any(membre.effet == SURS and not self.autre.reste(partie)
                   for partie, membre in self.membres.items())

    def _chance(self, difficulte, competence) -> int:
        adresse = self.heros.adresse + (competence.adresse if competence else 0)
        chance = CHANCE_EGALE + CHANCE_PAR_POINT * (adresse - difficulte)
        return max(CHANCE_MIN, min(CHANCE_MAX, chance))

    def _degats(self, partie, points, competence) -> int:
        facteur = competence.facteur if competence else 1
        return max(0, int(points * facteur) - self.membres[partie].defense)

    def chance(self, partie, arme=None) -> int:
        """Chances de toucher la tête, ou d'arrêter l'attaque avec une autre partie."""
        arme = arme or self.heros.arme() or MAINS_NUES
        competence = arme.competence
        if self.entrave:
            return 100
        if partie == TETE:
            return self._chance(self.autre.modele.esquive, competence)
        if not self.menace(partie):
            return 100
        if self._degats(partie, self.heros.degats(arme)[0], competence) >= self.autre.reste(partie):
            return 100          # elle va céder
        return self._chance(self.attaque.difficulte, competence)

    def menace(self, partie) -> bool:
        """L'attaque annoncée vient-elle de cette partie ?"""
        return (self.attaque is not None and not self.arretee
                and self.attaque.partie == partie)

    def _reussit(self, chance) -> bool:
        return self.partie.alea.choice(range(100)) < chance

    # ------------------------------------------------------------------
    # Gestes du joueur : retournent True si quelque chose a changé
    # ------------------------------------------------------------------

    def frapper(self, cible, main=DROITE) -> bool:
        """Avec la compétence de l'arme que tient cette main : pas d'autre façon d'attaquer."""
        arme = self.heros.arme(main)
        if arme is None or not self.autre.reste(cible):
            return False
        return self._agir(lambda: self._frapper(cible, arme))

    def employer(self, nom, cible) -> bool:
        """Un objet pris par son raccourci : l'arme frappe la partie visée, le bouclier
        se lève, le reste prend le tour, s'il a servi."""
        if isinstance(OBJETS[nom], Piece) and OBJETS[nom].frappe:
            return self.frapper(cible, OBJETS[nom].emplacement)
        if isinstance(OBJETS[nom], Piece) and OBJETS[nom].competence is None:
            return False
        return self._agir(lambda: self._employer(nom))

    def parler(self) -> bool:
        return self._agir(self._parler) if self.autre.modele.dialogue else False

    def reculer(self) -> bool:
        return self._agir(self._reculer)

    def poursuivre(self):
        """La pause est finie : l'autre répond."""
        suite, self.suite = self.suite, None
        self.marques, self.bilan = {}, ''
        self._suivre(suite)

    def _agir(self, geste) -> bool:
        if self.suite:
            return False
        self.marques, self.bilan, self.avis, self.phrase = {}, '', '', ''
        self._suivre(geste)
        return True

    def _suivre(self, geste):
        """Un message venu d'ailleurs, comme un progrès, devient l'avis."""
        journal, self._dits = self.partie.journal, []
        debut = len(journal)
        geste()
        autres = [message for message in journal[debut:] if message not in self._dits]
        if autres:
            self.avis = autres[-1]

    def _frapper(self, cible, arme):
        autre, membre, competence = self.autre, self.membres[cible], arme.competence
        chance, menace = self.chance(cible, arme), self.menace(cible)
        degats = self._degats(cible, self._tirer(*self.heros.degats(arme)), competence)
        self.suite = lambda: self._tour_adverse(risque=competence.risque if competence else 1)
        if cible == TETE or menace:                  # un geste d'adresse s'apprend
            self.partie.apprendre(DEXTERITE, autre.modele.esquive if cible == TETE
                                  else self.attaque.difficulte)
        reussi = self._reussit(chance)
        if cible == TETE and not reussi:
            self._marquer(cible, texte('combat.rate'))
            self.dire(texte('message.combat.manque', nom=membre.nom))
            return
        if not degats:
            self._marquer(cible, texte('combat.glisse'))
            self.dire(texte('message.combat.glisse'))
            return
        self.partie.apprendre(FORCE, autre.niveaux[VITALITE])
        cede = autre.blesser(cible, degats)
        coup = texte('combat.degats', points=degats)
        message = (texte('message.combat.brise', nom=membre.nom, brise=membre.brise) if cede
                   else texte('message.combat.touche', nom=membre.nom, degats=degats))
        self._marquer(cible, *([membre.brise] if cede else []), coup)
        if cede and membre.effet == TUE:
            self._raconter(texte('message.combat.tombe', nom=autre.nom))
            self.suite = self._vaincre
            return
        if menace and (reussi or cede):
            self.arretee = True
            message = texte('message.combat.arrete', effet=message)
            if not cede:
                self._marquer(cible, texte('combat.pare'), coup)
        elif menace:                                 # il a bien lu, sans réussir
            self._marquer(cible, texte('combat.lent'), coup)
        self.dire(message)

    def _tirer(self, moins, plus) -> int:
        return self.partie.alea.choice(range(moins, plus + 1))

    def _employer(self, nom):
        if not isinstance(OBJETS[nom], Piece):
            avant = self.heros.vie
            if self.partie.employer(nom, COMBAT):
                if gain := self.heros.vie - avant:
                    self.bilan = texte('combat.soin', points=gain)
                self.suite = self._tour_adverse
            return
        competence = OBJETS[nom].competence
        if self.heros.recharges.get(competence):
            self.partie.dire(texte('message.combat.pas_pret', nom=competence.nom))
        else:
            self.heros.recharges[competence] = competence.recharge
            self._raconter(texte('message.combat.protege'))
            self.suite = lambda: self._tour_adverse(defense=competence.defense)

    def _parler(self):
        """Un ennemi diminué se laisse plus facilement convaincre."""
        autre = self.autre
        brisees = sum(not reste for reste in autre.membres.values())
        if self.heros.niveaux[CHARISME] + brisees <= autre.niveaux[CHARISME]:
            self._raconter(texte('message.combat.refuse', nom=autre.nom))
            self.suite = self._tour_adverse
            return
        self.dire(texte('message.combat.baisse', nom=autre.nom))
        autre.humeur, autre.alerte = MEFIANT, False
        self.partie.apprendre(CHARISME, autre.niveaux[CHARISME])
        self._survivre()

    def _reculer(self):
        self._raconter(texte('message.combat.recule'))
        self.suite = self._s_eloigner

    def _s_eloigner(self):
        """Tourner le dos laisse un dernier coup à l'ennemi."""
        autre = self.autre
        self.dire(self._subir() or texte('message.combat.eloigne'))
        if self.heros.vie:
            autre.alerte = True
            autre.pause = AVANCE_ENTRAVE if self.entrave else AVANCE_EN_RECULANT
            self._survivre()

    # ------------------------------------------------------------------
    # Tour de l'ennemi
    # ------------------------------------------------------------------

    def _choisir_attaque(self):
        possibles = [attaque for attaque in self.autre.modele.attaques
                     if self.autre.reste(attaque.partie)]
        self.attaque = self.partie.alea.choice(
            [attaque for attaque in possibles for _ in range(attaque.poids)] or [DESARME])

    def _annoncer(self) -> str:
        self._choisir_attaque()
        return self.annonce

    def _tour_adverse(self, **protection):
        """L'attaque annoncée a lieu, puis la suivante s'annonce : un seul message."""
        effet = self._subir(**protection)
        self.heros.recharges = {competence: tours - 1 for competence, tours
                                in self.heros.recharges.items() if tours > 1}
        self.dire(f'{effet} {self._annoncer()}'.strip())

    def _subir(self, defense=0, risque=1) -> str:
        """Retourne ce que le héros a reçu, en quelques mots."""
        attaque, arretee = self.attaque, self.arretee
        self.attaque, self.arretee = None, False
        if attaque is None or arretee:
            return ''
        degats = max(0, int(attaque.puissance * risque) - self.heros.defense - defense)
        if not degats:
            self.bilan = texte('combat.bloque')
            return texte('message.combat.bloque')
        self.endure += self.heros.part_instructive(degats)
        self.bilan = texte('combat.degats', points=degats)
        self.heros.encaisser(degats)       # la partie constate la mort éventuelle
        return texte('message.combat.recu', degats=degats)

    def _survivre(self):
        self.partie.endurer(self.endure)
        self.partie.echange = None

    def _vaincre(self):
        autre = self.autre
        self.partie.zone.personnages.remove(autre)
        self.heros.or_ += autre.or_
        if autre.or_:
            self.dire(texte('message.combat.butin', nombre=autre.or_))
        for butin, chance in autre.modele.butin:
            if chance < 100 and not self._reussit(chance):
                continue
            if self.heros.prendre(butin):
                self.dire(texte('message.ramasse', nom=OBJETS[butin].nom))
            else:
                self.partie.zone.poser(autre.x, autre.y, Counter({butin: 1}))
                self.dire(texte('message.sac_plein_sol', nom=OBJETS[butin].nom))
        self._survivre()
