// Les dessins, point par point.
import * as Import from './importer.js';
import { afficher as rafraichir, apres, avis, brouillon, choisi, creer, donnees, el, menu,
  modifier, nouveau } from './app.js';

export const GRIS = ['#000', '#666', '#7f7f7f', '#999', '#b2b2b2', '#ccc', '#e5e5e5', '#fff'];
export const LARGEUR_POINT = 1.2;
const VIDE = '0'.repeat(48);
const demander = apres(150);
let outil = 'crayon', gris = 7, taille = 1, cadres = true;
let toile, simplifiees = [];

const fiche = nom => donnees.images.find(image => image.nom === nom);
const points = () => brouillon()?.points ?? fiche(choisi()).points;

export const premier = () => donnees.images[0].nom;

export function peindre(canvas, dessin, k) {
  canvas.width = dessin[0].length * k;
  canvas.height = Math.round(dessin.length * k / LARGEUR_POINT);
  const c = canvas.getContext('2d'), h = canvas.height / dessin.length;
  dessin.forEach((rangee, y) => rangee.forEach((g, x) => {
    c.fillStyle = GRIS[g];
    const haut = Math.round(y * h);
    c.fillRect(x * k, haut, k, Math.round((y + 1) * h) - haut);
  }));
  return c;
}

export function demande(nom, valeur) {
  return ['image', { nom, points: valeur.points, version: fiche(nom)?.version ?? null,
    nouvelle: !fiche(nom) }];
}

function echelle() {
  return Math.max(5, Math.floor(Math.min(620 / points()[0].length, 520 * LARGEUR_POINT / points().length)));
}

function dessiner() {
  const dessin = points(), k = echelle();
  const c = peindre(toile, dessin, k), h = toile.height / dessin.length;
  if (!cadres) return;
  c.strokeStyle = 'rgba(59,130,246,.45)';
  c.beginPath();
  for (let x = 2; x < dessin[0].length; x += 2) { c.moveTo(x * k + .5, 0); c.lineTo(x * k + .5, toile.height); }
  for (let y = 3; y < dessin.length; y += 3) { c.moveTo(0, Math.round(y * h) + .5); c.lineTo(toile.width, Math.round(y * h) + .5); }
  c.stroke();
  c.strokeStyle = '#ff6a2b';
  c.lineWidth = 2;
  for (const [x, y] of simplifiees) c.strokeRect(2 * x * k + 1, 3 * y * h + 1, 2 * k - 2, 3 * h - 2);
}

function remplir(dessin, x, y) {
  const avant = dessin[y][x], file = [[x, y]];
  if (avant === gris) return;
  while (file.length) {
    const [i, j] = file.pop();
    if (dessin[j]?.[i] !== avant) continue;
    dessin[j][i] = gris;
    file.push([i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]);
  }
}

// Passe par chaque point du trait, à l'intérieur du dessin.
export function trait(dessin, [x0, y0], [x1, y1], taille, agir) {
  const pas = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1), marge = Math.floor((taille - 1) / 2);
  for (let i = 0; i <= pas; i++) {
    const x = Math.round(x0 + (x1 - x0) * i / pas) - marge, y = Math.round(y0 + (y1 - y0) * i / pas) - marge;
    for (let b = y; b < y + taille; b++) for (let a = x; a < x + taille; a++)
      if (dessin[b]?.[a] !== undefined) agir(a, b);
  }
}

