# MIG-006 — Ouverture, composition et écriture MuPDF-rs

- Type : R&D
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-001, MIG-003
- Tickets impactés / ADR / contrats : MIG-008, MIG-017, MIG-018 · ADR-001, ADR-002, ADR-005 · prototype moteur
- Parallélisable avec / conflits connus : MIG-007, MIG-009 sous réserve de périmètres séparés. Sérialiser toute intervention sur prototype moteur.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

NATIVE_API.md, Cargo.toml de src-tauri et tests/test_export_organize.py. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Épingler séparément crate et sys, prouver le moteur réellement lié.

## 3. Périmètre et exclusions

Livrable limité à prototype moteur. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-001, MIG-003. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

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
2. Construire hors application avec et sans options retenues. Dupliquer, tourner, greffer une page, sauver en mémoire puis rouvrir.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, RUST du banc et PERF, comparaison PY et vérification indépendante des sorties éventuelles sur les trois systèmes. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Cas directeur sur pdf-landscape-portrait.pdf. Dupliquer une page, tourner seulement la seconde occurrence puis comparer les deux boîtes et leurs identités dans le fichier sérialisé.

## 12. Non-régression et acceptation

- [ ] C1 · Sur chaque cible, consigner toolchain, ABI, features, temps et taille.
- [ ] C2 · Vérifier deux xref distincts après duplication, ordre, CropBox, texte, lien, empreinte source et refus d’un fichier invalide avec un deuxième lecteur.
- [ ] C3 · Arbitrer un échec avant le Core.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Écarter la variante si absence de preuve ou incompatibilité. Soumettre une alternative et réviser les dépendants avant de les libérer. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Parallélisable avec / conflits connus : MIG-020, MIG-009 sur bancs distincts. MIG-006 précède MIG-007.
- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si la copie exige un accès privé, une seconde ABI ou perd un objet, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · greffe PDF et ABI

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Le cas de pages vides du §11 contrôle seulement les boîtes et les identités. Appliquer C2 sur les témoins non vides GREF. Comparer la greffe simple à une voie de conservation ou reconstruction explicite, catalogue intact puis extraction, fusion A2/B1/A2, rotation et cible supprimée. Inventaire par occurrence avant/après, rendu et second lecteur obligatoires.
- [ ] A2 · Exposer les pertes de /Annots et /Group et prouver le traitement des notes, widgets, apparences, destinations et ressources partagées. Refuser avant sortie tout cas ambigu. Fournir une opération chronométrable à MIG-007 et la matrice des appels à MIG-008. Sans voie viable pour la parité, bloquer MIG-010.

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
