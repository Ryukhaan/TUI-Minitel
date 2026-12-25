"""Conversion du texte Unicode vers les caractères affichables du Minitel."""
import unicodedata

from minitel.Sequence import UNICODEVERSVIDEOTEX

# Équivalents d'une seule case pour des caractères absents du Minitel
_REPLACEMENTS = {'’': "'", '‘': "'", '“': '"', '”': '"', '«': '"', '»': '"',
                 '–': '-', '—': '-', '…': '.', '•': '*'}


def _to_ascii(char: str) -> str:
    """Remplace un caractère par un seul caractère ASCII, sans accent."""
    char = _REPLACEMENTS.get(char, char)
    base = ''.join(c for c in unicodedata.normalize('NFKD', char)
                   if not unicodedata.combining(c))
    return base if len(base) == 1 and ' ' <= base <= '~' else '?'


def _compose(text: str) -> str:
    # macOS décompose les noms de fichiers : « é » y est « e » suivi d'un
    # accent. On recompose pour avoir un caractère par case.
    text = unicodedata.normalize('NFC', text)
    return ''.join(c for c in text if not unicodedata.combining(c))


def displayable(text: str) -> str:
    """Texte affichable en mode Vidéotex, un caractère par case.

    Les accents que le Minitel ne sait pas afficher (majuscules accentuées
    notamment) sont retirés.
    """
    return ''.join(
        c if ' ' <= c <= '~' or (c in UNICODEVERSVIDEOTEX and c != '’')
        else _to_ascii(c)
        for c in _compose(text))


def ascii_only(text: str) -> str:
    """Texte sans accent, un caractère par case."""
    return ''.join(map(_to_ascii, _compose(text)))
