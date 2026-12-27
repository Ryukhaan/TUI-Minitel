"""Le format des objets, d'après RPG Maker (RGSS3), allégé.

    Fiche               BaseItem     nom, phrases, traits
     ├─ Employable      UsableItem   occasion, effets
     │   └─ Objet       Item         consommable, important
     ├─ Piece           EquipItem    emplacement, puissance, défense, compétence
     └─ Competence      Skill        ce que fait en combat une pièce tenue en main

On attaque toujours avec la compétence d'une arme, par la touche de la main qui la tient.
Celle d'un bouclier protège, et il faut
attendre avant de s'en resservir.

Un *effet* agit une fois, quand on emploie l'objet ; regles/effets.py l'exécute.
Un *trait* agit tant qu'on le porte. Les deux sont un mot et un nombre.

Une fiche ne change jamais : le sac ne contient que des clés et des quantités.
"""
from dataclasses import dataclass, field

from .textes import texte

TETE, CORPS, JAMBES = 'tête', 'corps', 'jambes'
BAGUE, LAMPE = 'bague', 'lampe'
DROITE, GAUCHE = 'main droite', 'main gauche'
PARTOUT, CARTE, COMBAT = 'partout', 'carte', 'combat'

# Ce que porte un trait. Les nombres de toutes les pièces s'additionnent.
TRAITS = (
    'attaque',          # dégâts en plus, en pour cent
    'protection',       # défense en plus, en pour cent
    'adresse',          # dextérité en plus, pour intercepter et viser la tête
    'discretion',       # cases en moins pour être remarqué
    'portee',           # cases éclairées en plus
    'sac',              # cases de sac en plus
)


@dataclass(frozen=True, kw_only=True)
class Fiche:
    nom: str                    # 16 caractères au plus
    phrase: str                 # nom et phrase : 34 caractères au plus
    detail: str                 # 4 lignes de 23 caractères au plus
    traits: dict = field(default_factory=dict)      # un seul en général
    prix: int = 0               # aucun : ne se vend pas


@dataclass(frozen=True, kw_only=True)
class Employable(Fiche):
    verbe: str = ''             # pour l'aide
    effets: dict = field(default_factory=dict)      # aucun : il ne s'emploie pas
    occasion: str = PARTOUT


@dataclass(frozen=True, kw_only=True)
class Objet(Employable):
    consommable: bool = True
    important: bool = False     # ne prend pas de case, ne se perd ni ne se pose


@dataclass(frozen=True, kw_only=True)
class Piece(Fiche):
    emplacement: str
    puissance: tuple = (0, 0)   # au moins et au plus, s'ajoute à chaque coup porté
    defense: int = 0            # s'ôte de chaque coup reçu
    competence: 'Competence' = None

    @property
    def frappe(self) -> bool:
        """Une arme, dans l'une ou l'autre main ; un bouclier protège."""
        if self.competence and self.competence.defense:
            return False
        return self.emplacement == DROITE or self.emplacement == GAUCHE and any(self.puissance)


@dataclass(frozen=True)
class Competence:
    """Un seul effet : `adresse`, `facteur` et son `risque`, ou `defense` pour un bouclier."""
    nom: str                    # 8 caractères au plus
    adresse: int = 0            # dextérité en plus pour arrêter une attaque et viser la tête
    facteur: float = 1          # multiplie les dégâts portés
    risque: float = 1           # et ceux reçus ce tour-ci
    defense: int = 0            # en plus, ce tour-ci, au lieu de frapper
    recharge: int = 3           # un bouclier : utilisable un tour sur...

    @property
    def effet(self) -> str:
        """Ce qu'elle fait, en 14 caractères au plus ; rien pour un coup ordinaire."""
        for mot, habituel in (('defense', 0), ('facteur', 1), ('adresse', 0)):
            if (points := getattr(self, mot)) != habituel:
                return texte(f'effet.{mot}', points=f'{points:g}'.replace('.', ','))
        return ''


def raccourcissable(fiche) -> bool:
    """Peut-on le mettre sur une touche libre ? La torche et les mains ont la leur."""
    return isinstance(fiche, Employable) and 'flamme' not in fiche.effets
