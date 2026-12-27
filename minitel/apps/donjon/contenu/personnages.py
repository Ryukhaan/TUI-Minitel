"""Les personnages : le héros, les habitants et les ennemis.

Tous partagent la même fiche, le Modele. Noms et répliques sont provisoires.
Ceux qu'on combat sont décrits dans monstres.json, que l'éditeur écrit.
"""
import json
import unicodedata
from dataclasses import dataclass, field

from . import DOSSIER
from .textes import texte, textes

FORCE, MAGIE, VITALITE = 'force', 'magie', 'vitalite'
DEXTERITE, CHARISME = 'dexterite', 'charisme'
CARACTERISTIQUES = (FORCE, MAGIE, VITALITE, DEXTERITE, CHARISME)

HUMAIN, BETE, OMBRE = 'humain', 'bete', 'ombre'
CONFIANT, MEFIANT, HOSTILE = 'confiant', 'méfiant', 'hostile'


# Les parties d'un ennemi
CORPS, TETE, BRAS1, BRAS2, JAMBES = 'corps', 'tête', 'bras 1', 'bras 2', 'jambes'
# Ce que gagne le héros à briser une partie, en plus de supprimer ses attaques : la mort de
# l'ennemi, ou des coups qui ne ratent plus et arrêtent toujours l'attaque visée
TUE, SURS, RIEN = EFFETS = 'tue', 'surs', 'rien'
EFFET_HABITUEL = {CORPS: TUE, TETE: TUE, BRAS1: RIEN, BRAS2: RIEN, JAMBES: SURS}


# Niveau de torche (regles/lumiere.py) dès lequel on voit quelle partie va frapper
EVIDENTE, NORMALE, DISCRETE, MASQUEE = 'evidente', 'normale', 'discrete', 'masquee'
VISIBILITES = {EVIDENTE: 1, NORMALE: 2, DISCRETE: 3, MASQUEE: None}


@dataclass(frozen=True)
class Attaque:
    """Ce qu'un ennemi annonce, puis fait si on ne l'arrête pas."""
    partie: str                 # celle qui la porte : brisée, l'attaque est perdue
    puissance: int
    difficulte: int = 3         # à intercepter, face à la dextérité
    poids: int = 1              # plus il est grand, plus elle revient
    annonce: str = ''           # après « Il » ou « Elle » ; 27 caractères avec lui
    visibilite: str = NORMALE   # la voit-on venir ? selon la torche



def decoupe(dessin, partie) -> str:
    """Le nom du fichier qui efface cette partie du dessin quand elle est brisée.

    Dans contenu/dessins/decoupes/, à la taille du dessin : un point « . » ne change rien,
    un chiffre est le gris qui apparaît à la place.
    """
    sans_accent = unicodedata.normalize('NFD', partie).encode('ascii', 'ignore').decode()
    return f"{dessin}_{sans_accent.replace(' ', '')}"


@dataclass(frozen=True)
class Membre:
    """Une partie du corps."""
    nom: str                    # 11 caractères au plus
    brise: str                  # ce qu'on en dit quand elle a cédé
    vie: int
    place: tuple = None         # où la montrer : colonne et rangée de l'écran
    defense: int = 0
    effet: str = RIEN           # si elle cède
    sens: str = '<'             # la flèche qui la vise : « < » à sa droite, « > » à sa gauche


@dataclass(frozen=True)
class Choix:
    """Une réponse possible du héros."""
    texte: str                  # 20 caractères au plus
    suite: str = None           # réplique suivante ; None termine l'échange
    humeur: int = 0             # crans gagnés ou perdus
    note: str = None            # inscrite au carnet
    argument: str = None        # note du carnet nécessaire pour le proposer
    offre: int = 0              # or donné
    boutique: bool = False      # montre ses articles
    soigne: bool = False        # rend toute sa vie au héros, contre l'or donné
    rallume: bool = False       # rend une torche neuve au héros
    demasque: bool = False      # s'il devient hostile, le héros agit le premier
    rejoint: str = None         # il part s'installer dans cette zone
    echec: str = None           # fait du choix un mensonge : la réplique s'il échoue


