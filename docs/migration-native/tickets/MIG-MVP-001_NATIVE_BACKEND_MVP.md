# MIG-MVP-001 — Native Backend MVP Implementation

> Agent : Codex, Astra 6.3 High (Extra High en cas de difficulté structurante ; Sol Extra High possible).
> Type : migration applicative expérimentale de bout en bout.
> Priorité : P0. Chantier desktop-first.
> Exécution : un agent, une session à la fois, checkout du conteneur existant.
> Destination d'intégration sur l'hôte : `migration/python-to-native`.
> Autorisation du mainteneur : lancer et implémenter ce ticket global, dans les limites ci-dessous. Aucune publication, aucune validation implicite des licences, aucun changement de main.

## 1. Contexte et changement de stratégie validé

Le projet PDF Editor dispose d'une interface React/TypeScript/Vite, d'un shell Tauri/WebView, de PDF.js pour le rendu et d'un backend Python/FastAPI/PyMuPDF (et dépendances auxiliaires). Les chemins et responsabilités exacts restent à vérifier dans le dépôt.

ARCH-001, ARCH-002 et ARCH-003 ont établi une architecture cible, cinq ADR proposés, un plan détaillé de 71 tickets, des dépendances, des benchmarks et une stratégie de QA. Le mainteneur souhaite désormais **accélérer radicalement la migration** : obtenir directement un MVP desktop fonctionnel dans la nouvelle architecture Rust/C, puis restaurer la parité et stabiliser progressivement.

Le maintien de toutes les fonctionnalités à chaque étape n'est plus une exigence de ce MVP. Une version expérimentale peut être incomplète ou comporter des bugs identifiés. La parité demeure un objectif de la migration finale, non un préalable au MVP.

Le programme existant reste une source technique et un backlog de couverture, pas une séquence de 71 tâches qu'il faudrait obligatoirement exécuter une à une. Le mainteneur autorise le regroupement des travaux pertinents dans cette mission unique et la réorganisation de leurs dépendances organisationnelles. Les prérequis techniques, règles de sécurité, droits des composants, tests nécessaires aux fonctions effectivement exposées et décisions réservées au mainteneur restent applicables.

État de départ connu à confirmer :
- MIG-001 : audit de provenance réalisé, statut BLOCKED ; ne pas assimiler l'audit à une autorisation d'intégrer ou distribuer les composants.
- MIG-003 : corpus synthétique et oracles intégrés.
- MIG-005 : contrat commun neutre et contrôles de compatibilité intégrés.
- MIG-009 : préparé pour le comparateur différentiel au dernier état connu ; vérifier son statut et réutiliser son travail s'il a depuis été réalisé.
- Les autres tickets, ADR et le registre doivent être consultés : ne pas présumer leur état actuel.

**Ce ticket est un travail d'implémentation, pas ARCH-004.** Après une inspection ciblée et un cadrage minimal, écrire le code, compiler, tester et intégrer les couches de l'application. Ne pas consacrer la session à réécrire un nouveau plan complet de dizaines de tickets.

## 2. Objectif et définition du MVP

Livrer un mode desktop expérimental réellement utilisable :

```text
Utilisateur → Tauri / WebView / React
           → PDF.js (visualisation conservée)
           → client du contrat backend commun
           → IPC Tauri
           → PDF Core en Rust, indépendant de Tauri et React
           → adaptateur moteur PDF natif (MuPDF-rs privilégié, C ciblé si nécessaire)
           → fichier PDF modifié et exporté
```

Le parcours principal est : ouvrir un PDF local, visualiser ses pages, effectuer une opération documentaire dans l'interface, demander la sauvegarde/export via le backend natif, rouvrir le fichier et constater le résultat. Ce parcours doit utiliser effectivement Rust/C, sans serveur FastAPI, runtime Python, appel caché à PyMuPDF ou simulateur.

L'objectif est un MVP compilable, exécutable et testable, pas seulement une crate isolée, un écran mocké ou une suite de fonctions non reliées à l'interface.

### Périmètre fonctionnel

