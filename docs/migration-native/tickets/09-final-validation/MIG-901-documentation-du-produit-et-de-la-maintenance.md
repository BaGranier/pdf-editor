# MIG-901 — Documentation du produit et de la maintenance

- Type : documentation
- Lot : 09-final-validation
- Priorité : P1
- Complexité : M
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-809
- Tickets impactés / ADR / contrats : MIG-902 · ADR-005 · guides et index
- Parallélisable avec / conflits connus : aucun binôme proposé par défaut. Sérialiser toute intervention sur guides et index.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

README.md, docs/architecture/DESKTOP.md, docs/getting-started/DEVELOPMENT.md, docs/user et docs/product/TECHNICAL_DEBT.md. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Actualiser architecture, build hors ligne, diagnostic, restauration, limites de rendu et signatures, différences des conversions et usage navigateur QA.

## 3. Périmètre et exclusions

Livrable limité à guides et index. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-809. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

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
2. Distinguer dossiers de qualification historiques.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, inventaire et reconstruction ou relecture des guides sur machine propre. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Faire suivre les guides de reprise et d’installation à un relecteur sur profil neuf. Vérifier la distinction entre téléchargement navigateur, Save et copie expurgée.

## 12. Non-régression et acceptation

- [ ] C1 · Rejouer les guides depuis un clone vierge et une machine utilisateur, vérifier liens, versions et commandes.
- [ ] C2 · Aucun prérequis Python utilisateur, promesse de fidélité absolue ni annonce de release.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Retirer la proposition ou bloquer le paquet concerné sans toucher à la licence. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : Medium
- Escalade : si un guide est embarqué ou une instruction modifie le produit, passer à Sol High puis à Astra 6.3 High si le périmètre change.
- Revue indépendante : obligatoire · guides et reproductibilité

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Travailler en parallèle de MIG-902 seulement sur guides externes à la construction. Comparer les entrées et empreintes à MIG-809. En cas d’impact, suspendre, rétablir l’ordre puis reconstruire et rejouer la campagne.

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
