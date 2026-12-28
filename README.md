<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-blanc.svg">
    <img src="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-couleur.svg" alt="Institut du Numérique Responsable" width="300">
  </picture>
</p>

🇬🇧 [English version](README.en.md)

# Clausier Numérique Responsable

Vous achetez du matériel, du cloud, du logiciel, des prestations ou de l'IA ? Le clausier
vous fournit des clauses « numérique responsable » prêtes à coller dans vos consultations :
questionnaires pour évaluer les soumissionnaires (RFI/RFP) et exigences pour le cahier des
charges (CCAP & CCTP), chacune en deux niveaux, *Must have* et *Nice to have*.

La French Tech Corporate Community (FTCC) et l'Institut du Numérique Responsable (INR)
coordonnent le clausier. Il compte 102 clauses, réparties en six segments d'achat. La
version 2.0 (août 2026) a fixé le texte ; la version 2.1 (décembre 2026) ajoute la version
anglaise, la page des références citées et trois corrections du texte français ;
la version 2.2 (décembre 2026) ajoute une version néerlandaise pour la Belgique, en cours
de relecture.

*English: the **Sustainable IT Procurement Clause Book** is the English version of this
clause book, at https://clausier.institutnr.org/en/. The French version prevails.*

## Accéder au clausier

| | Lien |
|---|---|
| Page officielle | https://institutnr.org/clausier-numerique-ecoresponsable |
| Document PDF (V2, 44 pages, fait foi) | [clausier-numerique-responsable-v2.pdf](https://institutnr.org/wp-content/uploads/2026/09/clausier-numerique-responsable-v2.pdf) |
| Classeur Excel (catalogue, sélection, clauses retenues) | Réservé aux adhérents de l'INR : [espace membre](https://members.isit-europe.org/espace-membre/membres-ressources-inr#ressources-inr-nouveautes) |
| Document Word (un tableau par clause, à copier dans un CCTP) | Réservé aux adhérents de l'INR : [espace membre](https://members.isit-europe.org/espace-membre/membres-ressources-inr#ressources-inr-nouveautes) |
| Site de consultation (recherche, sélection, exports) | https://clausier.institutnr.org/ |
| Documents cités par le clausier | https://clausier.institutnr.org/references/ |
| Clauses au format texte | dossier [`content/clauses/`](content/clauses/) |

| English version | Link |
|---|---|
| Website | https://clausier.institutnr.org/en/ |
| PDF (61 pages, tagged) | [sustainable-it-procurement-clause-book-v2.pdf](https://github.com/Institut-du-Numerique-Responsable/clausier_nr_v2/releases/latest/download/sustainable-it-procurement-clause-book-v2.pdf) |
| Excel workbook | INR members only: [member area](https://members.isit-europe.org/espace-membre/membres-ressources-inr#ressources-inr-nouveautes) |
| Clauses as text | folder [`content/en/clauses/`](content/en/clauses/) |

## Le principe d'un clausier

Le clausier fonctionne comme une **bibliothèque de clauses prérédigées**. Vous y **prenez ce
que vous jugez utile** et vous l'intégrez à votre processus d'achat :

- dans une **consultation** ou un **sourcing**, pour interroger le marché ;
- dans un **RFI ou un RFP**, avec les questionnaires d'évaluation des soumissionnaires ;
- dans le **cahier des charges** (CCAP, CCTP) ou le **contrat**, avec les exigences suivies
  pendant l'exécution ;
- dans un avenant, une convention de service ou une politique d'achat interne.

Vous pouvez reprendre une clause telle quelle ou l'**ajuster à votre contexte** : périmètre
de l'achat, maturité du marché, règles de la commande publique, stratégie RSE, poids de
chaque critère. Une entreprise, une collectivité et une administration n'en feront pas le
même usage. Les deux niveaux vous aident à doser l'ambition : le *Must have* fixe le socle,
le *Nice to have* valorise les offres les plus avancées.

La licence CC BY 4.0 vous autorise à reprendre, modifier et intégrer les clauses, y compris
dans un cadre commercial, à condition de citer la source.

## Le dépôt

Le dépôt tient le texte des clauses en **Markdown, un fichier par clause**. Des scripts en
tirent le classeur Excel, le document Word, le site et les PDF traduits : pour corriger une
clause, vous modifiez son fichier Markdown, et la génération suivante met à jour ces livrables.

```
content/clauses/*.md     ──►  scripts/  ──►  dist/excel/   classeurs Excel (français, anglais, néerlandais)
content/en/clauses/*.md              ├──►  dist/word/    documents Word (mêmes langues)
content/nl/clauses/*.md              ├──►  dist/site/    site statique, /en/ et /nl/
     (sources)                       └──►  dist/pdf/     PDF anglais et néerlandais
```

Le PDF français reste le document V2 d'origine, qui fait foi. Le fichier publié
(`sources/diffusion/`) n'en diffère que par la mention de licence, CC BY 4.0. La version anglaise suit
le français : chaque fichier anglais garde l'empreinte du texte français qu'il traduit, et
les contrôles signalent une traduction en retard. Voir [docs/traduction.md](docs/traduction.md).

## Démarrer

Prérequis : Python 3.10 ou plus. Pour le PDF anglais : Pango (WeasyPrint). Facultatif :
poppler (`pdftotext`) et LibreOffice pour deux contrôles, Node.js pour le test du script
du site.

```sh
make install     # environnement .venv et dépendances
make validate    # contrôle des fichiers Markdown
make test        # tous les tests
make build       # validation, classeur Excel, site
make serve       # site sur http://127.0.0.1:8000/
```

| Commande | Effet |
|---|---|
| `make validate` | Schéma des en-têtes, identifiants, rubriques, notes, listes, liens internes |
| `make validate-en` | Traduction anglaise : en-têtes, rubriques alignées sur le français, notes d'adaptation |
| `make traduction` | État de la traduction ; écrit `docs/audit/rapport-traduction.md` |
| `make integrity` | Compare le Markdown au document V2 ; écrit `docs/audit/rapport-integrite.md` |
| `make excel` | `dist/excel/Clausier-Numerique-Responsable-V2.xlsx` |
| `make excel-en` | `dist/excel/Sustainable-IT-Procurement-Clause-Book-V2.xlsx` (traduction complète exigée) |
| `make word`, `make word-en` | `dist/word/`, document Word à copier dans un CCTP (même nom que le classeur, `.docx`) |
| `make pdf-en` | `dist/pdf/sustainable-it-procurement-clause-book-v2.pdf` (traduction complète exigée) |
| `make site` | `dist/site/`, français et anglais |
| `make test` | Tests documentaires, classeurs, site, PDF, traduction, références citées |
| `make deploy` | Publie le site sur l'hébergement OVH de l'INR, puis `make indexnow` |

## Organisation

| Dossier | Contenu |
|---|---|
| `content/clauses/<segment>/<ID>.md` | Une clause par fichier : en-tête YAML, rubriques du V2 |
| `content/segments/` | Introductions et définitions de chaque segment (texte du V2) |
| `content/pages/` | Pages du V2 hors clauses : enjeux, approche, comment lire, remerciements… |
| `content/site/` | Pages propres au site : mode d'emploi, méthodologie, contribuer, mentions légales |
| `content/en/` | Version anglaise, même arborescence que `content/` |
| `data/` | Segments et phases, rubriques autorisées, lexique, références, métadonnées, références citées |
| `data/en/` | Données anglaises et glossaire de traduction |
| `data/i18n/` | Libellés du site, des classeurs et du PDF (`fr.yml`, `en.yml`) |
| `schemas/` | Schémas JSON de l'en-tête d'une clause, française et anglaise |
| `scripts/` | Validation, intégrité, traduction, génération Excel, Word, site et PDF, déploiement |
| `site/assets/` | Feuille de style et script du site |
| `sources/` | Documents d'origine figés, PDF français publié (`diffusion/`) et empreintes (`manifest.yml`) |
| `tests/` | Tests (`unittest`, aucune dépendance de test) |
| `docs/` | Architecture, modèle documentaire, traduction, maintenance, publication, charte, audit |

## Une clause

```markdown
---
id: CLD-Q-01
titre: PUE
segment: cloud
sous_segment: null
phase: questionnaire
section: '3.2'
ordre: 1
statut: validee
version: '2.0'
source: {document: clausier-numerique-responsable-v2.odt, section: '3.2', page_pdf: 20, …}
---

# PUE

## Exigence
…
## Niveau 1 (Must have)
…
```

Le détail est dans [docs/modele-documentaire.md](docs/modele-documentaire.md).

## Publication

La page du clausier sur institutnr.org renvoie vers le site, les PDF et ce dépôt. Chaque
Release GitHub joint le PDF français, le PDF anglais et l'archive du site sous des noms
fixes. Les adhérents de l'INR téléchargent les classeurs Excel et les documents Word, français et anglais, depuis
l'espace membre : voir
[docs/publication.md](docs/publication.md).

## Contribuer

Signaler une erreur, proposer une correction ou une clause : voir
[CONTRIBUTING.md](CONTRIBUTING.md). Aucune connaissance de Git n'est nécessaire pour ouvrir
un signalement. Les modifications sont validées par les mainteneurs désignés par l'INR
([GOVERNANCE.md](GOVERNANCE.md)).

## Crédits

**Paul Saulnier** — Contribution initiale à la structuration et à la préparation du classeur
Excel du Clausier Numérique Responsable V2. 

**Damien Vouzellaud** (Groupe EDF) : conception du format Word du clausier. Merci à Damien et
à **Richard Bury** (Groupe EDF) pour cette contribution. Liste complète : [CONTRIBUTORS.md](CONTRIBUTORS.md).

## Licence

Contenu sous **CC BY 4.0** : réutilisation et modification libres, y compris commerciales,
à condition de citer la source (« Clausier Numérique Responsable, Institut du Numérique
Responsable (INR) et French Tech Corporate Community (FTCC), licence CC BY 4.0 ») et
d'indiquer les modifications. Licence du code à choisir. Détails : [LICENSE.md](LICENSE.md).

Page officielle : https://institutnr.org/clausier-numerique-ecoresponsable

Contact : `contact@institutnr.org`
