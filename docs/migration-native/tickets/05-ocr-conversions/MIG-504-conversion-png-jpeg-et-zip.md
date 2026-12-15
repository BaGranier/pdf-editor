# MIG-504 — Conversion PNG, JPEG et ZIP

- Type : migration
- Lot : 05-ocr-conversions
- Priorité : P1
- Complexité : M
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-502
- Tickets impactés / ADR / contrats : MIG-509 · ADR-001, ADR-003, ADR-004 · convertisseur raster
- Parallélisable avec / conflits connus : MIG-205, MIG-503, MIG-505 sous réserve de périmètres séparés. Sérialiser toute intervention sur convertisseur raster.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

conversion/image_converter.py PdfToImageConverter, conversion.spec.ts, scripts/validate-conversion-output.py. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Rendre les pages sélectionnées à 96, 150 et 300 DPI.

## 3. Périmètre et exclusions

Livrable limité à convertisseur raster. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-502. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Opération isolée derrière Engine et sa capacité. Mapper le plan complet avant choix, ne produire que données ou artefact provisoire. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Encoder JPEG qualité 1–100 et PNG opaque. Sortie simple ou archive déflatée avec noms numérotés sûrs.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, RUST, PY de référence, HARNESS, WEB et DESK ciblés, PERF de l’opération puis QA visuelle et structurelle. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Comparer une sélection de page unique aux images du ZIP multipage. Vérifier les dimensions exactes attendues après rotation et la borne de qualité.

## 12. Non-régression et acceptation

- [ ] C1 · Décoder les deux formats et chaque entrée, comparer dimensions, orientation et ordre, vérifier MIME, qualité, CRC, limite et interruption.
- [ ] C2 · Aucun chemin absolu ni entrée supplémentaire.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Fermer la capacité, isoler la sortie et revenir au profil historique pour une demande neuve après réconciliation. Aucun rejeu automatique. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si le décodage ou la limite cumulée n’est pas borné, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · images et archive ZIP

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Comparer 96/150/300 DPI et qualités 1/85/100. Contrôler CRC et noms sûrs après extraction de test, limite de sortie de 200 Mio et absence d’archive partielle présentée comme valide.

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
