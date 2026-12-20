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

## 12. Journal du 20 décembre 2026

**PARTIAL · prototype Linux fonctionnel.** Le mainteneur a remplacé la séquence des 71 tickets par cette mission. Les §1–11 sont conservés. Le [registre](../TICKET_REGISTRY.md) reste l’unique suivi officiel. Le parcours essentiel fonctionne pour les PDF classiques admis. La qualification des dialogues réels, la continuité complète de l’archive MIG-001 et la voie moteur cible restent ouvertes. Aucun avis juridique, changement de licence, ADR accepté, passage à DONE, push ou diffusion.

### J0 · Mandat, continuité et droits

Codex, session unique sur `agent/20261220T110103973465Z` dans `/workspace`. À l’ouverture, HEAD propre et référence locale migration/python-to-native à `611fcf9b95387ed01ee235398dd202d8c6b71c00`, arbre `22aadbcc408a0bb5e16299c40a35a4d44e77e38e`, registre `9b6a83b2cd0826fb27fdb7907f55f4d5fc003574`. Aucun autre ticket actif. Réservation locale `3eec30b` selon le mandat Podman. Le contrôle historique --session pour MIG-NNN demande une réservation déjà intégrée côté hôte. Il ne couvre pas ce mandat global sur branche agent. Pas de modification de la référence centrale. Revue et intégration réservées au mainteneur.

- PASS · plan be3a13f et raccordement 994e3e0 ancêtres. Les quatre commits DONE de MIG-003 et MIG-005 sont ancêtres, sans réapplication. MIG-009 READY, comparateur absent. Le contrôle documentaire initial refusait le ticket transverse non enregistré. Il vérifie désormais aussi son inscription et l’exclusivité, sans retirer le contrôle des 71 tickets, des parents ni du graphe.
- FAIL · `python -B docs/migration-native/verify_history.py` code 1. Six paires ARCH vérifiées jusqu’au plan inclus. Les originaux MIG-001 42a3e05 et e4ee75b manquent dans ce clone. Les correspondants locaux b4e918d et d5dbdff sont documentés dans [CONTINUITE_GIT](../CONTINUITE_GIT.md). Le calcul du premier SHA aboutit avant l’échec de lecture de l’objet. Rejouer avec la référence d’archive sur l’hôte. Aucun objet recréé ni contrôle neutralisé. Main absente.
- BLOCKED · [MIG-001](../MIG-001_REPRISE.md) reste suspendu. Aucun téléchargement, compilation ou lien du candidat mupdf/mupdf-sys 0.8.0, MuPDF C 1.27.2 ou de ses variantes OCR/Extract. Pas d’autre moteur tiers. Seul un traitement très restreint en Rust du dépôt a été ajouté. Le choix du moteur général reste à arbitrer après examen des droits par cible, des sources, des notices et du Producer. Les outils QA externes et la référence Python sous lock restent séparés du produit.
- Les dépendances directes optionnelles sha2 0.10.9 et tempfile 3.27.0 étaient déjà résolues dans le lock desktop. Usage local de développement uniquement. Les notices historiques copiées avec la licence ne valent pas dossier de redistribution du prototype.

### J1 à J4 · Réalisation

| Commit | Résultat et écart |
|---|---|
| `c792822` | [pdf-core](../../../apps/desktop/src-tauri/crates/pdf-core/src/lib.rs) privé, sans dépendance, sans unsafe. Table xref classique unique, objets ordonnés de génération zéro, longueurs directes, arbre plat. Remplacement de Kids, Count et Rotate puis reconstruction des offsets et réouverture en mémoire. Flux et objets non ciblés conservés. |
| `7a53a6c` | [Profil Tauri](../../../apps/desktop/src-tauri/src/native/mod.rs), [client](../../../apps/web/src/native/client.ts) et [entrée React](../../../apps/web/src/native/main.tsx). Contrat MIG-005 généré en TS, projection stricte de ComposeInput v2 en Rust, occurrences contrôlées, IPC 1.0, réponse Publications. État de disponibilité réduit au profil, build, version et capacités. Pas de faux handshake worker. Erreurs par code du contrat, sans événements progressifs. |
| `48ec857` | Tests de l’historique, du refus des effets non gérés, de l’interruption et des alias. Pilote debug WebView et sélection de chemins QA dédiée. Les clics, les fichiers, PDF.js, les commandes IPC, la composition et l’écriture restent réels. |
| `10cecdf` | Assemblage de développement, [contrôle indépendant](../../../experiments/migration-native/MIG-MVP-001/verify.py) et tests du registre. |
| `d71b235` | Vérification des dimensions, des références de contenu et des limites, informations de page mémorisées à l’ouverture, garde du profil de build. Dernier code testé. |

