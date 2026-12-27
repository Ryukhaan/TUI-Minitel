// Le monde : la place des zones, leurs plans, leurs coffres et leurs habitants.
import { afficher as rafraichir, apres, avis, brouillon, donnees, el, liste, modifier, nouveau } from './app.js';

const L = 40, H = 14;                                   // un écran, en cases
const VERROUS = { '^': 'le haut', v: 'le bas', '<': 'la gauche', '>': 'la droite' };
const COULEURS = { '#': '#6b7280', '%': '#8b93a1', '+': '#c08a3e', k: '#c4410c', ':': '#b59b6a', '"': '#d9b93b',
  '~': '#3b82f6', '=': '#8a6d3b', C: '#f2c94c', b: '#fff1b8', B: '#ff8a3d', P: '#c2387f', H: '#f0b6d5', '@': '#fff',
  '^': '#7c4fc4', v: '#7c4fc4', '<': '#7c4fc4', '>': '#7c4fc4', d: '#0d9488', m: '#5eead4' };
const SOLS = ['#1f2430', '#2c3852', '#43304d', '#2e4640'];
const ARBRE = '#2f5d3a', BLANCS = 'kdP^v<>', MUETS = '#%+:"~=.';
const ESCALIERS = { d: -1, m: 1 };
const ZOOMS = [['0', 'Tout voir'], ['5', 'Petit'], ['10', 'Moyen'], ['18', 'Grand'], ['26', 'Très grand']];
const FLECHES = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
const demander = apres(250);

let outil = 'zones', niveau = 0, zoom = '0', calque = 'dessous';
let choisies = new Set(), selection = null, fautives = [], glisse = null;
let vide = null;                                        // place libre où créer une zone, [c, r]
const ajoutes = new Set();                              // niveaux ouverts, même sans zone
let toile, cadre, K, bords;                             // bords : écrans montrés, [c0, r0, c1, r1]

export const premier = () => 'monde';

// ---- Le brouillon : chaque écran du monde, rangé par sa place.
// Un écran a sa zone, ses cases, ce que contiennent ses coffres et ses habitants, et ce que demandent ses portes.
// Une zone a son nom, ses murs (arbres ou non), et si c'est un village.

const cle = (c, r, n) => `${c},${r},${n}`;
const place = texte => texte.split(',').map(Number);
const fiche = nom => monde().zones[nom];
const habitant = qui => donnees.habitants.find(h => h.cle === qui);
const nomNiveau = n => n === 0 ? 'Surface' : n > 0 ? `Étage ${n}` : `Sous-sol ${-n}`;

function ouvrir() {
  const m = { ecrans: {}, zones: {} };
  for (const z of donnees.monde.zones) {
    const coffres = [...z.coffres], gens = [...z.personnages], cles = [...z.cles], [c0, r0, n] = z.place;
    m.zones[z.nom] = { titre: z.titre, arbres: z.arbres, village: z.village, lieux: z.lieux };
    z.plan.forEach((rangee, y) => [...rangee].forEach((signe, x) => {
      if (signe === ' ') return;
      const ici = cle(c0 + Math.floor(x / L), r0 + Math.floor(y / H), n);
      const e = m.ecrans[ici] ??= { zone: z.nom, cases: Array.from({ length: H }, () => []), contenu: {} };
      e.cases[y % H][x % L] = signe;
      if (signe === 'C') e.contenu[`${x % L},${y % H}`] = coffres.shift();
      if (signe === 'P') e.contenu[`${x % L},${y % H}`] = gens.shift();
      if (signe === 'k') e.contenu[`${x % L},${y % H}`] = cles.shift();
    }));
  }
  return m;
}

const ecransDe = (m, zones) => Object.keys(m.ecrans).filter(ici => zones.has(m.ecrans[ici].zone));

function fermer(m) {
  return Object.entries(m.zones).map(([nom, { titre, arbres, village }]) => {
    const places = ecransDe(m, new Set([nom])).map(place), coffres = [], personnages = [], cles = [];
    const [cs, rs] = [places.map(p => p[0]), places.map(p => p[1])], n = places[0][2];
    const [c0, r0] = [Math.min(...cs), Math.min(...rs)];
    const plan = Array.from({ length: (Math.max(...rs) - r0 + 1) * H }, (_, y) =>
      Array.from({ length: (Math.max(...cs) - c0 + 1) * L }, (_, x) => {
        const e = m.ecrans[cle(c0 + Math.floor(x / L), r0 + Math.floor(y / H), n)];
        if (e?.zone !== nom) return ' ';
        const signe = e.cases[y % H][x % L];
        if (signe === 'C') coffres.push(e.contenu[`${x % L},${y % H}`]);
        if (signe === 'P') personnages.push(e.contenu[`${x % L},${y % H}`]);
        if (signe === 'k') cles.push(e.contenu[`${x % L},${y % H}`]);
        return signe;
      }).join(''));
    return { nom, titre, arbres, village, place: [c0, r0, n], plan, coffres, personnages, cles };
  });
}

