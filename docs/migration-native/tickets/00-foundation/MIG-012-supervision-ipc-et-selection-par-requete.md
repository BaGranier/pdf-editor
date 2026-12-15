# MIG-012 — Supervision, IPC et sélection par requête

- Type : core
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-010, MIG-011
- Tickets impactés / ADR / contrats : MIG-014, MIG-015 · ADR-002, ADR-003, ADR-004 · commandes Tauri et worker
- Parallélisable avec / conflits connus : MIG-013 sous réserve de périmètres séparés. Sérialiser toute intervention sur commandes Tauri et worker.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

lib.rs BackendRuntime, linux_backend.rs, windows_job.rs, desktop/files.ts. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Implémenter handshake versionné, enveloppes et segments bornés, file, annulation et fin de session.

## 3. Périmètre et exclusions

Livrable limité à commandes Tauri et worker. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-010, MIG-011. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Le shell détient chemins et destinations. Authentifier la fenêtre, borner la trame, séparer calcul et engagement disque. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Figer le moteur pour la requête entière, capacités par défaut fermées. Interdire chemins libres.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, RUST, WEB, DESK et PERF, panne injectée aux frontières et contrôle manuel des dialogues concernés. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Après arrêt forcé du premier enfant envoyer un événement de sa génération pendant le calcul suivant. Vérifier absence de mise à jour UI ou de publication tardive.

## 12. Non-régression et acceptation

- [ ] C1 · Tester ping réel, corps coupé, entier hors limite, double réponse, EOF, interruption et rejeu interdit.
- [ ] C2 · Redémarrage avec nouvelle génération et invalidation des identifiants.
- [ ] C3 · Le mode historique seul reste fonctionnel.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Geler les écritures ambiguës, réconcilier le reçu et redémarrer proprement. Choisir la version précédente pour la prochaine opération seulement. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si la vue peut élargir ses droits ou une panne rend un effet ambigu, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · supervision, IPC et ACL

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Séparer trois commits testables avec une commande et une faute chacun. Décodage borné et désordre, supervision et saturation, puis sélection et droits de la vue. Rejouer SAT avec worker et HARNESS réels. Vérifier capacités Tauri explicites et appelant Rust, jetons distincts, session et fenêtre. Aucune publication arbitraire sous un reçu antérieur.
- [ ] A2 · Tester ready natif sans URL, désactivation par défaut et coexistence isolée. Après crash, invalider génération, files et dérivés. Réenregistrer uniquement depuis octets immuables vérifiés ou demander réouverture. Conserver reçus et brouillons admissibles. Tester recyclage après secret et arrêt de tous les descendants.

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
