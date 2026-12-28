# Architecture

## Principe

Le Markdown est la seule source éditoriale. Les scripts génèrent les livrables ; personne
ne les modifie à la main, et deux générations du même contenu donnent les mêmes fichiers.

```
sources/originaux/  ──(migration unique, octobre 2026)──────────►  content/ + data/
                                                                       │
                       scripts/validate.py  ◄──────────────────────────┤
                       scripts/check_integrity.py (face au V2) ◄───────┤
                                                                       ├──► scripts/build_excel.py ──► dist/excel/*.xlsx  (fr, en)
content/en/ + data/en/ (traduction) ──► scripts/validate.py --lang en ─┼──► scripts/build_site.py  ──► dist/site/ et dist/site/en/
             scripts/traduction.py (empreintes, état) ◄────────────────┴──► scripts/build_pdf.py   ──► dist/pdf/ (anglais)
```

`scripts/clausier.py` lit le référentiel (clauses, pages, données) pour tous les autres
scripts, dans les deux langues. Il ne dépend que de PyYAML.

| Script | Rôle |
|---|---|
| `clausier.py` | Chargement des clauses, pages, segments et données ; fusion d'une traduction avec la clause française |
| `validate.py` | Contrôle du français ; `--lang en` contrôle la traduction |
| `check_integrity.py` | Comparaison au document V2 (ODT et PDF) |
| `traduction.py` | Empreintes (`empreinte`) et état de la traduction (`etat`) |
| `references.py` | Liste des références citées et recherche des citations |
| `build_excel.py` | Classeurs Excel, `--lang fr` ou `en` |
| `build_word.py` | Documents Word (python-docx) ; textes repris de `Classeur.rows_for`, donc identiques au classeur |
| `build_site.py` | Site statique bilingue |
| `build_pdf.py` | PDF balisé d'une langue traduite (WeasyPrint, PDF/UA-1), `--lang` |
| `deploy_ovh.sh`, `indexnow.py` | Déploiement sur OVH, signalement aux moteurs IndexNow |
| `odt_extract.py` | Lecture de l'ODT V2 pour le contrôle d'intégrité |

## Décisions

| Décision | Choix | Raison |
|---|---|---|
| Source de référence | Markdown + en-tête YAML, un fichier par clause | Lisible, modifiable dans le navigateur GitHub, diff ligne à ligne, aucun outil propriétaire |
| Référence | Le PDF V2 fait foi ; l'ODT dont il est le rendu sert à l'extraction ; le classeur n'est pas une source textuelle | L'ODT donne la structure exacte des tableaux ; chaque texte extrait est vérifié dans le PDF ; le classeur porte des altérations de copier-coller (voir audit) |
| Outillage | Python seul | Un seul langage pour validation, Excel et site ; 5 dépendances figées |
| Générateur de site | Script Python maison (~400 lignes) plutôt qu'Astro | Astro ajouterait Node et plusieurs centaines de paquets npm pour 120 pages simples ; le script n'a que PyYAML et Markdown comme dépendances et reste lisible par un contributeur Python |
| Base de données, back-end | Aucun | 102 fichiers suffisent ; la sélection est stockée dans le navigateur |
| Classeur | openpyxl, formules INDEX/MATCH, aucune macro | Compatible Excel 2007+ et LibreOffice ; pas de FILTER (Excel 365 seulement) |
| Hébergement | OVH mutualisé de l'INR (cluster127), par `rsync` | Infrastructure déjà utilisée par l'INR (esr.institutnr.org) ; `.htaccess` avec CSP stricte ; GitHub garde les sources et les Releases |
| Traduction | Fichiers parallèles sous `content/en/`, empreinte SHA-256 du français dans chaque fichier | Un traducteur travaille fichier par fichier ; une modification du français rend la traduction « périmée » sans rien casser ; le site affiche le français tant qu'une clause n'est pas traduite |
| Libellés d'interface | `data/i18n/<langue>.yml`, clés identiques dans toutes les langues (test) | Une seule source pour le site, les classeurs et le PDF |
| PDF anglais | WeasyPrint, CSS paged media, balisage PDF/UA-1 | Python seul, pas de navigateur sans tête ; le PDF français reste le document V2 d'origine, qui fait foi |

## Site