const monde = () => brouillon() ?? (monde.original?.de === donnees.monde ? monde.original.m
  : (monde.original = { de: donnees.monde, m: ouvrir() }).m);

export function demande(nom, valeur) {
  return ['carte', { zones: fermer(valeur), version: donnees.monde.version }];
}

// L'écran où se trouve cette case du monde, et sa place dedans
function trouver(m, [x, y, n]) {
  const [c, r] = [Math.floor(x / L), Math.floor(y / H)];
  const e = m.ecrans[cle(c, r, n)];
  return e && { e, x: x - c * L, y: y - r * H, signe: e.cases[y - r * H][x - c * L] };
}

// Du plus haut au plus bas, sans trou
function niveaux(m) {
  const tous = [0, niveau, ...ajoutes, ...Object.keys(m.ecrans).map(ici => place(ici)[2])];
  const haut = Math.max(...tous);
  return Array.from({ length: haut - Math.min(...tous) + 1 }, (_, i) => haut - i);
}

const niveauDe = (m, nom) => place(ecransDe(m, new Set([nom]))[0])[2];

// ---- Dessin

function couleur(signe, nom) {
  const z = fiche(nom), lieu = z ? Object.keys(z.lieux).indexOf(signe) : -1;
  if (lieu >= 0) return SOLS[lieu % SOLS.length];
  if (signe === '#' && z?.arbres) return ARBRE;
  return COULEURS[signe] ?? '#fff';
}

function mesurer(m) {
  const places = Object.keys(m.ecrans).map(place), [cs, rs] = [places.map(p => p[0]), places.map(p => p[1])];
  bords = [Math.min(...cs) - 1, Math.min(...rs) - 1, Math.max(...cs) + 2, Math.max(...rs) + 2];
  const large = Math.max(320, innerWidth - (innerWidth > 900 ? 570 : 40)), haut = Math.max(320, innerHeight - 190);
  K = Number(zoom) || Math.min(large / ((bords[2] - bords[0]) * L), haut / ((bords[3] - bords[1]) * H));
}

const X = x => Math.round((x - bords[0] * L) * K), Y = y => Math.round((y - bords[1] * H) * K);

function dessiner() {
  const m = monde(), p = toile.getContext('2d'), [l, h] = [X(bords[2] * L), Y(bords[3] * H)];
  if (toile.width !== l || toile.height !== h) Object.assign(toile, { width: l, height: h });
  p.fillStyle = '#11141b';
  p.fillRect(0, 0, l, h);
  p.textAlign = 'center';
  p.textBaseline = 'middle';
  const ecrans = Object.entries(m.ecrans).map(([ici, e]) => [place(ici), e]);
  const visibles = ecrans.filter(([[, , n]]) => n === niveau);
  const pris = new Set(visibles.filter(([, e]) => !choisies.has(e.zone)).map(([[c, r]]) => `${c},${r}`));
  for (const [[c, r], e] of visibles) if (!glisse || !choisies.has(e.zone)) ecran(p, c, r, e);
  if (glisse) for (const [[c, r], e] of visibles) if (choisies.has(e.zone)) {
    const [i, j] = [c + glisse.pas[0], r + glisse.pas[1]];
    ecran(p, i, j, e);
    if (pris.has(`${i},${j}`)) { p.fillStyle = '#ff3b1f88'; p.fillRect(X(i * L), Y(j * H), L * K, H * K); }
  }
  if (vide && outil === 'zones') cadreVide(p, ...vide);
  if (calque) for (const [[c, r, n], e] of ecrans) if (n === autreNiveau()) transparence(p, c, r, e);
  for (const [[c, r], e] of visibles) contour(p, c, r, e, m);
  if (outil === 'zones' && !glisse) poignees(p, m);
  p.lineWidth = 3;
  for (const [cases, teinte] of [[fautives, '#ff3b1f'], [selection ? [selection] : [], '#fff']]) {
    p.strokeStyle = teinte;
    for (const [x, y, n] of cases) if (n === niveau) p.strokeRect(X(x) - 1, Y(y) - 1, Math.max(K, 4) + 2, Math.max(K, 4) + 2);
  }
  noms(p, visibles);
}

