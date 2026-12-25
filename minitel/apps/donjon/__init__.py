"""Donjon Vidéotex.

    contenu/    ce que le jeu contient : lieux, zones, passages, dessins
    regles/     ce qui s'y passe : partie, héros, objets, lumière
    ecrans/     ce que le joueur voit, et ses touches
    jeu.py      la boucle : une pile d'écrans devant une partie

Chaque couche ne connaît que celles qui la précèdent. contenu/ et regles/
n'affichent rien : ils se testent sans Minitel. Les règles préviennent les
écrans par des événements (regles/evenements.py).

Ajouter :
    une zone    un fichier dans contenu/zones/ et une entrée dans MONDE
    un objet    une entrée dans OBJETS et un dessin icone_<nom>.txt
    un écran    une classe d'Ecran, ouverte par une touche ou un événement

essai.py est un banc d'essai de la vitesse d'affichage, à part du jeu.
"""