@dataclass(frozen=True)
class Replique:
    texte: str                  # 6 lignes de 22 caractères au plus
    choix: tuple = ()
    ment: bool = False          # le héros peut s'en apercevoir


@dataclass(frozen=True)
class Modele:
    nom: str                    # avec son article s'il en a un ; un ennemi, 12 caractères
    famille: str = HUMAIN
    lettre: str = 'H'           # sur la carte, une majuscule
    dessin: str = None          # fichier de contenu/dessins/, 42 points de haut
    force: int = 1
    magie: int = 1
    vitalite: int = 1
    dexterite: int = 1
    charisme: int = 1
    traits: dict = field(default_factory=dict)      # voir fiches.py
    or_: int = 0
    membres: dict = field(default_factory=dict)     # partie : Membre
    esquive: int = 5            # difficulté à toucher sa tête
    attaques: tuple = ()
    pronom: str = 'Il'
    errant: bool = False        # va et vient autour de son poste
    vue: int = 5                # distance à laquelle il remarque le héros
    dialogue: dict = field(default_factory=dict)    # commence à 'debut'
    articles: tuple = ()        # clés d'OBJETS qu'il vend, 6 au plus
    devient: str = None         # clé du personnage qu'il devient, hostile ou installé ailleurs
    butin: tuple = ()           # (clé d'objet, chances sur 100) : ce qu'il peut laisser


def _membre(partie, fiche) -> Membre:
    fiche = {'effet': EFFET_HABITUEL[partie], **fiche}
    place, cle = fiche.pop('place'), fiche.pop('texte', None)
    noms = textes(f'membre.{cle}') if cle else {}          # l'éditeur les donne lui-même
    return Membre(**noms, place=place and tuple(place), **fiche)


MONSTRES = json.loads((DOSSIER / 'monstres.json').read_text(encoding='utf8'))


def monstre(fiche, noms, **autres) -> Modele:
    """Un combattant, d'après sa fiche de monstres.json."""
    fiche = dict(fiche)
    membres = {partie: _membre(partie, m) for partie, m in fiche.pop('membres').items()}
    attaques = tuple(Attaque(**{**attaque, 'annonce': texte(f"annonce.{attaque['annonce']}")})
                     for attaque in fiche.pop('attaques'))
    butin = tuple(map(tuple, fiche.pop('butin', ())))
    return Modele(**noms, **fiche, butin=butin, membres=membres, attaques=attaques, **autres)


def _monstre(cle, **autres) -> Modele:
    return monstre(MONSTRES[cle], textes(f'personnage.{cle}'), **autres)


def _portrait(cle) -> str:
    """Son dessin, ou une silhouette tant qu'il n'existe pas."""
    existe = (DOSSIER / 'dessins' / f'{cle}.txt').exists()
    return cle if existe else 'silhouette'


def _choix(cle, *args, **options) -> Choix:
    """Clé : « maire.ferme » pour le texte `ferme` de la section [maire.choix]."""
    qui, nom = cle.split('.')
    return Choix(texte(f'{qui}.choix.{nom}'), *args, **options)


def _replique(cle, *choix, ment=False) -> Replique:
    qui, nom = cle.split('.')
    return Replique(texte(f'{qui}.replique.{nom}'), choix, ment)


def _marchand(qui) -> dict:
    """Le dialogue d'un marchand : sa boutique, et une rumeur."""
    return {
        'debut': _replique(f'{qui}.debut',
                           _choix('marchand.boutique', boutique=True),
                           _choix('marchand.rumeur', 'rumeur'),
                           _choix('marchand.partir')),
        'rumeur': _replique(f'{qui}.rumeur', _choix('marchand.autre', 'debut')),
        'mefiant': _replique(f'{qui}.mefiant', _choix('marchand.partir')),
    }


