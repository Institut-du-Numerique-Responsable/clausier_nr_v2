# Version anglaise du clausier V2 : conception

Date : 8 décembre 2026. Branche : `feat/version-anglaise`.

## Intention

Les groupes internationaux, les acheteurs belges et suisses qui ne lisent pas le français ne
peuvent pas utiliser le clausier V2. L'INR veut leur donner les mêmes outils qu'aux lecteurs
francophones : le site de consultation, le classeur Excel et un PDF.

La FTCC, co-titulaire des droits, a donné son accord. Aucune relecture FTCC n'est requise
avant publication.

## Objectifs

1. Traduire en anglais les 102 clauses, les pages du document (approche, enjeux, mode de
   lecture, remerciements, sources, licence), les introductions de segments, le lexique et les
   pages du site.
2. Publier trois livrables anglais générés depuis le dépôt :
   - le site en `https://clausier.institutnr.org/en/` ;
   - le classeur Excel anglais (réservé aux adhérents, comme le français) ;
   - un PDF anglais mis en page (libre, CC BY 4.0).
3. Écrire un générateur PDF depuis le Markdown pour la version anglaise seulement. Le PDF
   français existant (`sources/originaux/clausier-numerique-responsable-v2.pdf`) reste le
   PDF français, sans modification ni remplacement (décision de l'utilisateur, 8 décembre
   2026).
4. Adapter à l'international les critères propres à la France (référentiel, label, loi ou
   procédure française) pour qu'un acheteur belge, suisse ou d'un groupe international puisse
   les reprendre tels quels.
5. Signaler une traduction périmée dès qu'un texte français change : il faudra l'adapter en
   anglais.
6. Publier l'anglais au fil de l'eau, segment par segment.

## Non-objectifs

- Modifier le texte français des clauses. Le PDF français V2 reste la version qui fait foi.
- Adapter clause par clause au droit national belge ou suisse. L'adaptation vise un cadre
  européen ou international commun.
- Ajouter d'autres langues maintenant. La structure doit le permettre (néerlandais, allemand)
  sans refonte.
- Faire traduire par une agence. Claude traduit ; une relecture par un anglophone de l'INR
  reste possible mais ne bloque rien.

## Anti-objectifs (échec même si « ça marche »)

- Une clause anglaise qui crée, retire, durcit ou assouplit une obligation par rapport au
  français, hors adaptation internationale documentée.
- Une adaptation qui baisse le niveau d'exigence : l'équivalent international retenu doit
  viser le même résultat que la référence française.
