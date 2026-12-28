# Migration du backend desktop · plan révisé ARCH-003

**Plan approuvé le 15 décembre 2026** au commit `be3a13f56ba0c72282a040cc21c2118e9974bf20`. Le [mainteneur autorise le lancement progressif](PLAN_APPROVAL.md) sous les conditions du plan. À l’enregistrement, MIG-001 à MIG-005 sont READY pour réservation et 66 tickets restent en BACKLOG. Le graphe conserve 104 dépendances directes et 34 niveaux. Les cinq ADR restent PROPOSED. Les six problèmes du [contre-audit ARCH-002](ARCH-002_INDEPENDENT_REVIEW.md) ont une réponse dans le plan et restent ouverts techniquement. Aucune migration applicative engagée.

Commencer par le [rapport ARCH-003 et sa matrice de suivi](ARCH-003_PLAN_REMEDIATION.md), le [registre officiel](TICKET_REGISTRY.md) puis les [conditions par phase](MIGRATION_PLAN.md). Pour la première vague, suivre le [guide des sessions séquentielles](FIRST_WAVE.md) puis utiliser le [prompt individuel](FIRST_WAVE_PROMPTS.md) dans une nouvelle session sous `/workspace`. Aucun worktree par ticket. Consulter le [diagnostic de reprise de MIG-001](MIG-001_REPRISE.md) avant de planifier la suite. Les mentions d’attente dans les rapports historiques se rapportent à leur date de remise. Les §15 des fiches portent les corrections, l’effort, l’escalade et la revue. Les listes historiques des §4 ne remplacent pas le graphe révisé.

