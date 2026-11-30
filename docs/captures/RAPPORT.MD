# Rapport de TP – CI/CD M1

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Ruleset appliqué à la branche par défaut (`main`), statut **Active**.

| Règle | Réglage | Risque couvert |
|---|---|---|
| Restrict deletions | Activé | Empêche la suppression accidentelle ou malveillante de `main` et de tout son historique. |
| Block force pushes | Activé | Empêche de réécrire l'historique partagé : aucun commit déjà fusionné ne peut disparaître. |
| Require a pull request before merging | Activé, <1 / 0> approbation | Plus de push direct : chaque changement est visible, discuté et tracé avant d'arriver en production. |
| Dismiss stale approvals on new commits | Activé | Une approbation ne vaut que pour le code relu : un commit ajouté après la revue impose une nouvelle relecture. |
| Require review from Code Owners | <Activé / Désactivé> | Les fichiers sensibles (notamment `.github/workflows/`) doivent être validés par leur responsable désigné dans `CODEOWNERS`. |
| Require conversation resolution | Activé | Une remarque de revue ne peut pas être ignorée : la fusion est bloquée tant qu'elle n'est pas traitée. |
| Bypass list | Vide | Personne, administrateur compris, ne peut contourner les règles : elles s'appliquent à tous. |

<!-- Si tu es seul : garde cette phrase, sinon supprime-la -->
<!-- Seul sur le dépôt : 0 approbation obligatoire, car GitHub n'autorise pas l'auteur d'une PR à l'approuver. La revue est faite par un voisin en commentaire. -->

Fichiers de contribution ajoutés :
- `.github/CODEOWNERS` : désigne les responsables du code et du pipeline, qui sont automatiquement sollicités en revue.
- `.github/pull_request_template.md` : impose une description structurée (pourquoi, quoi, comment tester, impact sécurité) à chaque PR.

### Preuve du refus de push direct (capture)

Tentative de `git push` d'un commit directement sur `main` :

![Push direct refusé](docs/captures/jour1-push-refuse.png)

Le push est rejeté avec `GH013: Repository rule violations`. Le commit local a ensuite été annulé avec `git reset --hard origin/main`.

### Pull Request « priorite »

- PR #3 `feat/priorite-taches` : ajout du champ `priorite` (`basse`, `normale`, `haute`, défaut `normale`).
- Commits conventionnels : `feat: ajout du champ priorite`, puis `test: priorite par defaut, haute et invalide`.
- 3 tests ajoutés : priorité par défaut, priorité valide acceptée, priorité invalide refusée (code 400).
- Revue : commentaire de <nom du relecteur> avant approbation.

### Durée du pipeline avant / après cache

<!-- À compléter au TP 1B et TP 1C -->
- Durée totale du job (premier pipeline) : <...>
- `pip install` sans cache : <...>
- `pip install` avec cache, 1er passage : <...>
- `pip install` avec cache, 2e passage : <...>

### Difficultés rencontrées

- **Protection inactive au premier essai** : le premier push direct de test a été accepté sur `main`, car la règle n'était pas encore effective (<cause : ruleset non actif / bypass admin autorisé>). Après correction, le push a bien été refusé. Le commit parasite a été annulé par `git revert` via une PR, sans push forcé sur `main`.
- **Historique de branche à nettoyer** : la branche `feat/priorite-taches` contenait des commits parasites (fichier vide, commit de test). Elle a été reconstruite avant la fusion pour ne garder que deux commits conventionnels.
- **Droits du relecteur** : mon binôme ne pouvait pas relire la PR tant qu'il n'était pas ajouté comme collaborateur du dépôt.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline