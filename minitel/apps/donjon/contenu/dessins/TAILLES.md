# Tailles des dessins

Toutes les tailles sont en **points, largeur × hauteur**. Dessiner directement à cette
taille : une image réduite perd ses yeux et sa bouche.

| Dessin | Taille | Cases à l'écran | Fichier |
|---|---|---|---|
| **Portrait de PNJ** | **32 × 42** | 16 × 14 | `maire.txt`, `luna.txt` |
| **Battler sprite** (ennemi de face) | **48 × 42 au plus** | 24 × 14 | `squelette.txt` (48 × 36) |
| **Flacon de vie (HP)** | **14 × 21** | 7 × 7 | `flacon_vie.txt` |
| **Flacon de mana** | **14 × 21** | 7 × 7 | `flacon_mana.txt` |
| **Torche** | **14 × 18** | 7 × 6 | `torche0.txt` (éteinte) à `torche3.txt` (vive) |
| **Icône de raccourci** | **8 × 8** (+ 1 ligne vide) | 4 × 3 | `icone_<objet>.txt` |
| Portrait du héros (inventaire) | 14 × 18 | 7 × 6 | `portrait.txt`, `portrait_blesse.txt` |
| Image d'un lieu | 52 × 42 | 26 × 14 | `village.txt`, `crypte.txt`... |

## Règles communes

- **Un point n'est pas carré** : il est 1,25 fois plus large que haut. Un visage de 32 × 42
  paraît donc presque carré (40 × 42). Dessiner un peu étroit, ou regarder l'image élargie
  à 125 %.
- **Largeur multiple de 2, hauteur multiple de 3** : une case du Minitel fait 2 × 3 points.
- **Deux gris au plus par case** de 2 × 3. Au-delà, les gris les moins présents sont
  remplacés par le plus proche des deux autres.
- **Huit gris**, notés de 0 à 7 :

| 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| noir | | | | | | | blanc |
| `#000000` | `#666666` | `#808080` | `#999999` | `#B3B3B3` | `#CCCCCC` | `#E6E6E6` | `#FFFFFF` |

- **Aplats et contour noir**, sans tramage ni dégradé fin. C'est plus net, et plus
  rapide à afficher.

## Dessin par dessin

**Portrait de PNJ.** Tête et haut des épaules, cadrés serré. Fond d'une seule couleur, absente
du personnage : il devient gris clair (6). Les images de 32 × 64 marchent aussi, mais seules 42
lignes sont gardées : placer le visage dans les 42 premières.

**Battler sprite.** En pied, sur fond noir (0). Il peut être plus petit que 48 × 42 ; il est placé
en haut à gauche. Éviter de remplir toute la surface : plus il y a de points, plus
l'affichage est long.

**Flacons.** Dans le fichier, la lettre `L` marque le liquide, que le jeu remplit et vide. Dans une
image, peindre le liquide d'une couleur unique, par exemple en rouge pur. Les deux
flacons doivent avoir des formes différentes. Plus le ventre est haut, plus le niveau est
précis.

**Torche.** Quatre images : éteinte, faible, moyenne, vive. Garder le manche à la même place.

**Icône de raccourci.** Dessinée en 8 × 8 ; la 9e ligne, en bas, reste noire pour séparer les
icônes. Le fichier texte garde donc 9 lignes. Blanc pur sur fond noir se lit le mieux. Un seul objet, une silhouette qu'on reconnaît sans détail. La
touche et la quantité sont écrites à gauche, en dehors de l'icône.

## Format

Un PNG à la bonne taille suffit : il est ensuite converti en fichier texte, un chiffre par point.
Le fichier texte peut aussi s'écrire ou se retoucher à la main.
