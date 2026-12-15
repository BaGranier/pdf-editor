# MIG-NNN — Titre observable

- Type : [audit / R&D / core / migration / QA / CI / packaging / documentation / integration]
- Lot : [numéro et domaine]
- Priorité : [P0 / P1 / P2]
- Complexité : [XS / S / M / L / XL]
- Risque : [faible / moyen / élevé / critique]
- Statut initial : BACKLOG
- Dépendances obligatoires : [IDs MIG-NNN séparés par des virgules ou —]
- Tickets impactés / ADR / contrats : [consommateurs] · [ADR applicables] · [contrat réservé]
- Parallélisable avec / conflits connus : [IDs possibles et fichiers exclusifs]
- Modèle recommandé : [Sol / Astra 6.3]
- Effort de raisonnement recommandé : [Medium / High / Extra High]
- Escalade : si [condition observable], [niveau supérieur ou arbitrage humain au maximum].
- Revue indépendante : obligatoire · [domaine de vérification]
- Agent / branche / worktree : non assigné

Le statut initial reste historique. Recopier les règles de lecture et les profils de TEST_STRATEGY.md, puis adapter chaque rubrique. Voir AGENTS.md pour les valeurs autorisées.

## 1. Contexte vérifié et références

Ancrer faits, symboles, versions, état historique et tests.

## 2. Objectif et comportement attendu

Décrire parcours nominal, échec et résultat observable.

## 3. Périmètre et exclusions

Borner les livrables et les exclusions.

## 4. Inspection préalable obligatoire

Relire Git, AGENTS, chemins, dépendances DONE, ADR et validation humaine.

## 5. Architecture et contraintes

Décrire interfaces, propriétaire, précondition de R&D, erreurs et limites.

## 6. UX, accessibilité et interactions

Préserver navigation, clavier, focus, états et messages ou motiver N/A.

## 7. Modèle, coordonnées et historique

Documenter unités, transformations, révisions et reprise ou motiver N/A.

## 8. Backend, intégrité et compatibilité

Décrire entrée, sortie, effets, bascule et idempotence ou motiver N/A.

## 9. Sécurité, licences et performances

Indiquer bornes, secrets, notices et métriques.

## 10. Ordre de travail et fichiers

Ordonner fichiers, tests et intégration.

## 11. Tests obligatoires

Lister profils et cas du ticket, commandes, plateformes et conditions N/A.

**Cas directeur obligatoire**

Décrire la fixture concrète, le geste ou la faute injectée et le résultat observable.

## 12. Non-régression et acceptation

Numéroter C1… les observations mesurables, témoins, erreurs et non-régression. Décrire la preuve réalisable à ce stade et le ticket de convergence pour les contrôles qui nécessitent d’autres modules.

## 13. Documentation, dette et retour arrière

Indiquer artefacts, arrêt, retour et suites.

## 14. Git, commits et intégration

Contrôler Git avant et après, commits séparés, revue et intégration autorisée.

## 15. Amendements de périmètre approuvés

Ajouter date, mandat et motif. Préciser les clauses remplacées, répéter les champs modifiés à l’identique et numéroter les critères supplémentaires A1… sans effacer le cahier initial. Distinguer accord documentaire, décision technique et autorisation d’exécution.

## 16. Journal d’exécution

Ajouter une entrée par tentative, sans effacer les précédentes.

- Date, agent, tentative, branche, worktree et SHA de départ —
- Prérequis intégrés, réservation, inspection et constats —
- Décisions, dérogations et écarts, lien ADR ou amendement —
- Implémentation, fichiers, contrats, compatibilité, sécurité et intégrité —
- Tests par couche (commande, environnement, nombre, résultat, code de sortie, preuve) —
- Mesures, protocole, référence, écarts et limites —
- QA manuelle, accessibilité et plateformes réellement couvertes —
- Chaque critère C1…, A1… et contrôle transversal, PASS / FAIL / NOT_RUN / BLOCKED / N/A motivé —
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
