"""Les dessins : les ranger, prévoir ce qu'en montre le Minitel, importer une photo."""
import base64
import io

from minitel.tui.encoder import MinitelEncoder
from minitel.tui.mosaique import dessiner

from ..contenu.objets import OBJETS
from ..contenu.personnages import PERSONNAGES
from . import fichiers
from .fichiers import NOM, Refus

PORTRAIT, MONSTRE, LIEU, OBJET = 'Portraits', 'Monstres', 'Lieux', 'Objets'
SILHOUETTE = 'silhouette'
TAILLES = {PORTRAIT: (32, 42), MONSTRE: (48, 42), OBJET: (8, 9)}
OCTETS_PAR_SECONDE = 480
# Ce que montre l'écran pour chacun des huit gris
NIVEAUX = (0, 102, 127, 153, 178, 204, 229, 255)
COTE_MAXIMAL = 2000         # la page réduit les photos avant de les envoyer


def _fichier(nom):
    return fichiers.chemin('dessins', f'{nom}.txt')


def lire(nom) -> list:
    return [[int(c) for c in ligne] for ligne in _fichier(nom).read_text('ascii').splitlines()]


def lister() -> list:
    """Tout ce qui se dessine, même les portraits qui n'existent pas encore."""
    textes, monstres = fichiers.lire_textes(), fichiers.lire_json('monstres.json')
    fiches, vus = [], set()

    def ajouter(nom, titre, genre):
        if nom in vus or nom == SILHOUETTE:
            return
        vus.add(nom)
        existe = _fichier(nom).exists()
        points = lire(nom if existe else SILHOUETTE)
        fiches.append({'nom': nom, 'titre': titre, 'genre': genre, 'existe': existe,
                       'points': points, 'version': fichiers.version(_fichier(nom))})

    def titre(cle):
        nom = textes[f'personnage.{cle}']['nom'] if cle in monstres else PERSONNAGES[cle].nom
        return nom[0].upper() + nom[1:]

    for cle, modele in PERSONNAGES.items():
        # Celui qui partira s'installer a le portrait de celui qu'il devient
        partira = any(c.rejoint for r in modele.dialogue.values() for c in r.choix)
        if modele.dialogue and not partira:
            ajouter(cle if modele.dessin == SILHOUETTE else modele.dessin, titre(cle), PORTRAIT)
    for cle, fiche in monstres.items():
        ajouter(fiche['dessin'], titre(cle), MONSTRE)
    for zone in fichiers.lire_json('monde.json').values():
        for lieu in zone['lieux'].values():
            if image := lieu.get('image'):
                ajouter(image, image.capitalize(), LIEU)
    for cle, objet in OBJETS.items():
        ajouter(f'icone_{cle}', objet.nom, OBJET)
    # Les dessins de monstres qui n'ont pas encore servi
    for fichier in sorted(fichiers.chemin('dessins').glob('*.txt')):
        if list(map(len, fichier.read_text('ascii').splitlines())) == [48] * 42:
            ajouter(fichier.stem, fichier.stem.capitalize(), MONSTRE)
    return fiches


def verifier(points):
    if not (isinstance(points, list) and points and all(isinstance(r, list) for r in points)):
        raise Refus("L'image est vide.")
    largeur, hauteur = len(points[0]), len(points)
    if {len(r) for r in points} != {largeur} or largeur % 2 or hauteur % 3 or largeur > 80 or hauteur > 72:
        raise Refus("La taille de l'image ne convient pas au Minitel.")
    if any(type(gris) is not int or not 0 <= gris <= 7 for rangee in points for gris in rangee):
        raise Refus('Un gris va de 0 à 7.')
    return largeur, hauteur


