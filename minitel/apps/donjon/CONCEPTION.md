# Donjon : conception du jeu

Version 7, à discuter. On fixe d'abord le **gameplay** : noms, histoire et
bestiaire sont provisoires. Ce qui est déjà codé est listé en section 11.
**[toi]** : ton idée. **[moi]** : ma proposition, à valider. Tous les nombres sont
des valeurs de départ, à régler en jouant.

L'histoire du monde est dans [HISTOIRE.md](HISTOIRE.md), les quêtes dans l'ordre dans [DEROULE.md](DEROULE.md) :
en cas de désaccord avec ce document, ce sont eux qui font foi.

## 1. Le jeu en une phrase

> Le monde s'éteint. Tu portes une des dernières flammes, et tu choisis sa
> force : vive, elle te protège mais se consume ; basse, elle dure, mais le noir
> s'approche.

## 2. Les piliers

1. **La lumière est un réglage, pas un compte à rebours** [toi].
2. **Peu de combats, mais chacun est une scène** [toi].
3. **La carte donne un avantage, le vrai combat se joue de face** [toi].
4. **Un monde ouvert qui se relie peu à peu** [toi] : on va où l'on veut, et
   chaque raccourci rapproche ce qu'on connaît déjà.

## 3. La boucle

```
  1. VILLAGE       se préparer, parler, apprendre une rumeur
        │
        ▼
  2. EXPLORATION   zones libres et scènes fixes ◄────────┐
        │                                                │
        ▼                                                │
  3. LA FLAMME BAISSE                                    │
        ├── je continue, plus fort ou plus discret ──────┘
        ├── je rallume un brasero : un abri pour toujours
        ├── je rentre : à pied, par un raccourci, par un grand brasero ─► 1
        └── je meurs ─► réveil au dernier village ─► 1
```

Face à un **mur** (section 8), le joueur a toujours trois réponses [toi] : jouer
mieux, se renforcer dans une zone libre, ou explorer ailleurs.

## 4. La lumière

### Une lanterne plutôt qu'une torche [moi]

Une torche brûle comme elle veut ; une **lanterne** se règle. Ton idée demande
donc deux informations distinctes, là où le jeu n'en a qu'une aujourd'hui :

- **le réglage** : la flamme dessinée à droite de l'écran, déjà faite ;
- **l'huile qui reste** : une troisième barre, sous VIE et MANA.

### Trois réglages, une touche

| Réglage | Huile par pas | Pas avec 240 | Tu vois à | Le noir | Butin |
|---|---|---|---|---|---|
| **Vive** | 3 | 80 | 5 cases | rien ne vient | × 1 |
| **Moyenne** | 2 | 120 | 4 cases | une ombre peut venir | × 1,5 |
| **Basse** | 1 | 240 | 2 cases | des ombres viennent, plus fortes | × 2,5 |
| *Vide* | | | 1 case | la Chasse | |

Le joueur règle ainsi lui-même la difficulté, à tout moment. Un prudent fait de
courtes sorties en pleine lumière, un expert de longues traversées dans le noir.

### Deux pièges à éviter [moi]

1. **Marcher en flamme basse, puis l'ouvrir en grand dès qu'un monstre arrive.**
   On aurait la durée et la sécurité. Règle : **la force et le butin d'un monstre
   sont fixés quand il apparaît.** Ouvrir la flamme après coup aide à y voir,
   pas à l'affaiblir.
2. **La flamme basse cumule trop d'avantages** : elle dure plus et paie plus. Le
   danger doit donc monter plus vite que le gain. C'est le premier réglage à
   surveiller ; si tout le monde joue en basse, il est raté.

### Les braseros [toi et moi]

En rallumer un coûte 60 d'huile, et c'est **définitif**. Autour de lui, aucune
ombre n'entre, et la lanterne ne consomme plus.

Les **grands braseros**, un par région, permettent en plus de voyager de l'un à
l'autre. Ce sont tes « warps », liés au thème. Ils doivent rester rares : si l'on
rentre de partout, « j'explore ou je rentre ? » n'est plus une question.

## Sauvegarde [décidé : automatique, codé]

Une seule partie, enregistrée à chaque changement de zone, au début et à la fin de chaque combat,
après une mort et en quittant. Quitter en plein combat ramène à son début. Une zone dont le plan a
changé depuis repart à neuf ; le héros garde tout. L'écran de lancement [toi : variante B]
montre le titre et la torche ; « Continuer » reprend sur la carte, « Nouvelle partie » demande
confirmation.

## 5. Bêtes et ombres [moi]

> **Mis de côté pour le moment** [décidé le 2026-12-26] : la partie tactique sur la carte. Toute
> rencontre, bête ou ombre, est **un** combat de face. Plus de morsure sur la carte, plus de
> surprise, plus de renforts. Les ennemis voient et poursuivent toujours le héros. Ce qui suit, et
> tout ce qui parle ailleurs de surprendre ou d'affaiblir sur la carte, reste une idée pour plus tard.

Tu proposes que seuls les monstres faibles osent la lumière. Pour que ce soit
évident au joueur, je propose **deux familles**. Elles règlent d'un coup la
lumière, les deux combats et le butin :

| | **Bêtes** | **Ombres** |
|---|---|---|
| Qui | rats, loups, chauves-souris | goules, gisants, veilleurs |
| Lumière | indifférentes | ne la supportent pas |
| Force | faibles | fortes |
| Combat | **un geste sur la carte**, sans écran de combat | **de face**, long et stratégique |
| Butin, progrès | presque rien | beaucoup |
| Où | zones libres | scènes fixes, et partout quand la flamme baisse |

Sur la carte, chacun est une **majuscule en négatif**, pour sauter aux yeux [toi] : fond gris s'il
t'ignore, blanc s'il t'a vu ou s'il s'agit d'un habitant. Le joueur apprend la lettre de chacun. Et une partie en
flamme vive donne surtout des bêtes, donc **très peu de changements d'écran**.

## 6. Le combat

### Peu de combats, mais de vrais combats [toi]

Changer d'écran coûte environ 4 s, aller et retour. Sur un combat de trois tours,
c'est le quart du temps passé à attendre. Sur dix tours, c'est un dixième (à 4 s de
réflexion par tour, hypothèse). D'où l'objectif : **8 à 12 décisions par combat, et
4 combats environ par expédition de vingt minutes.** L'inspiration est Fear & Hunger :
un combat est un risque qu'on choisit de prendre, pas une corvée.