Le profil de développement réutilise la WebView, React, les thèmes, les contrôles et les miniatures de l’application, avec une entrée dédiée aux capacités disponibles. Un PDF visible à la fois, sans restauration de session. Une nouvelle source remplace l’ancienne après confrontation des rotations et du nombre de pages à PDF.js. La navigation ne modifie pas le plan. L’historique garde 100 transitions, le retour au contenu confirmé efface le marqueur de modification. Les scénarios historiques restent accessibles par lancement distinct.

Seuls les PDF simples de confiance entrent dans le périmètre. Plafonds de 25 Mio, 500 pages, 10 000 entrées xref, profondeur 32 et 256 Kio pour le plan IPC. Les flux restent opaques, sans validation complète des ressources, du décodage ou des pixels. Refus des documents protégés, annotations, formulaires, signatures, liens, révisions multiples et options hors profil. **Supprimer retire une page de l’arbre. Les anciennes données peuvent toujours être extraites.** Aucun biffage. Aucun écrasement, même de la copie. Le temporaire voisin est relu avant publication exclusive, puis le fichier est relu et comparé, taille et SHA-256 comprises. Annulation au dialogue et nettoyage des erreurs avant publication. Pas de garantie face à une substitution malveillante de répertoire parent ou un arrêt brutal. Pas de journal durable.

Écart réversible aux ADR-001/002/003/004/005 proposés. Le Core est lié dans le processus Tauri et s’exécute hors thread UI lors des traitements, sans FFI, worker persistant, arrêt dur, délai moteur, annulation en cours de calcul ou sandbox dédiée. La copie secondaire est interdite. Il reste à qualifier un worker et sa politique de sécurité avant toute ouverture du périmètre à un moteur général.

### J4 · Preuves et rejeu

