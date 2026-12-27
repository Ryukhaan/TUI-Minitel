# Donjon : le déroulé

Ce que fait le joueur, dans l'ordre. Le monde et les personnages sont dans [HISTOIRE.md](HISTOIRE.md).

**[toi]** : ton idée. **[moi]** : ma proposition, à valider. **[ouvert]** : à décider.

## Vue d'ensemble

| Quête | Objectif | Où | Ce qu'on gagne |
|---|---|---|---|
| **1. La fermière** [toi] | voir ce qu'elle devient | plaine, ferme | Anya, les marchands |
| **2. La route du nord** [toi] | trouver Luna, puis atteindre le refuge | forêt, sentier, refuge | Luna, l'histoire des trois flammes |
| **3. Rallumer les flammes** [toi] | les trois, dans l'ordre qu'on veut | les jardins, la tour astrologique, le donjon | la salle du trône |
| **4. Le duc** | arriver jusqu'à lui | la salle du trône | une des quatre fins |

**Le monde n'est pas une ligne** [toi]. Les quêtes disent où aller, elles n'enferment pas :

- on peut explorer la grotte et la **crypte** dès le début, au risque d'y mourir ;
- on peut rallumer une flamme avant même de connaître leur histoire : elle comptera quand la quête arrivera [moi] ;
- ce sont les combats, rares et difficiles, qui disent « reviens plus tard », et non l'histoire ;
- on peut entrer au château très tôt, par les marais ; seule la salle du trône reste fermée tant que les trois flammes sont
  éteintes [moi].

**Une quête s'affiche quand on a parlé à la bonne personne** [toi], jamais avant.

| Quête | S'affiche après avoir parlé à |
|---|---|
| 1. La fermière | Aldric, à l'arrivée [toi] |
| 2. La route du nord | Aldric, une fois Anya à Salm : monter vers le château et questionner Luna [toi] |
| 3. Rallumer les flammes | les rebelles, au refuge [moi] |
| 4. Le duc | Anya, une fois les trois flammes rallumées [moi] |

## Ouverture

Un écran, volontairement vague [toi] :

> Bienvenue dans le monde d'Hinode.
> Votre navire a sombré sur les côtes du duché de Yozora...

**Le but du joueur** [toi] : savoir où il est, et se faire accueillir par les gens de Salm. Personne ne
parle encore des trois flammes.

## 1. La plage, puis Salm

1. Le héros se réveille sur la plage, dans l'épave de son navire [toi]. Des feux le guident vers Salm [toi] ; une
   grotte marine s'ouvre dans la falaise, trop dangereuse pour l'instant [moi].
2. À Salm, les volets se ferment. Seul **Aldric** veut bien répondre [toi].
3. Il dit où l'on est, puis demande un service : aller voir la fermière, qu'on ne voit plus depuis la
   disparition de son mari [toi]. **→ Quête 1**

**Aldric nous équipe** [toi] : 2 potions, 1 éther et 1 torche. Les marchands restent fermés jusqu'à la fin de la
quête 1, puisque seul Aldric nous parle [moi]. Le naufragé, lui, arrive sans rien d'autre que sa torche allumée [moi].

L'éther ne servira à rien tant que les sorts n'existent pas : rien ne dépense encore de mana.

## 2. Quête 1 : la fermière

| | |
|---|---|
| **Donnée par** | Aldric |
| **Dans l'onglet** | « Allez voir la fermière, à l'ouest de la plaine. » |
| **Finie quand** | Anya est à Salm |

1. À la ferme, la fermière se transforme en goule. On la tue [toi].
2. Elle laisse la clé de la grange ; **Anya** y est enfermée [toi].
3. On lui propose de rejoindre Salm [toi].
4. À Salm, Anya raconte pourquoi elle est descendue du château : elle n'y a pas vu le mari, lui qui venait si
   souvent. Elle ne sait pas s'il y est arrivé [toi].
5. Aldric apprend la nouvelle. Les gens de Salm acceptent enfin de nous parler [moi]. **→ Quête 2**

## 3. Quête 2 : la route du nord

| | |
|---|---|
| **Donnée par** | Aldric : Luna voit passer tous ceux qui montent au château [toi] |
| **Dans l'onglet** | « Trouvez Luna, dans la forêt. » puis « Suivez le sentier jusqu'au refuge. » |
| **Finie quand** | on a parlé au refuge |