function ecran(p, c, r, e) {
  const [x0, y0] = [c * L, r * H], joint = K >= 10 ? 1 : 0;
  p.font = `700 ${Math.round(K * .75)}px system-ui`;
  e.cases.forEach((rangee, y) => rangee.forEach((signe, x) => {
    const [gauche, haut] = [X(x0 + x), Y(y0 + y)];
    p.fillStyle = couleur(signe, e.zone);
    p.fillRect(gauche, haut, X(x0 + x + 1) - gauche - joint, Y(y0 + y + 1) - haut - joint);
    if (K < 8 || MUETS.includes(signe) || signe in fiche(e.zone).lieux) return;
    p.fillStyle = BLANCS.includes(signe) ? '#fff' : '#111';
    const texte = signe === 'P' ? habitant(e.contenu[`${x},${y}`])?.lettre ?? '?' : { d: '▼', m: '▲' }[signe] ?? signe;
    p.fillText(texte, gauche + K / 2, haut + K * .55);
  }));
}

// Les autres niveaux ne laissent voir que là où l'on marche
const autreNiveau = () => calque === 'dessus' ? niveau + 1 : niveau - 1;

function cadreVide(p, c, r) {
  p.strokeStyle = '#ffb020';
  p.lineWidth = 3;
  p.setLineDash([6, 4]);
  p.strokeRect(X(c * L) + 2, Y(r * H) + 2, L * K - 4, H * K - 4);
  p.setLineDash([]);
}

function transparence(p, c, r, e) {
  p.fillStyle = '#c58bff66';
  e.cases.forEach((rangee, y) => rangee.forEach((signe, x) => {
    if ('#%~'.includes(signe)) return;
    const [gauche, haut] = [X(c * L + x), Y(r * H + y)];
    p.fillRect(gauche, haut, X(c * L + x + 1) - gauche, Y(r * H + y + 1) - haut);
  }));
}

// Un trait fin entre deux écrans, épais autour d'une zone
function contour(p, c, r, e, m) {
  if (glisse && choisies.has(e.zone)) { c += glisse.pas[0]; r += glisse.pas[1]; }
  const [x0, y0, x1, y1] = [X(c * L), Y(r * H), X((c + 1) * L), Y((r + 1) * H)];
  const [i, j] = glisse && choisies.has(e.zone) ? glisse.pas : [0, 0], choisie = outil === 'zones' && choisies.has(e.zone);
  for (const [dc, dr, ...trait] of [[-1, 0, x0, y0, x0, y1], [1, 0, x1, y0, x1, y1], [0, -1, x0, y0, x1, y0], [0, 1, x0, y1, x1, y1]]) {
    const dedans = m.ecrans[cle(c - i + dc, r - j + dr, niveau)]?.zone === e.zone;
    p.setLineDash(dedans ? [5, 5] : []);
    p.lineWidth = dedans ? 1 : choisie ? 4 : 2;
    p.strokeStyle = dedans ? '#ffffff88' : choisie ? '#ffb020' : '#ffffffcc';
    p.beginPath();
    p.moveTo(trait[0], trait[1]);
    p.lineTo(trait[2], trait[3]);
    p.stroke();
  }
  p.setLineDash([]);
}

function noms(p, visibles) {
  const premiers = new Map();
  for (const [[c, r], e] of visibles) {
    const avant = premiers.get(e.zone);
    if (!avant || r < avant[1] || r === avant[1] && c < avant[0]) premiers.set(e.zone, [c, r]);
  }
  p.font = '600 13px system-ui';
  p.textAlign = 'left';
  for (const [nom, [c, r]] of premiers) {
    const [i, j] = glisse && choisies.has(nom) ? glisse.pas : [0, 0], texte = fiche(nom).titre;
    const [x, y] = [X((c + i) * L) + 4, Y((r + j) * H) + 4];
    p.fillStyle = choisies.has(nom) && outil === 'zones' ? '#ffb020' : '#11141bcc';
    p.fillRect(x, y, p.measureText(texte).width + 10, 19);
    p.fillStyle = choisies.has(nom) && outil === 'zones' ? '#111' : '#fff';
    p.fillText(texte, x + 5, y + 10);
  }
}

// ---- Déplacer, agrandir et réduire les zones

const seule = () => choisies.size === 1 ? [...choisies][0] : null;

// Les places libres autour de la zone choisie : [colonne, rangée]
function libres(m) {
  const nom = seule(), trouvees = new Map();
  if (!nom) return [];
  for (const ici of ecransDe(m, choisies)) {
    const [c, r, n] = place(ici);
    if (n !== niveau) continue;
    for (const [i, j] of Object.values(FLECHES)) if (!m.ecrans[cle(c + i, r + j, n)]) trouvees.set(`${c + i},${r + j}`, [c + i, r + j]);
  }
  return [...trouvees.values()];
}

