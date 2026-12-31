# Chaîne multilingue (PR 1) : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** la chaîne (validation, site, classeur, PDF, CI) gère N langues traduites et le
bandeau « travaux en cours », sans changer la sortie française ni anglaise.

**Architecture :** un fichier `data/langues.yml` déclare les langues publiées sur le site,
les pays de chaque langue et le bandeau. `clausier.py` l'expose ; `build_site.py`,
`build_excel.py`, `build_pdf.py`, `validate.py`, `traduction.py` et `references.py` bouclent
sur ces langues au lieu de supposer l'anglais. Aucun contenu néerlandais ou allemand dans
cette PR : les tests utilisent une langue fictive dans le bac à sable.

**Tech Stack :** Python 3.10+, PyYAML, fastjsonschema, markdown, openpyxl, WeasyPrint,
unittest.

**Spec :** `docs/superpowers/specs/2026-12-20-traduction-nl-de-design.md` (section 1
« Chaîne multilingue », section 4 « Bandeau et retours »).

## Contraintes globales

- `LANGUES = ("fr", "en", "nl", "de")` dans `scripts/clausier.py`.
- Site, classeur et PDF français et anglais **identiques octet pour octet** avant et après
  (Task 1 capture la référence, Task 8 compare). Avec deux langues sur le site, le sélecteur
  produit exactement le HTML actuel de la bascule.
- Une langue n'entre dans le site que si elle figure dans `data/langues.yml` → `site`.
- `data/metadata.yml` et les fichiers de `YAML_TRADUITS` ne changent pas (leur empreinte
  rendrait les traductions anglaises périmées).
- Retours lecteurs : `mailto:contact@institutnr.org` (valeur de
  `metadata.yml` → `contact.propositions`), sujet `[Clausier <LANG>] <page>`.
- Codes pays : `BE` pour `nl` ; `LU`, `DE`, `CH` pour `de`.
- Commits sous l'identité `Guillaume G. <1760659+gridboy@users.noreply.github.com>`, compte `gh` actif
  `gridboy` ; aucune mention de Claude ni ligne `Co-Authored-By`. Vérifier avant le premier
  commit : `git config user.name`, `git config user.email`, `gh auth status`. Sinon, arrêter.
- Branche : `feat/chaine-multilingue`, depuis `main` à jour.

## Points de vigilance

1. Une langue listée dans `site` sans `data/i18n/<lang>.yml` : `build_site` doit échouer avec
   un message qui nomme le fichier, pas avec un `KeyError`. Test en Task 2.
2. Une page indexable en anglais mais `noindex` dans une 3e langue : ses `hreflang` listent
   l'anglais et pas la 3e langue (Task 4, `test_hreflang_exclut_langue_noindex`).
3. Un sujet de courriel avec accents, `&` ou espace : le `mailto` reste valide (Task 5,
   `test_mailto_encode`).
4. `bandeau_travaux` absent pour une langue : pas de bandeau, pas d'erreur (Task 5).
5. Clause adaptée en `nl` sans `adaptation_pays` ou avec un pays hors de sa langue :
   `validate.py --lang nl` échoue (Task 3).

---

### Task 1 : Référence de non-régression

**Files :**
- Create : `scripts/reference_sorties.py` (outil de contrôle, gardé pour les PR suivantes)

**Interfaces :**
- Produces : `python scripts/reference_sorties.py <dossier>` écrit `<dossier>/site/` (site
  complet), `<dossier>/en.xlsx` (`build_excel.build(..., lang="en", force=True)`),
  `<dossier>/fr.xlsx`, `<dossier>/pdf-en.html` (`build_pdf.document(force=True)`).

- [ ] **Step 1 :** créer la branche `feat/chaine-multilingue` ; vérifier identité Git et `gh`.
- [ ] **Step 2 :** écrire `reference_sorties.py` (argparse, un argument `dossier`).
- [ ] **Step 3 :** lancer `.venv/bin/python scripts/reference_sorties.py <scratchpad>/avant`
  **avant toute autre modification**. Attendu : 4 sorties, aucun message d'erreur.
