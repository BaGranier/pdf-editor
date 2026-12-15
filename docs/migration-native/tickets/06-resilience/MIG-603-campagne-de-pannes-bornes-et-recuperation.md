# MIG-603 — Campagne de pannes, bornes et récupération

- Type : QA
- Lot : 06-resilience
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-601, MIG-602
- Tickets impactés / ADR / contrats : MIG-609 · ADR-002, ADR-004, ADR-005 · banc résilience
- Parallélisable avec / conflits connus : aucun binôme proposé par défaut. Sérialiser toute intervention sur banc résilience.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

linux_backend.rs, windows_job.rs, windows_temp.rs, tests/test_robustness.py et scripts/editor-robustness-fixtures.py. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Injecter crash, arrêt du shell, timeout, flux invalide, fichier verrouillé, quota, manque de place et fermeture rapide à chaque stade.

## 3. Périmètre et exclusions

Livrable limité à banc résilience. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-601, MIG-602. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Banc indépendant du moteur testé. Conserver un témoin positif, un négatif et une copie de travail jetable par essai. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Contrôler ACL et permissions IPC.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, HARNESS et DESK, tests de panne et contrôle indépendant manuel sur chaque cible, CI et PKG pour les campagnes installées. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Tuer un worker après transfert complet mais avant vérification. Vérifier les autres sessions, puis un redémarrage pendant que le bail d’une autre instance reste actif.

## 12. Non-régression et acceptation

- [ ] C1 · Zéro source corrompue, zéro écriture rejouée ou enfant survivant, purge limitée aux sessions mortes, reprise du bon snapshot.
- [ ] C2 · Comparer journaux nettoyés et état du répertoire au redémarrage sur chaque OS.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Suspendre le chemin douteux, isoler les sorties, contrôler les sources et remonter chaque anomalie de sûreté. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Dépendances obligatoires : MIG-509, MIG-601, MIG-602
- Ordre actif : cette liste remplace aussi celle du §4. Vérifier les preuves héritées et les conditions du [plan](../../MIGRATION_PLAN.md).
- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : High
- Escalade : si une course produit un enfant survivant, une fuite ou un état ambigu, passer à Astra 6.3 Extra High.
- Revue indépendante : obligatoire · résilience et reprise

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Après G05, MIG-601 et MIG-602, rejouer SAT, TX et EXP sur produit complet. Combiner OCR, index, sauvegarde et fermeture avec 1/8/9 documents, panne disque et arrêt de la vue. Vérifier bornes de tout l’arbre et absence de traces sensibles après récupération.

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
