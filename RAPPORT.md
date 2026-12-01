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

### 1. Dockerfile et image (TP 2A)

| Exigence | Mise en œuvre |
|---|---|
| Multi-stage | L'étape `build` installe les dépendances dans `/install`. L'image finale ne récupère que ce résultat (`COPY --from=build /install /usr/local`) : pip, son cache et les fichiers temporaires restent dans l'étape intermédiaire, qui n'est pas publiée. |
| Image de base | `python:3.12-slim` pour les deux étapes. |
| Utilisateur non root | `useradd --uid 10001` puis `USER 10001`. Une faille dans l'application ne donne pas les droits root dans le conteneur. |
| Serveur | `gunicorn -b 0.0.0.0:8000 wsgi:app` (serveur WSGI de production, et non le serveur de développement Flask). |
| Version | `ARG APP_VERSION` recopié dans `ENV APP_VERSION` : l'ARG n'existe qu'au build, l'ENV reste disponible à l'exécution et c'est lui que renvoie `/health`. |
| Base SQLite | `VINCITASKS_DB=/tmp/vincitasks.db` : l'utilisateur 10001 ne peut pas écrire dans `/app` (propriété de root), mais peut écrire dans `/tmp`. |
| HEALTHCHECK | Appel de `/health` en Python (`urllib.request`), car l'image slim ne contient pas `curl` et l'ajouter alourdirait l'image. |
| Cache des couches | `requirements.txt` est copié et installé **avant** le code : une modification du code seul réutilise la couche du `pip install`. |

Le `.dockerignore` exclut `.git`, `.github`, `.venv`, `tests`, `*.db`, les caches Python et la documentation. Le contexte de build est ainsi plus léger, et ni l'historique Git ni les tests ne se retrouvent dans l'image.

**Test local.** `curl http://localhost:8000/health` renvoie `{"status":"ok","version":"0.0.1-local"}`, et `docker exec vt id` affiche `uid=10001`. Le conteneur passe en état `healthy`.

**Comparaison des tailles :**

| Image de base | Taille |
|---|---|
| `python:3.12-slim` | <...> Mo |
| `python:3.12` (complète) | <...> Mo |

L'image slim est environ <...> fois plus légère. L'image complète embarque des outils de compilation (gcc, en-têtes de développement) et de nombreuses bibliothèques système inutiles à l'exécution. Une image plus légère se télécharge et se déploie plus vite, ce qui raccourcit aussi le retour arrière. Elle réduit surtout la surface d'attaque : moins de paquets, donc moins de vulnérabilités (CVE) potentielles à corriger.

### 2. Publication de l'image sur GHCR

Le workflow `cd.yml` est déclenché sur push dans `main` et sur les tags `v*.*.*`. Il n'est **pas** déclenché sur les PR : on ne publie que du code relu et fusionné.

- **Permissions minimales** : `permissions: {}` au niveau du workflow, puis uniquement `contents: read` et `packages: write` pour le job `image`.
- **Aucun secret en clair** : l'authentification à `ghcr.io` utilise `secrets.GITHUB_TOKEN`, un jeton temporaire généré par GitHub pour chaque exécution.
- **Tags** (`docker/metadata-action`) : `type=sha` produit `sha-xxxxxxx` à chaque fusion, et `type=semver,pattern={{version}}` produit `1.0.0` pour le tag Git `v1.0.0`.
- **Version embarquée** : `APP_VERSION` reçoit la version calculée (`sha-xxxxxxx` ou `1.0.0`) en build-arg.
- **Cache de build** : `cache-from: type=gha` et `cache-to: type=gha,mode=max`. Les couches sont stockées dans le cache GitHub Actions, car chaque runner démarre vide. `mode=max` sauvegarde aussi les couches de l'étape `build` intermédiaire. Buildx (`docker/setup-buildx-action`) est indispensable, car le driver Docker par défaut ne gère pas ce type de cache.

### 3. Première version : tag et digest

Le tag `v1.0.0` a produit l'image `ghcr.io/nesschtn/vincitasks:1.0.0`, de digest :

```
sha256:e7085fb83faca841bd474378d2868056675eb749bcebaae505678709e63cd80
```

**Tag ou digest.** Un tag (`1.0.0`, `latest`) est une étiquette mobile : on peut à tout moment le réaffecter à une autre image, il ne garantit donc pas de désigner toujours le même contenu. Un digest (`sha256:...`) est l'empreinte cryptographique du contenu de l'image : il est immuable, et déployer par digest garantit que l'image exécutée est exactement celle qui a été construite et testée.

