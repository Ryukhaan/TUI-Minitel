"""Minitel 1B virtuel : reçoit des octets, tient l'écran à jour et répond.

Ce module ne connaît ni le temps ni l'affichage : la vitesse est gérée par
serie.py et le dessin par ecran.py.

Limites connues : le temps de traitement propre au Minitel n'est pas simulé,
et le mode téléinformatique est une approximation. Toute séquence non gérée
est notée dans `anomalies` au lieu d'être ignorée en silence.
"""
from collections import Counter
from dataclasses import dataclass, replace

from .police import G2

VITESSES = {0x52: 300, 0x64: 1200, 0x76: 4800, 0x7f: 9600}
CODES_VITESSE = {v: k for k, v in VITESSES.items()}
VITESSE_MAX = 4800   # Minitel 1B

PRO = (0x1b, 0x39), (0x1b, 0x3a), (0x1b, 0x3b)


@dataclass(frozen=True)
class Case:
    """Contenu d'une case de l'écran."""
    code: int = 0x20
    jeu: str = 'G0'          # G0 (texte), G1 (mosaïque) ou G2 (accents)
    texte: int = 7
    fond: int = 0
    inverse: bool = False
    clignote: bool = False
    souligne: bool = False   # en G1 : mosaïque disjointe
    masque: bool = False
    large: bool = False
    haut: bool = False
    partie_x: int = 0        # quart affiché d'un caractère agrandi
    partie_y: int = 0


VIDE = Case()


