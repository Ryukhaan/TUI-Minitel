#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests de l'éditeur du jeu, sur une copie de contenu/ :
python -m unittest minitel.test.testediteur"""

import base64
import http.client
import io
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from minitel.apps.donjon.contenu.monde import MONDE
from minitel.apps.donjon.contenu.objets import OBJETS
from minitel.apps.donjon.contenu.personnages import BETE, OMBRE
from minitel.apps.donjon.editeur import cartes, fichiers, images, monstres, objets, serveur
from minitel.apps.donjon.editeur.fichiers import Conflit, Refus


class SurCopie(unittest.TestCase):

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.contenu = Path(dossier.name) / 'contenu'
        self.copies = Path(dossier.name) / 'copies'
        shutil.copytree(fichiers.CONTENU, self.contenu)
        for nom, valeur in (('CONTENU', self.contenu), ('COPIES', self.copies)):
            patch = mock.patch.object(fichiers, nom, valeur)
            patch.start()
            self.addCleanup(patch.stop)

    def lire(self, nom):
        return (self.contenu / nom).read_text(encoding='utf8')

    def photo(self):
        return {f.relative_to(self.contenu): f.read_bytes()
                for f in self.contenu.rglob('*') if f.is_file()}


class TestFichiers(SurCopie):

    def test_deux_fichiers_de_meme_nom(self):
        """Le plan et le contenu d'une zone ne se mélangent pas."""
        a, b = fichiers.chemin('zones', 'ferme.txt'), fichiers.chemin('zones', 'ferme.json')
        avant = a.read_bytes()
        fichiers.ecrire({a: 'plan', b: 'contenu'})
        self.assertEqual((a.read_text(), b.read_text()), ('plan', 'contenu'))
        # Seul l'état d'origine est gardé, même après deux écritures
        fichiers.ecrire({a: 'encore'})
        self.assertEqual((self.copies / 'zones' / 'ferme.txt').read_bytes(), avant)
        self.assertFalse(list(self.contenu.rglob('*.tmp')))

    def test_changer_un_texte(self):
        source = self.lire('langues/fr.ini')
        change = fichiers.changer_texte(source, 'personnage.loup', 'nom', 'le vieux loup')
        ecarts = [(a, b) for a, b in zip(source.splitlines(), change.splitlines()) if a != b]
        self.assertEqual(ecarts, [('nom = le loup', 'nom = le vieux loup')])
        (self.contenu / 'langues' / 'fr.ini').write_text(
            fichiers.changer_texte(change, 'personnage.ogre', 'nom', "l'ogre"), encoding='utf8')
        textes = fichiers.lire_textes()
        self.assertEqual(textes['personnage.ogre']['nom'], "l'ogre")
        self.assertEqual(textes['personnage.loup']['nom'], 'le vieux loup')

    def test_texte_sur_plusieurs_lignes(self):
        source = '[a]\nx = un\n  deux\ny = trois\n\n# note\n[b]\nz = 1\n'
        self.assertEqual(fichiers.changer_texte(source, 'a', 'x', 'neuf'),
                         '[a]\nx = neuf\ny = trois\n\n# note\n[b]\nz = 1\n')
        self.assertEqual(fichiers.changer_texte(source, 'a', 'w', 'neuf'),
                         '[a]\nx = un\n  deux\ny = trois\nw = neuf\n\n# note\n[b]\nz = 1\n')