| Fonction | Exigence MVP |
|---|---|
| Démarrage desktop avec moteur natif identifiable | Obligatoire |
| Ouverture de PDF locaux, affichage, navigation, zoom | Obligatoire ; conserver PDF.js |
| Informations documentaires et nombre de pages | Obligatoire |
| Organisation de pages : rotation, suppression, réorganisation | Obligatoire sur les PDF du périmètre supporté |
| Enregistrement/export du PDF réellement modifié | Obligatoire |
| Réouverture et validation indépendante du contenu exporté | Obligatoire |
| Undo/redo, dirty state et sélection | Préserver le fonctionnement de base des opérations exposées |
| Fusion/extraction de pages | Souhaitable si conservation du contenu prouvée |
| Formes simples, tampons, filigranes, annotations | Souhaitable si réalisable sans fragiliser le socle |
| Multi-document | Préserver si possible ; sinon limiter explicitement le MVP |
| Formulaires complexes, édition avancée de texte | Reportables |
| OCR, DOCX et conversion avancée | Reportables |
| Biffage irréversible | Désactivé en mode natif tant que son intégrité n'est pas prouvée indépendamment |
| Build/package expérimental autonome sans Python | Obligatoire sur un environnement cible disponible ; signaler un blocage si impossible |

Le minimum obligatoire n'est pas négociable silencieusement : si un composant empêche de l'atteindre, livrer les éléments utilisables et déclarer PARTIAL ou BLOCKED. Les opérations souhaitables ne doivent pas retarder la première chaîne de bout en bout.

Les fonctions non prises en charge doivent être explicitement désactivées ou retourner une erreur de capacité claire. Ne jamais ignorer une modification non supportée, perdre un élément sur l'export, ni faire croire à un utilisateur qu'une fonction historique est migrée. En mode natif, éviter tout fallback automatique vers Python, en particulier après une écriture partielle. L'ancien mode reste éventuellement sélectionnable explicitement pour la QA et le retour arrière, sans être requis par le MVP natif.

## 3. Inspection préalable : code et continuité Git

Avant toute modification :
```bash
git status --short --branch
git branch --show-current
git log -10 --oneline
git rev-parse HEAD
```

Lire les AGENTS.md réellement applicables et le dossier `docs/migration-native/` :
- README, registre, plan et graphe ;
- TARGET_ARCHITECTURE, ADR, NATIVE_API, LICENSE_REVIEW et MIG-001_REPRISE ;
- contrat MIG-005, corpus/oracles MIG-003, comparateur MIG-009 si disponible ;
- TEST_STRATEGY, BENCHMARKS, CONTINUITE_GIT, verify_history.py, protocoles de session ;
- les tickets techniques correspondant au périmètre, particulièrement compilation/FFI, worker/IPC, intégrité des exports et packaging (dont MIG-020).

Utiliser ces documents pour capitaliser sur les résultats, pas pour refaire les audits. Identifier dans le code actuel les routes réellement appelées, les types, les clients API, l'état documentaire, les chemins d'export, la configuration Tauri, le démarrage du sidecar Python, les tests et scripts de build. Rechercher les helpers existants avant d'en créer.

Vérifier la continuité du plan approuvé selon les procédures existantes ; si des SHA changent à cause d'une intégration par cherry-pick, documenter la correspondance vérifiée et reconnaître les commits déjà intégrés. Ne réécrire aucun historique, ne pas recréer artificiellement une ascendance et ne pas supprimer un contrôle pour contourner un échec.

### Règles spécifiques au conteneur Podman

**Important : rester sur la branche de session actuellement assignée par le gestionnaire d'agents, de la forme `agent/...`. Ne pas effectuer de git switch, checkout de branche, création de branche ou worktree.**

Le dépôt hôte est sur `migration/python-to-native`, mais le clone du conteneur doit rester sur sa branche de session. L'hôte intégrera les commits revus avec `make agent-apply`. Changer de branche dans le conteneur bloque `agent-stop`, `agent-apply` et `agent-archive`.

Le mainteneur exécute les tickets séquentiellement : aucun worktree individuel n'est requis. Cette autorisation concerne l'organisation Git, pas les autres exigences techniques. Ne pas modifier scripts/agent.py ni les métadonnées .agent. Ne pas tenter d'intégrer soi-même dans la branche hôte, ne pas modifier main, ne pas push.

