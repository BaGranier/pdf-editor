# MIG-011 — Façade TypeScript et adaptateur historique

- Type : migration
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-002, MIG-005, MIG-009
- Tickets impactés / ADR / contrats : MIG-012, MIG-016 · ADR-003 · façade TS et App.tsx
- Parallélisable avec / conflits connus : MIG-008, MIG-017, MIG-018 sous réserve de périmètres séparés. Sérialiser toute intervention sur façade TS et App.tsx.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

api/backendFetch.ts, api/backend.ts, hooks/useDocumentProcessing.ts, saving/exportRequest.ts, App.tsx. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Recenser tous les consommateurs, conserver le transport historique sous une seule façade.

## 3. Périmètre et exclusions

Livrable limité à façade TS et App.tsx. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-002, MIG-005, MIG-009. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Pas de modèle parallèle. L’adaptateur conserve les types et comportements visibles, avec annulation et refus des réponses tardives. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Mapper avertissements, statuts, flux et annulation. Offrir un double de test navigateur.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, WEB et DESK sur le mode historique, capacités futures simulées en tests de contrat avant MIG-012, doubles uniquement en complément. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Intercepter les requêtes des anciens clients, comparer multipart et réponses sur fixtures. Rejouer aussi un 422 detail structuré, une connexion refusée et un flux interrompu après une page.

## 12. Non-régression et acceptation

- [ ] C1 · Tests de chaque client A01–A13, y compris resolve sans appel UI connu.
- [ ] C2 · Zéro fetch métier direct hors adaptateur.
- [ ] C3 · Vérifier rejet des réponses périmées, erreurs et marqueurs sécurisés, aucune bascule à chaud.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Désactiver le choix expérimental avant requête et restaurer l’adaptateur validé. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Dépendances obligatoires : MIG-001, MIG-002, MIG-009
- Ordre actif : cette liste remplace aussi celle du §4. Vérifier les preuves héritées et les conditions du [plan](../../MIGRATION_PLAN.md).
- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si l’historique ne permet pas de borner ou de signaler un effet incertain, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · compatibilité frontend et effets disque

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Après arbitrage B3, préserver le navigateur et prouver la neutralité du profil desktop historique. Distinguer ready historique avec URL et natif sans URL. Sur perte de réponse après copie secondaire, annulation du dialogue ou dépassement des 25 Mio, ne jamais affirmer qu’aucun fichier n’existe. Afficher l’effet incertain, conserver dirty et empêcher le rejeu.
- [ ] A2 · Tester le contrat MIG-005 sur les trois entrées OCR/conversion et les caches par moteur, build, génération, source, édition et fonte. Aucun accusé durable pour un simple téléchargement. Avant MIG-012, DESK historique et doubles de contrat uniquement.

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
