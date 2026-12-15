# MIG-019 — Revue des fondations

- Type : integration
- Lot : 00-foundation
- Priorité : P0
- Complexité : M
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-014, MIG-015, MIG-016, MIG-017, MIG-018
- Tickets impactés / ADR / contrats : MIG-101, MIG-102 · ADR-001 à ADR-005 · revue G00
- Parallélisable avec / conflits connus : aucun binôme proposé par défaut. Sérialiser toute intervention sur revue G00.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

ADR-001 à ADR-005, TICKET_REGISTRY.md, scripts/desktop-check.py. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Rejouer le parcours historique et la sonde native sur le commit intégré.

## 3. Périmètre et exclusions

Livrable limité à revue G00. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-014, MIG-015, MIG-016, MIG-017, MIG-018. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Revue sur le commit intégré. Comparer les résultats aux critères de chaque prédécesseur et aux ADR en vigueur. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

## 6. UX, accessibilité et interactions

Rejouer le parcours touché au clavier, focus avant et après erreur, annulation et retour au document, messages FR/EN et absence de blocage. Aucune refonte.

## 7. Modèle, coordonnées et historique

Garder l’instantané React et ses révisions par document, undo/redo et dirty après échec. Contrôler les occurrences du plan, jamais une coordonnée CSS persistée. Tester aussi la fermeture pendant une réponse.

## 8. Backend, intégrité et compatibilité

Choisir la capacité avant la requête entière. Contrôler réponses tardives, préservation des sources et erreurs historiques. Aucune publication partielle, aucun second enregistrement après échec ambigu.

## 9. Sécurité, licences et performances

Utiliser les fixtures autorisées, éviter contenu, chemins et secrets dans les traces. Consigner charge et limites applicables. Aucune dépendance majeure sans accord et fiche de redistribution préalable.

## 10. Ordre de travail et fichiers

1. Établir le témoin et le cas limite du §12 depuis les références du §1.
2. Consolider preuves des choix, contrats, licences, baselines, pilotes, défauts et CI.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, CI, HARNESS, DESK et PERF du lot, PKG dès que la distribution est affectée, revue manuelle croisée. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Assembler un dossier de preuve sans décision de licence dans un essai du contrôle. La revue doit rester NO-GO même si toute la CI est verte.

## 12. Non-régression et acceptation

- [ ] C1 · Acter GO uniquement si chaque ticket amont est intégré et chaque ADR décidé, avec rollback et plafonds reproduits.
- [ ] C2 · Exiger un amendement sur chaque hypothèse infirmée avant les lots consommateurs.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Prononcer NO-GO, bloquer les descendants, rétablir le dernier profil qualifié et ouvrir les corrections sans réécriture Git. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Dépendances obligatoires : MIG-014, MIG-015, MIG-016
- Ordre actif : cette liste remplace aussi celle du §4. Vérifier les preuves héritées et les conditions du [plan](../../MIGRATION_PLAN.md).
- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si une preuve sur binaire, une décision ou un profil manque, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · revue G00 et distribution

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Vérifier sur les SHA intégrés le rapprochement de MIG-007 avec MIG-017, les writers avec MIG-008, les profils MIG-015 avec le pilote MIG-014 et l’association au démarrage puis en seconde instance. Contrôler lot mixte, une ouverture par entrée, aucun enfant obsolète. Rejouer les références affectées par MIG-016. Toute absence sur une cible suspend G00.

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