function souris(prevoir) {
  let dernier = null, dessin;
  const poser = (x, y) => { dessin[y][x] = gris; };
  const position = e => {
    const r = toile.getBoundingClientRect();
    return [Math.floor((e.clientX - r.left) / r.width * points()[0].length),
      Math.floor((e.clientY - r.top) / r.height * points().length)];
  };
  toile.oncontextmenu = e => e.preventDefault();
  toile.onpointerdown = e => {
    const [x, y] = position(e);
    if (points()[y]?.[x] === undefined) return;
    if (e.button || outil === 'pipette') {
      gris = points()[y][x];
      if (outil === 'pipette') outil = 'crayon';
      return rafraichir();
    }
    dessin = modifier({ points: points() }).points;
    if (outil === 'remplir') remplir(dessin, x, y);
    else {
      trait(dessin, [x, y], [x, y], taille, poser);
      dernier = [x, y];
      toile.setPointerCapture(e.pointerId);
    }
    dessiner();
    prevoir();
  };
  toile.onpointermove = e => {
    if (!dernier) return;
    const ici = position(e);
    trait(dessin, dernier, ici, taille, poser);
    dernier = ici;
    dessiner();
  };
  toile.onpointerup = toile.onpointercancel = () => {
    if (dernier) prevoir();
    dernier = null;
  };
}

const importation = () => Import.enCours(`images/${choisi()}`, points());

export function touche(e) {
  if (importation()) return Import.touche(importation(), e);
  if (e.key >= '0' && e.key <= '7') gris = +e.key;
  else if (e.key in { c: 1, r: 1, p: 1 }) outil = { c: 'crayon', r: 'remplir', p: 'pipette' }[e.key];
  else return;
  rafraichir();
}

function garder(c) {
  modifier({ points: points() }).points = structuredClone(c.points);
  avis('Image importée : tu peux la retoucher, ou la recadrer.');
}

export function afficher() {
  const nom = choisi(), dessin = points();
  simplifiees = [];
  toile = el('canvas', { 'aria-label': 'Dessin' });
  const vue = Import.vue(dessin), enCours = importation();
  const prevoir = () => demander('apercu', () => ({ points: points() }), r => {
    simplifiees = r.simplifiees;
    vue.montrer(r);
    dessiner();
  }, vue.echouer);
  souris(prevoir);
  dessiner();
  if (!enCours) prevoir();

  const outils = [['crayon', 'Crayon', 'C'], ['remplir', 'Remplir', 'R'], ['pipette', 'Pipette', 'P ou clic droit']];
  const bouton = (texte, actif, agir, attributs = {}) => el('button', {
    'aria-pressed': String(actif), onclick: () => { agir(); rafraichir(); }, ...attributs }, texte);
  const genres = ['Portraits', 'Monstres', 'Lieux', 'Objets'];
  const nouvelle = !fiche(nom);
  return [
    menu(genres.map(genre => [genre, [
      ...donnees.images.filter(i => i.genre === genre).map(i => [i.nom, i.titre, i.existe ? '' : 'à dessiner']),
      ...genre === 'Monstres' && nouvelle ? [[nom, nom, 'nouvelle']] : []]]),
    el('h2', {}, 'Nouvelle image de monstre'),
    nouveau('Son nom', 'Créer', code => {
      if (fiche(code)) return avis('Cette image existe déjà.', true);
      creer(code, { points: Array.from({ length: 42 }, () => [...VIDE].map(Number)) });
    })),
    enCours ? Import.ecran(enCours, vue, garder) : el('div', {},
      el('div', { className: 'outils' },
        ...outils.map(([cle, texte, touche]) => bouton(texte, outil === cle, () => { outil = cle; }, { title: `Touche ${touche}` })),
        ...[1, 2, 3].map(n => bouton(`${n} pt`, taille === n, () => { taille = n; }, { title: `Crayon de ${n} point${n > 1 ? 's' : ''}` })),
        bouton('Cases', cadres, () => { cadres = !cadres; }, { title: 'Montrer les cases du Minitel' })),
      el('div', { className: 'outils gris' }, ...GRIS.map((couleur, n) =>
        bouton('', gris === n, () => { gris = n; }, { style: `background:${couleur}`, title: `Gris ${n} (touche ${n})`, 'aria-label': `Gris ${n}` }))),
      toile),
    el('div', {}, ...vue.noeuds, ...Import.panneau(`images/${nom}`, dessin))];
}
