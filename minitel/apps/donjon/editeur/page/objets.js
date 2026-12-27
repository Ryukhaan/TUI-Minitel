// Les objets : potions, clés, armes et armures.
import { afficher as rafraichir, apres, avis, brouillon, choisi, creer, donnees, el, liste, menu, modifier,
  nouveau, ouvrir, supprimer } from './app.js';
import { peindre } from './images.js';

const demander = apres(250);
const GROUPES = [
  ['Potions et autres', f => !f.emplacement && !f.important], ['Clés', f => !f.emplacement && f.important],
  ['Main droite', f => f.emplacement === 'main droite'], ['Main gauche', f => f.emplacement === 'main gauche'],
  ['Tête, corps, jambes', f => ['tête', 'corps', 'jambes'].includes(f.emplacement)],
  ['Bagues et lampes', f => ['bague', 'lampe'].includes(f.emplacement)]];
const TRAITS = { attaque: '% de dégâts en plus', protection: '% de défense en plus', adresse: 'de dextérité en plus',
  discretion: 'cases : on vous remarque de moins loin', portee: 'cases éclairées en plus', sac: 'places de sac en plus' };
const NOMS_TRAITS = { attaque: 'Dégâts', protection: 'Défense', adresse: 'Dextérité', discretion: 'Discrétion', portee: 'Lumière', sac: 'Sac plus grand' };
const EFFETS = { soin: 'Rend de la vie', mana: 'Rend du mana', flamme: 'Donne une torche neuve' };
const NEUVE = { nom: 'Frapper', adresse: 0, facteur: 1, risque: 1, defense: 0, recharge: 3 };

const fiches = () => donnees.fiches_objets.fiches;
const fiche = () => brouillon() ?? fiches()[choisi()];
const majuscule = t => t[0].toUpperCase() + t.slice(1);

export const premier = () => Object.keys(fiches())[0];

function envoi({ ou, garder, copie, ...reste }) {
  return reste;
}

export function demande(nom, valeur) {
  return ['objet', { cle: nom, fiche: envoi(valeur), version: donnees.fiches_objets.version,
    copie: nom in fiches() ? null : valeur.copie }];
}

let resultats;

function changer(agir, tout = false) {
  agir(modifier(fiche()));
  if (tout) rafraichir();
  else verifier();
}

function verifier() {
  demander('verifier_objet', () => ({ fiche: envoi(fiche()) }), r => resultats.replaceChildren(
    ...r.erreurs.length ? [el('ul', { className: 'verifs' }, ...r.erreurs.map(t => el('li', { className: 'faute' }, `✗ ${t}`)))]
      : [el('pre', { className: 'minitel' }, [...r.detail, '', ...r.chiffres].join('\n')),
        el('p', { className: 'bien' }, "✓ Tout tient à l'écran.")]),
  erreur => resultats.replaceChildren(el('p', { className: 'faute' }, erreur.message)));
}

const champ = (texte, ...saisie) => el('label', {}, texte, el('span', {}, ...saisie));

function nombre(valeur, min, max, agir, nom, pas = 1) {
  return el('input', { type: 'number', min, max, step: pas, value: valeur, 'aria-label': nom, onchange: e => {
    const v = e.target.valueAsNumber;
    changer(f => agir(f, Number.isNaN(v) ? null : pas === 1 ? Math.round(v) : v));
  } });
}

function saisie(f, cle, max, large) {
  return el('input', { type: 'text', value: f[cle], maxLength: max, size: large, 'aria-label': cle,
    onchange: e => changer(f => { f[cle] = e.target.value.trim(); }) });
}

function emploi(f) {
  const choix = (cle, options, aide) => champ(aide, liste(options, f[cle], v => changer(f => { f[cle] = v; })));
  const coche = (cle, aide) => champ(aide, el('input', { type: 'checkbox', checked: f[cle], onchange: e => changer(f => { f[cle] = e.target.checked; }, true) }));
  return [el('h2', {}, "Quand on l'emploie"), el('div', { className: 'champs' },
    champ('Effet', liste([['', 'Rien : il ne s\'emploie pas'], ...donnees.fiches_objets.effets.map(e => [e, EFFETS[e] ?? e])], f.effet?.[0] ?? '',
      v => changer(f => { f.effet = v ? [v, v === 'flamme' ? 1 : 50] : null; f.consommable = !!v; }, true)),
    ...['soin', 'mana'].includes(f.effet?.[0]) ? [' ', nombre(f.effet[1], 1, 999, (f, v) => { f.effet[1] = v; }, 'Points rendus'), f.effet[0] === 'soin' ? ' PV' : ' PM'] : []),
    ...f.effet ? [champ("Dans l'aide", saisie(f, 'verbe', 21, 21)),
      choix('occasion', [['partout', 'Partout'], ['carte', 'Sur la carte'], ['combat', 'En combat']], "On s'en sert"),
      coche('consommable', 'Disparaît ensuite')] : [],
    coche('important', 'Clé ou objet important')),
  el('p', { className: 'aide' }, 'Un objet important ne prend pas de place dans le sac et ne se perd pas. Pour qu\'il ouvre une porte, choisis-le sur la porte, dans Cartes.')];
}

