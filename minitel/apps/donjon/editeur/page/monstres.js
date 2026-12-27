// Les fiches de combat, et ce qu'elles donnent en jouant.
import { afficher as rafraichir, apres, avis, brouillon, choisi, creer, donnees, el, liste, menu, modifier,
  nouveau, supprimer } from './app.js';
import * as Decoupe from './decoupe.js';
import * as Import from './importer.js';
import { peindre, LARGEUR_POINT } from './images.js';

const demander = apres(350);
let equipement = 'epee';

const fiches = () => donnees.monstres.fiches;
const fiche = () => brouillon() ?? fiches()[choisi()];
const COMBATTANTS = i => i.points[0].length <= 48 && i.points[0].length >= 32 && i.points.length <= 42 && (i.genre === 'Monstres' || i.genre === 'Portraits' && i.existe);

export const premier = () => Object.keys(fiches())[0];

export function demande(nom, valeur) {
  return ['monstre', { cle: nom, fiche: valeur, version: donnees.monstres.version, nouveau: !(nom in fiches()) }];
}

const LETTRE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

function lettreLibre() {
  const prises = new Set([...donnees.monstres.lettres_prises, ...Object.values(fiches()).map(f => f.lettre)]);
  return [...LETTRE].find(l => !prises.has(l)) ?? '';
}

// Change une valeur, puis relance l'essai ; `tout` redessine la page.
function changer(agir, tout = false) {
  agir(modifier(fiche()));
  if (tout) rafraichir();
  else essayer();
}

let resultats;

function essayer() {
  demander('essai', () => ({ cle: choisi(), fiche: fiche(), equipement }), r => {
    resultats.replaceChildren(...r.map(t => el('div', { className: 'barre' },
      el('span', {}, t.tactique), el('b', {}, `${t.victoires} %`),
      el('i', {}, el('u', { style: `width:${t.victoires}%` })),
      el('small', {}, `${t.victoires ? `${t.vie} PV restants, ` : ''}${String(t.tours).replace('.', ',')} tours`))));
  }, erreur => resultats.replaceChildren(el('p', { className: 'faute' }, erreur.message)));
}

function nombre(valeur, min, max, agir, nom) {
  return el('input', { type: 'number', min, max, value: valeur, 'aria-label': nom,
    onchange: e => changer(f => agir(f, e.target.value === '' ? null : Math.round(e.target.valueAsNumber))) });
}

function champ(texte, saisie, aide) {
  return el('label', { title: aide ?? '' }, texte, saisie);
}

// ---- L'image : celle d'un fichier, ou celle qu'on vient d'importer (f.image)

const rangee = f => donnees.images.find(i => i.nom === f.dessin);
const points = f => f.image?.points ?? rangee(f)?.points ?? Array.from({ length: 42 }, () => Array(48).fill(0));
const importation = () => Import.enCours(`monstres/${choisi()}`, points(fiche()));

// Une image qui sert aussi à un autre n'est pas remplacée : ce monstre en reçoit une à lui.
function partagee(f) {
  const autres = Object.entries(fiches()).filter(([cle, m]) => cle !== choisi() && m.dessin === f.dessin);
  return !rangee(f) || autres.length > 0 || rangee(f).genre === 'Portraits' && f.dessin !== choisi();
}

function nomLibre(code) {
  const pris = new Set([...donnees.monstres.dessins_pris, ...donnees.images.map(i => i.nom)]);
  let nom = code;
  for (let n = 2; pris.has(nom); n++) nom = `${code}_${n}`;
  return nom;
}

function garder(c) {
  const f = modifier(fiche()), nouvelle = f.image?.nouvelle ?? partagee(f);
  if (nouvelle && !f.image) f.dessin = nomLibre(choisi());
  f.decoupe = {};                   // celle de l'ancienne image
  f.image = { points: structuredClone(c.points), nouvelle, version: nouvelle ? null : rangee(f).version };
  avis('Image importée. Vérifie les repères, puis enregistre.');
}

