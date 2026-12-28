# Historique des versions

Ce fichier suit les versions du **contenu** du clausier. Format inspiré de
[Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

## Non publié

### Ajouté

- Document Word pour les adhérents de l'INR (`make word`, `make word-en`) : un tableau par
  clause, classé par thématique et par phase, avec une criticité à renseigner. Damien
  Vouzellaud (Groupe EDF) a conçu ce format ; il figure dans les crédits.

### Corrigé

- Licence : la couverture et la page 44 du PDF français portaient « CC BY-NC-ND 4.0 ». Le PDF
  diffusé porte maintenant CC BY 4.0, comme le reste du clausier.
- Clause MAT-Q-04 : le classeur affichait `\*` au lieu de `*` devant la note sur l'étiquette
  énergie.

## 2.2.0 (21 décembre 2026)

### Ajouté

- Version néerlandaise pour la Belgique, sous `/nl/` : 102 clauses, pages, lexique, PDF
  et classeur. 33 clauses portent une note d'adaptation (« Aanpassingsnota ») qui cite
  l'équivalent belge du texte français : fédéral, flamand ou bruxellois. Le droit des
  marchés publics n'y vise que l'acheteur public. Un bandeau signale que la relecture
  belge est en cours et invite à écrire à contact@institutnr.org. Le français fait foi.
- `scripts/controle_chiffres.py` compare les nombres du français et d'une traduction ;
  `scripts/controle_sources.py` vérifie les adresses des sources citées.
- Chaîne multilingue, préalable aux versions néerlandaise et allemande : `data/langues.yml`
  déclare les langues du site, les pays de l'adaptation nationale et le bandeau « travaux en
  cours ». Le site propose un sélecteur de langue et des `hreflang` pour chaque langue
  indexable. Le classeur et le PDF se génèrent pour toute langue traduite
  (`make excel-<lang>`, `make pdf-<lang>`). Une clause adaptée au droit national déclare ses
  pays (`adaptation_pays`) et l'état de sa relecture (`relecture`). Les sorties françaises et
  anglaises restent identiques.
- Jeu de données ouvert sur data.gouv.fr, publié par l'organisation INR : clauses en JSON,
  texte intégral en Markdown et PDF, en français et en anglais. La FAQ (« Où télécharger
  les données du clausier ? ») et le JSON-LD `Dataset` de l'accueil (`sameAs`) y renvoient.
- Page « Plan du site » (`/plan-du-site/`, `/en/plan-du-site/`), liée depuis le pied de
  page : elle liste les pages, les segments et les clauses avec leur date de mise à jour.
  Chrome n'applique plus de feuille XSL, donc `sitemap.xml` reste réservé aux moteurs.
- Référencement : chaque page porte sa propre description. Celle d'une fiche reprend le
  début de la clause. Chaque page porte aussi une image de partage (Open Graph, français
  ou anglais), et chaque fiche un fil d'Ariane en JSON-LD (`BreadcrumbList`).
  `tests/test_seo.py` contrôle ces balises.
- Page « Questions fréquentes » (`/faq/`, `/en/faq/`), avec le balisage `FAQPage` : onze
  questions sur l'usage du clausier, les marchés publics, la licence, la gratuité et la
  version anglaise.
- Date de mise à jour sur chaque page, tirée de l'historique Git des fichiers sources
  (clause, traduction, page) ; `dateModified` sur les fiches et `lastmod` dans le sitemap.

### Corrigé

- Sur les fiches anglaises MAT-Q-04 et DEV-Q-02, la rubrique « Changes since V2 » affiche
  le journal traduit.

## 2.1.0 (8 décembre 2026)

### Ajouté

- Version anglaise complète du clausier (102 clauses) : site sous `/en/`, PDF anglais
  joint à la Release GitHub, classeur anglais dans l'espace membre de l'INR. Si une
  traduction prend du retard sur le français, le site affiche la clause française avec un
  bandeau ; le classeur et le PDF anglais ne se génèrent qu'avec une traduction complète.
- Adaptation internationale : quand une clause cite une loi, une norme ou un dispositif
  français, la version anglaise donne l'équivalent européen ou international et garde la
  référence française en option pour la France. Une note d'adaptation sourcée l'explique.
  La version française fait foi.
- Glossaire de traduction (`data/en/glossaire-traduction.yml`) et rapport de traduction
  (`docs/audit/rapport-traduction.md`).
- Documentation de la version anglaise (`docs/traduction.md`) :
  fichiers, règles de traduction, adaptation internationale, empreintes, procédure quand le
  français change. README, architecture, maintenance, publication et guide de contribution
  décrivent les deux langues.
- Lexique : entrée IRN (Indice de Résilience Numérique, association aDRI).
- Balises `hreflang` entre les pages françaises et anglaises.
- Signalement des pages du site à Bing par IndexNow.
- Pages mentions légales, accessibilité et cookies ; mesure d'audience Matomo.
- Page « Références citées » (`/references/`, `/en/references/`) : une liste commune des
  50 documents cités par le clausier, titres en français et en anglais, avec les clauses et
  les pages qui les citent. Un test vérifie que toute adresse citée y figure.

### Modifié

- Le classeur Excel est réservé aux adhérents de l'INR : il se télécharge depuis l'espace
  membre. Le site et les Releases GitHub ne le publient plus.
- Redirections HTTPS et `www` actives sur le site.

### Corrigé

- MAT-Q-04 (smartphones et tablettes), niveau 1 : la note de l'indice de réparabilité
  français (> 7/10) laisse place à la classe de réparabilité de l'étiquette énergie UE,
  avec une note marquée d'un astérisque. L'arrêté du 26 juin 2025 a abrogé l'indice
  français pour les smartphones. Le site et le classeur portent la correction ; le PDF du
  V2 reste inchangé. Rapport d'intégrité : 100 clauses identiques au V2, 2 modifiées avec
  leur journal.
- DEV-Q-02, niveau 1 : « le standard interministériel en France » devient « publié par
  l'Arcep et l'Arcom », les deux autorités qui gèrent le RGESN.
- Segment 6 (IA), 6.2.1 : la définition attribuée à l'AI Act était une paraphrase. Le site
  cite le texte officiel de l'article 3, point 1, du règlement (UE) 2024/1689, en français
  et en anglais. Le contrôle d'intégrité accepte désormais un journal « modifications » dans
  les pages et les segments.

## 2.0.0 (19 octobre 2026)

### Ajouté

- Reprise intégrale du Clausier Numérique Responsable V2 en Markdown : 102 clauses,
  une par fichier, avec identifiant stable et lien vers la page du document d'origine.
- Classeur Excel généré, fondé sur le classeur de préparation de Paul Saulnier, avec
  sélection des clauses et regroupement automatique des clauses retenues.
- Site de consultation : recherche, filtres, sélection et exports.
- Rapport d'intégrité : 102 clauses sur 102 identiques au V2.

### Inchangé

- Aucune clause n'a été modifiée. Les corrections proposées sont listées dans
  `docs/audit/divergences.md` et attendent l'arbitrage du comité.

## 2.0 — août 2026

Version publiée par la FTCC et l'INR (document de 44 pages). Elle étend le périmètre
au-delà de l'écoresponsabilité : accessibilité numérique, diversité et inclusion,
conditions de travail dans la chaîne de valeur, lutte contre l'infobésité, IA éthique.
Nouveau segment « Achats IA/IAg ».