class TestImages(SurCopie):

    def test_tout_se_reenregistre_a_l_identique(self):
        avant = self.photo()
        for fiche in images.lister():
            if fiche['existe']:
                images.enregistrer(fiche['nom'], fiche['points'], fiche['version'])
        self.assertEqual(self.photo(), avant)

    def test_portrait_manquant_puis_dessine(self):
        fiche = next(f for f in images.lister() if f['nom'] == 'guerisseur')
        images.enregistrer('guerisseur', [[3] * 32] * 42, fiche['version'])
        self.assertEqual(self.lire('dessins/guerisseur.txt'), ('3' * 32 + '\n') * 42)

    def test_refus(self):
        fiche = next(f for f in images.lister() if f['nom'] == 'maire')
        avant = self.photo()
        for nom, points, nouvelle in (('maire', [[0] * 30] * 42, False), ('maire', [[8] * 32] * 42, False),
                                      ('../fr', [[0] * 48] * 42, True), ('inconnue', [[0] * 48] * 42, False),
                                      ('maire', [[0] * 48] * 42, True), ('titre', [[0] * 48] * 42, True)):
            with self.assertRaises(Refus, msg=nom):
                images.enregistrer(nom, points, fiche['version'], nouvelle)
        self.assertEqual(self.photo(), avant)
        # Modifié ailleurs entre-temps
        images.enregistrer('maire', [[1] * 32] * 42, fiche['version'])
        with self.assertRaises(Conflit):
            images.enregistrer('maire', fiche['points'], fiche['version'])

    def test_apercu(self):
        points = [[0, 7] * 2 for _ in range(3)]
        self.assertEqual(images.apercu(points)['points'], points)
        self.assertEqual(images.apercu(points)['simplifiees'], [])
        points[0][2] = 4
        apercu = images.apercu(points)
        self.assertEqual(apercu['simplifiees'], [[1, 0]])
        self.assertEqual(len({g for r in apercu['points'] for g in r[2:]}), 2)

    def test_importer(self):
        def donnees(image):
            flux = io.BytesIO()
            image.save(flux, 'PNG')
            return base64.b64encode(flux.getvalue()).decode()
        # Un cadre à la taille du dessin : chaque gris est repris tel quel, où qu'il soit
        exacte = Image.new('L', (64, 64))
        exacte.putdata([images.NIVEAUX[(x + 3 * y) % 8] for y in range(64) for x in range(64)])
        for x0, y0 in ((0, 0), (20, 13)):
            self.assertEqual(images.importer(donnees(exacte), 32, 42, [x0, y0, 32, 42]),
                             [[(x + x0 + 3 * (y + y0)) % 8 for x in range(32)] for y in range(42)])
        # Un point sur deux, sans mélange
        double = exacte.resize((128, 128), Image.Resampling.NEAREST)
        self.assertEqual(images.importer(donnees(double), 32, 42, [40, 26, 64, 84]),
                         images.importer(donnees(exacte), 32, 42, [20, 13, 32, 42]))
        # Hors de l'image, du noir
        blanche = donnees(Image.new('RGBA', (48, 42), 'white'))
        self.assertEqual(images.importer(blanche, 48, 42, [-24, 0, 48, 42]), [[0] * 24 + [7] * 24] * 42)
        for fausse, cadre in ((blanche, [0, 0, 0, 5]), (blanche, [0, 0, 10 ** 6, 5]), (blanche, [0, 0, 1.5, 5]),
                              (base64.b64encode(b'du texte').decode(), [0, 0, 48, 42])):
            with self.assertRaises(Refus):
                images.importer(fausse, 48, 42, cadre)


