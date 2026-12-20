# Version anglaise : traduction et adaptation

Le clausier existe en anglais depuis la version 2.1.0 (8 décembre 2026), sous le nom
**Sustainable IT Procurement Clause Book**. Il s'adresse aux groupes internationaux et aux
lecteurs non francophones, en Belgique et en Suisse par exemple. **La version française fait
foi** : chaque texte anglais en dérive et le dit.

| Livrable anglais | Où |
|---|---|
| Site | https://clausier.institutnr.org/en/ |
| PDF balisé (PDF/UA-1, 61 pages) | Release GitHub, `sustainable-it-procurement-clause-book-v2.pdf` |
| Classeur Excel | Espace membre de l'INR, `Sustainable-IT-Procurement-Clause-Book-V2.xlsx` |

## Fichiers

L'anglais reprend l'arborescence française sous `content/en/` et `data/en/`, avec les mêmes
noms de fichiers.

| Français | Anglais |
|---|---|
| `content/clauses/<segment>/<ID>.md` | `content/en/clauses/<segment>/<ID>.md` |
| `content/segments/<slug>.md` | `content/en/segments/<slug>.md` |
| `content/pages/<nom>.md` | `content/en/pages/<nom>.md` |
| `content/site/<nom>.md` | `content/en/site/<nom>.md` |
| `data/lexique.yml`, `segments.yml`, `references.yml`, `metadata.yml`, `colonnes.yml` | `data/en/…` |
| `data/i18n/fr.yml` (libellés du site, du classeur, du PDF) | `data/i18n/en.yml` |
| (aucun) | `data/en/glossaire-traduction.yml` (glossaire, adaptations, signalements) |

`data/references-citees.yml` sert les deux langues : chaque référence y porte un titre
français et un titre anglais (voir plus bas).

## En-tête d'une clause anglaise

```yaml
---
id: MAT-Q-04
titre: "Smartphones and tablets"
adaptation: true          # seulement si la clause adapte une référence française
traduction:
  source_sha256: '…'      # empreinte de la clause française traduite
  date: '2026-12-08'
---
```

Si la clause française porte un journal `modifications`, la clause anglaise en donne la
traduction, avec les mêmes dates dans le même ordre (`validate.py --lang en` le contrôle) :

```yaml
modifications:
  - date: '2026-12-08'
    description: "Level 1 (French text): … replaced by …"
```

La fiche anglaise affiche ce journal traduit. Sans traduction, elle affiche le journal
français, marqué `lang="fr"` pour les lecteurs d'écran ; un test signale l'oubli.

L'en-tête anglais ne répète ni le segment, ni la section, ni la phase : le site et les
livrables les lisent dans la clause française. Le schéma est
`schemas/clause-traduction.schema.json`.

## Rubriques

Chaque clause anglaise reprend les rubriques du français, en même nombre et dans le même
ordre (`data/en/colonnes.yml`) :

| Français | Anglais |
|---|---|
| Commentaires | Comments |
| Exigence / Exigences | Requirement / Requirements |
| Description / Spécifications de l'exigence | Description / Requirement specifications |
| Questions | Questions |
| Livrables | Deliverables |
| Niveau 1 (Must have) | Level 1 (Must have) |
| Niveau 2 (Nice to have) | Level 2 (Nice to have) |
| (aucune) | Adaptation note (dernière rubrique, clauses adaptées seulement) |

Les appels de note `[^n]` restent identiques au français.

## Règles de traduction

- **Fidélité** : même portée, mêmes chiffres, mêmes niveaux, aucune obligation ajoutée ou
  retirée. Une ambiguïté ou une coquille du français se traduit telle quelle, sauf sens
  évident ; dans les deux cas, une ligne de `signalements` la consigne.
- **Anglais britannique**, vocabulaire des institutions européennes : « organisation »,
  « programme », « licence », « data centre ».
- **Glossaire** : `data/en/glossaire-traduction.yml`, bloc `termes`. Par exemple :
  Titulaire → Contractor, Soumissionnaire → Bidder, Acheteur → Buyer, l'Entreprise (acheteur)
  → the Company, cahier des charges → specifications, sobriété → sufficiency, Numérique
  Responsable → Sustainable IT. Pour changer un terme, modifiez le glossaire puis tous les
  textes qui l'emploient.