1. On traverse la plaine jusqu'à la forêt. Luna arrête le héros et réclame son péage, comme aujourd'hui.
2. Elle a vu passer le mari, avec d'autres [moi]. Depuis, plus personne n'est descendu du château [toi].
3. Elle veut savoir ce qui s'y trame, et **nous accompagne jusqu'au château** [toi].
4. Par le sentier, on atteint le **refuge**. Quelques rebelles y vivent encore, et racontent les
   **trois flammes** [toi]. Sibylle, elle, déconseille de les rallumer [moi].
5. Le château est là, sa grande porte fermée. Dans la salle du trône, le noir étouffe toute torche : il faut d'abord
   rallumer les trois flammes [moi]. **→ Quête 3**

Deux choses à régler avant de coder :

- **Peut-on encore tuer Luna ?** Aujourd'hui oui. Je propose que non : battue, elle se rend, et l'histoire continue [moi].
- **Que fait-elle avec nous ?** Je propose qu'elle marche derrière le héros sur la carte, et qu'elle arrête un seul coup
  par combat [moi]. À essayer sur maquette, pour le temps d'affichage.

## 4. Quête 3 : rallumer les flammes

| | |
|---|---|
| **Donnée par** | les rebelles, au refuge |
| **Dans l'onglet** | « Rallumez les trois flammes. » avec le compte, de 0/3 à 3/3 |
| **Finie quand** | les trois brûlent |

Le château est un grand lieu en plusieurs zones et plusieurs étages [toi] : voir [LIEUX.md](LIEUX.md). Deux flammes y sont, la
troisième est au sommet du donjon, juste derrière [toi]. Chacune a son **gardien** [moi].

| | Les jardins | La tour astrologique | Le donjon |
|---|---|---|---|
| **Le gardien** | **Bertin**, devenu goule | l'astrologue, devenu goule | le capitaine du duc |
| **Ce qu'on apprend** | les rebelles sont venus par les marais, et ont essayé avant nous | quand les jours ont commencé à raccourcir | par où l'on descendait autrefois les morts |
| **Ensuite** | l'annoncer à Anya | l'escalier vers la caverne s'ouvre | la descente vers les profondeurs |

Ce que change une flamme rallumée, et qui se voit : les zones autour sont éclairées, les goules n'y reviennent plus, et l'on peut
voyager d'une flamme rallumée à l'autre.

**Pour entrer au château** : la porte des servantes, dont Anya donne la clé ; les marais, par les jardins ; les profondeurs,
par le donjon, bien plus dangereuses.

**La crypte de Salm** [toi] reste le grand donjon d'exploration. Elle descend au temple oublié, qui raconte l'origine de la nuit,
puis au lac noir et aux profondeurs.

## 5. Quête 4 : le duc

| | |
|---|---|
| **Donnée par** | Anya, une fois les trois flammes rallumées |
| **Dans l'onglet** | « Trouvez le duc Lothaire. » |
| **Finie quand** | le jeu se termine |

1. La salle du trône s'ouvre. **Luna** nous accompagne jusque-là [toi].
2. Le duc garde la porte de sa fille. Il raconte la promesse qu'on lui a faite.
3. Qui a visité les **appartements de la duchesse** sait déjà pourquoi il n'a pas pu dire non [moi].

## Les quatre fins [toi ; indices et détails de moi]

Aucun menu ne les propose : elles dépendent de ce qu'on a compris en explorant.

| Fin | Ce qu'on fait | Ce qu'il faut avoir trouvé |
|---|---|---|
| **1. Le départ** | tuer le duc, et reprendre la mer | rien de plus que les trois flammes |
| **2. L'attente** | libérer Sibylle et sa fille, vaincre Mendax | les indices sur Sibylle, la Traversée, le nom de l'enfant |
| **3. Le jour** | ramener la lumière | en plus, ramener Gildas au temple et rallumer le phare |
| **4. Le nouveau dieu** | gagner la faveur de trois divinités, puis prendre la place de Lucen | un autre chemin, plus dur : voir plus bas |

### 1. Le départ : on ne peut pas partir

Le duc est mort, les trois flammes brûlent, un navire nous emmène. Tout ressemble à une fin heureuse. Puis :

> Au large, les trois flammes s'éteignent, l'une après l'autre.
> Une petite lanterne semble encore allumée.
> Vous vous réveillez sur la plage.

**Ce que le joueur comprend** : quelqu'un d'autre éteint les flammes, et la mer ne nous laisse pas partir.

### 2. L'attente : le jour ne vient pas