Consigner le nouveau ticket dans le registre selon les règles de réservation existantes (une seule mission active). Si le protocole exige normalement une réservation distincte pour les anciens tickets, le présent mandat autorise leur réalisation au sein de MIG-MVP-001 : ne pas démarrer plusieurs réservations concurrentes. Si la coordination Git ou un contrôle de sécurité est réellement bloquant, l'expliquer et demander un arbitrage ; ne pas considérer l'absence de worktree dédié comme un blocage.

## 4. Précondition importante : licences et faisabilité native

MuPDF-rs et MuPDF C restent les candidats privilégiés sous réserve de la qualification réelle, de la compatibilité des licences et des droits d'utilisation/intégration identifiés dans MIG-001. Vérifier les versions candidates dans le dépôt, les bindings réellement disponibles et les dépendances natives. Ne pas inventer d'API.

MIG-001 est bloqué pour des raisons de droits, provenance, notices et qualifications binaires. **L'approbation de cette migration MVP ne lève pas ce blocage et ne constitue pas un accord juridique ou une dérogation.** Respecter la portée exacte des suspensions consignées. Ne pas intégrer, télécharger, compiler ou redistribuer un composant lorsque cette action est interdite par les conditions d'audit ou que les autorisations requises ne sont pas établies.

Commencer par déterminer ce qui est autorisé pour les travaux locaux et ce qui exige une décision du mainteneur. Si une décision est indispensable, exposer les options concrètes et les composants concernés, plutôt que de demander au mainteneur de lire l'inventaire brut.

