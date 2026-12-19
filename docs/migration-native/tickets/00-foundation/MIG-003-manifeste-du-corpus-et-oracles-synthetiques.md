# MIG-003 — Manifeste du corpus et oracles synthétiques

- Type : QA
- Lot : 00-foundation
- Priorité : P0
- Complexité : M
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : —
- Tickets impactés / ADR / contrats : MIG-006, MIG-009 · ADR-003 · corpus
- Parallélisable avec / conflits connus : MIG-001, MIG-002, MIG-004 sous réserve de périmètres séparés. Sérialiser toute intervention sur corpus.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

apps/web/e2e/fixtures, scripts/generate-qa-pdfs.py, prepare-qa-assets.py, tests/test_tagged_redaction_copy.py. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Indexer les fichiers suivis et leurs générateurs.

## 3. Périmètre et exclusions

Livrable limité à corpus. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de la décision de plan. Comparer les références du §1 à la base. Après visa humain, obtenir READY et réservation. Consigner les inconnues, sans engager de choix irréversible.

## 5. Architecture et contraintes

Contrat et exemples contrôlés hors produit. Préserver une référence en lecture seule et des cas volontairement divergents. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Ajouter petits cas de boîtes décalées, scripts multilingues, signatures factices, pièces jointes, corruption et révisions. Générer la charge lourde hors Git.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC et validation positive et négative des jeux de données ou du schéma, PY sur les oracles utilisés. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Inclure un PDF volontairement tronqué dont le résultat attendu est un refus. Un générateur indisponible doit empêcher de déclarer son cas reproductible.

## 12. Non-régression et acceptation

- [ ] C1 · Deux générations dans des répertoires neufs donnent les mêmes attentes sémantiques.
- [ ] C2 · Contrôler SHA des entrées figées, provenance, licences, refus attendus et témoins positifs et négatifs par page.
- [ ] C3 · Aucun document privé.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Geler la référence précédente et invalider les résultats dérivés de toute entrée incorrecte. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si l’héritage des objets ou l’indépendance d’un oracle est ambigu, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · oracles PDF

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Compléter les 34 hashes avec les témoins non vides GREF de TEST_STRATEGY, dont pdf-links-layout, pdf-acroform et le cas combiné. Publier le manifeste attendu par occurrence et vérifier qu’une annotation supprimée à rendu constant est détectée. Inclure aussi droits, annulation et sentinelles d’expurgation.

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

### 19 décembre 2026 · verdict du mainteneur

Le mainteneur du projet, relecteur indépendant désigné à la réservation, a confirmé avoir relu MIG-003 et a validé le ticket dans la session de coordination. Le verdict porte sur la réalisation `d0ded97ba2e443a9ce78622a0f931a85df0d492b` et le rapport `1271d8091b49a0bd450c8e421be009d6170988df`. Codex consigne ce verdict en tant que coordinateur.

- **Preuves de revue.** Les résultats pour C1, C2, C3 et A1, les cinq tests ignorés et les limites sont consignés au §16. Le mainteneur a communiqué son verdict. Aucun rejeu indépendant supplémentaire n’a été communiqué.
- **Contre-vérifications du coordinateur.** Continuité Git, ascendance du plan et du raccordement, contrôles DOC, 48 empreintes figées du manifeste et diff du périmètre au code 0 sur Linux x86_64 WSL2. `git rev-parse --verify --quiet refs/heads/main` retourne 1 dans ce clone.
- **Décision de branche.** Le mainteneur demande de poursuivre sur la branche de migration, sans fusion sur `main`. Les preuves restent sur la branche de session `agent/20261216T213020267043Z`. La branche centrale du chantier est `migration/python-to-native`. Cette décision porte sur la destination des travaux.
- **Statut.** `VALIDATED` dans le registre. La comparaison pré-intégration avec `main` reste à obtenir du dépôt de référence. L’intégration des commits de réalisation et de rapport, la vérification des SHA intégrés et le passage à `DONE` suivent ce contrôle. Aucun push.
