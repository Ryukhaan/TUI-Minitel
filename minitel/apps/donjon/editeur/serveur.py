"""Le serveur de l'éditeur : il n'écoute que ce Mac, et n'écrit que dans contenu/."""
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..contenu.objets import OBJETS
from . import cartes, images, monstres, objets
from .fichiers import COPIES, Conflit, Refus

PORT = 8780
PAGE = Path(__file__).parent / 'page'
TYPES = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css'}
TAILLE_MAXIMALE = 30_000_000
ECRITURE = threading.Lock()


def tout() -> dict:
    return {'images': images.lister(), 'monde': cartes.lister(), 'habitants': cartes.habitants(),
            'monstres': monstres.lister(),
            'objets': [{'cle': cle, 'nom': objet.nom, 'important': getattr(objet, 'important', False)}
                       for cle, objet in OBJETS.items()],
            'fiches_objets': objets.lister(),
            'equipements': {cle: nom for cle, (nom, _) in monstres.EQUIPEMENTS.items()}}


def importer(**demande) -> dict:
    points = images.importer(**demande)
    return {'points': points, 'apercu': images.apercu(points)}


LIRE = {'apercu': images.apercu, 'importer': importer, 'verifier': cartes.verifier, 'verifier_objet': objets.essayer,
        'essai': monstres.simuler}
ECRIRE = {'image': images.enregistrer, 'carte': cartes.enregistrer, 'monstre': monstres.enregistrer,
          'supprimer': monstres.supprimer, 'objet': objets.enregistrer, 'supprimer_objet': objets.supprimer}


class Reponse(BaseHTTPRequestHandler):

    def do_GET(self):
        if not self._permis():
            return
        if self.path == '/api/tout':
            return self._json(200, tout())
        nom = 'index.html' if self.path == '/' else self.path[1:]
        fichier = next((f for f in PAGE.iterdir() if f.name == nom and f.suffix in TYPES), None)
        if fichier is None:
            return self._json(404, {'erreurs': ['Page inconnue.']})
        self._envoyer(200, TYPES[fichier.suffix], fichier.read_bytes())

    def do_POST(self):
        if not self._permis():
            return
        action = self.path.removeprefix('/api/')
        fonction = LIRE.get(action) or ECRIRE.get(action)
        longueur = int(self.headers.get('Content-Length') or 0)
        if fonction is None or longueur > TAILLE_MAXIMALE:
            return self._json(404, {'erreurs': ['Demande inconnue ou trop grande.']})
        try:
            demande = json.loads(self.rfile.read(longueur))
            if action in ECRIRE:
                with ECRITURE:
                    fonction(**demande)
                    return self._json(200, tout())
            self._json(200, fonction(**demande))
        except Conflit as refus:
            self._json(409, {'erreurs': refus.erreurs})
        except Refus as refus:
            self._json(400, {'erreurs': refus.erreurs})
        except (TypeError, ValueError, KeyError, AttributeError) as erreur:
            self._json(400, {'erreurs': [f'Demande incomprise : {erreur}']})
        except OSError as erreur:
            self._json(500, {'erreurs': [f"Impossible d'écrire : {erreur}"]})

    def _permis(self) -> bool:
        """Seule la page de l'éditeur parle au serveur, pas un autre site ouvert à côté."""
        port = self.server.server_address[1]
        hotes = {f'127.0.0.1:{port}', f'localhost:{port}'}
        origine = self.headers.get('Origin')
        permis = (self.headers.get('Host') in hotes
                  and (origine is None or origine.removeprefix('http://') in hotes)
                  and (self.command == 'GET' or self.headers.get('Content-Type') == 'application/json'))
        if not permis:
            self.close_connection = True
            self._json(403, {'erreurs': ['Refusé.']})
        return permis

    def _json(self, code, valeur):
        self._envoyer(code, 'application/json', json.dumps(valeur, ensure_ascii=False).encode())

    def _envoyer(self, code, genre, corps):
        self.send_response(code)
        self.send_header('Content-Type', f'{genre}; charset=utf-8')
        self.send_header('Content-Length', str(len(corps)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


def ouvrir(port=PORT) -> ThreadingHTTPServer:
    """Sur ce port, ou sur un autre s'il est pris."""
    try:
        return ThreadingHTTPServer(('127.0.0.1', port), Reponse)
    except OSError:
        return ThreadingHTTPServer(('127.0.0.1', 0), Reponse)


def lancer(navigateur=True):
    serveur = ouvrir()
    adresse = f'http://127.0.0.1:{serveur.server_address[1]}/'
    print(f'Éditeur ouvert sur {adresse}\nCopies des fichiers remplacés : {COPIES}\n'
          'Ctrl+C pour le fermer.', file=sys.stderr)
    if navigateur:
        webbrowser.open(adresse)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()