- 250 pages HTML statiques, dont 125 en anglais sous `en/`. Adresses relatives : le site
  fonctionne à la racine d'un domaine, dans un sous-dossier ou ouvert en local.
- Adresse stable par clause : `clausier/clauses/<ID>/`, et `en/clausier/clauses/<ID>/`.
- Chaque page porte ses balises `hreflang` (fr, en, x-default) et un lien de bascule vers
  l'autre langue. Une page anglaise périmée affiche un bandeau ; une page non traduite
  sert le français avec un bandeau et passe en `noindex`.
- Référencement : description propre à chaque page (`descriptions` dans
  `data/i18n/<langue>.yml` ; début du texte pour une fiche), image de partage
  `assets/og-<langue>.png` (1200 × 630), JSON-LD `Dataset`, `CreativeWork` et
  `BreadcrumbList`, sitemap, `robots.txt`, `llms.txt` et `llms-full.txt` pour les moteurs
  génératifs, page FAQ balisée `FAQPage`. `tests/test_seo.py` contrôle les balises.
- Date de mise à jour : `clausier.date_maj()` lit l'historique Git (un seul `git log`) ;
  une page prend la date de ses sources (clause française et traduction, page Markdown),
  les autres pages la date du dernier commit sur `content/` ou `data/`. Hors d'un dépôt
  Git, le site se génère sans date.
- Page `references/` (et `en/references/`) : documents cités, générée depuis
  `data/references-citees.yml`.
- Un seul fichier CSS (~10 Ko) et un seul script (~11 Ko), aucune police téléchargée,
  aucune ressource externe, aucun cookie, aucun traceur.
- Amélioration progressive : sans JavaScript, le catalogue et toutes les fiches restent
  consultables ; filtres, recherche et sélection demandent JavaScript.
- Recherche plein texte : `donnees/clauses.json` (~100 Ko) chargé seulement à la première
  recherche ou sur la page « Ma sélection ».
- Sélection : identifiants dans `localStorage` ; exports Markdown, CSV (séparateur `;`,
  BOM UTF-8 pour Excel), texte, impression PDF par le navigateur.

## Classeur

Feuilles : Présentation, Catalogue, Sélection, Clauses retenues, Lexique, Références,
Crédits. Le classeur anglais porte les mêmes feuilles (Presentation, Catalogue, Selection,
Selected clauses, Glossary, References, Credits), une colonne « Adaptation note » et la
valeur « Yes ». La colonne « Retenir » de la feuille Sélection (liste Oui/Non) alimente un rang
(`COUNTIF`), que la feuille Clauses retenues lit par `INDEX/MATCH`. Le fichier est
reproductible octet pour octet (dates figées dans l'archive).

## PDF

Le PDF français reste le document V2 d'origine, qui fait foi. Le fichier publié
(`sources/diffusion/`) n'en diffère que par la mention de licence, CC BY 4.0. `scripts/build_pdf.py` génère le PDF anglais avec WeasyPrint : couverture, table
des matières, pages du document, segments et clauses dans l'ordre du V2, lexique. Le
script balise le fichier (PDF/UA-1) pour les lecteurs d'écran. Le script refuse de générer le PDF
si une traduction manque ou a pris du retard sur le français. La page « Ma sélection » du
site s'imprime aussi en PDF.

## Écoconception

Mesures en place, contrôlées par `tests/test_livrables.py` :

| Contrôle | Seuil |
|---|---|
| Poids d'une page HTML | ≤ 60 Ko (catalogue : 46 Ko ; fiche : ~5 Ko) |
| CSS | ≤ 15 Ko |
| JavaScript | ≤ 15 Ko, aucune bibliothèque |
| Données JSON | ≤ 200 Ko, chargées à la demande |
| Ressources externes | aucune |

Ces chiffres ne prouvent pas à eux seuls l'écoconception du service. Points à instruire
avec le RGESN (référentiel général d'écoconception de services numériques, Arcep/Arcom/ADEME)
et le RGAA 4.1 pour l'accessibilité : audit RGAA complet par une personne qualifiée,
déclaration d'accessibilité, mesure EcoIndex ou GreenIT-Analysis sur le site publié,
déclaration d'écoconception RGESN. Les versions de ces référentiels sont à vérifier au moment
de l'audit.
