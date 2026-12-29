# Protocole d’exécution du programme

Ce fichier s’applique au dossier migration. **Pour toute mission du programme, lire explicitement ce fichier même avant de toucher un chemin extérieur au dossier.** Respecter aussi [AGENTS racine](../../AGENTS.md) et les consignes applicables à chaque chemin. Travailler dans /workspace, sans fichiers personnels, privilèges supplémentaires, socket Docker, secrets versionnés, environnement d’authentification ni dépendance majeure sans accord. Ce programme ne constitue pas un ticket Windows Preview MVP. Si une mission est également mandatée comme MVP, respecter le journal de 3 à 6 lignes de [MVP_STATUS](../product/MVP_STATUS.md).

## Ordre et autorité

Lire [README](README.md), [décision du mainteneur](PLAN_APPROVAL.md), [revue](ARCH-002_INDEPENDENT_REVIEW.md), [remédiation](ARCH-003_PLAN_REMEDIATION.md), [guide de démarrage](FIRST_WAVE.md), [mission](ARCH-001_MISSION.md), [audit](AUDIT_CURRENT_STACK.md), [architecture](TARGET_ARCHITECTURE.md), ADR applicables, [licences](LICENSE_REVIEW.md), [risques](RISK_REGISTER.md), [parité](FEATURE_PARITY.md), [QA](TEST_STRATEGY.md), [mesures](BENCHMARKS.md), [plan](MIGRATION_PLAN.md), [graphe](DEPENDENCIES.md), [registre](TICKET_REGISTRY.md), ticket et journaux des prérequis. Relire le code sur la base de travail. Aucune conversation antérieure requise.

| Statut du registre | Autorité et condition |
|---|---|
| BACKLOG | aucune exécution autorisée, prérequis ou visa en attente |
| READY | coordinateur après validation explicite du plan, preuves applicables disponibles et prérequis DONE intégrés |
| IN_PROGRESS | une seule réservation en cours, branche de session confirmée par le coordinateur |
| REVIEW | réalisation et rapport soumis, aucune déclaration de validation par l’auteur |
| VALIDATED | relecteur indépendant satisfait, intégration encore requise |
| DONE | intégrateur seul, après application autorisée, contrôles et mise à jour des références |
| BLOCKED | tests manquants, conflit, inconnue ou décision. Décrire la levée, retour READY par le coordinateur après vérification |

Le registre est seul officiel. Le statut initial dans le ticket est immuable. Les journaux portent des propositions datées. L’accord global du mainteneur est enregistré pour le plan à `be3a13f56ba0c72282a040cc21c2118e9974bf20`. Codex est mandaté comme coordinateur et intégrateur du programme. Il tient seul le registre, vérifie les autorisations propres à chaque phase et ne se substitue ni au mainteneur ni au relecteur indépendant. Les types, priorités et tailles du [modèle](TICKET_TEMPLATE.md) correspondent au registre. XS/S/M/L/XL = estimations relatives, scinder tout XL avant réservation si deux résultats peuvent être validés séparément. P0 bloque le programme ou l’intégrité, P1 préserve une fonction attendue, P2 amélioration secondaire, sans dispense de parité.

## Mandats documentaires et par fonctionnalité

Pour les mandats transversaux directs inscrits au registre, compléter la lecture
par l’[index des fonctionnalités](../features/README.md), le
[modèle ciblé](FEATURE_TICKET_TEMPLATE.md), le [protocole de relais](../agent-workflow.md)
et la [politique de conservation](../artifact-retention.md). Le mainteneur
autorise chaque mandat. Le coordinateur applique la même réservation unique et
consigne séparément le SHA de référence central, le commit de réservation et le
HEAD exact à recevoir dans la session si la réservation est enregistrée sur
cette branche. Les règles historiques de la première vague restent applicables
aux tickets MIG-NNN qui en relèvent. Un mandat direct peut être hors du graphe
historique. Les portes, dépendances et preuves du programme restent applicables
dès qu’il affecte le périmètre correspondant.

