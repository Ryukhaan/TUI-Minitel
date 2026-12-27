// Peindre les parties d'un monstre : chacune disparaît du dessin quand elle est brisée.
// Une découpe garde, pour chaque point de la partie, le gris qu'on verra à sa place.
import { afficher as rafraichir, el } from './app.js';
import { GRIS, LARGEUR_POINT, peindre, trait } from './images.js';

const K = 8;
const COULEURS = { tête: '#ff6a2b', 'bras 1': '#3b9dff', 'bras 2': '#ffd23b', jambes: '#3bd16f' };
let ouverte = null;                 // le monstre dont on peint les parties
let choisie = 'tête', taille = 2, gris = null;      // gris null : le fond
let gomme = false, tout = false;    // tout : montrer le monstre sans aucune partie

export const enCours = cle => ouverte === cle;
export const ouvrir = cle => { ouverte = cle; rafraichir(); };

export function touche(e) {
  const touche = e.key.toLowerCase();
  if (touche === 'escape') return ouvrir(null);
  if (touche !== 'c' && touche !== 'g') return;
  gomme = touche === 'g';
  rafraichir();
}

const vide = points => points.map(r => '.'.repeat(r.length));
const ecrire = (rangees, x, y, c) => { rangees[y] = rangees[y].slice(0, x) + c + rangees[y].slice(x + 1); };

// Le dessin une fois ces parties brisées
export function sans(points, decoupe, parties) {
  const resultat = structuredClone(points);
  for (const p of parties) decoupe[p]?.forEach((r, y) => [...r].forEach((c, x) => { if (c !== '.') resultat[y][x] = +c; }));
  return resultat;
}

// Ce qui se trouve derrière : la même chose qu'au bord le plus proche, si rien n'y est peint
function fond(points, decoupe, x, y) {
  const l = points[y].length, bord = x < l / 2 ? 0 : l - 1;
  return Object.values(decoupe).some(r => r[y][bord] !== '.') ? 0 : points[y][bord];
}

function tracer(toile, points, commencer, poser, montrer) {
  let dernier = null;
  const position = e => {
    const r = toile.getBoundingClientRect();
    return [Math.floor((e.clientX - r.left) / r.width * points[0].length), Math.floor((e.clientY - r.top) / r.height * points.length)];
  };
  const aller = ici => { trait(points, dernier ?? ici, ici, taille, poser); dernier = ici; montrer(); };
  toile.onpointerdown = e => {
    if (e.button > 2 || e.button === 1 || !commencer(e.button === 2)) return;
    toile.setPointerCapture(e.pointerId);
    aller(position(e));
  };
  toile.oncontextmenu = e => e.preventDefault();
  toile.onpointermove = e => { if (dernier) aller(position(e)); };
  toile.onpointerup = toile.onpointercancel = () => { if (dernier) rafraichir(); };
}

// `lire` rend la découpe actuelle ; `modifier` en rend une copie qu'on peut changer.
export function ecran(points, membres, lire, modifier, note) {
  const parties = Object.keys(membres).filter(p => p !== 'corps');
  if (!parties.includes(choisie)) choisie = parties[0];
  const gauche = el('canvas', { 'aria-label': 'Peindre la partie' }), droite = el('canvas', { 'aria-label': 'Une fois brisée' });
  const brisees = tout ? parties : [choisie];
  const montrer = () => {
    const decoupe = lire(), c = peindre(gauche, points, K), h = K / LARGEUR_POINT;
    c.globalAlpha = .6;
    for (const p of parties) decoupe[p]?.forEach((r, y) => [...r].forEach((v, x) => {
      if (v === '.') return;
      c.fillStyle = COULEURS[p];
      c.fillRect(x * K, Math.round(y * h), K, Math.round((y + 1) * h) - Math.round(y * h));
    }));
    peindre(droite, sans(points, decoupe, brisees), K);
  };
  let decoupe, efface;
  tracer(gauche, points, droit => {
    efface = gomme || droit;
    return choisie && (!efface || lire()[choisie]) && (decoupe = modifier());
  }, (x, y) => {
    if (efface) return ecrire(decoupe[choisie], x, y, '.');
    for (const p of parties) if (p !== choisie && decoupe[p]) ecrire(decoupe[p], x, y, '.');
    decoupe[choisie] ??= vide(points);
    if (decoupe[choisie][y][x] === '.') ecrire(decoupe[choisie], x, y, fond(points, decoupe, x, y));
  }, montrer);
  // À droite, on ne retouche que ce que la partie laisse voir
  tracer(droite, points, droit => !droit && lire()[choisie] && (decoupe = modifier()), (x, y) => {
    if (decoupe[choisie][y][x] !== '.') ecrire(decoupe[choisie], x, y, gris ?? fond(points, decoupe, x, y));
  }, montrer);
  montrer();
  const bouton = (texte, actif, agir, attributs = {}) => el('button', {
    'aria-pressed': String(actif), onclick: () => { agir(); rafraichir(); }, ...attributs }, texte);
  const pastille = p => el('i', { className: 'pastille', style: `background:${COULEURS[p]}` });
  return el('div', {},
    el('div', { className: 'outils' }, el('button', { className: 'fort', onclick: () => ouvrir(null) }, 'Terminé'),
      ...parties.map(p => bouton(el('span', {}, pastille(p), membres[p].nom || p), choisie === p, () => { choisie = p; }))),
    el('div', { className: 'outils' }, bouton('Crayon', !gomme, () => { gomme = false; }, { title: 'Touche C' }),
      bouton('Gomme', gomme, () => { gomme = true; }, { title: 'Touche G, ou clic droit' }), ...[1, 2, 3, 5].map(n => bouton(`${n} pt`, taille === n, () => { taille = n; }))),
    el('div', { className: 'fiche' },
      el('div', {}, el('h2', {}, gomme ? 'Efface ce qui dépasse' : 'Peins la partie ici'), gauche),
      el('div', {}, el('h2', {}, tout ? 'Tout brisé' : 'Une fois brisée'), droite,
        el('p', {}, bouton('Voir tout brisé', tout, () => { tout = !tout; })),
        el('p', { className: 'aide' }, 'Tu peux retoucher ce qui apparaît dessous, avec ce gris :'),
          el('div', { className: 'outils gris' }, bouton('Fond', gris === null, () => { gris = null; }, { style: 'width:auto;padding:0 8px' }),
            ...GRIS.map((couleur, n) => bouton('', gris === n, () => { gris = n; }, { style: `background:${couleur}`, 'aria-label': `Gris ${n}` }))))),
    el('p', { className: 'aide' }, 'Ce que tu ne peins pas reste toujours : c\'est le corps. La gomme, ou le clic droit, n\'efface que la partie choisie. Pas besoin d\'être précis dans le noir.'),
    note ? el('p', { className: 'aide' }, note) : null);
}
