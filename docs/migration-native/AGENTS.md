# Protocole d’exécution du programme

Ce fichier s’applique au dossier migration. **Pour toute mission du programme, lire explicitement ce fichier même avant de toucher un chemin extérieur au dossier.** Respecter aussi [AGENTS racine](../../AGENTS.md) et les consignes applicables à chaque chemin. Travailler dans /workspace, sans fichiers personnels, privilèges supplémentaires, socket Docker, secrets versionnés, environnement d’authentification ni dépendance majeure sans accord. Ce programme ne constitue pas un ticket Windows Preview MVP. Si une mission est également mandatée comme MVP, respecter le journal de 3 à 6 lignes de [MVP_STATUS](../product/MVP_STATUS.md).

## Ordre et autorité

Lire [README](README.md), [mission](ARCH-001_MISSION.md), [audit](AUDIT_CURRENT_STACK.md), [architecture](TARGET_ARCHITECTURE.md), ADR applicables, [licences](LICENSE_REVIEW.md), [risques](RISK_REGISTER.md), [parité](FEATURE_PARITY.md), [QA](TEST_STRATEGY.md), [mesures](BENCHMARKS.md), [plan](MIGRATION_PLAN.md), [graphe](DEPENDENCIES.md), [registre](TICKET_REGISTRY.md), ticket et journaux des prérequis. Relire le code sur la base de travail. Aucune conversation antérieure requise.

| Statut du registre | Autorité et condition |
|---|---|
| BACKLOG | aucune exécution autorisée, prérequis ou visa en attente |
| READY | coordinateur après validation explicite du plan, preuves applicables disponibles et prérequis DONE intégrés |
| IN_PROGRESS | réservation unique confirmée par le coordinateur, branche dédiée |
| REVIEW | réalisation et rapport soumis, aucune déclaration de validation par l’auteur |
| VALIDATED | relecteur indépendant satisfait, intégration encore requise |
| DONE | intégrateur seul, après application autorisée, contrôles et mise à jour des références |
| BLOCKED | tests manquants, conflit, inconnue ou décision. Décrire la levée, retour READY par le coordinateur après vérification |

Le registre est seul officiel. Le statut initial dans le ticket est immuable. Les journaux portent des propositions datées. Aucun READY, même pour étude, avant approbation explicite du plan dans une nouvelle demande. Seul le coordinateur change le marqueur du registre et cite la décision. Les types, priorités et tailles du [modèle](TICKET_TEMPLATE.md) correspondent au registre. XS/S/M/L/XL = estimations relatives, scinder tout XL avant réservation si deux résultats peuvent être validés séparément. P0 bloque le programme ou l’intégrité, P1 préserve une fonction attendue, P2 amélioration secondaire, sans dispense de parité.

## Réserver sans service externe

Un coordinateur séquentiel sur la branche d’intégration traite toutes les demandes. Vérifier deux fois HEAD et état de la ligne avant d’attribuer l’ID, consulter git worktree list --porcelain et git branch --list 'migration/*', vérifier absence d’autre branche pour l’ID et de conflit de contrat. Dans des clones indépendants, exiger un seul registre de référence et un acquittement nominatif du coordinateur, jamais une auto-réservation locale. Bloquer les demandes concurrentes jusqu’à décision. Consigner IN_PROGRESS, agent réel et branche dans un commit du coordinateur. Le SHA de ce commit ou un descendant convenu est la base de départ. Le développeur consigne son chemin dans le ticket. Un seul ticket par branche et worktree, sauf groupe mandaté. Vérifier que les SHA intégrés des dépendances sont ancêtres avec `git merge-base --is-ancestor SHA BASE`. Un statut sans preuve ne suffit pas.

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

Exemple à compléter uniquement après réservation. Branche et dossier doivent être libres. Dans ce clone, choisir un emplacement ignoré à l’intérieur de /workspace, distinct du worktree d’intégration.

```bash
BASE=$(git rev-parse refs/heads/migration/python-to-native)
git worktree add -b "migration/$ID-$SLUG" "/workspace/.cache/$ID-$SLUG" "$BASE"
```