function genre(c) {
  return !c ? '' : c.defense ? 'defense' : c.facteur > 1 ? 'facteur' : 'adresse';
}

function equipement(f) {
  const main = f.emplacement.startsWith('main'), gauche = f.emplacement === 'main gauche', c = f.competence, g = genre(c);
  const arme = !gauche || g !== 'defense';
  const DEPART = { adresse: { adresse: 1 }, facteur: { facteur: 1.5, risque: 1.25 }, defense: { defense: 20 } };
  const regle = (cle, min, max, nom, pas) => nombre(c[cle], min, max, (f, v) => { f.competence[cle] = v; }, nom, pas);
  return [el('h2', {}, 'Équipement'), el('div', { className: 'champs' },
    champ('Se porte', liste(donnees.fiches_objets.emplacements.map(e => [e, majuscule(e)]), f.emplacement, v => changer(f => {
      f.emplacement = v;
      if (!v.startsWith('main')) Object.assign(f, { competence: null, puissance: [0, 0] });
      if (v === 'main droite' && f.competence?.defense) f.competence = null;
    }, true))),
    ...main ? [champ('Dégâts', nombre(f.puissance[0], 0, 200, (f, v) => { f.puissance[0] = v; }, 'Dégâts, au moins'), ' à ',
      nombre(f.puissance[1], 0, 200, (f, v) => { f.puissance[1] = v; }, 'Dégâts, au plus'))] : [],
    champ('Défense', nombre(f.defense, 0, 200, (f, v) => { f.defense = v; }, 'Défense')),
    champ('Trait', liste([['', 'Aucun'], ...donnees.fiches_objets.traits.map(t => [t, NOMS_TRAITS[t] ?? t])], f.trait?.[0] ?? '',
      v => changer(f => { f.trait = v ? [v, ['attaque', 'protection'].includes(v) ? 10 : 1] : null; }, true)),
    ...f.trait ? [' ', nombre(f.trait[1], 1, 100, (f, v) => { f.trait[1] = v; }, 'Force du trait'), ` ${TRAITS[f.trait[0]] ?? ''}`] : [])),
  el('p', { className: 'aide' }, 'Le trait agit tant qu\'on porte la pièce.'),
  ...!main ? [] : [el('h2', {}, `Compétence, touche ${gauche ? 'A' : 'E'}`), el('div', { className: 'champs' },
    champ('Effet', liste([['', gauche ? 'Aucun' : 'Coup simple'], ['adresse', 'Frappe, et arrête mieux les attaques'], ['facteur', 'Frappe plus fort, mais on s\'expose'],
      ...gauche ? [['defense', 'Protège au lieu de frapper']] : []], g,
    v => changer(f => { f.competence = v ? { ...NEUVE, nom: f.competence?.nom ?? (v === 'defense' ? 'Garder' : 'Frapper'), ...DEPART[v] } : null; }, true))),
    ...c ? [champ('Nom', el('input', { type: 'text', value: c.nom, maxLength: 8, size: 8, 'aria-label': 'Nom de la compétence',
      onchange: e => changer(f => { f.competence.nom = e.target.value.trim(); }) }))] : [],
    ...g === 'adresse' ? [champ('Dextérité en plus', regle('adresse', 1, 9, 'Dextérité en plus'))] : [],
    ...g === 'facteur' ? [champ('Dégâts donnés ×', regle('facteur', 1.1, 5, 'Dégâts donnés', .1)), champ('Dégâts reçus ×', regle('risque', 1, 5, 'Dégâts reçus', .05))] : [],
    ...g === 'defense' ? [champ('Défense ce tour-ci', regle('defense', 1, 200, 'Défense ce tour-ci')), champ('Sert un tour sur', regle('recharge', 1, 9, 'Un tour sur'))] : []),
  el('p', { className: 'aide' }, arme ? `On attaque avec ${gauche ? 'A' : 'E'} : chaque coup utilise cette compétence.${gauche && !f.puissance[1] ? ' Sans dégâts, cette pièce ne frappe pas.' : ''}`
    : 'Un bouclier : A protège, puis il faut attendre.')]];
}