Le registre conserve ses états. Le rapport du ticket garde séparément le
résultat DEV, la QA indépendante, le visa USER et l’intégration. Garder les
caches actifs et le même checkout d’une phase à l’autre. Avant reprise,
vérifier le journal, le SHA candidat et la disponibilité des preuves. La
qualification du candidat et l’autorisation d’application restent distinctes.

## Clôture sur autorisation de passage

Quand le mainteneur autorise explicitement le passage à un nouveau ticket
fonctionnel, le coordinateur consigne l’acceptation implicite du ticket
précédent dans le périmètre livré. Consigner au [registre](TICKET_REGISTRY.md)
la date de l’autorisation, sa source, le SHA de la livraison concernée et les
réserves transcrites avec leur suite. Si le SHA exact de la recette est
indisponible, identifier le commit de référence et préciser sa portée.

Un refus ou une réserve qui conditionne l’acceptation maintient le ticket ou
le périmètre concerné ouvert jusqu’à une levée documentée. Un passage autorisé
avec un report explicite permet de clore le périmètre accepté et de reporter
les écarts nommés. La convention ne transforme aucun NOT_RUN en PASS, ne
réécrit aucun verdict historique et ne lève aucun blocage QA critique sans
décision et preuve propres. Tenir séparément la clôture, la couverture dans
[FEATURE_PARITY](FEATURE_PARITY.md), la qualification, le visa de recette et
l’intégration Git. DONE garde ses conditions d’application et de vérification.

## Lecture des amendements et attribution

ARCH-003 autorise la révision du dossier. Les §§1–14 historiques restent conservés. Une correction explicite au §15 prime, y compris pour les prérequis du §4 et les observations contradictoires. Lire et prouver les critères complémentaires A1… avec C1… aux §§16 et 17. Les listes du registre et les [portes d’entrée](MIGRATION_PLAN.md) s’appliquent ensemble. Une autorisation documentaire ne constitue ni une réservation ni une décision d’ADR.

Sol High par défaut pour une implémentation délimitée. Sol Medium convient à un guide externe borné. Astra 6.3 High pour l’architecture, le risque critique, les choix Rust/C complexes et les revues de lot, Extra High lorsque la sûreté ou la décision engage plusieurs domaines. Le ticket indique la cause d’escalade. Le coordinateur consigne l’identité réelle, le modèle et l’effort disponibles, tout écart justifié et le transfert éventuel. Au niveau maximal, suspendre pour seconde expertise et arbitrage. Un changement de modèle ne vaut aucun visa. Le reviewer est distinct de l’auteur, y compris pour un ticket de revue. Un auteur d’assemblage ne valide jamais le lot qu’il a raccordé. MIG-406 exige un tiers indépendant de la voie développée.

## Une session par ticket dans /workspace

**16 décembre 2026 · instruction du mainteneur.** Les tickets se succèdent dans des sessions distinctes sur le checkout de `/workspace`. Cette organisation remplace la création d’un worktree par ticket de l’axe J du [mandat historique](ARCH-001_MISSION.md). Conserver une branche de travail identifiée, la coordination centrale, l’indépendance de la revue, toutes les portes, licences et exigences de preuve. Les possibilités de parallélisme du graphe indiquent les dépendances, sans autoriser plusieurs exécutions. L’exception accordée à la première tentative de MIG-001 reste individuelle.

## Réserver sans service externe

Un coordinateur séquentiel sur la branche d’intégration traite toutes les demandes. Consigner le SHA de registre attendu, l’auteur, le tiers de revue, le périmètre exact des chemins et interfaces, l’hôte, les ports, le profil OS et l’échéance. Une réservation expirée impose réexamen et transfert explicite avec conservation de la branche et du journal. Protéger /workspace/.cache/arch-001 contre toute purge. Vérifier deux fois HEAD et état de la ligne avant d’attribuer l’ID, consulter git worktree list --porcelain et git branch --list 'migration/*', vérifier absence d’autre branche pour l’ID et de conflit de contrat. Dans des clones indépendants, exiger un seul registre de référence et un acquittement nominatif du coordinateur, jamais une auto-réservation locale. Bloquer les demandes concurrentes jusqu’à décision. Consigner IN_PROGRESS, agent réel et branche dans un commit du coordinateur. Le SHA de ce commit ou un descendant convenu est la base de départ. Au départ, la base doit correspondre à HEAD et à la tête locale du registre central pour les tickets du graphe. Pour une réservation transversale directe consignée sur la branche de session, vérifier HEAD contre le commit de réservation et le registre central contre sa référence confirmée. La branche de session peut être celle fournie par le lanceur (`agent/…`) ou une branche `migration/MIG-NNN-…` préparée par le coordinateur dans le même checkout. La consigner exactement. Ne pas travailler sur main, sur la branche d’intégration ou en HEAD détachée. Le coordinateur ne réserve aucun autre ticket tant qu’une ligne est IN_PROGRESS. En fin de session, transmettre les SHA et les preuves, puis attendre la prise en compte du statut par le coordinateur avant une nouvelle exécution. Vérifier que les SHA intégrés des dépendances sont ancêtres avec `git merge-base --is-ancestor SHA BASE`. Un statut sans preuve ne suffit pas.

```bash
git status --short --branch
git branch --show-current
git log -5 --oneline
git worktree list --porcelain
git branch --list
git rev-parse --show-toplevel
git rev-parse HEAD
git tag --list
```

