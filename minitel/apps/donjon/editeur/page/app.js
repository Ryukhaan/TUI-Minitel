// Ce que partagent les onglets : données, brouillons, annulation, enregistrement.
import * as images from './images.js';
import * as cartes from './cartes.js';
import * as monstres from './monstres.js';
import * as objets from './objets.js';

const ONGLETS = { images, cartes, monstres, objets };
const PAS_ANNULES = 200;
const $ = id => document.getElementById(id);

export let donnees;
let onglet = 'images';
const choix = {};                  // onglet : ce qu'on y regarde
const brouillons = {};             // « onglet/nom » : {valeur, avant, apres}
let enregistre = false;

export function el(balise, attributs = {}, ...enfants) {
  const e = document.createElement(balise);
  for (const [nom, valeur] of Object.entries(attributs)) {
    if (nom.startsWith('on')) e.addEventListener(nom.slice(2), valeur);
    else if (nom in e && nom !== 'list') e[nom] = valeur;
    else if (valeur !== null && valeur !== false) e.setAttribute(nom, valeur);
  }
  e.append(...enfants.filter(enfant => enfant !== null && enfant !== undefined));
  return e;
}

export function liste(options, valeur, change, attributs = {}) {
  const s = el('select', { ...attributs, onchange: () => change(s.value) },
    ...options.map(([v, texte]) => el('option', { value: v }, texte)));
  s.value = valeur;
  return s;
}

export async function api(action, demande) {
  let reponse;
  try {
    reponse = await fetch('/api/' + action, demande && {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(demande) });
  } catch {
    throw new Error("L'éditeur ne répond plus : relance « python main.py --editeur ». Tes changements restent dans cette page.");
  }
  const contenu = await reponse.json();
  if (!reponse.ok) throw new Error(contenu.erreurs.join(' '));
  return contenu;
}

// Une demande lancée un peu après le dernier changement ; seule la dernière réponse compte.
export function apres(delai) {
  let attente, numero = 0;
  return (action, demande, recevoir, echouer) => {
    clearTimeout(attente);
    const moi = ++numero;
    attente = setTimeout(async () => {
      try {
        const contenu = await api(action, demande());
        if (moi === numero) recevoir(contenu);
      } catch (erreur) {
        if (moi === numero) echouer(erreur);
      }
    }, delai);
  };
}

export function avis(texte, erreur = false) {
  $('avis').textContent = texte;
  $('avis').className = erreur ? 'erreur' : '';
}

// ---- Brouillons

const cle = nom => `${onglet}/${nom}`;

export function choisi() {
  return choix[onglet];
}

export function brouillon(nom = choisi()) {
  return brouillons[cle(nom)]?.valeur;
}

export const change = nom => cle(nom) in brouillons;

// À appeler avant de modifier : garde de quoi annuler, et rend la copie à modifier.
export function modifier(original) {
  const b = brouillons[cle(choisi())] ??= { valeur: structuredClone(original), avant: [], apres: [] };
  b.avant.push(structuredClone(b.valeur));
  if (b.avant.length > PAS_ANNULES) b.avant.shift();
  b.apres = [];
  boutons();
  return b.valeur;
}

export function creer(nom, valeur) {
  brouillons[cle(nom)] = { valeur, avant: [], apres: [] };
  choisir(nom);
}

export function oublier(nom = choisi()) {
  delete brouillons[cle(nom)];
}

function deplacer(de, vers) {
  const b = brouillons[cle(choisi())];
  if (!b?.[de].length) return;
  b[vers].push(b.valeur);
  b.valeur = b[de].pop();
  avis('');
  afficher();
}

export function choisir(nom) {
  choix[onglet] = nom;
  avis('');
  afficher();
}

export function ouvrir(ou, nom) {
  onglet = ou;
  choisir(nom);
}

function boutons() {
  const b = brouillons[cle(choisi())];
  $('annuler').disabled = !b?.avant.length;
  $('retablir').disabled = !b?.apres.length;
  $('enregistrer').disabled = !b || enregistre;
}

// ---- Écran

export function menu(groupes, ...suite) {
  return el('div', { className: 'liste' }, ...groupes.flatMap(([titre, lignes]) => [
    el('h2', {}, titre),
    ...lignes.map(([nom, texte, note]) => el('button', {
      onclick: () => choisir(nom), 'aria-current': nom === choisi() ? 'true' : null,
    }, texte, change(nom) ? ' •' : '', note ? el('small', {}, ` (${note})`) : null))]), ...suite);
}

export function nouveau(titre, bouton, creation, maxLength = 16) {
  const champ = el('input', { placeholder: titre, 'aria-label': titre, maxLength });
  return el('form', { onsubmit: e => {
    e.preventDefault();
    const nom = champ.value.trim();
    const code = nom.normalize('NFD').replace(/[^a-zA-Z0-9]+/g, m => /^[\u0300-\u036f]+$/.test(m) ? '' : '_')
      .toLowerCase().replace(/^_+|_+$/g, '');
    if (!/^[a-z]/.test(code)) return avis('Commence le nom par une lettre.', true);
    creation(code, nom);
  } }, champ, el('button', {}, bouton));
}

export function afficher() {
  for (const bouton of $('onglets').children) {
    if (bouton.dataset.onglet === onglet) bouton.setAttribute('aria-current', 'page');
    else bouton.removeAttribute('aria-current');
  }
  choix[onglet] ??= ONGLETS[onglet].premier();
  $('ecran').dataset.onglet = onglet;
  $('ecran').replaceChildren(...ONGLETS[onglet].afficher());
  boutons();
}

async function enregistrer() {
  if (!brouillon() || enregistre) return;
  const [ou, nom, module] = [onglet, choisi(), ONGLETS[onglet]];
  enregistre = true;
  boutons();
  avis('Enregistrement…');
  try {
    donnees = await api(...module.demande(nom, brouillon()));
    delete brouillons[`${ou}/${nom}`];
    avis('Enregistré. Relance le jeu pour le voir.');
  } catch (erreur) {
    avis(erreur.message, true);
  }
  enregistre = false;
  afficher();
}

export async function supprimer(action, demande) {
  try {
    donnees = await api(action, demande);
    oublier();
    choix[onglet] = undefined;
    avis('Supprimé.');
  } catch (erreur) {
    avis(erreur.message, true);
  }
  afficher();
}

$('onglets').addEventListener('click', e => {
  if (!e.target.dataset.onglet) return;
  onglet = e.target.dataset.onglet;
  avis('');
  afficher();
});
$('annuler').addEventListener('click', () => deplacer('avant', 'apres'));
$('retablir').addEventListener('click', () => deplacer('apres', 'avant'));
$('enregistrer').addEventListener('click', enregistrer);
addEventListener('keydown', e => {
  const texte = e.target.matches('input:not([type=checkbox]), select, textarea');
  if (e.metaKey || e.ctrlKey) {
    if (e.key === 's') { e.preventDefault(); document.activeElement.blur(); enregistrer(); }
    if (e.key.toLowerCase() === 'z' && !texte) {
      e.preventDefault();
      e.shiftKey ? deplacer('apres', 'avant') : deplacer('avant', 'apres');
    }
  } else if (!texte && !e.altKey) ONGLETS[onglet].touche?.(e);
});
addEventListener('beforeunload', e => {
  if (Object.keys(brouillons).length) e.preventDefault();
});

try {
  donnees = await api('tout');
  afficher();
} catch (erreur) {
  avis(erreur.message, true);
}