### 4. Environnements et déploiement continu (TP 2B)

| Environnement | Règles de protection | Justification |
|---|---|---|
| `recette` | Aucune approbation ; déploiement autorisé depuis `main` et les tags `v*` | Déploiement automatique à chaque fusion, pour valider rapidement l'image dans un environnement proche de la production. |
| `production` | Required reviewers (`valentinsdv`), Prevent self-review ; déploiement autorisé depuis `main` et les tags `v*` | Un humain valide la mise en production après la recette. *Prevent self-review* impose la séparation des tâches : celui qui livre n'est pas celui qui autorise. La restriction aux branches et tags interdit de déployer une branche de travail non relue. |

![Environnement recette](docs/captures-jour2/jour2-env-recette.png)

![Environnement production](docs/captures-jour2/jour2-env-production.png)

**Chaîne de déploiement :** `image` → `deploy-recette` → (approbation) → `deploy-production` → `release` (sur tag uniquement).

- Le job `image` expose deux sorties : `version` et la référence immuable `ghcr.io/nesschtn/vincitasks@sha256:...`. Les jobs de déploiement les lisent via `needs.image.outputs`.
- **Déploiement par digest** : `scripts/deploy.sh` reçoit toujours la référence `@sha256:...`, jamais un tag. La recette et la production exécutent donc exactement le même artefact (« build once, deploy many »).
- **Test de fumée** : `scripts/smoke-test.sh` interroge `/health` jusqu'à 20 fois, et vérifie la **version** renvoyée, pas seulement que l'application répond. Une image erronée serait détectée.
- **Permissions** : les jobs de déploiement ont uniquement `contents: read` (récupération des scripts) et `packages: read` (pull de l'image).
- **Résumé** : le job de production écrit dans `$GITHUB_STEP_SUMMARY` l'image, la version, le commit, son auteur et l'auteur du déclenchement.
- **`.gitattributes`** (`*.sh text eol=lf`) : il empêche Git de convertir les scripts en CRLF sous Windows, ce qui les ferait échouer sur le runner Linux.

**Déroulé complet (étape 7) :** après la fusion d'une PR, l'image est construite et la recette déployée, puis le job de production attend l'approbation d'un relecteur.

![Attente d'approbation pour la production](docs/captures-jour2/jour2-attente-approbation.png)

![Revue demandée à valentinsdv](docs/captures-jour2/jour2-review-production.png)

![Déploiement en production et test de fumée OK](docs/captures-jour2/jour2-smoke-ok-production.png)

![Résumé du déploiement en production](docs/captures-jour2/jour2-resume-deploiement.png)

**Recette verte ne veut pas dire production garantie.** Le déploiement par digest garantit que le même artefact est déployé partout. En revanche, la configuration, les données, l'infrastructure, la charge et les dépendances externes diffèrent entre recette et production. C'est pourquoi la production a son propre test de fumée, précédé d'une approbation humaine, et adossé à une procédure de retour arrière.

### 5. Release versionnée v1.1.0 (TP 2C)

Le job `release` s'exécute uniquement sur les tags (`if: startsWith(github.ref, 'refs/tags/v')`), **après** `deploy-production`. Une release n'est donc publiée que pour une version validée en production. C'est le seul job doté de `contents: write`. `--verify-tag` fait échouer la commande si le tag n'existe pas, et `--generate-notes` produit les notes de version à partir des PR fusionnées.

**Pourquoi un incrément mineur (1.0.0 → 1.1.0).** En versionnement sémantique (MAJEURE.MINEURE.CORRECTIF), on incrémente la version mineure lors de l'ajout d'une fonctionnalité rétrocompatible. Le champ `priorite` est un ajout facultatif à la création (valeur par défaut `normale`) : les clients existants qui ne l'envoient pas continuent de fonctionner sans modification. Aucun comportement existant n'est cassé, donc ce n'est pas une version majeure. Il ne s'agit pas non plus d'une simple correction de bug, donc ce n'est pas un correctif.

*Remarque :* dans notre dépôt, le champ `priorite` a été fusionné avant le tag `v1.0.0`. La différence effective entre 1.0.0 et 1.1.0 porte donc sur le pipeline et la documentation. La justification ci-dessus correspond au scénario du sujet.

### 6. Retour arrière (étapes 9 et 10)

Le workflow `rollback.yml` est déclenché manuellement (`workflow_dispatch`), avec une entrée `version` obligatoire. Il s'exécute dans l'environnement `production`, donc avec la même approbation obligatoire qu'un déploiement normal : même en urgence, personne ne modifie seul la production.

- **Validation de l'entrée** : le format `X.Y.Z` est exigé, ce qui rejette par exemple `v1.0.0`. L'entrée est passée au script par une variable d'environnement, et non injectée directement, pour éviter toute injection de commande.
- **Échec explicite** : si `ghcr.io/nesschtn/vincitasks:<version>` n'existe pas, le job s'arrête avec le message « L'image … n'existe pas sur GHCR : retour arrière impossible ».
- **Déploiement par digest** : l'image est tirée par son tag, puis résolue en digest et déployée par digest, comme dans `cd.yml`.
- **Test de fumée** avec la version demandée : il prouve que la production sert bien l'ancienne version.

**Exercice d'incident : retour arrière de 1.1.0 vers 1.0.0**

| Événement | Heure |
|---|---|
| Décision et lancement de *Rollback production* (version `1.0.0`) | 16:43 |
| Test de fumée réussi (`{"status":"ok","version":"1.0.0"}`) | 16:44:05 |
| **Temps de restauration mesuré** | **environ 1 minute** |

| Phase | Durée |
|---|---|
| Attente (file du runner et approbation) | ~50 s |
| Préparation (checkout, connexion GHCR) | ~2 s |
| Vérification et pull de l'image 1.0.0 | 2 s |
| Déploiement par digest | 1 s |
| Test de fumée | 2 s |
| **Exécution totale du job** | **11 s** |

![Retour arrière réussi](docs/captures-jour2/jour2-rollback-ok.png)

**Analyse.** L'exécution technique du retour arrière ne prend que 11 secondes. L'image 1.0.0 étant déjà publiée et immuable sur GHCR, aucun rebuild n'est nécessaire : le rollback consiste simplement à redéployer un artefact existant et déjà validé. Les 5/6 du temps se passent en dehors de l'exécution, en attente d'un runner et de l'approbation. Ce délai est volontaire, car c'est le contrôle des changements appliqué à la production, mais c'est aussi le principal levier d'amélioration. Dans un contexte réel, il faudrait ajouter le temps de détection (entre la panne et le signalement du support) et le temps de décision, généralement bien plus longs que l'exécution.

**Deux idées pour réduire ce temps :**
1. **Réduire l'attente d'approbation** : désigner un approbateur d'astreinte, notifié automatiquement (Slack, mail) dès qu'un rollback attend sa validation. On peut aussi créer un environnement dédié aux retours arrière, avec une approbation allégée mais tracée.
2. **Automatiser la détection et la bascule** : avec un déploiement blue/green, l'ancienne version reste en service à côté de la nouvelle, et le retour arrière devient une simple bascule du trafic. Avec un rollback automatique, le pipeline revient seul à la version précédente dès que le test de fumée ou la surveillance post-déploiement détecte une anomalie, ce qui supprime les délais de détection et de décision.

### 7. Difficultés rencontrées

- **Test de fumée silencieux** : le script fourni ne produit aucune sortie en cas de succès, ce qui rendait le résultat invisible dans les logs. Une étape *Résultat du test de fumée* a été ajoutée pour afficher la réponse de `/health` et la version déployée.
- **Premier appel en échec** (`curl: (56) Connection reset by peer`) : juste après `docker run`, gunicorn n'est pas encore prêt. Le test de fumée réessaie toutes les 2 secondes et réussit au deuxième essai. Cela montre qu'un conteneur démarré n'est pas forcément prêt à servir, et pourquoi un test de fumée doit réessayer plutôt que faire un seul appel.

  ![Premier appel du test de fumée en échec](docs/captures-jour2/jour2-smoke-curl56.png)

- **Release publiée trop tôt** (constatée sur le dépôt d'un camarade) : un job `release` dépendant directement de `image` publiait la release avant le déploiement, alors même que la recette avait échoué. Le job doit dépendre de `deploy-production`.
- **Secrets en dur dans `app/config.py`** (`SECRET_KEY`, clés d'accès) : ils se retrouvent dans l'image publiée. Ce point sera traité au jour 3 (gestion des secrets).


## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline