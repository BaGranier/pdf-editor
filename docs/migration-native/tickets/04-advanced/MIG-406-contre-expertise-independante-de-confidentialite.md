# MIG-406 — Contre-expertise indépendante de confidentialité

- Type : QA
- Lot : 04-advanced
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-405
- Tickets impactés / ADR / contrats : MIG-409 · ADR-002, ADR-004, ADR-005 · oracle indépendant de sécurité
- Parallélisable avec / conflits connus : aucun binôme proposé par défaut. Sérialiser toute intervention sur oracle indépendant de sécurité.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

test_secure_redaction.py, test_tagged_redaction_copy.py, search-watermark.spec.ts, lib.rs verify_written_pdf. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Contrôler sorties en mémoire et sur disque avec parser non MuPDF, rendu, OCR et inspection du graphe exhaustif, révisions et temporaires.

## 3. Périmètre et exclusions

Livrable limité à oracle indépendant de sécurité. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-405. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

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
2. Altérer un fichier après calcul. Auditer séparation masque et expurgation.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, HARNESS et DESK, tests de panne et contrôle indépendant manuel sur chaque cible, CI et PKG pour les campagnes installées. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Réintroduire uniquement dans une copie de test un secret fictif dans un flux isolé et une révision antérieure. Le contrôle doit détecter les deux sans s’appuyer sur la recherche UI.

## 12. Non-régression et acceptation

- [ ] C1 · Le banc détecte chaque fuite injectée, y compris ressource non référencée et texte alternatif.
- [ ] C2 · Aucun secret fictif récupérable sur copie validée, aucune source altérée.
- [ ] C3 · Échec de contrôle ou reçu absent interdit toute validation.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Suspendre le chemin douteux, isoler les sorties, contrôler les sources et remonter chaque anomalie de sûreté. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si le banc ne détecte pas une mutation ou l’auteur a participé à MIG-405, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · expertise de confidentialité hors MuPDF

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Expert distinct de l’auteur du moteur et de ses oracles. Rejouer EXP hors MuPDF sur la quarantaine puis sur disque de test avant normalisation. Injecter /ActualText, objet orphelin, pièce jointe, révision, OCG/XFA ambigu, zone décalée, image altérée et reçu échangé. Exiger détection ou refus pour chacun, même si OCR négatif.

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
