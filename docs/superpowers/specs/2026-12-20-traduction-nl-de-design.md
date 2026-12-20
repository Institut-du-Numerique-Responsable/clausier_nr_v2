# Versions néerlandaise et allemande du clausier : conception

Date : 20 décembre 2026. Statut : à approuver.

## Intention

L'INR veut proposer le clausier aux acheteurs belges, luxembourgeois, allemands et suisses
dans leur langue, avec les trois livrables de la version anglaise : site, PDF balisé,
classeur Excel. Le français reste le texte qui fait foi.

- **Néerlandais (`nl`)** : lecteurs belges (Flandre, Bruxelles).
- **Allemand (`de`)** : lecteurs du Luxembourg, d'Allemagne et de Suisse.

Le texte ne se contente pas de traduire : il adapte chaque référence au droit français au
droit national du lecteur, là où l'anglais renvoie à un équivalent européen.

## Objectifs

1. La chaîne de production gère N langues ; le français et l'anglais sortent inchangés.
2. `content/nl/`, `data/nl/` et `content/de/`, `data/de/` complets (102 clauses, segments,
   pages, pages du site, lexique, références, libellés).
3. Adaptations nationales sourcées : Belgique pour `nl` ; Luxembourg, Allemagne et Suisse
   pour `de`.
4. Un bandeau « travaux en cours » invite les lecteurs à signaler erreurs et suggestions.
5. Site `/nl/` et `/de/`, PDF NL et DE en Release GitHub, classeurs NL et DE dans l'espace
   membre.

## Hors périmètre

- L'Autriche (décision du 20/12/2026).
- La Communauté germanophone de Belgique (décision du 20/12/2026).
- Les lois des Länder allemands au-delà d'une mention générique.
- Le droit cantonal suisse au-delà de l'AIMP/IVöB.
- Un formulaire de contact hébergé (étape ultérieure possible, voir « Retours »).
- La traduction du PDF V2 original (le PDF français reste celui du V2).

## Anti-objectifs

- Une adaptation qui invente une obligation ou un équivalent national absent du droit.
- Une traduction qui change la portée, un chiffre ou un niveau d'une clause.
- Une régression du site français ou anglais (URL, contenu, `hreflang`, sitemap).
- Une page `/nl/` ou `/de/` majoritairement en français mise en ligne.

## Contraintes

- Le modèle de `docs/traduction.md` s'applique tel quel : mêmes noms de fichiers, empreinte
  SHA-256 du français dans chaque en-tête, états traduite, périmée, non traduite.
- Classeur et PDF ne se génèrent qu'avec une traduction complète (règle existante).
- Licence CC BY 4.0 : la traduction est permise, avec mention de la source.
- Le site reste statique sur OVH, sans code serveur.
- Je ne peux pas garantir seul la justesse juridique des adaptations : le bandeau et le
  champ `relecture` rendent cet état visible.

## Approches considérées

| Approche | Pour | Contre | Choix |
|---|---|---|---|
| A. Traduire depuis l'anglais (pivot), équivalents européens | rapide, 19 notes réutilisables | erreurs de l'anglais propagées, texte peu utile à un acheteur national | écartée |
| B. Traduire depuis le français, adaptation au droit national | fidèle à la source qui fait foi, texte utilisable localement | recherche juridique pour 4 droits, relecture humaine nécessaire | **retenue** (utilisateur, 20/12) |
| C. Traduire depuis le français, équivalents européens seulement | rapide, peu de risque juridique | ne parle à aucun acheteur national | écartée par l'utilisateur |

## Décisions de l'utilisateur

- Adaptation au droit national (approche B).
- Allemand : Luxembourg, Allemagne, Suisse ; pas l'Autriche.
- Suisse : citer la directive ou le règlement européen **pour information**, puis le texte
  suisse applicable.
- Bandeau sur un ton mesuré : travaux en cours, retours bienvenus.
- Retours par e-mail à `contact@institutnr.org` ; formulaire envisagé plus tard.

## Conception

### 1. Chaîne multilingue (PR 1, sans contenu)

Généraliser les points qui supposent deux langues :

