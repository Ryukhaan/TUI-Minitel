// Importer une image du Mac, pour les images comme pour les monstres.
// Tant qu'on place le cadre, le dessin ne change pas.
import * as Cadre from './cadrage.js';
import { afficher as rafraichir, apres, avis, el } from './app.js';
import { LARGEUR_POINT, peindre } from './images.js';

const FLECHES = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
const demander = apres(150);
const imports = {};                 // « onglet/nom » : son import, gardé pour recadrer
let bouger;

// Le dernier import, s'il est toujours à la taille de ce dessin
const dernier = (cle, dessin) => {
  const c = imports[cle];
  return c?.largeur === dessin[0].length && c.hauteur === dessin.length ? c : null;
};

export function enCours(cle, dessin) {
  const c = dernier(cle, dessin);
  return c?.ouvert ? c : null;
}

function abandonner(c) {
  c.ouvert = false;
  avis('');
  rafraichir();
}

export function touche(c, e) {
  if (e.key in FLECHES) { e.preventDefault(); bouger(...FLECHES[e.key]); }
  if (e.key === 'Escape') abandonner(c);
}

// Ce que montrera le Minitel, et le temps qu'il y mettra
export function vue(dessin) {
  const apercu = el('canvas'), verifs = el('ul', { className: 'verifs' });
  peindre(apercu, dessin, 4);
  return {
    noeuds: [el('h2', {}, 'Sur le Minitel'), apercu, el('p'), verifs],
    echouer: erreur => verifs.replaceChildren(el('li', { className: 'faute' }, erreur.message)),
    montrer: r => {
      peindre(apercu, r.points, 4);
      const n = r.simplifiees.length;
      verifs.replaceChildren(
        el('li', {}, `${dessin[0].length} × ${dessin.length} points`),
        n ? el('li', { className: 'alerte' }, `${n} case${n > 1 ? 's ont' : ' a'} plus de deux gris : le Minitel ${n > 1 ? 'les' : 'la'} simplifie comme ci-dessus.`)
          : el('li', { className: 'bien' }, '✓ Deux gris au plus par case'),
        el('li', {}, `${r.octets} octets, soit ${String(r.secondes).replace('.', ',')} s à l'écran`));
    },
  };
}

async function choisirFichier(cle, dessin, fichier) {
  try {
    const cadre = await Cadre.ouvrir(fichier, dessin[0].length, dessin.length, LARGEUR_POINT);
    imports[cle] = Object.assign(cadre, { ouvert: true });
    avis('Place le cadre sur ce que tu veux garder.');
  } catch {
    avis("Ce fichier n'est pas une image lisible.", true);
  }
  rafraichir();
}

export function panneau(cle, dessin) {
  const fichier = el('input', { type: 'file', accept: 'image/*', 'aria-label': 'Image à importer',
    onchange: () => fichier.files[0] && choisirFichier(cle, dessin, fichier.files[0]) });
  const ancien = dernier(cle, dessin);
  return [el('h2', {}, 'Importer une image'), el('p', {}, fichier),
    ...ancien && !ancien.ouvert ? [el('p', {}, el('button', { onclick: () => { ancien.ouvert = true; rafraichir(); } }, 'Recadrer la dernière'))] : []];
}

// Le cadre à placer. `garder` reçoit l'import, avec les points obtenus.
export function ecran(c, vue, garder) {
  const prevoir = () => {
    c.points = null;
    const { x, y, l, h } = c.cadre;
    demander('importer', () => ({ donnees: c.donnees, largeur: c.largeur, hauteur: c.hauteur,
      cadre: [x, y, l, h], clarte: c.clarte }), r => { c.points = r.points; vue.montrer(r.apercu); }, vue.echouer);
  };
  const taille = el('input', { type: 'range', 'aria-label': 'Taille du cadre' });
  const regler = () => {
    Object.assign(taille, { min: Cadre.plusPetit(c), max: Cadre.etendue(c).l, step: c.pixels ? c.largeur : 1 });
    taille.value = c.cadre.l;
  };
  const { t, dessiner: redessiner } = Cadre.toile(c, () => { regler(); prevoir(); });
  const appliquer = agir => () => { agir(); redessiner(); regler(); prevoir(); };
  taille.oninput = appliquer(() => Cadre.redimensionner(c, taille.valueAsNumber));
  regler();
  prevoir();
  bouger = (dx, dy) => appliquer(() => Cadre.placer(c, c.cadre.x + dx, c.cadre.y + dy, c.cadre.l))();
  const bouton = (texte, agir, attributs = {}) => el('button', { onclick: agir, ...attributs }, texte);
  const clarte = pas => bouton(pas > 0 ? 'Plus clair' : 'Plus sombre', () => { c.clarte = Math.max(-5, Math.min(5, c.clarte + pas)); prevoir(); });
  return el('div', {},
    el('div', { className: 'outils' }, bouton('Garder ce cadrage', () => {
      if (!c.points) return;
      c.ouvert = false;
      garder(c);
      rafraichir();
    }, { className: 'fort' }), bouton('Abandonner', () => abandonner(c)),
      bouton('Remplir', appliquer(() => Cadre.remplir(c))), bouton('Image entière', appliquer(() => Cadre.entiere(c))), clarte(-1), clarte(1)),
    el('div', { className: 'outils' }, el('label', {}, 'Taille du cadre ', taille),
      el('label', { title: "Reprend l'image point pour point, ou un point sur 2, 3…" },
        el('input', { type: 'checkbox', checked: c.pixels, onchange: e => { c.pixels = e.target.checked; Cadre.remplir(c); rafraichir(); } }),
        ' Dessin en pixels')),
    t,
    el('p', { className: 'aide' }, 'Déplace le cadre, ou tire un coin pour changer sa taille. Les flèches du clavier le déplacent d\'un point.'));
}
