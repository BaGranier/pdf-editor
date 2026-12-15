# MIG-013 — Contrôles continus sur le graphe Rust

- Type : CI
- Lot : 00-foundation
- Priorité : P0
- Complexité : M
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-010
- Tickets impactés / ADR / contrats : MIG-014, MIG-015 · ADR-005 · workflows et filtres CI
- Parallélisable avec / conflits connus : MIG-012 sous réserve de périmètres séparés. Sérialiser toute intervention sur workflows et filtres CI.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

.github/workflows/ci.yml, desktop.yml, qa-browser.yml et scripts/desktop-check.py. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Étendre les déclencheurs au Core, contrats, worker et ressources.

## 3. Périmètre et exclusions

Livrable limité à workflows et filtres CI. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-010. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Jobs séparés, droits de lecture par défaut, caches par lock et cible. Aucun pipeline de publication. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Épingler les outils, conserver tests historiques, ajouter fmt, Clippy, tests, audit de dépendances, compilation par OS et artefacts.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC et CI des chemins touchés avec sonde Core sans UI. Le pilote réel est livré par MIG-014. Tester les workflows existants, plus un essai négatif isolé par contrôle nouveau. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Sur branche de test locale exécuter les vérifications reproduisant une source générée obsolète et un warning Clippy. Conserver la preuve des échecs sans livrer les mutations.

## 12. Non-régression et acceptation

- [ ] C1 · Prouver sur runners réels qu’une dérive de schéma, un test rouge et une dépendance interdite bloquent.
- [ ] C2 · Un changement Core seul déclenche les contrôles.
- [ ] C3 · Aucun secret ou binaire produit publié.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Conserver la dernière matrice qualifiée et rendre l’échec bloquant, sans désactiver le contrôle historique. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si une cible manque ou le workflow peut être contourné par un filtre, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · CI multiplateforme

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Identifier pour chaque OS le runner autorisé et la preuve de déclenchement sur le SHA testé. Une répétition locale ou un job ignoré ne valide pas la CI. Tester les filtres par changement isolé. Aucun push implicite pour obtenir cette preuve.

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