const RAYON = 11;

const croix = (c, r) => [X((c + 1) * L) - RAYON - 4, Y(r * H) + RAYON + 4];
const milieu = (c, r) => [X((c + .5) * L), Y((r + .5) * H)];

function retirables(m) {
  const miens = seule() ? ecransDe(m, choisies).map(place).filter(([, , n]) => n === niveau) : [];
  return miens.length > 1 ? miens : [];
}

function poignees(p, m) {
  const rond = ([x, y], signe, fond) => {
    p.fillStyle = fond;
    p.beginPath();
    p.arc(x, y, RAYON, 0, 7);
    p.fill();
    p.fillStyle = '#fff';
    p.font = '700 17px system-ui';
    p.fillText(signe, x, y + 1);
  };
  p.setLineDash([4, 4]);
  p.lineWidth = 1;
  p.strokeStyle = '#ffb020';
  for (const [c, r] of libres(m)) {
    p.strokeRect(X(c * L) + 3, Y(r * H) + 3, L * K - 6, H * K - 6);
    rond(milieu(c, r), '+', '#2f7d4f');
  }
  p.setLineDash([]);
  for (const [c, r] of retirables(m)) rond(croix(c, r), '−', '#a32a00');
}

function deplacer(dc, dr, dn = 0) {
  const m = monde(), miens = ecransDe(m, choisies);
  const vers = miens.map(ici => { const [c, r, n] = place(ici); return cle(c + dc, r + dr, n + dn); });
  if (!miens.length || !(dc || dr || dn)) return;
  const gene = vers.find(ici => m.ecrans[ici] && !choisies.has(m.ecrans[ici].zone));
  if (gene) return avis(`La place est prise par : ${fiche(m.ecrans[gene].zone).titre}. Déplace-la d'abord, ou avec.`, true);
  if (vers.some(ici => Math.abs(place(ici)[2]) > donnees.monde.niveaux)) return avis('Pas plus loin.', true);
  const neuf = modifier(m), pris = miens.map(ici => { const e = neuf.ecrans[ici]; delete neuf.ecrans[ici]; return e; });
  vers.forEach((ici, i) => { neuf.ecrans[ici] = pris[i]; });
  if (selection) selection = null;
  avis('');
}

const ecranPlein = zone => ({ zone, cases: Array.from({ length: H }, () => Array(L).fill('#')), contenu: {} });

function agrandir(c, r) {
  modifier(monde()).ecrans[cle(c, r, niveau)] = ecranPlein(seule());
}

// ---- Créer et supprimer une zone, ouvrir un niveau

const change = () => { choisies.clear(); selection = null; vide = null; avis(''); };

// La place libre la plus proche du milieu de ce qu'on regarde : contre une zone, ou,
// si le niveau est vide, en face d'une zone du niveau d'à côté
function placeLibre(m) {
  const [cx, cy] = cadre ? [(cadre.scrollLeft + cadre.clientWidth / 2) / K / L + bords[0], (cadre.scrollTop + cadre.clientHeight / 2) / K / H + bords[1]] : [0, 0];
  const libres = [], desert = !Object.keys(m.ecrans).some(ici => place(ici)[2] === niveau);
  const voisin = niveau + (niveau > 0 ? -1 : 1);
  for (let c = bords[0]; c < bords[2]; c++) for (let r = bords[1]; r < bords[3]; r++) if (!m.ecrans[cle(c, r, niveau)]) {
    const contre = desert ? m.ecrans[cle(c, r, voisin)] : Object.values(FLECHES).some(([i, j]) => m.ecrans[cle(c + i, r + j, niveau)]);
    libres.push([Math.hypot(c + .5 - cx, r + .5 - cy) + (contre ? 0 : 100), c, r]);
  }
  return libres.sort((a, b) => a[0] - b[0])[0].slice(1);
}

function montrerVide() {
  vide = placeLibre(monde());
  cible = [(vide[0] + .5) * L, (vide[1] + .5) * H];
}

function creerZone(code, titre) {
  const pris = new Set([...donnees.monde.pris, ...Object.keys(monde().zones)]);
  let nom = code.slice(0, 22), i = 2;
  while (pris.has(nom)) nom = code.slice(0, 22) + i++;
  const [c, r] = vide, m = modifier(monde());
  m.zones[nom] = { titre, arbres: niveau === 0, village: false, lieux: { '.': titre } };
  m.ecrans[cle(c, r, niveau)] = ecranPlein(nom);
  change();
  choisies.add(nom);
  avis(`${titre} : créée, pleine de murs. Creuse-la avec « Sol » ou « Chemin ».`);
  rafraichir();
}