class TestCartes(SurCopie):

    def setUp(self):
        super().setUp()
        fiches = fichiers.lire_json('monstres.json')        # de quoi ouvrir la grange
        fiches['goule']['butin'] = [['cle_grange', 100]]
        fichiers.chemin('monstres.json').write_text(fichiers.en_json(fiches), encoding='utf8')
        monde = cartes.lister()
        self.version = monde['version']
        self.zones = {z['nom']: {cle: z[cle] for cle in cartes.CHAMPS} for z in monde['zones']}

    def verifier(self):
        return cartes.verifier(list(self.zones.values()))

    def textes(self, genre):
        return ' '.join(p['texte'] for p in self.verifier()[genre])

    def enregistrer(self):
        cartes.enregistrer(list(self.zones.values()), self.version)

    def peindre(self, nom, x, y, signe):
        rangee = self.zones[nom]['plan'][y]
        self.zones[nom]['plan'][y] = rangee[:x] + signe + rangee[x + 1:]

    def trouver(self, nom, signe):
        return next((rangee.index(signe), y) for y, rangee in enumerate(self.zones[nom]['plan'])
                    if signe in rangee)

    def test_le_monde_du_jeu_est_correct(self):
        avant = self.photo()
        self.assertFalse(self.verifier()['erreurs'])
        self.enregistrer()
        self.assertEqual(self.photo(), avant, 'réenregistrer ne change rien')

    def test_erreurs(self):
        x, y = self.trouver('ferme', '.')
        for signe, attendu in (('z', "n'existe pas"), ('g', "n'existe pas"), ('@', 'et un seul'),
                               ('C', 'Chaque coffre'), ('P', 'Chaque personnage')):
            avant = list(self.zones['ferme']['plan'])
            self.peindre('ferme', x, y, signe)
            self.assertIn(attendu, self.textes('erreurs'), signe)
            with self.assertRaises(Refus):
                self.enregistrer()
            self.zones['ferme']['plan'] = avant
        self.zones['village']['plan'] = [r.replace('H', '.') for r in self.zones['village']['plan']]
        self.assertIn('habitant à venir', self.textes('erreurs'), 'le guérisseur ne saurait où aller')

    def test_demandes_illisibles(self):
        ferme = self.zones['ferme']
        for champ, valeur in (('plan', ferme['plan'][1:]), ('plan', ['#' * 39] * 14), ('plan', []),
                              ('plan', [' ' * 40] * 14), ('plan', [' ' + '#' * 39] * 14),
                              ('titre', 3), ('arbres', 1), ('place', [1, 5]), ('place', [1, 5.5, 0]), ('place', [1, 5, 9])):
            avant, ferme[champ] = ferme[champ], valeur
            with self.assertRaises(Refus, msg=(champ, valeur)):
                self.verifier()
            ferme[champ] = avant

    def test_deplacer_une_zone(self):
        """Seule sa place change ; ce qui ne se raccorde plus est signalé."""
        avant = self.photo()
        for z in self.zones.values():          # tout le monde ensemble : rien ne se défait
            z['place'] = [z['place'][0] + 2, z['place'][1] - 1, z['place'][2]]
        self.assertFalse(self.verifier()['alertes'])
        self.zones['grotte']['place'][0] += 9
        alertes = self.textes('alertes')
        self.assertIn('pas d\'autre bout', alertes)
        self.assertIn("jusqu'ici", alertes)
        self.enregistrer()
        apres = self.photo()
        self.assertEqual({f.name for f in apres if apres[f] != avant[f]}, {'monde.json'})
        with self.assertRaises(Conflit):
            self.enregistrer()

    def test_deux_zones_au_meme_endroit(self):
        self.zones['ferme']['place'] = list(self.zones['village']['place'])
        self.assertIn('même endroit', self.textes('erreurs'))

    def test_agrandir_une_zone(self):
        ferme = self.zones['ferme']
        ferme['plan'] = ['#' * 40] * 14 + ferme['plan']      # un écran de plus, au-dessus
        ferme['place'][1] -= 1
        self.assertFalse(self.verifier()['erreurs'] + self.verifier()['alertes'])
        self.enregistrer()
        z = next(z for z in cartes.lister()['zones'] if z['nom'] == 'ferme')
        self.assertEqual((z['plan'], z['place']), (ferme['plan'], ferme['place']))

    def ajouter(self, nom, titre, place, **reste):
        self.zones[nom] = {'nom': nom, 'titre': titre, 'arbres': False, 'village': False, 'place': place,
                           'plan': ['#' * 40] * 14, 'coffres': [], 'personnages': [], 'cles': [], **reste}

    def test_creer_des_zones_a_d_autres_niveaux(self):
        avant = self.photo()
        self.ajouter('puits', 'Le puits scellé', [20, 20, -2])
        self.ajouter('tour', 'Tour', [20, 20, 1], arbres=True, village=True)
        self.assertFalse(self.verifier()['erreurs'])
        self.enregistrer()
        apres = self.photo()
        self.assertEqual({f.name for f in apres if apres[f] != avant.get(f)},
                         {'monde.json', 'fr.ini', 'puits.txt', 'puits.json', 'tour.txt', 'tour.json'})
        self.assertEqual(fichiers.lire_textes()['lieu.puits']['nom'], 'LE PUITS SCELLE')
        fiches = fichiers.lire_json('monde.json')
        self.assertEqual(fiches['puits'], {'place': [20, 20, -2], 'lieux': {'.': {'texte': 'puits'}}})
        self.assertEqual(fiches['tour'], {'place': [20, 20, 1], 'sombre': False, 'arbres': True, 'abri': True,
                                          'lieux': {'.': {'texte': 'tour'}}})
        # Et on la supprime : il n'en reste rien
        self.version = cartes.lister()['version']
        del self.zones['puits'], self.zones['tour']
        self.enregistrer()
        self.assertEqual(self.photo(), avant)

    def test_la_mer_reste_la_mer(self):
        zone = {'place': [0, 0, 0], 'arbres': False, 'village': False}
        self.assertTrue(cartes._fiche({'mer': True, 'lieux': {}}, zone)['mer'])
        self.assertNotIn('mer', cartes._fiche({'lieux': {}}, zone))

    def test_renommer_et_regler(self):
        self.zones['ferme'].update(titre='Vieux moulin', arbres=False, village=True)
        self.enregistrer()
        z = next(z for z in cartes.lister()['zones'] if z['nom'] == 'ferme')
        self.assertEqual((z['titre'], z['arbres'], z['village']), ('Vieux moulin', False, True))
        self.assertIn('arrivee', fichiers.lire_textes()['lieu.ferme'])

    def test_noms_de_zone_refuses(self):
        for titre in ('', '  ', 'x' * 20, 'Tour → nord'):
            self.zones['ferme']['titre'] = titre
            self.assertIn("nom d'une zone", self.textes('erreurs'), titre)
        self.zones['ferme']['titre'] = 'La ferme'
        self.ajouter('crypte', 'Crypte', [20, 20, 0])         # déjà le nom d'un sol des catacombes
        with self.assertRaises(Refus):
            self.enregistrer()
        for nom in ('../ailleurs', 'A', ''):
            self.zones['crypte']['nom'] = nom
            with self.assertRaises(Refus):
                self.verifier()

    def test_le_depart_se_place_dans_n_importe_quelle_zone(self):
        x, y = self.trouver('village', '@')
        self.peindre('village', x, y, '.')
        self.assertIn('Il faut un départ', self.textes('erreurs'))
        self.peindre('ferme', *self.trouver('ferme', '.'), '@')
        self.assertFalse(self.verifier()['erreurs'])

    def porte_ouvrable(self, objet):
        self.zones['ferme']['cles'] = [objet]
        return self.textes('alertes')

    def test_portes(self):
        self.assertNotIn('porte', self.textes('alertes'))
        self.assertNotIn('porte', self.porte_ouvrable('potion'), 'le héros en a une au départ')
        self.assertNotIn('porte', self.porte_ouvrable('bouclier'), "l'armurier en vend")
        self.porte_ouvrable('')
        self.assertIn("Choisis l'objet", self.textes('erreurs'))
        self.porte_ouvrable('cle_grange')
        for chance, attendu in ((30, 'peut ne jamais tomber'), (None, 'nulle part')):
            fiches = fichiers.lire_json('monstres.json')
            fiches['goule']['butin'] = [['cle_grange', chance]] if chance else []
            fichiers.ecrire({fichiers.chemin('monstres.json'): fichiers.en_json(fiches)})
            self.assertIn(attendu, self.textes('alertes'))
        x, y = self.trouver('ferme', '.')
        self.peindre('ferme', x, y, 'k')
        self.assertIn('demander un objet', self.textes('erreurs'))


class TestMonstres(SurCopie):

    def fiche(self, cle):
        tout = monstres.lister()
        return tout['fiches'][cle], tout['version']

    def test_reenregistrer_ne_change_rien(self):
        avant = self.photo()
        for cle in monstres.lister()['fiches']:
            fiche, version = self.fiche(cle)
            self.assertFalse(monstres.verifier(cle, fiche), cle)
            monstres.enregistrer(cle, fiche, version)
        self.assertEqual(self.photo(), avant)

    def test_annonces(self):
        """Réécrire celle d'un monstre ne change pas celle des autres."""
        fiche, version = self.fiche('loup')
        fiche['attaques'][0]['annonce'] = 'grogne *fort*.'
        monstres.enregistrer('loup_gris', {**fiche, 'nom': 'le loup gris', 'lettre': 'Z'}, version, True)
        self.assertEqual(self.fiche('loup')[0]['attaques'][0]['annonce'], 'montre les *crocs*.')
        self.assertEqual(self.fiche('loup_gris')[0]['attaques'][0]['annonce'], 'grogne *fort*.')
        self.assertEqual(fichiers.lire_json('monstres.json')['loup_gris']['famille'], BETE)
        # La sienne se réécrit sur place
        fiche, version = self.fiche('loup_gris')
        fiche['attaques'][0]['annonce'] = 'grogne *encore*.'
        monstres.enregistrer('loup_gris', fiche, version)
        self.assertEqual([n for n in fichiers.lire_textes()['annonce'] if n.startswith('loup_gris')],
                         ['loup_gris_1'])
        monstres.supprimer('loup_gris', monstres.lister()['version'])
        self.assertNotIn('loup_gris', monstres.lister()['fiches'])

    def test_copie_d_un_habitant(self):
        fiche, version = self.fiche('luna')
        monstres.enregistrer('voleur', {**fiche, 'nom': 'le voleur', 'lettre': 'V'}, version, True)
        self.assertEqual(fichiers.lire_json('monstres.json')['voleur']['famille'], OMBRE)

    def test_image_importee(self):
        """L'image et la fiche s'enregistrent ensemble, ou pas du tout."""
        def image(nom):
            return next(i for i in images.lister() if i['nom'] == nom)
        gris = [[3] * 48 for _ in range(42)]
        loup = image('loup')
        # Une copie du loup reçoit la sienne
        fiche, version = self.fiche('loup')
        neuve = {**fiche, 'nom': 'le loup gris', 'lettre': 'Z', 'dessin': 'loup_gris',
                 'image': {'points': gris, 'version': None, 'nouvelle': True}}
        self.assertFalse(monstres.verifier('loup_gris', neuve))
        self.assertTrue(monstres.simuler('loup_gris', neuve, combats=20))
        monstres.enregistrer('loup_gris', neuve, version, True)
        self.assertEqual(image('loup_gris')['points'], gris)
        self.assertEqual(image('loup'), loup)
        self.assertNotIn('image', fichiers.lire_json('monstres.json')['loup_gris'])
        # Le loup change la sienne
        fiche, version = self.fiche('loup')
        fiche['image'] = {'points': gris, 'version': loup['version'], 'nouvelle': False}
        monstres.enregistrer('loup', fiche, version)
        self.assertEqual(image('loup')['points'], gris)
        # Rien n'est écrit si l'un des deux est refusé
        fiche, version = self.fiche('loup')
        avant = self.photo()
        for change in ({'image': {'points': gris, 'version': loup['version'], 'nouvelle': False}},
                       {'image': {'points': gris, 'version': None, 'nouvelle': True}},
                       {'image': {'points': gris[:39], 'version': image('loup')['version']}},
                       {'image': {'points': [], 'version': None}},
                       {'image': {'points': gris, 'version': image('loup')['version']}, 'nom': ''}):
            with self.assertRaises(Refus):
                monstres.enregistrer('loup', {**fiche, **change}, version)
        self.assertEqual(self.photo(), avant)

    def test_on_garde_ceux_qui_servent(self):
        for cle in ('loup', 'goule', 'luna'):
            with self.assertRaises(Refus, msg=cle):
                monstres.supprimer(cle, monstres.lister()['version'])

    def test_erreurs(self):
        def essayer(changer):
            fiche, version = self.fiche('goule')
            changer(fiche)
            self.assertTrue(monstres.verifier('goule', fiche))
            with self.assertRaises(Refus):
                monstres.enregistrer('goule', fiche, version)
        for changer in (lambda f: f.update(nom=''), lambda f: f.update(nom='x' * 17),
                        lambda f: f.update(lettre='W'), lambda f: f.update(lettre='é'),
                        lambda f: f.update(dessin='../zones/ferme'), lambda f: f.update(butin=[['tresor', 50]]), lambda f: f.update(butin=[['potion', 0]]),
                        lambda f: f['membres'].pop('corps'), lambda f: f.update(attaques=[]),
                        lambda f: f['membres']['corps'].update(vie=0),
                        lambda f: f['membres']['corps'].update(nom=''),
                        lambda f: f['membres']['corps'].update(nom='x' * 12),
                        lambda f: f['membres']['corps'].update(nom='tête'),
                        lambda f: f['membres']['corps'].update(brise='cassé'),
                        lambda f: f['membres']['corps'].update(sens='v'),
                        lambda f: [m.update(effet='rien') for m in f['membres'].values()],
                        lambda f: f['membres']['corps'].update(place=[40, 9]),
                        lambda f: f['attaques'][0].update(partie='aile'),
                        lambda f: f['attaques'][0].update(puissance=None),
                        lambda f: f['attaques'][0].update(annonce='sourit.'),
                        lambda f: f['attaques'][0].update(annonce='*sourit* {nom}.'),
                        lambda f: f['attaques'][0].update(annonce='*sourit* ' + 'x' * 30)):
            essayer(changer)

    def test_decouper(self):
        fiche, version = self.fiche('loup')
        fichier = self.contenu / 'dessins' / 'decoupes' / 'loup_jambes.txt'
        tete = fichier.with_name('loup_tete.txt')
        fiche['decoupe'] = {'jambes': ['.' * 48] * 41 + ['0' * 48], 'tête': ['.' * 48] * 42}
        monstres.enregistrer('loup', fiche, version)
        self.assertEqual(fichier.read_text().split(), fiche['decoupe']['jambes'])
        self.assertFalse(tete.exists(), 'rien de peint')
        self.assertEqual(list(monstres.lister()['decoupes']['loup']), ['jambes'])
        with self.assertRaises(Conflit):
            monstres.enregistrer('loup', fiche, version)
        # Sans y toucher, elle reste
        del fiche['decoupe']
        monstres.enregistrer('loup', fiche, monstres.lister()['version'])
        self.assertTrue(fichier.exists())
        avant = self.photo()
        for fausse in ({'corps': ['.' * 48] * 42}, {'jambes': ['.' * 48]}, {'jambes': ['9' * 48] * 42}):
            with self.assertRaises(Refus):
                monstres.enregistrer('loup', {**fiche, 'decoupe': fausse}, monstres.lister()['version'])
        self.assertEqual(self.photo(), avant)

    def test_nommer_une_partie(self):
        avant = fichiers.lire_textes()
        goule = self.fiche('goule')[0]['membres']
        fiche, version = self.fiche('loup')
        ancien = dict(fiche['membres']['jambes'])          # « Pattes », comme la goule
        fiche['membres']['jambes'].update(nom='Queue à dards', brise='brisée')
        with self.assertRaises(Refus):
            monstres.enregistrer('loup', fiche, version)
        fiche['membres']['jambes']['nom'] = 'Dard'
        self.assertTrue(monstres.simuler('loup', fiche, combats=5))
        monstres.enregistrer('loup', fiche, version)
        self.assertEqual(self.fiche('loup')[0]['membres'], fiche['membres'])
        self.assertEqual(self.fiche('goule')[0]['membres'], goule)
        self.assertEqual(fichiers.lire_textes()['membre.dard']['brise'], 'brisée')
        # Un nom qui ne sert plus s'en va
        fiche['membres']['jambes'] = ancien
        monstres.enregistrer('loup', fiche, monstres.lister()['version'])
        self.assertEqual(fichiers.lire_textes(), avant)

    def test_parties_et_fleche(self):
        fiche, version = self.fiche('loup')
        for partie in ('tête', 'bras 1', 'jambes'):
            del fiche['membres'][partie]
        fiche['membres']['corps']['sens'] = '>'
        fiche['attaques'] = [{**fiche['attaques'][0], 'partie': 'corps'}]
        self.assertTrue(all(r['tours'] for r in monstres.simuler('loup', fiche, combats=20)))
        monstres.enregistrer('loup', fiche, version)
        relue, _ = self.fiche('loup')
        self.assertEqual(relue['membres'], fiche['membres'])
        # Ce qui est habituel ne s'écrit pas
        ecrite = fichiers.lire_json('monstres.json')['loup']['membres']['corps']
        self.assertEqual((ecrite.get('sens'), 'effet' in ecrite), ('>', False))

    def test_essai(self):
        fiche, _ = self.fiche('goule')
        corps, gestes, tete = monstres.simuler('goule', fiche, combats=300)
        for resultat in (corps, gestes, tete):
            self.assertTrue(0 <= resultat['victoires'] <= 100 and resultat['tours'] > 0)
        self.assertEqual(monstres.simuler('goule', fiche, combats=300), [corps, gestes, tete], 'reproductible')
        fiche['membres']['corps']['vie'] = 400
        self.assertLess(monstres.simuler('goule', fiche, combats=300)[0]['victoires'], corps['victoires'])