- [ ] **Step 4 :** commit `chore: outil de capture des sorties pour la non-régression`.

### Task 2 : `data/langues.yml` et accès dans `clausier.py`

**Files :**
- Create : `data/langues.yml`
- Modify : `scripts/clausier.py:26` et ajout de fonctions
- Test : `tests/test_multilingue.py` (nouveau)

Contenu initial de `data/langues.yml` :

```yaml
# Langues publiées sur le site, dans l'ordre du sélecteur ; « fr » en premier.
site: [fr, en]
# Pays couverts par l'adaptation nationale de chaque langue : code -> titre de sa
# sous-partie dans la note d'adaptation (« ### <titre> »).
pays:
  nl: {BE: "België"}
  de: {LU: "Luxemburg", DE: "Deutschland", CH: "Schweiz"}
# Bandeau « travaux en cours » (data/i18n/<lang>.yml, bandeau.travaux) : le chef de
# projet passe la valeur à false quand les relectures sont faites.
bandeau_travaux:
  nl: true
  de: true
```

**Interfaces :**
- Produces (dans `clausier.py`) :
  - `LANGUES = ("fr", "en", "nl", "de")`
  - `langues_site() -> tuple[str, ...]` : `site` de `langues.yml` ; lève `ValueError` si
    `fr` n'est pas premier, si une langue n'est pas dans `LANGUES` ou si
    `DATA / "i18n" / f"{lang}.yml"` manque (message avec le chemin).
  - `pays(lang: str) -> dict[str, str]` : `{code: titre}`, `{}` si la langue n'en a pas.
  - `bandeau_travaux(lang: str) -> bool` : `False` si absent.
  - Les trois lisent `DATA / "langues.yml"` à chaque appel (le bac à sable remplace `DATA`).

- [ ] **Step 1 : tests qui échouent** dans `tests/test_multilingue.py` (utiliser
  `BacASable` de `test_traduction.py`) :

```python
def test_langues_site_par_defaut(self):
    self.assertEqual(clausier.langues_site(), ("fr", "en"))

def test_langue_site_sans_i18n(self):
    with BacASable():
        ecrire_langues(site=["fr", "en", "nl"])        # helper du fichier de test
        with self.assertRaisesRegex(ValueError, "i18n/nl.yml"):
            clausier.langues_site()

def test_pays(self):
    self.assertEqual(clausier.pays("de"), {"LU": "Luxemburg", "DE": "Deutschland", "CH": "Schweiz"})
    self.assertEqual(clausier.pays("en"), {})

def test_bandeau_travaux(self):
    self.assertTrue(clausier.bandeau_travaux("nl"))
    self.assertFalse(clausier.bandeau_travaux("en"))
```

- [ ] **Step 2 :** `.venv/bin/python -m unittest tests.test_multilingue -v` → FAIL
  (`AttributeError: langues_site`).
- [ ] **Step 3 :** implémenter les trois fonctions et `LANGUES`.
- [ ] **Step 4 :** relancer → PASS ; `make test` → tout PASS.
- [ ] **Step 5 :** commit `feat: data/langues.yml et langues du site`.

### Task 3 : Schéma de clause traduite et validation des adaptations

**Files :**
- Rename : `schemas/clause-en.schema.json` → `schemas/clause-traduction.schema.json`
  (modifier `$id` et `title`)
- Modify : `scripts/validate.py:150-200` (`check_traduction`)
- Test : `tests/test_multilingue.py`

Champs ajoutés au schéma :
- `adaptation_pays` : tableau de chaînes, `enum: ["BE", "LU", "DE", "CH"]`, `uniqueItems`.
- `relecture` : chaîne, `enum: ["a_faire", "relue"]`.

Règles ajoutées dans `check_traduction(lang)`, seulement si `clausier.pays(lang)` n'est pas
vide et que la clause porte `adaptation: true` :
- `adaptation_pays` et `relecture` obligatoires ;
- chaque code de `adaptation_pays` appartient à `clausier.pays(lang)` ;
- la note d'adaptation contient une ligne `### <titre>` pour chaque code, dans l'ordre de
  `langues.yml`.

