# INFRA-002 — Montage persistant du corpus PDF privé

Mandat direct du 30 décembre 2026. Réutiliser `QA_PRIVATE_SOURCE` et le
marqueur d'INFRA-001 pour monter un dossier dédié en lecture seule à
`/workspace/data/input/qa-private/` lors de la création du runtime Podman.
Conserver le choix local hors Git et hors checkout de session. Préserver la
copie contrôlée et les réserves et preuves historiques d'INFRA-001.

Inspecter arrêt, application, reprise et renouvellement. Refuser les sources
ambiguës, liens et dossiers trop larges, ainsi que toute destination qui
masquerait une copie ou un chemin suivi. Garder les privilèges et les archives
existants. Aucun dossier réel ni document privé utilisé pour la qualification.

Qualification : source autorisée, lecture seule et destination fixe, sans
configuration, refus sûrs, configuration conservée au redémarrage et dans un
nouveau clone après apply, absence du montage dans Git et les archives.
Distinguer contrôles simulés et exécution réelle. Préparer une recette USER
courte. DEV et FIX Terra Medium, QA Luna si disponible ou Terra Medium distinct.
Aucun build produit, nettoyage réel, push ni intégration.

## 16. Réalisation DEV — 30 décembre 2026

- Base de réservation `72869d3e6c28d240cdd2106fdfb20fa1b360592a`, référence centrale `c82d66dce349677b6ef381243fc4e11de380f910`; branche `agent/20261230T183038742689Z`. Réalisation `2635827` (SHA complet à relever par Git). DEV `infra002_dev`; environnement Linux, sans corpus réel.
- Montage optionnel généré uniquement au démarrage, source et destination contrôlées, lecture seule et sans relabel. Changement d'un runtime actif refusé. Arrêt et apply indépendants de la configuration. Retraite historique refusée en présence d'une copie privée; aucune copie existante supprimée. Le choix reste dans l'environnement hôte et doit être fourni à chaque démarrage, y compris après renouvellement.
- `python -m unittest discover -s scripts/tests` : PASS, 19 tests synthétiques; overlay, refus et archives simulés. `python scripts/check-doc-links.py` : PASS, 1 606 liens, exception documentée existante. `python docs/migration-native/check.py` : PASS, 71 tickets, 1 119 liens. `git diff --check` : PASS. Aucun build produit.
- Podman absent de PATH : montage réel, permissions hôte, redémarrage, apply et nouveau clone réels NOT_RUN; les simulations ne constituent pas une qualification runtime. Aucun fichier privé inspecté, déplacé ou supprimé. La recette USER synthétique figure dans `docs/agent.md`.
- Proposition DEV : REVIEW. QA indépendante, USER et intégration restent à réaliser séparément sur le candidat transmis; aucune validation ni intégration déclarée ici.

### FIX 1 — 30 décembre 2026

Suite aux constats QA, le correctif `7e4d26d` persiste le choix dans `.env` hôte ignoré avec priorité à l'environnement, y compris valeur vide; cette disposition remplace la mention « dans l'environnement hôte » ci-dessus. Il refuse les points de montage bind via mountinfo, vérifie les chemins normalisés, masque le chemin dans les diagnostics Compose, ne relance pas un runtime déjà vérifié et retire le runtime jetable si le démarrage ou sa vérification échoue. En cas d'échec du retrait, l'erreur demande explicitement un arrêt manuel. Volumes conservés.

`python -m unittest discover -s scripts/tests` : PASS, 24 tests synthétiques. `python scripts/check-doc-links.py` et `python docs/migration-native/check.py` : PASS; `git diff --check` : PASS. Aucun Podman, build ou corpus réel : essais runtime et cycle réel toujours NOT_RUN. Nouvelle qualification indépendante requise sur le candidat FIX.

### FIX 2 — 30 décembre 2026

Le correctif `e6e5fb8` utilise `git ls-files -z` isolé pour détecter les chemins suivis, y compris les noms Unicode absents du disque, et refuse avant clonage une `.env` hôte suivie lorsque la configuration persistante est utilisée. La recette USER synthétique précise les commandes de démarrage, shell, refus d'écriture, statut Git, arrêt, apply et reprise.

`python -m unittest discover -s scripts/tests` : PASS, 26 tests synthétiques; contrôles documentaires et `git diff --check` : PASS. Runtime Podman réel, USER et intégration restent NOT_RUN. Qualification indépendante requise sur ce nouveau candidat.