class TestObjets(SurCopie):

    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(OBJETS)       # l'éditeur les met à jour en mémoire
        patch.start()
        self.addCleanup(patch.stop)

    def fiche(self, cle):
        return {champ: valeur for champ, valeur in objets.lister()['fiches'][cle].items() if champ in objets.CHAMPS}

    def enregistrer(self, cle, fiche, copie=None):
        objets.enregistrer(cle, fiche, objets.lister()['version'], copie)

    def test_reenregistrer_ne_change_rien(self):
        avant, connus = self.photo(), dict(OBJETS)
        for cle in connus:
            self.enregistrer(cle, self.fiche(cle))
        self.assertEqual(self.photo(), avant)
        self.assertEqual(OBJETS, connus)

    def test_creer_puis_supprimer(self):
        avant = self.photo()
        dague = {**self.fiche('epee'), 'nom': 'Dague', 'emplacement': 'main gauche', 'puissance': [2, 4]}
        dague['competence'] = {**dague['competence'], 'nom': 'Piquer', 'adresse': 2}
        self.enregistrer('dague', dague, 'epee')
        self.assertEqual(self.fiche('dague'), dague)
        self.assertTrue(OBJETS['dague'].frappe)
        self.assertEqual(self.lire('dessins/icone_dague.txt'), self.lire('dessins/icone_epee.txt'))
        with self.assertRaises(Refus):
            self.enregistrer('dague', dague, 'epee')
        self.assertNotEqual(self.fiche('epee')['competence']['nom'], 'Piquer')
        cle = {**self.fiche('cle_grange'), 'nom': 'Clé de bronze'}
        self.enregistrer('cle_bronze', cle, 'cle_grange')
        self.assertTrue(OBJETS['cle_bronze'].important)
        # Il sert aussitôt dans les cartes et aux monstres
        goule = {**monstres.lister()['fiches']['goule'], 'butin': [['cle_bronze', 40]]}
        self.assertFalse(monstres.verifier('goule', goule))
        for cle in ('dague', 'cle_bronze'):
            objets.supprimer(cle, objets.lister()['version'])
        self.assertEqual(self.photo(), avant)

    def test_on_garde_ceux_qui_servent(self):
        for cle in ('potion', 'torche', 'cle_grange', 'epee'):
            with self.assertRaises(Refus):
                objets.supprimer(cle, objets.lister()['version'])

    def test_erreurs(self):
        for cle, change, attendu in (
                ('potion', {'nom': ''}, 'Nom'), ('potion', {'nom': 'x' * 17}, 'Nom'), ('potion', {'phrase': 'x' * 30}, 'Nom et phrase'),
                ('potion', {'detail': 'mot ' * 30 + 'fin'}, 'Description'), ('potion', {'effet': ['soin', 0]}, 'Effet'),
                ('potion', {'effet': ['vol', 1]}, 'Effet'), ('potion', {'prix': None}, 'Prix'),
                ('epee', {'puissance': [9, 2]}, 'Dégâts'), ('epee', {'emplacement': 'dos'}, 'Emplacement'),
                ('epee', {'trait': ['adresse', 1]}, 'place pour 2'), ('cuir', {'puissance': [1, 2]}, 'Seule une arme'),
                ('bouclier', {'emplacement': 'main droite'}, 'main droite')):
            self.assertIn(attendu, ' '.join(objets.verifier({**self.fiche(cle), **change})), (cle, change))
        with self.assertRaises(Refus):
            self.enregistrer('potion', {**self.fiche('potion'), 'emplacement': 'corps'})
        self.assertTrue(objets.essayer(self.fiche('hache'))['chiffres'])


