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

## 17. Qualification indépendante et recette

QA distincte `infra002_qa`, Terra Medium sélectionné en repli.
Luna (`gpt-6-luna`) n'était pas proposé par le lanceur. Aucun corpus réel
n'a été utilisé.

| Candidat | Verdict | Résultat |
|---|---|---|
| `26358272e8fce183af3b57fbc2b62d899939904c` | FAIL | 19 tests. Le réglage n'était pas relu depuis le fichier local et un échec d'inspection après up laissait le runtime actif. |
| `e301517f6b3f7871430f26fdf00c4a2cbcb5bd73` | FAIL | 24 tests. Relecture de .env et retrait du runtime confirmés en simulation. Un chemin Unicode suivi et absent sur disque échappait au contrôle à cause du format de sortie Git. |
| `156cb77a79cc1d9eab491e103107cad923d54c98` | FAIL | 26 tests. Le refus du chemin Unicode passe sur Git réel avec un dépôt factice. La garde de .env suivi est contournée si QA_PRIVATE_SOURCE existe dans l'environnement, y compris si sa valeur est vide. |

Dernière reproduction indépendante : avec un état Git simulant un `.env`
suivi, `start()` refuse sans variable et atteint `check()` avec
`QA_PRIVATE_SOURCE` vide, sans interroger Git. Le clone suivant peut alors
reproduire un fichier de configuration déjà indexé. Aucune donnée réelle n'a
été lue ou clonée pour reproduire ce problème.

Commandes QA : `python -m unittest discover -s scripts/tests` (26 OK),
`python docs/migration-native/check.py` et `python scripts/check-doc-links.py`
(PASS, exception historique documentée), `git diff --check` (PASS).
Les tests couvrent les arguments de montage et l'inspection en simulation, les
refus de sources et destinations, l'absence de configuration et la protection
de la retraite. Podman et podman-compose indisponibles : lecture seule effective,
redémarrage, renouvellement après apply et export dans ce cycle restent NOT_RUN.

La [recette USER factice](../../agent.md#optional-private-pdf-corpus-mount) couvre
lecture, refus d'écriture, ignore Git, arrêt, reprise, apply et désactivation.
USER NOT_RUN, intégration PENDING. Après deux cycles FIX–QA, réservation
rendue, ticket BLOCKED. Arbitrage attendu pour corriger et requalifier le
refus d'un .env suivi sur tous les modes de démarrage. Aucun changement de
l'acceptation ou des preuves historiques d'INFRA-001.

### Troisième cycle autorisé — 30 décembre 2026

Le mainteneur autorise exceptionnellement la correction limitée à la garde
`.env` suivie avant clonage. Base centrale `dfb3ae169aaf1a8d25e51ba77f0129668c864023`,
réservation `5fdd800`, branche `agent/20261230T185548302928Z`. Candidat
`c18ae3c8da6544c56047d1caf77f701c1ee10e19` : la garde Git est inconditionnelle,
avant `check()` et `prepare()`, indépendamment de `QA_PRIVATE_SOURCE`.

QA indépendante Terra Medium : **PASS sur le correctif limité**. Dans un dépôt
factice, `.env` suivi, présent ou absent du disque, est refusé avec variable
absente, vide ou non vide ; `check` et `prepare` ne sont pas appelés et aucun
clone n'est créé. `.env` ignoré non suivi et configuration absente atteignent
`prepare` simulé. `python -m unittest discover -s scripts/tests` : 27 OK ;
`python docs/migration-native/check.py`, `python scripts/check-doc-links.py` et
`git diff --check` : PASS. Le premier essai du nouveau test a échoué car le
mock interceptait aussi la lecture Git ; corrigé puis rejoué avec Git réel sur
le dépôt factice. Aucun `.env` réel modifié ni fichier suivi réel supprimé.
Podman et podman-compose absents : montage et cycle réels NOT_RUN. USER NOT_RUN,
intégration PENDING ; ce PASS ne qualifie pas les essais runtime non exécutés.