export function touche(e) {
  if (importation()) Import.touche(importation(), e);
  else if (Decoupe.enCours(choisi())) Decoupe.touche(e);
}

// ---- La découpe va avec l'image

const decoupe = f => f.decoupe ?? donnees.monstres.decoupes[f.dessin] ?? {};

function ecranDecoupe(f) {
  const autres = Object.entries(fiches()).filter(([cle, m]) => cle !== choisi() && !f.image && m.dessin === f.dessin).map(([, m]) => m.nom);
  return Decoupe.ecran(points(f), f.membres, () => decoupe(fiche()), () => {
    const f = modifier(fiche());
    return f.decoupe = structuredClone(decoupe(f));
  }, autres.length ? `Cette image sert aussi à ${autres.join(', ')} : la découpe aussi.` : null);
}

function image(f) {
  const dessin = { points: points(f) };
  const k = 7, toile = el('canvas', { 'aria-label': 'Image et repères des parties' });
  const parties = Object.keys(f.membres), portrait = parties.every(p => !f.membres[p].place);
  const l = 2 * k, h = 3 * k / LARGEUR_POINT;
  const centre = ([x, y]) => [(x - .5) * l, (y - 1.5) * h];
  const tracer = () => {
    const c = peindre(toile, dessin.points, k);
    c.textAlign = 'center';
    c.textBaseline = 'middle';
    c.font = '700 13px system-ui';
    parties.forEach((p, n) => {
      if (!f.membres[p].place) return;
      const [x, y] = centre(f.membres[p].place);
      c.beginPath();
      c.arc(x, y, 11, 0, 7);
      c.fillStyle = '#b8450a';
      c.fill();
      c.strokeStyle = '#fff';
      c.lineWidth = 2;
      c.stroke();
      c.fillStyle = '#fff';
      c.fillText(n + 1, x, y + 1);
      c.font = '700 20px system-ui';
      c.lineWidth = 4;
      c.strokeStyle = '#000';
      const pointe = x + (f.membres[p].sens === '<' ? 20 : -20);
      c.strokeText(f.membres[p].sens, pointe, y + 1);
      c.fillText(f.membres[p].sens, pointe, y + 1);
      c.font = '700 13px system-ui';
    });
  };
  tracer();
  if (portrait) return toile;
  let prise = null;
  const position = e => {
    const r = toile.getBoundingClientRect();
    return [(e.clientX - r.left) / r.width * toile.width, (e.clientY - r.top) / r.height * toile.height];
  };
  toile.style.cursor = 'grab';
  toile.onpointerdown = e => {
    const [x, y] = position(e);
    const distance = p => Math.hypot(...centre(f.membres[p].place).map((v, i) => v - [x, y][i]));
    const proche = parties.filter(p => f.membres[p].place).sort((a, b) => distance(a) - distance(b))[0];
    if (distance(proche) > 24) return;
    f = modifier(f);
    prise = proche;
    toile.setPointerCapture(e.pointerId);
  };
  toile.onpointermove = e => {
    if (!prise) return;
    const [x, y] = position(e), borne = (v, min, max) => Math.max(min, Math.min(max, v));
    f.membres[prise].place = [borne(Math.floor(x / l) + 1, 1, dessin.points[0].length / 2 - 1),
      borne(Math.floor(y / h) + 2, 2, dessin.points.length / 3 + 1)];
    tracer();
  };
  toile.onpointerup = toile.onpointercancel = () => {
    if (prise) rafraichir();
    prise = null;
  };
  return toile;
}

