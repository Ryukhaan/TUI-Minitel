"""La boutique : on achète ce que vend l'autre, on lui vend le contenu du sac."""
from ..contenu.fiches import Employable
from ..contenu.objets import OBJETS
from ..contenu.textes import texte
from .echange import Echange, Option

REPRISE = 2         # il reprend un objet à son prix divisé par autant


class Boutique(Echange):

    def __init__(self, partie, autre):
        super().__init__(partie, autre)
        self.vente = False          # le héros vend, au lieu d'acheter

    @property
    def etat(self):
        return texte('ecran.or', nombre=self.heros.or_)

    def articles(self) -> list:
        """Clés d'OBJETS, dans l'ordre de la liste."""
        if not self.vente:
            return list(self.autre.modele.articles)
        return [nom for nom in +self.heros.objets
                if OBJETS[nom].prix and nom not in self.heros.importants()]

    def article(self, numero):
        """Clé de l'objet à cette ligne, ou None."""
        articles = self.articles()
        return articles[numero] if 0 <= numero < len(articles) else None

    def prix(self, nom) -> int:
        return OBJETS[nom].prix // (REPRISE if self.vente else 1)

    def options(self):
        return [Option(OBJETS[nom].nom, str(self.prix(nom)), vive=True,
                       terne=not self.vente and self.prix(nom) > self.heros.or_)
                for nom in self.articles()] or [Option(texte('boutique.rien'), possible=False)]

    def detail(self, numero):
        nom = self.article(numero)
        if nom is None:
            return ()
        fiche = OBJETS[nom]
        possede = texte('boutique.possede', nombre=self.heros.objets[nom])
        if self.vente or isinstance(fiche, Employable):
            return fiche.phrase, possede
        return fiche.phrase, self._apport(nom) or possede

    def _apport(self, nom) -> str:
        """Ce que cette pièce changerait, en quelques mots."""
        fiche, avant, apres = OBJETS[nom], self.heros.apercu(None), self.heros.apercu(nom)
        for cle, actuel, futur in zip(('degats', 'defense'), avant, apres):
            if futur != actuel:
                return texte(f'boutique.{cle}', avant=actuel, apres=futur)
        if fiche.competence and fiche.competence.effet:
            return fiche.competence.effet
        return next((texte('equipement.trait', points=points, trait=texte(f'trait.{mot}'))
                     for mot, points in fiche.traits.items()), '')

    def basculer(self):
        """Passe de l'achat à la vente, et retour."""
        self.vente = not self.vente

    def choisir(self, numero):
        nom = self.article(numero)
        if nom is None:
            return False
        prix, dire = self.prix(nom), self.partie.dire
        if self.vente:
            self.heros.poser(nom)
            self.heros.or_ += prix
            dire(texte('message.boutique.vendu', nom=OBJETS[nom].nom, prix=prix))
        elif prix > self.heros.or_:
            dire(texte('message.boutique.trop_cher'))
        elif not self.heros.prendre(nom):
            dire(texte('message.sac_plein'))
        else:
            self.heros.or_ -= prix
            dire(texte('message.boutique.achete', nom=OBJETS[nom].nom, prix=prix))
        return True

    def revenir(self):
        self.partie.echange = None
        return True