- **Titres de documents français** : titre d'origine suivi d'une glose anglaise entre
  crochets, adresse inchangée.

## Adaptation internationale

Quand une clause cite une loi, une norme ou un dispositif propre à la France, le texte
anglais donne l'équivalent européen ou international et garde la référence française en
option pour la France (« in France »). Exemples :

| Référence française | Texte anglais |
|---|---|
| RGAA | WCAG d'abord (en Europe, « as incorporated in EN 301 549 »), puis RGAA en France |
| RGESN | « published by Arcep and Arcom », ou un référentiel équivalent hors de France (W3C WSG, GR491) |
| EA, ESAT, SIAE, ESS | catégories génériques ; article 20 de la directive 2014/24/UE (au moins 30 % de travailleurs handicapés ou défavorisés) |
| Indice de réparabilité | classe de réparabilité de l'étiquette énergie UE, EN 45554:2020, règlement ESPR |
| AFNOR Spec 2314 | « reference document for voluntary use (not a standard) » |

La clause adaptée porte `adaptation: true` et une dernière rubrique `## Adaptation note`.
Cette note explique l'écart, cite au moins une source officielle par son adresse et ne crée
aucune obligation. Le bloc `adaptations` du glossaire tient la liste des équivalences, avec
leurs sources et leur date de vérification.

## Empreintes et états

Chaque texte anglais garde l'empreinte SHA-256 du texte français qu'il traduit. Trois états
en découlent :

| État | Condition | Affichage sur le site anglais |
|---|---|---|
| traduite | empreinte égale à celle du français | texte anglais |
| périmée | le français a changé depuis | texte anglais et bandeau « translation out of date » |
| non traduite | aucun fichier anglais | texte français et bandeau ; page en `noindex`, hors sitemap, sans `hreflang` |

Le classeur et le PDF anglais ne se génèrent qu'avec une traduction complète : aucun texte
manquant, aucune traduction périmée.

## Quand le français change

1. Modifiez la clause française, avec son entrée `modifications`.
2. Lancez `make traduction` : la clause apparaît parmi les « traductions périmées » de
   `docs/audit/rapport-traduction.md`.
3. Reportez la modification dans le fichier anglais. Si elle touche une référence
   française, adaptez aussi la note d'adaptation.
4. Mettez l'empreinte à jour, après relecture seulement :

   ```sh
   .venv/bin/python scripts/traduction.py empreinte MAT-Q-04            # une clause
   .venv/bin/python scripts/traduction.py empreinte segments/ia          # un segment
   .venv/bin/python scripts/traduction.py empreinte pages/approche       # une page
   .venv/bin/python scripts/traduction.py empreinte site/mode-emploi     # une page du site
   .venv/bin/python scripts/traduction.py empreinte data/metadata.yml    # un fichier de données
   ```

5. `make validate-en traduction test`.

Une modification de `data/metadata.yml`, la version par exemple, rend aussi
`data/en/metadata.yml` périmé : mettez son empreinte à jour.

## Contrôles

`make validate-en` (`scripts/validate.py --lang en`) signale une erreur pour :

- un en-tête invalide, ou un fichier anglais sans fichier français ;
- un titre `#` différent du champ `titre` ;
- une rubrique inconnue, vide, en double, ou des rubriques différentes de celles du
  français ;
- une liste collée au paragraphe qui la précède (Python-Markdown afficherait les puces en
  texte) ;
- une note d'adaptation qui n'est pas la dernière rubrique, qui ne cite aucune adresse, ou
  qui ne correspond pas au champ `adaptation` ;
- des appels de note différents du français.

Une traduction périmée donne un avertissement. `make traduction` écrit l'état complet :
clauses traduites, textes manquants, traductions périmées, clauses adaptées.

## Signalements à l'INR

La traduction relève des défauts du texte français : coquilles, contradictions, références
périmées. Le bloc `signalements` du glossaire les consigne, sans les corriger dans
l'anglais. L'INR décide des corrections du français ; une correction suit la procédure
« Quand le français change ».

Points ouverts au 8 décembre 2026 : RIA31 non identifié (IA-Q-01), article 53(1)(a) de
l'AI Act (IA-Q-04), contradiction entre 78 et 30 critères (CLD-Q-11), termes de
compatibilité ascendante ou descendante.

## Références citées

