# Publication et archivage

## Où se trouve quoi

| Ressource | Emplacement |
|---|---|
| Page officielle (point d'entrée public) | https://institutnr.org/clausier-numerique-ecoresponsable (WordPress de l'INR) |
| Sources, issues, pull requests, Releases | https://github.com/Institut-du-Numerique-Responsable/clausier_nr_v2 |
| Site de consultation | https://clausier.institutnr.org/ : hébergement OVH mutualisé de l'INR (`ovh-cluster127`), dossier `~/clausier` (Multisite créé le 19/10/2026, avec `www.clausier`) |
| Site anglais | https://clausier.institutnr.org/en/ |
| Site néerlandais (Belgique) | https://clausier.institutnr.org/nl/ |
| PDF du V2, PDF anglais, archive du site | Releases GitHub, noms de fichiers fixes |
| Classeurs Excel et documents Word, français et anglais | Espace membre de l'INR uniquement (téléchargement authentifié, voir plus bas) |

## Liens à mettre sur la page WordPress

| Lien | Adresse |
|---|---|
| Consulter le clausier en ligne | `https://clausier.institutnr.org/` |
| Télécharger le PDF | `https://github.com/Institut-du-Numerique-Responsable/clausier_nr_v2/releases/latest/download/clausier-numerique-responsable-v2.pdf` |
| Download the PDF (English) | `https://github.com/Institut-du-Numerique-Responsable/clausier_nr_v2/releases/latest/download/sustainable-it-procurement-clause-book-v2.pdf` (à partir de la Release v2.1.0) |
| English version (site) | `https://clausier.institutnr.org/en/` |
| PDF downloaden (Nederlands) | `https://github.com/Institut-du-Numerique-Responsable/clausier_nr_v2/releases/latest/download/clausulebundel-duurzame-digitale-aankopen-v2.pdf` (à partir de la Release v2.2.0) |
| Nederlandse versie (site) | `https://clausier.institutnr.org/nl/` |
| Contribuer sur GitHub | `https://github.com/Institut-du-Numerique-Responsable/clausier_nr_v2` |

Les adresses `releases/latest/download/…` existent dès la première Release (tag `v…`).
Elles pointent toujours vers la dernière version : la page WordPress n'a pas à changer.
**Ne pas renommer ces fichiers** ; pour un V3, créer de nouveaux noms et mettre à jour la page.
Le site sert aussi le PDF dans `telechargements/`.

## Classeur Excel : réservé aux adhérents

Depuis le 7 décembre 2026, le classeur Excel ne se télécharge que depuis l'espace membre
(page « Ressources INR » de members.isit-europe.org). Ni le site ni les Releases ne le
publient ; un test vérifie que `dist/site/` ne contient aucun `.xlsx`.

- Le mu-plugin `inr-member-clausier-download.php` (site membres, cluster128) sert les
  fichiers aux adhérents connectés. Adresses stables, utilisables dans une page :
  `/wp-admin/admin-post.php?action=inr_clausier_download` pour le classeur français,
  la même avec `&lang=en` pour le classeur anglais. Le paramètre choisit dans une liste
  fermée de deux fichiers ; il ne compose jamais un chemin.
- Le fichier se trouve hors de la racine web de l'espace membre, dans le dossier privé des
  téléchargements adhérents (sous-dossier `clausier-numerique-responsable`).
- Pour une nouvelle version : `make excel excel-en`, puis remplacer les fichiers dans ce
  dossier. Classeur anglais : `Sustainable-IT-Procurement-Clause-Book-V2.xlsx`.

## Document Word : réservé aux adhérents

