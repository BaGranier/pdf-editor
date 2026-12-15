# MIG-010 — Core interne et adaptateur borné

- Type : core
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-002, MIG-005, MIG-007, MIG-008, MIG-009
- Tickets impactés / ADR / contrats : MIG-012, MIG-013 · ADR-001, ADR-003 · workspace Cargo et interface Engine
- Parallélisable avec / conflits connus : MIG-016 sous réserve de périmètres séparés. Sérialiser toute intervention sur workspace Cargo et interface Engine.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

NATIVE_API.md, src-tauri/Cargo.toml, app/main.py read_source_pdf. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Créer le workspace minimal et le Core testable sans GUI. Le worker réel est réservé à MIG-012, prévoir une sonde CLI indépendante pour le comparateur.

## 3. Périmètre et exclusions

Livrable limité à workspace Cargo et interface Engine. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-002, MIG-005, MIG-007, MIG-008, MIG-009. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Aucune dépendance Tauri, React ou réseau dans le Core. Isoler unsafe et générer les frontières de types. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

## 6. UX, accessibilité et interactions

N/A pour la modification d’interface, ce livrable reste hors UI. Vérifier les effets consommés par les clients sans retoucher leur présentation.

## 7. Modèle, coordonnées et historique

Garder l’instantané React et ses révisions par document, undo/redo et dirty après échec. Contrôler les occurrences du plan, jamais une coordonnée CSS persistée. Tester aussi la fermeture pendant une réponse.

## 8. Backend, intégrité et compatibilité

Choisir la capacité avant la requête entière. Contrôler réponses tardives, préservation des sources et erreurs historiques. Aucune publication partielle, aucun second enregistrement après échec ambigu.

## 9. Sécurité, licences et performances

Utiliser les fixtures autorisées, éviter contenu, chemins et secrets dans les traces. Consigner charge et limites applicables. Aucune dépendance majeure sans accord et fiche de redistribution préalable.

## 10. Ordre de travail et fichiers

1. Établir le témoin et le cas limite du §12 depuis les références du §1.
2. Générer les types, isoler le moteur et ses erreurs, gérer tailles, contexte, buffers et libérations. Brancher le comparateur en CLI de test.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, RUST avec erreurs FFI et HARNESS sur ouverture, lecture et fermeture. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Charger pdf-small-1-page.pdf et pdf-corrupted.pdf successivement puis le premier à nouveau dans le banc. Vérifier absence de ressource du cas rejeté.

## 12. Non-régression et acceptation

- [ ] C1 · Une commande Cargo sans Tauri ouvre les fixtures, rejette les invalides et restitue les erreurs typées.
- [ ] C2 · Vérifier génération sans dérive, absence de types C publics, destruction répétée et absence de serveur.
- [ ] C3 · Publication désactivée.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Conserver le chemin historique, neutraliser la capacité native et bloquer ses consommateurs. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Dépendances obligatoires : MIG-007, MIG-008, MIG-009, MIG-017, MIG-018, MIG-020
- Ordre actif : cette liste remplace aussi celle du §4. Vérifier les preuves héritées et les conditions du [plan](../../MIGRATION_PLAN.md).
- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si le gel d’une ABI ou d’un contrôleur d’intégrité laisse un risque non couvert, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · architecture et FFI

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Exiger la décision intermédiaire du plan et réconcilier variantes MIG-006/MIG-020, sûreté MIG-008 et writers MIG-017/MIG-018. Réutiliser contrat MIG-005 et budgets MIG-002 intégrés transitivement. Restreindre l’adaptateur à la liste admise et désactiver toute primitive sans preuve.
- [ ] A2 · HARNESS sur CLI et types régénérés à l’identique. Les contrôles React du cahier initial sont sans objet sur ce Core sans GUI. Les essais du worker et de la vue restent obligatoires en MIG-012 et MIG-014.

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
