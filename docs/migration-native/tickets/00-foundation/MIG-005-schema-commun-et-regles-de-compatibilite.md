# MIG-005 — Schéma commun et règles de compatibilité

- Type : documentation
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : —
- Tickets impactés / ADR / contrats : MIG-007, MIG-009, MIG-010, MIG-011 · ADR-003 · schéma v1
- Parallélisable avec / conflits connus : MIG-001, MIG-002, MIG-003 sous réserve de périmètres séparés. Sérialiser toute intervention sur schéma v1.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

main.py OrganizeExportPlan, export_options.py, saving/exportPayload.ts, desktop/files.ts et TARGET_ARCHITECTURE.md. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Décrire toutes les opérations de A01 à A13 dans une source neutre versionnée.

## 3. Périmètre et exclusions

Livrable limité à schéma v1. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de la décision de plan. Comparer les références du §1 à la base. Après visa humain, obtenir READY et réservation. Consigner les inconnues, sans engager de choix irréversible.

## 5. Architecture et contraintes

Contrat et exemples contrôlés hors produit. Préserver une référence en lecture seule et des cas volontairement divergents. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

## 6. UX, accessibilité et interactions

N/A pour la modification d’interface, ce livrable reste hors UI. Vérifier les effets consommés par les clients sans retoucher leur présentation.

## 7. Modèle, coordonnées et historique

N/A pour une mutation d’état, les données du banc ou du dossier sont des entrées en lecture seule.

## 8. Backend, intégrité et compatibilité

N/A pour une écriture produit. Ne modifier ni originaux ni décisions de distribution. Conserver la référence exploitable indépendamment du candidat.

## 9. Sécurité, licences et performances

Utiliser les fixtures autorisées, éviter contenu, chemins et secrets dans les traces. Consigner charge et limites applicables. Aucune dépendance majeure sans accord et fiche de redistribution préalable.

## 10. Ordre de travail et fichiers

1. Établir le témoin et le cas limite du §12 depuis les références du §1.
2. Fixer discriminants, unités, options absentes, tailles, codes et événements. Définir propriétaire et génération TS/Rust.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, contrôle positif et négatif de chaque variante par exemples et parsing Pydantic existant, revue manuelle des événements et graphes d’état. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Décrire au moins un plan sans schemaVersion ni exportOptions, un v2 avec imageIds et un résultat sécurisé sans second marqueur, que le consommateur doit refuser.

## 12. Non-régression et acceptation

- [ ] C1 · Valider des exemples historiques v1 et v2, page dupliquée, champ nul, mauvais ID, valeur non finie, révision obsolète, réponse tronquée et version inconnue.
- [ ] C2 · Faire approuver toute divergence de sémantique ou nouvelle limite.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Geler la référence précédente et invalider les résultats dérivés de toute entrée incorrecte. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si les effets disque, le contrôle d’intégrité embarqué ou une rupture de version exigent arbitrage, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · contrat UI, shell, moteur et QA

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Générer deux fois les mêmes types TS et Rust hors produit. Distinguer version IPC, plan et extraction, profil prêt avec ou sans URL, génération, terminal et droits par fenêtre. Tester un événement périmé, une capacité requise par un objet importé et un reçu substitué.
- [ ] A2 · Spécifier deux engagements indépendants, principal et secondaire, avec états, révisions et empreintes. Soumettre avant MIG-011 la politique historique et la livraison non PDF. Distinguer source, plan composé et copie expurgée rouverte. Documenter le coût et les droits du contrôle hors ligne avant MIG-010.

## 16. Journal d’exécution

Ajouter une entrée par tentative, sans effacer les précédentes.

- Date, agent, tentative, branche, worktree et SHA de départ —
- Prérequis intégrés, réservation, inspection et constats —
- Décisions, dérogations et écarts, lien ADR ou amendement —
- Implémentation, fichiers, contrats, compatibilité, sécurité et intégrité —
- Tests par couche (commande, environnement, nombre, résultat, code de sortie, preuve) —
- Mesures, protocole, référence, écarts et limites —
- QA manuelle, accessibilité et plateformes réellement couvertes —
- Chaque critère C1… et contrôle transversal, PASS / FAIL / NOT_RUN / BLOCKED / N/A motivé —
- Blocages, limites, documentation, dette et suites pour les dépendants —
- SHA des commits de réalisation, diff, état Git final et worktree —
- Proposition REVIEW ou BLOCKED, push non effectué —


### 19 décembre 2026 · tentative 1