**Comment on y accède** [toi pour le Passeur et le rituel, le reste de moi]. Trois choses, trouvées dans l'ordre qu'on veut :

1. **Le doute** : assez de détails sur Sibylle pour pouvoir lui parler de sa fille. Sans cela, le choix n'apparaît pas.
2. **La Traversée** : **Gildas**, le dernier Passeur, nous l'enseigne, une fois retrouvé et convaincu. Il faut une lanterne, de l'eau, et
   **dire le nom du mort**.
3. **Le nom de l'enfant** : elle ne le dit jamais, et Sibylle évite la question. Il est dans le registre du lazaret.

Au bord de l'eau, on dit le nom. Mendax ne peut pas le répéter : il est découvert, et on le combat. Puis la lanterne part. Sibylle
meurt en même temps que sa flamme [toi].

**Ce qui montre qu'il manque quelque chose** : tout Salm descend sur la plage pour voir le soleil se lever.

> On attend. La mer reste noire.
> Luna demande : « Et les lanternes du temple, qui va les poser ? »

La scène sera reprise quand l'accès sera fixé [ouvert].

### 3. Le jour

**Comment on y accède** : ramener Gildas au temple, rouvrir l'ancienne porte d'eau du temple oublié, rallumer le phare. Le détail est dans
[LIEUX.md](LIEUX.md).

On rend à la mer toutes les lanternes gardées. Maréa les laisse passer, elles arrivent jusqu'à Lucen, et le soleil se lève
sur Hinode.

Il fait jour : on n'a plus besoin de torche. Le héros **pose la sienne sur l'eau**, puis s'en va par la mer.

**Le doute reste entier** [toi]. Est-ce un vivant qui rentre chez lui, ou une âme qui rejoint Lucen ? Le même geste convient aux
deux : un vivant se débarrasse d'une torche inutile, un mort fait sa Traversée. Aucun texte ne tranche.

### 4. Le nouveau dieu [toi ; à écrire plus tard]

Ce n'est pas un choix de dernière minute, mais **un chemin à part**, long et coûteux : gagner la faveur de Maréa, de Febris et de
Mendax, puis tuer le duc, Mendax et Lucen, et prendre sa place.

L'idée en réserve [moi] : chaque faveur donne un vrai pouvoir, contre un acte qu'on ne peut pas reprendre, et qui nous laisse un peu
plus seul. Maréa veut une âme rien que pour elle, Febris que la fièvre revienne à Salm, Mendax qu'on mente pour lui. À la fin :

> Un inconnu se réveille sur une plage.
> « Bienvenue dans le monde d'Hinode. »

### Après une fin

Après les fins 1 et 2, « Continuer » reprend juste avant le château [moi]. Le joueur sait qu'il lui manque quelque chose, et il
peut retourner chercher sans tout recommencer. Le carnet garde ce que la fin lui a appris.

## Les petites quêtes [moi]

Quatre suffisent. Aucune n'est obligatoire.

| Quête | Donnée par | Objectif | Ce qu'on gagne |
|---|---|---|---|
| **Sous l'église** | la marchande | on frappe la nuit : savoir quoi | une piste vers la crypte, un meilleur prix |
| **La lame du maître** | l'armurier | rapporter une épée perdue dans la crypte | cette épée |
| **L'autre naufragé** [toi] | Yvon, dans la grotte marine | l'aider à rejoindre Salm | pourquoi le navire a sombré |
| **La tombe d'Odile** | Anya | rapporter l'alliance de Bertin | une bague |

## Quand on meurt

On se réveille sur la **plage**, et non plus au dernier village [toi]. Plus tard, il faudra d'autres endroits où revivre,
et de quoi se **téléporter** [toi].

- **Revivre** : toujours au bord de l'eau, là où l'on s'échoue [moi]. La plage, la rive du lac noir, puis une rive
  près du refuge.
- **Se téléporter** : entre les flammes rallumées [moi].

J'avais d'abord proposé de revivre auprès des flammes, mais c'est contraire à ta règle : à la lumière, on meurt pour de bon.

## L'onglet « Quêtes »

Une fenêtre sur la carte, comme l'inventaire [toi]. La liste montre les quêtes en cours, puis les finies en gris ; en
bas, ce qu'il faut faire. Choisir une quête affiche son **résumé** dans la même fenêtre [toi] ; RETOUR ramène à la liste.

Ce qu'il faut construire, et dans quel ordre, est dans [PLANNING.md](PLANNING.md).