| Fichier | Changement |
|---|---|
| `scripts/clausier.py:26` | `LANGUES = ("fr", "en", "nl", "de")` ; une langue sans dossier `content/<lang>/` reste inactive (aucune sortie) |
| `scripts/build_site.py:35` | `PREFIXES` dérivé de `LANGUES` (`<lang>/`) |
| `scripts/build_site.py:84, 254` | bascule remplacée par un sélecteur de langue (liste de liens, sans JS) |
| `scripts/build_site.py:610` | `titre_<lang>` lu dans `references-citees.yml`, repli sur `titre_en` puis `titre_fr` |
| `scripts/references.py:44-51` | boucle sur `LANGUES` |
| `scripts/build_pdf.py:30` | option `--lang` ; nom de fichier lu dans `data/i18n/<lang>.yml` |
| `scripts/traduction.py`, `validate.py` | `--lang` accepte toute langue traduite ; rapport par langue |
| `schemas/clause-en.schema.json` | renommé `clause-traduction.schema.json`, champs `relecture` et `adaptation_pays` ajoutés |
| `Makefile` | cibles `validate-%`, `excel-%`, `pdf-%` |
| `.github/workflows/ci.yml`, `publication.yml` | boucle sur les langues traduites ; PDF par langue non bloquant |
| `tests/test_*_en.py` | paramétrés par langue |

Contrôle de non-régression : avant la PR, capturer le site, le classeur et le PDF anglais
générés ; après, `diff` octet pour octet. Les références françaises existent déjà dans
`tests/donnees/`. Une seule différence acceptée : le sélecteur de langue, qui n'apparaît
qu'à partir de trois langues actives.

### 2. Adaptation nationale

**Quel droit s'applique.** Celui de l'acheteur : son pays d'établissement, ou le droit qui
régit le contrat. Le mode d'emploi traduit le dit une fois.

**Dans le corps de la clause**, la référence française devient l'exigence de fond suivie des
textes nationaux entre parenthèses, marqués par pays :

> … konform mit WCAG 2.1 AA (in Luxemburg: Gesetz vom 28. Mai 2019; in Deutschland: BITV 2.0;
> in der Schweiz: eCH-0059).

**Note d'adaptation** (dernière rubrique, comme en anglais) : une sous-partie par pays, avec
au moins une source officielle par son adresse.

- Belgique : droit fédéral (Justel, eTaamb), plus le droit flamand ou bruxellois quand la
  compétence est régionale (accessibilité numérique, par exemple).
- Luxembourg : Legilux.
- Allemagne : droit fédéral (gesetze-im-internet.de) ; mention générique des lois des Länder.
- Suisse : directive ou règlement européen « zur Information, in der Schweiz nicht
  unmittelbar anwendbar », puis texte suisse (fedlex.admin.ch). Sans équivalent contraignant,
  la note le dit.

**Glossaire par langue** : `data/<lang>/glossaire-traduction.yml`, mêmes blocs que l'anglais
(`termes`, `adaptations`, `signalements`). Chaque adaptation porte `pays`, `source`,
`verifie_le` et `relecture` (`a_faire`, `relue`, avec nom et date du relecteur).

**En-tête de clause** : `adaptation: true`, `adaptation_pays: [BE]` ou `[LU, DE, CH]`,
`relecture: a_faire | relue`.

Point de départ : les 32 clauses anglaises marquées `adaptation: true` et les 9 clauses qui
citent le droit français ; la liste exacte vient d'un repérage au début de chaque langue.

