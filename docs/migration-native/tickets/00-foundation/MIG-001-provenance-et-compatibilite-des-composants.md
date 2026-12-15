# MIG-001 — Provenance et compatibilité des composants

- Type : audit
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : —
- Tickets impactés / ADR / contrats : MIG-006, MIG-015 · ADR-005 · dossier légal
- Parallélisable avec / conflits connus : MIG-002, MIG-003, MIG-004 sous réserve de périmètres séparés. Sérialiser toute intervention sur dossier légal.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

LICENSE, scripts/redistribution.py, release-inventory.py, native_redistribution.py et LICENSE_REVIEW.md. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Comparer les deux archives 0.8.0, les en-têtes MuPDF, les sources embarquées, fonctionnalités, polices, langues, codecs et dépendances de build.

## 3. Périmètre et exclusions

Livrable limité à dossier légal. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de la décision de plan. Comparer les références du §1 à la base. Après visa humain, obtenir READY et réservation. Consigner les inconnues, sans engager de choix irréversible.

## 5. Architecture et contraintes

Dossier reproductible, contrôlé par une personne distincte des auteurs. Séparer preuves du build et déclarations amont. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Reconstituer la chaîne de preuve par OS, vérifier les obligations AGPL et les conditions du CRT.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, inventaire des sources et licence par option, reconstruction documentaire du graphe sur machine propre. Le contrôle des binaires après assemblage relève de MIG-704. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Retirer volontairement la notice d’une copie de test de l’inventaire et vérifier le motif bloquant. Comparer les composants activés avec et sans tesseract et docx-output.

## 12. Non-régression et acceptation

- [ ] C1 · Produire une ligne par artefact avec version, hash, licence, source correspondante, notice, décision et approbateur.
- [ ] C2 · Refuser un jeu témoin privé de notice ou de source.
- [ ] C3 · Toute ambiguïté suspend l’intégration du composant.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Retirer la proposition ou bloquer le paquet concerné sans toucher à la licence. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : High
- Escalade : si la portée d’une licence, d’un correctif ou des métadonnées reste indécidable, passer à Astra 6.3 Extra High.
- Revue indépendante : obligatoire · droits des composants

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Distinguer étude, intégration et redistribution pour chaque composant, y compris wrapper, moteur modifié, Extract, OCR, fontes, CRT et contrôleur hors ligne du biffage. Consigner triples, OS minimaux, variantes et hashes de départ communs à MIG-006 et MIG-020. Un inventaire de sources ne vaut pas contrôle du binaire.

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