Vérifier le chemin avec git rev-parse --show-toplevel. Réserver ports Vite et FastAPI, répertoires de rapports, caches npm/uv et environnement virtuel par worktree, CARGO_TARGET_DIR et profil de données de test. Vérifier la réécriture de target dans le script Linux. Si ports historiques nécessaires, sérialiser, ou lancer ses propres serveurs et configurer QA_SKIP_WEBSERVERS, QA_BASE_URL et QA_BACKEND_URL dans les origines permises. Ne jamais réutiliser un processus inconnu. Ne pas supprimer un worktree, stasher, reset, clean, rebase, amend, fetch/pull implicite, forcer, pousser ou fusionner sans autorisation. Préserver les travaux parallèles, ne pas s’approprier une branche existante.

## Travail, revue, intégration

1. Vérifier scope et verrous. Ne modifier que le ticket réservé et ses chemins convenus. Respecter style strict TS, Python typé, tests et conventions Rust. Ne pas éditer registre, ADR ou contrat partagé en passant. Pour un écart, suspendre, décrire preuve, impact, tickets, décision attendue. Amendement §15 daté, motivé, approuvé et lié à la décision avant reprise. Garder §§1–14 intacts et ajouter les tentatives en §16, sans effacement. Pour une modification de métadonnée autorisée, répéter en §15 la ligne exacte du champ avec sa valeur approuvée. Le contrôle retient la dernière ligne. Un ID reste stable. Coordonner tout changement de dépendances et la mise à jour du graphe.
2. Appliquer les profils obligatoires après la dernière modification pertinente. Lister chaque commande, SHA, environnement, nombres, code, fichiers de preuve filtrés et limites. Pas de validation sur NOT_RUN, BLOCKED ou FAIL. Dérogation de test uniquement du mainteneur, datée et motivée, spécifiant essai, portée, SHA, risque, compensation et condition de réexamen. Aucun contournement de licence ou d’intégrité.
3. Avant commit et après, inspecter status, diff --check, diff --stat, diff --cached --check, diff --cached --stat, worktree list, puis diff --check et --stat BASE..HEAD, log et show --stat des commits. Indexer par chemin explicite. Commits de réalisation cohérents, puis commit documentaire citant ces SHA. Jamais d’autoréférence. Journal propose REVIEW ou BLOCKED, aucun push ni intégration directe.
4. Le reviewer compare contrat, ADR, diff, tests et critères. Ajouter en §17 risques, essais relancés, écarts et verdict. Corrections par nouveaux commits et entrées successives. Après VALIDATED, l’intégrateur vérifie le HEAD prévu et l’autorisation. Appliquer dans l’ordre les commits autorisés (proposition `git cherry-pick -x SHA` un par un sur branche migration uniquement). Arrêter sur conflit ou écart de périmètre, consigner l’arbitrage et les SHA d’origine et intégrés. Relancer contrôles transversaux et documentaire sur le résultat. Inscrire §17 puis registre dans des commits ultérieurs, DONE seulement après vérification. Pas de merge automatique vers main.
5. Le responsable de lot réévalue références, preuves, budgets, risques et ADR, enregistre GO/NO-GO dans le ticket de revue. Les agents d’autres chantiers gardent leurs propres branches depuis main. Avant chaque lot, comparer `git log --left-right --cherry-pick --oneline migration/python-to-native...main` et le diff depuis la base commune. Classer modifications UI, endpoints, locks, scripts, sécurité. Réconcilier uniquement les commits explicitement approuvés dans un ticket d’intégration dédié, geler les contrats touchés et rejouer les tests et mesures comparables. Pas de synchronisation automatique.

## Prompt de démarrage à réutiliser

« Traite uniquement MIG-NNN réservé. Lis docs/migration-native/README.md et docs/migration-native/AGENTS.md y compris pour le code hors dossier, puis toutes les lectures prescrites. Vérifie visa, réservation, base et SHA intégrés. Si un contrôle échoue, signale BLOCKED. Respecte le cahier initial et les amendements approuvés, teste réellement, consigne §16 et soumets la revue. Pas de push, de publication ni de fusion. »
