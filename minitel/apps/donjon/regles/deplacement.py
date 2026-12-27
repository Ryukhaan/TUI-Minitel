"""Comment les personnages se déplacent sur la carte.

Après chaque action du héros, chacun joue un tour : il va et vient autour de
son poste, puis fonce sur le héros dès qu'il l'a remarqué.
"""
from collections import deque

from .lumiere import visible
from .zone import PORTE, SOLS, VOISINS

LAISSE = 4          # distance à laquelle un errant s'éloigne de son poste
ABANDON = 12        # distance à laquelle il perd la trace du héros


def libre(zone, x, y) -> bool:
    """Un personnage autre que le héros peut-il aller ici ?

    Jamais sur un escalier : le héros doit pouvoir y arriver.
    """
    return ((zone.case(x, y) in SOLS or zone.case(x, y) == PORTE)
            and zone.occupant(x, y) is None)


def pas_vers(zone, personnage, but):
    """Premier pas (dx, dy) du plus court chemin vers `but`, ou None."""
    depart = personnage.x, personnage.y
    premiers, file = {depart: None}, deque([depart])
    while file:
        x, y = file.popleft()
        for dx, dy in VOISINS:
            case = x + dx, y + dy
            pas = premiers[x, y] or (dx, dy)
            if case == but:
                return pas
            if (case not in premiers and libre(zone, *case)
                    and abs(case[0] - depart[0]) + abs(case[1] - depart[1]) <= ABANDON):
                premiers[case] = pas
                file.append(case)
    return None


def remarque(zone, personnage, heros) -> bool:
    """Le héros est devant lui, assez près, et aucun mur ne le cache."""
    dx, dy = heros.x - personnage.x, heros.y - personnage.y
    regard_x, regard_y = personnage.regard
    vue = max(1, personnage.modele.vue - heros.trait('discretion'))
    return (dx * dx + dy * dy <= vue ** 2
            and dx * regard_x + dy * regard_y >= 0
            and visible(zone, personnage.x, personnage.y, heros.x, heros.y))


def jouer(zone, personnage, heros, alea) -> str:
    """Joue son tour. Retourne 'remarque', 'contact' ou ''."""
    if not personnage.hostile:
        return ''
    if personnage.pause:
        personnage.pause -= 1
        return ''
    if not personnage.alerte:
        if remarque(zone, personnage, heros):
            personnage.alerte = True
            return 'remarque'
        if personnage.modele.errant:
            _errer(zone, personnage, heros, alea)
        return ''
    if abs(heros.x - personnage.x) + abs(heros.y - personnage.y) > ABANDON:
        personnage.alerte = False
        return ''
    pas = pas_vers(zone, personnage, (heros.x, heros.y))
    if pas is None:
        return ''
    personnage.regard = pas
    x, y = personnage.x + pas[0], personnage.y + pas[1]
    if (x, y) == (heros.x, heros.y):
        return 'contact'
    personnage.x, personnage.y = x, y
    return ''


def _errer(zone, personnage, heros, alea):
    """Continue tout droit, et tourne quand il ne peut plus avancer."""
    def possible(pas):
        x, y = personnage.x + pas[0], personnage.y + pas[1]
        return (libre(zone, x, y) and (x, y) != (heros.x, heros.y)
                and abs(x - personnage.poste[0]) + abs(y - personnage.poste[1]) <= LAISSE)
    if not possible(personnage.regard):
        directions = [pas for pas in VOISINS if possible(pas)]
        if not directions:
            return
        # Il se retourne, et n'avancera qu'au tour suivant
        personnage.regard = alea.choice(directions)
        return
    personnage.x += personnage.regard[0]
    personnage.y += personnage.regard[1]
