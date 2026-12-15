# MIG-002 — Référence desktop et budgets reproductibles

- Type : QA
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : —
- Tickets impactés / ADR / contrats : MIG-010, MIG-011 · ADR-002, ADR-005 · mesures de référence
- Parallélisable avec / conflits connus : MIG-001, MIG-003, MIG-004 sous réserve de périmètres séparés. Sérialiser toute intervention sur mesures de référence.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

experiments/migration-native/baseline.py, scripts/measure-native-open.mjs, windows-qa-performance.ps1, BENCHMARKS.md. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Rejouer les séries HTTP puis mesurer de l’exécutable installé à la première page et à la sauvegarde, avec 1, 8 et 9 documents.

## 3. Périmètre et exclusions

Livrable limité à mesures de référence. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de la décision de plan. Comparer les références du §1 à la base. Après visa humain, obtenir READY et réservation. Consigner les inconnues, sans engager de choix irréversible.

## 5. Architecture et contraintes

Tester la référence à code constant sans télémétrie, sur stockage local et alimentation stable. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

## 6. UX, accessibilité et interactions

Rejouer le parcours touché au clavier, focus avant et après erreur, annulation et retour au document, messages FR/EN et absence de blocage. Aucune refonte.

## 7. Modèle, coordonnées et historique

N/A pour une mutation d’état, les données du banc ou du dossier sont des entrées en lecture seule.

## 8. Backend, intégrité et compatibilité

N/A pour une écriture produit. Ne modifier ni originaux ni décisions de distribution. Conserver la référence exploitable indépendamment du candidat.

## 9. Sécurité, licences et performances

Utiliser les fixtures autorisées, éviter contenu, chemins et secrets dans les traces. Consigner charge et limites applicables. Aucune dépendance majeure sans accord et fiche de redistribution préalable.

## 10. Ordre de travail et fichiers

1. Établir le témoin et le cas limite du §12 depuis les références du §1.
2. Séparer lecture, copie, rendu, worker et disque. Réserver un hôte comparable par cible.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, PERF, WEB, PY et DESK sur la référence disponible avec instrumentation historique, indépendamment du futur pilote MIG-014, avec mesures brutes. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Sur les scans, isoler démarrage du worker et traitement par page. Relever séparément 250 pages légères, 250 pages enrichies, huit documents et première peinture stable.

## 12. Non-régression et acceptation

- [ ] C1 · Joindre séries brutes, build et charges, médiane, p95, CPU, RSS privée et totale, pic et repos, taille disque et installateur.
- [ ] C2 · Aucun budget approuvé sur échantillon manquant.
- [ ] C3 · Arbitrer séparément les cibles sans distribution historique.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Écarter une série contaminée, conserver le relevé et répéter sur hôte comparable. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si l’absence de paquet comparable ou l’instabilité change le protocole de référence, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · mesure desktop

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Avant A/B, figer avec le mainteneur hôtes, profils, plafond de dispersion A/A et marges métier par opération. Appliquer les trois campagnes de BENCHMARKS avec séries brutes, maximum, refus et arbre complet. DESK historique, sans attendre MIG-014. Sur hôte ou référence manquant, bloquer la cible et soumettre l’alternative.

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