class MinitelVirtuel:

    def __init__(self):
        self.vitesse = 1200
        self.anomalies = Counter()
        self.octets_recus = 0
        self.bips = 0
        self.echo = True
        self.clavier_etendu = False
        self.clavier_c0 = False
        self.minuscules = False
        self.rouleau = False
        self.curseur_visible = False
        self._reponses = bytearray()
        self._initialiser_mode('VIDEOTEX')

    def _initialiser_mode(self, mode):
        self.mode = mode
        self.colonnes = 40 if mode == 'VIDEOTEX' else 80
        # La rangée 0 est la ligne d'état
        self.ecran = [[VIDE] * self.colonnes for _ in range(25)]
        self.x, self.y = 1, 1
        self._avant_etat = None
        self._sequence = []
        self._dernier = None
        self._insertion = False
        self._reinitialiser_attributs()

    def _reinitialiser_attributs(self):
        self.attributs = VIDE
        # Attributs de zone (fond, soulignement, masquage) reçus en mode
        # texte : ils ne prennent effet qu'au prochain espace.
        self._attente = {}

    # ------------------------------------------------------------------
    # Échanges avec l'ordinateur
    # ------------------------------------------------------------------

    def recevoir(self, octet: int):
        """Traite un octet envoyé par l'ordinateur."""
        self.octets_recus += 1
        self._traiter(octet & 0x7f)   # liaison à 7 bits

    def prendre_reponses(self) -> bytes:
        reponses = bytes(self._reponses)
        self._reponses.clear()
        return reponses

    def _repondre(self, *octets):
        self._reponses.extend(octets)

    def touche(self, octets):
        """Simule une touche du clavier."""
        self._repondre(*octets)
        if self.echo:
            for octet in octets:
                self._traiter(octet)

    def _anomalie(self, texte):
        self.anomalies[texte] += 1

    # ------------------------------------------------------------------
    # Analyse des séquences
    # ------------------------------------------------------------------

    def _traiter(self, c):
        if self._sequence:
            self._sequence.append(c)
            if self._sequence_complete():
                sequence, self._sequence = self._sequence, []
                self._executer(sequence)
        elif c in (0x1b, 0x1f, 0x13) or (
                c in (0x12, 0x16, 0x19) and self.mode != 'TELEINFORMATIQUE'):
            self._sequence = [c]
        elif c < 0x20:
            self._controle(c)
        else:
            self._ecrire(c)

    def _sequence_complete(self):
        s = self._sequence
        if s[0] in (0x12, 0x13):
            return len(s) == 2
        if s[0] in (0x16, 0x19):
            # Un accent (0x41 à 0x4b) est suivi de la lettre à accentuer
            return len(s) == (3 if 0x41 <= s[1] <= 0x4b else 2)
        if s[0] == 0x1f:
            return len(s) == 3
        # ESC
        if s[1] == 0x5b:
            return len(s) > 2 and 0x40 <= s[-1] <= 0x7e
        if s[1] in (0x39, 0x3a, 0x3b):
            return len(s) == s[1] - 0x39 + 3
        if s[1] == 0x59 and self.mode == 'TELEINFORMATIQUE':
            return len(s) == 4
        if 0x20 <= s[1] <= 0x2f:
            # Désignation d'un jeu de caractères : intermédiaires puis final
            return len(s) > 2 and s[-1] >= 0x30
        return True

    def _executer(self, s):
        if s[0] == 0x12:
            if self._dernier is not None:
                for _ in range(s[1] - 0x40):
                    self._ecrire(self._dernier)
        elif s[0] == 0x13:
            pass   # code de touche de fonction, sans effet à l'écran
        elif s[0] in (0x16, 0x19):
            self._accent(tuple(s[1:]))
        elif s[0] == 0x1f:
            self._positionner(s[1], s[2])
        elif s[1] == 0x5b:
            self._csi(''.join(map(chr, s[2:-1])), chr(s[-1]))
        elif s[1] in (0x39, 0x3a, 0x3b):
            self._protocole(s[2:])
        elif self.mode == 'TELEINFORMATIQUE':
            if s[1] == 0x59:
                self._anomalie("ESC Y (VT52) : à vérifier sur un vrai Minitel 1B")
                self.y = max(1, min(24, s[2] - 0x1f))
                self.x = max(1, min(80, s[3] - 0x1f))
            else:
                self._anomalie(f"ESC {s[1]:02x} en téléinformatique")
        else:
            self._attribut(s)

    def _controle(self, c):
        telinfo = self.mode == 'TELEINFORMATIQUE'
        if c == 0x07:
            self.bips += 1
        elif c == 0x08:
            self._deplacer(-1, 0)
        elif c == 0x09:
            self._deplacer(1, 0)
        elif c == 0x0a:
            if self.y == 0:
                # Sortie de la ligne d'état : retour à la position d'avant
                self.x, self.y = self._avant_etat or (1, 1)
                self._reinitialiser_attributs()
            else:
                self._descendre()
        elif c == 0x0b:
            self._deplacer(0, -1)
        elif c == 0x0c:
            if telinfo:
                self._anomalie("FF en téléinformatique : à vérifier sur un vrai Minitel 1B")
            self.ecran[1:] = [[VIDE] * self.colonnes for _ in range(24)]
            self.x = self.y = 1
            self._reinitialiser_attributs()
        elif c == 0x0d:
            self.x = 1
        elif c in (0x0e, 0x0f):
            if not telinfo:
                self._attente.pop('souligne', None)
                self.attributs = replace(
                    self.attributs, jeu='G1' if c == 0x0e else 'G0',
                    souligne=False, inverse=False, large=False, haut=False,
                    fond=self._attente.pop('fond', self.attributs.fond))
        elif c == 0x11:
            self.curseur_visible = True
        elif c == 0x14:
            self.curseur_visible = False
        elif c == 0x18:
            if telinfo:
                self._anomalie("CAN en téléinformatique : à vérifier sur un vrai Minitel 1B")
            self._remplir(self.y, self.x, self.colonnes)
        elif c == 0x1e and not telinfo:
            self.x = self.y = 1
            self._reinitialiser_attributs()
        elif c != 0x00:
            self._anomalie(f"code de contrôle {c:02x}")

    def _attribut(self, s):
        c = s[1]
        mosaique = self.attributs.jeu == 'G1'
        if 0x40 <= c <= 0x47:
            self._changer(texte=c - 0x40)
        elif 0x50 <= c <= 0x57:
            if mosaique:
                self._changer(fond=c - 0x50)
            else:
                self._attente['fond'] = c - 0x50
        elif c in (0x48, 0x49):
            self._changer(clignote=c == 0x48)
        elif 0x4c <= c <= 0x4f:
            if mosaique:
                return
            haut = c in (0x4d, 0x4f) and self.y > 1
            self._changer(haut=haut, large=c in (0x4e, 0x4f))
        elif c in (0x58, 0x5f):
            self._attente['masque'] = c == 0x58
        elif c in (0x59, 0x5a):
            if mosaique:
                self._changer(souligne=c == 0x5a)
            else:
                self._attente['souligne'] = c == 0x5a
        elif c in (0x5c, 0x5d):
            if not mosaique:
                self._changer(inverse=c == 0x5d)
        elif c == 0x61:
            self._repondre(0x1f, 0x40 + self.y, 0x40 + self.x)
        else:
            self._anomalie("ESC " + ' '.join(f"{v:02x}" for v in s[1:]))

    def _changer(self, **valeurs):
        self.attributs = replace(self.attributs, **valeurs)

    def _positionner(self, ligne, colonne):
        if 0x40 <= ligne <= 0x58 and 0x41 <= colonne <= 0x40 + self.colonnes:
            y, x = ligne - 0x40, colonne - 0x40
        elif 0x30 <= ligne <= 0x32 and 0x30 <= colonne <= 0x39:
            y, x = (ligne - 0x30) * 10 + colonne - 0x30, 1
            if y > 24:
                return self._anomalie(f"position hors écran : rangée {y}")
        else:
            return self._anomalie(f"US {ligne:02x} {colonne:02x} : position "
                                  "invalide ou caractères redéfinis (absents du 1B)")
        if y == 0 and self.y != 0:
            self._avant_etat = (self.x, self.y)
        self.x, self.y = x, y
        self._reinitialiser_attributs()

    # ------------------------------------------------------------------
    # Écriture et curseur
    # ------------------------------------------------------------------

    def _accent(self, code):
        if code in G2:
            self._ecrire(G2[code], jeu='G2')
        else:
            self._anomalie("caractère accentué " + ' '.join(f"{v:02x}" for v in code))
            if len(code) == 2:
                self._ecrire(code[1])

    def _ecrire(self, code, jeu=None):
        if jeu is None:
            self._dernier = code
        if (code == 0x20 and jeu is None and self._attente
                and self.attributs.jeu == 'G0'):
            self._changer(**self._attente)
            self._attente = {}
        case = replace(self.attributs, code=code)
        if jeu:
            case = replace(case, jeu=jeu)

        largeur = 2 if case.large and self.x < self.colonnes else 1
        hauteur = 2 if case.haut and self.y > 1 else 1
        case = replace(case, large=largeur == 2, haut=hauteur == 2)
        rangee = self.ecran[self.y]
        if self._insertion:
            rangee[self.x - 1:] = ([VIDE] * largeur + rangee[self.x - 1:])[:self.colonnes - self.x + 1]
        for px in range(largeur):
            for py in range(hauteur):
                # En double hauteur, la rangée courante est celle du bas
                self.ecran[self.y - hauteur + 1 + py][self.x - 1 + px] = \
                    replace(case, partie_x=px, partie_y=py)

        self.x += largeur
        if self.x > self.colonnes:
            if self.y == 0:
                self.x = self.colonnes
            else:
                self.x = 1
                self._descendre()

    def _descendre(self):
        if self.y < 24:
            self.y += 1
        elif self.rouleau or self.mode == 'TELEINFORMATIQUE':
            del self.ecran[1]
            self.ecran.append([VIDE] * self.colonnes)
        else:
            self.y = 1

    def _deplacer(self, dx, dy):
        if self.y == 0:
            self.x = max(1, min(self.colonnes, self.x + dx))
            return
        position = (self.y - 1 + dy) * self.colonnes + self.x - 1 + dx
        position %= 24 * self.colonnes
        self.y, self.x = position // self.colonnes + 1, position % self.colonnes + 1

    def _remplir(self, y, debut, fin):
        for x in range(debut, fin + 1):
            self.ecran[y][x - 1] = VIDE

    # ------------------------------------------------------------------
    # Séquences CSI
    # ------------------------------------------------------------------

    def _csi(self, parametres, final):
        telinfo = self.mode == 'TELEINFORMATIQUE'
        if parametres == '?' and final == '{' and telinfo:
            self._initialiser_mode('VIDEOTEX')
            return self._repondre(0x13, 0x5e)
        try:
            valeurs = [int(p) if p else 0 for p in parametres.split(';')]
        except ValueError:
            return self._anomalie(f"CSI {parametres}{final}")
        n = valeurs[0]
        pas = max(1, n)

        if final == 'A':
            self.y = max(1, self.y - pas)
        elif final == 'B':
            self.y = min(24, self.y + pas)
        elif final == 'C':
            self.x = min(self.colonnes, self.x + pas)
        elif final == 'D':
            self.x = max(1, self.x - pas)
        elif final == 'H':
            colonne = valeurs[1] if len(valeurs) > 1 else 1
            self.y = max(1, min(24, pas))
            self.x = max(1, min(self.colonnes, colonne or 1))
        elif final == 'J' and n in (0, 1, 2):
            if n != 1:
                self._remplir(self.y, self.x if n == 0 else 1, self.colonnes)
            else:
                self._remplir(self.y, 1, self.x)
            for y in range(1, 25):
                if (y > self.y and n != 1) or (y < self.y and n != 0):
                    self._remplir(y, 1, self.colonnes)
        elif final == 'K' and n in (0, 1, 2):
            self._remplir(self.y, self.x if n == 0 else 1,
                          self.x if n == 1 else self.colonnes)
        elif final == 'P':
            rangee = self.ecran[self.y]
            del rangee[self.x - 1:self.x - 1 + pas]
            rangee.extend([VIDE] * (self.colonnes - len(rangee)))
        elif final in 'LM' and self.y > 0:
            for _ in range(min(pas, 25 - self.y)):
                if final == 'L':
                    self.ecran.insert(self.y, [VIDE] * self.colonnes)
                    self.ecran.pop()
                else:
                    del self.ecran[self.y]
                    self.ecran.append([VIDE] * self.colonnes)
        elif final in 'hl' and n == 4:
            self._insertion = final == 'h'
        elif final == 'm' and telinfo:
            for v in valeurs:
                if v == 0:
                    self._reinitialiser_attributs()
                elif v == 4:
                    self._changer(souligne=True)
                elif v == 5:
                    self._changer(clignote=True)
                elif v == 7:
                    self._changer(inverse=True)
        else:
            self._anomalie(f"CSI {parametres}{final}")

    # ------------------------------------------------------------------
    # Commandes protocole (PRO1, PRO2, PRO3)
    # ------------------------------------------------------------------

    def _protocole(self, p):
        if self.mode == 'TELEINFORMATIQUE':
            return self._anomalie("commande protocole en téléinformatique")
        commande = p[0]
        if len(p) == 1:
            if commande == 0x7b:       # identification : Telic, Minitel 1B
                self._repondre(0x01, ord('C'), ord('u'), ord('4'), 0x04)
            elif commande == 0x70:
                self._repondre(*PRO[1], 0x71, 0x40)
            elif commande == 0x72:
                self._repondre_fonctionnement()
            elif commande == 0x74:
                self._repondre_vitesse()
            elif commande == 0x76:
                self._repondre(*PRO[1], 0x77, 0x40)
            else:
                self._anomalie(f"PRO1 {commande:02x}")
        elif len(p) == 2:
            if commande == 0x6b:
                vitesse = VITESSES.get(p[1])
                if vitesse and vitesse <= VITESSE_MAX:
                    self.vitesse = vitesse
                else:
                    self._anomalie(f"vitesse {vitesse} refusée par le Minitel 1B")
                self._repondre_vitesse()
            elif commande in (0x69, 0x6a) and p[1] in (0x43, 0x45):
                if p[1] == 0x43:
                    self.rouleau = commande == 0x69
                else:
                    self.minuscules = commande == 0x69
                self._repondre_fonctionnement()
            elif p == [0x31, 0x7d]:
                self._initialiser_mode('TELEINFORMATIQUE')
                self._repondre(0x1b, 0x5b, 0x3f, 0x7a)
            elif p == [0x32, 0x7d]:
                self._initialiser_mode('MIXTE')
                self._repondre(0x13, 0x70)
            elif p == [0x32, 0x7e]:
                self._initialiser_mode('VIDEOTEX')
                self._repondre(0x13, 0x71)
            else:
                self._anomalie(f"PRO2 {commande:02x} {p[1]:02x}")
        else:
            if commande in (0x60, 0x61):
                if p[1:] == [0x58, 0x52]:
                    self.echo = commande == 0x61
                else:
                    self._anomalie(f"aiguillage {p[1]:02x} {p[2]:02x} non simulé")
                self._repondre(*PRO[2], 0x63, p[1], 0x40 | (commande & 1))
            elif commande in (0x69, 0x6a) and p[1] == 0x59 and p[2] in (0x41, 0x43):
                if p[2] == 0x41:
                    self.clavier_etendu = commande == 0x69
                else:
                    self.clavier_c0 = commande == 0x69
                etat = 0x40 | self.clavier_etendu | self.clavier_c0 << 2
                self._repondre(*PRO[2], 0x73, 0x59, etat)
            else:
                self._anomalie("PRO3 " + ' '.join(f"{v:02x}" for v in p))

    def _repondre_vitesse(self):
        self._repondre(*PRO[1], 0x75, CODES_VITESSE[self.vitesse])

    def _repondre_fonctionnement(self):
        etat = 0x40 | (self.colonnes == 80) | self.rouleau << 1 | self.minuscules << 3
        self._repondre(*PRO[1], 0x73, etat)

    # ------------------------------------------------------------------

    def texte(self) -> list[str]:
        """Contenu de l'écran en texte, rangées 0 à 24 (pour les tests)."""
        accents = {glyphe: suite for suite, glyphe in reversed(G2.items())}
        def lire(case):
            if case.jeu == 'G1':
                return ' ' if case.code == 0x20 else '#'
            if case.jeu == 'G2':
                return chr(accents[case.code][-1])
            return chr(case.code)
        return [''.join(map(lire, rangee)) for rangee in self.ecran]
