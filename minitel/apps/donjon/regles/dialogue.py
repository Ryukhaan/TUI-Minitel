"""Le dialogue : des répliques, une humeur, et parfois un mensonge."""
from ..contenu.personnages import CHARISME, HOSTILE, MEFIANT
from ..contenu.textes import texte
from .combat import Combat
from .commerce import Boutique
from .echange import Echange, Option
from .lumiere import TORCHE_NEUVE, Torche


class Dialogue(Echange):

    def __init__(self, partie, autre):
        super().__init__(partie, autre)
        partie.dire(texte('message.dialogue.parle', nom=autre.modele.nom))
        partie.annonce = ''           # son nom est déjà à l'écran
        self._aller('mefiant' if autre.humeur == MEFIANT else 'debut')

    def _aller(self, nom):
        self.replique = self.autre.modele.dialogue[nom]
        self.partie.parole(self.autre.nom, self.replique.texte)
        if (self.replique.ment
                and self.autre.niveaux[CHARISME] <= self.heros.niveaux[CHARISME]):
            self.partie.dire(texte('message.dialogue.regard', nom=self.autre.nom))

    @property
    def etat(self):
        return texte(f'humeur.{self.autre.humeur}')

    @property
    def texte(self):
        return self.replique.texte

    def _choix(self):
        """Les réponses à portée : argument connu, mensonge pas encore tenté."""
        return [choix for choix in self.replique.choix
                if (choix.argument is None or choix.argument in self.heros.carnet)
                and choix.texte not in self.autre.mensonges]

    def options(self):
        return [Option(choix.texte, possible=self.heros.or_ >= choix.offre)
                for choix in self._choix()]

    def revenir(self):
        self.partie.echange = None
        return True

    def choisir(self, numero):
        choix = self._choix()
        if not (0 <= numero < len(choix) and self.heros.or_ >= choix[numero].offre):
            return False
        choix = choix[numero]
        if choix.soigne and self.heros.vie == self.heros.vie_max:
            self.partie.dire(texte('message.pas_blesse'))
            return True
        if choix.rallume and self.heros.torche.reste == TORCHE_NEUVE:
            self.partie.dire(texte('message.torche_vive'))
            return True
        self.partie.parole(texte('message.vous'), choix.texte)
        suite, crans = choix.suite, choix.humeur
        self.heros.or_ -= choix.offre
        self.autre.or_ += choix.offre
        if choix.note and choix.note not in self.heros.carnet:
            self.heros.carnet.add(choix.note)
            self.partie.dire(texte('message.dialogue.note', note=texte(f'note.{choix.note}')))
        if choix.echec:
            self.autre.mensonges.add(choix.texte)
            if self._croit():
                self.partie.dire(texte('message.dialogue.croit', nom=self.autre.nom))
                self.partie.apprendre(CHARISME, self.autre.niveaux[CHARISME])
            else:
                self.partie.dire(texte('message.dialogue.doute', nom=self.autre.nom))
                suite, crans = choix.echec, crans - 1
        # Dans un abri, personne ne tire l'arme
        self.autre.changer_humeur(crans, MEFIANT if self.partie.zone.type.abri else HOSTILE)
        if self.autre.hostile:
            self.autre.alerte = True
            if self.autre.modele.devient:
                self.autre = self.partie.transformer(self.autre)
            self.partie.echange = Combat(self.partie, self.autre, il_commence=not choix.demasque)
        elif choix.rejoint:
            self.partie.installer(self.autre, choix.rejoint)
            self.partie.dire(texte('message.rejoint', nom=self.autre.nom))
            self.partie.echange = None
        elif choix.soigne:
            points = self.heros.soigner(self.heros.vie_max)
            self.partie.dire(texte('message.soin', points=points))
        elif choix.rallume:
            self.heros.torche = Torche()
            self.partie.dire(texte('message.torche_neuve'))
        elif choix.boutique:
            self.partie.echange = Boutique(self.partie, self.autre)
        elif suite is None:
            self.partie.echange = None
        else:
            self._aller(suite)
        return True

    def _croit(self) -> bool:
        """Certain si le héros a plus de charisme, incertain à un point près."""
        ecart = self.heros.niveaux[CHARISME] - self.autre.niveaux[CHARISME]
        return ecart + self.partie.alea.choice((-1, 0, 1)) >= 0
