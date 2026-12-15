# MIG-803 — Séparation définitive QA et chaîne produit

- Type : CI
- Lot : 08-retirement
- Priorité : P0
- Complexité : L
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-802
- Tickets impactés / ADR / contrats : MIG-809 · ADR-005 · CI et nettoyage
- Parallélisable avec / conflits connus : aucun binôme proposé par défaut. Sérialiser toute intervention sur CI et nettoyage.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

ci.yml, desktop.yml, qa-browser.yml, scripts/run-qa.py, pdf-engine.spec et apps/desktop/package.json. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Sortir les vestiges du packaging historique, préserver le comparateur Python figé en QA, isoler les environnements et maintenir Playwright sur doubles ou référence.

## 3. Périmètre et exclusions

Livrable limité à CI et nettoyage. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-802. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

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
2. Supprimer seulement les dépendances devenues inutiles. Si la référence est déplacée, adapter le contrôle de couverture de check.py vers la référence figée sans perdre de lignes.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC et CI complète des chemins touchés, plus un essai négatif isolé par contrôle nouveau. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Désactiver le job Python de comparaison dans un essai isolé de build produit, puis le rétablir. Vérifier indépendance des artefacts et conservation de la qualification QA.

## 12. Non-régression et acceptation

- [ ] C1 · Build produit et lancement hors ligne sans environnement Python de service.
- [ ] C2 · Job de référence distinct toujours vert.
- [ ] C3 · Un fichier Python ou un lancement de service réintroduit dans le package fait échouer la CI.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Conserver la dernière matrice qualifiée et rendre l’échec bloquant, sans désactiver le contrôle historique. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si un outil QA entre dans le graphe du produit, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · CI et isolement de la référence

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Démontrer deux jobs isolés. Le job produit ne peut importer la référence, le job QA conserve les témoins historiques. Injecter une dépendance Python indirecte dans une copie du paquet et vérifier le refus avant toute livraison.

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
