"""Les tests ont leur propre jeu : contenu/, des cartes et des monstres qui ne bougent pas.

Changer le jeu avec l'éditeur ne peut donc pas les faire échouer. Les textes d'interface
viennent toujours du vrai fr.ini ; seuls ceux que l'éditeur écrit sont figés. testcontenu.py
contrôle à part le vrai contenu.
"""
import atexit
import os
import re
import shutil
import tempfile
from pathlib import Path

VRAI = Path(__file__).parent.parent / 'apps' / 'donjon' / 'contenu'
FIGE = Path(__file__).parent / 'contenu'


def _sections(fichier) -> dict:
    """{titre: texte de la section}, dans l'ordre."""
    blocs = re.split(r'(?m)^(?=\[)', fichier.read_text(encoding='utf8'))[1:]
    return {bloc.split('\n', 1)[0].strip(): bloc.rstrip() + '\n' for bloc in blocs}


def _preparer() -> str:
    dossier = tempfile.mkdtemp(prefix='donjon_')
    atexit.register(shutil.rmtree, dossier, ignore_errors=True)
    shutil.copytree(FIGE, dossier, dirs_exist_ok=True)
    langue = Path('langues', 'fr.ini')
    sections = _sections(VRAI / langue) | _sections(FIGE / langue)
    Path(dossier, langue).write_text('\n'.join(sections.values()), encoding='utf8')
    return dossier


if 'DONJON_CONTENU' not in os.environ:
    os.environ['DONJON_CONTENU'] = _preparer()