L'anglais n'est pas concerné (`pays("en") == {}`) : ses 32 clauses adaptées restent valides.

- [ ] **Step 1 : tests qui échouent** (bac à sable, clause écrite sous `content/nl/` avec
  `ecrire_en`-like helper paramétré par langue ; copier `data/en/colonnes.yml` vers
  `data/nl/colonnes.yml` dans le bac à sable) :
  - `test_nl_adaptation_sans_pays` : erreur contenant `adaptation_pays`.
  - `test_nl_pays_hors_langue` : `adaptation_pays: [CH]` → erreur contenant `CH`.
  - `test_nl_note_sans_sous_partie` : `adaptation_pays: [BE]`, note sans `### België` →
    erreur contenant `### België`.
  - `test_nl_adaptation_valide` : en-tête complet, note avec `### België` → aucune erreur.
  - `test_en_inchange` : `validate.check("en")` sur le dépôt réel → aucune erreur.
- [ ] **Step 2 :** lancer → FAIL.
- [ ] **Step 3 :** renommer le schéma, charger `schemas/clause-traduction.schema.json` à la
  ligne 160, ajouter les règles.
- [ ] **Step 4 :** `make validate-en` et `make test` → PASS.
- [ ] **Step 5 :** commit `feat: validation des adaptations nationales par pays`.

### Task 4 : Site à N langues (préfixes, sélecteur, hreflang, références)

**Files :**
- Modify : `scripts/build_site.py` (lignes 35, 70-75, 84, 145-150, 160-168, 250-256,
  610-622, 776-805)
- Modify : `data/i18n/fr.yml`, `data/i18n/en.yml` : remplacer le bloc `bascule` par
  `nom_langue` (`"Français"`, `"English"`)
- Test : `tests/test_multilingue.py`

**Interfaces :**
- Consumes : `clausier.langues_site()`.
- Produces :
  - `prefixe(lang: str) -> str` : `""` pour `fr`, sinon `f"{lang}/"` (remplace `PREFIXES`).
  - `Site.noindex_autres : dict[str, set[str]]` : pages `noindex` des autres langues
    traduites, rempli par `build_all`.
  - `Site.urls(rel, ra) -> tuple[str, dict[str, str]]` : adresse de la page et
    `{lang: adresse équivalente}` pour chaque autre langue du site.

Comportement :
- `i18n_js()` boucle sur `langues_site()`.
- Sélecteur : un lien `<a class="bascule" href="…" hreflang="L" lang="L">{nom_langue de L}</a>`
  par autre langue du site, dans `<p class="langue">`, séparés par `" · "`. Avec deux langues,
  le HTML est celui d'aujourd'hui.
- `hreflang` d'une page indexable : `fr`, puis chaque langue traduite où la page n'est pas
  `noindex`, puis `x-default`. Rien si la liste ne contient qu'une langue.
- `build_all` : construit les traductions, remplit `noindex_autres`, reconstruit les
  traductions **seulement si** elles sont au moins deux, puis le français.
- Références : titre `r.get(f"titre_{lang}") or r.get("titre_en") or r["titre_fr"]` ;
  catégorie `cat.get(lang) or cat["en"]`.

- [ ] **Step 1 : tests qui échouent** (bac à sable ; `data/i18n/nl.yml` = copie de `en.yml`
  avec `lang: "nl"`, `og_locale: "nl_BE"`, `nom_langue: "Nederlands"` ; `site: [fr, en, nl]` ;
  une clause `nl` traduite, `COM-E-01`) :
  - `test_dossier_nl` : `site/nl/clausier/clauses/COM-E-01/index.html` existe.
  - `test_selecteur_trois_langues` : la page FR contient deux `class="bascule"`, vers `en/`
    et `nl/`, libellés `English` et `Nederlands`.
  - `test_hreflang_exclut_langue_noindex` : la fiche `COM-E-02` (traduite en `en`, absente
    en `nl`) liste `fr`, `en`, `x-default` et pas `nl`.
  - `test_reference_titre_repli` : sur `nl/references/`, une référence sans `titre_nl`
    affiche son `titre_en`.