// Ce qu'il laisse en mourant : chaque objet a sa chance
function tableButin(f) {
  const libres = donnees.objets.filter(o => !f.butin.some(([objet]) => objet === o.cle));
  return [el('h2', {}, 'Objets laissés en mourant'),
    f.butin.length ? el('table', {}, el('tr', {}, ...['Objet', 'Chance', ''].map(t => el('th', {}, t))),
      ...f.butin.map(([objet, chance], i) => el('tr', {},
        el('td', {}, liste(donnees.objets.filter(o => o.cle === objet || libres.includes(o)).map(o => [o.cle, o.nom]), objet,
          v => changer(f => { f.butin[i][0] = v; }, true), { 'aria-label': 'Objet laissé' })),
        el('td', {}, nombre(chance, 1, 100, (f, v) => { f.butin[i][1] = v; }, 'Chance'), ' %'),
        el('td', {}, el('button', { onclick: () => changer(f => { f.butin.splice(i, 1); }, true) }, 'Retirer'))))) : null,
    el('div', { className: 'outils' }, el('button', { disabled: f.butin.length > 2 || !libres.length,
      onclick: () => changer(f => { f.butin.push([libres[0].cle, 100]); }, true) }, 'Ajouter un objet')),
    el('p', { className: 'aide' }, 'À 100 %, il le laisse toujours : à garder pour ce qui ouvre une porte.')].filter(Boolean);
}

const PAR_DEFAUT = { tête: 'Tête', 'bras 1': 'Bras', 'bras 2': 'Bras 2', jambes: 'Jambes' };

// « Aile » brisée, « Crocs » brisés : une première idée, qu'on peut changer à côté
function accord(nom) {
  const mot = nom.toLowerCase().split(' ')[0];
  if (/^(bras|dos|corps)$/.test(mot)) return 'brisé';
  if (/^(main|queue|peau|dent)$/.test(mot)) return 'brisée';
  return /^(mains|dents)$/.test(mot) || mot.endsWith('es') ? 'brisées' : /[sx]$/.test(mot) ? 'brisés' : mot.endsWith('e') ? 'brisée' : 'brisé';
}

const PLACES = { tête: [12, 4], 'bras 1': [5, 8], 'bras 2': [18, 8], jambes: [12, 13] };
const EFFETS = [['tue', 'Il meurt'], ['surs', 'Tes coups réussissent tous'], ['rien', 'Rien de plus']];
const SENS = [['<', '<'], ['>', '>']];

function tableParties(f) {
  const absentes = donnees.monstres.parties.filter(p => !(p in f.membres));
  return [el('h2', {}, 'Parties du corps'),
    el('table', {}, el('tr', {}, ...['', 'Rôle', 'Nom', 'Accord', 'Vie', 'Défense', 'Si elle cède', 'Flèche', ''].map(t => el('th', {}, t))),
      ...Object.entries(f.membres).map(([p, m], n) => el('tr', {},
        el('td', {}, String(n + 1)), el('td', {}, p[0].toUpperCase() + p.slice(1)),
        el('td', {}, el('input', { type: 'text', value: m.nom, maxLength: 11, size: 11, 'aria-label': `Nom, ${p}`, onchange: e => changer(f => {
          const nom = e.target.value.trim();
          Object.assign(f.membres[p], { nom, brise: accord(nom) });
        }, true) })),
        el('td', {}, liste(donnees.monstres.brises.map(b => [b, b]), m.brise, v => changer(f => { f.membres[p].brise = v; }), { 'aria-label': `Accord, ${p}` })),
        el('td', {}, nombre(m.vie, 1, 999, (f, v) => { f.membres[p].vie = v; }, `Vie, ${p}`)),
        el('td', {}, nombre(m.defense, 0, 99, (f, v) => { f.membres[p].defense = v; }, `Défense, ${p}`)),
        el('td', {}, liste(EFFETS, m.effet, v => changer(f => { f.membres[p].effet = v; }), { 'aria-label': `Si elle cède, ${p}` })),
        el('td', {}, liste(SENS, m.sens, v => changer(f => { f.membres[p].sens = v; }, true), { 'aria-label': `Flèche, ${p}` })),
        el('td', {}, p !== 'corps' ? el('button', { onclick: () => changer(f => {
          delete f.membres[p];
          f.attaques = f.attaques.filter(a => a.partie !== p);
        }, true) }, 'Retirer') : '')))),
    el('div', { className: 'outils' }, ...absentes.map(p => el('button', { onclick: () => { changer(f => {
      const nom = PAR_DEFAUT[p];
      const place = f.membres.corps.place ? PLACES[p] : null;
      const effet = { tête: 'tue', jambes: 'surs' }[p] ?? 'rien';
      const membres = { ...f.membres, [p]: { nom, brise: accord(nom), vie: 25, defense: 0, effet, sens: '<', place } };
      f.membres = Object.fromEntries(donnees.monstres.parties.filter(q => q in membres).map(q => [q, membres[q]]));
    }, true); document.querySelector(`[aria-label="Nom, ${p}"]`).select(); } }, `Ajouter ${p}`))),
    el('p', { className: 'aide' }, 'Une partie qui cède emporte toujours ses attaques. La flèche montre au joueur ce qu\'il vise. Le nom se lit dans le journal : « Aile brisée. »')];
}

