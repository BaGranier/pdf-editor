# INFRA-001 — Archivage sélectif des sessions et accès au corpus PDF privé

**Famille :** INFRA — outillage de développement  
**Priorité :** P0  
**Statut initial :** à réserver  
**Orchestrateur :** Terra Medium (Sol Medium si nécessaire)  
**DEV / FIX :** Terra Medium  
**QA indépendante :** Luna si le lanceur accepte le modèle demandé ; Terra Medium en repli, dans un contexte neuf  
**USER :** mainteneur

## 1. Contexte et objectif

WORKFLOW-001 introduit le développement par fonctionnalité, les relais DEV → QA → FIX → QA → USER et la politique de conservation des artefacts.

Le rapport du 28 décembre 2026 a relevé que `retire_session()` déplace intégralement le clone et son état sous `.agent/archive/`, y compris les fichiers ignorés par Git. Les volumes dédiés restent à part. Les répertoires Cargo, notamment `apps/desktop/src-tauri/target/debug/`, et les caches de dépendances peuvent représenter plusieurs gigaoctets.

Le mainteneur souhaite conserver les preuves, recettes et commits des expérimentations terminées, mais pas les artefacts régénérables. Il souhaite également donner aux agents un accès explicite aux trois PDF de qualification privés sans les versionner ni les publier.

Résultat attendu :

1. Conserver intact le fonctionnement des sessions actives, suspendues et reprenables.
2. Fournir un mécanisme réellement utilisable d'archivage final sélectif, avec inventaire préalable, vérification et récupération du travail.
3. Fournir une procédure sûre, répétable et, si compatible avec le harnais existant, intégrée au lanceur pour exposer le corpus privé en lecture seule.
4. Démontrer les propriétés avec des données factices et une QA indépendante ; ne supprimer aucune ancienne archive réelle lors de ce ticket.

La branche, les conventions et les chemins actuels du dépôt priment sur les hypothèses du présent mandat. WORKFLOW-001 est accepté par le mainteneur dans son périmètre documentaire ; vérifier l'enregistrement de son visa, de sa qualification et de son état d'intégration réel. Ne pas inventer un SHA intégré. Le contrôleur du registre doit permettre une réservation compatible avec les règles en vigueur.

## 2. Inspection préalable et réservation

