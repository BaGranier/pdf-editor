# MIG-701 — Installation Windows x64 hors ligne

- Type : packaging
- Lot : 07-distribution
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-609
- Tickets impactés / ADR / contrats : MIG-704 · ADR-002, ADR-005 · packaging Windows
- Parallélisable avec / conflits connus : MIG-702, MIG-703 sous réserve de périmètres séparés. Sérialiser toute intervention sur packaging Windows.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

tauri.conf.json, tauri.package.conf.json, scripts/windows_crt.py et windows-clean-qa.ps1. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Construire profil natif NSIS x64, vérifier CRT, WebView2 déjà installé ou fourni hors ligne, job et chemins Unicode.

## 3. Périmètre et exclusions

Livrable limité à packaging Windows. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de MIG-609. Comparer les références du §1 à la base. Conditionnel aux preuves amont et au visa humain. Si la solution, le coût de licence ou la sémantique diffère, faire amender §15 avant de coder.

## 5. Architecture et contraintes

Produire un paquet local identifiable et reproductible avec dépendances natives contrôlées. Utiliser uniquement des ressources du profil sélectionné. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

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
2. Construire depuis lock sans téléchargement à l’usage.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, PKG, DESK et PERF sur chaque plateforme du périmètre, installation propre et mise à niveau. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Vérifier sur VM vierge le cas WebView2 absent puis présent. Tester chemin Unicode, fichier verrouillé et arrêt du Job en sortie forcée.

## 12. Non-régression et acceptation

- [ ] C1 · VM propre sans Python, Rust ni accès réseau, installation, association, édition, biffage, OCR, DOCX et désinstallation.
- [ ] C2 · Joindre empreintes, bibliothèques chargées, taille, preuve de redémarrage et source correspondante.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Quarantainer le paquet et réinstaller la version qualifiée sur profil de test, vérifier récupération sur copies. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si WebView2, le CRT ou un auxiliaire requiert une autre distribution, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · installation Windows

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Reprendre les contrôles MIG-015 sur Windows x64 sans WebView2 préinstallé. Tester installation sans téléchargement, mise à niveau, association et arrêt de l’arbre, contrôler CRT et absence de Python dans archives, imports et processus. Inclure H6.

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
