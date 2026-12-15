# MIG-007 — Mesure IPC et décision worker

- Type : R&D
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-005
- Tickets impactés / ADR / contrats : MIG-010 · ADR-001, ADR-002, ADR-005 · prototype IPC
- Parallélisable avec / conflits connus : MIG-006, MIG-009 sous réserve de périmètres séparés. Sérialiser toute intervention sur prototype IPC.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

native_open_payload.rs, lib.rs raw_pdf_body, secure_export_worker.py, api/backend.ts. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Comparer bibliothèque, processus persistant et processus jetable sur buffers synthétiques de 491 octets, 25 et 50 Mio.

## 3. Périmètre et exclusions

Livrable limité à prototype IPC. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-005. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Banc hors application, lock propre et entrées synthétiques uniquement. Aucune promotion directe en production. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Mesurer copies, contention de la WebView, handshake, arrêt et reprise sur les trois systèmes.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, RUST du banc et PERF, comparaison PY et vérification indépendante des sorties éventuelles sur les trois systèmes. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Comparer les trois stratégies avec les mêmes octets. Injecter une longueur supérieure au tampon restant, puis une interruption après un segment et avant le reçu.

## 12. Non-régression et acceptation

- [ ] C1 · Publier p50/p95 et pic arbre par taille, checksum valide, trame coupée refusée, délai et annulation bornés, shell vivant après crash enfant.
- [ ] C2 · Valider ADR-002 ou amender le protocole et les dépendants.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Écarter la variante si absence de preuve ou incompatibilité. Soumettre une alternative et réviser les dépendants avant de les libérer. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Dépendances obligatoires : MIG-002, MIG-005, MIG-006
- Ordre actif : cette liste remplace aussi celle du §4. Vérifier les preuves héritées et les conditions du [plan](../../MIGRATION_PLAN.md).
- Parallélisable avec / conflits connus : MIG-008, MIG-009 sur bancs distincts. MIG-006 précède MIG-007.
- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si les budgets, l’isolation ou la terminaison de l’arbre ne sont pas démontrés, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · IPC et sûreté du processus

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Sur budgets de MIG-002, schéma de MIG-005 et opération réelle de MIG-006, comparer bibliothèque, worker jetable et persistant. Séparer coût synthétique et calcul. Relever copies et mémoire de tout l’arbre, latence de lecture derrière une tâche longue et réponse de la vue. Fournir au coordinateur la commande à rejouer avec l’OCR réel de MIG-017 avant gel du choix.
- [ ] A2 · Exécuter SAT de TEST_STRATEGY sur chaque cible. Soumettre les crédits, plafonds locaux, délais, recyclage et risque résiduel au mainteneur. Pour C2, remettre une recommandation motivée. Le mainteneur décide au rapprochement avant MIG-010. Une trame valide isolée ou un calcul simulé ne suffit pas.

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