Depuis la racine :

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git log -5 --oneline
```

Lire les documents applicables et inspecter les points d'entrée réellement présents :

- `AGENTS.md`, `docs/migration-native/AGENTS.md`, registre et modèle de ticket par fonctionnalité ;
- `docs/agent-workflow.md`, `docs/artifact-retention.md`, `docs/agent.md`, `docs/agent-security.md`, `docs/podman.md` ;
- `scripts/agent.py`, notamment le chemin d'appel de `retire_session()` ;
- `.template/make/agent.mk`, Makefile, tests, configuration Podman, fichiers d'ignore et espaces de stockage ;
- contrôles existants de reprise, d'application des commits, de retrait de session et de séparation des volumes.

Confirmer :

- la différence entre arrêt, reprise, application, retrait et archivage dans le code actuel ;
- les répertoires réellement déplacés et les éléments indispensables à la reprise ;
- les chemins de caches configurables, les liens symboliques, les points de montage et les risques de données privées ;
- les techniques d'archivage et de vérification déjà disponibles.

Réserver INFRA-001 dans le registre selon WORKFLOW-001, sur la branche de session et un SHA de base précis. Ne pas créer de worktree ou de conteneur de production supplémentaire. Ne pas lancer un deuxième mandat en parallèle. Si WORKFLOW-001 est encore réservé ou si une condition de reprise bloque la réservation, demander l'arbitrage du mainteneur au lieu de contourner le registre.

## 3. Périmètre fonctionnel

### A. Cycle de vie : séparer reprise et archivage définitif

Distinguer explicitement deux intentions :

| Mode | Usage | Comportement |
|---|---|---|
| Session reprenable | Interruption, reprise ultérieure ou travail non accepté | Préserver le checkout, l'état, les modifications et les caches nécessaires |
| Archive finale sélective | Expérimentation terminée et retrait explicitement demandé | Conserver le travail et les preuves récupérables, exclure les artefacts régénérables et les données privées |

Les commandes existantes d'arrêt, de reprise et d'application des commits ne doivent pas changer de comportement silencieusement. Ni un arrêt du runtime ni la fin d'une phase DEV/QA ne déclenchent un nettoyage.

Mettre en œuvre une voie d'archivage final sélective intégrée au mécanisme existant ; préférer une extension minimale de `scripts/agent.py` et de la couche Make plutôt qu'un second harnais indépendant. Définir les noms et options de commande d'après les conventions réelles du dépôt. Documenter les commandes exactes, leurs conditions et leurs effets.

L'archivage sélectif doit être le comportement normal de l'opération explicitement désignée comme *finalisation*, mais ne doit pas remplacer automatiquement l'ancien mode de reprise ou de retrait tant que ces usages ne sont pas distingués. Le mode historique de récupération doit rester disponible, avec ses risques de stockage et de confidentialité documentés.

### B. Inventaire, plan et composition de l'archive

Avant toute finalisation, produire un mode simulation non destructif (dry-run) :

- identifier la racine de session et le checkout attendus, la branche, le SHA et l'état Git ;
- déterminer si la session est active, suspendue, retirée ou dans un état incohérent ;
- inventorier les fichiers à conserver, les fichiers à exclure et les éléments non classés ;
- mesurer les tailles sur le périmètre inspecté, en précisant la méthode et les limites ;
- signaler les commits non intégrés/non récupérables, les modifications non commitées et les preuves manquantes ;
- refuser une finalisation lorsque l'inventaire laisse un doute sur des données non régénérables.

L'archivage final doit préserver au minimum :

- le SHA de base, le SHA candidat/final, la branche et l'identité de la session ;
- les sources du travail dans une forme récupérable et vérifiable ;
- tickets, rapports DEV/QA/FIX, recette USER, preuves retenues et références de tests ;
- scripts, configurations de build, lockfiles, versions/commandes nécessaires au rejeu ;
- un manifeste des inclusions, exclusions et exceptions, avec tailles et empreintes des éléments conservés lorsque pertinent.

Préférer une référence Git uniquement si son accessibilité est démontrée depuis une référence durable et strictement identifiée. Pour du travail non encore intégré, conserver un artefact Git autonome et vérifié limité aux refs nécessaires (par exemple un bundle Git si cela convient à l'architecture). Démontrer la récupération du commit dans un dépôt factice séparé. À défaut d'une récupération fiable, refuser la finalisation et conserver le clone. Ne pas archiver indistinctement `.git/config`, les hooks, credentials, refs de sessions non concernées ou le répertoire personnel.

Les modifications non commitées ou fichiers non suivis non classés doivent bloquer une finalisation destructrice ; ne pas les abandonner sous prétexte qu'ils sont absents de l'index Git.

Exclusions par défaut de l'archive finale :

| Catégorie | Exemples |
|---|---|
| Compilations | `apps/desktop/src-tauri/target/`, cible Cargo réellement identifiée, `debug/deps/`, `debug/build/`, `debug/incremental/` |
| Dépendances locales régénérables | `node_modules/`, `.venv/`, caches npm/uv/Python, builds intermédiaires |
| Temporaires et sorties de QA non retenues | Partie non nécessaire de `.cache/`, `data/output/`, captures intermédiaires |
| Données privées | `data/input/qa-private/`, fichiers PDF originaux de recette, secrets et configuration utilisateur |
| Environnement extérieur au checkout | Volumes Podman, répertoires globaux et montages non explicitement autorisés |

Ne pas appliquer des exclusions globales par nom si elles pourraient retirer des sources suivies ou des fixtures légitimes. Vérifier les chemins exacts, l'état Git et les frontières de la session. Si un chemin catégorisé comme cache ou privé est suivi, ne pas l'ignorer silencieusement et ne pas le supprimer ; signaler le conflit. Les règles Git d'ignore ne sont pas un filtre d'archive suffisant.

Les preuves importantes encore sous des chemins ignorés doivent être explicitement sélectionnées, contrôlées et promues vers un emplacement de preuve autorisé avant finalisation. L'utilisateur garde le détail de ses données privées en dehors de Git et des archives normales ; ne pas publier noms, chemins hôte, contenu ou empreintes de ces documents dans les rapports versionnés. Une archive locale n'est pas automatiquement partageable.

### C. Publication et suppression de l'ancien checkout

Mettre en œuvre les garanties suivantes :

1. Créer l'archive sélective dans un emplacement de préparation borné, sans écraser une archive existante.
2. Vérifier la lisibilité et la composition exacte (manifeste, signatures/empreintes pertinentes, récupération Git et preuve essentielle).
3. Publier l'archive validée sans laisser une archive partielle portant le statut final.
4. Conserver l'état de la session et ses données sources si une étape échoue.
5. Pour une opération de finalisation explicitement autorisée par le mainteneur et sur une session arrêtée : permettre la libération du clone et des caches **exclus** uniquement après réussite des vérifications et confirmation des chemins. La finalisation doit être idempotente ou refuser une répétition ambiguë.
6. Si le harnais ne permet pas de rendre cette suppression sûre, conserver le clone et fournir une procédure explicite de nettoyage en deux temps ; signaler la partie non livrée.

Aucun nettoyage destructif de session réelle, d'archive existante, de volume partagé ou de cache global n'est autorisé par le présent mandat. Tester la libération d'espace uniquement sur des workspaces factices isolés. Ne pas employer `git clean -fdx`, un reset destructif ou un effacement récursif dont la racine n'a pas été vérifiée.

Ne suivre aucun lien symbolique vers un chemin hors du workspace ; ne jamais parcourir ou supprimer les montages privés ou partagés. Traiter les chemins inattendus, liens, changements concurrents, destination déjà existante et chemins de sortie non bornés comme des cas d'échec sûrs. Préserver les données en cas d'interruption ou d'espace disque insuffisant.

### D. Accès au corpus PDF privé

Prévoir un dossier logique stable dans le checkout :

```text
data/input/qa-private/
    C01.pdf
    C02.pdf
    C03.pdf
