# MIG-405 — Reconstruction irréversible de la copie biffée

- Type : core
- Lot : 04-advanced
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-402, MIG-404
- Tickets impactés / ADR / contrats : MIG-406 · ADR-001, ADR-003, ADR-004 · Core export sécurisé
- Parallélisable avec / conflits connus : aucun binôme proposé par défaut. Sérialiser toute intervention sur Core export sécurisé.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

main.py _secure_render_catalog_needed et _flatten_secure_export, redaction_forms.py export_flattened_redaction. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Composer toutes les couches, traiter XFA et OCG, projeter les zones sur chaque occurrence.

## 3. Périmètre et exclusions

Livrable limité à Core export sécurisé. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-402, MIG-404. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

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
2. Recréer toutes les pages en RGB expurgé, appliquer profil et protection puis valider le graphe final fermé.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, RUST, PY de référence, HARNESS, WEB et DESK ciblés, PERF de l’opération puis QA visuelle et structurelle. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Utiliser la fixture balisée de search-watermark.spec.ts, ajouter un filigrane avant le masque puis comparer maximum, balanced et small avec et sans chiffrement.

## 12. Non-régression et acceptation

- [ ] C1 · Contrôler /Prev absent, un flux de contenu et une image opaque par page, aucun flux annexe, géométrie et empreintes décodées conformes, pixels voisins témoins.
- [ ] C2 · Refuser toute divergence, budget ou annulation avant reçu.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Fermer la capacité, isoler la sortie et revenir au profil historique pour une demande neuve après réconciliation. Aucun rejeu automatique. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Dépendances obligatoires : MIG-309, MIG-402, MIG-404
- Ordre actif : cette liste remplace aussi celle du §4. Vérifier les preuves héritées et les conditions du [plan](../../MIGRATION_PLAN.md).
- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : Extra High
- Escalade : si une projection, un octet ou un contrôle hors ligne est indéterminé, niveau maximal, suspendre et saisir le mainteneur avec une seconde expertise.
- Revue indépendante : obligatoire · confidentialité et reconstruction

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Après G03, MIG-402 et MIG-404, exécuter EXP sur toutes les pages en quarantaine. Masquer avant JPEG. Valider hors ligne graphe fermé, pixels décodés et couverture. Le shell recalcule le hash et contrôle reçu, génération, requête, empreintes des sources, ressources, plan, zones et mode avant tout engagement.
- [ ] A2 · Tester trois profils, AES et paire ne différant que sous le masque. Les pixels décodés doivent être identiques à paramètres égaux. Refuser preuve absente, substitution, terminal manquant ou ancien résultat. Aucune activation avant les avis MIG-406 et G04.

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