Pour les tickets MIG-NNN qui relèvent du profil de première vague, appliquer le [contrôle de session](FIRST_WAVE.md#3-ouvrir-la-session) avant toute écriture et utiliser les [prompts individuels](FIRST_WAVE_PROMPTS.md) pour les cinq racines. Vérifier chaque parent DONE sur la base de départ confirmée.

Pour un mandat transversal direct, vérifier avant toute écriture la racine du dépôt, l’état Git, la branche et le HEAD attendus, la référence confirmée du registre central et le commit de réservation. Vérifier dans le registre l’autorisation du mainteneur, la réservation unique IN_PROGRESS, l’identité de l’exécutant et le périmètre. Vérifier aussi les prérequis applicables et l’ascendance de leurs SHA intégrés. Le profil de contrôle DOC reste obligatoire, avec consignation des résultats et traitement de tout échec selon les règles de qualification du programme.

En cas de nouvel identifiant Git, de clone différent, de reprise ou de branche inattendue, suspendre et faire reconfirmer l’identité et la base. Ne jamais substituer le dernier HEAD à la réservation. Conserver les commits et les travaux précédents.

Vérifier le chemin avec git rev-parse --show-toplevel. Réserver ports Vite et FastAPI, répertoires de rapports, caches npm/uv et environnement virtuel par ticket et tentative, CARGO_TARGET_DIR et profil de données de test. Vérifier la réécriture de target dans le script Linux. Si ports historiques nécessaires, sérialiser, ou lancer ses propres serveurs et configurer QA_SKIP_WEBSERVERS, QA_BASE_URL et QA_BACKEND_URL dans les origines permises. Sérialiser les tests installés qui partagent un identifiant d’application, un profil ou l’instance unique. Le répertoire QA de debug ne suffit pas à isoler une installation. Contrôler PID, hash et challenge. Ne jamais réutiliser un processus inconnu. Ne pas supprimer un worktree, stasher, reset, clean, rebase, amend, fetch/pull implicite, forcer, pousser ou fusionner sans autorisation. Préserver les travaux parallèles, ne pas s’approprier une branche existante.

## Travail, revue, intégration

1. Vérifier scope et verrous. Ne modifier que le ticket réservé et ses chemins convenus. Respecter style strict TS, Python typé, tests et conventions Rust. Ne pas éditer registre, ADR ou contrat partagé en passant. Pour un écart, suspendre, décrire preuve, impact, tickets, décision attendue. Amendement §15 daté, motivé, approuvé et lié à la décision avant reprise. Garder §§1–14 intacts et ajouter les tentatives en §16, sans effacement. Pour une modification de métadonnée autorisée, répéter en §15 la ligne exacte du champ avec sa valeur approuvée. Le contrôle retient la dernière ligne. Un ID reste stable. Coordonner tout changement de dépendances et la mise à jour du graphe.
2. Appliquer les profils obligatoires après la dernière modification pertinente. Lister chaque commande, SHA, environnement, nombres, code, fichiers de preuve filtrés et limites. Pas de validation sur NOT_RUN, BLOCKED ou FAIL. Dérogation de test uniquement du mainteneur, datée et motivée, spécifiant essai, portée, SHA, risque, compensation et condition de réexamen. Aucun contournement de licence ou d’intégrité.
3. Avant commit et après, inspecter status, diff --check, diff --stat, diff --cached --check, diff --cached --stat, worktree list, puis diff --check et --stat BASE..HEAD, log et show --stat des commits. Indexer par chemin explicite. Commits de réalisation cohérents, puis commit documentaire citant ces SHA. Jamais d’autoréférence. Journal propose REVIEW ou BLOCKED, aucun push ni intégration directe.
4. Le reviewer compare contrat, ADR, diff, tests et critères. Ajouter en §17 risques, essais relancés, écarts et verdict. Corrections par nouveaux commits et entrées successives. Après VALIDATED, l’intégrateur vérifie le HEAD prévu et l’autorisation. Appliquer dans l’ordre les commits autorisés (proposition `git cherry-pick -x SHA` un par un sur branche migration uniquement). Arrêter sur conflit ou écart de périmètre, consigner l’arbitrage et les SHA d’origine et intégrés. Relancer contrôles transversaux et documentaire sur le résultat. Inscrire §17 puis registre dans des commits ultérieurs, DONE seulement après vérification. Pas de merge automatique vers main.
5. Le responsable de lot réévalue références, preuves, budgets, risques et ADR, enregistre GO/NO-GO dans le ticket de revue. Les agents d’autres chantiers gardent leurs propres branches depuis main. Avant chaque lot, à chaque changement de contrat, dès signalement urgent et avant MIG-801 et MIG-909, comparer `git log --left-right --cherry-pick --oneline migration/python-to-native...main` et le diff depuis la base commune. Noter les deux HEAD, la base commune, les opérations et schémas, alias, persistance, UI, sécurité, locks, scripts et tests touchés. Pour chaque changement consigner propriétaire, preuves invalidées, décision de reprise ou report et date de revue. Vérifier de nouveau juste avant intégration. Rouvrir les portes invalidées et recontrôler l’absence de Python sur tout résultat combiné autorisé. Réconcilier uniquement les commits explicitement approuvés dans un ticket d’intégration dédié, geler les contrats touchés et rejouer les tests et mesures comparables. Pas de synchronisation automatique.

Les colonnes Commits des lignes DONE contiennent les SHA complets intégrés. Le contrôle documentaire teste leur existence et ascendance à HEAD. Le coordinateur refait ce contrôle sur la base de départ et avant intégration, compare les contrats et relie dans le §17 SHA d’origine, SHA intégré, état testé, rapport et commit de réservation. Une référence syntaxiquement valide ne prouve ni l’autorité du signataire ni un test réel.

## Prompt de démarrage à réutiliser

« Traite uniquement MIG-NNN réservé dans cette session sous /workspace, sans créer de worktree. Lis docs/migration-native/README.md et docs/migration-native/AGENTS.md y compris pour le code hors dossier, puis toutes les lectures prescrites. Applique FIRST_WAVE.md §3 avec les informations transmises par le coordinateur. Vérifie visa, réservation, base et SHA intégrés. Si un contrôle échoue, signale BLOCKED. Respecte le cahier initial et les amendements approuvés, teste réellement, consigne §16 et soumets la revue. Pas de push, de publication ni de fusion. »
