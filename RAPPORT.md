# Rapport de TP – CI/CD M1

Nom(s) : Nessim Chetouane – Abdallah Lisser - Valentin Omphalius
Dépôt : https://github.com/nesschtn/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### 1. Règles de protection choisies et justification

Ruleset appliqué à la branche par défaut (`main`), statut **Active**, liste de contournement vide.

| Règle | Réglage | Risque couvert |
|---|---|---|
| Restrict deletions | Activé | Empêche la suppression accidentelle ou malveillante de `main` et de tout son historique. |
| Block force pushes | Activé | Empêche de réécrire l'historique partagé : aucun commit déjà fusionné ne peut disparaître. |
| Require a pull request before merging | Activé, <1 / 0> approbation | Plus de push direct : chaque changement est visible, relu et tracé avant d'arriver sur `main`. |
| Dismiss stale approvals on new commits | Activé | Une approbation ne vaut que pour le code relu : un commit ajouté après la revue impose une nouvelle relecture. |
| Require review from Code Owners | <Activé / Désactivé> | Les fichiers sensibles (notamment `.github/workflows/`) doivent être validés par leur responsable désigné dans `CODEOWNERS`. |
| Require conversation resolution | Activé | Une remarque de revue ne peut pas être ignorée : la fusion est bloquée tant qu'elle n'est pas traitée. |
| Require status checks to pass | `Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)` | Aucun code qui casse le lint ou les tests ne peut être fusionné, quelle que soit l'approbation humaine. |
| Require branches to be up to date | Activé | Les checks sont rejoués sur la branche à jour de `main` : on évite deux PR vertes séparément mais incompatibles une fois fusionnées. |
| Bypass list | Vide | Personne, administrateur compris, ne peut contourner les règles. |

<!-- À garder seulement si tu es seul sur le dépôt : -->
<!-- Seul sur le dépôt : 0 approbation obligatoire, car GitHub n'autorise pas l'auteur d'une PR à l'approuver. La revue a été faite par un voisin en commentaire. -->

Fichiers de contribution :
- `.github/CODEOWNERS` : désigne les responsables du code et du pipeline, sollicités automatiquement en revue.
- `.github/pull_request_template.md` : impose une description structurée (pourquoi, quoi, comment tester, impact sécurité) à chaque PR.

### 2. Preuve du refus de push direct

![Push direct refusé](docs/captures-jour1/jour1-push-refuse.png)

Le push direct sur `main` est rejeté (`GH013: Repository rule violations`). Le commit local a ensuite été annulé avec `git reset --hard origin/main`.

### 3. Pull Request « priorite »

- PR #3 `feat/priorite-taches` : ajout du champ `priorite` (`basse`, `normale`, `haute`, défaut `normale`).
- Commits conventionnels : `feat: ajout du champ priorite`, puis `test: priorite par defaut, haute et invalide`.
- 3 tests ajoutés : priorité par défaut, priorité valide acceptée, priorité invalide refusée (code 400).
- Revue : commentaire de Valentin avant approbation.

### 4. Premier pipeline (TP 1B)

- Durée totale du job `test` : <...>
- Durée de l'étape `pip install` : <...>

**Test volontairement cassé (étape 9).** `test_health` modifié pour attendre `"KO"` au lieu de `"ok"` : la PR affiche une croix rouge. La cause apparaît dans les logs de l'étape `pytest` (`AssertionError: assert 'ok' == 'KO'`). La modification a ensuite été annulée avec `git revert`, et le pipeline est repassé au vert.

![Test volontairement cassé](docs/captures-jour1/jour1-test-casse.png)

**Délai entre le push et la détection de l'échec : <... min>.**
Ce délai est important pour l'équipe, pour quatre raisons :
- **Le développeur a encore le contexte en tête.** Corriger quelques minutes après le push coûte beaucoup moins cher que de revenir sur le code des heures ou des jours plus tard.
- **Le défaut est arrêté avant d'atteindre `main`** et donc la production. C'est exactement ce qui a manqué lors des deux incidents du mois dernier.
- **Les autres ne sont pas bloqués.** Une `main` cassée bloque toute l'équipe, alors qu'une PR rouge ne gêne que son auteur.
- **Un pipeline rapide est réellement utilisé.** S'il est trop lent, les développeurs empilent les commits sans attendre le résultat, ou cherchent à le contourner. D'où l'intérêt du cache et de l'annulation des exécutions obsolètes (`concurrency`).