**Acheteur public et privé** (mon choix, aligné sur l'anglais et sur `content/site/faq.md`) :
les clauses servent aux deux. Le glossaire emploie des termes neutres pour l'acheteur
(NL *koper*, DE *Auftraggeber* au sens large ; « l'Entreprise » devient *de Onderneming*,
*das Unternehmen*). Les notes d'adaptation citent le droit des marchés publics en précisant
qu'il vaut pour l'acheteur public ; les règles de fond (accessibilité, ESPR, étiquette
énergie) valent pour tous.

**Référence française** (mon choix) : le corps de la clause ne la garde pas. La note
d'adaptation la cite en tête (« Französische Vorlage : RGAA »), pour la traçabilité vers le
texte qui fait foi.

**Textes luxembourgeois** (mon choix) : Legilux publie en français ; titre d'origine suivi
d'une glose entre crochets, comme l'anglais pour les titres français.

### 3. Règles de langue

- Néerlandais de Belgique : vocabulaire de l'administration fédérale et flamande
  (*aanbestedende overheid*, *opdrachtnemer*, *inschrijver*), orthographe officielle
  (Groene Boekje).
- Allemand standard avec ß ; termes de la VgV et de la directive 2014/24/UE dans sa version
  allemande (*öffentlicher Auftraggeber*, *Auftragnehmer*, *Bieter*).
- Fidélité : mêmes règles que l'anglais (`docs/traduction.md`, « Règles de traduction »).
- Titres proposés, à valider : NL « Clausulebundel duurzame digitale aankopen », DE
  « Klauselkatalog für nachhaltige IT-Beschaffung ».

### 4. Bandeau et retours

Bandeau sur toutes les pages `/nl/` et `/de/`, en page 2 du PDF, sur la feuille de
présentation du classeur. Ton : travaux en cours, retours bienvenus. Exemple DE :

> Diese Fassung ist in Arbeit: Übersetzung und Anpassung an das Recht in Luxemburg,
> Deutschland und der Schweiz werden noch geprüft. Ihre Hinweise helfen uns – schreiben Sie
> uns gern.

Une clause dont `relecture` vaut `a_faire` affiche en plus une ligne discrète au-dessus de sa
note d'adaptation.

Relecture (décision du 20/12) : le chef de projet organise les relectures et décide seul du
passage à `relue`. Le bandeau d'une langue tient à un réglage `bandeau_travaux` dans `data/langues.yml`, qu'il
bascule ; la ligne par clause suit le champ `relecture`. (Mon choix : `data/langues.yml` et non
`data/<lang>/metadata.yml`, dont l'empreinte rendrait les traductions périmées à chaque bascule.)

Lien de retour : `mailto:contact@institutnr.org` avec un sujet prérempli
`[Clausier NL|DE] <ID> – <libellé>` et un corps qui indique la page et le pays. Rien à
héberger, aucune donnée stockée. Un formulaire sur institutnr.org pourra remplacer ce lien
plus tard sans toucher au reste.

### 5. Livrables et diffusion

- Site : `/nl/` et `/de/`, `hreflang="nl"` et `hreflang="de"`, sitemap et `llms.txt` par
  langue. Une langue n'entre dans le site qu'une fois sa traduction complète.
- PDF : WeasyPrint PDF/UA-1, comme l'anglais ; Release GitHub, nom fixe par langue.
- Classeur : `build_excel.py --lang nl|de` ; espace membre via le mu-plugin
  `inr-member-clausier-download.php` (`&lang=nl|de`). Base : la branche de la PR #20 du dépôt
  `member`, qui porte la version de production avec `lang=en` ; la copie de `main` ne gère
  pas `lang`.
- Version (mon choix) : une Release mineure par langue (v2.2.0 néerlandais, v2.3.0
  allemand). La montée de version dans `data/metadata.yml` se reporte dans la même PR sur
  les fichiers `metadata.yml` traduits, empreintes comprises.
- Après déploiement : IndexNow, ajout des ressources NL et DE au jeu de données data.gouv.

### 6. Découpage

1. PR 1 : chaîne multilingue, sans contenu.
2. PR 2 : néerlandais (glossaire et repérage des adaptations, puis traduction, puis
   livrables).
3. PR 3 : allemand (même ordre).
4. PR mu-plugin dans le dépôt `member`.
5. Release, déploiement, IndexNow, data.gouv : chaque étape avec ton accord.
6. Version NL en ligne : courriel court à Thieux et Jules (ISIT, Belgique), relecteurs
   pressentis. Il rappelle l'adresse du site `/nl/`, joint le PDF NL et le classeur NL
   (réservé aux adhérents, donc envoyé directement), et propose deux façons de répondre,
   la plus simple d'abord :
   - pour une relecture suivie : commentaires dans le PDF (surlignage et note, outil de
     leur choix), PDF renvoyé ;
   - pour une remarque ponctuelle : le lien « retour » de chaque page, qui préremplit le
     sujet avec l'identifiant de la clause.
   Une capture d'écran reste acceptée, sans être demandée : son texte ne se copie pas.
   Pas d'envoi des fichiers Markdown, peu lisibles hors du dépôt. Brouillon soumis au chef
   de projet avant envoi.

## Laissé au constructeur

- La forme exacte du sélecteur de langue, dans la charte existante.
- Les noms de fichiers PDF et Excel par langue, sur le modèle anglais.
- L'ordre de traduction à l'intérieur d'une langue.
- Le texte néerlandais du bandeau, sur le modèle allemand.