// Le niveau de torche dès lequel le joueur voit d'où vient le coup
const VISIBILITES = [['evidente', 'Torche faible'], ['normale', 'Torche moyenne'], ['discrete', 'Torche vive'], ['masquee', 'Jamais']];

function tableAttaques(f) {
  const parties = Object.entries(f.membres).map(([p, m], n) => [p, `${n + 1} ${m.nom}`]);
  return [el('h2', {}, 'Attaques'),
    el('table', {}, el('tr', {}, ...[`Annonce, après « ${f.pronom} »`, 'Vient de', 'Dégâts', 'Dure à arrêter', 'Fréquence', 'Le « ! »', ''].map(t => el('th', {}, t))),
      ...f.attaques.map((a, i) => el('tr', {},
        el('td', {}, el('input', { type: 'text', value: a.annonce, 'aria-label': 'Annonce',
          onchange: e => changer(f => { f.attaques[i].annonce = e.target.value.trim(); }) })),
        el('td', {}, liste(parties, a.partie, v => changer(f => { f.attaques[i].partie = v; }), { 'aria-label': 'Vient de' })),
        ...[['puissance', 1, 300, 'Dégâts'], ['difficulte', 0, 12, 'Dure à arrêter'], ['poids', 1, 9, 'Fréquence']].map(([c, min, max, nom]) =>
          el('td', {}, nombre(a[c], min, max, (f, v) => { f.attaques[i][c] = v; }, nom))),
        el('td', {}, liste(VISIBILITES, a.visibilite, v => changer(f => { f.attaques[i].visibilite = v; }), { 'aria-label': 'Visibilité' })),
        el('td', {}, el('button', { disabled: f.attaques.length < 2, onclick: () => changer(f => { f.attaques.splice(i, 1); }, true) }, 'Retirer'))))),
    el('div', { className: 'outils' }, el('button', { disabled: f.attaques.length > 7, onclick: () => changer(f => {
      f.attaques.push({ partie: 'corps', puissance: 20, difficulte: 3, poids: 1, visibilite: 'normale', annonce: 'se *jette* sur vous.' });
    }, true) }, 'Ajouter une attaque')),
    el('p', { className: 'aide' }, 'Le mot entre *étoiles* est mis en avant pendant le combat. Une fréquence de 2 revient deux fois plus souvent que 1. Le « ! » apparaît à partir de cette lumière.')];
}