function comparer(f) {
  const memes = Object.entries(fiches()).filter(([cle, m]) => cle !== choisi() && m.emplacement === f.emplacement);
  if (!memes.length) return [];
  const special = m => [m.trait && `+${m.trait[1]} ${NOMS_TRAITS[m.trait[0]].toLowerCase()}`,
    m.competence && `${m.competence.nom} : ${{ adresse: `dextérité +${m.competence.adresse}`, facteur: `donne × ${m.competence.facteur}, reçoit × ${m.competence.risque}`.replaceAll('.', ','),
      defense: `défense +${m.competence.defense}` }[genre(m.competence)]}`].filter(Boolean).join(' ; ') || '–';
  return [el('h2', {}, 'À côté des autres'), el('table', {}, el('tr', {}, ...['', 'Dégâts', 'Défense', 'Trait ou compétence', 'Prix'].map(t => el('th', {}, t))),
    ...[[choisi(), f], ...memes].map(([cle, m]) => el('tr', { className: cle === choisi() ? 'ici' : '' }, el('td', {}, m.nom),
      el('td', {}, m.puissance[1] ? m.puissance.join(' à ') : '–'), el('td', {}, String(m.defense || '–')), el('td', {}, special(m)), el('td', {}, m.prix ? `${m.prix} or` : '–'))))];
}

export function afficher() {
  const nom = choisi(), f = fiche(), nouvel = !(nom in fiches());
  const icone = donnees.images.find(i => i.nom === `icone_${nouvel ? f.copie : nom}`), toile = el('canvas', { 'aria-label': 'Icône' });
  if (icone) peindre(toile, icone.points, 14);
  resultats = el('div');
  verifier();
  const tous = [...Object.entries(fiches()).map(([cle, m]) => [cle, brouillon(cle) ?? m]), ...nouvel ? [[nom, f]] : []];
  return [
    menu(GROUPES.map(([titre, garde]) => [titre, tous.filter(([, m]) => garde(m)).map(([cle, m]) => [cle, m.nom || cle, cle in fiches() ? '' : 'nouveau'])]).filter(([, l]) => l.length),
      el('h2', {}, 'Nouveau, copié de celui-ci'),
      nouveau('Son nom', 'Créer', (code, saisi) => {
        if (code in fiches() || code === 'or') return avis('Cet objet existe déjà.', true);
        creer(code, { ...structuredClone(f), nom: saisi, ou: [], garder: null, copie: nouvel ? f.copie : nom });
      }),
      el('p', {}, el('button', { disabled: !nouvel && !!f.garder, title: f.garder ?? '', onclick: () => {
        if (!confirm(`Supprimer « ${f.nom} » ?`)) return;
        if (nouvel) supprimer('tout');
        else supprimer('supprimer_objet', { cle: nom, version: donnees.fiches_objets.version });
      } }, 'Supprimer cet objet'))),
    el('div', {}, el('div', { className: 'fiche' },
      el('div', {}, toile, el('p', {}, el('button', { disabled: nouvel, onclick: () => ouvrir('images', `icone_${nom}`) }, "Dessiner l'icône")),
        nouvel ? el('p', { className: 'aide' }, "Enregistre d'abord.") : null),
      el('div', { className: 'champs' }, champ('Nom', saisie(f, 'nom', 16, 16)), champ('En une phrase', saisie(f, 'phrase', 32, 26)),
        champ('Description', el('textarea', { value: f.detail, rows: 4, cols: 30, maxLength: 120, 'aria-label': 'Description',
          onchange: e => changer(f => { f.detail = e.target.value.replace(/\s+/g, ' ').trim(); }) })),
        champ('Prix', nombre(f.prix, 0, 999, (f, v) => { f.prix = v; }, 'Prix'), ' or ', el('small', {}, 'racheté moitié prix ; 0 : ne se vend pas')))),
    ...f.emplacement ? [...equipement(f), ...comparer(f)] : emploi(f)),
    el('div', {}, el('h2', {}, 'Dans le jeu, touche H'), resultats, el('h2', {}, 'Où on le trouve'),
      f.ou.length ? el('ul', { className: 'verifs' }, ...f.ou.map(t => el('li', {}, t)))
        : el('p', { className: 'aide' }, 'Nulle part encore. Mets-le dans un coffre (Cartes), ou fais-le laisser par un monstre (Monstres).'))];
}