PERSONNAGES = {
    'heros': Modele(
        **textes('personnage.heros'), lettre='@',
        force=3, magie=3, vitalite=4, dexterite=3, charisme=2),

    'maire': Modele(
        **textes('personnage.maire'), lettre='M', dessin='maire',
        force=2, vitalite=3, charisme=3,
        dialogue={
            'debut': _replique('maire.debut',
                               _choix('maire.ferme', 'ferme', note='ferme'),
                               _choix('maire.conseil', 'conseil'),
                               _choix('maire.torche', rallume=True),
                               _choix('maire.partir')),
            'ferme': _replique('maire.ferme',
                               _choix('maire.peur', 'peur'),
                               _choix('maire.autre', 'debut')),
            'peur': _replique('maire.peur', _choix('maire.autre', 'debut'), ment=True),
            'conseil': _replique('maire.conseil', _choix('maire.autre', 'debut')),
            'mefiant': _replique('maire.mefiant', _choix('maire.partir')),
        }),

    'marchande': Modele(
        **textes('personnage.marchande'), lettre='B', dessin=_portrait('marchande'), charisme=3,
        articles=('potion', 'torche', 'lanterne', 'capuche'),
        dialogue=_marchand('marchande')),

    'armurier': Modele(
        **textes('personnage.armurier'), lettre='A', dessin=_portrait('armurier'),
        force=4, vitalite=4, charisme=2,
        articles=('epee', 'hache', 'bouclier', 'cuir'),
        dialogue=_marchand('armurier')),

    'luna': _monstre('luna', dialogue={
        'debut': _replique('luna.debut',
                           _choix('luna.payer', 'paye', humeur=1, offre=10),
                           _choix('luna.mentir', 'dupe', echec='colere'),
                           _choix('luna.ferme', 'ferme', argument='ferme', note='goule'),
                           _choix('luna.voler', 'colere', humeur=-1)),
        'paye': _replique('luna.paye', _choix('luna.merci')),
        'dupe': _replique('luna.dupe', _choix('luna.partir')),
        'ferme': _replique('luna.ferme', _choix('luna.merci', humeur=1)),
        'colere': _replique('luna.colere',
                            _choix('luna.calme'),
                            _choix('luna.menacer', humeur=-1)),
        'mefiant': _replique('luna.mefiant',
                             _choix('luna.payer', 'paye', humeur=1, offre=10),
                             _choix('luna.reculer'),
                             _choix('luna.menacer', humeur=-1)),
    }),

    'fermiere': Modele(
        **textes('personnage.fermiere'), lettre='F', dessin='fermiere', charisme=2, devient='goule',
        dialogue={
            'debut': _replique('fermiere.debut',
                               _choix('fermiere.qui', 'qui'),
                               _choix('fermiere.accuser', humeur=-2, demasque=True, argument='goule'),
                               _choix('fermiere.lever', humeur=-2, demasque=True),
                               _choix('fermiere.baisser', humeur=-2)),
            'qui': _replique('fermiere.qui',
                             _choix('fermiere.mains', humeur=-2, demasque=True),
                             _choix('fermiere.croire', humeur=-2), ment=True),
            'mefiant': _replique('fermiere.debut', _choix('fermiere.lever', humeur=-2, demasque=True)),
        }),

    # Enfermé dans la grange, puis installé au village
    'refugie': Modele(
        **textes('personnage.guerisseur'), lettre='S', dessin=_portrait('guerisseur'), charisme=3,
        devient='guerisseur',
        dialogue={
            'debut': _replique('refugie.debut', _choix('refugie.morte', 'morte')),
            'morte': _replique('refugie.morte', _choix('refugie.venir', rejoint='village')),
            'mefiant': _replique('refugie.debut', _choix('refugie.morte', 'morte')),
        }),

    'guerisseur': Modele(
        **textes('personnage.guerisseur'), lettre='S', dessin=_portrait('guerisseur'), charisme=3,
        dialogue={
            'debut': _replique('guerisseur.debut',
                               _choix('guerisseur.soin', offre=20, soigne=True),
                               _choix('marchand.rumeur', 'rumeur'),
                               _choix('marchand.partir')),
            'rumeur': _replique('guerisseur.rumeur', _choix('marchand.autre', 'debut')),
            'mefiant': _replique('guerisseur.mefiant', _choix('marchand.partir')),
        }),
}
PERSONNAGES.update((cle, _monstre(cle)) for cle in MONSTRES if cle not in PERSONNAGES)