`data/references-citees.yml` liste les documents cités par le clausier, dans les deux
langues : titre français, titre anglais, adresse, catégorie. Le site l'affiche sur
`/references/` et `/en/references/`, avec les clauses et les pages qui citent chaque
document. `scripts/references.py` retrouve ces citations par l'adresse ou, pour un document
cité sans lien, par ses `motifs` (expressions régulières cherchées dans le texte, hors
en-tête).

`tests/test_references.py` échoue si une adresse citée manque à la liste ou si une
référence ne sert à aucune clause ni aucune page. Si vous citez une nouvelle source dans une
clause ou une note d'adaptation, ajoutez-la à la liste :

```yaml
  - id: en-45554
    categorie: normes
    titre_fr: "EN 45554:2020, méthodes générales d'évaluation…"
    titre_en: "EN 45554:2020, general methods for the assessment…"
    url: "https://…"
    variantes: ["https://…"]      # facultatif : autre forme de l'adresse dans le contenu
    motifs: ['45554']             # facultatif : nom cité sans lien
```

## Relecture

Pour chaque segment, un relecteur distinct de l'auteur de la traduction a relu le texte.
Deux relecteurs ont ensuite repris l'ensemble avant publication, l'un pour le code, l'autre
pour la cohérence du contenu. Les décisions de
l'INR et les choix de traduction figurent dans le glossaire et dans le CHANGELOG.

## Autres langues : néerlandais et allemand

Le néerlandais (`nl`, Belgique) et l'allemand (`de`, Luxembourg, Allemagne, Suisse) suivent
le modèle anglais : mêmes dossiers `content/<lang>/` et `data/<lang>/`, mêmes empreintes,
mêmes états. La conception figure dans
`docs/superpowers/specs/2026-12-20-traduction-nl-de-design.md`.

`data/langues.yml` règle trois choses :

| Clé | Rôle |
|---|---|
| `site` | langues publiées sur le site, dans l'ordre du sélecteur ; une langue n'y entre qu'avec une traduction complète |
| `pays` | pays de l'adaptation nationale de chaque langue, avec le titre de leur sous-partie dans la note d'adaptation |
| `bandeau_travaux` | bandeau « travaux en cours » de la langue sur le site, en page 2 du PDF et sur la feuille de présentation du classeur |

Ce fichier ne date pas le contenu : le basculer ne change aucune date de mise à jour.

### Adaptation nationale

Une clause néerlandaise ou allemande qui adapte une référence française porte, en plus de
`adaptation: true` :

```yaml
adaptation_pays: [LU, DE, CH]   # pays de la langue concernés par l'adaptation
relecture: a_faire              # « relue » quand le chef de projet a validé la relecture
```

Sa note d'adaptation contient une sous-partie `### <pays>` par pays, dans l'ordre de
`data/langues.yml`, chacune avec au moins une source officielle. `validate.py --lang nl` (ou
`de`) contrôle ces règles. Une clause `relecture: a_faire` affiche une ligne discrète au-dessus
de sa note d'adaptation.

### Bandeau et retours des lecteurs

Le bandeau invite les lecteurs à signaler une erreur. Sur le site, son lien ouvre un courriel
vers l'adresse `contact.propositions` de `data/metadata.yml`, avec un sujet prérempli :
`[Clausier NL] COM-E-01`. Le site n'héberge aucun formulaire et ne garde aucune donnée.
Libellés : `bandeau.travaux`, `bandeau.retour`, `bandeau.relecture`, `retours.sujet`
(`{code}`, `{page}`, `{titre}`), `retours.corps` (`{url}`, puis une ligne « pays » à remplir
par le lecteur) dans `data/i18n/<lang>.yml`. Chaque langue fournit aussi `nom_langue` (nom
dans le sélecteur), `og_locale` (`nl_BE`, `de_DE`) et `pdf.fichier` (nom fixe du PDF).
`clausier.langues_site()` refuse une langue publiée dont une de ces clés manque et nomme
la clé.

### Commandes

```sh
make validate-nl        # contrôle de content/nl/ et data/nl/
make traduction-nl      # docs/audit/rapport-traduction-nl.md
make excel-nl pdf-nl    # livrables, refusés tant que la traduction est incomplète
```

Le PDF d'une langue porte le nom fixe de `pdf.fichier` dans `data/i18n/<lang>.yml`. La
Release joint le PDF de chaque langue présente ; un PDF qui échoue n'empêche pas la Release.
