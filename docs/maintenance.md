# Maintenance

## Installer

```sh
make install          # .venv + requirements.txt
```

Outils facultatifs : `pdftotext` (paquet poppler) pour `make integrity`, LibreOffice pour le
test de recalcul du classeur, Pango pour le PDF anglais, Node.js pour le test du script du
site. Sans eux, les tests concernés s'arrêtent sans échouer ; la CI les lance tous.

## Cycle courant

```sh
make validate         # après toute modification de content/ ou data/
make validate-en      # après toute modification de content/en/ ou data/en/
make traduction       # traductions manquantes ou périmées
make test             # avant toute pull request
make build serve      # vérifier le rendu en local
```

## Tâches fréquentes

| Tâche | Où |
|---|---|
| Corriger une clause | `content/clauses/<segment>/<ID>.md`, avec une entrée `modifications` ; reporter la correction dans `content/en/` (voir [traduction.md](traduction.md)) |
| Corriger un texte hors clauses (segment, page du V2) | Le fichier sous `content/segments/` ou `content/pages/`, avec une entrée `modifications` dans l'en-tête : `date`, `description`, `texte_v2` (le paragraphe d'origine) |
| Traduire ou mettre à jour une traduction | `content/en/…`, puis `scripts/traduction.py empreinte <cible>` |
| Ajouter un document cité | `data/references-citees.yml` (titres français et anglais) ; `tests/test_references.py` le vérifie |
| Modifier un libellé du site, du classeur ou du PDF | `data/i18n/fr.yml` et `data/i18n/en.yml` (mêmes clés) |
| Ajouter une clause | Copier une clause de la section ; nouvel `id`, `ordre`, `statut: brouillon` |
| Retirer une clause | `statut: archivee` ; ne pas supprimer le fichier |
| Ajouter un segment ou une section | `data/segments.yml` (préfixe d'identifiant, phase), puis `schemas/clause.schema.json` si nouveau préfixe |
| Ajouter une rubrique | `data/colonnes.yml` (titre et colonne Excel) |
| Modifier le lexique, les références | `data/lexique.yml`, `data/references.yml` |
| Modifier une page du site | `content/site/*.md` et `content/en/site/*.md` ; mise en page dans `scripts/build_site.py` |
| Changer le style | `site/assets/style.css` (budget 15 Ko) |
| Publier une version | `CHANGELOG.md`, `data/metadata.yml` (version), empreinte de `data/metadata.yml`, tag Git `vX.Y.Z` (voir [publication.md](publication.md)) |

## Migration initiale

`scripts/migrate.py` a produit `content/` à partir de l'ODT V2. **Ne le relancez pas** sur un
dépôt où des clauses ont été modifiées : il refuse d'écrire si des clauses existent, sauf
`--force`, qui écraserait tout. `scripts/audit_compare.py` et `scripts/odt_extract.py`
restent utiles au contrôle d'intégrité.

## Contrôle d'intégrité

`make integrity` compare chaque clause au V2. Une clause modifiée sans entrée
`modifications` fait échouer le contrôle, à dessein : consignez toute modification du texte
officiel. Pour un paragraphe hors tableau (segment, page), l'entrée `modifications` donne
le texte d'origine dans `texte_v2` ; le rapport le compte parmi les « paragraphes hors
tableaux modifiés avec journal ».

État au 8 décembre 2026 : 100 clauses identiques au V2, 2 modifiées avec leur journal
(MAT-Q-04, DEV-Q-02), 1 paragraphe hors tableau modifié (segment IA, 6.2.1).

## Tests

| Fichier | Couvre |
|---|---|
| `tests/test_contenu.py` | Référentiel français, validation, intégrité |
| `tests/test_livrables.py` | Classeur et site français, poids des pages, script du site |
| `tests/test_traduction.py` | Validation de la traduction, empreintes, états |
| `tests/test_site_en.py` | Site anglais, `hreflang`, bandeaux, libellés |
| `tests/test_excel_en.py` | Classeur anglais |
| `tests/test_pdf_en.py` | PDF anglais, balisage, workflow de Release |
| `tests/test_references.py` | Page des références citées |

Lancer les tests réécrit `docs/audit/rapport-integrite.md` : annulez ce changement avec
`git checkout` s'il ne vient que de la date. Pour régénérer les fichiers de référence des
tests (classeur français, page des références) après une modification voulue :
`CLAUSIER_MAJ_REFERENCE=1 .venv/bin/python -m unittest tests.test_livrables`.

## Publication

La CI (`.github/workflows/ci.yml`) valide le français et l'anglais, teste et génère les
livrables sur chaque pull request. La publication (`.github/workflows/publication.yml`) se
lance sur un tag de version : elle crée une Release GitHub avec le PDF du V2, le PDF
anglais et une archive du site, sous des noms fixes cités par la page WordPress de l'INR.
Le PDF anglais est une étape non bloquante : une traduction en retard n'empêche pas la
Release française. `make deploy` publie le site sur OVH. Détails, liens et archivage : [publication.md](publication.md).