- [ ] **Step 2 :** lancer → FAIL.
- [ ] **Step 3 :** implémenter.
- [ ] **Step 4 :** `make test` → PASS (dont `test_site_en`, `test_seo`).
- [ ] **Step 5 :** commit `feat: site à N langues, sélecteur de langue`.

### Task 5 : Bandeau « travaux en cours » et lien de retour

**Files :**
- Modify : `scripts/build_site.py` (`bandeau`, rendu de la note d'adaptation vers la ligne 423)
- Create : `scripts/retours.py`
- Test : `tests/test_multilingue.py`

**Interfaces :**
- Produces : `retours.mailto(contact: str, lang: str, page: str, url: str, i18n: dict) -> str`
  dans `scripts/retours.py` : `mailto:{contact}?subject=…&body=…`, sujet
  `i18n["retours"]["sujet"].format(code=lang.upper(), page=page)`, corps
  `i18n["retours"]["corps"].format(url=url)`, encodés par `urllib.parse.quote`.
- Clés i18n lues (présentes seulement dans `nl.yml` et `de.yml`, écrites dans les PR de
  contenu ; le bac à sable les ajoute) : `bandeau.travaux` (gabarit avec `{lien}`),
  `bandeau.retour` (texte du lien), `bandeau.relecture` (ligne au-dessus d'une note
  d'adaptation `relecture: a_faire`), `retours.sujet`, `retours.corps`.

Comportement :
- `Site.bandeau` ajoute `<p class="travaux">…</p>` si `clausier.bandeau_travaux(lang)`.
- Fiche d'une clause `relecture: a_faire` : `<p class="relecture discret">{bandeau.relecture}</p>`
  juste avant la note d'adaptation. `page` du mailto = identifiant de la clause ; sinon le
  titre de la page.
- `clausier._traduire` copie `relecture` et `adaptation_pays` dans `meta`.

- [ ] **Step 1 : tests qui échouent** :
  - `test_bandeau_travaux_nl` : page `nl/` contient `class="travaux"` et `mailto:contact@institutnr.org`.
  - `test_pas_de_bandeau_travaux_en` : aucune page `en/` ne contient `class="travaux"`.
  - `test_bandeau_absent_si_false` : `bandeau_travaux: {nl: false}` → aucun `class="travaux"`.
  - `test_relecture_a_faire` : clause `nl` adaptée `relecture: a_faire` → `class="relecture`
    présent ; `relue` → absent.
  - `test_mailto_encode` : `mailto(..., page="Accès & données", ...)` ne contient ni espace
    ni `&` brut dans le sujet ; `urllib.parse.unquote` du sujet redonne
    `[Clausier NL] Accès & données`.
- [ ] **Step 2 :** lancer → FAIL.
- [ ] **Step 3 :** implémenter ; style `.travaux` et `.relecture` dans `site/assets/style.css`
  sur le modèle de `.bandeau-trad`.
- [ ] **Step 4 :** `make test` → PASS.
- [ ] **Step 5 :** commit `feat: bandeau travaux en cours et lien de retour`.

### Task 6 : Classeur et PDF par langue

**Files :**
- Modify : `scripts/build_pdf.py` (supprimer `LANG`, `SORTIE` ; `Document(lang)`,
  `document(lang, force)`, `build(out, force, lang)`, option `--lang`, défaut `en`)
- Modify : `scripts/build_pdf.py:97` : `{site}en/` → `{site}{prefixe(lang)}`
- Modify : `data/i18n/en.yml` → clé `pdf.fichier: "sustainable-it-procurement-clause-book-v2.pdf"`
  (le fichier i18n n'a pas d'empreinte)
- Modify : `scripts/build_excel.py` (`sheet_presentation` : ligne `bandeau.travaux` en tête si
  `bandeau_travaux(lang)`)
- Modify : `scripts/build_pdf.py` (`credits` : même ligne, en page 2)
- Test : `tests/test_multilingue.py`, `tests/test_pdf_en.py`

**Interfaces :**
- Produces : `build_pdf.sortie(lang: str) -> Path` = `ROOT / "dist/pdf" / i18n["pdf"]["fichier"]`.

- [ ] **Step 1 : tests qui échouent** :
  - `test_pdf_sortie_en` : `build_pdf.sortie("en").name == "sustainable-it-procurement-clause-book-v2.pdf"`.
  - `test_pdf_nl_bandeau` : `build_pdf.document("nl", force=True)` contient le texte de
    `bandeau.travaux` du bac à sable et `lang="nl"`.
  - `test_excel_nl_bandeau` : feuille de présentation du classeur `nl` (`force=True`),
    cellule A2 = texte du bandeau.
- [ ] **Step 2 :** lancer → FAIL.
- [ ] **Step 3 :** implémenter ; adapter les appels de `tests/test_pdf_en.py` à la nouvelle
  signature.
- [ ] **Step 4 :** `make test` → PASS.
- [ ] **Step 5 :** commit `feat: classeur et PDF pour toute langue traduite`.

### Task 7 : Outils, références citées, Makefile, CI, documentation

**Files :**
- Modify : `scripts/references.py:43-53` : boucle sur `clausier.LANGUES[1:]` pour
  `content/<lang>` et `data/<lang>/` existants ; exclure de `fr` tout sous-dossier de langue.
- Modify : `scripts/traduction.py` : option `--lang` (défaut `en`) sur `etat` et `empreinte` ;
  rapport `docs/audit/rapport-traduction.md` pour `en`, `rapport-traduction-<lang>.md` sinon.
- Modify : `Makefile` : `validate-%`, `excel-%`, `pdf-%`, `traduction-%` (les cibles `*-en`
  restent valables) ; `pdf-en` → `build_pdf.py --lang en`.
- Modify : `.github/workflows/ci.yml` : `for l in en nl de; do [ -d content/$l ] && python scripts/validate.py --lang $l || [ ! -d content/$l ]; done`
  (échoue si une validation échoue).
- Modify : `.github/workflows/publication.yml` : PDF non bloquant pour chaque langue dont
  `content/<lang>/` existe, nom lu par `python -c "import build_pdf; print(build_pdf.sortie('<l>').name)"`.
- Modify : `docs/traduction.md` (section « Autres langues » : `data/langues.yml`, pays,
  bandeau, `relecture`), `docs/architecture.md`, `.claude/CODEMAP.md`, `CHANGELOG.md`.
- Test : `tests/test_references.py`, `tests/test_pdf_en.py::TestRelease`

- [ ] **Step 1 : test qui échoue** `test_references_langue_nl` : dans le bac à sable, une
  adresse citée seulement dans `content/nl/` apparaît dans `references.liens_cites()` avec
  `("nl", <nom>)`.
- [ ] **Step 2 :** lancer → FAIL ; implémenter ; `make test` → PASS.
- [ ] **Step 3 :** `make traduction` → rapport `en` inchangé (`git diff docs/audit/rapport-traduction.md` vide).
- [ ] **Step 4 :** passer `stop-slop` sur les ajouts de documentation.
- [ ] **Step 5 :** commit `chore: outils, CI et documentation multilingues`.

### Task 8 : Non-régression et PR

- [ ] **Step 1 :** **avant le dernier commit éventuel**, lancer
  `.venv/bin/python scripts/reference_sorties.py <scratchpad>/apres`. (Les dates de mise à
  jour viennent de Git : comparer deux sorties du même état Git.)
- [ ] **Step 2 :** `diff -r <scratchpad>/avant/site <scratchpad>/apres/site` → seules
  différences admises : `assets/i18n.js` si l'ordre des clés change (sinon aucune) et
  l'empreinte `?v=` qui en découle. Toute autre différence bloque.
- [ ] **Step 3 :** `cmp` sur `fr.xlsx`, `en.xlsx`, `pdf-en.html` → identiques.
- [ ] **Step 4 :** `make validate validate-en test` → PASS ; noter le nombre de tests.
- [ ] **Step 5 :** pousser la branche, ouvrir la PR (description passée par `stop-slop`,
  sans attribution). Ne pas fusionner sans l'accord de l'utilisateur.
