"""Les lieux, les zones et ce qui les relie."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Lieu:
    nom: str            # 28 caractères au plus
    image: str          # fichier de contenu/dessins/, 52 x 42 points
    arrivee: str        # message de la première visite, 38 caractères au plus
    sources: tuple = () # parties de l'image qui éclairent par elles-mêmes
    presente: bool = True   # montrer l'image en y entrant


@dataclass(frozen=True)
class TypeZone:
    lieux: dict
    sombre: bool = True     # la torche y est nécessaire, et s'y use
    arbres: bool = False    # les murs sont des arbres
    coffres: tuple = ()     # (objet ou 'or', nombre), dans l'ordre de lecture de la carte


CIERGES = ((22, 17, 30, 25), (5, 27, 11, 37), (41, 27, 47, 37))

MONDE = {
    'village': TypeZone({
        '.': Lieu('VILLAGE DE SALM', 'village', 'Les volets se ferment à votre passage.'),
        'e': Lieu('EGLISE', 'eglise', 'Un air froid monte par les dalles.'),
    }, sombre=False, coffres=(('torche', 2), ('potion', 1))),
    'foret': TypeZone({
        '.': Lieu('FORET', 'foret', 'Entre les troncs, deux yeux brillent.'),
    }, sombre=False, arbres=True, coffres=(('or', 30), ('potion', 1))),
    'grotte': TypeZone({
        '.': Lieu('GROTTE', 'grotte', "L'eau goutte, quelque part.", ((20, 0, 33, 33),)),
        'g': Lieu('LE LAC NOIR', 'grotte', 'Une eau immobile sous la voûte.', ((20, 0, 33, 38),)),
    }, coffres=(('or', 45), ('torche', 1))),
    'catacombes': TypeZone({
        '.': Lieu('GALERIE', 'couloir', "Un courant d'air vient du fond.",
                  presente=False),
        'c': Lieu('CRYPTE DES GISANTS', 'crypte', 'Les gisants semblent dormir.', CIERGES),
        't': Lieu('TEMPLE OUBLIE', 'temple', "L'idole vous suit du regard.",
                  ((0, 20, 5, 28), (47, 20, 51, 28))),
    }, coffres=(('or', 25), ('torche', 1), ('potion', 1), ('or', 80), ('torche', 1))),
}

_LIAISONS = (
    (('village', '1'), ('catacombes', '1')),
    (('village', '2'), ('foret', '1')),
    (('foret', '2'), ('grotte', '1')),
    (('grotte', '2'), ('catacombes', '2')),   # raccourci, verrouillé côté catacombes
)
PASSAGES = {**dict(_LIAISONS), **{b: a for a, b in _LIAISONS}}
