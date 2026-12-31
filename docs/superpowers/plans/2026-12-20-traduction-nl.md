# Version néerlandaise (PR 2) : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** traduire le clausier en néerlandais de Belgique, adapter au droit belge les
références françaises, et produire le site `/nl/`, le PDF et le classeur néerlandais.

**Architecture :** contenu seulement, sur la chaîne de la PR #22 (`data/langues.yml`,
`validate.py --lang nl`, `build_pdf.py --lang nl`, `build_excel.py --lang nl`). La
recherche juridique belge vient avant la traduction : elle fixe le bloc `adaptations` du
glossaire, que les clauses appliquent ensuite.

**Tech Stack :** Markdown + YAML, scripts Python du dépôt, recherche web (Justel, eTaamb,
codex.vlaanderen.be, EUR-Lex).

**Spec :** `docs/superpowers/specs/2026-12-20-traduction-nl-de-design.md` (sections 2, 3, 5,
6). Modèle : `docs/traduction.md` et la version anglaise (`content/en/`, `data/en/`).

## Contraintes globales

- Prérequis : PR #22 fusionnée dans `main`. Branche `feat/traduction-nl` depuis `main` à jour.
- Traduire depuis le français (`content/`, `data/`), jamais depuis l'anglais. L'anglais sert
  seulement à repérer les clauses qui citent une référence française.
- Fidélité : même portée, mêmes chiffres, mêmes niveaux, aucune obligation ajoutée ou retirée
  (`docs/traduction.md`, « Règles de traduction »).
- Néerlandais de Belgique, vocabulaire de l'administration fédérale et flamande, orthographe
  du Groene Boekje.
- Acheteur public et privé : termes neutres pour l'acheteur ; le droit des marchés publics
  vaut pour l'acheteur public seulement, et la note le dit.
- Clause adaptée : `adaptation: true`, `adaptation_pays: [BE]`, `relecture: a_faire`, note
  d'adaptation avec `### België`, la référence française citée en tête de la note, au moins
  une source officielle par son adresse. Sans équivalent belge, la note le dit.
- Titre provisoire : « Clausulebundel duurzame digitale aankopen ». À faire valider par le
  chef de projet avant la publication (Task 9).
- `bandeau_travaux: nl: true` reste actif.
- Commits sous `Guillaume G. <1760659+gridboy@users.noreply.github.com>`, compte `gh` `gridboy`, sans
  mention de Claude. Vérifier avant le premier commit.
- Aucune publication (déploiement, Release, IndexNow, data.gouv) sans accord explicite.

## Points de vigilance

1. Une source belge citée qui ne répond plus ou qui a changé d'adresse : chaque URL de note
   répond 200 (Task 2, `scripts/controle_sources.py`).
2. Un chiffre, un seuil ou une date du français qui change à la traduction : contrôle
   automatique des nombres hors note d'adaptation (Task 1, `scripts/controle_chiffres.py`).
3. Une compétence régionale (accessibilité, économie sociale) citée au seul niveau fédéral :
   chaque entrée `adaptations` indique `niveau: federal | vlaanderen | brussel | eu` (Task 2).
4. Une adresse belge nouvelle absente de `data/references-citees.yml` : `test_references`
   échoue (Task 3).