`make word word-en` écrit les deux documents dans `dist/word/`. Ils suivent le circuit du
classeur : même dossier privé, même mu-plugin, avec `&format=word` dans l'adresse
(`…?action=inr_clausier_download&format=word`, et `&lang=en` pour l'anglais). Déposez les
fichiers et mettez le mu-plugin à jour avant de déployer le site, qui annonce ce document.
Les tests vérifient que `dist/site/` ne contient aucun `.docx`.

Le site renvoie vers la page WordPress et vers le dépôt en pied de page
(`data/metadata.yml`, bloc `liens`).

## Les deux pages WordPress

Leurs textes se trouvent dans des champs ACF, en base de données. GitHub n'en garde aucune
copie et WordPress ne contient aucune révision de ces deux pages (vérifié le 28 décembre
2026) : copiez un champ avant de le modifier.

| Page | Champs | Contenu |
|---|---|---|
| Espace membre, [Clausier Numérique Responsable](https://members.isit-europe.org/espace-membre/les-projets-de-linr/clausier-numerique-responsable-v2) (ID 34434) | `presentation_realisation` | Les cinq déclinaisons (site, Excel, Word, PDF, données ouvertes), les langues, le contexte |
| | `responsable_projet` | Version et boutons de téléchargement en français, anglais et néerlandais |
| | `paragraphe_colonne_3` | Contributeurs |
| institutnr.org, [page officielle](https://institutnr.org/clausier-numerique-ecoresponsable) (ID 9260) | `presentation_realisation` | Contexte, mode d'emploi, offre adhérents |
| | `responsable_projet` | Version, PDF français et anglais, offre adhérents |
| | `paragraphe_colonne_3` | Contributeurs |

Référencement de la page officielle :

- la description affichée par Google se règle dans All in One SEO, qui la reprend dans
  `llms.txt` ;
- le mu-plugin `inr-clausier-schema.php` (dépôt `institutnr-wp`) déclare la version et les
  fichiers aux moteurs ;
- une modification directe d'un champ ACF en base ne change pas la date de la page, que
  reprend le sitemap : enregistrez la page depuis WordPress.

Videz ensuite le cache de la page (WP-Optimize).

## Déployer le site sur OVH

```sh
make deploy-essai   # construit puis montre ce que rsync enverrait ou supprimerait
make deploy         # construit, teste, publie dans ovh-cluster127:~/clausier/
```

Première mise en ligne (une seule fois, dans l'espace client OVH) :

1. Multisite : créer le sous-domaine, dossier racine `clausier`.
2. Certificats SSL : commander le certificat du sous-domaine. Tant que
   `openssl s_client -servername <sous-domaine> -connect <sous-domaine>:443` renvoie
   `CN=cluster127.hosting.ovh.net`, le site reste inaccessible : institutnr.org envoie
   HSTS `includeSubDomains`. Compter 15 à 60 minutes après le passage en « Actif ».
3. Activer ensuite les redirections HTTPS et `www` de `site/htaccess`, reconstruire, redéployer (fait le 19/10/2026).
4. Renseigner `liens.site` dans `data/metadata.yml`.

Le `.htaccess` applique une CSP stricte (`script-src 'self'`, `style-src 'self'`) : le site
n'a aucun script ni style inline (contrôlé par les tests). CSS et JS sont mis en cache
7 jours ; leurs adresses portent une empreinte (`style.css?v=…`), donc chaque publication est
prise en compte immédiatement.

Pour contrôler le site en ligne de commande, donnez un nom à `curl` :
`curl -A "controle-inr/1.0" https://clausier.institutnr.org/`. L'hébergement OVH répond 403
à `curl` sans cette option (constaté le 28 décembre 2026) ; les navigateurs passent.

Après un déploiement qui ajoute ou modifie des pages, signalez-les aux moteurs IndexNow
(Bing, qui alimente aussi la recherche de ChatGPT et Copilot) :

```sh
make indexnow       # envoie les URL du sitemap ; la clé est dans data/metadata.yml
```

## Publier une version

1. Mettre à jour `CHANGELOG.md` et `data/metadata.yml` (version), puis l'empreinte de la
   traduction : `scripts/traduction.py empreinte data/metadata.yml`, et la version dans
   `data/i18n/en.yml` et `data/en/metadata.yml`.
2. Vérifier : `make validate validate-en traduction test` ; le rapport de traduction doit
   indiquer 0 texte manquant et 0 traduction périmée pour joindre le PDF anglais.
3. Fusionner sur `main`, puis créer un tag annoté :
   `git tag -a v2.1.0 -m "…" && git push origin v2.1.0`.
4. Le workflow `publication.yml` crée la Release avec le PDF du V2, le PDF anglais et
   l'archive du site. Vérifier que la Release porte les trois fichiers et que les adresses
   `releases/latest/download/…` répondent.
5. `make deploy` pour mettre le site à jour sur OVH, puis `make indexnow`.
6. Remplacer les classeurs et les documents Word de l'espace membre (voir plus haut).
7. Si le PDF français change (`sources/diffusion/`), remplacer aussi la copie
   d'institutnr.org : `wp-content/uploads/2026/09/clausier-numerique-responsable-v2.pdf`.
8. Sur les deux pages WordPress, mettre à jour le numéro de version, les liens et les
   poids de fichiers.
9. Sur la page officielle, revoir la description All in One SEO et la version dans
   `inr-clausier-schema.php`.

Un workflow invalide ne se déclenche pas : GitHub affiche un échec en 0 seconde et ne crée
aucune Release. `tests/test_pdf_en.py` lit donc `publication.yml` comme YAML. Si vous avez
poussé un tag sur un workflow cassé, corrigez le workflow sur `main`, puis déplacez le tag :
`git tag -d vX.Y.Z && git push origin :refs/tags/vX.Y.Z`, puis recréez-le sur le nouveau
commit.

## Archivage

Un dépôt GitHub archivé passe en lecture seule : plus de push, d'issues ni de pull requests ;
ses Releases restent téléchargeables. Avant d'archiver :

- publier une dernière Release, pour que les liens `releases/latest/download/…` de la page
  WordPress restent valides ;
- vérifier que `LICENSE` porte CC BY 4.0 (fait dans ce dépôt) ;
- ne pas y verser les commentaires de relecture nominatifs (`old/sources/*.docx`,
  `docs/commentaires-relecture.json` du répertoire de travail) sans l'accord des relecteurs.

Les documents d'origine utiles (ODT, PDF) sont déjà dans
`sources/originaux/` avec leurs empreintes ; les fichiers de travail du répertoire local
(`old/`, `outils/`, notes de refonte) peuvent être ajoutés dans un dossier `archives/` si
l'INR souhaite les conserver dans le dépôt.
