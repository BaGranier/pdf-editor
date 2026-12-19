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
