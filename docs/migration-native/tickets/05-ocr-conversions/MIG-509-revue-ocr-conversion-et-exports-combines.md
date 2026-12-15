# MIG-509 — Revue OCR, conversion et exports combinés

- Type : integration
- Lot : 05-ocr-conversions
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-503, MIG-504, MIG-506, MIG-409
- Tickets impactés / ADR / contrats : MIG-601, MIG-602 · ADR-001 à ADR-005 · revue G05
- Parallélisable avec / conflits connus : aucun binôme proposé par défaut. Sérialiser toute intervention sur revue G05.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

hooks/useDocumentProcessing.ts, ocr.spec.ts, conversion.spec.ts, TEST_STRATEGY.md. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Raccorder les capacités de conversion et OCR à la façade commune et vérifier le partage avec l’index.

## 3. Périmètre et exclusions

Livrable limité à revue G05. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-503, MIG-504, MIG-506, MIG-409. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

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
2. Rejouer les fonctions sur copies biffées, protégées et documents non enregistrés.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, CI, HARNESS, DESK et PERF du lot, PKG dès que la distribution est affectée, revue manuelle croisée. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Ajouter du texte sans sauvegarder, comparer fichier actif et export rouvert comme entrées OCR. Les différences observées doivent suivre useDocumentProcessing.ts et ne pas doubler les edits.

## 12. Non-régression et acceptation

- [ ] C1 · Chaque mode de A11–A12 donne un artefact lisible hors ligne ou le refus attendu.
- [ ] C2 · Expliciter si l’entrée est le fichier ou le plan composé, sans fuite de brouillon ni réapparition d’un secret expurgé.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Prononcer NO-GO, bloquer les descendants, rétablir le dernier profil qualifié et ouvrir les corrections sans réécriture Git. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : High
- Escalade : si une conversion réintroduit un secret ou se trompe de source, passer à Astra 6.3 Extra High.
- Revue indépendante : obligatoire · revue G05 et confidentialité

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Séparer assemblage et revue tierce sur l’état incluant G04. Tester avec sentinelle source active, plan composé et copie expurgée vérifiée rouverte. Vérifier l’avertissement ou refus approuvé pour zones en attente et l’absence de reçu durable pour une simple demande de téléchargement.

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