export function afficher() {
  const nom = choisi(), f = fiche(), nouvelle = !(nom in fiches());
  const majuscule = t => t && t[0].toUpperCase() + t.slice(1);
  const enCours = importation(), vue = enCours && Import.vue(points(f));
  resultats = el('div');
  if (!enCours) essayer();
  const texte = (cle, max) => el('input', { value: f[cle], maxLength: max, size: max, 'aria-label': cle,
    onchange: e => changer(f => { f[cle] = e.target.value.trim(); }, true) });
  const coche = cle => el('input', { type: 'checkbox', checked: f[cle], onchange: e => changer(f => { f[cle] = e.target.checked; }) });
  return [
    menu([['Monstres', [...Object.entries(fiches()).map(([cle, m]) => [cle, majuscule(m.nom)]),
      ...nouvelle ? [[nom, majuscule(f.nom), 'nouveau']] : []]]],
    el('h2', {}, 'Nouveau, copié de celui-ci'),
    nouveau('Son nom', 'Créer', (code, saisi) => {
      if (code in fiches()) return avis('Ce monstre existe déjà.', true);
      const copie = structuredClone(f);
      if (copie.image) {             // pas encore enregistrée : chacun la sienne
        copie.dessin = nomLibre(code);
        Object.assign(copie.image, { nouvelle: true, version: null });
      }
      creer(code, { ...copie, nom: saisi, lettre: lettreLibre(), butin: [], parle: false, supprimable: true });
    }),
    nouvelle || f.supprimable ? el('p', {}, el('button', { onclick: () => {
      if (!confirm(`Supprimer « ${f.nom} » ?`)) return;
      if (nouvelle) supprimer('tout');
      else supprimer('supprimer', { cle: nom, version: donnees.monstres.version });
    } }, 'Supprimer ce monstre')) : null),
    enCours ? Import.ecran(enCours, vue, garder) : Decoupe.enCours(nom) ? ecranDecoupe(f) : el('div', {},
      el('div', { className: 'fiche' },
        el('div', {}, image(f), el('p', { className: 'aide' }, f.membres.corps.place ? 'Déplace les ronds sur les parties du corps.' : 'Un portrait n\'a pas de repères.'),
          f.membres.corps.place && Object.keys(f.membres).length > 1 ? el('p', {}, el('button', { onclick: () => Decoupe.ouvrir(nom) }, 'Découper les parties')) : null,
          ...Import.panneau(`monstres/${nom}`, points(f)),
          !f.image && partagee(f) ? el('p', { className: 'aide' }, 'L\'image actuelle sert aussi ailleurs : ce monstre aura la sienne.') : null),
        el('div', { className: 'champs' },
          champ('Nom', texte('nom', 12), 'Avec son article : « le loup »'),
          champ('Pronom', liste([['Il', 'Il'], ['Elle', 'Elle']], f.pronom, v => changer(f => { f.pronom = v; }, true))),
          champ('Lettre sur la carte', texte('lettre', 1)),
          champ('Image', liste([...donnees.images.filter(COMBATTANTS).map(i => [i.nom, i.titre]), ...f.image?.nouvelle ? [[f.dessin, 'Image importée']] : []],
            f.dessin, v => changer(f => { f.dessin = v; delete f.image; delete f.decoupe; }, true))),
          champ('Tête dure à toucher', nombre(f.esquive, 0, 10, (f, v) => { f.esquive = v; })),
          champ('Vitalité', nombre(f.vitalite, 1, 20, (f, v) => { f.vitalite = v; }), 'Plus elle est haute, plus le héros gagne en force à le frapper'),
          champ('Or laissé', nombre(f.or_, 0, 999, (f, v) => { f.or_ = v; })),
          champ('Voit le héros à', nombre(f.vue, 1, 15, (f, v) => { f.vue = v; }), 'En cases'),
          champ('Va et vient', coche('errant')))),
      ...tableButin(f), ...tableParties(f), ...tableAttaques(f)),
    enCours ? el('div', {}, ...vue.noeuds) : el('div', {}, el('h2', {}, 'Essai : 1000 combats par ligne'),
      el('p', {}, liste(Object.entries(donnees.equipements), equipement, v => { equipement = v; essayer(); }, { 'aria-label': 'Équipement du héros' })),
      resultats, el('p', { className: 'aide' }, 'Un héros neuf, sans potion. Il lève son bouclier contre les gros coups quand il lit bien les gestes. Relancé à chaque changement.'))];
}
