"""Port série simulé, avec la même interface que serial.Serial.

Le débit de la liaison est respecté : chaque octet occupe 10 bits (départ,
7 bits, parité, arrêt), soit 480 octets par seconde à 4800 bauds.
"""
import threading
import time
from collections import deque

from .terminal import MinitelVirtuel

BITS_PAR_OCTET = 10


class SerieSimulee:

    def __init__(self, terminal: MinitelVirtuel = None, baudrate: int = 1200,
                 timeout: float = 1, latence: float = 0):
        """
        :param latence: attente ajoutée à chaque flush(), en secondes. Permet
            d'imiter le coût d'un adaptateur USB ; sa vraie valeur est à
            mesurer sur le matériel.
        """
        self.terminal = terminal or MinitelVirtuel()
        self.baudrate = baudrate
        self.timeout = timeout
        self.latence = latence
        self.verrou = threading.RLock()
        self._aller = deque()        # (instant d'arrivée, vitesse, octet)
        self._retour = deque()
        self._fin_aller = 0.0
        self._fin_retour = 0.0
        self.remettre_compteurs()

    # ------------------------------------------------------------------
    # Interface de serial.Serial utilisée par la classe Minitel
    # ------------------------------------------------------------------

    def write(self, donnees: bytes) -> int:
        with self.verrou:
            for octet in donnees:
                depart = max(time.monotonic(), self._fin_aller)
                self._fin_aller = depart + BITS_PAR_OCTET / self.baudrate
                self._aller.append((self._fin_aller, self.baudrate, octet))
                if self._premier is None:
                    self._premier = depart
                self.octets += 1
        return len(donnees)

    def flush(self):
        reste = self._fin_aller - time.monotonic()
        time.sleep(max(0, reste) + self.latence)
        self.avancer()

    def read(self, taille: int = 1) -> bytes:
        limite = time.monotonic() + self.timeout
        lus = bytearray()
        while len(lus) < taille:
            self.avancer()
            with self.verrou:
                if self._retour and self._retour[0][0] <= time.monotonic():
                    _, vitesse, octet = self._retour.popleft()
                    # À la mauvaise vitesse, la réponse est illisible
                    if vitesse == self.baudrate:
                        lus.append(octet)
                    continue
            if time.monotonic() >= limite:
                break
            time.sleep(0.002)
        return bytes(lus)

    def close(self):
        pass

    # ------------------------------------------------------------------
    # Simulation
    # ------------------------------------------------------------------

    def avancer(self):
        """Remet au Minitel les octets arrivés à l'instant présent."""
        with self.verrou:
            maintenant = time.monotonic()
            while self._aller and self._aller[0][0] <= maintenant:
                self._dernier, vitesse, octet = self._aller.popleft()
                if vitesse == self.terminal.vitesse:
                    self.terminal.recevoir(octet)
                else:
                    self.illisibles += 1
                self._recuperer_reponses(self._dernier)

    def _recuperer_reponses(self, instant):
        for octet in self.terminal.prendre_reponses():
            vitesse = self.terminal.vitesse
            self._fin_retour = max(instant, self._fin_retour) + BITS_PAR_OCTET / vitesse
            self._retour.append((self._fin_retour, vitesse, octet))

    def touche(self, octets):
        """Appuie sur une touche et relance la mesure de l'affichage."""
        with self.verrou:
            self.remettre_compteurs()
            self.terminal.touche(octets)
            self._recuperer_reponses(time.monotonic())

    # ------------------------------------------------------------------
    # Mesures
    # ------------------------------------------------------------------

    def remettre_compteurs(self):
        self.octets = 0
        self.illisibles = 0
        self._premier = None
        self._dernier = None

    @property
    def duree(self) -> float:
        """Temps entre le premier et le dernier octet depuis la remise à zéro."""
        if self._premier is None or self._dernier is None:
            return 0.0
        return max(0.0, self._dernier - self._premier)