### Sur la carte : prendre l'avantage, ou passer son chemin

Les **bêtes** ne sont plus des combats [moi]. Marcher dessus les tue ou les chasse, et
elles mordent si on les laisse venir. Elles usent, elles ne retiennent pas.

Contre une **ombre**, la carte ne sert qu'à choisir **comment le combat commence** :

| Sur la carte | De face |
|---|---|
| l'atteindre sans être vu | elle perd son premier tour, et tes deux premiers coups au torse comptent double |
| la blesser de loin (trait) | torse déjà entamé |
| la pousser contre un mur, un obstacle | jambes déjà touchées |
| la contourner, l'attirer ailleurs | pas de combat du tout |

Une touche, puis une direction, un tour par action :

| Action | Portée | Effet |
|---|---|---|
| **Pousser** | contact | recule d'une case ; mur : jambes touchées |
| **Fiole** | 4 cases | assomme trois tours : de quoi la surprendre, ou fuir |
| **Trait** (mana) | 5 cases | blesse |
| **Bond** (mana) | 3 cases | te déplace |
| **Leurre** | 5 cases | attire ailleurs un ennemi qui ne t'a pas vu |

Plus rien ne tue une ombre sur la carte, pas même l'eau ou le vide. Plus tard, un objet
ou un sort de dissimulation [toi] permettra de s'approcher ou de contourner plus souvent.

### De face, version 2 : lire l'annonce [toi et moi, codé, sauf les sorts]

**Un tour :**
1. l'ennemi **annonce** une attaque, et l'on voit quelle partie la porte ;
2. le héros choisit : frapper une partie, se servir d'une main, d'un objet ou d'un sort, reculer ;
3. son action se résout, puis celle de l'ennemi si elle n'a pas été annulée.

L'ennemi tire son annonce au sort parmi les attaques qui lui restent.

**D'une à cinq parties** [toi], chacune avec sa vie, sa défense et le nom que lui donne l'ennemi (« bras à
l'épée », « patte ») ; jamais « gauche » ou « droite ».

| Partie | Quand elle cède |
|---|---|
| **Corps** | l'ennemi meurt ; beaucoup de vie, on ne le rate jamais |
| **Tête** | l'ennemi meurt ; peu de vie, mais **le coup peut rater** |
| **Bras 1, bras 2** | leurs attaques sont perdues pour de bon |
| **Jambes** | leurs attaques aussi, et **tous les coups du héros réussissent** [toi] : la tête ne se rate plus, l'attaque visée est toujours arrêtée |

Ce sont les effets habituels : l'éditeur les change partie par partie (il meurt, coups sûrs, rien
de plus). Un squelette peut donc continuer sans sa tête.

**Une partie brisée disparaît du dessin** [toi, codé]. Le monstre garde une seule image ; dans
l'éditeur, on y peint chaque partie, ce qui donne un fichier par partie dans
`contenu/dessins/decoupes/`. Le corps est tout ce qui n'est pas peint.

**Intercepter.** Frapper la partie qui attaque peut annuler le coup. Raté, le coup du héros
blesse quand même : « trop lent » s'écrit alors dessus. La chance n'est jamais montrée [toi].

**Le « ! »** [toi, 2026-12-26] marque la partie qui va frapper, si la torche l'éclaire assez. Jamais
de hasard : cela dépend de l'attaque et de la lumière. Sinon, il reste le texte de l'annonce.

| Attaque | Visible dès |
|---|---|
| évidente | torche faible |
| normale | torche moyenne |
| discrète | torche vive |
| masquée | jamais |

La torche ne s'use pas en combat ; la rallumer prend un tour.

> chance = 50 % + 10 % × (dextérité − difficulté), entre 10 et 90 %

La même formule sert pour toucher la tête. Une attaque a donc **deux nombres, puissance et
difficulté** ; un coup « imparable » est seulement très difficile. Briser la partie qui attaque
annule toujours le coup.

**Dégâts** [toi], arrondis une seule fois, à la fin, et **jamais négatifs mais parfois nuls** :

> attaque = (5 × force + arme [min à max]) × (1 + bonus des pièces + bonus des sorts)
> défense = somme des défenses × (1 + bonus des pièces + bonus des sorts)
> dégâts = attaque − défense

Les bonus s'additionnent avant de multiplier [moi]. Force : dégâts. Dextérité : réussir. Tous les
nombres d'aujourd'hui sont multipliés par 5 : vie = 100 + 25 × vitalité.

**Une compétence par main.** « Arme » et « bouclier » deviennent main droite et main gauche.
**On n'attaque qu'avec la compétence de son arme** [toi, codé] : `E` pour la main droite, `A` pour la
gauche si elle tient une arme. Une arme sert à chaque tour, sans mana ; mains nues, `E` donne un coup simple.
**Se garder demande un bouclier** [toi], ou plus tard un sort : `A` le lève, un tour sur trois.

| Objet | Compétence | Effet, à chaque coup |
|---|---|---|
| Bouclier | Brandir | défense + 40 ce tour-ci |
| Épée | Parer | dextérité + 1 : touche la tête et arrête mieux les attaques |
| Hache | Fendre | dégâts × 1,5, mais on encaisse × 1,25 |
| Deux mains | à trouver | plus forte, sans bouclier (pas calculé) |

Épée et hache ont été adoucies [moi] : à chaque coup, leurs anciens effets rendaient tout facile.

**Les sorts** coûtent de la mana : **Trait** (la magie remplace la dextérité), **Écran** (réduit le
prochain coup), **Entrave** (baisse la difficulté des attaques). La mana remonte un peu à
chaque tour ; une potion en rend une quantité fixe ; le repos la rend toute.

**Durée** [décidé] : 10 tours au plus pour un combat normal.

**Calcul**, contre un gisant : corps 125, tête 75, bras 25 et 50, jambes 50 ; griffe 25
(difficulté 3), coup lourd 70 (8), morsure 40 (5), charge 30 (4) ; tête difficile à toucher (5).

| Héros : force 3, dextérité 3, 200 PV, épée | Victoires | Vie restante | Tours |
|---|---|---|---|
| **le meilleur jeu** | 95 % | 90 | 10 |
| le même, avec un bouclier | 97 % | 107 | 11 |
| bras fort, puis jambes, puis tête | 68 % | 29 | 8 |
| toujours le corps | 65 % | 29 | 5 |
| jambes, puis tête | 64 % | 36 | 5 |
| toujours intercepter | 63 % | 46 | 9 |
| toujours la tête | 14 % | 9 | 6 |
| **magicien** (magie 5, 150 PV), Trait et Écran | 46 % | 12 | 5 |
| magicien sans sorts | 0 % | 0 | 5 |

