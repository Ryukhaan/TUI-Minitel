"""Donjon Vidéotex.

    contenu/    ce que le jeu contient : le monde et ses zones, personnages, dessins,
                et tous les textes, un fichier par langue dans contenu/langues/
    regles/     ce qui s'y passe : partie, personnages, déplacements, combat, dialogue,
                sauvegarde (dans ~/.modem/donjon.json, ou $DONJON_SAUVEGARDE)
    ecrans/     ce que le joueur voit, et ses touches
    jeu.py      la boucle : une pile d'écrans devant une partie
    editeur/    à part du jeu : images, cartes et monstres, dans le navigateur
                (python main.py --editeur)

Chaque couche ne connaît que celles qui la précèdent. contenu/ et regles/
n'affichent rien : ils se testent sans Minitel. Les règles préviennent les
écrans par des événements (regles/evenements.py).

Ajouter (et ses textes dans langues/fr.ini) :
    une zone    deux fichiers dans contenu/zones/ (plan .txt, contenu .json) et une entrée
                dans contenu/monde.json ; la suite se fait dans l'éditeur
    un monstre  dans l'éditeur, qui écrit contenu/monstres.json
    un habitant une entrée dans PERSONNAGES, et sa place dans l'éditeur
    un objet    une entrée dans OBJETS (format dans fiches.py) et un dessin icone_<clé>.txt
    un écran    une classe d'Ecran, ouverte par une touche ou un événement

essai.py est un banc d'essai de la vitesse d'affichage, à part du jeu.
"""
