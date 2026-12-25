from minitel.tui.core.color import Color
from minitel.tui.core.mixel import Mixel
from minitel.tui.core.config import SCREEN_HEIGHT, SCREEN_WIDTH

# Un déplacement du curseur coûte 3 octets (US, rangée, colonne) : il n'est
# pas plus long de réécrire jusqu'à 3 caractères inchangés que de les sauter.
MOVE_COST = 3
# Décaler une rangée coûte 7 octets, plus le dernier caractère à écrire.
MIN_CHANGES_TO_SHIFT = 12


def _is_plain(state) -> bool:
    """Un espace affiché avec cet état est-il invisible sur fond noir ?"""
    return not (state.invert or state.underline) and state.bg == Color.BLACK


def _is_blank(m: Mixel | None) -> bool:
    return m is None or (m.character == ' ' and _is_plain(m.state))


def _same(a: Mixel | None, b: Mixel | None) -> bool:
    if _is_blank(a) and _is_blank(b):
        return True
    return (a is not None and b is not None
            and a.character == b.character and a.state == b.state)


class MinitelBuffer:
    """Copie de l'écran affiché. None représente une case effacée.

    clear() et reset_row() doivent accompagner un effacement réel de l'écran :
    les espaces ne sont pas renvoyés sur une case déjà vide.
    """

    def __init__(self, cols=SCREEN_WIDTH, rows=SCREEN_HEIGHT):
        self.cols = cols
        self.rows = rows
        self.clear()

    def clear(self):
        self.buffer = [[None for _ in range(self.cols)] for _ in range(self.rows)]

    def reset_row(self, idx):
        self.buffer[idx] = [None for _ in range(self.cols)]

    def apply(self, mixels: list[Mixel]) -> tuple[list[int], list[Mixel]]:
        """Met la copie à jour et retourne ce qu'il faut envoyer.

        :returns: les rangées (à partir de 1) à décaler d'une colonne vers la
            gauche, puis les mixels à écrire, triés.
        """
        rows: dict[int, list] = {}
        for m in mixels:
            y = m.y - 1
            if y not in rows:
                rows[y] = list(self.buffer[y])
            rows[y][m.x - 1] = m

        shifted, changed = [], []
        for y in sorted(rows):
            old, new = self.buffer[y], rows[y]
            columns = self._changes(old, new)
            if len(columns) >= MIN_CHANGES_TO_SHIFT:
                after_shift = self._changes(old[1:] + [None], new)
                if len(after_shift) <= 1:
                    shifted.append(y + 1)
                    columns = after_shift
            self.buffer[y] = new
            changed.extend(self._fill_gaps(y, new, columns))
        return shifted, changed

    @staticmethod
    def _changes(old, new) -> list[int]:
        return [x for x, (a, b) in enumerate(zip(old, new)) if not _same(a, b)]

    @staticmethod
    def _fill_gaps(y, row, columns) -> list[Mixel]:
        """Ajoute les cases inchangées qu'il vaut mieux réécrire que sauter."""
        result: list[Mixel] = []
        previous = None
        for x in columns:
            if previous is not None and 0 < x - previous - 1 <= MOVE_COST:
                state = row[previous].state
                gap = row[previous + 1:x]
                if all(_is_plain(state) if _is_blank(m) else m.state == state
                       for m in gap):
                    result.extend(
                        Mixel(previous + 2 + i, y + 1,
                              ' ' if _is_blank(m) else m.character, state)
                        for i, m in enumerate(gap))
            result.append(Mixel(x + 1, y + 1, row[x].character, row[x].state))
            previous = x
        return result