- Réfléchir vaut beaucoup mieux qu'une recette, et les recettes se valent.
- Avec 5 en dextérité, « toujours intercepter » monte à 80 % ; avec 5 en force, « toujours le
  corps » monte à 98 % : chaque caractéristique a son style, et un vieil ennemi devient facile [toi].
- Raccourcir rend chaque coup plus grave : le magicien, plus fragile, en souffre (64 % dans la
  version longue). Il suit ici une règle simple, à 20 de mana le Trait, 15 l'Écran, 5 rendus par tour.
  À renforcer ; l'Entrave n'est pas calculée.

**Battlers** [toi] : ceux du projet RMVXAce_Engine se divisent par 2 sans rien perdre (ils sont
agrandis deux fois) et n'ont que quatre tons. Affichage en 0,4 à 1,2 s, dans 48 × 42 points ; plus
grands, ils sont coupés en bas. Une partie des sprites vient de jeux existants, d'après les
crédits de ce projet : essais seulement, tant que l'origine de chacun n'est pas connue.

**À décider** : des blessures pour le héros ?

**Codé** : les règles dans `regles/combat.py`, les parties et les attaques de chaque ennemi dans
`contenu/monstres.json`, les armes et leur compétence dans `contenu/objets.json`.

- Écran [toi, 2026-12-26] : l'ennemi au centre, sans liste ni journal. Son nom en haut à gauche, son
  annonce contre le bord droit. `<` montre la partie visée ; dégâts, « paré », « trop lent »
  s'écrivent dessus ; ce que perd le héros, au-dessus de sa barre de vie.
- Bas de l'écran, partout : deux barres (vie, mana), huit raccourcis, la torche à droite. A et E sont
  les deux mains, R la torche ; T F W X V sont libres.
- Un portrait (Luna) n'a pas de corps : les repères sont au bord, en attendant un dessin en pied.
- Équilibrage [toi] : le loup n'a plus de gros coup (bond 40 → 25) ; celui de la goule (55) sort une
  fois sur dix. Épée seule, victoires en frappant le corps / la partie qui attaque / la tête : loup
  100 / 100 / 94 %, goule 99 / 69 / 75 %, gisant 70 / 63 / 19 %.
- Le gisant suit la ligne F du calcul ; ses bras s'appellent « Ecu » et « Lame », comme sur son
  dessin. Joué avec les vraies règles, le meilleur jeu gagne 94 % des combats (calcul : 95 %), en
  9,8 tours ; « toujours le corps » 69 %, « toujours intercepter » 61 %, « toujours la tête » 18 %.
- Luna : 97 % au meilleur jeu, 75 % en frappant toujours le corps.
- L'éclat de torche de l'ancienne version n'existe plus : à refaire comme sort ou objet, si utile.

### Le piège de ce système [moi]

Fear & Hunger a un défaut connu : une fois l'ordre idéal trouvé, on le répète. Mon premier
essai y tombait : « jambes, puis tête » gagnait contre tout le monde. Trois parades :

1. la tête ne tue plus, elle ouvre une occasion ;
2. **chaque ennemi a sa propre réponse** : la goule par la tête, le garde en armure par les
   jambes, le prêtre par la tête, car c'est elle qui lance les sorts
   (premiers réglages : les réponses restent trop proches, il faudra les écarter) ;
3. en flamme basse, **on ne voit plus leur état** : on juge à la description.

Peu d'ennemis différents, donc, mais chacun est une énigme à apprendre.

### Plusieurs ennemis

**Un seul attaque à la fois** [moi] ; les autres attendent au bord de la lumière. Sinon, trois
goules ensemble seraient injouables avec des combats aussi longs. Elles se présentent l'une
après l'autre, sans nouveau changement d'écran.

### Zones libres et scènes fixes [toi]

- **Zone libre** : bêtes partout, une ombre rare, qu'on peut presque toujours éviter.
  Pour se refaire, on **fouille et on cueille** plus qu'on ne se bat. Objectif : retrouver un
  équipement de base en dix minutes au plus.
- **Scène fixe** : un groupe connu, une mise en scène, un combat qu'on n'évite pas.

**Exemple : la vieille ferme, trois goules.**

```
  ##########################
  #......#.........GG......#    La porte claque derrière toi.
  #......+..........G......#    Les goules te sentent et FONCENT.
  #......#....##...........#
  @......#....##....~~~....#    ~ mare
  #......#..........~~~....#    ## charrette
  #......#.................#    + porte : on peut les y surprendre
  ##########################
```

