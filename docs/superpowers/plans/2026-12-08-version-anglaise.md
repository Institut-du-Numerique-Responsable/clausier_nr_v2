# Version anglaise du clausier V2 : plan de mise en œuvre

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** publier le site `/en/`, le classeur Excel anglais et un PDF anglais, générés depuis
une traduction Markdown adaptée à l'international, avec détection des traductions périmées.

**Architecture :** arborescence miroir `content/en/` et `data/en/` ; le chargeur `clausier.py`
fusionne l'en-tête structurel du français et le texte anglais, et marque chaque texte
(`fr`, `traduite`, `perimee`, `non_traduite`). Le site et le classeur prennent un paramètre de
langue et lisent leurs libellés dans `data/i18n/<lang>.yml`. Le PDF anglais sort de
WeasyPrint à partir d'un gabarit HTML d'impression.

**Tech Stack :** Python 3.12, PyYAML, Markdown, openpyxl, fastjsonschema, WeasyPrint (nouvelle
dépendance, version figée), unittest, GitHub Actions.

**Spec :** `docs/superpowers/specs/2026-12-08-version-anglaise-design.md`

## Global Constraints

- Le texte français des 102 clauses ne change pas ; le PDF français V2
  (`sources/originaux/clausier-numerique-responsable-v2.pdf`) n'est ni modifié ni remplacé, et
  aucun PDF français n'est généré.
- URL françaises du site inchangées ; site anglais sous `/en/` avec les mêmes slugs.
- Aucune police téléchargée sur le site, aucun script ni style inline (CSP `script-src 'self'`,
  `style-src 'self'`).
- Classeur Excel jamais publié sur le site ni dans les Releases (test existant
  `test_classeur_reserve_aux_adherents`).
- Générations reproductibles (zip normalisé, date fixe).
- Nom anglais : « Sustainable IT Procurement Clause Book » ; anglais britannique.
- Fichiers : `dist/excel/Sustainable-IT-Procurement-Clause-Book-V2.xlsx`,
  `dist/pdf/sustainable-it-procurement-clause-book-v2.pdf`.
- Empreinte : SHA-256 du fichier français source, lu en UTF-8, fins de ligne normalisées `\n`.
- Excel et PDF anglais générés seulement si aucune traduction n'est manquante ni périmée.
- Commits sans aucune mention de Claude ni ligne `Co-Authored-By`.
- Rien n'est poussé, déployé ni publié sans accord explicite de l'utilisateur.

## Review Focus

1. Clause française corrigée après traduction : la page `/en/` affiche le bandeau « Translation
   being updated » et `traduction.py etat` la liste. Test dans la tâche 2.
2. Clause française ajoutée sans traduction : `/en/` montre le texte français avec
   `lang="fr"` et le bandeau « Not yet translated », aucun lien cassé. Test dans la tâche 4.
3. Fichier anglais orphelin (identifiant absent du français) ou rubriques désalignées :
   `validate.py --lang en` échoue avec le chemin du fichier. Test dans la tâche 2.
4. Lien relatif d'une page `/en/` qui pointe vers une page française par erreur (préfixe
   oublié) : le test de liens du site anglais le détecte. Test dans la tâche 4.
5. Clause adaptée sans note d'adaptation, ou note sans `adaptation: true` : erreur de
   validation. Test dans la tâche 2.

---

### Task 1 : chargeur multilingue

