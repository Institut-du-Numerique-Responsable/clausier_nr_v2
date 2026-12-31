# Contribuer au Clausier Numérique Responsable

Merci de votre aide. Ce guide ne suppose aucune connaissance de Git.

> **Double authentification (2FA) obligatoire.** L'INR la demande à tous les membres et collaborateurs de ses dépôts, et la recommande à toute personne qui contribue. Activez-la sur votre compte GitHub : [mode d'emploi](https://docs.github.com/fr/authentication/securing-your-account-with-two-factor-authentication-2fa/configuring-two-factor-authentication).

## 1. Signaler une erreur ou proposer une idée (5 minutes)

Il suffit d'un compte GitHub gratuit.

1. Ouvrez l'onglet **Issues** du dépôt, puis **New issue**.
2. Choisissez un modèle : *Erreur dans une clause*, *Proposition de modification*,
   *Nouvelle clause* ou *Référence à ajouter*.
3. Remplissez le formulaire. Indiquez l'**identifiant de la clause** (par exemple
   `CLD-Q-01`, visible sur le site et dans le classeur) et, si possible, une source.

Sans compte GitHub : écrivez à `contact@institutnr.org`.

## 2. Modifier une clause depuis votre navigateur

1. Ouvrez le fichier de la clause : `content/clauses/<segment>/<ID>.md`
   (ex. `content/clauses/cloud/CLD-Q-01.md`).
2. Cliquez sur l'icône crayon (**Edit this file**). GitHub crée une copie à votre nom.
3. Modifiez le texte sous les titres `##`. Ne touchez pas à l'en-tête entre les `---`,
   sauf pour ajouter une entrée `modifications` (voir plus bas).
4. En bas de page, décrivez votre changement, puis **Propose changes** et
   **Create pull request**.

Les contrôles automatiques s'exécutent. Une coche verte signifie que le fichier reste
valide ; une croix rouge renvoie au détail de l'erreur.

### Règles de rédaction

- Une clause = un fichier. Le titre `#` reprend le champ `titre` de l'en-tête.
- Rubriques autorisées (titres `##`) : `Commentaires`, `Exigence`, `Exigences`,
  `Description / Spécifications de l'exigence`, `Questions`, `Livrables`,
  `Niveau 1 (Must have)`, `Niveau 2 (Nice to have)`.
- Listes avec `- `, gras avec `**…**`, notes avec `[^1]` et une ligne `[^1]: …` en fin de
  fichier.
- Toute modification du texte d'une clause validée s'accompagne d'une entrée :

  ```yaml
  modifications:
    - date: "2026-11-02"
      description: "Correction : « comptabilité » remplacé par « compatibilité »."
      rubrique: "titre"
      reference: "#12"
  ```

### Proposer une nouvelle clause

Copiez une clause de la même section, changez l'identifiant (numéro libre suivant, jamais
celui d'une clause archivée), mettez `statut: brouillon`, donnez un `ordre` libre dans la
section, supprimez les blocs `source` et `excel_preparation`. Le comité de pilotage décide de sa validation.

### Version anglaise

La version anglaise (`content/en/`) traduit le français, qui fait foi. Une correction de
fond se propose sur le français ; la traduction suit. Pour corriger l'anglais seul (faute,
terme), modifiez le fichier sous `content/en/clauses/<segment>/<ID>.md` sans toucher au bloc
`traduction` de l'en-tête. Règles et glossaire : [docs/traduction.md](docs/traduction.md).

*English speakers: report an issue in English if you prefer. The French text prevails;
corrections to the substance of a clause go through the French version first.*

## 3. Travailler en local

```sh
git clone <adresse du dépôt>
cd clausier_nr_v2
make install
make validate validate-en test
make build serve    # site sur http://127.0.0.1:8000/
```

## Ce qui se passe ensuite

Un mainteneur relit la proposition. Les questions de fond (seuils, niveaux, périmètre) sont
soumises au comité de pilotage. Une proposition peut être acceptée, amendée ou refusée ; la
décision est motivée dans la pull request. Voir [GOVERNANCE.md](GOVERNANCE.md).

## Usage de l'IA

Vous avez utilisé un outil d'IA pour préparer une issue, une pull request ou une analyse (audit, rapport, résultat de scan) ? Indiquez dans la description :

- l'outil et le modèle, avec sa version, par exemple « Claude Code, Claude Opus 5.6 » ou « Ollama, qwen3-coder 30B » ;
- son rôle : recherche, rédaction, code, traduction ou analyse ;
- ce que vous avez relu ou testé vous-même.

Sans IA, écrivez « aucune ». Vous restez responsable du contenu que vous proposez. Citez l'outil dans la description, sans l'ajouter comme auteur ou coauteur des commits.

## Licence des contributions

En contribuant, vous acceptez que votre contribution soit diffusée sous licence
CC BY 4.0, comme le reste du clausier (voir [LICENSE.md](LICENSE.md)).

## Code de conduite

Voir [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