function supprimerZone(nom) {
  const m = modifier(monde()), { titre } = m.zones[nom];
  for (const ici of ecransDe(m, new Set([nom]))) delete m.ecrans[ici];
  delete m.zones[nom];
  change();
  avis(`${titre} : supprimée, avec ce qu'elle contenait. « Annuler » la remet.`);
  rafraichir();
}

function aller(n) {
  ajoutes.add(niveau = n);
  change();
  outil = 'zones';
  if (!Object.keys(monde().ecrans).some(ici => place(ici)[2] === n)) {
    calque = n > 0 ? 'dessous' : 'dessus';       // pour placer la zone en face
    montrerVide();
  }
  rafraichir();
  document.querySelector('.creation input')?.focus();
}

function reduire(c, r) {
  const e = monde().ecrans[cle(c, r, niveau)];
  if (e.cases.some(rangee => rangee.includes('@'))) return avis('Le départ du jeu est sur cet écran.', true);
  delete modifier(monde()).ecrans[cle(c, r, niveau)];
  avis("Écran retiré, avec ce qu'il contenait. « Annuler » le remet.");
}

// ---- Pinceau

let derniereCle = null;            // la dernière choisie : la prochaine porte demande la même

const unique = signe => signe === '@';
const zoneDepart = m => Object.values(m.ecrans).find(e => e.cases.some(r => r.includes('@')))?.zone;

function effacer(ou, signe) {
  delete ou.e.contenu[`${ou.x},${ou.y}`];
  ou.e.cases[ou.y][ou.x] = signe;
}

function poser(m, [x, y, n]) {
  const ou = trouver(m, [x, y, n]);
  if (!ou || ou.signe === outil) return;
  const sol = COULEURS[outil] ? outil : outil in fiche(ou.e.zone).lieux ? outil : '.';
  if (unique(outil)) for (const e of Object.values(m.ecrans)) for (const rangee of e.cases) {
    const i = rangee.indexOf(outil);
    if (i >= 0) rangee[i] = '.';
  }
  // Un escalier a deux bouts : on pose et on retire les deux ensemble
  for (const [signe, vers] of [[ou.signe, -1], [outil, 1]]) if (ESCALIERS[signe]) {
    const bout = trouver(m, [x, y, n + ESCALIERS[signe]]), inverse = signe === 'd' ? 'm' : 'd';
    if (vers === 1 && bout) effacer(bout, inverse);
    if (vers === 1 && !bout) avis(`Aucune zone ${signe === 'd' ? 'dessous' : 'dessus'} : cet escalier ne mènera nulle part.`, true);
    if (vers === -1 && bout?.signe === inverse) effacer(bout, '.');
  }
  effacer(ou, sol);
  if (outil === 'C') ou.e.contenu[`${ou.x},${ou.y}`] = ['potion', 1];
  if (outil === 'k') ou.e.contenu[`${ou.x},${ou.y}`] = derniereCle ?? donnees.objets.find(o => o.important)?.cle ?? '';
  if (outil === 'P') ou.e.contenu[`${ou.x},${ou.y}`] = (habitant('loup') ?? donnees.habitants[0]).cle;
}

