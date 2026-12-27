"""Fenêtre du simulateur : écran, clavier et mesures de débit."""
import threading
import time
import tkinter as tk
import traceback

from PIL import ImageTk

from minitel.constantes import (ANNULATION, CORRECTION, ENVOI, GUIDE,
    REPETITION, RETOUR, SOMMAIRE, SUITE)
from minitel.Sequence import Sequence

from .ecran import dessiner
from .serie import SerieSimulee

# touche du Mac : (nom, code Vidéotex, code Téléinformatique)
FONCTIONS = {
    'F1': ('Sommaire', SOMMAIRE, [0x1b, 0x4f, 0x50]),
    'F2': ('Guide', GUIDE, [0x1b, 0x4f, 0x6d]),
    'F3': ('Annulation', ANNULATION, [0x1b, 0x4f, 0x51]),
    'F4': ('Correction', CORRECTION, [0x1b, 0x4f, 0x6c]),
    'F5': ('Retour', RETOUR, [0x1b, 0x4f, 0x52]),
    'F6': ('Suite', SUITE, [0x1b, 0x4f, 0x6e]),
    'F7': ('Répétition', REPETITION, [0x1b, 0x4f, 0x70]),
    'F8': ('Envoi', ENVOI, [0x1b, 0x4f, 0x4d]),
}
FLECHES = {'Up': 0x41, 'Down': 0x42, 'Right': 0x43, 'Left': 0x44}
PERIODE = 40   # ms entre deux images


class Fenetre:

    def __init__(self, serie: SerieSimulee):
        self.serie = serie
        self.terminal = serie.terminal
        self.erreur = None
        self.fini = False
        self._precedent = None

        self.racine = tk.Tk()
        self.racine.title("Simulateur Minitel 1B")
        self.racine.resizable(False, False)
        self.image = tk.Label(self.racine, borderwidth=0)
        self.image.pack()

        barre = tk.Frame(self.racine)
        barre.pack(fill='x')
        for touche, (nom, *_) in FONCTIONS.items():
            tk.Button(barre, text=f"{nom}\n{touche}", takefocus=False,
                      command=lambda t=touche: self._fonction(t)
                      ).pack(side='left', expand=True, fill='x')

        self.mesures = tk.Label(self.racine, anchor='w', justify='left',
                                font='TkFixedFont', wraplength=630)
        self.mesures.pack(fill='x', padx=4, pady=4)
        self.racine.bind('<Key>', self._clavier)

    # ------------------------------------------------------------------
    # Clavier
    # ------------------------------------------------------------------

    def _fonction(self, touche):
        _, videotex, telinfo = FONCTIONS[touche]
        code = telinfo if self.terminal.mode == 'TELEINFORMATIQUE' else videotex
        self._envoyer(code)

    def _clavier(self, evenement):
        nom = evenement.keysym
        if nom in FONCTIONS:
            self._fonction(nom)
        elif nom in FLECHES:
            # Sans clavier étendu, les flèches n'émettent rien
            if self.terminal.clavier_etendu:
                self._envoyer([0x1b, 0x5b, FLECHES[nom]])
        elif nom in ('Return', 'KP_Enter'):
            self._envoyer([0x0d])
        elif nom == 'BackSpace':
            self._fonction('F4')
        elif nom == 'Escape':
            self._envoyer([0x1b])
        elif len(evenement.char) == 1 and evenement.char.isprintable():
            try:
                self._envoyer(evenement.char)
            except ValueError:
                pass   # caractère absent du clavier Minitel

    def _envoyer(self, contenu):
        self.serie.touche(Sequence(contenu).valeurs)

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------

    def _rafraichir(self):
        if self.fini:
            self.racine.destroy()
            return
        self.serie.avancer()
        eteint = int(time.monotonic() * 2) % 2 == 1
        with self.serie.verrou:
            image = dessiner(self.terminal, eteint)
            anomalies = dict(self.terminal.anomalies)
        contenu = image.tobytes()
        if contenu != self._precedent:
            self._precedent = contenu
            self._photo = ImageTk.PhotoImage(image)   # référence à conserver
            self.image.configure(image=self._photo)

        texte = (f"{self.terminal.mode}  {self.terminal.vitesse} bauds  |  "
                 f"dernière touche : {self.serie.octets} octets, "
                 f"{self.serie.duree:.2f} s")
        for nom, nombre in anomalies.items():
            texte += f"\n! {nom} (x{nombre})"
        if self.erreur:
            texte += f"\nERREUR du programme : {self.erreur}"
        self.mesures.configure(text=texte)
        self.racine.after(PERIODE, self._rafraichir)

    def executer(self, programme):
        """Lance `programme` en arrière-plan et affiche la fenêtre, qui se ferme avec
        lui ; elle reste ouverte s'il échoue, pour montrer l'erreur.

        tkinter exige le fil principal sur macOS, c'est donc le programme
        testé qui tourne dans un autre fil.
        """
        def lancer():
            try:
                programme()
                self.fini = True
            except Exception as erreur:
                traceback.print_exc()
                self.erreur = repr(erreur)

        threading.Thread(target=lancer, daemon=True).start()
        self._rafraichir()
        self.racine.mainloop()