**Coordination du 16 décembre** · [Continuité Git et transmission](CONTINUITE_GIT.md). Le SHA approuvé est de nouveau ancêtre de la branche centrale. MIG-001 est BLOCKED. [MIG-003 est préparé](FIRST_WAVE.md#préparation-de-mig-003-au-16-décembre-2026), sans réservation.

## Parcours de lecture

1. Lire [mandat et relevé Git initial](ARCH-001_MISSION.md) et [AGENTS du programme](AGENTS.md). Cette lecture est obligatoire même pour une tâche qui ne touche que du code situé hors de ce dossier. Respecter [les instructions racine](../../AGENTS.md).
2. Partir de [l’audit du code et des routes](AUDIT_CURRENT_STACK.md), de [l’inventaire Python](PYTHON_INVENTORY.md) et de [la matrice de parité](FEATURE_PARITY.md). Vérifier [les API natives](NATIVE_API.md), [les licences](LICENSE_REVIEW.md), [les risques](RISK_REGISTER.md) et [les mesures](BENCHMARKS.md).
3. Lire [l’architecture cible et transitoire](TARGET_ARCHITECTURE.md), puis les cinq propositions de décision. [ADR-001 Core](adr/ADR-001-core.md), [ADR-002 processus](adr/ADR-002-processus.md), [ADR-003 contrats](adr/ADR-003-contrats.md), [ADR-004 intégrité](adr/ADR-004-integrite.md), [ADR-005 distribution](adr/ADR-005-distribution.md).
4. Consulter [le plan et ses portes](MIGRATION_PLAN.md), [le graphe, les vagues et les verrous](DEPENDENCIES.md) et [la stratégie de tests](TEST_STRATEGY.md). [Le futur moteur d’affichage](FUTURE_RENDERER.md) relève d’un programme indépendant.
5. Le [registre central](TICKET_REGISTRY.md) lie chaque cahier des charges. Lire les journaux des prérequis, vérifier les SHA réellement intégrés et réserver auprès du coordinateur avant toute intervention. [Modèle autonome](TICKET_TEMPLATE.md) pour les nouveaux tickets. Le modèle historique de ticket n’a pas été trouvé dans ce clone.

## Mandats documentaires et par fonctionnalité

L’[index des fonctionnalités](../features/README.md) relie les contrats, les
lignes de parité, les tickets et leurs preuves datées. Utiliser le
[modèle par fonctionnalité](FEATURE_TICKET_TEMPLATE.md) pour les nouveaux
mandats ciblés. Le [modèle MIG historique](TICKET_TEMPLATE.md) reste applicable
aux fiches du graphe. Les briefs proposés demandent une réservation dans le
[registre officiel](TICKET_REGISTRY.md) avant réalisation. Le
[workflow séquentiel](../agent-workflow.md) et la
[politique de conservation](../artifact-retention.md) décrivent les relais dans
le même checkout et la garde des preuves.

## Archive de la remise ARCH-001

Les chiffres, résultats et commandes qui suivent concernent la remise initiale à `fab4e6c1f3ef6a4c433e6492dccb81e818aa6808`. Pour la version en vigueur du plan, utiliser le [rapport ARCH-003](ARCH-003_PLAN_REMEDIATION.md).

### Rapport de remise

**Git.** Branche `migration/python-to-native` conservée dans `/workspace/.cache/arch-001`. Base `6f7ad881c9c6084d225e5a1d19b5435e306035b5` identique à main et à la branche agent laissée dans /workspace. Checkout initial propre, aucun chantier local concurrent visible. Ne pas purger ce worktree avec les caches. Commits de mesures `600c91f` puis `1e82437` et commit documentaire dédié. Le SHA de HEAD est résolu par les commandes ci-dessous pour éviter une autoréférence Git. Sur une branche ayant avancé, identifier la remise par le sujet `docs(migration): define desktop-native backend architecture and execution plan`.

**Audit.** 13 opérations explicites, quatre routes de documentation, 29 entrées uv dont sept dépendances directes de production et seize transitives ou conditionnelles, 37 parcours et sept familles de défauts ou qualifications historiques. 84 fichiers Vitest exécutés, 57 specs Playwright et 41 modules Python de test inventoriés à la base. Le backend organise avec pypdf, compose avec PyMuPDF et délègue notamment copie biffée, OCR et conversions. Les signalements filigrane/biffage restent à caractériser sur les configurations affectées. Aucun correctif dans ARCH-001.

**Architecture.** Core privé Rust, adaptateur MuPDF-rs 0.8.0 / MuPDF C 1.27.2 et extensions ciblées proposés. Worker supervisé, protocole IPC et sauvegarde transactionnelle, façade transitoire avec choix préalable du moteur, préservation de React, PDF.js et des sources. Le biffage impose une copie reconstruite et inspectée, à distinguer d’un masque et de l’export vectoriel normal. Alternatives et conditions de révision dans les ADR, tous PROPOSED.

**Mesures et limites.** [Protocoles et preuves](../../experiments/migration-native/README.md) sur Debian 12 x86-64/WSL2, app inchangée. Service prêt en médiane 1 334 ms, composition 250 pages 40,12 ms, copie biffée d’une page 1 311 ms, premier affichage web du petit PDF selon le helper 292 ms. Les fréquences de test et limites sont dans [BENCHMARKS](BENCHMARKS.md). Vitest 455 réussites, contrôles TS et build passés, Chromium 5 scénarios puis 21 passages réussis. Pytest ciblé 222 réussites et quatre ignorés. Sur une autre sélection, 156 réussites, quatre échecs sans Tesseract système et treize ignorés. Les 55 tests de conversion passent avec OCR embarqué. Contrôles complémentaires de l’index et AES via qpdf documentés séparément. Ces séries se recouvrent. Pas de validation globale des tests système, de Firefox, de Rust/Tauri installé, de Windows ou de macOS. Le transfert volumineux Node est simulé. Pas de compilation native réalisée.

**Plan conditionnel.** 10 lots, 70 tickets, 103 dépendances, 39 niveaux topologiques. Premières racines après autorisation et réservation, MIG-001 licences, MIG-002 mesures desktop, MIG-003 corpus, MIG-004 anomalies et MIG-005 contrat. Chemin long par qualification FFI, supervision, documents, graphisme, widgets, biffage, convergence avec OCR/DOCX, résilience, packaging, retrait et validation. Ces rangs ne prédisent aucune durée. La branche de conversions peut avancer dès la revue des opérations documentaires G01. Les sept verrous de G08 incluent validation humaine spécifique du retrait, puis qualification à nouveau après nettoyage.

**Arbitrages du mainteneur.** Statuer sur le plan avant tout démarrage. Ratifier ou réviser les cinq propositions sur preuves, traiter l’autorisation des composants et leurs droits, arbitrer le protocole et les budgets après mesures, la couverture deskew, l’éditabilité DOCX, la politique des PDF signés et les architectures de distribution, particulièrement macOS. L’accès aux machines réelles et la preuve de build sont des prérequis ouverts, pas des dérogations. Aucun feu vert de livraison.

### Contrôle de remise et reproductibilité

Depuis la racine du worktree d’intégration, Python 3.11+ sans dépendance de production pour le contrôle documentaire.

```bash
BASE=6f7ad881c9c6084d225e5a1d19b5435e306035b5
git status --short --branch
git worktree list
git rev-parse HEAD refs/heads/main
git log --oneline "$BASE"..HEAD
git log --stat "$BASE"..HEAD
git diff --check "$BASE"..HEAD
git diff --stat "$BASE"..HEAD
git diff --name-only "$BASE"..HEAD | grep -Ev '^(docs|experiments)/migration-native/' || true
python docs/migration-native/check.py
python scripts/check-doc-links.py
sha256sum -c docs/migration-native/fixtures.sha256
```

Attendus à la remise, arbre propre, main à la base, aucune ligne hors des deux dossiers, contrôle des tickets, des liens de la mission et des empreintes sans erreur. Le contrôle historique global retourne 1 sur deux liens préexistants vers RELEASE_006.md dans docs/architecture/THIRD_PARTY_NOTICES.md:32 et docs/getting-started/WINDOWS_PREVIEW.md:61. Même échec vérifié dans le checkout initial, 287 liens internes avant ajout. Aucun de ces documents hors mission modifié. Le script [check.py](check.py) compare liens locaux et IDs, registre et 17 rubriques, réservations, gates et dépendances, calcule les vagues et vérifie que tout converge vers MIG-909. Il contrôle aussi les décorateurs explicites de la référence et les versions uv. Il ne prouve ni la réalité d’un test, ni l’accord humain, ni les liens externes. Le script historique ne voit que les fichiers suivis, le lancer après indexation. Si le graphe évolue, reporter les blocs calculés sous revue. Le statut de planification est distinct des conditions non satisfaites de **réalisation** du programme.

### Procès-verbal de contrôle du livrable

Contrôle réalisé sur le commit documentaire `6a05f6a684ba987a87e49608054b306455cb506e` après les commits expérimentaux `600c91fee163885e79ced4986b509671c38c3f6c` et `1e82437bf56ccba9b037b1604083cdb08fff11a0`. Cette entrée est consignée dans un commit documentaire ultérieur. Pour obtenir son SHA même après d’autres travaux, exécuter `git log -1 --format=%H --grep='^docs(migration): record ARCH-001 handover checks$'` sur la branche de migration.

| Critère de planification | Résultat et limites |
|---|---|
| Isolation, mandat A–K, périmètre et commits | PASS. Les deux arbres sont propres, main et branche agent à la base. git show --stat des trois commits et git diff --check depuis la base vérifiés. 94 fichiers dans docs/migration-native et 8 dans experiments/migration-native, aucun autre chemin. |
| Inventaire, parité, droits et risques | PASS documentaire. Correspondance contrôlée des 13 opérations et des 29 entrées du lock uv. La conformité juridique et les usages installés restent conditionnels. |
| Architecture et preuves | PASS documentaire. Cinq ADR proposés. Étude de sources et mesures réelles de référence, aucune qualification du candidat Rust ni de plateforme de distribution. |
| Exécution par agents et portes | PASS documentaire. 70 fiches avec 17 rubriques, 103 arêtes, 39 niveaux, aucune boucle, toutes rattachées à la revue finale. Six injections en mémoire rejetées par le contrôle, dont cycle, ID dupliqué, fiche hors registre, READY interdit, prérequis inachevé et double réservation. |
| Reproductibilité et liens | PASS du périmètre, 491 liens locaux du dossier, 34 empreintes de fixtures et Ruff des scripts isolés. FAIL historique du contrôle global, 785 liens examinés, mêmes deux erreurs qu’à la base. |
| Qualification produit | Non engagée. Les limites, tests non exécutés et décisions de passage sont détaillés dans le plan, les mesures et les tickets. Aucun visa ni dérogation présumé. |

La remise s’arrête ici. Garder la branche et le worktree pour la revue. Aucun ticket du programme n’a démarré.
