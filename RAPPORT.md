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

### Partie A – Chasse aux secrets et durcissement

#### 1. Inventaire des secrets

**gitleaks** (`gitleaks git -v`, 28 commits analysés, version locale) : 1 résultat.

![gitleaks en local](docs/captures-jour3/jour3-gitleaks-local.png)

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` (commit `633072e`) | `generic-api-key` (entropie 5,13) | **Vrai secret** | Clé secrète d'accès au stockage (`STORAGE_SECRET_ACCESS_KEY`) : chaîne aléatoire de 40 caractères au format d'une clé secrète AWS, donnant accès aux données stockées. |
| `app/config.py:9` (commit `633072e`) | `aws-access-token`, détecté **uniquement par la version de gitleaks utilisée en CI** (8.30.1) | **Vrai secret** | Identifiant de clé d'accès (`STORAGE_ACCESS_KEY_ID`, préfixe `AKIA`). Seul, il est moins critique, mais il forme une paire avec la clé secrète et doit être révoqué avec elle. |

**Secret non détecté par gitleaks (faux négatif)** :

| Fichier et ligne | Secret | Pourquoi gitleaks ne le voit pas |
|---|---|---|
| `app/config.py:8` | `SECRET_KEY` de Flask (`"vinci-super-secret-key-2026"`) | Valeur composée de mots du dictionnaire, à l'entropie trop faible pour la règle générique. C'est pourtant un vrai secret : elle signe les sessions et les cookies, et sa fuite permet de les forger. |

**bandit** (`bandit -r app wsgi.py`) : 5 alertes.

| Fichier et ligne | Règle | Sévérité / confiance | Analyse |
|---|---|---|---|
| `app/config.py:8` | B105 hardcoded password | Low / Medium | Vrai secret (`SECRET_KEY`) |
| `app/config.py:10` | B105 hardcoded password | Low / Medium | Vrai secret (`STORAGE_SECRET_ACCESS_KEY`) |
| `app/routes.py:69` | B608 injection SQL | Medium / Low | Vraie vulnérabilité : `/tasks/search` concatène le paramètre `q` dans la requête SQL |
| `app/routes.py:77` | B506 `yaml.load` non sûr | Medium / High | Vraie vulnérabilité : `yaml.Loader` permet d'instancier des objets Python arbitraires (exécution de code) |
| `wsgi.py:6` | B104 écoute sur toutes les interfaces | Medium / Medium | Faux positif dans notre contexte : écouter sur `0.0.0.0` est nécessaire dans un conteneur pour être joignable |

**Les deux outils trouvent-ils les mêmes choses ? Non**, car ils ne fonctionnent pas de la même manière :
- **gitleaks** analyse le **contenu** des chaînes (motifs connus de jetons, entropie) dans **tout l'historique Git**, quel que soit le langage. Il repère un secret même supprimé depuis, mais il rate les secrets à faible entropie. Sa détection dépend aussi de sa **version** : la version locale n'a pas vu la clé `AKIA…`, la version utilisée en CI l'a trouvée.
- **bandit** analyse la **structure du code Python** dans la **version actuelle** uniquement. Pour B105, il se fie au **nom de la variable** (`SECRET`, `KEY`, `PASSWORD`…) et non à la valeur : il signale `SECRET_KEY` malgré sa faible entropie, mais pas l'identifiant `STORAGE_ACCESS_KEY_ID`. Il ne voit pas l'historique, mais détecte aussi des failles de code (injection SQL, YAML non sûr) que gitleaks ne cherche pas.

Les deux outils sont donc **complémentaires**. Aucun n'a trouvé seul les trois secrets.

#### 2. Procédure de remédiation (si les secrets étaient réels)

**Principe : un secret publié est un secret compromis.** Le dépôt est public : des robots parcourent GitHub en continu et récupèrent les clés en quelques minutes. Supprimer le secret du code ne suffit pas. La seule mesure qui neutralise la fuite est la **révocation**, à faire en premier et sous 24 heures (PSSI R1).

**Étape 1 · Contenir : révoquer et remplacer (immédiatement)**
1. **Révoquer la paire de clés de stockage** dans la console du fournisseur, puis en générer une nouvelle. C'est le secret le plus critique, car il donne un accès direct aux données.
2. **Générer une nouvelle `SECRET_KEY` Flask.** Changer la clé invalide toutes les sessions et tous les cookies signés avec l'ancienne : un attaquant ne peut plus forger de session.
3. **Stocker les nouvelles valeurs dans le gestionnaire de secrets** (secrets d'environnement GitHub, coffre type Vault), jamais dans le code (PSSI R7), puis **redéployer**.
4. **Vérifier que les anciennes valeurs ne fonctionnent plus.**

On révoque **avant** de corriger le code : tant que la clé reste valide, chaque minute est une fenêtre d'exploitation, alors que modifier le code ne change rien pour quelqu'un qui l'a déjà copiée.

**Étape 2 · Prévenir (dans l'heure)**

| Qui | Pourquoi |
|---|---|
| **RSSI** | Obligatoire : incident de sécurité, délai de révocation de 24 h (R1). Il pilote l'analyse et décide des suites. |
| **Responsable de l'équipe et du produit** | Coordination, impact sur le service (sessions invalidées, redéploiement). |
| **Propriétaire du compte de stockage ou de l'infrastructure** | Révocation des clés et analyse des journaux d'accès. |
| **DPO**, si des données personnelles sont stockées | Si un accès frauduleux aux données est constaté, la violation doit être notifiée à la CNIL sous 72 h (RGPD, art. 33). |
| **L'auteur du commit** | Sans recherche de coupable : comprendre comment c'est arrivé pour éviter que ça se reproduise. |

**Étape 3 · Vérifier l'absence d'usage frauduleux**, sur la période allant du premier commit contenant le secret (`633072e`, le 30/11/2026) jusqu'à la révocation :
- **Clés de stockage** : journaux d'accès du fournisseur (type AWS CloudTrail) pour cet identifiant. On cherche des adresses IP ou des régions inconnues, des volumes de téléchargement anormaux, des listages ou suppressions d'objets, ou la création de ressources (une facture qui grimpe est un signal classique).
- **`SECRET_KEY`** : journaux de l'application, pour repérer des sessions valides sans connexion correspondante, ou des accès à des comptes depuis des adresses inhabituelles.
- **Dépôt** : alertes de *Secret scanning* de GitHub.
- **Tracer** : documenter ce qui a été vérifié, sur quelle période, et le résultat. Ces preuves sont conservées au moins 90 jours (R10).

**Étape 4 · Corriger et empêcher la récidive** : externaliser les secrets, ajouter gitleaks en CI (bloquant) et en pre-commit, activer *Secret scanning* et *Push protection*, et documenter les secrets révoqués dans `.gitleaksignore`.

**Étape 5 · Faut-il réécrire l'historique Git ?** La réécriture (`git filter-repo` ou BFG, puis `git push --force`) supprime le secret de tous les commits.

| Avantages | Risques et inconvénients |
|---|---|
| Le secret n'est plus visible dans l'historique du dépôt. | Tous les SHA suivants changent : les clones, branches et PR en cours deviennent incompatibles, et chaque membre de l'équipe doit recloner. |
| Le scan de l'historique repasse au vert sans liste d'exceptions. | Impose un push forcé sur `main`, que nos propres règles interdisent : il faut lever temporairement la protection, ce qui est risqué en soi. |
| Respect littéral de la PSSI R1 (« ni dans l'historique »). | Casse la traçabilité : tags `v1.0.0` et `v1.1.0`, releases, liens dans les PR et preuves du rapport ne pointent plus sur les mêmes SHA. |

**Ce que la réécriture ne résout pas :** le secret a déjà pu être copié. Les forks, les clones locaux, les caches de GitHub (les anciens commits restent accessibles un temps par leur SHA), les miroirs et les archives des robots **ne sont pas touchés**. La réécriture ne remplace jamais la révocation.

**Notre position :** **révocation obligatoire, réécriture non systématique.** Une fois révoquées, les valeurs restant dans l'historique sont inutilisables. On les documente dans `.gitleaksignore` plutôt que de casser l'historique partagé. On réserverait la réécriture aux secrets impossibles à renouveler, ou aux données personnelles. Comme la PSSI R1 exclut les secrets de l'historique, ce choix constitue une **dérogation**, à justifier et à faire valider par le RSSI, pour 30 jours maximum (R8).

#### 3. Externalisation des secrets

- `app/config.py` : chaque valeur en dur est remplacée par `os.environ.get("NOM", "")`. La valeur par défaut vide permet aux tests de tourner sans secret.
- Une **nouvelle** `SECRET_KEY` a été générée (`secrets.token_hex(32)`), l'ancienne étant considérée comme compromise, puis enregistrée comme **secret de l'environnement `production`**. Elle est chiffrée, masquée automatiquement dans les logs (`***`), et accessible uniquement aux jobs liés à `production`, donc après approbation (PSSI R7).
- `scripts/deploy.sh` transmet la variable au conteneur avec `-e SECRET_KEY`, sans `=valeur` : la valeur n'apparaît jamais en clair dans la commande ni dans les logs.
- Le secret est passé via `env:` dans le job `deploy-production` de `cd.yml` **et** dans le job `rollback` de `rollback.yml`. Sans ce second ajout, une version restaurée démarrerait sans clé.
- **Vérification** : les 9 tests passent, et bandit ne remonte plus aucune alerte B105 (sévérité Low : 0). Les 3 alertes Medium restantes (B608, B506, B104) concernent le code et seront traitées dans la suite du jour 3 (R4).

![bandit après externalisation](docs/captures-jour3/jour3-bandit-apres.png)

![Tests et lint après externalisation](docs/captures-jour3/jour3-tests-apres.png)

#### 4. gitleaks en CI et en pre-commit

**Workflow `security.yml`**, job `Secrets (gitleaks)` : `actions/checkout` avec `fetch-depth: 0` (historique complet) puis `gitleaks/gitleaks-action`. Il se déclenche sur les PR, sur les push dans `main`, manuellement (`workflow_dispatch`) et chaque lundi (`schedule`).

**Pourquoi le job échoue alors que les secrets ont été retirés :** retirer les secrets du code ne les retire pas de l'**historique**. Le commit `633072e` contient toujours les valeurs, lisibles par n'importe qui sur GitHub. Lors d'un scan complet, gitleaks parcourt tout l'historique et continue donc de les signaler. C'est le comportement attendu : le problème n'est pas réglé par la correction du code, mais par la **révocation**.

*Nuance :* sur une PR ou un push, gitleaks-action n'analyse que les **nouveaux commits**. Seule une exécution manuelle ou planifiée parcourt tout l'historique. Le scan hebdomadaire complète donc le contrôle à chaque modification : il repère un secret ancien, ou une nouvelle règle de détection qui s'applique à d'anciens commits.

![Scan complet : clé AWS détectée](docs/captures-jour3/jour3-gitleaks-ci-aws.png)

**`.gitleaksignore`** : les empreintes des deux secrets révoqués, avec la date de révocation.
```
# Paire de clés de stockage exposée dans app/config.py (commit 633072e)
# Révoquée et remplacée le 2026-12-02, nouvelles valeurs dans le coffre GitHub (PSSI R1/R7)
633072ef5e1b34c041435c607d051e671156cc46:app/config.py:generic-api-key:10
633072ef5e1b34c041435c607d051e671156cc46:app/config.py:aws-access-token:9
```
Chaque empreinte ne vaut que pour ce commit, ce fichier, cette règle et cette ligne. Si le même secret, ou un autre, réapparaît ailleurs, il est de nouveau détecté. La version de gitleaks est **figée en CI** (`GITLEAKS_VERSION: 8.30.1`) et alignée sur les postes, pour que le contrôle soit reproductible.

![Scan complet de l'historique : aucune fuite](docs/captures-jour3/jour3-gitleaks-scan-complet.png)

**Hook pre-commit** (`.pre-commit-config.yaml`, hook gitleaks) : une tentative de commit d'un faux jeton `ghp_…` (36 caractères) est **refusée** avant même d'arriver dans l'historique (règle `github-pat`).

![Commit du faux jeton refusé](docs/captures-jour3/jour3-precommit-refus.png)

**GitHub** : *Secret Protection* (secret scanning) et *Push protection* sont activés. GitHub refuse désormais côté serveur un push contenant un secret reconnu, même si le hook local est absent ou contourné.

Ces trois niveaux sont complémentaires : le **pre-commit** bloque au plus tôt, sur le poste. La **Push protection** bloque à l'arrivée sur GitHub. La **CI** est la garantie qui ne dépend d'aucun poste, et la seule qui analyse l'historique complet.

#### 5. Durcissement des workflows

| Mesure | Mise en œuvre | Risque couvert |
|---|---|---|
| `permissions: {}` | Au niveau des 4 workflows, puis droits strictement nécessaires job par job (par exemple `contents: read`, `packages: write` pour le build, `contents: write` pour la seule release). | Moindre privilège (R7) : un job compromis ne dispose que de ses propres droits. |
| `persist-credentials: false` | Sur les 8 `actions/checkout`. Aucun job ne pousse de code, la release passant par l'API (`gh`). | Par défaut, checkout laisse le jeton GitHub dans la configuration Git du runner, où une étape suivante (script, dépendance, action tierce) pourrait le lire. |
| Actions épinglées par SHA | **Toutes** les actions, par SHA de commit complet avec la version en commentaire (par exemple `actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6.1.0`). | Un tag est mobile : si le dépôt d'une action est compromis, l'attaquant peut déplacer le tag vers du code malveillant, qui s'exécuterait avec nos secrets (cas de `tj-actions/changed-files` en 2025). Un SHA est immuable. |
| Pas d'expression dans `run:` | Aucun `${{ github.event... }}`. Les valeurs dynamiques (digest, version, image) passent par `env:`. | Injection de commande : un titre de PR ou un nom de branche contrôlé par un attaquant, inséré directement dans un script, serait exécuté. Via `env:`, le shell le traite comme une donnée. |

`actions/checkout` (v4 → v6) et `actions/setup-python` (v5 → v6) ont été montés en version majeure à cette occasion, ce qui supprime l'avertissement « Node.js 20 is deprecated » pour ces actions.

#### 6. Dependabot

`.github/dependabot.yml` surveille chaque semaine trois écosystèmes : `pip` (`requirements*.txt`), `github-actions` (il met à jour le SHA épinglé **et** le commentaire de version) et `docker` (image de base du `Dockerfile`).

Dès l'activation, **12 PR** ont été ouvertes : ruff, pyyaml, jinja2, gunicorn, flask, pytest, actions Docker…

![PR ouvertes par Dependabot](docs/captures-jour3/jour3-dependabot-pr.png)

Chaque PR passe par les mêmes contrôles que le reste : CI obligatoire, scan de secrets et revue (R2). La PR **Flask 3.0.3 → 3.1.3 échoue en CI** : Flask 3.1 requiert une version de Werkzeug plus récente que celle figée dans `requirements.txt`. Dependabot mettant à jour un paquet à la fois, la PR crée un conflit de dépendances. La CI a bloqué cette mise à jour incomplète avant qu'elle n'atteigne `main`. Flask et Werkzeug devront être mis à jour ensemble (ou regroupés avec la clé `groups` de Dependabot). Plusieurs mises à jour corrigent des vulnérabilités connues : elles seront priorisées dans la partie B (R3). Aucune PR n'est fusionnée à ce stade.

#### 7. Conformité à la PSSI (état après la partie A)

| Règle | État | Preuve |
|---|---|---|
| R1 · Aucun secret dans le code ni l'historique, révocation sous 24 h | ⚠️ Partiel | Secrets retirés du code et révoqués. Ils restent dans l'historique, documentés dans `.gitleaksignore` : **dérogation** à valider par le RSSI (R8). |
| R2 · Revue distincte et approbation tracée | ✅ | Ruleset (PR et revue obligatoires), environnement `production` avec *Required reviewers* et *Prevent self-review*. |
| R4 · Analyse de sécurité à chaque modification | ⚠️ Partiel | gitleaks à chaque PR et push. L'analyse SAST du code (bandit) reste à intégrer, et ses 3 alertes Medium à traiter (partie B). |
| R7 · Moindre privilège, secrets dans un coffre | ✅ | `permissions: {}` et droits par job, `persist-credentials: false`, secrets d'environnement GitHub. |

#### 8. Difficultés rencontrées

- **Hook pre-commit bloqué par Windows** (`WinError 4551`) : le hook `gitleaks` standard compile un exécutable dans le cache de pre-commit, et la stratégie de contrôle des applications de Windows a bloqué ce binaire non signé. Nous avons utilisé `gitleaks-system`, qui s'appuie sur le gitleaks installé via Scoop. Un hook local dépend du poste du développeur et peut être absent ou contourné : le contrôle en CI reste indispensable.
- **Résultats différents entre le poste et la CI** : le scan complet en CI a détecté la clé `AKIA…` (`aws-access-token`) que la version locale n'avait pas vue, car gitleaks-action utilise par défaut la dernière version de l'outil. Nous avons figé `GITLEAKS_VERSION` et aligné les postes.
- **Version mal formatée** : `GITLEAKS_VERSION: "v8.30.1"` a produit une URL de téléchargement en `vv8.30.1` (erreur 404), car l'action ajoute elle-même le `v`. La valeur correcte est `8.30.1`.

![Erreur de téléchargement de gitleaks](docs/captures-jour3/jour3-gitleaks-version-404.png)


### Partie B – Pipeline de sécurité

#### 7. Le workflow `security.yml` complet

Déclencheurs : push sur `main`, PR vers `main`, chaque lundi à 6 h (`schedule`), et manuel (`workflow_dispatch`). Les 5 jobs tournent **en parallèle**.

| Job (nom du check) | Outil et configuration | Bloquant | Règle PSSI |
|---|---|---|---|
| `Secrets (gitleaks)` | gitleaks sur l'historique complet, version figée, empreintes révoquées dans `.gitleaksignore` | Oui | R1 |
| `SAST (Semgrep)` | conteneur `semgrep/semgrep:1.187.0`, règles `p/python` et `p/owasp-top-ten`, rapport SARIF publié dans *Security › Code scanning* (`upload-sarif`, seule permission `security-events: write`) | Non (rapport) | R4 |
| `SAST (Bandit)` | `bandit -r app wsgi.py --severity-level medium` | Oui | R4 |
| `Dépendances (pip-audit, Trivy)` | `pip-audit -r requirements.txt`, puis Trivy `fs` (`HIGH,CRITICAL`, `ignore-unfixed: true`, `exit-code: "1"`) | Oui | R3 |
| `Image (Trivy, SBOM)` | `docker build`, Trivy `image` (mêmes seuils), puis SBOM CycloneDX archivé 90 jours | Oui | R3, R5, R6, R10 |

**Choix de conception :**
- **Moindre privilège** (R7) : `permissions: {}` au niveau du workflow. Seul le job Semgrep reçoit `security-events: write`, les autres ont uniquement `contents: read`.
- **Versions figées** (`bandit==1.9.4`, `pip-audit==2.10.1`, image Semgrep, actions épinglées par SHA) : un même commit donne le même résultat partout, comme pour gitleaks.
- **`if: always()`** sur la publication SARIF, sur Trivy `fs` et sur le SBOM : même si une étape précédente échoue, le rapport est publié, Trivy analyse quand même les dépendances, et **le SBOM est toujours produit**. Un inventaire est justement indispensable quand l'image est vulnérable.
- **`ignore-unfixed: true`** : seules les vulnérabilités **disposant d'un correctif** sont bloquantes, ce qui correspond exactement à la PSSI R3. Une vulnérabilité sans correctif ne peut pas être traitée par une mise à jour : elle relève d'une analyse de risque, pas d'un blocage automatique.
- **Semgrep non bloquant** : il couvre un spectre plus large (OWASP Top 10) avec davantage de faux positifs. Il sert de rapport à trier dans Code scanning, alors que Bandit, plus ciblé, fait foi pour le blocage (R4).

**SBOM (R6, R10)** : l'artefact `sbom-cyclonedx` est produit et conservé 90 jours, même lorsque le scan de l'image échoue.

![Artefacts du run : SBOM et rapport gitleaks](docs/captures-jour3/jour3-sbom-artefact.png)

#### 8. Contrôles obligatoires et problèmes détectés

Les checks `Secrets (gitleaks)`, `SAST (Bandit)`, `Dépendances (pip-audit, Trivy)` et `Image (Trivy, SBOM)` ont été ajoutés aux **status checks requis** du ruleset de `main`. Semgrep n'y figure pas, puisqu'il est non bloquant.

![Checks de sécurité requis dans le ruleset](docs/captures-jour3/jour3-checks-requis.png)

Lancé sur le code actuel (`workflow_dispatch`), le workflow **échoue** sur les trois jobs bloquants : Bandit, Dépendances et Image. Secrets et Semgrep sont verts. Le blocage est effectif : la PR de documentation ouverte ensuite n'a pas pu être fusionnée, ses checks de sécurité étant rouges. À partir de maintenant, aucune modification n'entre sur `main` tant que ces problèmes ne sont pas corrigés.

![Run du workflow Sécurité sur main](docs/captures-jour3/jour3-securite-run-main.png)

**Dépendances Python (pip-audit) : 25 vulnérabilités connues dans 4 paquets.**

| Outil | Paquet | Version | Identifiants | Version corrigée | Fichier |
|---|---|---|---|---|---|
| pip-audit | Werkzeug | 3.0.3 | PYSEC-2026-1860, -2044, -2045, -2046, -2320, -3417, -4312 (7) | 3.0.6 à 3.1.9 | `requirements.txt` |
| pip-audit | Jinja2 | 3.1.4 | PYSEC-2026-1471, -1472, -1475 (3) | 3.1.5 / 3.1.6 | `requirements.txt` |
| pip-audit | requests | 2.31.0 | PYSEC-2026-1872, -1873, -2275 (3) | 2.32.0 à 2.33.0 | `requirements.txt` |
| pip-audit | Flask | 3.0.3 | PYSEC-2026-2151 (1) | 3.1.3 | `requirements.txt` |

*Le total de 25 compte certaines vulnérabilités en double : pip-audit les signale une fois par chemin de résolution.*

![pip-audit](docs/captures-jour3/jour3-pip-audit.png)

**Image de conteneur (Trivy `image`)** :

| Outil | Composant | CVE | Sévérité | Installée | Corrigée | Analyse |
|---|---|---|---|---|---|---|
| Trivy image | `libzstd1` (Debian 13.8) | CVE-2026-124851 | **HIGH** | 1.5.7+dfsg-1 | 1.5.7+dfsg-1+deb13u1 | Fuite d'informations via un buffer non initialisé dans la bibliothèque de compression zstd. C'est un paquet de l'**image de base**, invisible pour pip-audit. Il se corrige en reconstruisant l'image sur une base `python:3.12-slim` à jour (R5). |

![Trivy image](docs/captures-jour3/jour3-trivy-image.png)

**Code source (Bandit, bloquant) :**

| Outil | Règle | Fichier | Sévérité / confiance | Analyse |
|---|---|---|---|---|
| Bandit | B608 (CWE-89) injection SQL | `app/routes.py:69` | Medium / Low | `/tasks/search` concatène le paramètre `q` dans la requête : un attaquant peut lire ou modifier la base. À corriger avec une requête paramétrée. |
| Bandit | B506 (CWE-20) `yaml.load` non sûr | `app/routes.py:77` | Medium / High | `yaml.Loader` permet d'instancier des objets Python arbitraires depuis le corps de la requête : exécution de code à distance. À corriger avec `yaml.safe_load`. |
| Bandit | B104 écoute sur toutes les interfaces | `wsgi.py:6` | Medium / Medium | `app.run(host="0.0.0.0", port=8000, debug=True)`. En production, ce bloc n'est pas exécuté (gunicorn importe `app` directement) et l'écoute sur `0.0.0.0` est normale dans un conteneur. Mais lancé avec `python wsgi.py`, il expose le **débogueur Werkzeug** à tout le réseau, ce qui permet d'exécuter du code arbitraire (voir l'alerte CodeQL ci-dessous). À corriger avec `debug=False` (ou piloté par une variable d'environnement). |

![Bandit](docs/captures-jour3/jour3-bandit-ci.png)

**Code source (Semgrep, non bloquant, *Security › Code scanning*) :**

| Outil | Règle | Fichier | Sévérité | Analyse |
|---|---|---|---|---|
| Semgrep | `python.lang.security.deserialization.avoid-pyyaml-load` | `app/routes.py:77` | Error | Même faille que Bandit B506 : désérialisation YAML non sûre, permettant d'exécuter du code arbitraire. |

![Semgrep dans Code scanning](docs/captures-jour3/jour3-semgrep-code-scanning.png)

**Code source (CodeQL, *Security › Code scanning*) :** l'activation des options de sécurité du dépôt a aussi activé l'analyse **CodeQL** automatique de GitHub (« default setup »), un troisième outil SAST. Sur `main`, il remonte 3 alertes :

| Outil | Alerte | Fichier | Sévérité | Recoupe |
|---|---|---|---|---|
| CodeQL | Deserialization of user-controlled data | `app/routes.py:77` | **Critical** | Bandit B506, Semgrep `avoid-pyyaml-load` |
| CodeQL | SQL query built from user-controlled sources | `app/routes.py:70` | **High** | Bandit B608 |
| CodeQL | Flask app is run in debug mode | `wsgi.py:6` | **High** | Bandit B104 (même ligne) |

CodeQL suit le **flux de données** : il montre que la valeur provient de la requête de l'utilisateur et atteint une fonction dangereuse. C'est pourquoi il classe ces failles en Critical et High, là où Bandit, qui analyse motif par motif, les classe en Medium. Les trois failles du code sont ainsi confirmées par trois outils indépendants.

![Alertes CodeQL dans Code scanning](docs/captures-jour3/jour3-codeql-alertes.png)

**Synthèse :** les outils se recoupent sur le code (Bandit, Semgrep et CodeQL trouvent tous le `yaml.load`), mais chacun apporte une couverture que les autres n'ont pas. pip-audit voit les dépendances Python déclarées, Trivy `image` voit en plus les paquets système de l'image de base, et Semgrep couvre plus largement l'OWASP Top 10. Ces corrections feront l'objet de la partie C : mise à jour des dépendances (en s'appuyant sur les PR Dependabot, Flask et Werkzeug ensemble), reconstruction de l'image et correction du code.

**Avertissements relevés dans les runs** : *CodeQL Action v3 will be deprecated in December 2026* (le sujet impose `upload-sarif@v3`, il faudra passer en v4), et *Node.js 20 is deprecated* pour gitleaks-action, upload-sarif et upload-artifact. Ces montées de version seront proposées par Dependabot.

### Partie C – Remédiation, non-régression et conformité

Les corrections des étapes 9 à 11 ont été faites sur une même branche, fusionnée par la PR #45 (branche `sec/pipeline-securite`, et non `fix/securite` comme le suggérait le sujet : elle regroupe le pipeline de la partie B et les corrections). Les nouveaux contrôles étant obligatoires, aucune fusion n'était possible avant que **tous** les problèmes soient corrigés.

#### 9. Correction du code et tests de non-régression

**Méthode : le test d'abord.** Les tests de `tests/test_security.py` ont été écrits et exécutés sur l'ancien code **avant** toute correction (commit `test:` séparé du commit `fix:` dans l'historique).

| Test | Faille ciblée | Ancien code | Code corrigé |
|---|---|---|---|
| `test_recherche_injection_sql` : `?q=' OR '1'='1` ne renvoie aucune tâche | Injection SQL (Bandit B608, CodeQL High) | ❌ échec : la requête renvoyait **toutes** les tâches | ✅ |
| `test_recherche_fonctionne_toujours` | Pas de régression fonctionnelle | ✅ | ✅ |
| `test_import_yaml_refuse_objet_python` : `!!python/object/apply:os.system` doit renvoyer 400 | Désérialisation YAML (Bandit B506, Semgrep, CodeQL Critical) | ❌ échec : réponse 201, et la commande `echo vulnerable` a **réellement été exécutée** pendant le test | ✅ |
| `test_import_yaml_valide` | Pas de régression fonctionnelle | ✅ | ✅ |
| `test_serveur_dev_sans_debug` | Débogueur Werkzeug activé (CodeQL High) | ❌ échec | ✅ |
| `test_serveur_dev_sans_ecoute_toutes_interfaces` | Écoute sur `0.0.0.0` (Bandit B104) | ❌ échec | ✅ |

**Résultat :** sur l'ancien code, **4 échecs et 2 succès**. Après correction, **15 tests passent** (9 existants et 6 nouveaux), ruff est OK, et bandit ne remonte plus aucun problème (`No issues identified`).

**Corrections :**
- **Injection SQL** (`app/routes.py`, `search_tasks`) : requête **paramétrée** (`LIKE ?` avec `f"%{q}%"` passé en paramètre). La saisie de l'utilisateur est transmise comme une donnée, jamais interprétée comme du SQL.
- **Désérialisation YAML** (`app/routes.py`, `import_tasks`) : `yaml.safe_load`, qui n'instancie que des types simples (listes, chaînes, nombres). Un document invalide ou contenant une balise Python est rejeté avec un code **400**, et seul une liste est acceptée.
- **Serveur de développement** (`wsgi.py`) : `app.run(host="127.0.0.1", port=8000, debug=False)`. Ce bloc ne sert qu'à lancer l'application à la main. En production, gunicorn écoute toujours sur `0.0.0.0:8000` via le `CMD` du Dockerfile, ce qui est nécessaire dans un conteneur.

Les deux tests « fonctionne toujours » garantissent qu'une faille n'a pas été « corrigée » en cassant la fonctionnalité. Ces tests font désormais partie de la CI : toute réintroduction de ces failles fera échouer le pipeline.

#### 10. Mise à jour des dépendances

| Paquet | Avant | Après | Motif |
|---|---|---|---|
| Flask | 3.0.3 | 3.1.3 | 1 vulnérabilité |
| Werkzeug | 3.0.3 | 3.1.9 | 7 vulnérabilités. C'est aussi la version minimale requise par Flask 3.1 |
| Jinja2 | 3.1.4 | 3.1.6 | 3 vulnérabilités |
| requests | 2.31.0 | 2.34.2 | 3 vulnérabilités |
| gunicorn | 22.0.0 | 27.0.1 | Version testée en CI par Dependabot (PR #38) |
| PyYAML | 6.0.2 | 6.0.4 | Version proposée par Dependabot (PR #40) |
| urllib3 (transitive) | non figée (2.7.0 dans l'image) | 2.8.0 | 2 CVE HIGH détectées par Trivy dans l'image |

Flask et Werkzeug ont été mis à jour **ensemble**, ce qui résout le conflit qui faisait échouer la PR Dependabot de Flask. Après mise à jour : les tests passent, et **`pip-audit -r requirements.txt` ne remonte plus aucune vulnérabilité**.

**Image de conteneur.** Deux problèmes que pip-audit ne pouvait pas voir, car il n'analyse que `requirements.txt` :
- **CVE-2026-124851** (`libzstd1`, paquet Debian de l'image de base) : ajout d'un `apt-get upgrade` dans l'étape finale du Dockerfile, qui applique les correctifs de sécurité de l'OS à chaque build.
- **5 vulnérabilités HIGH** dans des paquets Python **non déclarés** présents dans l'image : `msgpack` 1.1.2, `setuptools` 70.3.0 et `urllib3` 2.7.0. urllib3, dépendance transitive de requests, est désormais figée. msgpack et setuptools proviennent des outils d'installation (pip) de l'image de base, inutiles à l'exécution : `pip`, `setuptools` et `wheel` sont **désinstallés de l'image finale**. L'image est ainsi plus minimale (R5).

Seul le scan de l'image révèle ce qui est réellement livré, d'où l'importance du job Image.

#### 11. Exception documentée (`.trivyignore`)

Après correction, aucune vulnérabilité HIGH ou CRITICAL corrigeable ne subsiste. Une **exception fictive** démontre le format attendu :

```
# Identifiant  : CVE-2026-00001 (fictive)
# Composant    : libexemple1 1.2.3-1 (paquet Debian de l'image de base)
# Justification: correctif Debian pas encore publié ; la fonction vulnérable
#                (décompression de fichiers fournis par l'utilisateur) n'est
#                jamais appelée par VinciTasks.
# Mesure       : scan planifié chaque lundi, reconstruction de l'image dès
#                publication du correctif.
# Validé par   : J. Martin, RSSI (fictif)
# Créée le     : 2026-12-02
# Expire le    : 2027-01-01
# CVE-2026-00001 exp:2027-01-01
```

- Le suffixe **`exp:AAAA-MM-JJ`** est géré par Trivy : à cette date, l'exception **expire automatiquement**, et le pipeline redevient bloquant. La règle R8 (30 jours maximum) est ainsi appliquée par l'outil, et non laissée à la mémoire de l'équipe.
- La ligne de l'exception fictive est **commentée** : la CVE étant inventée, une ligne active pourrait masquer par erreur une vraie vulnérabilité portant ce numéro.

#### 12. Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| **R1** · Aucun secret dans le code ni l'historique, révocation sous 24 h | gitleaks (version figée) ; hook pre-commit gitleaks ; *Secret scanning* et *Push protection* de GitHub | `security.yml` › `Secrets (gitleaks)` à chaque PR et push, **historique complet** chaque lundi et à la demande ; poste du développeur ; serveur GitHub | Résumé du job, artefact `gitleaks-results.sarif`, refus du commit (capture), `.gitleaksignore` daté | Les secrets révoqués **restent dans l'historique** (dérogation à faire valider, R8). Les secrets à faible entropie échappent à gitleaks (`SECRET_KEY` non détectée). La **révocation sous 24 h** reste une procédure humaine, non automatisée. Le hook local peut être absent ou contourné (`--no-verify`). |
| **R2** · Revue distincte et approbation tracée avant déploiement | Ruleset sur `main` : PR obligatoire, 1 approbation, revue des Code Owners, checks obligatoires, push forcé et suppression interdits ; environnement `production` avec *Required reviewers* et *Prevent self-review* | GitHub (ruleset) ; `cd.yml` › `deploy-production` et `rollback.yml` (`environment: production`) | Historique des revues de PR, journal des déploiements (qui a approuvé, quand), résumé de déploiement | L'option **« Allow administrators to bypass »** est cochée sur l'environnement `production` : un administrateur peut contourner l'approbation. Avec une petite équipe, l'indisponibilité d'un relecteur bloque les livraisons, ce qui crée une tentation de contournement. |
| **R3** · Aucune vulnérabilité HIGH/CRITICAL corrigeable en production | pip-audit ; Trivy `fs` et Trivy `image` (`HIGH,CRITICAL`, `ignore-unfixed`, bloquants) ; Dependabot hebdomadaire | `security.yml` › `Dépendances (pip-audit, Trivy)` et `Image (Trivy, SBOM)`, à chaque PR et push, et chaque lundi | Logs des jobs, PR Dependabot, statut des checks requis | Le scan ne protège que **le code au moment de la fusion** : une CVE publiée après la mise en production n'est vue qu'au scan du lundi, sans redéploiement automatique. Les vulnérabilités **sans correctif** (`ignore-unfixed`) sont acceptées sans analyse. Les dépendances transitives ne sont pas toutes figées. **Proposition :** fichier de verrouillage avec empreintes (`pip-compile --generate-hashes`) et scan quotidien de l'image en production. |
| **R4** · Analyse de sécurité automatisée à chaque modification, anomalies ≥ moyennes bloquantes | Bandit (`--severity-level medium`, bloquant) ; Semgrep (`p/python`, `p/owasp-top-ten`) ; CodeQL (default setup) ; tests de non-régression | `security.yml` › `SAST (Bandit)` (check obligatoire) et `SAST (Semgrep)` ; CodeQL ; `ci.yml` › `Tests` | Logs Bandit, alertes SARIF dans *Security › Code scanning*, tests `test_security.py` | **Semgrep et CodeQL ne sont pas bloquants** : une alerte High de CodeQL n'empêcherait pas une fusion si Bandit ne la voit pas. Les outils SAST ont des faux négatifs et des faux positifs. **Proposition :** rendre CodeQL obligatoire au-dessus d'un seuil (règle *Code scanning* du ruleset), après une phase de tri. |
| **R5** · Image de base minimale maintenue, sans root, analysée avant publication | Image `python:3.12-slim` multi-stage, `apt-get upgrade`, pip et setuptools retirés, `USER 10001` ; Trivy `image` | `Dockerfile` ; `security.yml` › `Image (Trivy, SBOM)` | Log Trivy image, `docker exec … id` → `uid=10001` | **L'image analysée n'est pas l'image publiée** : `security.yml` construit sa propre image pour le scan, tandis que `cd.yml` reconstruit et publie sur GHCR sans attendre le résultat. « Analysée avant publication » n'est donc pas strictement garanti. **Proposition :** scanner dans le job `image` de `cd.yml` **avant** le push, ou publier l'image scannée elle-même (même digest). |
| **R6** · SBOM produit et conservé pour chaque version livrée | Trivy, format CycloneDX | `security.yml` › `Image (Trivy, SBOM)`, toujours produit (`if: always()`) | Artefact `sbom-cyclonedx`, conservé 90 jours | Le SBOM décrit l'image du scan, **pas chaque version livrée** (pas de SBOM attaché aux tags `v1.x` ni aux releases), et un artefact expire au bout de 90 jours. **Proposition :** générer le SBOM dans `cd.yml` sur l'image publiée, l'attacher à la release GitHub et l'attester (`actions/attest-sbom` ou `cosign attest`). |
| **R7** · Moindre privilège, secrets dans un coffre dédié | `permissions: {}` puis droits par job ; `persist-credentials: false` ; actions épinglées par SHA ; aucune expression `${{ }}` dans les `run:` ; secrets d'environnement GitHub | Les 4 workflows ; Settings › Environments | Fichiers de workflow (revus en PR), jeton `GITHUB_TOKEN` éphémère | Les secrets GitHub ne sont pas un coffre spécialisé (pas de rotation automatique, pas de secrets dynamiques). **Proposition :** coffre type HashiCorp Vault ou cloud KMS, avec fédération OIDC (pas de secret stocké dans GitHub). Le jeton GHCR (`GITHUB_TOKEN`) reste valable pendant toute la durée du job. |
| **R8** · Dérogation justifiée, validée par le RSSI, 30 jours max | Expiration automatique des exceptions Trivy (`exp:`) | `.trivyignore`, lu par Trivy dans `security.yml` | `.trivyignore` commenté (identifiant, justification, validateur, dates) | La **validation par le RSSI** n'est qu'un commentaire, non vérifiée techniquement. `.gitleaksignore` n'a pas d'expiration. **Proposition :** désigner le RSSI comme Code Owner de `.trivyignore` et `.gitleaksignore` : toute nouvelle exception exigerait alors son approbation dans la PR. |
| **R9** · Tests de sécurité dynamiques en recette avant la production | **Non couverte** | — | — | Aucun test dynamique (DAST) : le test de fumée ne vérifie que la version. **Proposition :** ajouter dans `cd.yml`, entre `deploy-recette` et `deploy-production`, un job OWASP ZAP (*baseline scan*) contre l'application déployée en recette, bloquant au-delà d'un seuil (sujet du jour 4). |
| **R10** · Journaux et preuves conservés au moins 90 jours | Rétention des artefacts fixée à 90 jours (`retention-days: 90`) ; journaux Actions et alertes Code scanning conservés par GitHub | `security.yml` ; paramètres du dépôt | Artefacts (SBOM, SARIF), historique des runs, alertes Code scanning | La rétention des journaux dépend d'un **paramètre du dépôt** (90 jours par défaut, modifiable par un administrateur), et les preuves restent stockées chez GitHub uniquement. **Proposition :** fixer explicitement la rétention et exporter régulièrement les preuves vers un stockage d'archivage immuable. |

**Bilan :** 8 règles sur 10 sont couvertes par des contrôles automatisés (R1 à R8, avec des limites identifiées). R9 n'est **pas couverte**, et R10 l'est par les paramètres de GitHub plutôt que par le pipeline. Les limites les plus importantes à traiter en priorité sont : l'**image publiée non analysée** avant publication (R5), le **SBOM non attaché aux versions** (R6), et l'**absence de DAST** (R9).

#### Bonus

L'activation de *Advanced Security* a activé l'analyse **CodeQL** automatique de GitHub (« default setup »). Ses 3 alertes recoupent les résultats de Bandit et Semgrep (voir partie B), et CodeQL les classe plus haut (Critical et High), car il suit le flux de données de la requête jusqu'à la fonction dangereuse.

#### Difficultés rencontrées (partie C)

- **Saut de ligne manquant** (W292) sur trois fichiers collés depuis l'éditeur : le job Lint a échoué, empêchant les tests de tourner (`needs: lint`). Corrigé avec `ruff check . --fix`.
- **Paquets non déclarés dans l'image** (msgpack, setuptools, urllib3) : invisibles pour pip-audit, détectés uniquement par le scan de l'image. Voir l'étape 10.

## Jour 4 – DAST, non-régression, performance du pipeline