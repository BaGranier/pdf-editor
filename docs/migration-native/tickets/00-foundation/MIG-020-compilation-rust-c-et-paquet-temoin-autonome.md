# MIG-020 — Compilation Rust/C et paquet témoin autonome

- Type : R&D
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : MIG-001
- Tickets impactés / ADR / contrats : MIG-010, MIG-015, MIG-019 · ADR-001, ADR-002, ADR-005 · recette de construction par cible
- Parallélisable avec / conflits connus : MIG-006, MIG-009 sur bancs distincts. Aucune charge sur un hôte réservé à MIG-002.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

[Étude API](../../NATIVE_API.md), [licences](../../LICENSE_REVIEW.md), [B5](../../ARCH-002_INDEPENDENT_REVIEW.md). Le build release actuel exige le sidecar historique. Les options Make et MSBuild ne suffisent pas à prédire les objets liés.

## 2. Objectif et comportement attendu

Établir sur chaque triple autorisé qu’un paquet Tauri minimal peut embarquer une sonde Rust liée au vrai MuPDF C via MuPDF-rs et répondre hors ligne. Une cible absente reste bloquante.

## 3. Périmètre et exclusions

Banc jetable dans experiments/migration-native/MIG-020, identité et profil OS distincts. Lock, recette et relevés filtrés propres. Aucun changement de l’application, de ses scripts ou de son lock. Aucun binaire versionné. MIG-006 traite la fidélité PDF, MIG-015 les deux vrais profils du produit. Aucun choix de processus entériné par cet essai.

## 4. Inspection préalable obligatoire

Lire [AGENTS](../../AGENTS.md), vérifier visa d’étude, réservation, SHA intégré de MIG-001, triples, accès aux hôtes, droits et dépendances autorisées. Partir de la variante minimale et des archives épinglées approuvées. Suspendre toute addition majeure ou composant incertain.

## 5. Architecture et contraintes

La sonde enfant possède le moteur, ouvre une fixture connue, retourne version liée, compte de pages et challenge du shell. Aucun chemin arbitraire, aucune commande d’écriture. Même recette de base que MIG-006 selon MIG-001. Comparer les deux manifestes avant MIG-010.

## 6. UX, accessibilité et interactions

Une vue locale présente le résultat ou l’erreur de démarrage et reste fermable au clavier. Ni serveur PDF, ni URL fictive, ni reprise implicite sur un service. Hors périmètre, parité UI et associations produit.

## 7. Modèle, coordonnées et historique

Lecture seule de pdf-small-1-page.pdf du [manifeste](../../fixtures.sha256), empreinte identique avant et après. Aucun état de session produit ni besoin du corpus étendu.

## 8. Backend, intégrité et compatibilité

Départ à froid sans ancien sidecar ni outil Python sur le chemin d’exécution. Contrôler emplacement et empreinte de la sonde, PID et terminaison. Distinguer outils de build, outils de contrôle et dépendances réellement installées ou invoquées.

## 9. Sécurité, licences et performances

Vérifier correctifs appliqués, JS inactif, CRT, imports, chargements et provenance des ressources. Aucun téléchargement à l’usage, clé ou distribution. Relever durée de compilation, poids, lancement et pic mémoire comme observations de faisabilité, sans extrapolation au produit.

## 10. Ordre de travail et fichiers

1. Dans le banc isolé, préparer les entrées autorisées puis reconstruire à froid hors réseau. Capturer versions Rust, C/C++, SDK, bindgen/libclang, Make ou MSBuild et trace des générateurs.
2. Relier la variante minimale, enregistrer carte de liens, symboles, objets, imports, modules chargés et hashes des sources avant/après transformation. Comparer aux options déclarées.
3. Construire, extraire, installer et désinstaller le paquet témoin sur hôte propre. Annexer commandes exactes par OS et inventaire à la revue.

## 11. Tests obligatoires

[DOC, RUST du banc, PKG de la sonde](../../TEST_STRATEGY.md). Depuis le banc, relever les sorties de `cargo tree --locked -e features`, `cargo test --frozen` et `cargo build --release --frozen` et la commande de bundling hors ligne avec ses entrées. Documenter les écarts entre deux builds propres. La recette produit et la mise à niveau restent dues en MIG-015.

**Cas directeur obligatoire**

Installer sans réseau, sans toolchain utilisateur et sans binaire historique. Vérifier la page et la réponse réelle, puis retirer le seul worker dans une copie de test. L’erreur locale doit être bornée et explicite, sans tentative HTTP, recherche PATH ni enfant survivant.

## 12. Non-régression et acceptation

- [ ] C1 · Une ligne par triple et ABI avec hashes du lock, des patches effectifs, des objets et du paquet. Une transformation manquante ou deux moteurs liés font échouer le contrôle.
- [ ] C2 · Répéter installation, démarrage, ouverture et fermeture. Rapprocher challenge, PID, version C, 1 page et inventaire extrait. Zéro interpréteur livré ou invoqué, port PDF ou dépendance au poste de build.
- [ ] C3 · Détecter la sonde absente et un composant non déclaré injecté dans des copies. Conserver les échecs. Soumettre tout écart de licence, ABI ou plateforme avant MIG-010.

## 13. Documentation, dette et retour arrière

Déposer recette, tableau par cible, restrictions et coût de maintenance. En cas d’échec, geler la voie, conserver le profil historique et soumettre une alternative. Ne pas promouvoir le banc dans le produit.

## 14. Git, commits et intégration

Contrôles [AGENTS](../../AGENTS.md) avant et après. Séparer recette et rapport citant les SHA, proposer REVIEW ou BLOCKED. Pas de push, de publication ni de fusion.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Création du banc indépendant demandée dans le plan révisé après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : High
- Escalade : si la compilation, les imports ou l’autonomie diffèrent selon la cible, passer à Astra 6.3 Extra High.
- Revue indépendante : obligatoire · construction native et ABI

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Distinguer le témoin isolé B5 des obligations du paquet applicatif. Remettre à MIG-010 et MIG-015 la recette, les écarts et les traces de chargement, sans promotion automatique.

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