- Une régression des livrables français : URL du site cassées, texte des clauses modifié,
  fonction perdue (filtres, sélection, exports, formules du classeur), tests en échec. Le site
  et le classeur français peuvent évoluer (décision de l'utilisateur, 8 décembre 2026) : mise
  en page, libellés, nouvelles fonctions communes aux deux langues.
- Une traduction qui dérive en silence du français après une correction.
- Un PDF anglais moins lisible ou moins accessible que le site.

## Contraintes

- Chaîne Python existante (`scripts/`, PyYAML, Markdown, openpyxl), générations
  reproductibles, CI GitHub Actions (`ci.yml`, `publication.yml`).
- Sobriété du site : aucune police téléchargée, aucun script ni style inline (CSP
  `script-src 'self'`, `style-src 'self'`).
- Licence CC BY 4.0 : la traduction est une adaptation ; elle doit le dire et citer la source.
- Le classeur Excel reste servi par le mu-plugin `inr-member-clausier-download.php` de
  l'espace membre, jamais publié sur le site ni dans les Releases.
- Le contrôle d'intégrité (`check_integrity.py`) compare le Markdown français à l'ODT V2. Il ne
  doit pas voir les fichiers anglais.

## Approches étudiées

### Rangement de la traduction

| Approche | Avantages | Inconvénients |
|---|---|---|
| **A1. Arborescence parallèle `content/en/`** (retenue) | Fichiers français intacts ; contrôle de dérive par empreinte ; ajout d'une langue = un dossier | Deux fichiers par clause à tenir alignés |
| A2. Fichiers bilingues | Tout au même endroit | Schéma, intégrité et générateurs à refaire ; risque sur l'existant |
| A3. gettext / XLIFF, Weblate | Outillage de traduction collaboratif | Lourd pour une langue et un mainteneur |

### Production du PDF

| Approche | Avantages | Inconvénients |
|---|---|---|
| **B1. HTML vers PDF avec WeasyPrint** (retenue) | Python ; réutilise le rendu HTML du site | Dépendances système (Pango) en CI |
| B2. Pandoc + LaTeX | Typographie | Deuxième chaîne de gabarits ; installation TeX lourde |
| B3. Remplissage de l'ODT puis LibreOffice | Mise en page identique au V2 | XML ODT fragile ; automatisation difficile |

Choix de l'utilisateur, 8 décembre 2026 : livrables site + Excel + PDF (option 2), A1 et B1.

## Conception

### 1. Contenu anglais

Arborescence miroir :

```
content/en/clauses/<segment>/<ID>.md
content/en/pages/<nom>.md          # mêmes noms que content/pages/
content/en/segments/<slug>.md
content/en/site/<nom>.md           # mêmes noms que content/site/
data/en/lexique.yml
data/en/segments.yml               # libellés et titres traduits, clés identiques
data/en/colonnes.yml               # titres de rubriques anglais -> mêmes champs
data/en/metadata.yml               # titre, licence, mentions en anglais
data/i18n/fr.yml, data/i18n/en.yml # libellés d'interface (site, Excel, PDF, JS)
data/en/glossaire-traduction.yml   # décisions de traduction (voir 4)
```

En-tête d'une clause anglaise : seulement ce qui se traduit et ce qui trace la source.
Segment, section, phase, ordre et statut viennent du fichier français, jamais recopiés.

```yaml
---
id: COM-E-01
titre: The CONTRACTOR must have a CSR approach
traduction:
  source_sha256: <empreinte du fichier français, voir 3>
  date: 2026-12-..
---
```

Corps : les mêmes rubriques que le fichier français, dans le même ordre, avec les titres
anglais de `data/en/colonnes.yml` :

| Français | Anglais | Champ |
|---|---|---|
| Commentaires | Comments | commentaire |
| Exigence / Exigences | Requirement / Requirements | exigences |
| Description / Spécifications de l'exigence | Description / Requirement specifications | exigences |
| Questions | Questions | questions |
| Livrables | Deliverables | livrables |
| Niveau 1 (Must have) | Level 1 (Must have) | niveau_1 |
| Niveau 2 (Nice to have) | Level 2 (Nice to have) | niveau_2 |

Clause adaptée : quand un critère repose sur une référence propre à la France, le texte
anglais de la clause cite la référence européenne ou internationale équivalente, et garde la
référence française comme option pour les marchés en France (« EN 301 549 / WCAG 2.1 level AA,
or the RGAA for contracts in France »). L'en-tête porte `adaptation: true`.

Rubrique propre à l'anglais, obligatoire pour une clause adaptée, toujours en dernier :
`## Adaptation note` (champ `note_adaptation`). Elle dit ce que dit le français et par quoi
l'anglais le remplace, et pourquoi. Les livrables l'affichent comme une note distincte de la
clause. Elle ne contient aucune obligation. Pas d'équivalent international connu : la clause
garde la référence française, et la note le dit.

Les notes de bas de page (`[^n]`) gardent les mêmes appels que le français.

### 2. Chargeur et validation

- `clausier.py` reçoit un paramètre de langue : `load_clauses(lang="fr")` lit `content/` ;
  `lang="en"` lit `content/en/`, fusionne l'en-tête structurel du français et renvoie des
  `Clause` de même forme. `load_page`, `segments()`, `load_yaml()` suivent la même règle
  (`data/en/` d'abord, `data/` sinon).
- `load_clauses` et `validate.py` ne lisent que `content/clauses/` : `content/en/` n'y entre
  pas. Vérifier que `check_integrity.py` ne le lit pas non plus (l'exclure s'il parcourt
  `content/`).
- `validate.py --lang en` vérifie, pour les clauses traduites : aucun identifiant
  orphelin, rubriques en même nombre et même ordre que le français (hors note d'adaptation),
  mêmes appels de notes, schéma `schemas/clause-en.schema.json`, note d'adaptation présente
  si et seulement si `adaptation: true`. Une clause non traduite n'est pas une erreur :
  la commande rend le taux de couverture (publication au fil de l'eau).
- Dérive : `source_sha256` = SHA-256 du fichier français normalisé (UTF-8, fins de ligne
  `\n`), en-tête compris. Le contrôle couvre tous les fichiers traduits, pas seulement les
  clauses : pages, introductions de segments, pages du site (champ `traduction` dans leur
  en-tête) et fichiers YAML de `data/en/` (clé de premier niveau `traduction`, empreinte du
  fichier YAML français source). Choix de Claude. Écart = traduction périmée, à adapter. En CI : avertissement listé dans
  `docs/audit/rapport-traduction.md` (manquantes, périmées, adaptées). Pas de blocage du
  déploiement : une correction française n'attend jamais l'anglais (voir 3).
- Outil `scripts/traduction.py` : `etat` (liste manquantes et périmées), `empreinte <ID>`
  (met à jour l'empreinte après revue d'une clause).

### 3. Site

- Sortie anglaise dans `dist/site/en/`, même arborescence et mêmes slugs que le français
  (`/en/clausier/clauses/COM-E-01/`). Les URL françaises ne changent pas.
- `build_site.py` : la classe `Site` prend `lang` ; tous les libellés en dur passent dans
  `data/i18n/<lang>.yml`. `<html lang>`, `hreflang` réciproques (`fr`, `en`, `x-default` =
  français), lien de bascule de langue sur chaque page vers la page équivalente.
- `clausier.js` : les messages passent dans un objet chargé depuis
  `donnees/i18n.json` (fichier généré par langue), pas de script inline.
- `donnees/clauses.json` par langue ; `sitemap.xml`, `robots.txt`, `llms.txt` couvrent les deux
  langues.
- Bandeau de traduction sur chaque page anglaise : traduction et adaptation internationale
  de la version 2.0, la version française fait foi, lien vers la page française.
- Publication au fil de l'eau : `make build` et `make deploy` construisent `/en/` dès la
  première PR d'outillage. Clause ou page pas encore traduite : texte français affiché, avec
  `lang="fr"` sur le bloc et un bandeau « Not yet translated ». Traduction périmée : texte
  anglais affiché avec un bandeau « Translation being updated, the French version
  prevails » et un lien vers la page française. Le catalogue anglais indique ces deux états.
- Le classeur Excel et le PDF anglais attendent les 102 clauses traduites, sans
  traduction périmée : ce sont des fichiers figés qui circulent hors du site.
- Le lien « classeur Excel » de la version anglaise pointe vers l'espace membre, comme le
  français.

### 4. Traduction

Ordre de travail :

1. `data/en/glossaire-traduction.yml` : termes fixés avant toute clause. Premières entrées :
   Titulaire → Contractor ; Soumissionnaire → Bidder ; Acheteur → Buyer ; CCAP / CCTP →
   contract terms (CCAP) / technical specifications (CCTP) ; Must have / Nice to have
   inchangés ; Numérique Responsable → Sustainable IT ; RSE → CSR ; marché (public) →
   (public) contract ; livrable → deliverable.
2. Segments dans l'ordre du document, une PR par segment pour garder des revues courtes.
3. Pages, lexique, sources documentaires (titres des documents laissés en français, avec une
   glose anglaise entre crochets ; adresses inchangées), pages du site.

Règles :

- Fidélité pour tout ce qui n'est pas propre à la France : même portée, mêmes chiffres, mêmes
  niveaux. En cas d'ambiguïté du français, traduire l'ambiguïté et l'inscrire dans le
  rapport de traduction, sans trancher.
- Adaptation pour les critères propres à la France (RGAA, indice de réparabilité et de
  durabilité, loi AGEC, loi REEN, Code de la commande publique, ADEME, ARCEP, RGESN) : voir 1.
  Pistes d'équivalents, à vérifier clause par clause : EN 301 549 / WCAG 2.1 AA et European
  Accessibility Act pour le RGAA ; règlement ESPR et étiquette énergie / réparabilité UE
  pour l'indice ; directives 2014/24/UE et 2014/25/UE pour la commande publique ; référentiels
  européens ou ISO (ISO/IEC 30134 pour PUE/CUE…) pour les méthodes françaises. Chaque
  équivalent est vérifié sur sa source officielle avant d'entrer dans une clause.
- Les clauses adaptées sont listées dans le rapport de traduction, pour qu'un relecteur INR
  puisse les contrôler en priorité.
- Anglais britannique (usage des institutions européennes).

### 5. Classeur Excel

- `build_excel.py --lang en` : mêmes feuilles et mêmes formules ; noms de feuilles et
  en-têtes depuis `data/i18n/en.yml` (Overview, Catalogue, Selection, Selected clauses,
  Glossary, References, Credits) ; colonne supplémentaire « Adaptation note ».
- Fichier : `dist/excel/Sustainable-IT-Procurement-Clause-Book-V2.xlsx`. Le classeur français
  peut évoluer (structure commune aux deux langues) ; il garde son nom de fichier, ses
  feuilles et ses formules de sélection.
- Espace membre : le mu-plugin sert un second fichier (paramètre `lang=en`, liste blanche de
  deux noms), avec un bouton anglais sur la page projet et la page Ressources INR.

### 6. PDF

- `scripts/build_pdf.py` (anglais seulement), WeasyPrint (version figée dans `requirements.txt`).
- Gabarit HTML dédié à l'impression (`site/print/`), feuille `print.css` : format A4,
  couverture, page de crédits et licence, sommaire avec numéros de page
  (`target-counter`), pages d'introduction, un chapitre par segment, clauses en tableaux
  comme dans le V2 (critère, exigence, livrable, Must have, Nice to have), lexique, sources,
  remerciements. En-tête et pied de page courants (titre, numéro).
- Polices : polices libres embarquées dans le PDF (pas de téléchargement côté site, la
  contrainte de sobriété porte sur le web). Choix laissé au constructeur, licence OFL.
- Accessibilité : PDF balisé (variante PDF/UA de WeasyPrint), langue déclarée, signets.
- Sortie : `dist/pdf/sustainable-it-procurement-clause-book-v2.pdf`. Aucun PDF français
  généré ; le PDF français V2 et ses liens (site, Release, page INR) ne changent pas.
- CI : installer les bibliothèques Pango ; vérifier que le PDF s'ouvre, compte les clauses
  attendues (`pdftotext`) et ne contient aucune rubrique vide.

### 7. Publication (après accord de l'utilisateur, à chaque étape)

- Site anglais : `make deploy` existant, qui publie aussi `/en/` ; IndexNow pour les nouvelles
  URL.
- PDF anglais : asset de Release à nom fixe et lien sur la page anglaise de institutnr.org.
- Page anglaise de institutnr.org (`sutainable-it-procurement-clause-book`, faute dans
  l'adresse) : mise à jour pour la V2. Correction de l'adresse avec redirection 301 : à
  proposer, pas à faire d'office.
- `docs/publication.md` et README mis à jour.

### 8. Tests

- Non-régression française : mêmes URL (aucune page française disparue), texte des 102
  clauses identique à celui de `main` dans le site, le `clauses.json` et le classeur,
  formules de sélection du classeur fonctionnelles, tests existants verts. La mise en page
  et les libellés peuvent changer. Choix de Claude.
- Contenu : 102 clauses anglaises, rubriques alignées, aucune rubrique vide, aucun mot
  français résiduel détecté sur une liste de contrôle (« Titulaire », « marché »,
  « exigence »…), hors noms propres et notes.
- Site : `hreflang` réciproques, bascule de langue valide sur chaque page, aucun lien cassé
  dans `dist/site/en/`.
- Excel anglais : formules de sélection fonctionnelles (recalcul LibreOffice, comme pour le
  français).
- PDF : voir 6.

## Décisions de l'utilisateur

- Public : groupes internationaux, acheteurs belges et suisses non francophones.
- Livrables : site, Excel et PDF anglais.
- Approches A1 et B1.
- Pas de relecture FTCC ; accord obtenu.
- Publication au fil de l'eau ; une clause française modifiée devra être adaptée en anglais.
- Critères propres à la France adaptés à l'international dans la version anglaise.
- Le PDF français existant reste le PDF français : aucun PDF français généré.
- Le site et le classeur français peuvent évoluer.

## Choix de Claude (à vérifier)

- Nom anglais : « Sustainable IT Procurement Clause Book », repris de la page anglaise de
  institutnr.org.
- Anglais britannique.
- Clause adaptée : équivalent international dans le texte, référence française gardée comme
  option pour les marchés en France, note d'adaptation obligatoire.
- Traduction périmée : avertissement en CI et bandeau sur le site, sans blocage du
  déploiement ; Excel et PDF anglais générés seulement sans traduction manquante ni périmée.
- Texte non traduit affiché en français sur `/en/`, avec bandeau.

## Laissé au constructeur

- Découpage exact de `data/i18n/*.yml` et extraction des libellés de `build_site.py`,
  `build_excel.py`, `clausier.js`.
- Mise en page détaillée du PDF et choix des polices libres.
- Liste de contrôle des mots français résiduels.