**Files :**
- Modify : `scripts/clausier.py`
- Create : `data/en/colonnes.yml`, `data/i18n/fr.yml` (vide pour l'instant : `{}`),
  `data/i18n/en.yml` (`{}`)
- Test : `tests/test_traduction.py`

**Interfaces :**
- Produces :
  - `LANGUES = ("fr", "en")`
  - `empreinte(path: Path) -> str` (SHA-256 hex, normalisation ci-dessus)
  - `load_yaml(name: str, lang: str = "fr") -> dict` : `data/en/<name>` si `lang="en"` et le
    fichier existe, sinon `data/<name>`.
  - `load_clauses(include_archived=True, lang="fr") -> list[Clause]`
  - `Clause.lang: str` (`"fr"` ou `"en"`), `Clause.etat: str` parmi `"fr"`, `"traduite"`,
    `"perimee"`, `"non_traduite"`, `Clause.par_champ: dict[str, str]` (champ de
    `colonnes.yml` vers Markdown), `Clause.source_fr: Path | None`
  - `load_page_lang(kind: str, name: str, lang: str = "fr") -> tuple[dict, str, str]` :
    `kind` dans `pages`, `segments`, `site` ; renvoie `(meta, body, etat)` avec repli sur le
    français (`etat="non_traduite"`) et `"perimee"` si l'empreinte de l'en-tête `traduction`
    ne correspond plus.
  - `etat_yaml(name: str) -> str` : même logique pour `data/en/<name>` (clé `traduction`).

- [ ] **Step 1 : écrire les tests qui échouent** (fichiers anglais de test créés dans un
  dossier temporaire ; `clausier.CONTENT` et `clausier.DATA` remplacés le temps du test)

```python
def test_clause_traduite_fusionne_structure_fr(self):
    c = charger_en("COM-E-01", titre="The CONTRACTOR must have a CSR approach", empreinte_ok=True)
    self.assertEqual((c.lang, c.etat, c["segment"], c["section"]), ("en", "traduite", "commun", "1.2"))
    self.assertIn("exigences", c.par_champ)

def test_clause_absente_repli_francais(self):
    c = next(x for x in clausier.load_clauses(lang="en") if x.id == "COM-E-02")
    self.assertEqual((c.lang, c.etat), ("fr", "non_traduite"))

def test_clause_perimee(self):
    c = charger_en("COM-E-01", empreinte_ok=False)
    self.assertEqual(c.etat, "perimee")

def test_ordre_et_nombre_identiques(self):
    self.assertEqual([c.id for c in clausier.load_clauses(lang="en")],
                     [c.id for c in clausier.load_clauses()])

def test_empreinte_ignore_fins_de_ligne(self):
    self.assertEqual(clausier.empreinte(fichier("a\r\nb")), clausier.empreinte(fichier("a\nb")))

def test_francais_inchange(self):
    self.assertTrue(all(c.lang == "fr" and c.etat == "fr" for c in clausier.load_clauses()))
```

- [ ] **Step 2 :** `python -m unittest tests.test_traduction -v` : échec (`lang` inconnu).
- [ ] **Step 3 : implémenter** dans `scripts/clausier.py`. Pour une clause anglaise : lire
  `content/en/clauses/<segment>/<ID>.md`, prendre l'en-tête du français, remplacer `titre`,
  ajouter `adaptation` et `traduction`, corps anglais. `par_champ` se calcule avec
  `load_yaml("colonnes.yml", c.lang)`. `data/en/colonnes.yml` reprend la structure de
  `data/colonnes.yml` avec les titres anglais du tableau de la spec (section 1), plus
  `{titre: "Adaptation note", champ: note_adaptation}` et `champs.note_adaptation:
  "Adaptation note"`.
- [ ] **Step 4 :** tests de la tâche et suite complète `python -m unittest discover -s tests` :
  verts.
- [ ] **Step 5 : commit** `feat: chargeur multilingue et empreintes de traduction`

### Task 2 : validation, rapport et outil de traduction

**Files :**
- Modify : `scripts/validate.py`
- Create : `schemas/clause-en.schema.json`, `scripts/traduction.py`
- Test : `tests/test_traduction.py`

**Interfaces :**
- Consumes : tâche 1.
- Produces :
  - `validate.check(lang: str = "fr") -> tuple[list[str], list[str]]` (erreurs,
    avertissements) ; CLI `python scripts/validate.py [--lang en]`.
  - `traduction.etat() -> dict[str, list[str]]` avec clés `manquantes`, `perimees`,
    `adaptees`, `couverture` (chaîne « n/102 ») ; CLI `python scripts/traduction.py etat`
    (écrit `docs/audit/rapport-traduction.md`) et
    `python scripts/traduction.py empreinte <ID|chemin>` (met à jour `source_sha256`).
  - `traduction.complete() -> bool` : vrai si ni manquante ni périmée (clauses, pages,
    segments, site, YAML).

- [ ] **Step 1 : tests qui échouent**

```python
def test_orphelin_refuse(self):          # content/en/clauses/commun/COM-E-99.md
    self.assertTrue(any("COM-E-99" in e for e in validate.check("en")[0]))

def test_rubriques_desalignees_refusees(self):   # une rubrique de moins que le français
    self.assertTrue(any("rubriques" in e for e in validate.check("en")[0]))

def test_adaptation_sans_note_refusee(self):
    self.assertTrue(any("Adaptation note" in e for e in validate.check("en")[0]))

def test_note_sans_adaptation_refusee(self):
    self.assertTrue(any("adaptation: true" in e for e in validate.check("en")[0]))

def test_non_traduite_pas_une_erreur(self):
    self.assertEqual(validate.check("en")[0], [])   # aucun fichier anglais

def test_etat_liste_perimee(self):
    self.assertIn("COM-E-01", traduction.etat()["perimees"])

def test_empreinte_remet_a_jour(self):
    traduction.mettre_a_jour("COM-E-01")
    self.assertEqual(traduction.etat()["perimees"], [])
```

- [ ] **Step 2 :** lancer, constater l'échec.
- [ ] **Step 3 : implémenter.** Le schéma anglais exige `id`, `titre`, `traduction.source_sha256`
  (64 hex), `traduction.date` ; `adaptation` booléen facultatif. Contrôles anglais : appels de
  notes identiques au français, titre `#` du corps égal à `titre`. Une périmée est un
  avertissement, jamais une erreur.
- [ ] **Step 4 :** tests verts ; `python scripts/validate.py` (français) inchangé : 0 erreur.
- [ ] **Step 5 :** ajouter à `ci.yml` les étapes `python scripts/validate.py --lang en` et
  `python scripts/traduction.py etat` ; ajouter au `Makefile` `validate-en` et
  `traduction`. Commit `feat: validation de la traduction et rapport`.

### Task 3 : libellés du site sortis du code (français, sans changement visible)

**Files :**
- Modify : `scripts/build_site.py`, `site/assets/clausier.js`, `data/i18n/fr.yml`
- Test : `tests/test_livrables.py`

**Interfaces :**
- Produces :
  - `Site(out: Path, lang: str = "fr")` ; `Site.t(cle: str, **valeurs) -> str` (lit
    `data/i18n/<lang>.yml`, clés pointées, `str.format`).
  - fichier généré `donnees/i18n.json` (messages de `clausier.js`), lu par le script via
    l'attribut `data-i18n` du formulaire `#filtres` et de `#selection`.
  - `Site.precision` utilise `c.par_champ.get("commentaire", "")` au lieu de
    `c.rubrique("Commentaires")`.

- [ ] **Step 1 : test de non-régression qui échoue d'abord faute de référence** : construire le
  site de `main` (`git worktree add` dans un dossier temporaire, ou un instantané
  `tests/donnees/reference-fr/` généré une fois et commité) et ajouter
  `test_texte_des_clauses_identique_a_main` : pour chaque clause, le texte de
  `<main>` de `clausier/clauses/<ID>/index.html`, débarrassé des balises, est identique à la
  référence ; même liste de pages `index.html`.
- [ ] **Step 2 :** extraire tous les libellés français de `build_site.py` (nav, pied, titres,
  boutons, descriptions, `DESC`, `STATUTS`, textes de `accueil`, `catalogue`, `selection`,
  `pages`, 404) et les 14 messages de `clausier.js` vers `data/i18n/fr.yml`.
- [ ] **Step 3 :** suite complète verte, test de non-régression vert, aucun texte français
  restant dans `build_site.py` hors noms propres (contrôle :
  `grep -n "[éèàçÉ]" scripts/build_site.py` ne renvoie que commentaires et docstrings).
- [ ] **Step 4 : commit** `refactor: libellés du site dans data/i18n`

### Task 4 : site anglais sous /en/

**Files :**
- Modify : `scripts/build_site.py`, `site/assets/style.css`, `data/i18n/en.yml`,
  `Makefile`, `scripts/deploy_ovh.sh` (si le chemin `en/` demande un ajustement)
- Test : `tests/test_site_en.py`

**Interfaces :**
- Consumes : tâches 1 et 3.
- Produces : `build_site.build_all(out: Path) -> None` (français à la racine, anglais dans
  `out/"en"`, `sitemap.xml`, `robots.txt`, `llms.txt`, `llms-full.txt` communs aux deux
  langues ; `en/donnees/clauses.json` et `en/donnees/i18n.json` propres à l'anglais) ; CLI
  `build_site.py` appelle `build_all`.

- [ ] **Step 1 : tests qui échouent**

```python
def test_memes_pages_dans_les_deux_langues(self):
    self.assertEqual(pages(SITE / "en"), pages(SITE) - {"en/..."})   # mêmes chemins relatifs

def test_hreflang_reciproques(self):  # chaque page fr et en : alternate fr, en, x-default
def test_bascule_de_langue_vers_page_equivalente(self):
def test_liens_en_restent_en_anglais(self):   # tout lien interne d'une page en/ vise en/ ou assets/
def test_aucun_lien_casse_en(self):
def test_non_traduite_affichee_en_francais(self):   # bloc lang="fr" + texte « Not yet translated »
def test_perimee_affiche_bandeau(self):             # « Translation being updated »
def test_adaptation_note_distincte(self):           # rubrique dans <aside class="adaptation">
def test_catalogue_marque_les_etats(self):     # classe « non-traduite » / « perimee » sur la ligne
def test_clauses_json_en(self):                # 102 entrées, champ "etat" par clause
def test_sitemap_deux_langues(self):
def test_html_lang_en(self):
def test_bandeau_traduction_et_lien_fr(self):
```

- [ ] **Step 2 :** lancer, constater l'échec.
- [ ] **Step 3 : implémenter.** Dans `Site.write`, séparer `ra` (racine des ressources,
  `"../" * profondeur`) et `r` (racine de la langue : `ra` en français, `ra + "en/"` en
  anglais) ; liens de pages construits avec `r`, ressources avec `ra`. `og:locale` `en_GB`.
  Textes anglais fixes de `data/i18n/en.yml`, dont : `bandeau.traduction` = « English
  translation and international adaptation of version 2.0. The French version prevails. »,
  `bandeau.non_traduite` = « Not yet translated: French text shown. »,
  `bandeau.perimee` = « Translation being updated. The French version prevails. ». Le lien
  « classeur Excel » de l'anglais vise l'espace membre (même adresse que le français,
  `metadata.liens.espace_membre_classeur`).
- [ ] **Step 4 :** `test_site_en` et suite complète verts ; budgets de poids respectés ;
  `make serve` puis contrôle visuel d'une fiche anglaise et de la bascule.
- [ ] **Step 5 : commit** `feat: site anglais sous /en/`

### Task 5 : classeur Excel anglais

**Files :**
- Modify : `scripts/build_excel.py`, `data/i18n/fr.yml`, `data/i18n/en.yml`, `Makefile`
- Test : `tests/test_excel_en.py`

**Interfaces :**
- Consumes : tâches 1 et 2.
- Produces : `build_excel.build(out=None, preselect=(), lang="fr", force=False) -> tuple[Path, int]`
  ; `out=None` donne le nom par langue ; `lang="en"` sans `force` lève
  `TraductionIncomplete` si `traduction.complete()` est faux. Cible `make excel-en`.

- [ ] **Step 1 : tests qui échouent**

```python
def test_feuilles_en(self):
    self.assertEqual(wb.sheetnames, ["Overview", "Catalogue", "Selection", "Selected clauses",
                                     "Glossary", "References", "Credits", "Data"])
def test_colonne_adaptation_note(self):
def test_formules_selection_recalcul_libreoffice_en(self):   # même méthode que le test français
def test_refuse_traduction_incomplete(self):
    with self.assertRaises(build_excel.TraductionIncomplete): build_excel.build(TMP/"x.xlsx", lang="en")
def test_francais_texte_identique(self):     # valeurs des colonnes de clauses = celles de main
```

- [ ] **Step 2 :** lancer, constater l'échec.
- [ ] **Step 3 : implémenter.** Noms de feuilles et en-têtes depuis `data/i18n/<lang>.yml` ;
  `CHAMPS` gagne `note_adaptation` (colonne absente du classeur français) ; les formules
  référencent les noms de feuilles de la langue. Les tests utilisent `force=True` avec une
  traduction de test.
- [ ] **Step 4 :** suite complète verte. **Step 5 :** commit `feat: classeur Excel anglais`.

### Task 6 : PDF anglais

**Files :**
- Create : `scripts/build_pdf.py`, `site/print/gabarit.html`, `site/print/print.css`,
  polices libres OFL dans `site/print/polices/` (choix du constructeur, licences jointes)
- Modify : `requirements.txt` (WeasyPrint figé), `Makefile` (`pdf-en`), `.github/workflows/ci.yml`
  (paquets `libpango-1.0-0 libpangoft2-1.0-0`)
- Test : `tests/test_pdf_en.py`

**Interfaces :**
- Consumes : tâches 1, 2, 3 (rendu Markdown `build_site.md`).
- Produces : `build_pdf.build(out: Path | None = None, force: bool = False) -> Path` ;
  sans `force`, lève `build_excel.TraductionIncomplete` si la traduction est incomplète.

- [ ] **Step 1 : tests qui échouent** (avec `force=True` et `pdftotext`)

```python
def test_pdf_genere_et_balise(self):        # pdfinfo : Tagged: yes, Page size A4, langue en
def test_toutes_les_clauses_presentes(self):  # les 102 identifiants dans pdftotext
def test_aucune_rubrique_vide(self):
def test_sommaire_avec_numeros(self):
def test_mention_licence_et_traduction(self):  # CC BY 4.0, French version prevails
def test_refuse_traduction_incomplete(self):
```

- [ ] **Step 2 :** lancer, constater l'échec.
- [ ] **Step 3 : implémenter.** Ordre du document : couverture, crédits et licence, sommaire
  (`target-counter`), pages d'introduction (approche, enjeux, comment lire), un chapitre par
  segment (introduction puis tableaux de clauses : critère, exigence, livrables, Level 1,
  Level 2, note d'adaptation sous le tableau), lexique, sources, remerciements. En-tête et
  pied courants. `pdf_variant="pdf/ua-1"`, signets par segment.
- [ ] **Step 4 :** tests verts ; ouvrir le PDF et contrôler couverture, une page de tableaux et
  le sommaire (image de contrôle `pdftoppm`). **Step 5 :** commit `feat: PDF anglais`.

### Task 7 : données de traduction et glossaire

**Files :**
- Create : `data/en/glossaire-traduction.yml`, `data/en/segments.yml`, `data/en/metadata.yml`,
  `data/en/lexique.yml`, `data/en/references.yml`

- [ ] **Step 1 :** glossaire avec les entrées de la spec (section 4) et chaque référence
  française à adapter, avec l'équivalent retenu et sa source officielle (URL), vérifiée en
  ligne.
- [ ] **Step 2 :** `segments.yml`, `metadata.yml` (titre anglais, mention de licence de la
  traduction : « Sustainable IT Procurement Clause Book, English translation and adaptation of
  the Clausier Numérique Responsable V2 © 2026 FTCC & INR, CC BY 4.0. The French version
  prevails. »), `lexique.yml`, `references.yml` (titres d'origine en français, glose anglaise
  entre crochets, adresses inchangées), chacun avec sa clé `traduction`.
- [ ] **Step 3 :** `python scripts/validate.py --lang en` : 0 erreur ;
  `python scripts/traduction.py etat` : YAML à jour. **Step 4 :** commit
  `content(en): glossaire et données traduites`.

### Tasks 8 à 13 : traduction des segments (une tâche et une PR par segment)

Ordre : 8 `commun` (27 clauses), 9 `materiels` (24), 10 `cloud` (18), 11 `logiciels` (11),
12 `prestations` (13), 13 `ia` (9). Pour chacune :

**Files :** `content/en/segments/<slug>.md`, `content/en/clauses/<slug>/*.md`

- [ ] **Step 1 :** traduire l'introduction du segment et chaque clause selon le glossaire ;
  empreinte posée avec `traduction.py empreinte`.
- [ ] **Step 2 :** pour chaque référence française : clause adaptée (`adaptation: true`,
  équivalent international dans le texte, référence française en option pour la France,
  `## Adaptation note`), équivalent vérifié sur sa source officielle ; sans équivalent, la note
  le dit.
- [ ] **Step 3 :** relecture clause par clause contre le français : mêmes chiffres, mêmes
  niveaux, aucune obligation ajoutée ou retirée hors adaptation.
- [ ] **Step 4 :** `validate.py --lang en` 0 erreur ; `traduction.py etat` montre le segment
  traduit ; suite de tests verte ; contrôle visuel de deux fiches sur `make serve`.
- [ ] **Step 5 :** commit `content(en): segment <slug>`.

### Task 14 : pages du document et du site

**Files :** `content/en/pages/*.md` (7 fichiers), `content/en/site/*.md` (6 fichiers)

- [ ] **Step 1 :** traduire ; `mentions-legales` et `licence` précisent que la version française
  prévaut ; `accessibilite` garde le statut « non conforme ».
- [ ] **Step 2 :** `traduction.py etat` : couverture 102/102, aucune périmée ;
  `traduction.complete()` vrai ; `make excel-en pdf-en` produit les deux fichiers.
- [ ] **Step 3 :** commit `content(en): pages du document et du site`.

### Task 15 : espace membre (dépôt `members/`, hors de ce dépôt)

**Files :** `members/delivery/wp-content/mu-plugins/inr-member-clausier-download.php`,
gabarit `page-membres-publications.php` (bouton anglais), champ ACF de la page 34434.

- [ ] **Step 1 :** le plugin accepte `lang=en` ; liste blanche
  `{fr: Clausier-Numerique-Responsable-V2.xlsx, en: Sustainable-IT-Procurement-Clause-Book-V2.xlsx}` ;
  toute autre valeur : français.
- [ ] **Step 2 :** `php -l` ; test local du choix de fichier.
- [ ] **Step 3 :** déploiement sur cluster128, dépôt du fichier anglais dans le dossier privé,
  boutons anglais : **seulement après accord de l'utilisateur.**

### Task 16 : publication (chaque étape après accord de l'utilisateur)

- [ ] `make deploy` (site avec `/en/`, possible dès la tâche 4, au fil de l'eau) puis
  `make indexnow`.
- [ ] PDF anglais en asset de Release à nom fixe (`publication.yml`, seulement si
  `traduction.complete()`).
- [ ] Page anglaise de institutnr.org mise à jour pour la V2 (liens site `/en/`, PDF anglais,
  adhésion) ; correction de l'adresse `sutainable-…` avec redirection 301 proposée.
- [ ] `docs/publication.md`, `README.md`, `CHANGELOG.md`, `.claude/CODEMAP.md` à jour.
