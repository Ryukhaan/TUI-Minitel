// Choisir la partie d'une image à garder : un cadre qu'on déplace et qu'on redimensionne.
import { el } from './app.js';

const COTE_MAXIMAL = 1600;          // une photo plus grande est réduite avant d'être envoyée
const PETITE = 160;                 // en dessous, c'est sans doute un dessin fait point par point
const POIGNEE = 14, VUE = [700, 500];

const borner = (v, min, max) => Math.max(min, Math.min(max, v));

export async function ouvrir(fichier, largeur, hauteur, rapportPoint) {
  const image = await createImageBitmap(fichier, { imageOrientation: 'from-image' });
  const k = Math.min(1, COTE_MAXIMAL / Math.max(image.width, image.height));
  const copie = el('canvas', { width: Math.max(1, Math.round(image.width * k)), height: Math.max(1, Math.round(image.height * k)) });
  const c = copie.getContext('2d');
  c.imageSmoothingQuality = 'high';
  c.drawImage(image, 0, 0, copie.width, copie.height);
  const cadrage = { image: copie, donnees: copie.toDataURL('image/png').split(',')[1], largeur, hauteur,
    rapportPoint, clarte: 0, pixels: Math.max(copie.width, copie.height) <= PETITE };
  remplir(cadrage);
  return cadrage;
}

// Largeur sur hauteur du cadre. Un dessin en pixels est repris point pour point.
const rapport = c => c.largeur / c.hauteur * (c.pixels ? 1 : c.rapportPoint);

// Tout ce qu'on peut cadrer : l'image, et le noir qui l'entoure pour la garder entière
export function etendue(c) {
  const { width: l, height: h } = c.image;
  let large = Math.max(l, h * rapport(c));
  if (c.pixels) large = Math.ceil(large / c.largeur - 1e-9) * c.largeur;
  const haut = large / rapport(c);
  return { x: Math.floor((l - large) / 2), y: Math.floor((h - haut) / 2), l: Math.ceil(large), h: Math.ceil(haut) };
}

export const plusPetit = c => Math.min(c.pixels ? c.largeur : 8, etendue(c).l);

// Donne cette largeur au cadre, sans qu'il sorte de l'étendue
export function placer(c, x, y, large) {
  const e = etendue(c);
  let l = borner(large, plusPetit(c), e.l);
  if (c.pixels) l = Math.max(1, Math.round(l / c.largeur)) * c.largeur;
  l = Math.round(l);
  const h = Math.max(1, Math.min(e.h, Math.round(l / rapport(c))));
  c.cadre = { x: Math.round(borner(x, e.x, e.x + e.l - l)), y: Math.round(borner(y, e.y, e.y + e.h - h)), l, h };
}

// Le plus grand cadre dans l'image, en haut : c'est là qu'est le visage
export function remplir(c) {
  const { width: l, height: h } = c.image;
  let large = Math.min(l, h * rapport(c));
  if (c.pixels) large = Math.max(1, Math.floor(large / c.largeur)) * c.largeur;
  placer(c, (l - large) / 2, 0, large);
}

export function entiere(c) {
  const e = etendue(c);
  placer(c, e.x, e.y, e.l);
}

export function redimensionner(c, large) {
  const { x, y, l, h } = c.cadre;
  placer(c, x, y, large);
  placer(c, x + (l - c.cadre.l) / 2, y + (h - c.cadre.h) / 2, c.cadre.l);
}

export function toile(c, change) {
  const e = etendue(c), k = Math.min(VUE[0] / e.l, VUE[1] / e.h, 12);
  const t = el('canvas', { width: Math.round(e.l * k), height: Math.round(e.h * k), 'aria-label': 'Image à cadrer' });
  const p = t.getContext('2d');
  const versEcran = ({ x, y, l, h }) => [(x - e.x) * k, (y - e.y) * k, l * k, h * k];
  const dessiner = () => {
    p.fillStyle = '#000';
    p.fillRect(0, 0, t.width, t.height);
    p.imageSmoothingEnabled = k < 1;
    const image = [-e.x * k, -e.y * k, c.image.width * k, c.image.height * k];
    p.drawImage(c.image, ...image);
    p.fillStyle = 'rgba(0,0,0,.6)';
    p.fillRect(0, 0, t.width, t.height);
    const [x, y, l, h] = versEcran(c.cadre);
    p.save();
    p.beginPath();
    p.rect(x, y, l, h);
    p.clip();
    p.fillStyle = '#000';
    p.fillRect(x, y, l, h);
    p.drawImage(c.image, ...image);
    p.restore();
    p.strokeStyle = '#ff6a2b';
    p.lineWidth = 3;
    p.strokeRect(x + 1.5, y + 1.5, Math.max(1, l - 3), Math.max(1, h - 3));
    p.fillStyle = '#ff6a2b';
    for (const [a, b] of coins()) p.fillRect(borner(a - 6, 0, t.width - 12), borner(b - 6, 0, t.height - 12), 12, 12);
  };
  const coins = () => {
    const [x, y, l, h] = versEcran(c.cadre);
    return [[x, y], [x + l, y], [x, y + h], [x + l, y + h]];
  };
  const position = ev => {
    const r = t.getBoundingClientRect();
    return [(ev.clientX - r.left) * t.width / r.width, (ev.clientY - r.top) * t.height / r.height];
  };
  const coin = ([a, b]) => coins().findIndex(([x, y]) => Math.abs(x - a) <= POIGNEE && Math.abs(y - b) <= POIGNEE);
  const modifie = () => { dessiner(); change(); };
  let prise = null;
  t.onpointerdown = ev => {
    const [a, b] = position(ev), n = coin([a, b]);
    prise = { n, a, b, depart: { ...c.cadre } };
    t.setPointerCapture(ev.pointerId);
    const [x, y, l, h] = versEcran(c.cadre);
    if (n < 0 && (a < x || b < y || a > x + l || b > y + h)) {      // à côté : le cadre y vient
      placer(c, e.x + a / k - c.cadre.l / 2, e.y + b / k - c.cadre.h / 2, c.cadre.l);
      prise.depart = { ...c.cadre };
      modifie();
    }
  };
  t.onpointermove = ev => {
    const [a, b] = position(ev);
    if (!prise) {
      const n = coin([a, b]);
      t.style.cursor = n < 0 ? 'move' : n === 0 || n === 3 ? 'nwse-resize' : 'nesw-resize';
      return;
    }
    const { n, depart: d } = prise, dx = (a - prise.a) / k, dy = (b - prise.b) / k;
    if (n < 0) placer(c, d.x + dx, d.y + dy, d.l);
    else {                          // le coin opposé ne bouge pas
      const [gauche, haut] = [n % 2 === 0, n < 2], r = rapport(c);
      const [horizontal, vertical] = [gauche ? -dx : dx, (haut ? -dy : dy) * r];
      const voulue = d.l + (Math.abs(horizontal) > Math.abs(vertical) ? horizontal : vertical);
      const place = Math.min(gauche ? d.x + d.l - e.x : e.x + e.l - d.x, (haut ? d.y + d.h - e.y : e.y + e.h - d.y) * r);
      placer(c, d.x, d.y, c.pixels ? Math.max(1, Math.floor(Math.min(Math.round(voulue / c.largeur), place / c.largeur + 1e-6))) * c.largeur : Math.min(voulue, place));
      placer(c, gauche ? d.x + d.l - c.cadre.l : d.x, haut ? d.y + d.h - c.cadre.h : d.y, c.cadre.l);
    }
    modifie();
  };
  t.onpointerup = t.onpointercancel = () => { prise = null; };
  dessiner();
  return { t, dessiner };
}