Continuer les tâches indépendantes (contrats, adaptateur, IPC, tests, données synthétiques, gestion d'erreurs, pipeline de build, etc.). Si nécessaire, proposer une alternative native dont les droits et la couverture sont vérifiés, sans changement silencieux d'architecture ni de licence. Une implémentation simulée est utile uniquement pour les tests ; elle ne qualifie pas le MVP. Toute substitution structurante reste à arbitrer. Ne pas changer la licence du dépôt.

## 5. Implémentation de l'architecture cible

### 5.1. PDF Core

Créer ou compléter la bibliothèque interne Rust indépendante de Tauri et React, intégrée au workspace Cargo lorsque justifié. Elle doit être testable directement hors interface et réutiliser le contrat neutre de MIG-005.

- Gestion des documents, IDs et ressources, opérations documentaires, erreurs explicites, capacités du moteur et export.
- Adaptateur MuPDF-rs ou moteur autorisé ; recours ponctuel à C/bindings pour les lacunes démontrées.
- Limiter le code unsafe aux frontières FFI nécessaires, documenter les invariants de durée de vie, contextes, ownership, thread-safety et traduction des erreurs C.
- Ne pas réimplémenter un moteur PDF complet, ni créer des dizaines de crates vides.
- Aucun objectif de publication de PDF Core sur crates.io.

### 5.2. IPC et cycle de vie

Capitaliser sur les ADR existants (worker natif supervisé, IPC versionné) sans les marquer automatiquement ACCEPTED. Le mainteneur autorise une implémentation expérimentale conforme à ces orientations dans le périmètre MVP. Justifier et consigner les décisions nécessaires ; si un raccourci réversible est essentiel au MVP, identifier clairement l'écart et prévoir sa reprise. Une modification majeure de la cible ou un changement du moteur retenu nécessite arbitrage.

- Utiliser le contrat commun de MIG-005 comme source de référence ; ne pas créer un second contrat divergent.
- Implémenter les commandes Tauri et le client TypeScript, la validation des paramètres, les réponses et erreurs typées, les identifiants de documents, limites de ressources et l'annulation lorsque nécessaire.
- Privilégier les données binaires ou flux adaptés aux volumes PDF ; éviter les conversions inutiles.
- Si worker retenu : démarrage/arrêt supervisés, délais, versionnement, comportement après rupture, libération des ressources. Un worker séparé ne constitue pas à lui seul une sandbox.
- Démontrer le parcours sans serveur Python, y compris au démarrage et à la fermeture de l'application.

### 5.3. Frontend, UX, modèles et géométrie

Conserver React, TypeScript, Vite, Tauri, la WebView et PDF.js. Réutiliser les composants et styles actuels, thèmes clair/sombre et navigation clavier. Aucun redesign ni migration vers une UI Rust native.

- Adapter la frontière backend, pas l'intégralité de l'interface.
- Afficher clairement « Moteur natif expérimental » et les capacités disponibles. Désactiver les actions non migrées avec une explication.
- Préserver les coordonnées PDF natives, rotations, CropBox/MediaBox et transformations indépendantes du zoom/DPR.
- Conserver une source de vérité de l'état documentaire, éviter les doubles applications des modifications, gérer les erreurs et annulations.
- Maintenir undo/redo et dirty state au niveau de base pour les opérations exposées ; la navigation seule ne doit pas rendre dirty.
- Assurer la compatibilité des objets/payloads historiques supportés. Si un document ou une édition n'est pas compatible, le signaler et refuser l'export plutôt que perdre du contenu.
- Le mode navigateur peut rester un outil de développement et de test : aucune production web/WASM n'est demandée.

### 5.4. Intégrité et comportement en cas d'erreur

Une version expérimentale peut manquer de fonctions, mais elle ne doit pas endommager les PDF.

- Ne pas modifier les originaux. Utiliser une copie de travail et une destination distincte ; protéger les chemins et refuser les situations ambiguës.
- Concevoir l'écriture transactionnelle : fichier temporaire approprié, contrôle avant publication, gestion d'interruption, nettoyage et traitement explicite des erreurs. Pour l'MVP, refuser l'écrasement des originaux.
- Préserver les vecteurs, textes, métadonnées et objets non concernés par l'opération. Ne pas rasteriser pour obtenir artificiellement un export.
- Vérifier les limites connues de copie/greffe de pages et de conservation des annotations. Restreindre les opérations aux documents pour lesquels l'intégrité est démontrée ; refuser les cas non qualifiés plutôt que supprimer annotations, widgets ou données silencieusement.
- Identifier PDF protégés, chiffrés ou signés et refuser les modifications non qualifiées de manière explicite.
- Biffage désactivé tant que des preuves indépendantes de suppression irréversible du contenu ciblé et des anciennes révisions ne sont pas établies ; ne jamais présenter un rectangle noir comme un biffage sécurisé.
- Pas de log contenant du texte documentaire, ni de données personnelles dans les fixtures.

### 5.5. Packaging et runtime

Anticiper la compilation Rust/C, les toolchains, bibliothèques natives, linkage, notices et variantes déjà étudiés par MIG-020. Choisir la plateforme réellement disponible pour un premier build (le mainteneur utilise Windows 11 / WSL2 ; vérifier le conteneur courant).

Le MVP doit pouvoir démarrer et exécuter ses fonctions natives sans Python installé ou disponible au runtime. Python demeure autorisé pour la référence historique, les tests, les scripts de développement et les fixtures. Conserver l'implémentation historique tant que la parité et la bascule définitive ne sont pas validées. Ne pas supprimer arbitrairement ses fichiers ou tests.

Préparer un package de développement ou prototype desktop autonome si l'environnement et les autorisations le permettent ; aucun distributeur public, tag ni release. Documenter les OS/architectures réellement testés ; prévoir Windows/Linux/macOS à terme, sans déclarer leur support validé en l'absence de tests réels. Si le build GUI ou le démarrage natif est indisponible dans le conteneur, produire les preuves partielles et les commandes de validation sur hôte, sans simuler un résultat.

## 6. Ordre d'exécution : une migration, quelques jalons de code

Exécuter les jalons suivants dans la même mission, en privilégiant une chaîne verticale utilisable très tôt, plutôt que de terminer toutes les primitives avant leur intégration UI.

| Jalon | Résultat testable |
|---|---|
| J0 — Inspection et qualification | État du repo, possibilités effectives des licences, toolchain et candidat natif ; décision documentée |
| J1 — Socle natif | PDF Core compilable, ouverture/lecture d'un PDF et opération simple testée hors UI avec sauvegarde sur copie |
| J2 — Premier parcours desktop | Contrat MIG-005, IPC réel, frontend branché, ouverture et export natif démontrés ; PDF.js conservé |
| J3 — Viewer/édition de base | Rotation, suppression, réorganisation, erreurs/capacités, undo/redo et dirty state ciblés ; fonctions simples supplémentaires si sûres |
| J4 — Autonomie et robustesse | Build/package expérimental, démarrage sans backend Python, contrôles d'intégrité et parcours E2E |
| J5 — Remise | QA, matrice de couverture, dette restante, instructions reproductibles et commits locaux |

Créer des commits locaux cohérents à chaque jalon significatif testé. Ne pas attendre la toute fin pour enregistrer le travail. Ne pas introduire volontairement un état cassé qui empêcherait la reprise ; si une expérimentation est incomplète, conserver le mode historique intact et isoler la partie expérimentale.

Priorité : terminer J1 puis J2 avec une vraie opération native avant d'explorer davantage de fonctions. Si l'effort devient important ou la session approche de sa limite, préparer une reprise précise : dernier commit, commandes, tests, état des jalons, blocages et fichiers à traiter. Ne pas recommencer l'audit ni poursuivre automatiquement d'autres tickets.

## 7. Tests, QA et non-régression

Réutiliser les fixtures et oracles de MIG-003, le contrat MIG-005 et les outils de MIG-009 s'ils existent. Si le comparateur n'est pas achevé, utiliser un contrôle minimal reproductible des opérations du MVP et documenter le complément nécessaire ; ne pas en faire un prétexte pour rétablir toute la séquence de 71 tickets.

### Contrôles attendus

- Cargo : compilation, tests unitaires/intégration, formatage et Clippy selon configuration applicable ; contrôler les traitements réels et les erreurs FFI.
- Frontend : tests Vitest ciblés, lint, typecheck, build, état, undo/redo, dirty state, capacités et messages d'erreur.
- Export : ouvrir les PDF produits avec un outil de contrôle indépendant autorisé ; vérifier nombre/ordre/rotation des pages, texte/contenu non modifié, intégrité et empreinte de l'original. Ne pas se limiter à une réponse IPC réussie ni à un aperçu visuel.
- Tester au moins PDF simple, plusieurs pages, rotation/recadrage, entrée invalide, export interrompu ou erreur d'écriture, opérations non supportées. Tester les annotations/formulaires et signatures pour les opérations susceptibles de les affecter.
- Garder les tests Pytest historiques et E2E navigateur pertinents ; distinguer les défauts historiques, les fonctionnalités volontairement désactivées et les régressions introduites. Ne pas supprimer ou affaiblir des tests pour rendre le résultat vert.
- E2E desktop réel : ouvrir une fixture, modifier les pages, exporter, rouvrir et contrôler le résultat ; vérifier que le moteur natif est effectivement employé. Un test React mocké ou Playwright navigateur seul ne démontre pas l'IPC natif.
- QA manuelle si possible : zoom 50/100/150 %, navigation, portrait/paysage, thèmes, présentation et multi-document selon périmètre ; consigner les limites connues.
- Qualifier build et lancement sans dépendance Python de production (p. ex. environnement propre avec Python indisponible au runtime) ; vérifier processus lancés, ressources du package et chemins réellement utilisés.
- Mesurer quelques durées et mémoire si l'environnement le permet, en conservant la baseline existante ; ne pas chercher des optimisations avant la parité minimale.

Adapter les commandes aux scripts réels du repo. Exécuter les tests obligatoires après la dernière modification pertinente ; conserver commandes, exit codes, environnement, nombres de tests et preuves. Employer PASS, FAIL, NOT_RUN, BLOCKED, N/A justifié. Un test non exécuté ou un résultat en échec ne vaut pas validation.

Le MVP n'exige pas que toute la suite historique, y compris les fonctions reportées, soit verte dans le mode natif. Cependant, le périmètre obligatoire doit être validé et les écarts explicitement recensés. Les contrôles pertinents du mode historique doivent rester intacts.

## 8. Documentation et réutilisation des 71 tickets

Créer un fichier dédié `docs/migration-native/tickets/MIG-MVP-001-native-backend-mvp.md` (adapter à la convention réelle) qui conserve cette mission, les jalons, les critères et les rapports d'exécution.

Documenter en une note concise la réorientation validée par le mainteneur dans le plan et le registre existants, sans effacer l'historique ARCH-001/002/003. Ne pas réécrire les 71 spécifications. Les utiliser comme backlog de couverture et comme références pour les travaux qui seront repris après le MVP.

À la fin, établir une matrice par fonctionnalité et ticket concerné :
- ID et lien ;
- état MVP : implémenté et testé / implémenté non qualifié / non migré / bloqué / hors périmètre MVP ;
- preuves, commits et limitations ;
- écarts d'acceptation et travaux restant nécessaires.

Ne pas marquer DONE un ticket dont les critères propres et la revue ne sont pas satisfaits. Ne pas lever MIG-001 ni déclarer acceptés les ADR proposés par simple fait d'implémenter un prototype. Respecter les décisions déjà validées. Mettre à jour README/DEVELOPMENT/DESKTOP et la dette technique lorsque leur contenu est affecté, notamment les commandes de démarrage, sélection moteur, compilation, tests et packaging. Ne conserver qu'un registre officiel de suivi.

## 9. Hors périmètre

- Réécriture complète du moteur PDF, remplacement de PDF.js, suppression de WebView ou migration GPUI/Iced.
- Version web de production, WASM, nouvelles fonctionnalités sans rapport et refonte visuelle.
- Parité complète OCR, DOCX, formulaires complexes ou édition avancée si elle retarde le socle.
- Optimisations GPU, tiles ou performances spéculatives.
- Suppression définitive de Python, modification de licence, publication de PDF Core, release, merge vers main, push.

## 10. Vérifications Git et critères d'acceptation

Avant/après chaque commit significatif, et en fin de session :
```bash
git status --short --branch
git diff --check
git diff --stat
git branch --show-current
git show --stat --oneline HEAD
```

Vérifier également le diff depuis la base de cette session et l'absence de changements hors périmètre. Rester sur la branche agent/... jusqu'à la fin. Ne pas amend/rebase/reset/clean destructif, ne pas modifier les autres branches ; aucun push. Les commits de code précèdent le commit de rapport qui les référence.

- [ ] Le nouveau PDF Core compile avec les composants autorisés et s'exécute réellement.
- [ ] L'application desktop conserve son interface et PDF.js, communique avec le backend Rust par IPC réel.
- [ ] Le parcours minimal ouverture → rotation/suppression/réorganisation → export → réouverture est démontré.
- [ ] L'export est vérifié indépendamment ; original intact ; vecteurs/texte et données non ciblées préservés.
- [ ] Les opérations non supportées et sensibles sont désactivées ou refusées explicitement.
- [ ] Undo/redo et dirty state fonctionnent pour les opérations exposées ; erreurs gérées.
- [ ] Le mode natif fonctionne sans FastAPI/Python ni fallback caché ; un build/package autonome expérimental est démontré sur une cible disponible.
- [ ] Les tests obligatoires réellement exécutés et les limitations sont documentés.
- [ ] La référence historique, le corpus, le contrat, le registre et les 71 tickets sont préservés.
- [ ] La matrice de couverture et les commandes de reprise permettent à un autre agent de poursuivre.
- [ ] Commits locaux, branche de session inchangée, checkout propre ou exceptions préexistantes documentées.
- [ ] Aucun push, aucune release, aucun changement de main ou dérogation de licence.

## 11. Rapport final attendu

Proposer REVIEW uniquement si les critères obligatoires sont satisfaits ; sinon PARTIAL ou BLOCKED avec les critères exacts non remplis et les preuves manquantes. La validation et l'intégration restent effectuées par le mainteneur via le protocole Git existant.

- Démonstration : parcours utilisateur réellement exécuté et moteur utilisé, commandes pour reproduire.
- Architecture : crates, moteur, worker/IPC, contrats, écarts et ADR concernés.
- Tableau fonctionnel : disponible / désactivé / bloqué, preuves et couverture des tickets historiques.
- Licences : état réel, composants autorisés, décisions et blocages restants.
- Intégrité : contrôles des PDF sources et produits, cas refusés, limitations.
- Tests : commandes, résultats, environnements, E2E réellement exécutés, packaging/runtime sans Python, benchmarks disponibles.
- Fichiers et commits : modifications, hashes de chaque jalon, journal et documentation.
- Suite : les quelques travaux de stabilisation prioritaires pour converger vers la parité, sans produire automatiquement une nouvelle série de dizaines de tickets.
- Git : branche de session initiale/finale, état du checkout, aucune intégration autonome, aucun push.

**Priorité absolue : livrer un MVP natif expérimental concret dès que techniquement et juridiquement possible. Ne pas revenir à une phase de planification générale.**