Environnement Debian 12 x86_64 sous noyau WSL2, Rust 1.90.0, Node 22.22.0, WebKitGTK 2.50.6, Weston 10 headless, Python QA 3.11.2. Outillage isolé sous `.cache/mvp`, sorties sous `data/output/MIG-MVP-001`. Les paquets système ont été extraits localement. Le premier lancement a échoué sur le chemin absolu des auxiliaires WebKit. Pour le banc uniquement, les deux préfixes de chemin de la copie locale de libwebkit2gtk ont été relocalisés dans le cache. MIME, schémas GLib, pilotes logiciels et polices ont été configurés dans le même cache. Cette bibliothèque ne fait pas partie du paquet. Avertissements GDK d’absence de clavier physique. Sur hôte équipé, suivre le [guide](../../getting-started/DEVELOPMENT.md#prototype-desktop-natif).

Depuis la racine, après installation des prérequis, pour reconstruire et contrôler le profil sous Bash

```bash
npm ci --prefix apps/web
npm ci --prefix apps/desktop
npm --prefix apps/desktop run native:build
npm --prefix apps/desktop run native:qa
(
  cd apps/desktop/src-tauri
  export TAURI_CONFIG="$(cat tauri.native.conf.json)"
  cargo fmt --all --check
  cargo test --workspace --locked --features native-mvp
  cargo clippy --workspace --locked --features native-mvp --all-targets -- -D warnings
  cargo clippy --locked --features native-qa --bin pdf-studio-local -- -D warnings
)
```

| Vérification réalisée | Résultat |
|---|---|
| Commandes ci-dessus, puis cargo check --locked historique sans surcharge | PASS 0. 22 tests Rust dont 5 Core, 12 bibliothèque desktop et 5 binaire. Clippy des deux profils et formatage réussis. FFI N/A. |
| Depuis apps/web, npm run lint (tsc --noEmit), npm run typecheck:e2e et npm test -- --run src/native src/organize/pagePlan.test.ts src/desktop/files.test.ts src/pdf/documentLoading.test.ts src/App.test.tsx | PASS 0, 66 tests. Builds Vite historique et natif réussis, avertissement de taille du bundle. |
| Depuis apps/web, ./node_modules/.bin/playwright test --project=chromium organize-pages.spec.ts export.spec.ts | PASS 0, 5 tests historiques, serveurs de test 5173/8000 arrêtés. |
| Depuis apps/desktop, npm run desktop:check | PASS 0, build historique, 4 tests serveur, cargo check. |
| Avec uv sync --locked --project services/pdf-engine, jsonschema 4.23.0 de QA et PYTHONPATH incluant services/pdf-engine, python -B -m pytest -q -p no:cacheprovider experiments/migration-native/MIG-005 services/pdf-engine/tests/test_export_organize.py | PASS 0, 74 tests. Génération par python -B experiments/migration-native/MIG-005/generate.py data/output/MIG-005/mvp dans un dossier neuf, cmp contract.ts avec apps/web/src/native/contract.ts identique. |
| PDF_CORE_QA_DIR absolu neuf, cargo test --locked -p pdf-core --test pages, qpdf --check et pypdf strict | PASS 0 sur quatre copies. PDF une page, cinq pages, conversion-simple-text et geometry. Métadonnées, références, texte, angle et MediaBox contrôlés. Huit entrées hors périmètre et sept mutations supplémentaires refusées. |
| npm run native:qa, puis python -B experiments/migration-native/MIG-MVP-001/verify.py sur la copie du rejeu instrumenté | PASS 0. QPDF 11.3.0, pypdf 6.14.2 strict et pdftotext Poppler 22.12.0. SHA-256 du témoin conforme à MIG-003. Ordre source 2, 1, 4, rotations 180°, 0°, 270°, MediaBox et CropBox héritées, UserUnit 2, texte et tracé vectoriel identiques. Copie f8c2d166928553f74b56ec66e1f80cb09c44d2d9c43a3497f3b8ce196c37d33d. |
| python -B docs/migration-native/check.py, python -B -m unittest discover -s docs/migration-native -p test_session.py, sha256sum --quiet -c docs/migration-native/fixtures.sha256, python -B scripts/check-doc-links.py | PASS 0, graphe 71/104, 6 tests de coordination et 34 empreintes historiques. |

Le pilote a ouvert geometry.pdf, sélectionné la page 2, tourné, déplacé, supprimé la page 3 du nouveau plan, annulé, rétabli, contrôlé le dirty, enregistré et rouvert la copie. Les rendus à 50/100/150 %, le changement de thème et la navigation ont été exercés automatiquement. **NOT_RUN** pour une inspection visuelle manuelle, les dialogues rfd avec utilisateur, Windows, macOS, machine vierge, présentation et contrôle exhaustif de parité.

Le répertoire de développement normal contient le binaire debug de 38 560 264 octets, LICENSE, NOTICE.md et THIRD_PARTY_NOTICES.md. SHA-256 du binaire normal 7eda54edd5101020b46bf6dbe4ca44834f9b2e53c13b35c9671d88123042b25f. Pas de sidecar ou de runtime Python. Inspection des chaînes, du chargement par ldd et de l’arbre de processus Linux. Lancement séparé avec PATH réduit au seul répertoire du paquet, échantillonnage des descendants toutes les 50 ms via /proc. Seuls pdf-studio-local, WebKitNetworkProcess et WebKitWebProcess observés. Démarrage normal interrompu volontairement par SIGTERM après 3,5 s. Variante QA 45faae0a90c979b24516fe83fd5db99bd8e66bc312cabadf422a576d0aa4128e terminée normalement en 3 086 ms avec 491 204 Kio de RSS agrégée maximale échantillonnée, pauses du pilote et pages mémoire partagées comprises. Une mesure isolée, sans comparaison de performance ni preuve d’absence de toute invocation fugace. Python présent sur l’hôte de QA, absent du PATH du binaire. Le paquet dépend des bibliothèques système et n’est pas destiné à la redistribution.

### J5 · Couverture et reprise

Cette matrice décrit les fonctions du prototype. Les critères propres des tickets historiques restent inchangés.

| Domaine et références | État MVP | Preuve et suite |
|---|---|---|
| Droits, banc Rust/C, greffe et FFI · [MIG-001](00-foundation/MIG-001-provenance-et-compatibilite-des-composants.md) · [MIG-006](00-foundation/MIG-006-ouverture-composition-et-ecriture-mupdf-rs.md) · [MIG-008](00-foundation/MIG-008-qualification-ffi-secrets-et-objets-pdf.md) · [MIG-020](00-foundation/MIG-020-compilation-rust-c-et-paquet-temoin-autonome.md) | Bloqué | MIG-001 inchangé, aucun banc MuPDF. |
| Budgets et anomalies historiques · [MIG-002](00-foundation/MIG-002-reference-desktop-et-budgets-reproductibles.md) · [MIG-004](00-foundation/MIG-004-reproduction-historique-en-presentation-et-a-lexport.md) · [MIG-016](00-foundation/MIG-016-traitement-des-anomalies-historiques-confirmees.md) | Hors périmètre MVP | Une mesure exploratoire. Reproduire sur hôte de référence. |
| Corpus et contrat · [MIG-003](00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md) · [MIG-005](00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md) | Réutilisés et testés | 7a53a6c, 10cecdf. Exemples, génération, oracles. |
| Comparateur intégral · [MIG-009](00-foundation/MIG-009-comparateur-differentiel-et-reference-python.md) | Non migré | 10cecdf ne vérifie que le scénario synthétique. |
| Core, inspection et informations de page · [MIG-010](00-foundation/MIG-010-core-interne-et-adaptateur-borne.md) · [MIG-101](01-documents/MIG-101-sources-immuables-inspection-et-dechiffrement.md) | Implémenté et testé sur sous-ensemble | c792822 et d71b235. Pas de déchiffrement ou réparation. |
| Façade et IPC · [MIG-007](00-foundation/MIG-007-mesure-ipc-et-decision-worker.md) · [MIG-011](00-foundation/MIG-011-facade-typescript-et-adaptateur-historique.md) · [MIG-012](00-foundation/MIG-012-supervision-ipc-et-selection-par-requete.md) | Implémenté et testé sur sous-ensemble | 7a53a6c. Worker et port commun complet à qualifier. |
| WebView et assemblage de transition · [MIG-014](00-foundation/MIG-014-e2e-de-la-webview-et-de-lipc-reel.md) · [MIG-015](00-foundation/MIG-015-assemblage-de-transition-et-inventaire-par-cible.md) | Implémenté et testé sous Linux | 48ec857 et 10cecdf. Dialogues système non qualifiés. |
| Métadonnées, signatures, liens · [MIG-100](01-documents/MIG-100-metadonnees-signatures-numeriques-et-sauvegardes.md) · [MIG-104](01-documents/MIG-104-liens-internes-uri-et-signets.md) | Partiel | c792822. Conservation sur témoins simples, refus des signatures et des liens. |
| Géométrie, rotation, déplacement, suppression et extraction · [MIG-102](01-documents/MIG-102-geometrie-pdf-et-occurrences.md) · [MIG-103](01-documents/MIG-103-organisation-extraction-et-fusion.md) | Implémenté et testé sur sous-ensemble | d71b235. Sélection par retrait logique. Fusion, duplication et multi-document non migrés. |
| Sauvegarde et finalisation · [MIG-106](01-documents/MIG-106-finalisation-standard-chiffrement-et-permissions.md) · [MIG-107](01-documents/MIG-107-enregistrement-transactionnel-et-reprise.md) | Implémenté et testé sur sous-ensemble | 7a53a6c et 48ec857. Pas de remplacement, chiffrement ou reprise durable. |
| Images, compression et graphisme · [MIG-105](01-documents/MIG-105-images-ouvertes-comme-documents.md) · [MIG-108](01-documents/MIG-108-compression-conservatrice-par-ressource.md) · [MIG-201](02-graphics/MIG-201-ressources-signatures-visuelles-et-crop.md) · [MIG-202](02-graphics/MIG-202-formes-traces-et-masque-visuel.md) · [MIG-203](02-graphics/MIG-203-ajout-de-texte-et-pipeline-de-fontes.md) · [MIG-204](02-graphics/MIG-204-tampons-texte-date-et-image.md) · [MIG-205](02-graphics/MIG-205-filigranes-groupes-et-pavage.md) | Non migré | Commandes absentes et options refusées. |
| Annotations et formulaires · [MIG-301](03-annotations/MIG-301-annotations-importees-markup-et-commentaires.md) · [MIG-302](03-annotations/MIG-302-lecture-et-classification-des-formulaires.md) · [MIG-303](03-annotations/MIG-303-sauvegarde-des-valeurs-et-verrouillage.md) · [MIG-304](03-annotations/MIG-304-aplatissements-selectifs.md) | Non migré | Témoins GREF et AcroForm refusés. |
| Index, biffage et édition texte · [MIG-401](04-advanced/MIG-401-index-natif-et-ocr-progressif-du-biffage.md) · [MIG-402](04-advanced/MIG-402-resolution-exacte-des-occurrences.md) · [MIG-403](04-advanced/MIG-403-extraction-des-spans-et-compatibilite-des-fontes.md) · [MIG-404](04-advanced/MIG-404-remplacement-de-texte-apercu-et-reindexation.md) · [MIG-405](04-advanced/MIG-405-reconstruction-irreversible-de-la-copie-biffee.md) · [MIG-406](04-advanced/MIG-406-contre-expertise-independante-de-confidentialite.md) | Non migré | Biffage désactivé jusqu’à preuve indépendante. |
| OCR et conversion · [MIG-017](00-foundation/MIG-017-preuve-ocr-natif-et-orientation.md) · [MIG-018](00-foundation/MIG-018-choix-docx-editable-et-visuel.md) · [MIG-501](05-ocr-conversions/MIG-501-pdf-ocrise-rotation-et-langues-hors-ligne.md) · [MIG-502](05-ocr-conversions/MIG-502-orchestration-des-conversions-et-noms.md) · [MIG-503](05-ocr-conversions/MIG-503-conversion-txt-et-html-autonome.md) · [MIG-504](05-ocr-conversions/MIG-504-conversion-png-jpeg-et-zip.md) · [MIG-505](05-ocr-conversions/MIG-505-docx-visuel.md) · [MIG-506](05-ocr-conversions/MIG-506-docx-editable-et-heuristiques-de-mise-en-page.md) | Non migré | Aucun fallback. Profil historique séparé. |
| Résilience, budgets et diagnostics · [MIG-601](06-resilience/MIG-601-ressources-file-et-annulation.md) · [MIG-602](06-resilience/MIG-602-diagnostic-local-pour-developpeurs.md) · [MIG-603](06-resilience/MIG-603-campagne-de-pannes-bornes-et-recuperation.md) | Implémenté non qualifié | 48ec857 et d71b235. Arrêt dur, saturation, crash et réconciliation à éprouver. |
| CI, paquets installés, notices · [MIG-013](00-foundation/MIG-013-controles-continus-sur-le-graphe-rust.md) · [MIG-701](07-distribution/MIG-701-installation-windows-x64-hors-ligne.md) · [MIG-702](07-distribution/MIG-702-installation-linux-amd64-hors-ligne.md) · [MIG-703](07-distribution/MIG-703-installation-macos-et-qualification-webkit.md) · [MIG-704](07-distribution/MIG-704-correspondance-binaires-sources-et-notices.md) | Hors périmètre MVP | 10cecdf. Assemblage local uniquement. |
| Revues de lots · [MIG-019](00-foundation/MIG-019-revue-des-fondations.md) · [MIG-109](01-documents/MIG-109-revue-des-operations-documentaires.md) · [MIG-209](02-graphics/MIG-209-composition-ordonnee-et-revue-graphique.md) · [MIG-309](03-annotations/MIG-309-revue-annotations-et-formulaires.md) · [MIG-409](04-advanced/MIG-409-revue-de-surete-et-des-interactions-complexes.md) · [MIG-509](05-ocr-conversions/MIG-509-revue-ocr-conversion-et-exports-combines.md) · [MIG-609](06-resilience/MIG-609-revue-des-budgets-et-de-la-bascule-reversible.md) · [MIG-709](07-distribution/MIG-709-revue-installee-des-candidats-natifs.md) | Hors périmètre MVP | Aucune revue déclarée. |
| Retrait Python et qualification finale · [MIG-801](08-retirement/MIG-801-repetition-de-bascule-et-visa-de-retrait.md) · [MIG-802](08-retirement/MIG-802-retrait-de-fastapi-et-python-du-produit.md) · [MIG-803](08-retirement/MIG-803-separation-definitive-qa-et-chaine-produit.md) · [MIG-809](08-retirement/MIG-809-requalification-apres-retrait.md) · [MIG-901](09-final-validation/MIG-901-documentation-du-produit-et-de-la-maintenance.md) · [MIG-902](09-final-validation/MIG-902-campagne-finale-de-non-regression.md) · [MIG-909](09-final-validation/MIG-909-dossier-de-decision-de-la-candidate.md) | Hors périmètre MVP | Historique préservé. Aucun retrait ou feu vert de diffusion. |

Reprendre sur le dernier code testé avec le guide ci-dessus. D’abord exercer les deux dialogues sur un bureau Linux équipé puis Windows 11 avec un nouveau dossier de sortie. Ensuite, soumettre au mainteneur les droits du candidat et l’isolation du worker avant d’étendre le graphe admis. Enfin, éprouver les erreurs après publication et la reprise de session. Le maintien de l’historique permet le retour explicite au profil précédent. Intégration par le mainteneur depuis l’hôte après revue, sans changement de branche dans le conteneur.
