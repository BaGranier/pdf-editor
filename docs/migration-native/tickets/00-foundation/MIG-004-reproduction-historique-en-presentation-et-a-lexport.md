# MIG-004 — Reproduction historique en présentation et à l’export

- Type : audit
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : —
- Tickets impactés / ADR / contrats : MIG-016 · ADR-003, ADR-004 · traces historiques
- Parallélisable avec / conflits connus : MIG-001, MIG-002, MIG-003 sous réserve de périmètres séparés. Sérialiser toute intervention sur traces historiques.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

App.tsx PdfPageCanvas, PdfEditLayer.tsx, saving/exportPayload.ts, test_watermark_export.py, search-watermark.spec.ts. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Rejouer H1 à H4 sur la base et la version installée disponible.

## 3. Périmètre et exclusions

Livrable limité à traces historiques. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de la décision de plan. Comparer les références du §1 à la base. Après visa humain, obtenir READY et réservation. Consigner les inconnues, sans engager de choix irréversible.

## 5. Architecture et contraintes

Distinguer historique reproduit, scénario non testé et régression native. Ne jamais corriger sur une supposition. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Comparer actif et page importée, aperçu et validation, pavage, modes, aller-retour plein écran, transport et PDF rouvert.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, WEB, PY et DESK avec matrice H1–H4, captures et inspection de sortie. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Commencer par search-watermark.spec.ts et EXPORT-PRESENTATION-003-4. Ajouter à la recette une page importée B dans A et comparer sa zone pending avant et pendant plusieurs changements de page.

## 12. Non-régression et acceptation

- [ ] C1 · Joindre plans expurgés, traces par étape, captures pixels, versions et résultat par combinaison.
- [ ] C2 · Distinguer panne HTTP, filtrage des edits, swap de frame et contenu final.
- [ ] C3 · Pour chaque anomalie, classification reproduite ou non et décision de suivi.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Isoler le cas minimal et revenir au scénario historique sur copie, créer un amendement avant changement de contrat. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si une frame révèle une zone sensible ou écran et export divergent sans cause isolée, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · QA de présentation

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Sur la référence figée, distinguer H1–H4 avec page étrangère, A08 → UI → A10 et A09 séparé. Conserver les zones attendues sur les frames avant, pendant et après swap, puis rouvrir le fichier. DESK historique sur créneau isolé. Aucune correction dans cette étude.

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