### 5. Pipeline industrialisé (TP 1C)

- **2 jobs** : `Lint (ruff)` puis `Tests`, liés par `needs: lint`. Les tests ne consomment pas de minutes de runner si le code ne respecte même pas le lint.
- **Matrice Python 3.11 / 3.12**, avec `fail-fast: false` : on vérifie la compatibilité avec les deux versions supportées, et l'échec de l'une n'interrompt pas l'autre.
- **Permissions minimales** (`contents: read`) : le jeton du workflow ne peut que lire le dépôt. Une action compromise ne pourrait donc rien pousser.
- **Artefact JUnit** archivé avec `if: always()`, un par version de Python : le rapport de tests reste consultable justement quand les tests échouent.
- **`concurrency`** avec `cancel-in-progress` : un nouveau push sur une branche annule l'exécution devenue obsolète, ce qui évite de gaspiller des runners.
- **Badge CI** en tête du README : l'état de `main` est visible immédiatement.

### 6. Cache pip : mesures

| Passage | Durée de `pip install` (job Python 3.12) |
|---|---|
| Sans cache (TP 1B) | <...> s |
| Avec cache, 1er passage (cache vide, créé en fin de job) | <...> s |
| Avec cache, 2e passage (cache restauré) | <...> s |

**Analyse.** Au 1er passage, le cache n'existe pas encore : la durée est proche de celle sans cache, et le job sauvegarde le cache à la fin. Au 2e passage, `setup-python` restaure le cache (`Cache restored from key...`). Les paquets ne sont plus téléchargés depuis PyPI, et l'installation passe de <...> s à <...> s, soit environ <...> % de gain. La clé du cache dépend du contenu de `requirements-dev.txt` : toute modification des dépendances invalide le cache, ce qui évite d'installer des versions périmées. Le gain reste modeste ici, avec peu de dépendances, mais il se multiplie par le nombre de jobs (3 par exécution) et d'exécutions par jour.

### 7. Checks obligatoires et blocage d'une PR en échec

![PR bloquée par les checks](docs/captures-jour1/jour1-pr-bloquee.png)

Une PR contenant un test volontairement cassé passe le lint (`Lint (ruff)` vert) mais échoue sur les deux checks obligatoires `Tests (Python 3.11)` et `Tests (Python 3.12)`. La fusion est alors bloquée par le ruleset (« Required statuses must pass before merging »). Après correction du test, les checks repassent au vert et la fusion redevient possible.

### 8. Difficultés rencontrées

- **Protection inactive au premier essai** : le premier push direct de test a été accepté sur `main`, car la règle n'était pas encore effective. Après correction, le push a bien été refusé. Les lignes parasites ajoutées au README ont été retirées via une PR, sans push forcé sur `main`.
- **Historique de branche à nettoyer** : la branche `feat/priorite-taches` contenait des commits parasites (fichier vide, commit de test). Elle a été reconstruite avant la fusion pour ne garder que deux commits conventionnels.
- **Commit poussé après la fusion** : la correction d'indentation du `ci.yml` a été poussée sur une branche dont la PR était déjà fusionnée, et n'est donc jamais arrivée sur `main`. Une nouvelle PR a été nécessaire. Leçon : toujours repartir de `main` à jour pour une nouvelle branche.
- **Échec du lint dans la CI** : ruff a signalé deux fichiers sans saut de ligne final (W292), non détectés en local faute d'avoir lancé `ruff` avant le commit. C'est exactement le rôle de la CI. Corrigé avec `ruff check . --fix`. Un hook pre-commit éviterait ce cas.

  ![Erreur W292 détectée par ruff](docs/captures-jour1/jour1-lint-w292.png)

- **Droits du relecteur** : mon binôme ne pouvait pas relire la PR tant qu'il n'était pas ajouté comme collaborateur du dépôt.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline