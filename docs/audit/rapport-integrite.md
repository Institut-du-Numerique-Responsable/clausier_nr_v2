# Rapport d'intégrité documentaire

Généré le 2026-12-28 par `scripts/check_integrity.py`. Ne pas modifier à la main.

Référence : **le PDF V2 fait foi** (`sources/originaux/clausier-numerique-responsable-v2.pdf`, 44 pages). L'ODT dont il est le rendu (`clausier-numerique-responsable-v2.odt`) sert à extraire la structure des tableaux ; les deux sont comparés au Markdown.

## Synthèse

| Contrôle | Résultat |
|---|---|
| Lignes de tableaux du V2 | 102 |
| Clauses Markdown | 102 (validee : 102) |
| Clauses identiques au V2, rubrique par rubrique | 100 |
| Clauses modifiées avec journal de modifications | 2 |
| Pertes ou écarts non consignés | 0 |
| Clauses sans équivalent dans le V2 | 0 |
| Paragraphes hors tableaux du V2 | 144 |
| Paragraphes ou titres introuvables dans content/ | 0 |
| Paragraphes hors tableaux modifiés avec journal | 4 |
| Clauses dont un mot manque dans le texte du PDF | 2 |
| Segments de 20 lettres comparés au PDF | 2680 |
| … retrouvés tels quels | 2622 |
| … séparés dans le PDF par du texte voisin (mise en page) | 30 |
| … à relire visuellement (début ou fin de cellule) | 28 |

## Clauses modifiées (journal présent)

- MAT-Q-04 : Niveau 1 (Must have)
- DEV-Q-02 : Niveau 1 (Must have)

## Textes hors tableaux modifiés (journal « modifications »)

- Numérique Responsable © 2026 by French Tech Corporate Community (FTCC) & Institut du Numér
- Cadre légal : Ces solutions doivent répondre à la définition de l'AI Act européen : « un s
- Droit de la propriété intellectuelle : Clausier Numérique Responsable © 2026 by French Tec
- visit https://creativecommons.org/licenses/by-nc-nd/4.0/

## Segments à relire dans le PDF

Début ou fin de cellule non retrouvé tel quel : en général un appel de note collé au mot (« CDP7 »), une cellule coupée entre deux pages ou une colonne voisine intercalée. Relecture du 19 octobre 2026 : tous ces cas relèvent de la mise en page, aucune différence de texte. Toute nouvelle ligne ici doit être relue.

| Clause | Page | Rubrique | Segment |
|---|---|---|---|
| COM-Q-06 | 10 | Niveau 2 (Nice to have) | `eformecdpetouademe` |
| COM-Q-13 | 10 | Niveau 2 (Nice to have) | `auniveaueuropeen` |
| COM-E-07 | 12 | titre | `tesocialeetethiquede` |
| MAT-Q-01 | 15 | Niveau 1 (Must have) | `epeatouenergystaroue` |
| MAT-Q-02 | 15 | Niveau 1 (Must have) | `epeatouenergystaroue` |
| MAT-Q-03 | 15 | Niveau 1 (Must have) | `blueangelouenergysta` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `epeatniveaubaseoucla` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `ssedereparabilitedel` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `etiquetteenergieueco` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `mmuniqueeouequivalen` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `tdepuisle20juin2025l` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `essmartphonesettable` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `ttesvendusdanslueaff` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `ichentuneclassederep` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `arabilitedeaaesurlet` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `iquetteenergiereglem` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `entdelegueue20231669` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `efrancaisnotesur10se` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `uilde710danslev2aete` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `abrogepourlessmartph` |
| MAT-Q-04 | 15 | Niveau 1 (Must have) | `onesparlarretedu26ju` |
| CLD-Q-12 | 21 | titre | `cycledeviedesdonnees` |
| CLD-Q-12 | 21 | Exigence | `serlesvolumesdedonne` |
| DEV-Q-02 | 27 | Niveau 1 (Must have) | `espublieparlarcepetl` |
| DEV-E-03 | 28 | Niveau 2 (Nice to have) | `sdansledomaineordina` |
| IA-Q-08 | 36 | Commentaires | `analysedelaperforman` |
| IA-Q-08 | 36 | Niveau 1 (Must have) | `publicationdesdonnee` |
| IA-Q-08 | 36 | Niveau 2 (Nice to have) | `garantiedunratioperf` |

## Contrôle du rendu PDF (mots)

Mots présents dans le Markdown mais absents du texte extrait du PDF. Les césures avec tiret sont recollées. Un mot coupé sans tiret dans une colonne étroite (ex. « applic » / « atifs ») apparaît ici sans qu'il y ait de perte : vérifier à l'œil à la page indiquée.

- COM-E-06 (page 12) : applicatifs
- MAT-Q-04 (page 15) : 1669, 2023, abrogé, affichent, communiquée, délégué, noté, vendus, étiquette