**Attribution et base.** Codex, modèle de session GPT-6, variante et effort non exposés. Écart enregistré à la recommandation Astra 6.3 Extra High. Mainteneur du projet confirmé comme relecteur indépendant du contrat UI, shell, moteur et QA. Branche `migration/MIG-005-schema-commun`, unique checkout `/workspace`, hôte `394aa150bf76`, Linux x86_64 WSL2 6.6.87.2, Intel Core i7-1255U, sans port ni service réservé. Créneau UTC `2026-12-19T16:42:00Z/2026-12-20T00:42:00Z`. Départ sur la base de réservation `90f097da549b171b7283cc03591002309bea4396`, arbre `2f6db698b4fb9f470165df74bd631650c2e25db5`, blob du registre `8dc0a81f870abd8a327ca1e7e58a37ed424ea65f`.

**Prévol et continuité.** Aucun prérequis direct. Le premier essai de réservation a été rejeté par `check.py` (code 1, `MIG-005 concurrent assignment`) tant que MIG-003 était affecté à Codex en `VALIDATED`. L’édition provisoire a été retirée. MIG-003 a été intégré localement et clôturé avec l’accord du mainteneur avant ce départ. La branche de session a avancé en fast-forward depuis le registre central `3bfea08bfe3ea5ef293f8f202680de93d97999d0`. La comparaison avec `main` est à fournir au contrôle de lot, la référence étant absente du clone. `python -B docs/migration-native/check.py --session MIG-005 Codex 90f097da549b171b7283cc03591002309bea4396` a retourné 0. Le plan approuvé, son raccordement et la réservation sont ancêtres. MIG-001 reste `BLOCKED`.

**Réalisation.** [Contrat, adaptation et arbitrages](../../../../experiments/migration-native/MIG-005/README.md) au commit `ad7b8610a039012ac8674cdb20fa80ce35b9bf8e`. [Schéma neutre](../../../../experiments/migration-native/MIG-005/contract.schema.json) couvrant A01–A13, alias effectifs, versions IPC, plan et extraction, profils avec et sans URL, autorité de fenêtre, capacité par objet et terminal. [Instantané Pydantic historique](../../../../experiments/migration-native/MIG-005/legacy.schema.json) contrôlé contre les modèles en place. [Exemples positifs et négatifs](../../../../experiments/migration-native/MIG-005/examples.json), cas A10 v1 implicite et v2 multipart, plan dupliqué, résultat historique à un seul marqueur refusé, reçu et segments vérifiés dans le banc. Deux engagements indépendants détaillent les identifiants, révisions et empreintes attendues et observées. Les trois origines de traitement sont distinctes. Les limites historiques et les ADR conservent leur statut.

**Environnement.** CPython 3.12.16, uv 0.13.5, Pydantic 2.10.4, pytest 8.3.4, Ruff 0.8.4 et PyMuPDF 1.26.3 depuis le lock existant. JSON Schema 2020-12 validé avec jsonschema 4.23.0, installé uniquement dans le répertoire QA isolé, sans changement du lock. Node 22.22.0 et npm 10.9.4. TypeScript 5.9.3 extrait du paquet épinglé, intégrité SHA-512 vérifiée contre le lock web. Rust 1.90.0 `1159e78c4` installé dans le cache du ticket avec le profil minimal et le SHA-256 officiel de rustup-init vérifié. Aucun lien au candidat Rust/C ni dépense de droits sous suspension MIG-001.

**Contrôles exécutés.** `cache=/workspace/.cache/MIG-005/<base>`, `sortie=/workspace/data/output/MIG-005/90f097d`. Commandes depuis `/workspace` sauf mention. Pydantic lit l’application via `PYTHONPATH=/workspace/services/pdf-engine:$cache/qa-python`. Le moteur historique a reçu des entrées synthétiques suivies. La campagne web ciblée a utilisé une copie issue de `git archive` de la base réservée sous cache QA, sans nouveau checkout Git.

