MoDEM
=========
<p align="center">
    MoDEM: MoDEM is a Desktop Environment on Minitel 
</p>

MoDEM est un projet Python permettant d'avoir un desktop manager qui trouve sur un Minitel.
MoDEM s'appuie sur la bibliothèqe PyMinitel et PySerial.

## 🚀 Updates
- [x] **\[26.01.206\]** Début du projet sur Github.

## 🧭 Table of Content
* [1. Documentation](#1-documentation)
* [2. Installation](#2-installation)

## 1. Documentation

Pour générer la documentation, il faut se placer dans le
sous-répertoire doc et taper la commande "make html". Les fichiers
générés se trouveront alors dans _build/html.

## 2. Installation

sudo python setup.py install

## 3. Lancement

```bash
python main.py                          # le bureau, sur le Minitel
python main.py --donjon                 # le jeu Donjon Vidéotex, directement
python main.py --simulateur --donjon    # le jeu, dans une fenêtre
python main.py --editeur                # l'éditeur du jeu : images, cartes, monstres
```

`--peripherique` indique le port série du Minitel.

## 4. Exemples

Le sous-répertoire test contient quelques exemples d’utilisation de la bibliothèque.