```

Les originaux sont fournis plus tard par le mainteneur, depuis un dossier hôte dédié. Aucun des trois PDF réels ne doit être nécessaire à la réalisation ou aux tests d'INFRA-001.

Le corpus doit être :

- disponible uniquement lorsque le mainteneur l'a explicitement configuré ou copié ;
- absent du Git suivi, du dépôt distant et des archives finales ;
- accessible au seul emplacement prévu dans la sandbox ;
- protégé en lecture seule lorsqu'un montage Podman est utilisé ;
- distinct des fixtures synthétiques publiables et des sorties de test.

Privilégier un montage explicitement autorisé en lecture seule du dossier hôte dédié vers l'emplacement fixe `/workspace/data/input/qa-private/`, **uniquement** s'il est compatible avec les frontières de sécurité et le modèle rootless constatés. Aucun montage élargi de la racine, de HOME ou d'un dossier arbitraire déjà sensible. Ne pas modifier le harnais global ni les permissions pour contourner son isolation.

Si cette intégration est trop importante pour le ticket ou non réalisable dans l'environnement : proposer une commande ou une procédure contrôlée de copie locale dans le dossier ignoré, avec contrôle d'intégrité et absence de modification des originaux. Dans ce cas préciser que la copie elle-même n'est pas nécessairement en lecture seule ; les tests doivent écrire leurs résultats ailleurs. Ne pas présenter un montage non exécuté comme validé.

Fournir une règle d'ignore Git adaptée (vérifier les exclusions existantes ; ajouter la protection précise si nécessaire), la confirmation que les fichiers ne sont pas suivis, et la protection correspondante dans le filtre d'archivage. Un fichier déjà suivi ne devient pas privé par ajout au gitignore. En cas de conflit, alerter ; ne pas réécrire Git, déplacer ni détruire les fichiers réels.

Documenter :

- le dossier hôte à créer, sans imposer de chemin personnel dans Git ;
- la commande exacte de démarrage/montage ou de transfert compatible avec le harnais ;
- comment vérifier que les fichiers sont présents, ignorés et non suivis ;
- la gestion de l'absence du corpus pour les autres tickets ;
- la procédure de reprise de session, sans élargir les accès ni introduire de copie confidentielle dans une archive.

Le choix, la reproduction synthétique, la lecture du contenu réel et les oracles PDF relèvent de QA-CORPUS-001, pas de ce ticket.

## 4. Missions des agents et budget

Appliquer le guide de relais et le template du dépôt :

- ORCHESTRATEUR réserve et remet le mandat au DEV avec les chemins autorisés.
- DEV (Terra Medium) implémente les chemins de commande et les tests ciblés. Il vérifie d'abord les tests existants pertinents de l'outillage agent, puis les nouveaux cas.
- QA distincte reçoit le ticket immuable, le SHA candidat et la procédure de qualification, avec un contexte neuf. Elle peut ajouter des tests indépendants autorisés mais ne modifie pas le code de production.
- Utiliser Luna si la sélection explicite du modèle est acceptée ; le modèle demandé peut être `gpt-6-luna` si l'identifiant est confirmé pour ce lanceur. Consigner séparément modèle demandé, modèle accepté et modèle effectivement attesté ; ne pas affirmer l'identité effective si le lanceur ne la révèle pas. En cas d'échec ou d'indisponibilité, utiliser un relecteur Terra Medium distinct et documenter le repli.
- FIX (Terra Medium) corrige les anomalies établies ; QA rejoue le candidat modifié et les non-régressions.
- Deux cycles FIX → QA au maximum avant arbitrage. Pas d'escalade automatique vers Astra.
- Ne pas réinitialiser Podman, ne pas lancer `make agent-stop` / `make agent-apply` entre les phases. Au terme du ticket, le mainteneur contrôle l'intégration selon le workflow existant.

Les contrôles mécaniques doivent être automatisés autant que possible et les logs conservés sur disque. Ne pas lancer de campagnes Rust/Vitest/Playwright ou de build produit ; elles sont hors périmètre.

## 5. Qualification indépendante et critères d'acceptation

Créer des workspaces factices légers et des fichiers marqueurs. Utiliser les véritables points d'entrée/l'API d'archivage sur ces workspaces, pas uniquement des tests d'un helper de filtrage. Ne pas créer artificiellement plusieurs Go de données. Le test doit démontrer le gain mesurable sur le jeu synthétique seulement.

| ID | Cas à exécuter | Attendu |
|---|---|---|
| I01 | Simulation d'une session active ou interrompue | Inventaire sans mutation ; caches, Git et état inchangés |
| I02 | Session factice finalisée : sources, ticket, rapport, preuve, caches, artefacts Rust, dépendances | Archive vérifiée contenant les éléments nécessaires et excluant les caches ; rapport de taille exact |
| I03 | Récupération d'un commit candidat non intégré depuis l'archive ou refus sûr si non supporté | Identité du SHA et contenu vérifiables ; aucune perte du travail |
| I04 | Modifications non commitées, un fichier non classé, preuve manquante ou chemin exclu suivi | Refus explicite ou préservation conforme ; aucune perte silencieuse |
| I05 | Échec simulé de création/vérification, destination existante, interruption | Absence de publication finale trompeuse ; conservation de la source ; nouvelle tentative sûre |
| I06 | Symlink vers un fichier externe, montage simulé, chemin hors racine | Aucun accès ou effacement hors périmètre, refus sûr |
| I07 | Arrêt/reprise/apply du harnais existant, sur tests/mocks appropriés | Pas de changement silencieux du fonctionnement reprenable ; pas de finalisation implicite |
| I08 | Faux PDF privé, source et destination factices ; ignore Git et inventaire archive | Disponible dans le chemin prévu, non suivi, exclu de l'archive et des rapports ; original inchangé |
| I09 | Corpus absent ou chemin source non autorisé | Comportement explicite et sûr ; aucun accès additionnel |
| I10 | Montage réel Podman en lecture seule, si disponible sur la machine | Lecture possible, écritures refusées sur l'original, sorties ailleurs ; aucun montage large. Si indisponible : NOT_RUN et recette USER explicite |
| I11 | Rejeu du contrôleur documentaire et des tests de registre | Cohérence des mandats directs, une seule réservation, liens valides hors exception déjà approuvée |

Ajouter des tests négatifs indépendants adaptés à l'implémentation et des tests de non-régression des commandes Make/Python concernées. Les vérifications simulées ne sont pas une preuve d'exécution de Podman réel.

- [ ] Le nouveau chemin d'archivage final existe et est utilisable avec des commandes documentées.
- [ ] Le mode simulation est non destructif et l'archive finale conserve des preuves et des sources récupérables.
- [ ] Une finalisation ne confond jamais un arrêt ou une reprise avec une autorisation de nettoyage.
- [ ] Les artefacts Cargo et caches exclus ne figurent pas dans l'archive testée.
- [ ] Les données privées restent hors Git et hors archive finale ; aucune donnée réelle n'a été lue ni copiée.
- [ ] Aucun artefact réel, archive historique, volume global ni environnement actif n'a été nettoyé.
- [ ] Les chemins de reprise et l'application des commits restent compatibles avec l'existant.
- [ ] Les contrôles documentaires et Git pertinents sont exécutés et les verdicts sont rattachés au SHA exact.

## 6. Recette mainteneur (5–10 minutes hors préparation)

La recette doit être fournie avec les commandes réellement livrées :

1. Sur une session factice dédiée, exécuter le dry-run. Vérifier la liste de conservation/exclusion et le gain estimé.
2. Produire une archive sélective factice, sans toucher aux anciennes archives. Vérifier le manifeste, un rapport conservé, l'absence d'un marqueur sous target/debug et la récupération Git.
3. Vérifier que le mode de reprise ordinaire conserve ses caches.
4. Créer un dossier hôte contenant seulement un PDF factice non confidentiel. Vérifier le chemin privé dans une sandbox de test, son caractère ignoré/non suivi et, en cas de montage, la lecture seule. Si le test Podman ne peut pas être exécuté, l'indiquer.
5. Confirmer l'acceptation ou les réserves. Ne jamais renseigner le verdict du mainteneur à sa place.

La recette ne demande aucun build de PDF Editor et aucun nettoyage des archives historiques. La mise à disposition effective de C01/C02/C03 sera faite après validation de ce mécanisme.

## 7. Hors périmètre

- Nettoyage rétroactif des archives existantes, compaction WSL ou suppression de volumes Podman.
- Nettoyage du target Cargo du projet réel ou modification de ses profils de build.
- Changement du moteur PDF, IPC, frontend, packaging ou dépendances majeures.
- Génération effective du corpus synthétique, OCR, détection de texte ou tests de mutation PDF.
- Archivage ou publication des documents réels, secrets, historiques complets de conversations ou configurations personnelles.
- Modification de MIG-001, des ADR ou des statuts fonctionnels de MIG-MVP-004.
- Orchestrateur logiciel alternatif à Codex.

## 8. Rapport et Git

Inscrire le ticket et ses tentatives selon le registre et les conventions WORKFLOW-001. Rapport attendu :

- branche, SHA de base, candidat et SHA qualifié ;
- commandes et chemins exacts livrés, modèle d'archivage et de reprise, limites ;
- mesures sur fixture (octets conservés/exclus), preuves et récupération vérifiée ;
- état du corpus privé et de la protection Git/archives ;
- écarts de l'environnement et contrôles NOT_RUN ;
- verdicts DEV/QA/USER/intégration, modèle demandé/effectif si exposé et correctifs ;
- recette mainteneur et prochaine action vers QA-CORPUS-001.

Exécuter les vérifications ciblées effectivement disponibles, notamment le contrôleur du registre, le contrôle des liens et `git diff --check`. Conserver les exceptions déjà autorisées sans créer de contournements.

Créer des commits locaux propres, distincts selon les conventions du dépôt. Aucun push, aucune intégration non autorisée, aucun changement de branche et aucune validation humaine fictive. Le mainteneur décide de la clôture conformément à la convention de visa en vigueur.

## §16 Remise DEV — 29 décembre 2026

Branche `agent/20261229T180220914497Z`, référence centrale locale
`34f9dcdc89504365195beaecaa564c13a333a7bc`, réservation/base
`b862b826762c65c7ef72420ba51ea6940ad412b8`, candidat testé
`32087434d2b637b6ec05cab2c83138ea120c9a56`. Réalisation dans les commits
`00d1f956eb94039d7b8c400170599fc6ebd2f83b`,
`58691f1412e7034691a330600c2e6a99923a1312` et
`32087434d2b637b6ec05cab2c83138ea120c9a56`. Exécutant `dev` ; Terra Medium
était demandé, identité effective du modèle et effort non exposés.

La [procédure livrée](../../agent.md#selective-final-export) décrit les commandes,
la récupération, les exclusions et la copie privée contrôlée. La finalisation
vérifie un bundle Git et conserve systématiquement clone et caches. Elle exige
la revue explicite des preuves ignorées et refuse les cas ambigus. Une commande
sûre de libération d'espace n'est pas livrée ; elle requiert une décision et une
procédure distinctes après inventaire et vérification. La copie du corpus ne
constitue pas un montage en lecture seule. Les chemins Git ne prouvent pas
l'absence de secrets dans des fichiers suivis ; le contenu et l'usage de l'archive
restent à contrôler avant partage. Linux et `statx` avec identifiant de montage
sont requis. Les tailles privées et Git ne sont pas mesurées.

Sur le candidat, les contrôles DEV ont donné : 11 tests synthétiques agent et
9 tests de registre réussis ; `python docs/migration-native/check.py`,
`python scripts/check-doc-links.py` et `git diff --check` : code 0. Le contrôle
liens conserve l'exception WORKFLOW-001 documentée. La fixture de registre
synthétique omettait initialement INFRA-001 ; sa correction rétablit les tests.
Les logs locaux filtrés sont sous `.cache/infra-001-hAasGaEI/` (`*-candidate.log`).
Sur la fixture seule : 95 octets suivis, 12 288 octets exclus, ZIP de 1 348 octets ;
le SHA d'un commit non intégré a été récupéré dans un dépôt factice séparé. Les
commandes de cycle de vie ont été vérifiées par mocks, sans arrêt ou application
réelle. Aucune donnée privée réelle, archive réelle ou volume n'a été touché.
Montage Podman réel : NOT_RUN. Aucun build produit exécuté.

```yaml
base_sha: b862b826762c65c7ef72420ba51ea6940ad412b8
candidate_sha: 32087434d2b637b6ec05cab2c83138ea120c9a56
qa_tested_sha: null
user_tested_sha: null
phase: DEV_REMISE
dev: IMPLEMENTED_WITH_LIMITS
qa: NOT_RUN
user: NOT_RUN
integration: PENDING
integrated_sha: null
next_action: qualification indépendante puis recette USER
```

La recette et la procédure de copie utilisent les commandes livrées dans
[agent.md](../../agent.md#selective-final-export), avec des documents factices.
Aucun visa USER ni intégration n'est déduit de cette remise. QA-CORPUS-001 reste
ultérieur à la décision du mainteneur.

## §17 Qualification indépendante — 29 décembre 2026

Relecteur indépendant `qa` ; Luna demandée mais non proposée par le lanceur,
repli Terra Medium demandé ; identité effective et effort non attestés par le
lanceur. Candidat produit `32087434d2b637b6ec05cab2c83138ea120c9a56`, HEAD
reçu `2379307f756511fc217f7aed19edfa12a64f7082` (remise documentaire). Aucun
code produit modifié. Les essais utilisent exclusivement des données et dépôts
factices ; aucune session réelle, archive réelle, donnée privée réelle ou volume
n'a été nettoyé ou inspecté.

| Critère | Verdict | Preuve et portée |
|---|---|---|
| I01 | PASS | Simulation active via API, inventaire et état Git conservés ; fichiers de cache conservés. |
| I02 | PASS | Export réel d'une fixture indépendante avec sources, ticket, rapport, preuve, script, lockfile, dépendance et artefact Rust ; récupération et exclusions vérifiées. 226 octets suivis, 10 240 de cache, 4 096 de build, ZIP de 2 085 octets. Git et privé non mesurés. |
| I03 | PASS | Commit candidat factice non intégré récupéré depuis le bundle dans un dépôt nu distinct, SHA et contenu vérifiés. |
| I04 | PASS | Modification suivie, fichier ignoré non classé, preuve manquante, chemin privé suivi ou présent dans l'historique : refus et conservation. |
| I05 | PASS | Échec de vérification ZIP et interruption simulée à la publication, absence de destination finale puis nouvelle tentative réussie ; répétition et destination existante refusées. |
| I06 | PASS | Lien vers marqueur externe factice, montage simulé et chemins de preuve absolu ou sortant refusés ; marqueur intact. Pas de montage réel. |
| I07 | PASS (simulé) | Dispatch start, stop et apply vérifié par mocks ; aucune finalisation implicite. Aucun cycle réel Podman exécuté. |
| I08 | PASS | Copie documentée de trois faux PDF, comparaison aux sources, exclusion de l'archive et contrôle Git dans fixture. |
| I09 | PARTIAL | Source absente ou lien symbolique refusés. La procédure exige un dossier dédié choisi par l'opérateur, mais aucun contrôle automatique ne démontre le refus d'un autre dossier existant non autorisé. |
| I10 | NOT_RUN | Montage Podman en lecture seule non implémenté ni testé ; recette USER nécessaire si cette voie est retenue ultérieurement. La copie livrée n'est pas en lecture seule. |
| I11 | PASS | Contrôleur documentaire, tests de registre et liens réussis, avec exception WORKFLOW-001 préexistante documentée. |

Commandes relancées depuis `/workspace` :

```bash
python -m unittest -v scripts.tests.test_agent_final
PYTHONPATH=docs/migration-native python -m unittest -v test_session
python docs/migration-native/check.py
python scripts/check-doc-links.py
git diff --check b862b826..HEAD
```

Résultats : respectivement 11 tests et 9 tests réussis, contrôleurs et diff
code 0 ; 1 575 liens internes, aucune rupture et une exception documentée. Deux
premières invocations des tests de registre ont échoué par import manquant puis
répertoire courant incorrect ; la commande ci-dessus a été relancée avec succès.
Les essais négatifs et la fixture représentative supplémentaires ont appelé
`final_archive` sur un dépôt temporaire synthétique isolé et vérifié la
récupération Git séparée. Les suppressions associées se limitent à ces fixtures.

**Verdict QA : PARTIAL**, I09 restant incomplet et I10 NOT_RUN ; aucune anomalie
produit supplémentaire établie. La finalisation conserve systématiquement le
clone et les caches ; aucune procédure de libération sûre n'est livrée. Une
archive locale peut contenir des données sensibles suivies sous un nom banal et
ne doit pas être présumée partageable. La qualification ne vaut ni visa USER ni
intégration.

### Recette mainteneur sur session factice dédiée

1. Préparer une session factice avec un rapport suivi, des marqueurs de cache et
   un commit candidat ; depuis le checkout hôte, remplacer le chemin d'exemple
   par ce rapport et exécuter :

   ```bash
   AGENT_FINAL_EVIDENCE=docs/example-report.md make agent-finalize-dry-run
   ```

   Vérifier identité, SHA, classement et tailles ; confirmer que la session et
   ses marqueurs sont inchangés. Promouvoir toute preuve ignorée nécessaire.
2. Après arrêt explicite de la session factice et revue des preuves :

   ```bash
   AGENT_FINAL_EVIDENCE=docs/example-report.md AGENT_FINAL_EVIDENCE_REVIEWED=1 make agent-finalize
   ```

   Inspecter le manifeste de l'archive produite, vérifier l'absence des marqueurs
   de cache et récupérer `session.bundle` dans un dépôt distinct selon
   [la procédure livrée](../../agent.md#selective-final-export). Vérifier SHA,
   rapport et sources. Le clone reste en place.
3. Vérifier la reprise ordinaire de la session factice et la présence de ses
   caches sans invoquer de finalisation implicite. Pour le corpus, utiliser
   uniquement trois faux PDF dans un dossier dédié et suivre la commande exacte
   de [copie contrôlée](../../agent.md#private-pdf-corpus-by-controlled-local-copy),
   puis vérifier ignore, absence de suivi, copies et originaux. Les sorties de
   test vont ailleurs. Ne pas utiliser de vrais documents pour cette recette.
4. Si un montage Podman en lecture seule est retenu ultérieurement, le qualifier
   séparément sur une source factice dédiée : lecture permise, écriture refusée,
   sorties ailleurs, sans montage élargi. Ce test n'est pas couvert ici.

```yaml
qa_tested_sha: 32087434d2b637b6ec05cab2c83138ea120c9a56
qa: PARTIAL
user: NOT_RUN
user_tested_sha: null
integration: PENDING
integrated_sha: null
next_action: arbitrage I09 et recette USER ; I10 reste NOT_RUN
```

## §16 FIX 1 — 29 décembre 2026

La QA indépendante a relevé I09 PARTIAL : une source existante arbitraire
pouvait être désignée sans contrôle d'autorisation du dossier. La procédure
exige désormais un marqueur local explicite créé par le mainteneur dans son
répertoire dédié, de contenu exact, ainsi que l'absence de toute autre entrée
que ce marqueur et les trois fichiers attendus. Elle refuse aussi la racine,
le dossier HOME et un lien symbolique en source, avant de créer le répertoire
cible ou de copier. Ce marqueur exprime l'autorisation de l'opérateur ; il ne
prouve ni la provenance ni le contenu des documents et ne constitue pas un
mécanisme de contrôle d'accès contre un acteur ayant déjà accès à l'hôte.

Base FIX : `99ccdb8129e3023fee01db2b2896a0b400ce7448`. Correction et candidat
à requalifier : `5f653c03fc379aa7c9669741d0c5d720a90c0149`. Exécutant `dev` ;
modèle et effort effectivement attestés non exposés. Aucun document réel ni
archive, session ou volume réel n'a été lu, copié ou nettoyé.

Sur ce candidat, `python -m unittest discover -s scripts/tests -p 'test_agent_final.py'` : **12 tests réussis**, incluant refus de source existante
sans marqueur, marqueur incorrect et dossier contenant une entrée supplémentaire,
avec vérification de l'absence de copie, ainsi que copie positive factice ;
`python -m unittest discover -s docs/migration-native -p test_session.py` :
**9 tests réussis** ; `python docs/migration-native/check.py` et
`python scripts/check-doc-links.py` : **code 0**, exception WORKFLOW-001
préexistante conservée. Logs filtrés `.cache/infra-001-hAasGaEI/*-fix1.log`.
La copie reste locale et non montée en lecture seule ; I10 reste NOT_RUN.
La QA doit rejouer le candidat, les refus et les non-régressions ; aucun visa
USER ou résultat de requalification n'est supposé.

```yaml
base_sha: 99ccdb8129e3023fee01db2b2896a0b400ce7448
candidate_sha: 5f653c03fc379aa7c9669741d0c5d720a90c0149
qa_tested_sha: null
user_tested_sha: null
phase: FIX_REMISE
fix: IMPLEMENTED
qa: NOT_RUN
user: NOT_RUN
integration: PENDING
integrated_sha: null
next_action: requalification indépendante du candidat FIX 1
```

### §17 — Requalification indépendante FIX 1 — 29 décembre 2026

Candidat corrigé `5f653c03fc379aa7c9669741d0c5d720a90c0149`, HEAD de remise
`383d74e75befde69aea0a4669b72f44e65055ce2`. Relecteur indépendant `qa` ;
identité effective du modèle et effort non exposés. Aucun code produit modifié.

I09 est désormais **PASS pour la procédure de copie livrée** : une source
absente, liée, sans marqueur valide ou comportant un fichier supplémentaire est
refusée avant copie. Le mainteneur autorise explicitement le dossier dédié en
créant le marqueur local ; celui-ci ne prouve pas la provenance des documents et
ne constitue pas un contrôle d'identité. Un essai indépendant a exécuté les deux
blocs exacts documentés sur trois faux PDF : refus sans marqueur, création du
marqueur, copie réussie, originaux inchangés et refus d'une répétition du
marquage ou de la copie. Aucune source réelle n'a été consultée.

Régressions : I08 et les tests d'archive, de reprise simulée et d'échec passent
sur fixtures ; les autres conclusions précédentes restent inchangées. I07 demeure
simulé et I10 demeure **NOT_RUN** : aucun montage Podman réel n'a été qualifié.
Aucun nettoyage réel n'a été réalisé. Les tailles privées et Git ne sont pas
mesurées ; le clone et les caches sont toujours conservés.

```bash
python -m unittest -v scripts.tests.test_agent_final
PYTHONPATH=docs/migration-native python -m unittest -v test_session
python docs/migration-native/check.py
python scripts/check-doc-links.py
git diff --check b862b826..HEAD
```

Résultats : 12 tests agent et 9 tests registre réussis ; contrôles documentaires
et diff code 0 ; 1 577 liens internes, aucune rupture, exception WORKFLOW-001
préexistante. Les essais utilisent exclusivement des fichiers factices.

**Verdict QA : PASS avec I10 NOT_RUN**, limité à la voie de copie livrée et aux
essais indiqués ; ce verdict ne transforme pas I10 en PASS et ne constitue ni
visa USER ni intégration. Pour la recette mainteneur précédente, remplacer
l'étape de copie par les deux blocs successifs de [la procédure mise à jour](../../agent.md#private-pdf-corpus-by-controlled-local-copy) :
créer d'abord le marqueur dans un dossier dédié contenant trois faux PDF, puis
exécuter la copie depuis le checkout hôte. Vérifier également le refus d'un
dossier sans marqueur et l'intégrité des originaux. La qualification d'un
éventuel montage en lecture seule reste distincte.

```yaml
qa_tested_sha: 5f653c03fc379aa7c9669741d0c5d720a90c0149
qa: PASS_WITH_NOT_RUN
user: NOT_RUN
user_tested_sha: null
integration: PENDING
integrated_sha: null
next_action: recette USER et décision du mainteneur
```

### 29 décembre 2026 — reprise limitée à la libération d'espace

Le mainteneur demande une procédure sûre en deux temps et confirme la reprise
sur `agent/20261229T184544577775Z`, base `f9b69bb412299fdbe2278f54e6342e8dc0a5d1ed` ;
transfert de réservation `28ee417`. La réalisation documentaire et le témoin
synthétique sont au candidat `e1fdc30b96b91d950fd8f1b0afd57c4d42582fc2`.
La procédure concerne uniquement des fichiers régénérables individuellement
revus ; elle ne supprime ni clone ni répertoire et exige l'accès exclusif et une
autorisation distincte pour chaque fichier. Elle conserve l'archive et l'état.
Le montage Podman en lecture seule reste hors périmètre de cette reprise.

DEV Codex : `python -m unittest -q scripts.tests.test_agent_final` : 13 OK,
dont archive, récupération et suppression interactive d'un marqueur factice ;
`PYTHONPATH=docs/migration-native python -m unittest -q test_session` : 9 OK ;
`python docs/migration-native/check.py`, `python scripts/check-doc-links.py` et
`git diff --check` : code 0 ; exception de lien MuPDF déjà documentée. La
première exécution du nouveau test a échoué car le bundle n'indique pas HEAD au
clone ; la procédure demande désormais explicitement la branche du manifeste et
le test a été relancé avec succès. Aucun fichier réel de session ni archive
historique n'a été supprimé. La procédure manuelle dépend de l'exclusivité et de
la revue humaine ; elle ne constitue pas un outil de suppression automatique.
QA indépendante et recette USER à consigner séparément.

#### QA et correction de la reprise

QA indépendante Terra Medium (Luna non proposé par le lanceur) : **FAIL** sur
`e1fdc30b96b91d950fd8f1b0afd57c4d42582fc2` : la procédure exigeait une nouvelle
publication alors qu'une archive du même HEAD existe déjà ; contradiction avec
la section précédente. Corrections `77a7fd7` et `5119f84` : clarification de la
libération manuelle et vérification fraîche de l'archive existante sans la
modifier. La comparaison d'inventaire inclut une revue séparée des éléments
exclus, absents du manifeste.

Requalification indépendante : **PASS sur le périmètre de cette reprise**, SHA
`5119f84d98771f0b0479ba151371c86b614e5342`. Sur une session factice déjà
archivée, QA a exécuté le bloc documentaire, contrôlé l'intégrité, le bundle, la
récupération Git, les empreintes des preuves et les champs communs du manifeste
et de l'inventaire ; archive inchangée. `python -m unittest -v
scripts.tests.test_agent_final` : 13 OK ; `git diff --check 28ee417..HEAD` :
code 0. Contrôles de sélection et comparaisons manuels ; les essais automatisés
ne couvrent pas tous les refus de nettoyage. Aucun nettoyage de session réelle ni
montage Podman n'a été exécuté. Ce PASS ne constitue pas un visa USER ni une
intégration et ne modifie pas les limites antérieures hors périmètre.

Recette mainteneur : sur une session factice arrêtée, suivre les cinq étapes de
[libération manuelle](../../agent.md#reclaiming-a-reviewed-rebuildable-file-after-selective-export),
y compris l'essai avec archive déjà publiée, comparer l'archive et le dépôt
récupéré, puis autoriser et supprimer un seul marqueur régénérable. Confirmer
que la preuve, le clone, l'état et l'archive restent présents. Tester les refus
sur chemins ambigus sans supprimer ces chemins. USER : NOT_RUN ; intégration :
PENDING. Toute intervention sur une session réelle requiert une autorisation
séparée pour chaque fichier.