| Contrôle | Commande et résultat |
|---|---|
| DOC et continuité | `python -B docs/migration-native/check.py`, `python -B scripts/check-doc-links.py`, `sha256sum --quiet -c docs/migration-native/fixtures.sha256`, `GIT_NO_REPLACE_OBJECTS=1 python -B docs/migration-native/verify_history.py`. Codes 0. 71 tickets, 104 dépendances, 34 niveaux, 34 empreintes historiques, huit paires Git et zéro lien cassé. |
| PY et schémas | `uv sync --locked` dans `services/pdf-engine`, puis `pytest -q -p no:cacheprovider --basetemp "$sortie/pytest-03" --junitxml "$sortie/pytest-03.xml" experiments/migration-native/MIG-005`. Codes 0. 51 réussites, 0 échec, 0 ignoré, 5 avertissements SWIG, 1,99 s. Schémas valides, inventaire et alias des 13 opérations, compatibilité Pydantic, cas de refus et export historique réel v1/v2 en mémoire. |
| Lint | `ruff format` puis `ruff check --config services/pdf-engine/pyproject.toml experiments/migration-native/MIG-005` et `uv run --no-sync ruff check .` dans le moteur. Codes 0 après retrait d’un import inutilisé détecté au premier lint (code 1). |
| Consommateurs web historiques | `npm ci --no-audit --no-fund` puis `npm test -- --run src/saving/exportRequest.test.ts src/saving/exportPayload.test.ts src/desktop/files.test.ts` dans la copie QA. Codes 0, 3 fichiers et 29 tests réussis, dont le refus réel du résultat à un seul marqueur et le comportement de la réponse incomplète. |
| Génération hors produit | Deux exécutions de `python -B experiments/migration-native/MIG-005/generate.py` vers `$sortie/types-a` et `$sortie/types-b`, puis `diff -r "$sortie/types-a" "$sortie/types-b"`. Codes 0, trois sorties identiques. |
| Vérification des types | `tsc --noEmit --strict --target ES2022 "$sortie/types-a/examples.check.ts"` et `rustc --edition=2021 --crate-type=lib -D warnings "$sortie/types-a/contract.rs" --out-dir "$sortie"`. Codes 0. Le typage TS compile les témoins positifs et exige que le témoin au marqueur manquant soit rejeté. |
| Revue manuelle | Comparaison par l’auteur des graphes de disponibilité, d’événements et de publication avec les ADR, les limites de `desktop/files.ts`, les en-têtes et les effets historiques d’A10. Les décisions de coexistence, livraison et vérificateur ont été soumises dans les notes du contrat. La revue indépendante du mainteneur est à saisir au §17. |

**Empreintes des preuves.** Contrat `56cdfd5549aabb50df9c313f503a2f7dc0a0d2de4c1626e025a55932cebddf6c`, instantané historique `092813747e0cb3e93c68a96155d72b100111668c25b05410022b6d1770f6660e`, exemples `d36c887c983951b633ef7844a650f095e2cafbc819b0a9706a1b2d7d2d5c1611`. TypeScript `a72c5170895858ba1150f154d0fc8a62d9fc0b29e66ef5d5672d3b5cf23bf922`, Rust `b15eee9bbc333a870d5f68d34be7135a1d0d2370f34c004b98245104326567d8`, exemples TypeScript `3715c4161f601a18f7b5a2456ed3a49252e2e2f6a7a5ea7ea66759c994199d68` et XML pytest `59aa90e41b96248653a1f738c5201bee8653cddb59a74098521223572d6f619d`. Sorties ignorées de la tentative.

| Critère | État |
|---|---|
| C1 | PASS. v1 sans version ni options, null explicite, doublon de page, v2 avec `imageIds`, mauvais ID, valeur non finie, révision obsolète, réponse tronquée et version inconnue exercés. |
| C2 | PASS pour la préservation des parcours et limites historiques dans le périmètre. Aucun changement de sémantique du produit et aucun nouveau budget. Les contraintes du protocole proposé et les décisions de coexistence restent à examiner lors de la revue. |
| A1 | PASS. Double génération strictement identique et compilable. Versions distinctes, profils prêts, génération, terminal et droits de fenêtre couverts. Événement périmé, capacité d’objet importé manquante et preuve substituée détectés. |
| A2 | PASS pour la spécification et la soumission des décisions. Deux engagements indépendants, trois origines et conditions de coût/droits du contrôle hors ligne décrits. Choix de publication historique et de livraison non PDF avant MIG-011. Dépendances et budget de vérification avant MIG-010. |
| Référence et contrôle transversal | PASS. Arbres applicatifs inchangés, modèles et alias comparés à la base, 29 tests des consommateurs web et contrôles DOC réussis. |

**Limites et suites.** Les types Rust sont des formes structurales compilables. La sérialisation réelle et l’instrumentation du worker relèvent des tickets suivants. Les contrôles disque et de biffage de ce banc sont des invariants de contrat avec des entrées synthétiques. Le coût du contrôle est analytique, les mesures et la qualification des droits devront précéder le choix embarqué. Aucun comportement WebView, installation desktop ou compatibilité multiplateforme qualifié par cette étude. MIG-007 pourra mesurer les enveloppes et budgets, et MIG-009 pourra utiliser le contrat et le corpus intégré de MIG-003 après intégration du présent ticket et contrôle de ses propres prérequis.

**Git et remise.** Réservation `90f097da549b171b7283cc03591002309bea4396`. Réalisation `ad7b8610a039012ac8674cdb20fa80ce35b9bf8e` et commit de rapport séparé identifiable par le sujet `docs(MIG-005): record contract execution and review evidence`. Sept fichiers de réalisation sous `experiments/migration-native/MIG-005/`. Diff du rapport limité à ce §16. `git diff --check`, `git diff --cached --check` et diff depuis la réservation contrôlés. Branche centrale à la réservation, seul checkout `/workspace`, aucun push. Proposition **REVIEW** au mainteneur et au coordinateur, verdict indépendant à consigner au §17.