5. Un libellé i18n oublié : `langues_site()` le refuse (PR #22) ; test de clés nl = en (Task 1).

---

### Task 1 : Squelette néerlandais et contrôles

**Files :**
- Create : `data/i18n/nl.yml` (toutes les clés de `en.yml`, traduites ; `lang: "nl"`,
  `og_locale: "nl_BE"`, `nom_langue: "Nederlands"`, `excel.fichier` et `pdf.fichier` :
  `Clausulebundel-Duurzame-Digitale-Aankopen-V2.xlsx`,
  `clausulebundel-duurzame-digitale-aankopen-v2.pdf` ; clés `bandeau.travaux`,
  `bandeau.retour`, `bandeau.relecture`, `retours.sujet`, `retours.corps`)
- Create : `data/nl/colonnes.yml` (rubriques en néerlandais, `Aanpassingsnota` pour
  `note_adaptation`), `data/nl/glossaire-traduction.yml` (bloc `termes` : les 57 termes du
  glossaire anglais, plus `Titulaire → Opdrachtnemer`, `Soumissionnaire → Inschrijver`,
  `Acheteur → Koper`, `l'Entreprise → de Onderneming` ; blocs `adaptations` et
  `signalements` vides)
- Create : `scripts/controle_chiffres.py`
- Test : `tests/test_traduction_nl.py`

**Interfaces :**
- Produces : `controle_chiffres.ecarts(lang: str) -> list[tuple[str, set, set]]` :
  `(identifiant, nombres du français absents, nombres ajoutés)` par clause traduite, rubriques
  hors note d'adaptation ; nombres = `\d+(?:[.,]\d+)?` normalisés (virgule = point).

- [ ] **Step 1 : tests qui échouent** :
  - `test_cles_i18n_nl` : clés de `nl.yml` (à plat) ⊇ clés de `en.yml`.
  - `test_controle_chiffres_detecte` : bac à sable, clause nl avec `30 %` au lieu de `20 %`
    → `ecarts("nl")` contient l'identifiant.
- [ ] **Step 2 :** lancer → FAIL ; écrire les fichiers et le script ; → PASS.
- [ ] **Step 3 :** `make validate-nl` → 0 erreur ; commit `feat(nl): libellés, rubriques, glossaire, contrôle des chiffres`.

### Task 2 : Recherche juridique belge

**Files :**
- Modify : `data/nl/glossaire-traduction.yml` (bloc `adaptations`)
- Create : `scripts/controle_sources.py` (requête HEAD puis GET, User-Agent de navigateur,
  code 200 attendu ; liste les échecs)

Périmètre : chaque entrée `adaptations` de `data/en/glossaire-traduction.yml` (19 entrées)
et chaque clause française qui cite un texte français (repérage : `grep` sur RGAA, RGESN,
code de la commande publique, CCAP, UGAP, ESAT, SIAE, EA, ESS, AGEC, REEN, indice de
réparabilité, Arcep, Arcom, CNIL, ANSSI, SecNumCloud, AFNOR). Pour chaque référence :

```yaml
  - reference_fr: "…"
    clauses: [ID, …]
    equivalent_be: "…"          # texte néerlandais tel qu'il entrera dans les clauses
    niveau: federal | vlaanderen | brussel | eu
    sources: ["https://…"]      # Justel, eTaamb, codex.vlaanderen.be, EUR-Lex, sites officiels
    verifie: "AAAA-MM-JJ"
    sans_equivalent: false      # true : la note le dit, rien n'est inventé
```

- [ ] **Step 1 :** recenser les références (liste dans le message de commit).
- [ ] **Step 2 :** rechercher chaque équivalent sur les sources officielles ; consigner.
- [ ] **Step 3 :** `python scripts/controle_sources.py data/nl/glossaire-traduction.yml` →
  aucune adresse en échec.
- [ ] **Step 4 :** commit `feat(nl): équivalences belges des références françaises`.

### Task 3 : Données traduites

**Files :**
- Create : `data/nl/segments.yml`, `lexique.yml`, `references.yml`, `metadata.yml` (bloc
  `traduction` avec l'empreinte du français, comme `data/en/`)
- Modify : `data/references-citees.yml` : `titre_nl` pour chaque référence ; nouvelles
  références belges de la Task 2 (`titre_fr`, `titre_en`, `titre_nl`, catégorie)

- [ ] **Step 1 :** traduire ; poser les empreintes (`traduction.py --lang nl empreinte data/…`).
- [ ] **Step 2 :** `make validate-nl test` → 0 erreur, tests verts (dont `test_references`).
- [ ] **Step 3 :** commit `feat(nl): segments, lexique, références, métadonnées`.

### Task 4 : Pages

**Files :** `content/nl/pages/*.md` (7), `content/nl/segments/*.md` (6),
`content/nl/site/*.md` (7). `mode-emploi` dit que la version française fait foi, que les
adaptations visent le droit belge et qu'elles sont en cours de relecture.

- [ ] **Step 1 :** traduire ; empreintes.
- [ ] **Step 2 :** `make validate-nl traduction-nl` → 0 erreur ; 20 pages traduites.
- [ ] **Step 3 :** commit `feat(nl): pages et introductions de segments`.

### Tasks 5 à 8 : Clauses, par segment

Un commit par segment : Task 5 `commun` (27), Task 6 `materiels` (24), Task 7 `cloud` (18),
Task 8 `prestations` (13), `logiciels` (11), `ia` (9).

**Files :** `content/nl/clauses/<segment>/<ID>.md`, en-tête selon
`schemas/clause-traduction.schema.json`.

- [ ] **Step 1 :** traduire chaque clause du segment ; appliquer le glossaire et les
  adaptations de la Task 2 ; consigner ambiguïtés et coquilles dans `signalements`.
- [ ] **Step 2 :** `make validate-nl` → 0 erreur ;
  `python scripts/controle_chiffres.py nl` → aucun écart pour le segment, ou chaque écart
  justifié dans `signalements`.
- [ ] **Step 3 :** relecture de fidélité par un relecteur distinct du traducteur (sous-agent
  frais, texte français et néerlandais côte à côte) ; corriger.
- [ ] **Step 4 :** commit `feat(nl): clauses du segment <segment>`.

### Task 9 : Livrables et publication sur le site

**Files :**
- Create : `site/assets/og-nl.png` (1200 × 630, même composition que `og-en.png`)
- Modify : `data/langues.yml` → `site: [fr, en, nl]`
- Create : `tests/test_livrables_nl.py`

- [ ] **Step 1 : tests qui échouent** :
  - `test_site_nl_complet` : 102 fiches sous `nl/clausier/clauses/`, aucune en `noindex`.
  - `test_pdf_nl` : `build_pdf.build(tmp, lang="nl")` sans `force` réussit ; texte du PDF
    (`pdftotext`) contient le titre néerlandais.
  - `test_excel_nl` : `build_excel.build(tmp, lang="nl")` sans `force` réussit ; feuille 1,
    A2 = texte du bandeau.
- [ ] **Step 2 :** lancer → FAIL ; ajouter `nl` au site et l'image ; → PASS.
- [ ] **Step 3 :** faire valider le titre néerlandais par le chef de projet.
- [ ] **Step 4 :** `make test` ; non-régression FR/EN avec `reference_sorties.py`
  (seules différences admises : sélecteur de langue, `hreflang` nl, sitemap, `llms.txt`).
- [ ] **Step 5 :** commit `feat(nl): version néerlandaise publiée sur le site`.

### Task 10 : Revue et PR

- [ ] **Step 1 :** revue de toute la branche (sous-agent frais) : code, fidélité sur un
  échantillon de 15 clauses, notes d'adaptation et sources.
- [ ] **Step 2 :** corrections, chacune vérifiée.
- [ ] **Step 3 :** PR (description passée par `stop-slop`). Ne pas fusionner sans accord.
- [ ] **Step 4 :** après fusion et déploiement autorisés : brouillon du courriel à Thieux et
  Jules (spec §6), soumis au chef de projet.