def preparer(nom, points, version=None, nouvelle=False, tailles=(TAILLES[MONSTRE],)) -> dict:
    """Le fichier à écrire pour cette image, une fois tout vérifié.

    `tailles` : celles permises à une nouvelle image ; une ancienne garde la sienne.
    """
    if not NOM.fullmatch(nom or ''):
        raise Refus('Un nom de fichier : des lettres sans accent, des chiffres et _.')
    taille = verifier(points)
    connue = next((f for f in lister() if f['nom'] == nom), None)
    if nouvelle:
        if _fichier(nom).exists() or connue:
            raise Refus(f'Une image « {nom} » existe déjà.')
    elif connue is None:
        raise Refus(f"L'image « {nom} » n'existe pas.")
    else:
        tailles = (len(connue['points'][0]), len(connue['points'])),
    if taille not in tailles:
        raise Refus(f'Cette image doit faire {tailles[0][0]} x {tailles[0][1]} points.')
    if not nouvelle:
        fichiers.verifier_version(version, _fichier(nom))
    return {_fichier(nom): '\n'.join(''.join(map(str, r)) for r in points) + '\n'}


def enregistrer(nom, points, version=None, nouvelle=False):
    fichiers.ecrire(preparer(nom, points, version, nouvelle))


def apercu(points) -> dict:
    """Les points tels que le Minitel les montrera, et le temps qu'il y mettra."""
    largeur, hauteur = verifier(points)
    mixels = dessiner(points, 1, 1)
    vus = [[0] * largeur for _ in range(hauteur)]
    for mixel in mixels:
        code = ord(mixel.character) - 0x20
        motif = code & 31 | (code & 64) >> 1
        for i in range(6):
            etat = mixel.state
            vus[3 * (mixel.y - 1) + i // 2][2 * (mixel.x - 1) + i % 2] = (
                etat.fg if motif >> i & 1 else etat.bg).value
    simplifiees = [[x, y] for y in range(hauteur // 3) for x in range(largeur // 2)
                   if len({points[3 * y + i // 2][2 * x + i % 2] for i in range(6)}) > 2]
    octets = sum(map(len, MinitelEncoder().encode(mixels)))
    return {'points': vus, 'simplifiees': simplifiees, 'octets': octets,
            'secondes': round(octets / OCTETS_PAR_SECONDE, 1)}


def importer(donnees, largeur, hauteur, cadre, clarte=0) -> list:
    """La partie d'une image du Mac prise par ce cadre (x, y, largeur, hauteur), ramenée
    à cette taille et aux huit gris. Le cadre peut dépasser : il y fait noir.

    Un cadre qui a déjà la taille du dessin est repris point pour point.
    """
    from PIL import Image, ImageOps, UnidentifiedImageError
    if not (type(largeur) is type(hauteur) is int and 2 <= largeur <= 80 and 3 <= hauteur <= 72):
        raise Refus('Taille impossible.')
    x, y, l, h = cadre
    if any(type(v) is not int or abs(v) > 2 * COTE_MAXIMAL for v in cadre) or l < 1 or h < 1:
        raise Refus('Cadre impossible.')
    try:
        image = Image.open(io.BytesIO(base64.b64decode(donnees)))
        if max(image.size) > COTE_MAXIMAL:
            raise Refus(f'Image trop grande : {COTE_MAXIMAL} points de côté au plus.')
        image = ImageOps.exif_transpose(image).convert('RGBA')
    except (UnidentifiedImageError, OSError, ValueError) as erreur:
        if isinstance(erreur, Refus):
            raise
        raise Refus("Ce fichier n'est pas une image lisible.") from None
    fond = Image.new('RGBA', image.size, 'black')
    image = Image.alpha_composite(fond, image).convert('L').crop((x, y, x + l, y + h))
    if image.size != (largeur, hauteur):
        image = image.resize((largeur, hauteur), Image.Resampling.BOX)
    gamma = 0.8 ** max(-5, min(5, clarte))
    table = [min(range(8), key=lambda g: abs(NIVEAUX[g] - 255 * (v / 255) ** gamma))
             for v in range(256)]
    octets = image.tobytes()
    return [[table[v] for v in octets[y * largeur:(y + 1) * largeur]] for y in range(hauteur)]