## 17. Revue et intégration

À ajouter par relecteur puis intégrateur, avec date et identité.

- Commits relus, conformité au contrat, ADR et amendements —
- Couverture critère par critère, tests relancés, environnement, codes et artefacts —
- Écarts, risques, régressions, corrections attendues et décision motivée —
- Autorisation, résolution de conflits, anciens et nouveaux SHA, commit de rapport —
- Contrôles après intégration, état du registre, statut final et porte de lot —

### 19 décembre 2026 · verdict du mainteneur

Après remise du rapport et indication du présent paragraphe de revue, le mainteneur du projet, relecteur indépendant désigné à la réservation, a donné son accord « ok, c'est bon pour moi ». Codex enregistre ce verdict favorable sur la réalisation `ad7b8610a039012ac8674cdb20fa80ce35b9bf8e` et le rapport `6c598d04ed666c5626053d71893f7de899669929`.

- **Preuves.** Couverture C1, C2, A1 et A2, 51 tests du banc, 29 tests des consommateurs web et double génération TypeScript/Rust compilée, selon le §16. Aucun rejeu supplémentaire ni réserve n’a été communiqué par le relecteur.
- **Contre-vérifications du coordinateur.** Continuité Git, ascendance du plan et du raccordement, contrôles DOC, 34 empreintes historiques, diff et contrôle du périmètre au code 0 sur Linux x86_64 WSL2. `git rev-parse --verify --quiet refs/heads/main` retourne 1 dans ce clone.
- **Statut.** `VALIDATED` dans le registre. La réalisation et le rapport restent sur `migration/MIG-005-schema-commun`. L’intégration locale sur `migration/python-to-native` et les contrôles d’intégration sont les étapes distinctes avant `DONE`. La comparaison avec `main` est à fournir depuis le dépôt de référence. Le report antérieur était limité à MIG-003. Les arbitrages documentés par MIG-005 restent à traiter aux portes prévues.

### 19 décembre 2026 · intégration locale

Le mainteneur a autorisé l’intégration locale de MIG-005 sur `migration/python-to-native` et le report de sa comparaison avec `main` au contrôle de lot. Ce report est limité à MIG-005. La vérification préalable de `refs/heads/main` retournait 1 dans ce clone. Au contrôle de lot, obtenir le relevé depuis le dépôt qui dispose de cette référence. Aucun changement de `main`.

- **Réalisation.** `ad7b8610a039012ac8674cdb20fa80ce35b9bf8e` → `350d0f3e1f44c7f05db53eaaa199c1c4421a63e1`.
- **Rapport.** `6c598d04ed666c5626053d71893f7de899669929` → `5bf1c3b2f41eb1b49d1435d6e7ccc1f1a130a1b0`.
- **Application.** Codex a appliqué les deux commits par cherry-pick avec provenance `-x` depuis `dbc2bd448aed1f7fd8f9ef85b026eb99963ff9b5`. Aucun conflit à résoudre. Le diff du banc intégré contre la réalisation relue est vide. Applications et scripts partagés inchangés.
- **Contrôles intégrés.** Continuité Git, ascendance, DOC, 34 empreintes historiques, diff, Ruff et format au code 0. Sous Linux x86_64 WSL2 et versions du §16, `pytest -q -p no:cacheprovider --basetemp "$sortie/pytest" --junitxml "$sortie/pytest.xml" experiments/migration-native/MIG-005` retourne 0 avec 51 réussites, 0 échec, 0 ignoré et 5 avertissements SWIG. SHA-256 du XML `37b9c839c54359f843146adb4a1d0f631f2e2833ee22c0b07bcb9a7f73cf0488`, sortie ignorée sous `data/output/MIG-005/integration-5bf1c3b`. Deux générations neuves et comparaison avec les sorties relues au code 0, mêmes trois empreintes. Compilation TS stricte avec vérification du témoin négatif et compilation Rust édition 2021 avec `-D warnings` au code 0.
- **Consommateurs historiques.** Arbre `apps/web` identique à la base de la copie de test. `npm test -- --run src/saving/exportRequest.test.ts src/saving/exportPayload.test.ts src/desktop/files.test.ts` dans cette copie retourne 0 avec 29 réussites sur 3 fichiers. Aucun rejeu indépendant du relecteur n’a été communiqué.
- **Clôture.** Le coordinateur inscrit les deux SHA intégrés dans le registre. Les prérequis Git de MIG-009 peuvent désormais être vérifiés. Les décisions de coexistence, livraison et vérificateur hors ligne restent aux portes prévues. Aucun push.