| Héros à 40 PV, coup de 5 | Vie perdue, au mieux |
|---|---|
| trois goules intactes | 60 : perdu |
| trois goules, un éclat pour chacune (60 d'huile) | 36 : gagné de justesse |
| une surprise, une blessée, une intacte | 36 : gagné de justesse |

C'est long : une trentaine de tours, donc plus de deux minutes. À réserver aux scènes
marquantes ; sinon, une ou deux goules suffisent.

## 7. Le héros

### On devient ce qu'on fait [décidé]

Pas de niveau, pas de points à placer. **Chaque caractéristique monte quand on
s'en sert.** Final Fantasy II n'est qu'une image de l'idée, pas un modèle à copier.

| | Monte quand | Sur la carte | De face |
|---|---|---|---|
| **Force** | on frappe au corps à corps | pousser plus fort | dégâts |
| **Magie** | un sort touche un ennemi | portée, mana | puissance des sorts |
| **Vitalité** | on subit des dégâts, selon leur gravité | vie maximale | vie maximale |
| **Dextérité** | on lance, on tire, on vise tête, bras ou jambes | distance | dégâts sur les parties et à découvert |
| **Charisme** | on convainc, on ment | faire reculer une bête | parler, voir plus bas |

**L'esquive est mise de côté** [décidé] : elle supposait des actions simultanées. Il reste
cinq caractéristiques. **Le critique se provoque** : on frappe un torse à découvert.

### La leçon [toi]

Ton image de la langue devient la règle : un exercice trop facile n'apprend presque
rien. Chaque ennemi et chaque sort a une **difficulté**, et l'on compare :

- difficulté égale ou supérieure : leçon entière, une fois et demie au plus ;
- chaque niveau d'écart en dessous : **trois fois moins**.

**Les combats rares changent le compte.** Progresser par l'usage demande des gestes, et il y
en a moins. Quatre combats d'une dizaine de tours font environ 40 gestes utiles par
expédition. À 25 leçons par point, cela donne **un à deux points par expédition**, toutes
caractéristiques confondues : un bon rythme, à condition de ne pas ralentir davantage.

Il y a aussi une tension à surveiller : si seul le combat fait progresser, le joueur le
cherchera au lieu de le craindre. Il faut donc que contourner, parler et crocheter
**apprennent aussi**.

### Les abus à éviter [moi]

| Abus ou défaut | Parade |
|---|---|
| Se frapper soi-même | **impossible** [décidé] |
| Lancer un sort dans le vide | **impossible** [décidé], sauf les sorts prévus pour (révéler un passage) ; ils apprennent très peu |
| Se laisser mordre par un rat | la vitalité dépend des dégâts subis [décidé], **avec un seuil** [moi], voir dessous |
| Aller mourir en boucle au château pour gagner de la vie | un combat perdu n'apprend rien à la vitalité [moi] |
| Bien jouer rend fragile : jamais touché, donc peu de vie | l'équipement donne aussi de la vie ; à surveiller |
| Trop spécialisé, on est coincé | une caractéristique basse monte très vite en zone difficile |

**Pourquoi un seuil.** Un rat fait peu de dégâts, donc peu de progrès, mais on peut rester
des heures devant lui, et se soigner est gratuit près d'un brasero. À 40 PV, un rat qui
mord à 1 donnerait encore un tiers de barre de vie d'apprentissage par minute. Règle : **un coup
qui enlève moins d'un dixième de la vie maximale n'apprend rien.** Le rat donne alors zéro,
et le seuil monte tout seul avec le héros : à 60 PV, un coup de 4 n'apprend plus rien.

La dernière ligne est la meilleure surprise : un magicien qui veut essayer l'épée en
zone 3 rattrape l'essentiel en quelques minutes. **Changer de style ne demande pas de
recommencer.**

**Montrer les progrès.** Sans niveau, il n'y a plus de moment de fête. Le journal
l'annonce : « Votre bras s'affermit. FORCE 5. » Et mourir n'efface rien : un échec
contre un ennemi trop fort aura au moins appris quelque chose.

### Les archétypes : un outil pour nous [toi]

Le joueur ne les voit jamais et ne choisit rien. Ils nous servent à vérifier que
**chaque scène peut être passée par des styles opposés**.

| | Barbare | Équilibré | Magicien |
|---|---|---|---|
| Préfère | la vue de face | les deux | la carte |
| Vie / coup | 55 / 6 | 40 / 5 | 28 / 3 et sorts |
| Une goule, sans préparation | gagne, reste 37 | gagne, reste 20 | **perd** sans sort (− 64) |
| Une goule, avec un éclat | gagne, reste 45 | gagne, reste 28 | **perd** sans sort (− 56) |
| Trois goules, sans préparation | gagne, reste 1 | perd | perd |

(Meilleur jeu possible, sans sort ni potion.)

Le barbare passe en force, mais il y laisse presque tout : **personne ne passe
gratuitement.** Le magicien, lui, ne peut pas gagner à l'épée : ses sorts doivent viser
les parties du corps comme une arme (brûler le bras, geler les jambes). Il paie en mana.
C'est le prochain calcul à faire, avant de coder.

### L'équipement et le sac [toi]

Style classique, à la Diablo. La maquette montre que cela tient à l'écran :

- **sept emplacements** : tête, corps, jambes, deux mains, une bague, **lampe** ;
- **un sac de 9 cases** [décidé] ; neuf consommables semblables par case, une case par
  pièce ; sac plein, le coffre se referme et garde son contenu ;
- **deux totaux seulement, puissance et défense** [toi], et l'effet de l'échange : `5>6` ;
- une phrase pour l'objet choisi, à la place du journal ;
- les cinq caractéristiques sur une page à part, la fiche (**C**).

La lanterne est une pièce d'équipement [moi] : certaines éclairent plus loin,
d'autres consomment moins. Fouiller son sac est gratuit ; **changer d'équipement
coûte un tour**, et c'est impossible en plein combat.

**Peu d'objets, mais qui changent la façon de jouer** [moi]. « + 1 » à la place de
« + 2 » n'amuse personne, et comparer des nombres est pénible sur Minitel. Un
objet tient en une phrase : « repousse d'une case de plus », « voit une case plus
loin dans le noir ».

**Codé** : épée, hache, bouclier, cuir, capuche, bague, lanterne. En mourant, on garde ce
qu'on porte et on perd le sac [moi].

**La puissance est dangereuse** [moi, calculé] : un seul point de plus, et taper toujours au
torse suffit contre un gisant (reste 16 PV sur 40, au lieu de mourir). Les armes trouvées
auront donc un effet particulier plutôt qu'un gros nombre. **La force pose le même problème** en
montant d'un point : à régler avec le combat.

### Les objets [toi : le modèle de RPG Maker ; moi : l'adaptation. Codé, sauf Sort, Etat et les prix]

Modèle : [RPG Maker VX Ace, RGSS3](https://www.rubydoc.info/gems/rpg-maker-rgss3/1.02.0/RPG).
Tout descend d'une même fiche ; seules les branches utiles au jeu sont gardées.

```
Fiche                 BaseItem     clé, nom, phrase, traits
 ├─ Employable        UsableItem   occasion, cible, effets
 │   ├─ Objet         Item         prix, consommable, important
 │   └─ Sort          Skill        mana, difficulté
 ├─ Piece             EquipItem    emplacement, puissance, défense, prix
 ├─ Etat              State        durée                             (plus tard)
 └─ Modele            Actor/Enemy  existe déjà : gagne les traits
```

**Trait ou effet : la distinction qui compte.**

| | Effet | Trait |
|---|---|---|
| Quand | une fois, au moment où on l'emploie | tant qu'on le porte ou le subit |
| Sur | objets, sorts | pièces, états, personnages |
| Exemples | `soin 75`, `blesser 8`, `lumière` | `adresse 1`, `attaque 10`, `discrétion 2` |

Les deux s'écrivent pareil : un mot et un nombre. Les règles additionnent les traits de tout
ce qui agit sur un personnage : son modèle, ses pièces, ses états. Un ennemi peut donc avoir
les mêmes traits que le héros, sans code en plus.

| Fiche | Famille | Contenu |
|---|---|---|
| Potion | Objet | partout ; soi ; effet `soin 75` ; consommable |
| Fiole de feu | Objet | combat ; une partie du corps ; effet `blesser 8` ; consommable |
| Clé de la crypte | Objet | jamais ; important |
| Cor de brume | Objet | carte ; effet `leurre 5` ; important, mais **s'emploie** sans s'user |
| Trait de feu | Sort | partout ; une partie du corps ; effet `blesser 8` ; 4 de mana |
| Bague fine | Piece | bague ; trait `adresse 1` |
| Hache | Piece | main droite ; 8 à 12 ; compétence Fendre |
| Poison | Etat | 5 tours ; trait `perte 1` |

**L'objet important** (KeyItem) n'est pas une classe mais une marque, comme dans RPG Maker. Il
ne prend pas de case, ne se perd pas, ne se vend pas.

**Les sorts et les objets partagent « Employable ».** Les raccourcis acceptent donc les deux, sans
cas particulier.

**Ce qu'on ne reprend pas** : taux de réussite, vitesse, répétitions, points de technique (pas de
hasard dans les coups, chacun son tour) ; formule de dégâts écrite en texte ; armes et armures
en deux classes (l'emplacement suffit) ; numéros (un nom, `'potion'`, se relit mieux).

Règles d'écriture :
1. une pièce a ses nombres, plus **un seul trait** ; le format en permet plusieurs, pour les
   exceptions ;
2. la même pièce portée deux fois ne compte qu'une fois ;
3. aucune usure ni pièce tirée au hasard : le sac ne contient que des noms et des quantités ;
4. **ce qu'on tient** est un objet important, **ce qu'on sait** est une note du carnet.

**Poser** [toi] : `P` laisse au sol toute la case choisie, ou la pièce portée ; cela prend un tour.
Le tas (`$`) reste là, et marcher dessus le reprend. Seul le sac perdu en mourant disparaît,
si l'on meurt une seconde fois.

**Décrire** [toi] : `H` ouvre une fenêtre encadrée au centre (0,4 à 0,5 s).

**Agrandir le sac** [toi] : le trait `sac` existe (`sac 3`), mais aucun objet ne l'a encore. L'écran ne
montre que 9 cases : il faudra le revoir en même temps.

**Lanterne à huile** [accepté, plus tard] : le héros a toujours une lanterne, on en change par
l'emplacement, et la torche du sac devient une fiole d'huile. À faire avec la lumière réglable.

Dans le code : `contenu/fiches.py` définit les formats, `contenu/objets.json` les remplit,
`regles/effets.py` exécute les effets, et `Personnage.trait()` additionne les traits.

### L'état mental [toi, pas encore décidé]

Attention au doublon : si le mental baisse dans le noir et punit le joueur, la
lanterne le fait déjà. Je ne le garderais que s'il règle un problème qu'elle ne
règle pas. Il y en a un : **rester tout le temps en flamme basse** est trop
avantageux (section 4).

Le **sang-froid** baisserait en flamme basse, et remonterait en flamme vive, près
d'un brasero ou au village. On ne pourrait donc pas vivre dans le noir : il faudrait
alterner. À bout de nerfs, **le jeu se met à mentir** : une lettre sur la carte qui
n'est pas un monstre, un bruit qui n'existe pas, une annonce fausse de face. C'est
très bon marché sur Minitel. Pas de barre de plus : le **portrait** change de visage.

À n'ajouter qu'après avoir testé la lanterne seule.

### La mort [décidé]

Réveil au dernier village visité.

| Perdu | Gardé |
|---|---|
| l'or et tout le contenu du sac | équipement porté, caractéristiques, clés, raccourcis, braseros |

Ce qui est perdu reste là où l'on est tombé, à reprendre une fois. Une conséquence
intéressante : une belle arme trouvée mais pas encore portée est **en danger**
jusqu'au retour. « Je continue ou je rentre ? » pèse plus lourd quand le sac est
plein. Un **coffre au village** met le reste à l'abri. Les clés ne vont pas dans le
sac, pour ne jamais bloquer une partie.

## 8. Le monde

**Carte de l'utilisateur** (2026-12-26), qui remplace la précédente. Deux carrefours : la
**plaine** au sud, le **sentier** au nord.

```
                 CHATEAU
                    │
                 REMPART ◄══════╗
                    │           ║
   VILLE 2 ───── SENTIER ─── CAVERNE
   (abri)           │
                  FORET ◄═══════╗
                    │           ║
   FERME ──────── PLAINE ──── GROTTE ◄═╗
                  │    │               ║
          VILLAGE ┘    └ CIMETIERE     ║
          (abri) ▲          │          ║
                 ╚═══════ CRYPTE ══════╝

   ───  chemin ouvert      ═══  raccourci ; la flèche montre où il débouche
```

| Zone | Type | Difficulté [moi] | Déjà codée ? |
|---|---|---|---|
| Village | abri, éclairé par ses braseros | | oui |
| Plaine | libre, carrefour | 1 | oui, 66 × 24 cases, soit 2 × 2 écrans |
| Ferme | scène fixe, cul-de-sac | 2 | non |
| Forêt | libre | 2 | oui, reliée à la plaine et à la grotte |
| Cimetière | mixte | 2 à 3 | non |
| Grotte | mixte | 3 | oui, reliée à la plaine, à la forêt et à la crypte |
| Crypte | scènes fixes | 4 | oui (« catacombes »), sous l'église |
| Sentier | libre, second carrefour | 4 | non |
| Ville 2 | abri, derrière ses propres remparts | | non |
| Caverne | mixte | 5 | non |
| Rempart | scènes fixes | 5 | non |
| Château | scènes fixes | 6 | non |

Remarques [moi], à discuter :

- Grotte et forêt [toi] : une **interconnexion**, pas forcément un raccourci. La plaine est
  grande, avec peu de repères (assez pour ne pas se perdre) ; crypte et grotte sont petites et
  vite traversées. La grotte est dirigée : des couloirs et deux ou trois salles.
- Douze zones [toi] : c'est un vrai jeu, pas une démo de cinq minutes.
- Entre le village et la ville 2 : plaine, forêt, sentier. Aucun raccourci ne relie le nord au sud.
- L'ancienne idée du château au-dessus de l'église disparaît. La caverne pourrait la remplacer en
  descendant jusqu'à la crypte : une seule grande boucle, à ouvrir tard.
- La torche [toi, codé] s'use partout, dehors compris, sauf dans les zones de type village.

**Un monde d'un seul tenant** [toi, codé], comme Zelda sur Game Boy : toutes les zones sont posées sur une
même grille d'écrans de 40 × 14 cases, de forme libre, sur plusieurs niveaux. Au bord d'un écran, on passe
au suivant, sans rien de commun entre les deux. Plus d'image d'arrivée « pour le moment » ; le nom de la
zone reste en haut à gauche.
- Un escalier garde la même place, un niveau plus bas ou plus haut : les distances sont vraies partout.
- Une zone pas encore dessinée est fermée. Personne ne suit le héros d'une zone à l'autre.
- Village [toi, codé] : tout est connu d'avance, maisons et habitants compris, mais en gris foncé : seuls le
  héros et les braseros éclairent, comme ailleurs. La torche ne s'y use pas.
- La mer [toi, codé] se voit dès l'arrivée, elle aussi en gris foncé (`mer` dans `monde.json`).
- La disposition est à toi : elle doit faire de l'église à la grotte un vrai raccourci, ce qu'elle n'est
  pas encore (de l’autel à la grotte : 113 pas en surface, 215 par la crypte). Forêt, grotte et crypte ont gardé leur plan,
  relié par de longs couloirs en attendant d'être redessinées.

**La ferme** [toi, codée] : un écran. Un brasero éteint entre le puits et la plaine, un loup dans
le blé. L'habitante se transforme en goule ; elle laisse la clé de la grange, d'où sort un guérisseur
qui rejoint le village. On ne peut pas l'épargner [décidé].

Réglages de la goule [moi, à l'essai] : corps 125, tête, griffe et jambes 50. « Sourit » vient de la tête (40),
« tend les bras » de la griffe (30), « penche la tête » des jambes (55) : ce dernier geste est un piège. Avec l'épée
de départ, on gagne 75 % des combats en frappant toujours le corps, 88 % en lisant bien ses gestes. Portraits de la
fermière et de la goule provisoires ; le guérisseur n'a qu'une silhouette.

**Le village** [toi, codé] : deux écrans, 30 × 24 cases. Au nord, la place, les habitants et la sortie
vers la plaine ; au sud, l'église et son cimetière. Le passage vers la crypte est derrière l'autel.
L'image d'arrivée est de toi (64 × 42 points, allégée pour s'afficher en 2 s).

**La plaine** [toi ; détails de moi, codé]. Un chemin relie les cinq sorties ; les trois coffres sont
à l'écart. Un ruisseau n'a que deux ponts. Un brasero allumé se voit à 20 cases. Le blé se traverse
mais arrête le regard : il cache le héros comme les loups. Ses quatre braseros sont éteints
[toi] : le joueur les allume, une fois pour toutes, contre 20 pas de torche [à l'essai]. Le premier
est près de l'entrée, pour apprendre. Éteint, un brasero clignote [à l'essai]. Le chemin du cimetière est
barré tant que cette zone n'existe pas. Du village : ferme 18 pas, forêt 48, cimetière 64, grotte 68.

**L'église** [toi, codé] fait partie du village, sans image à elle. Son passage vers la crypte est
fermé au début et ne s'ouvre qu'en remontant de la crypte.

**Braseros du village** [toi, codé] : ils éclairent autour d'eux comme la torche, en plus large, sans griser le sol, et se voient de loin ; la
torche n'y brûle pas. Le même signe, `b`, servira aux braseros des autres zones.

### Les murs [toi]

Rien n'interdit d'aller au château dès la première heure. On comprend vite. Trois
règles pour que ce soit un défi et non une injustice [moi] :

1. **Le mur se voit avant de tuer** : une tombe, une rumeur, un message (« Vos
   mains tremblent. »).
2. **Il est près d'un abri ou d'une sortie** : l'essayer ne coûte pas vingt
   minutes.
3. **Il reste franchissable** en jouant très bien. Aucun coup raté d'office.

Il faut aussi de vraies portes fermées, mais peu : une clé est un mur que
l'habileté ne peut pas passer.

### Parler [toi, écran de moi]

L'écran suit le même principe que les autres : le journal et le héros ne bougent
pas, seule la scène change.

- **portrait à gauche**, 16 colonnes ; **texte à droite**, 22 colonnes ;
- la réplique en haut, **deux ou trois choix numérotés** en bas ;
- RETOUR quitte à tout moment.

Ouvrir prend 1,8 à 2 s, portrait compris ; **la réplique suivante, 0,2 à 0,3 s**
(maquettes). Le texte part en premier : on lit pendant que le visage apparaît.

**Les portraits.** Mayor3 donne le meilleur résultat : **32 points de large sur 42 de haut,
repris point pour point**, sans aucune réduction. Le regard et la moustache restent
nets, et l'écran s'ouvre en 1,7 s. Règles pour les prochains : dessiner à cette taille
exacte, contour noir, fond d'une couleur absente du personnage, 8 gris à l'arrivée.
Un point du Minitel est 1,25 fois plus large que haut : dessiner le visage un peu étroit.

Règles d'écriture : **cinq lignes de 22 caractères au plus par réplique**, et une
information utile à chaque visite. Une phrase entendue s'inscrit dans un **carnet**,
pour ne jamais perdre une piste.

Les échanges se rangent en trois sortes :

1. **Parler** : une rumeur, un conseil, un secret.
2. **Commercer** : l'écran du sac, avec l'étal du marchand à la place de
   l'équipement. Rien de nouveau à apprendre.
3. **Rendre service** : soigner, réparer, garder un objet. Un simple choix du
   dialogue.

### Tout habitant peut devenir un ennemi [toi]

Un habitant a **la même fiche que le héros** : vie, équipement, cinq caractéristiques. Une
seule structure pour le joueur, les habitants et les ennemis, donc un seul combat à écrire.

**Exception : les abris.** Au village et au hameau, on ne tire pas l'arme. Un habitant
rencontré ailleurs et venu s'y installer devient protégé à son tour.

**Son humeur** remplace la patience proposée en version 6 [moi] :

```
   CONFIANT  ──►  MÉFIANT  ──►  HOSTILE : le combat commence, il frappe le premier
```

Une mauvaise réponse ou un mensonge découvert la fait descendre d'un cran ; un cadeau ou un
argument du carnet la fait remonter. L'étape « méfiant » est importante : **on doit
sentir venir le combat**, jamais mourir pour avoir choisi la phrase 2.

**Mentir** [toi]. On compare les charismes, avec un petit hasard d'un point (− 1, 0 ou + 1) :

| Ton charisme, par rapport au sien | Réussite |
|---|---|
| supérieur | certaine |
| égal | 2 fois sur 3 |
| un point de moins | 1 fois sur 3 |
| deux points de moins ou pire | impossible |

C'est le **seul hasard** des échanges, et il ne joue qu'entre adversaires proches. Le journal
aide à juger : « Il vous écoute à peine. » Un mensonge ne se tente qu'une fois par sujet.

**Et réciproquement** [moi] : si son charisme dépasse le tien, il peut te mentir sans que rien
ne l'indique. Sinon, le journal le trahit : « Il évite votre regard. »

**Ce que cela coûte** [moi]. Un habitant mort l'est pour de bon : sa boutique, ses rumeurs et
sa fin d'histoire disparaissent. C'est fort, à deux conditions : **aucun ne doit bloquer la
partie** (sa clé tombe avec lui), et les habitants combattables restent peu nombreux, chacun
bien écrit. Se rendre doit aussi exister : bras et jambes brisés, il peut supplier.

Le charisme sert aussi en danger : intimider une bête sur la carte, ou parler de face à un
ennemi qui comprend. Il allège une scène fixe, sans la supprimer.

### Les habitants [toi]

On les trouve en explorant, et ils rejoignent le village. Chacun ouvre une
possibilité, et raconte un bout de l'histoire.

| Habitant | Où | Il apporte |
|---|---|---|
| La cirière | village, dès le début | huile, rumeurs |
| Le curé | village, dès le début | soin, l'histoire de l'église |
| La forgeronne | vieille ferme | de meilleures armes |
| Le fossoyeur | cimetière | fioles et leurres |
| L'alchimiste | grotte | sorts |
| Le passeur | hameau du lac | voyage entre grands braseros |

**Marchands du village** [toi, codé] : la marchande (potions, torches, lanterne, capuche) et
l'armurier (épée, hache, bouclier, cuir). Boutique avec portrait et liste ; gauche et droite passent
de l'achat à la vente, à moitié prix. Prix dans `contenu/objets.json`, provisoires [moi]. Une silhouette
remplace les portraits qui manquent. À venir, si utile : le curé [moi].

### Règles de construction

1. **Une promesse** : montrer tôt un lieu qu'on n'atteindra que plus tard.
2. **Une leçon** par zone : d'abord sans danger, puis avec, puis mêlée à une autre.
3. **Une boucle** : toute branche importante revient vers un lieu connu.
4. **Une scène fixe est un petit problème**, avec au moins deux solutions.
5. **Le terrain sert** : porte pour ralentir, obstacle pour tourner, eau pour
   pousser.
6. **Le vide est habité** : un bruit, une porte entrouverte, un brasero froid.

Les cartes actuelles ne suivent pas ces règles : elles servaient à tester la
vitesse, et seront redessinées.

## 9. Ce que le Minitel impose

| Contrainte | Conséquence |
|---|---|
| Un pas reste fluide jusqu'à 0,25 s, soit 120 octets | 3 ou 4 monstres mobiles à la fois (estimation, à mesurer) |
| Combat de face : 1,3 à 2 s à l'aller, 2,6 s au retour (maquettes) | combats rares et longs ; retour à ramener vers 1,5 s |
| Un tour de combat : environ 0,2 s (maquette) | on enchaîne les décisions sans attendre |
| 40 colonnes | un seul ennemi de face, dessiné en grand, et ses quatre parties |
| Redessiner l'ennemi pour le faire clignoter : énervant dès 0,66 s | on change un mot, pas l'image |
| Ouvrir le sac : environ 2 s ; changer d'objet : 0,13 s (maquette) | on l'ouvre au calme, on s'y déplace sans attendre |
| Une image prend 2,7 s | c'est un événement |
| 8 gris, 2 par case | une lettre en négatif par personnage, une par espèce |

## 10. La première version : village, forêt, ferme

Neuf zones, c'est beaucoup : chacune demande un plan, une image, des ennemis et
des habitants. Je propose d'en finir **trois** d'abord, parce qu'elles contiennent
déjà tout le jeu : préparation, zone libre, scène fixe, mort, retour, et une
habitante à ramener.

| Étape | La question à laquelle elle répond |
|---|---|
| 1. **Un seul combat de face**, une goule, puis un garde en armure | dix tours sont-ils prenants ? A-t-on envie de recommencer ? |
| 2. La ferme, trois goules, l'approche sur la carte, un barbare et un magicien | l'avantage pris sur la carte se sent-il ? Joue-t-on autrement ? |
| 3. La forêt, les bêtes, la lanterne et un brasero | règle-t-on vraiment sa flamme ? |
| 4. Le village, le sac, la mort, la forgeronne | a-t-on envie de repartir ? |

Si une réponse est non, on corrige ce document avant de continuer.

**Laissé pour plus tard** : les six autres zones, les étages aléatoires, les
dialogues à embranchements.

## 11. Où on en est

**Codé** (réglages du combat : `regles/combat.py` et les fiches de `contenu/`) :

- le **personnage commun** au héros, aux habitants et aux ennemis : cinq caractéristiques,
  vie, parties du corps, humeur, leçons ;
- les **déplacements** : poste, va-et-vient, regard, poursuite, surprise ; personne ne
  change de zone derrière le héros ;
- la **vue de face** : un écran pour le dialogue et la boutique, un autre pour le combat ;
- les choix avec offre, mensonge et argument du carnet ;
- la mort, le sac laissé sur place, le réveil au dernier abri ;
- les **quatre coins** (vie, mana, torche, objets), à la même place sur tous les écrans [toi] ;
- les choix **au curseur** (haut, bas, ENVOI), le portrait avant le texte [toi] ;
- un tour de combat **en deux temps** [toi] : le héros agit, le résultat s'écrit sur l'ennemi, une
  pause de 0,8 s, puis l'ennemi agit ;
- **huit raccourcis** [décidé] : les deux mains (A, E), la torche (R) et cinq
  libres (T F W X V), placés depuis l'inventaire ;
- par le menu `M` : équipement et sac ; caractéristiques et carnet ; journal, tout ce qui s'est passé et dit, page par page.

**Textes** [toi, codé] : tous dans `contenu/langues/fr.ini`. Une traduction est un second fichier,
choisi par `DONJON_LANGUE=en` ; ce qui n'y est pas s'affiche en français.

**Pas encore codé** : lanterne à trois réglages et braseros,
sorts, actions sur la carte (pousser, trait, bond, leurre), états, vente au village,
progression du charisme par les arguments, la ferme.

**Décidé** : lumière réglable, zones libres et scènes fixes, mort, monde ouvert
autour de la forêt, inventaire et équipement classiques, progression par l'usage,
archétypes réservés à la conception, retrait de « couvrir la torche », **combats rares et
stratégiques de face, carte comme simple avantage, chacun son tour, habitants combattables
hors des abris, mensonge selon le charisme, vitalité selon les dégâts subis**.

**Mis de côté** : le bruit de l'équipement, l'esquive.

| À décider | Ma proposition |
|---|---|
| Les bêtes : un geste sur la carte, jamais un combat ? | non, pour le moment : un combat comme les autres |
| Un habitant tué l'est pour toujours ? | oui, sans jamais bloquer la partie |
| L'état mental ? | plus une caractéristique : seulement un effet du noir, après l'essai de la lanterne |
| Un seuil d'un dixième pour la vitalité ? | oui |
| Objets : beaucoup au hasard, ou peu et choisis ? | peu, choisis |
| La Chasse, lanterne vide ? | oui, à essayer |

**Ouvrir une porte** [toi, codé] : chaque porte `k` demande un objet, qu'il suffit d'avoir sur soi. Il n'est
pas repris : une clé peut ouvrir plusieurs portes. Plus tard, un objet à poser sur un piédestal suivra le même principe.

**Le nom d'une partie** [toi, codé] s'écrit librement dans l'éditeur, en 11 caractères ; le journal dit « Aile brisée. »

**Ce que laisse un monstre** [toi, codé] : jusqu'à trois objets, chacun avec sa chance.

### Écran de déplacement et menu [toi, codé]

- Carte sur tout l'écran (40 × 24). En haut : vie, nom du lieu et or, mana. En bas : torche coupée par le bord (`R` et
  les torches de rechange), et quatre raccourcis, `T Potion`, `F Ether`, `E Agir`, `M Menu`. Un objet épuisé est grisé.
- Le message s'affiche entre les deux coins du bas et disparaît au pas suivant ; le journal garde tout.
- La vue ne suit pas le héros : elle saute quand il approche du haut ou du bas. Une zone d'un seul écran ne saute
  jamais, une zone de trois écrans de haut a trois vues. Les coins ne cachent jamais le héros.
- La carte arrive en partant du héros, et une touche n'attend pas la fin.
- `E` parle, ouvre un coffre ou une porte, allume un brasero : devant le héros, sinon à côté. Marcher dessus marche
  toujours [moi].
- `M` ouvre un menu par-dessus l'écran, aussi en combat et en dialogue : inventaire, caractéristiques, journal, aide,
  quitter. Il remplace les touches `I`, `C` et `J`.
- L'éther rend 50 points de mana. Il n'est encore dans aucun coffre ni chez aucun marchand, et rien ne dépense la mana.
- La lumière est ronde à l'écran : une case est plus haute que large.
- **Combat** : le monstre est dans un cadre posé sur la carte, qui reste autour. Vie, mana, torche, `T` et `F` ne
  bougent pas. En haut, son nom et ce qu'il annonce sur deux lignes ; `-25` sous la vie. `E` et `A` portent le nom du
  geste de chaque main ; une main pas prête est grisée, avec les tours à attendre. `P Parler` et `RETOUR Fuir` sont sur
  le bord du cadre, et les objets des touches `W`, `X` et `V` en icônes au milieu du bas. Un autre message les
  remplace jusqu'à la touche suivante.
- **Dialogue et boutique** : les mêmes coins, sans cadre, sur fond noir.
- **Inventaire** [toi, codé] : une fenêtre posée du côté où le héros n'est pas, entre les mêmes coins. Elle montre le sac
  ou ce qu'on porte ; continuer à gauche ou à droite passe de l'un à l'autre. `E` porte, retire ou utilise, `P` pose, à
  la place d'Agir et Menu. Entre les coins du bas, l'objet choisi ; `H` montre toute sa description.
- **Caractéristiques, journal, aide** : pages entières entre les mêmes coins. L'ancien bas d'écran, avec ses barres
  verticales et ses huit raccourcis, n'existe plus.
- `W`, `X` et `V` marchent aussi sur la carte, sans y être affichées. Elles attendent des sorts et des objets pour se
  renforcer ou fuir [toi, à imaginer].
- **De côté** : une carte du monde en blocs (un écran = 6 × 2 cases, `@` clignotant). Ou aucune carte, et le joueur
  apprend les lieux, comme dans Dark Souls.

## L'éditeur [toi, codé]

`python main.py --editeur` ouvre dans le navigateur quatre onglets : images, cartes, monstres, objets. L'idée : un
RPG Maker plus simple, adapté au Minitel. Il écrit les fichiers de `contenu/`, qui restent modifiables à la main.

L'onglet Cartes montre le monde entier [toi] : on y déplace une ou plusieurs zones, on leur ajoute ou retire
des écrans, on dessine de l'une à l'autre, et un escalier pose ses deux bouts. On y crée et supprime des
zones, avec leur nom, leurs murs et si c'est un village, et on ouvre des niveaux, de Sous-sol 3 à Étage 3 [toi].

L'onglet Objets crée et règle potions, clés, armes et armures [toi] : textes, prix, effet ou trait, dégâts,
défense, compétence, et où on les trouve. L'éditeur prévient si l'objet d'une porte est introuvable.

Pas encore : personnages et dialogues, événements, ce que vendent les marchands. Les événements
viendront quand le cimetière et la grotte auront montré lesquels reviennent ; « laisser un objet » est déjà
un réglage de chaque monstre [toi].

La force et la dextérité d'un monstre ne servent à rien dans les règles actuelles : l'éditeur ne les montre pas.

**Tests** [codé] : ils jouent sur un contenu figé, `minitel/test/contenu/`, que l'éditeur ne touche pas. Changer une carte
ou un monstre ne les fait donc plus échouer. `minitel.test.testcontenu` contrôle le vrai contenu : objets connus, textes
qui tiennent à l'écran, dessins aux bonnes tailles.
