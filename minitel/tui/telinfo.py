"""TeleinformatiqueRenderer — rendu bas niveau pour le mode TELEINFORMATIQUE.

Utilisable par toute app nécessitant 80 colonnes et le charset ASCII standard
(terminal, éditeur de texte, etc.). Ne dépend pas du pipeline VIDEOTEX
(Mixels / Buffer / Encoder).

Positionnement curseur : VT52  →  ESC Y (row-1+0x20) (col-1+0x20)
Coordonnées 1-indexées : col 1..COLS, row 1..ROWS.

À 4800 bauds, un écran complet demande plus de 4 secondes. Le renderer garde
donc une copie de ce qui est affiché et n'envoie que les caractères modifiés.
"""

import re

from minitel.constantes import ESC, FF, SI
from minitel.tui.text import ascii_only

COLS = 80
ROWS = 24   # la ligne 25 est la ligne de statut, non utilisée

# Un déplacement du curseur coûte 4 octets : en dessous, il est plus court de
# réécrire les caractères inchangés que de les sauter.
_COUT_DEPLACEMENT = 4

_ANSI_ESCAPE = re.compile(
    r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])'
)


class TeleinformatiqueRenderer:

    COLS = COLS
    ROWS = ROWS

    def __init__(self, minitel):
        self._minitel = minitel
        self._oublier()

    def _oublier(self):
        """Considère l'écran comme vide et la position du curseur inconnue."""
        self._affiche = [[' '] * COLS for _ in range(ROWS)]
        self._curseur = None   # (col, row), ou None si inconnue

    # ------------------------------------------------------------------
    # Cycle de vie
    # ------------------------------------------------------------------

    def enter(self):
        """Bascule en mode TELEINFORMATIQUE et efface l'écran."""
        ok = self._minitel.definir_mode('TELEINFORMATIQUE')
        if not ok:
            print("[TeleinformatiqueRenderer] échec du changement de mode")
        self._minitel.curseur(False)
        self.clear()

    def exit(self):
        """Retourne en mode VIDEOTEX."""
        self._minitel.send([SI])   # reset shift-in (précaution)
        self._minitel.definir_mode('VIDEOTEX')

    # ------------------------------------------------------------------
    # Primitives d'écran
    # ------------------------------------------------------------------

    def clear(self):
        """Efface tout l'écran."""
        self._minitel.send([FF])
        self._oublier()

    def _placer_curseur(self, col: int, row: int):
        """Positionne le curseur (VT52 : ESC Y row+0x1F col+0x1F)."""
        if self._curseur != (col, row):
            self._minitel.send([ESC, 0x59, (row - 1) + 0x20, (col - 1) + 0x20])

    @staticmethod
    def _nettoyer(text: str) -> str:
        """Filtre les séquences ANSI et de contrôle, retire les accents."""
        clean = _ANSI_ESCAPE.sub('', text)
        return ascii_only(''.join(
            c for c in clean if c >= ' ' and c != '\x7f'))

    def write_at(self, col: int, row: int, text: str):
        """Affiche du texte ASCII, en n'envoyant que ce qui change."""
        col = max(1, min(col, COLS))
        row = max(1, min(row, ROWS))
        ligne = self._affiche[row - 1]
        nouveau = self._nettoyer(text)[:COLS - col + 1]

        # Regroupe les colonnes modifiées en segments [début, fin[
        segments = []
        for x, char in enumerate(nouveau, start=col - 1):
            if ligne[x] == char:
                continue
            if segments and x - segments[-1][1] <= _COUT_DEPLACEMENT:
                segments[-1][1] = x + 1
            else:
                segments.append([x, x + 1])
        ligne[col - 1:col - 1 + len(nouveau)] = nouveau

        for debut, fin in segments:
            self._placer_curseur(debut + 1, row)
            self._minitel.send([ord(c) for c in ligne[debut:fin]])
            # Après la dernière colonne, la position dépend du terminal
            self._curseur = (fin + 1, row) if fin < COLS else None

    def separator(self, row: int):
        """Affiche une ligne de séparation horizontale."""
        self.write_at(1, row, '-' * COLS)

    # ------------------------------------------------------------------
    # Rendu de blocs (utilisé par les apps)
    # ------------------------------------------------------------------

    def render_lines(self, lines: list[str], start_row: int = 1):
        """Affiche une liste de lignes depuis start_row.

        Chaque ligne est tronquée à COLS et complétée par des espaces
        pour effacer tout résidu sur l'écran.
        """
        for idx, line in enumerate(lines):
            padded = self._nettoyer(line).ljust(COLS)
            self.write_at(1, start_row + idx, padded)

    def render_input(self, row: int, prompt: str, text: str):
        """Affiche la ligne de saisie avec un curseur '_'.

        La dernière colonne reste vide : y écrire sur la dernière rangée
        ferait défiler tout l'écran.
        """
        max_text = COLS - len(prompt) - 2   # -1 pour '_', -1 pour la colonne 80
        display = text[-max_text:] if len(text) > max_text else text
        line = (prompt + display + '_').ljust(COLS)
        self.write_at(1, row, line)

    # ------------------------------------------------------------------
    # Flush
    # ------------------------------------------------------------------

    def flush(self):
        self._minitel.flush()