class TestServeur(SurCopie):

    def setUp(self):
        super().setUp()
        self.serveur = serveur.ouvrir(0)
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)
        self.port = self.serveur.server_address[1]

    def demander(self, methode, chemin, corps=None, **entetes):
        liaison = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        self.addCleanup(liaison.close)
        entetes = {'Content-Type': 'application/json', **{n.replace('_', '-'): v for n, v in entetes.items()}}
        liaison.request(methode, chemin, corps and json.dumps(corps), entetes)
        reponse = liaison.getresponse()
        return reponse.status, reponse.read()

    def test_page_et_donnees(self):
        for chemin in ('/', '/app.js', '/images.js', '/cadrage.js', '/importer.js', '/cartes.js', '/monstres.js', '/objets.js', '/style.css'):
            self.assertEqual(self.demander('GET', chemin)[0], 200, chemin)
        for chemin in ('/../serveur.py', '/%2e%2e/serveur.py', '/serveur.py'):
            self.assertEqual(self.demander('GET', chemin)[0], 404, chemin)
        code, tout = self.demander('GET', '/api/tout')
        self.assertEqual((code, set(json.loads(tout))),
                         (200, {'images', 'monde', 'habitants', 'monstres', 'objets', 'fiches_objets', 'equipements'}))

    def test_un_autre_site_est_refuse(self):
        demande = {'points': [[0, 0]] * 3}
        self.assertEqual(self.demander('POST', '/api/apercu', demande)[0], 200)
        for entetes in ({'Origin': 'http://ailleurs.example'}, {'Host': 'ailleurs.example'},
                        {'Content_Type': 'text/plain'}):
            self.assertEqual(self.demander('POST', '/api/apercu', demande, **entetes)[0], 403, entetes)

    def test_demandes_incomprises(self):
        for chemin, corps, code in (('/api/apercu', {'autre': 1}, 400), ('/api/rien', {}, 404),
                                    ('/api/carte', {'nom': 'ferme'}, 400), ('/api/apercu', [1], 400)):
            reponse = self.demander('POST', chemin, corps)
            self.assertEqual(reponse[0], code, chemin)
            self.assertTrue(json.loads(reponse[1])['erreurs'])


if __name__ == '__main__':
    unittest.main()
