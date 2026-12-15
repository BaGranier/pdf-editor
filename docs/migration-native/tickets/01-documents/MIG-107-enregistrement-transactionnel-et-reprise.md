# MIG-107 — Enregistrement transactionnel et reprise

- Type : migration
- Lot : 01-documents
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-106
- Tickets impactés / ADR / contrats : MIG-109 · ADR-002, ADR-003, ADR-004 · shell sauvegarde et App.tsx
- Parallélisable avec / conflits connus : MIG-108 sous réserve de périmètres séparés. Sérialiser toute intervention sur shell sauvegarde et App.tsx.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

App.tsx generatePdfForDocument, saving/destination.ts, lib.rs save_pdf_as et write_pdf_atomically, save-editing.spec.ts. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Relier l’artefact validé aux dialogues, distinguer source et destination enregistrée, limiter les copies et réconcilier un accusé perdu.

## 3. Périmètre et exclusions

Livrable limité à shell sauvegarde et App.tsx. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-106. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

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
2. Conserver le mode navigateur et la copie optionnelle historique.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, RUST, WEB, DESK et PERF, panne injectée aux frontières et contrôle manuel des dialogues concernés. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Injecter une perte d’accusé juste après remplacement et une frappe pendant l’enregistrement précédent. Le fichier contient une seule version complète et la frappe reste dirty.

## 12. Non-régression et acceptation

- [ ] C1 · Injecter disque plein, destination verrouillée, alias, annulation et rupture avant/après rename.
- [ ] C2 · Première sauvegarde distincte, aucun second commit, copie contrôlée sur disque, dirty conservé si édition concurrente.
- [ ] C3 · Tester 25 Mio ±1.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Geler les écritures ambiguës, réconcilier le reçu et redémarrer proprement. Choisir la version précédente pour la prochaine opération seulement. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si l’identité physique, la durabilité ou le résultat d’un remplacement reste incertain, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · transactions disque

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Appliquer TX de TEST_STRATEGY aux deux effets et la politique MIG-100. Séparer lecture et écriture par session, fenêtre et destination. Tester collisions de deux onglets, aliases physiques, casse, extension, remplacement externe, manque d’espace et révocation. Sérialiser, journaliser durablement avant rename et refuser tout support non qualifié.
- [ ] A2 · Couper après remplacement de la révision 8, saisir 9 dans la variante avec accusé perdu, redémarrer. Une seule copie au hash de 8, original intact et 9 encore sale si récupérable. En cas de divergence conserver CommitUnknown et interdire tout rejeu. Aucun secret ou contenu dans le journal.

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