function souris() {
  let m = null, dernier;
  const point = e => { const r = toile.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const position = e => { const [x, y] = point(e); return [Math.floor(x / K) + bords[0] * L, Math.floor(y / K) + bords[1] * H, niveau]; };
  const pres = (e, [x, y]) => Math.hypot(point(e)[0] - x, point(e)[1] - y) <= RAYON + 3;
  toile.oncontextmenu = e => e.preventDefault();
  toile.onpointerdown = e => {
    const ici = position(e), ou = trouver(monde(), ici);
    if (outil === 'zones') {
      const plus = libres(monde()).find(([c, r]) => pres(e, milieu(c, r)));
      const moins = retirables(monde()).find(([c, r]) => pres(e, croix(c, r)));
      const [c, r] = [Math.floor(ici[0] / L), Math.floor(ici[1] / H)];
      vide = null;
      if (plus) agrandir(...plus);
      else if (moins) reduire(...moins);
      else if (!ou) { change(); vide = [c, r]; }
      else {
        if (e.shiftKey || e.metaKey) choisies.delete(ou.e.zone) || choisies.add(ou.e.zone);
        else if (!choisies.has(ou.e.zone)) choisies = new Set([ou.e.zone]);
        if (choisies.has(ou.e.zone)) {
          glisse = { depart: point(e), pas: [0, 0] };
          toile.setPointerCapture(e.pointerId);
          return dessiner();
        }
      }
      return rafraichir();
    }
    if (!ou) return;
    if (outil === 'choisir' || e.button) {
      selection = ici;
      return rafraichir();
    }
    avis('');
    m = modifier(monde());
    poser(m, ici);
    dernier = ici;
    toile.setPointerCapture(e.pointerId);
    dessiner();
  };
  toile.onpointermove = e => {
    if (glisse) {
      const [x, y] = point(e), pas = [Math.round((x - glisse.depart[0]) / (L * K)), Math.round((y - glisse.depart[1]) / (H * K))];
      if (pas[0] !== glisse.pas[0] || pas[1] !== glisse.pas[1]) { glisse.pas = pas; dessiner(); }
      return;
    }
    if (!m || 'kCPHdm@'.includes(outil)) return;        // ceux-là se posent un par un
    const ici = position(e), pas = Math.max(Math.abs(ici[0] - dernier[0]), Math.abs(ici[1] - dernier[1]));
    let avant = dernier;
    for (let i = 1; i <= pas; i++) {
      const case_ = dernier.map((d, n) => Math.round(d + (ici[n] - d) * i / pas));
      // Le héros ne marche pas en diagonale : le tracé non plus
      if (case_[0] !== avant[0] && case_[1] !== avant[1]) poser(m, [case_[0], avant[1], niveau]);
      poser(m, avant = case_);
    }
    dernier = ici;
    if (pas) dessiner();
  };
  toile.onpointerup = toile.onpointercancel = e => {
    if (glisse) {
      const { pas } = glisse;
      glisse = null;
      if (e.type === 'pointerup') deplacer(...pas);
      return rafraichir();
    }
    if (!m) return;
    selection = 'kCP'.includes(outil) ? dernier : selection;
    m = null;
    rafraichir();
  };
}

function pinceaux() {
  const lieux = new Map();
  for (const [zone, z] of Object.entries(monde().zones)) for (const [signe, nom] of Object.entries(z.lieux)) if (signe !== '.') lieux.set(signe, [nom, zone]);
  const choix = [['zones', 'Déplacer les zones'], ['choisir', 'Choisir une case'], ['.', 'Sol'],
    ...[...lieux].map(([signe, [nom]]) => [signe, `Sol : ${nom.toLowerCase()}`]),
    [':', 'Chemin'], ['#', 'Arbre ou mur'], ['%', 'Mur de pierre'], ['+', 'Porte'], ['k', 'Porte à clé'],
    ...Object.entries(VERROUS).map(([signe, vers]) => [signe, `Verrou vers ${vers}`]),
    ['d', 'Escalier qui descend'], ['m', 'Escalier qui monte'],
    ['"', 'Blé'], ['~', 'Eau'], ['=', 'Pont'], ['C', 'Coffre'], ['B', 'Brasero éteint'], ['b', 'Brasero allumé'],
    ['P', 'Personnage'], ['H', 'Place à venir'], ['@', 'Départ du jeu']];
  const signes = { zones: '✥', choisir: '↖', d: '▼', m: '▲' };
  return el('div', { className: 'pinceaux' }, ...choix.map(([signe, nom]) => el('button', {
    'aria-pressed': String(outil === signe), onclick: () => { outil = signe; rafraichir(); } },
  el('i', { style: signe.length > 1 ? '' : `background:${couleur(signe, lieux.get(signe)?.[1] ?? zoneDepart(monde()))};color:${BLANCS.includes(signe) ? '#fff' : '#111'}` },
    signes[signe] ?? (MUETS.includes(signe) || lieux.has(signe) ? '' : signe)), nom)));
}

// ---- Panneaux

function zones(m) {
  const lignes = Object.entries(m.zones).map(([nom, z]) => ({ nom, titre: z.titre, n: niveauDe(m, nom) }));
  const tous = niveaux(m), haut = tous[0] + 1, bas = tous.at(-1) - 1, bout = donnees.monde.niveaux;
  const ajouter = n => Math.abs(n) <= bout ? el('button', { className: 'ajout', onclick: () => aller(n) }, `+ ${nomNiveau(n)}`) : null;
  return [ajouter(haut), ...tous.flatMap(n => [
    el('button', { className: 'niveau', 'aria-pressed': String(n === niveau), onclick: () => { niveau = n; selection = vide = null; rafraichir(); } }, nomNiveau(n)),
    ...lignes.filter(z => z.n === n).map(z => el('label', { className: 'zone' },
      el('input', { type: 'checkbox', checked: choisies.has(z.nom), onchange: e => {
        e.target.checked ? choisies.add(z.nom) : choisies.delete(z.nom);
        outil = 'zones';
        vide = null;
        rafraichir();
      } }), z.titre)),
    n === niveau ? el('button', { className: 'ajout', onclick: () => {
      change();
      outil = 'zones';
      montrerVide();
      rafraichir();
      document.querySelector('.creation input')?.focus();
    } }, '+ Nouvelle zone') : null]), ajouter(bas)].filter(Boolean);
}

function panneauZones(m) {
  if (vide) return [el('h2', {}, `Nouvelle zone, ${nomNiveau(niveau).toLowerCase()}`),
    el('p', { className: 'aide' }, 'Elle sera dans le cadre orange. Clique une autre place libre pour la mettre ailleurs.'),
    el('div', { className: 'liste creation' }, nouveau('Son nom', 'Créer', creerZone, 19))];
  if (!choisies.size) return [el('h2', {}, 'Zones'), el('p', { className: 'aide' },
    'Clique une zone, puis fais-la glisser : elle avance d\'un écran à la fois. Maj + clic en choisit plusieurs ; à gauche, tu peux en cocher aussi dans les autres niveaux, pour garder les escaliers en face. Les flèches du clavier marchent aussi.'),
    el('p', { className: 'aide' }, 'Clique une place vide pour y créer une zone.')];
  const nom = seule(), titres = [...choisies].map(z => m.zones[z].titre).join(', ');
  if (!nom) return [el('h2', {}, titres), el('p', { className: 'aide' }, 'Ces zones se déplacent ensemble.')];
  const z = m.zones[nom], nombre = ecransDe(m, choisies).length;
  const regler = (champ, valeur) => { modifier(monde()).zones[nom][champ] = valeur; rafraichir(); };
  const renommer = titre => {
    if (!titre) return rafraichir();
    const neuf = modifier(monde()).zones[nom];
    neuf.titre = neuf.lieux['.'] = titre;
    rafraichir();
  };
  return [el('h2', {}, z.titre),
    el('p', { className: 'aide' }, `${nombre} écran${nombre > 1 ? 's' : ''}. + ajoute un écran à cette zone, − en retire un.`),
    el('div', { className: 'champs' },
      // Les catacombes ont un nom par sol, pas un à elles
      ...z.lieux['.'] === z.titre ? [el('label', {}, 'Nom', el('input', { value: z.titre, maxLength: 19, onchange: e => renommer(e.target.value.trim()) }))] : [],
      el('label', {}, 'Niveau', liste(niveaux(m).map(v => [v, nomNiveau(v)]), niveauDe(m, nom),
        v => { deplacer(0, 0, v - niveauDe(m, nom)); niveau = niveauDe(monde(), nom); rafraichir(); })),
      el('label', {}, 'Murs', liste([['arbres', 'Arbres'], ['pierre', 'Pierre']], z.arbres ? 'arbres' : 'pierre', v => regler('arbres', v === 'arbres'))),
      el('label', {}, 'Village', el('input', { type: 'checkbox', checked: z.village, onchange: e => regler('village', e.target.checked) }))),
    el('p', { className: 'aide' }, "Dans un village, la torche ne s'use pas, on ne se bat pas, et on s'y réveille après la mort."),
    nom === zoneDepart(m) ? null : el('button', { onclick: () => supprimerZone(nom) }, 'Supprimer cette zone')].filter(Boolean);
}

function panneauCase(m) {
  const ou = selection && trouver(m, selection);
  if (!ou) return [el('p', { className: 'aide' }, 'Avec « Choisir une case », clique un coffre, un personnage ou une porte à clé pour changer ce qu\'il est.')];
  const ici = `${ou.x},${ou.y}`, { zone } = ou.e, titre = el('h2', {}, fiche(zone).titre);
  const changer = valeur => { trouver(modifier(monde()), selection).e.contenu[ici] = valeur; rafraichir(); };
  if (ou.signe === 'P') return [titre, el('p', {}, liste(donnees.habitants.map(h => [h.cle, `${h.lettre}  ${h.nom}`]), ou.e.contenu[ici],
    changer, { 'aria-label': 'Personnage' }))];
  if (ou.signe === 'C') {
    const [objet, nombre] = ou.e.contenu[ici];
    return [titre, el('div', { className: 'outils' },
      el('input', { type: 'number', min: 1, max: objet === 'or' ? 999 : 9, value: nombre, 'aria-label': 'Nombre',
        onchange: e => changer([objet, e.target.valueAsNumber || 1]) }),
      liste([['or', "Pièces d'or"], ...donnees.objets.map(o => [o.cle, o.nom])], objet,
        v => changer([v, v === 'or' ? 20 : 1]), { 'aria-label': 'Objet' }))];
  }
  if (ou.signe === 'k') return [titre, el('p', {}, 'Pour ouvrir cette porte, il faut avoir sur soi :'),
    liste([...ou.e.contenu[ici] ? [] : [['', 'À choisir']], ...[...donnees.objets].sort((a, b) => b.important - a.important).map(o => [o.cle, o.nom])],
      ou.e.contenu[ici] ?? '', v => { derniereCle = v; changer(v); }, { 'aria-label': 'Objet demandé' }),
    el('p', { className: 'aide' }, "Une nouvelle clé se crée dans l'onglet Objets.")];
  return [titre, el('p', { className: 'aide' }, 'Rien à régler sur cette case.')];
}

function montrer([x, y, n]) {
  niveau = n;
  if (Number(zoom) < 10) zoom = '10';
  selection = null;
  cible = [x, y];
  rafraichir();
}

export function touche(e) {
  if (e.key === 'Escape') {
    if (outil === 'zones') choisies.clear();
    outil = 'zones';
    selection = vide = null;
    return rafraichir();
  }
  const pas = FLECHES[e.key];
  if (!pas || outil !== 'zones' || !choisies.size) return;
  e.preventDefault();
  deplacer(...pas);
  rafraichir();
}

// Le milieu de la zone choisie : c'est elle qu'on veut voir en grand
function coeur() {
  const miens = seule() ? ecransDe(monde(), choisies).map(place) : [];
  if (!miens.length || miens[0][2] !== niveau) return null;
  const milieu = (i, taille) => (Math.min(...miens.map(p => p[i])) + Math.max(...miens.map(p => p[i])) + 1) / 2 * taille;
  return [milieu(0, L), milieu(1, H)];
}

let cible = null;                  // la case à mettre au milieu, après un changement de taille

export function afficher() {
  const ancien = document.querySelector('.defile');
  // Ce qu'on regardait reste au milieu, même si le monde s'est agrandi à gauche ou en haut
  if (!cible && ancien && K) cible = [(ancien.scrollLeft + ancien.clientWidth / 2) / K + bords[0] * L,
    (ancien.scrollTop + ancien.clientHeight / 2) / K + bords[1] * H];
  // Après une annulation, une zone choisie a pu disparaître
  for (const nom of choisies) if (!fiche(nom)) choisies.delete(nom);
  if (vide && monde().ecrans[cle(...vide, niveau)]) vide = null;
  const m = monde(), verifs = el('ul', { className: 'verifs' });
  mesurer(m);
  toile = el('canvas', { 'aria-label': 'Carte du monde', style: `max-width:none;cursor:${outil === 'zones' ? 'grab' : 'crosshair'}` });
  souris();
  dessiner();
  demander('verifier', () => ({ zones: fermer(monde()) }), r => {
    fautives = [...r.erreurs, ...r.alertes].flatMap(p => p.cases);
    dessiner();
    const ligne = (classe, signe) => p => el('li', { className: classe }, p.cases.length
      ? el('button', { onclick: () => montrer(p.cases[0]) }, `${signe} ${p.texte}`) : `${signe} ${p.texte}`);
    verifs.replaceChildren(...r.erreurs.map(ligne('faute', '✗')), ...r.alertes.map(ligne('alerte', '⚠')), ...r.bien.map(ligne('bien', '✓')));
  }, erreur => verifs.replaceChildren(el('li', { className: 'faute' }, erreur.message)));
  cadre = el('div', { className: 'defile' }, toile);
  const voulue = cible;
  cible = null;
  requestAnimationFrame(() => voulue && cadre.scrollTo(X(voulue[0]) - cadre.clientWidth / 2, Y(voulue[1]) - cadre.clientHeight / 2));
  return [
    el('div', {}, el('h2', {}, 'Zones'), ...zones(m), el('h2', {}, 'Outils'), pinceaux()),
    el('div', {},
      el('div', { className: 'outils' }, liste(ZOOMS, zoom, v => { zoom = v; cible = coeur(); rafraichir(); }, { 'aria-label': 'Taille' }),
        el('label', {}, 'En violet : ', liste([['dessous', "Le niveau du dessous"], ['dessus', 'Le niveau du dessus'], ['', 'Rien']], calque,
          v => { calque = v; dessiner(); }))),
      cadre),
    el('div', {}, ...outil === 'zones' ? panneauZones(m) : panneauCase(m), el('h2', {}, 'Vérifications'), verifs)];
}
