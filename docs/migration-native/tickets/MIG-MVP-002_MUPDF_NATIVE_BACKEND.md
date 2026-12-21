# MIG-MVP-002 — Intégration de MuPDF dans le PDF Core Rust

> Agent : Codex Astra 6.3 Extra High.
> Priorité : P0 — Windows et Linux à égalité.
> Nature : implémentation applicative expérimentale, suite de MIG-MVP-001.
> Exécution : un agent, une session, checkout du conteneur existant ; aucun worktree supplémentaire.
> Branche d'intégration sur l'hôte : `migration/python-to-native`.
> Autorisation : développement et expérimentation locale avec MuPDF-rs/MuPDF C, après vérification des droits applicables ; aucune distribution publique, aucun changement de licence, aucun push.

## Contexte

MIG-MVP-001 a démontré une chaîne desktop Tauri → IPC → Rust → export PDF sans FastAPI ni Python, avec React, TypeScript, Vite, WebView et PDF.js conservés. Le moteur provisoire est une primitive Rust interne limitée aux structures PDF simples. Il ne doit pas devenir, par accumulation de correctifs, un moteur PDF généraliste de substitution.

Le mainteneur a validé sur son environnement :
- ouverture de `geometry.pdf` et véritable dialogue système d'ouverture ;
- rotation, déplacement et suppression de pages ;
- réouverture de la copie exportée dans un autre lecteur et préservation de l'original.

Restent à vérifier : undo/redo et export par véritable dialogue système. L'ouverture d'un PDF personnel a échoué avec le message de structure/opération non supportée. La fermeture a été signalée en échec, mais l'arrêt a été effectué avec Ctrl+C dans le terminal : cela ne démontre pas à lui seul un crash à la fermeture normale.

MIG-001 est historiquement BLOCKED ; ARCH-001 à ARCH-003 et les 71 tickets constituent un patrimoine technique à exploiter. Le présent ticket poursuit la stratégie MVP : implémenter une chaîne verticale utilisable, plutôt que rétablir les dizaines de prérequis organisationnels ou produire un nouvel audit général sans code.

## Décisions du mainteneur

- PDF Editor reste sous sa licence AGPL v3 actuelle ; ne modifier ni le texte de licence ni ses déclarations SPDX.
- **MuPDF est le moteur PDF généraliste retenu ; MuPDF-rs est la voie d'intégration Rust privilégiée**, avec extensions FFI C ciblées si nécessaires.
- Notre PDF Core reste une bibliothèque interne Rust indépendante de React et Tauri, responsable des opérations métier, des capacités, de la sécurité et du contrat documentaire. Pas de publication séparée prévue.
- L'expérimentation locale avec les composants MuPDF dont les droits sont vérifiés est autorisée. L'audit est limité aux composants réellement employés pour ce MVP, sans préjuger de la conformité finale d'une distribution.
- Aucune redistribution publique avant qualification complète des licences et validation du mainteneur.
- Windows 11 x64 (MSVC) et Linux x86_64 (GNU) sont deux cibles P0 de même niveau fonctionnel et de validation. Ne pas privilégier durablement l'une au détriment de l'autre. Documenter les versions réellement testées sans prétendre qualifier des minima non vérifiés.
- macOS reste une cible du projet à terme ; ne pas compromettre sa compatibilité, mais sa qualification n'est pas obligatoire pour ce MVP.
- Les tests Windows nécessitant le véritable bureau peuvent être exécutés manuellement par le mainteneur ; l'agent doit fournir un protocole ciblé, reproductible et court.

## Objectif

Remplacer le parseur provisoire dans le parcours desktop natif normal par un adaptateur MuPDF réellement opérationnel. Ouvrir des documents courants auparavant refusés, réaliser les opérations de pages et exporter une copie intègre sur **les deux plateformes**.

```text
Utilisateur → React / WebView / PDF.js (affichage conservé)
            → client TypeScript du contrat commun
            → IPC Tauri
            → PDF Core Rust (opérations, états, erreurs, intégrité)
            → adaptateur MuPDF-rs / FFI ciblée
            → MuPDF C (lecture et écriture PDF)
            → copie PDF exportée, vérifiée indépendamment
```

Pas de fallback automatique vers Python ou vers le parseur provisoire. Python peut rester un outil de QA et une référence historique explicitement sélectionnable, mais ne doit être ni installé ni invoqué pour faire fonctionner le mode natif livré.

## Inspection préalable obligatoire

Avant les modifications :
```bash
git status --short --branch
git branch --show-current
git rev-parse HEAD
git log -10 --oneline
```

Lire les AGENTS.md applicables, le ticket et journal MIG-MVP-001, ses commits intégrés, le code et les scripts de lancement natifs. Vérifier le registre et la continuité Git selon les procédures existantes ; ne pas supposer que les SHA des rapports sont présents tels quels après cherry-pick.

Consulter en priorité :
- `docs/migration-native/MIG-001_REPRISE.md`, `LICENSE_REVIEW.md`, `NATIVE_API.md` et les preuves de `experiments/migration-native/MIG-001/` ;
- architecture cible, ADR (notamment intégrité, worker/IPC), MIG-006, MIG-020 et critères pertinents de qualification ;
- MIG-003 (corpus/oracles), MIG-005 (contrat), MIG-009 (comparateur selon son état réel) ;
- PDF Core, commandes Tauri, gestion du document, undo/redo, export, tests et configuration Cargo/Tauri, packaging Linux et Windows.

Le dépôt est la source de vérité. Les chemins, commandes, versions et signatures d'API doivent être confirmés. Ne pas refaire l'audit ARCH-001 ni recréer le backlog.

## 1. Porte locale — provenance, droits et faisabilité (J0)

Définir un profil MVP minimal par cible : version épinglée de MuPDF-rs, mupdf-sys et MuPDF C (candidats historiques 0.8.0 / 1.27.2 à confirmer), options Cargo/native, shims éventuels, fontes et dépendances utiles. Désactiver OCR et conversion DOCX/Extract quand cela est techniquement possible et vérifiable. Ne pas supposer qu'un flag Cargo suffit à exclure une bibliothèque.

Réutiliser l'inventaire MIG-001 : distinguer composants réellement nécessaires à la compilation, ressources intégrées, runtime et outils de QA. Vérifier exactitude des versions/hashes, origine, licences et notices, modifications et obligations pour le profil expérimental sur chaque plateforme. Examiner explicitement l'écart Make/MSBuild, notamment les références Tesseract et Extract malgré certains flags désactivés. Vérifier les artefacts résultants, le linkage et les ressources effectives après compilation autorisée ; toute différence inattendue impose une nouvelle vérification avant usage.

Séparer clairement :
1. étude et compilation locale ;
2. incorporation et usage dans ce prototype local ;
3. distribution du produit final (non autorisée par cette mission).

L'accord du mainteneur porte sur le prototype local **sous réserve de droits effectivement établis**. Il ne tient pas lieu de licence tierce, ne résout pas une provenance réellement inconnue et ne constitue pas un visa de redistribution. Fonder les constats sur les textes et notices applicables aux versions retenues, pas seulement une déclaration de package. Si un composant indispensable reste ambigu, bloquer cette variante et exposer une solution concrète : exclusion démontrée, version justifiée, correction de configuration, clarification par le titulaire ou arbitrage ciblé. Pas d'intégration de composant non autorisé, pas de suppression des lignes inconnues pour obtenir un contrôle positif.

Consigner une preuve courte et vérifiable par profil dans le dossier du chantier. Si le gate historique de MIG-001 empêche indistinctement tout usage, proposer et documenter une porte dédiée au prototype correspondant à la décision du mainteneur, avec contrôle et témoins négatifs, sans affaiblir les contrôles de redistribution existants. Si un changement de contrôle excède cette décision ou une condition de licence reste indéterminée, suspendre uniquement l'action concernée et demander l'arbitrage indispensable. **MIG-001 reste BLOCKED pour sa clôture globale et la redistribution ; ne pas le marquer DONE.** Ne pas lever silencieusement les ADR ou autres visas.

En cas d'indisponibilité Windows, poursuivre les travaux locaux Linux permis, préparer la preuve Windows et conserver son état indépendant. Ne pas considérer les résultats Linux comme une preuve Windows.

## 2. Implémentation PDF Core et adaptateur natif (J1)

- Réutiliser le PDF Core et le contrat commun ; ne pas réécrire la couche IPC ni l'état frontend lorsqu'ils fonctionnent.
- Intégrer le moteur MuPDF-rs effectivement appelé dans le chemin normal. Vérifier l'API verrouillée ; compléter avec C/FFI seulement si une lacune réelle est démontrée.
- Documenter ownership, durée de vie, contextes MuPDF, libération des objets, remontée des erreurs C/Rust et thread-safety ; contenir unsafe à la frontière native.
- Utiliser des structures PDF robustes du moteur, sans les reparser avec les restrictions artificielles de MIG-MVP-001.
- Remplacer le parseur provisoire comme moteur normal. Le retirer s'il est devenu inutile ou le conserver isolé pour les tests/régression, sans fallback automatique ni second chemin de production concurrent.
- Exposer des capacités et erreurs explicites ; ne pas afficher une validation depuis un moteur simulé.
- Préserver les limites de ressources et gérer les entrées malformées, échecs de lecture/écriture et documents protégés. Donner des limites réalistes et ne les supprimer qu'avec des preuves.
- Étudier la gestion des crashs natifs selon les ADR. Si le worker supervisé est déjà en place, le préserver ; sinon privilégier un chemin réversible et documenter le risque résiduel d'exécution dans le processus Tauri. Ne pas prétendre avoir une sandbox si ce n'est pas le cas.

## 3. Périmètre fonctionnel et UX (J2)

| Fonction | Exigence |
|---|---|
| Ouverture et visualisation | PDF simples et PDF courants à structures complexes, dont xref/object streams et arbres de pages imbriqués dans des fixtures maîtrisées ; PDF.js conservé |
| Navigation/zoom/miniatures | Préserver le comportement actuel |
| Rotation, déplacement, suppression de pages | Effectivement appliqués via MuPDF, résultats vérifiés |
| Undo / redo, dirty state | Corrects pour toutes les mutations exposées ; navigation sans mutation |
| Export | Véritable dialogue système et écriture transactionnelle vers une copie |
| Réouverture | Vérifier le PDF exporté dans l'application et dans un lecteur indépendant |
| Annotations et formulaires préexistants | Ne pas refuser globalement la lecture ; préserver lors des opérations qualifiées, sinon refuser explicitement la mutation ou l'export avant écriture |
| PDF signés ou chiffrés | Détection, lecture si réellement prise en charge ; refuser les éditions non qualifiées, sans prétendre préserver les signatures numériques après modification |
| Multi-document | Préserver les fonctionnalités déjà exposées et l'isolation des états |
| Fermeture | Fermeture normale de la fenêtre, ressources libérées, aucun processus applicatif résiduel indu |
| Fonctionnalités non migrées | Désactivées avec un message clair |

Ne pas reporter la substitution du moteur pour introduire de nouvelles fonctionnalités. Conserver React/TypeScript/Vite, Tauri/WebView, composants et thèmes existants. Utiliser les coordonnées PDF natives et les transformations existantes ; ne pas dépendre du zoom/DPR pour l'export. Conserver une source de vérité pour état, undo/redo, sélection et dirty state. Identifier le moteur réellement actif dans les diagnostics de développement.

## 4. Intégrité, export et comportement en cas d'erreur

- Ne jamais modifier les originaux : copie de travail, contrôles des chemins (y compris alias/symlinks/hardlinks pertinents) et refus d'une destination identique au source. Pour ce MVP, pas d'écrasement de l'original.
- Préserver le texte, les vecteurs, les images, les boîtes de page, la rotation et les métadonnées/objets non ciblés dans le périmètre qualifié ; éviter toute rasterisation.
- Choisir une stratégie d'édition/écriture avec preuves de conservation, notamment pour annotations, widgets, ressources partagées et références de pages. La greffe standard de pages ne doit pas être considérée comme preuve de préservation des annotations.
- Écriture temporaire adaptée à la cible, contrôle du résultat et publication transactionnelle ; cas d'erreur, annulation et destination existante explicitement traités, différences Windows/Linux vérifiées.
- Tester l'absence de perte de contenu non ciblé et l'empreinte inchangée de l'original à l'aide d'oracles indépendants.
- La suppression de page n'est pas un biffage sécurisé. Ne pas prétendre que des données supprimées sont irrécupérables si ce n'est pas démontré ; conserver le biffage désactivé.
- Ne pas consigner de texte ou données privées dans les logs/fixtures. Un PDF personnel reste un essai facultatif sur la machine du mainteneur, sans transmission.

## 5. Compilation et exécution à parité Windows/Linux (J3)

Produire un même code source, un contrat IPC et des capacités communes pour les deux OS P0 ; documenter les adaptations de build et de dialogue nécessaires, sans branches fonctionnelles divergentes inutiles.

- Linux x86_64 GNU : compilation, tests Cargo et démarrage du vrai Tauri/WebKitGTK sur environnement graphique si disponible.
- Windows 11 x64 MSVC : configuration Rust/MSVC, dépendances C, WebView2, DLL/runtime et chemin de lancement natif Windows. Un build ou test WSL ne vaut pas build ou test Windows.
- Exécuter les contrôles de chaque cible depuis un environnement approprié lorsque possible. En cas d'absence de toolchain/licence/GUI/OS, distinguer exactement les résultats compilés, exécutés, vérifiés statiquement et non exécutés.
- Préparer un script/commande reproductible de build et exécution développeur sur chaque OS, et un package expérimental autonome si faisable et autorisé. Aucun besoin d'installer Python pour le mode natif. Aucun installateur mis en distribution publique.
- Vérifier les processus et ressources réellement utilisés, ainsi que l'absence de FastAPI/Python ou d'un fallback caché. Python reste autorisé pour les contrôles indépendants et les tests historiques.

L'ordre d'exécution dépend de la disponibilité des environnements, et non d'une priorité moindre accordée à Windows. Ne pas suspendre les progrès indépendants en attendant que le mainteneur lance le test Windows.

## 6. Tests automatisés et non-régression (J4)

Réutiliser MIG-003/MIG-005/MIG-009 et les scripts existants. Ajouter des fixtures synthétiques uniquement si une couverture manque. Utiliser les outils indépendants autorisés (par exemple QPDF, pypdf, Poppler selon disponibilité et adéquation) ; distinguer leur rôle QA du runtime livré.

- Cargo : compilation, tests unitaires/intégration, formatage, Clippy, erreurs et cycle de vie FFI ; vérifier que le moteur réel est utilisé.
- PDF : fixtures simples, plusieurs pages, xref/object streams, arbre de pages imbriqué, rotation/cadrage, texte/images, annotations et formulaires, PDF marqué signé et chiffré selon le périmètre ; blocages et fichiers invalides ; erreurs d'écriture et annulation.
- Tester le nombre, l'ordre, la rotation, les éléments non modifiés et les empreintes des fichiers sources ; utiliser contrôles visuels, structurels et fonctionnels indépendants adaptés. Pas d'exigence d'identité octet à octet entre exports.
- Frontend : Vitest ciblé, lint, typecheck, build, état, undo/redo, dirty state et capacités. Préserver les tests historiques et relancer les scénarios pertinents des composants partagés.
- E2E desktop réel : ouvrir, éditer, exporter et rouvrir dans la WebView avec IPC natif réel. Un test Playwright navigateur seul ne suffit pas. Distinguer dialogues instrumentés et dialogues système réels.
- Contrôler le démarrage sans Python, la fermeture normale, la libération des ressources et le retour d'erreur ; un arrêt Ctrl+C est un autre scénario, à ne pas confondre avec un crash.
- Rejouer les tests après la dernière modification pertinente. Noter les commandes réellement exécutées, versions, résultats, codes de sortie, nombres de tests, contexte et preuves. PASS, FAIL, NOT_RUN, BLOCKED ou N/A motivé.

Aucune modification de test pour masquer un défaut. Si une ancienne fonction volontairement désactivée échoue dans le mode MVP, la distinguer d'une régression sur les fonctions déjà exposées. Pas de campagne de benchmarks extensive ; relever uniquement les régressions manifestes affectant l'usage.

## 7. Remise Windows — QA manuelle ciblée au mainteneur (J5)

Si le vrai Windows n'est pas disponible pour l'agent, préparer **un guide court `QA_WINDOWS_MIG_MVP_002.md`** à côté du ticket et une commande PowerShell de smoke test réutilisable (script existant à étendre ou nouveau script léger si nécessaire). Réutiliser les contrôles automatisés : ne pas demander au mainteneur de rejouer manuellement des dizaines de tests unitaires.

Le guide doit être directement exécutable, avec commandes PowerShell exactes depuis la racine du dépôt hôte, prérequis et vérification (sans installation automatique de toolchain non autorisée), chemin de fixture, commande build/tests/lancement, et une manière de relever le moteur réellement actif. Aucune commande inventée : les valider contre les scripts réellement disponibles. Indiquer clairement les commandes réellement testées et celles à vérifier sur Windows. Grouper les tests automatisés pertinents en une commande, faire échouer explicitement le smoke test si une étape obligatoire échoue, imprimer un résumé et renseigner l'emplacement des preuves.

Préparer une fixture synthétique stable de quatre pages identifiables A, B, C, D (ou réutiliser une fixture équivalente avec son oracle), plus une fixture PDF courante complexe et une avec annotation/widget. Fournir l'empreinte attendue des sources, et si nécessaire un outil automatisé de contrôle des exports.

**Objectif : environ 10 à 15 minutes de manipulation après préparation/compilation**, hors temps d'installation ou de build. Limiter la checklist manuelle à ces six parcours, avec résultats attendus précis et lignes PASS/FAIL/NOT_RUN à compléter :

| ID | Action manuelle Windows | Attendu |
|---|---|---|
| W1 | Lancer en mode natif ; ouvrir la fixture A/B/C/D par le véritable sélecteur Windows | Fenêtre native, moteur MuPDF identifiable, 4 pages affichées ; pas de backend Python |
| W2 | Tourner B de 90°, déplacer D en première position, supprimer C ; undo puis redo de la suppression | Ordre final D/A/B, B à 90° ; undo D/A/B/C, redo D/A/B ; dirty state cohérent |
| W3 | Annuler le dialogue d'export puis exporter vers une nouvelle copie via le vrai dialogue Windows | Annulation sans écriture ; copie créée ; source intacte ; état conforme à la convention d'export documentée |
| W4 | Rouvrir la copie dans l'application et un lecteur indépendant ; lancer le contrôle d'export fourni | D/A/B dans cet ordre, rotation correcte, contenu conservé et empreinte source identique |
| W5 | Ouvrir la fixture complexe puis la fixture avec annotation/widget ; effectuer l'opération qualifiée indiquée | Affichage normal ; préservation démontrée ou refus explicite de la mutation si non qualifiée ; pas de perte silencieuse |
| W6 | Fermer la fenêtre par la croix, sans Ctrl+C ; relancer une fois | Sortie normale, aucun crash ni processus applicatif résiduel indu ; redémarrage réussi |

Adapter l'oracle des pages si une fixture existante est choisie, sans ambiguïté. Le guide précise quoi copier en cas d'échec (message, ID du parcours et log non sensible), et prévoit un **seul retour synthétique des résultats**. Un PDF personnel non confidentiel peut être essayé localement en plus, sans être nécessaire à la reproductibilité ni être envoyé à l'agent.

L'agent prépare ce parcours dans sa session ; le mainteneur peut l'exécuter après intégration locale autorisée des commits sur l'hôte. Ne pas passer le ticket DONE avant retour des preuves Windows et des autres critères requis ; un contrôle statique ou une checklist écrite ne vaut pas PASS.

## 8. Hors périmètre

- Réécriture du moteur PDF généraliste ; aucune interdiction définitive de primitives Rust/C maison pour un besoin futur justifié, mais pas de nouveau parseur parallèle dans ce MVP.
- OCR, DOCX et conversion avancée ; biffage sécurisé, édition de texte avancée, rétablissement exhaustif des fonctions historiques.
- Remplacement de PDF.js, migration vers une UI native Rust, accélération GPU, production web et redesign React.
- Qualification macOS complète, publication de PDF Core, retrait définitif du backend Python historique.
- Distribution publique, modification de licence, refonte exhaustive de MIG-001 ou nouveau programme de 71 tickets.

## 9. Ordre recommandé d'exécution et conduite Git

J0 : vérifier profils/droits et outils ; verrouiller les composants autorisés.
J1 : compiler l'adaptateur MuPDF ; démontrer une opération Rust hors UI sur une copie.
J2 : remplacer le moteur effectif derrière IPC et démontrer le parcours Tauri.
J3 : préparer/qualifier les deux plateformes en parallèle de leur disponibilité.
J4 : tests ciblés, intégrité, erreurs, vrais dialogues, non-régression.
J5 : préparer QA Windows courte, documenter preuves et limites, remettre les commits.

Rester sur **la branche de session initiale `agent/...` du gestionnaire Podman**. Pas de git switch, checkout de branche, nouvelle branche ou worktree ; l'absence d'un worktree dédié n'est pas bloquante. Ne pas modifier le gestionnaire `scripts/agent.py`, .agent ou les métadonnées de session. Le mainteneur fera l'intégration depuis l'hôte sur `migration/python-to-native` avec `make agent-apply`. Pas d'intégration dans main.

Réserver une seule mission active MIG-MVP-002 et respecter la continuité Git. Préserver les travaux hors périmètre ; aucun amend, rebase, reset/clean destructif, push, tag ou release. Si une référence Git manque, rechercher une preuve vérifiable sans fabriquer d'historique ; ne pas masquer l'échec. Ne pas faire repartir tous les tickets indépendants.

Créer plusieurs commits locaux cohérents (p. ex. qualification/profil, adaptateur natif, intégration/tests, documentation/QA), sans rendre le checkout durablement inutilisable. Avant/après les commits vérifier `git status --short --branch`, `git diff --check`, `git diff --stat`, `git show --stat --oneline HEAD` et le diff depuis la base de session.

## 10. Critères d'acceptation et statut

- [ ] Droits du prototype vérifiés pour chaque profil utilisé ; versions, notices et dépendances réellement incorporées rapprochées des preuves.
- [ ] PDF Core indépendant de Tauri et React ; MuPDF réellement utilisé, sans fallback vers le parseur provisoire ou Python.
- [ ] PDF courants complexes ouverts ; opérations de pages existantes fonctionnelles, undo/redo et dirty state validés.
- [ ] Originaux intacts, export transactionnel et réouverture validés indépendamment ; annotations/formulaires préservés ou mutation non qualifiée refusée avant écriture.
- [ ] Capacités, erreurs, limites et états correctement affichés ; fonctions sensibles non qualifiées désactivées.
- [ ] Windows et Linux : builds natifs, parcours desktop, absence de runtime Python, fermeture et vrais dialogues validés sur chacune des cibles ; qualifier le package expérimental autonome ou consigner ce qui manque.
- [ ] Tests obligatoires réellement exécutés, aucun résultat fictif, écarts historiques et manques distincts.
- [ ] Guide Windows ciblé, commandes et oracles reproductibles ; résultats du mainteneur consignés si exécution manuelle.
- [ ] Documentation pertinente actualisée, référence Python préservée, MIG-001 et suspension de redistribution préservés ; aucune clôture fictive des anciens tickets.
- [ ] Commits locaux, branche initiale conservée, aucun push ni changement main.

Proposer REVIEW uniquement lorsque tous les critères obligatoires propres à MIG-MVP-002 sont prouvés et que la revue requise peut s'effectuer. Si une cible/une fonctionnalité obligatoire manque, proposer PARTIAL (notamment Linux validé mais Windows en attente) ; si les droits ou une impossibilité technique empêchent l'intégration essentielle, BLOCKED. La clôture DONE reste du ressort du coordinateur/intégrateur avec validation des preuves et intégration autorisée.

## 11. Documentation et rapport final

Copier cette mission dans `docs/migration-native/tickets/MIG-MVP-002_MUPDF_NATIVE_BACKEND.md`, ou adapter le chemin à la convention du dépôt sans dupliquer le ticket. Conserver le cahier des charges initial ; ajouter un journal d'exécution daté, une section preuves Windows à compléter après retour et, selon la procédure existante, la revue indépendante. Actualiser le registre et la documentation de développement ciblée selon les rôles autorisés, pas les 71 spécifications. Référencer les tickets de couverture effectivement avancés, leurs critères non satisfaits, les ADR et les limites sans les déclarer DONE automatiquement.

Le rapport final doit tenir compte de la distinction entre **implémenté, réellement testé et approuvé** :

1. Statut proposé (PARTIAL/BLOCKED/REVIEW) et résumé utilisable.
2. Architecture réelle : versions du moteur, profil/FFI, chemin d'exécution, concessions, protections et parseur provisoire retiré/isolé.
3. Porte locale licences par cible ; preuves et inconnues restantes ; redistribution toujours interdite.
4. Tableau de couverture fonctionnelle et matrice Windows/Linux séparée (compilation, tests, vrai desktop, dialogues, intégrité, fermeture, runtime Python, package).
5. Commandes, résultats, codes de sortie, preuves des tests et limites. Identifier les tests restant à exécuter par le mainteneur.
6. Procédure de lancement Linux/Windows, lien vers le guide PowerShell et la checklist W1–W6.
7. Fichiers et commits locaux, base/HEAD, branche, propreté du checkout ; aucun push.
8. Prochaine action précise du mainteneur : revue/intégration locale puis tests Windows ciblés si non exécutés ; pas de lancement automatique d'une migration suivante.

**Instruction finale à l'agent : livrer de l'implémentation réelle et des preuves, pas un nouveau plan général. Si un blocage essentiel subsiste, préserver les avancées sûres et présenter une décision concrète, circonscrite et justifiée.**

## 12. Journal du 20 décembre 2026

**PARTIAL proposé.** Le prototype Linux ouvre et réorganise les deux PDF A/B/C/D, y compris le document à flux d’objets et arbre imbriqué. La copie a été rouverte dans la WebView et contrôlée indépendamment. La fermeture par la croix a révélé un défaut de permission Tauri, corrigé et retesté. Il reste à exécuter le [smoke test et les six parcours Windows](QA_WINDOWS_MIG_MVP_002.md), à rapprocher les artefacts MSVC des droits applicables et à obtenir une revue indépendante. Aucune diffusion du prototype.

### Base et continuité

- Checkout unique `/workspace`, branche fournie `agent/20261220T121447251668Z`, initialement propre à `01cb25c77f7cd854dc155de6f1b1350006119507`. Même tête locale pour `migration/python-to-native`. Aucune branche main dans ce clone. Contrôles par `git status --short --branch`, `git branch --show-current`, `git branch --list`, `git rev-parse HEAD`, `git log -10 --oneline` et `git worktree list --porcelain`.
- [MIG-MVP-001](MIG-MVP-001_NATIVE_BACKEND_MVP.md) est présent de `4ad231b` à `0d9a529`, avec Core `e1c06eb`, IPC/UI `9af6d9e`, tests `2cf5c56`, build `c7d7832` et protections `120db61`. Les preuves MIG-003 (`52a7a3c`, `cd143e6`) et MIG-005 (`350d0f3`, `5bf1c3b`) sont ancêtres de la base, vérifiées par `git merge-base --is-ancestor`. MIG-009 reste READY, sans comparateur intégré.
- **FAIL historique**, `python3 -B docs/migration-native/verify_history.py` retourne 1 après les six paires ARCH. Les objets originaux `42a3e05` et `e4ee75b` manquent. Les correspondances locales `b4e918d` et `d5dbdff` figurent dans [CONTINUITE_GIT](../CONTINUITE_GIT.md) et [MIG-001_REPRISE](../MIG-001_REPRISE.md). Rejouer avec l’archive de l’hôte. Aucun objet recréé.
- Mandat direct du mainteneur, une seule mission active, hors graphe des 71 tickets. Le contrôle `--session` historique traite les identifiants MIG à trois chiffres. Le contrôle du registre couvre désormais les deux mandats transversaux et leur exclusivité. Écart de procédure, la réservation a été committée après le début du travail local, avant les commits applicatifs. Le SHA de départ reste celui du gestionnaire.

### Moteur et périmètre réellement exercé

React conserve la sélection, le plan, son historique et l’état modifié. PDF.js rend les miniatures et les pages. Le client vérifie le profil, IPC 1.0, la capacité `compose`, le moteur annoncé, le nombre de pages et chaque rotation. Tauri conserve ses cinq commandes, le sous-ensemble strict du plan v2 de MIG-005 et les sélecteurs natifs. `native_info` renvoie les rotations et le motif éventuel de lecture seule. La commande de composition contrôle à nouveau les droits. Le profil historique `desktop:dev` reste sélectionnable séparément.

Le Core privé interdit le Rust unsafe dans son code et ne dépend ni de Tauri ni de React. Le parseur `syntax.rs` et son chemin de production ont été retirés. `mupdf` et `mupdf-sys` 0.8.0 appellent MuPDF C 1.27.2. Aucun shim maison ni repli Python. Le shell garde les octets immuables sous identifiant, avec une place provisoire pour valider un remplacement. Chaque ouverture ou composition utilise `spawn_blocking` et le verrou de session non bloquant. Aucun objet C ne traverse l’IPC ni ne reste dans la session.

`PdfDocument::from_bytes` copie la source dans un buffer MuPDF. Les objets de page puis la racine sont relâchés avant le document propriétaire. La composition consomme son document privé, y compris sur erreur. Dans le wrapper épinglé, `src/context.rs` initialise un contexte de base sous mutex pour la durée du processus et clone un contexte par thread, relâché par son destructeur. Le shim `wrapper/context.c` installe les verrous et coupe les diagnostics C par défaut. Les wrappers d’exception amont et `ffi_try!` remontent les erreurs prises en charge. Le Core et le shell ne communiquent que des codes stables. Un crash C ou un épuisement mémoire peut encore arrêter Tauri. Aucun worker supervisé ni sandbox. Les 256 Mio de `FZ_STORE_DEFAULT` concernent le cache partagé, sans plafond global de mémoire.

| Fonction | Résultat et limites sous Linux |
|---|---|
| Ouverture et consultation | PASS pour PDF classiques, xref et flux d’objets compressés, héritage, arbre à plusieurs niveaux, navigation, zoom, miniatures et thème. Un seul document actif comme dans le premier MVP. Réparations, parents incohérents, cycles, tailles ou géométries invalides refusés. |
| Organisation | PASS pour D/A/B, B à 90°, annulation de la suppression vers D/A/B/C puis rétablissement. Les deltas s’ajoutent une seule fois à la rotation source. Copie confirmée = nouvelle référence de l’état modifié. Annulation du dialogue = état conservé. |
| Intégrité | Les références des pages retenues sont réutilisées. Ressources, MediaBox et CropBox héritées sont matérialisées avant réécriture de Parent, Rotate, Kids et Count. Écriture MuPDF sans greffe ni rasterisation. Réouverture en mémoire et contrôle des identifiants et angles avant publication. **Les objets retirés peuvent rester récupérables.** |
| Annotations et protection | PASS en lecture seule pour liens, annotations, widgets, AcroForm, XFA et structures non qualifiées. Le pilote ouvre `gref-a.pdf` et vérifie le blocage. Marqueurs Perms, SigFlags et champs Sig protégés, sans validation cryptographique. Mot de passe requis = refus. Aucun engagement de conservation de signature. |
| Écriture | Copie neuve seulement, temporaire voisin, synchronisation, comparaison avant et après `persist_noclobber`, synchronisation du répertoire sous Unix. Refus de l’existant, des alias testés et de la sauvegarde après état incertain. Interruption injectée sans copie résiduelle. Flux NTFS refusés dans le code Windows, test conditionnel à exécuter. Courses adverses de remplacement d’ancêtres et panne électrique hors preuve. |
| Bornes | 25 Mio en entrée et sortie, 500 pages, 10 000 entrées xref, profondeur 32, plan de 256 Kio. Les tailles de flux bruts de contenu non chiffrés sont contrôlées. La sortie peut être allouée avant le contrôle de sa taille. Le profil ne propose ni OCR, ni conversion, ni édition avancée, ni biffage. |

### Porte locale et matrice des cibles

Le [profil de provenance](../../../experiments/migration-native/MIG-MVP-002/PROFIL_MUPDF.md) rapproche les textes, les empreintes des archives, les notices IJG/FTL, les composants C et le [graphe Cargo GNU](../../../experiments/migration-native/MIG-MVP-002/rust-gnu.tsv). Le mandat couvre l’étude, la compilation et l’utilisation locales du profil identifié. MIG-001 reste **BLOCKED**. Les obligations de transmission, le Producer, la fourniture des sources, les redistribuables et la revue globale restent ouverts. Licence du projet et contrôles historiques inchangés.

GNU Make incorporait encore les objets URW avec le seul réglage Base14. Le profil final vide `FONT_BIN` et désactive la césure et l’ICC intégré. `ar t` compte 206 membres dans libmupdf.a et 137 dans libmupdf-third.a. L’inventaire contient FreeType, IJG, jbig2dec, OpenJPEG, zlib et LCMS2MT. Le contrôle `ar`/`nm` retrouve le writer et ne retrouve aucun des marqueurs de ressources ou moteurs exclus recherchés. `nm` sur les deux exécutables retrouve `pdf_open_document_with_stream` et `pdf_write_document`. `ldd` retrouve GTK et WebKitGTK, sans libpython ni MuPDF dynamique. Deux copies altérées, checksum du wrapper et membre `unexpected.zip.o`, sont refusées séparément par le contrôle Node avec code 1. Journaux locaux `gate-lock-negative.log` et `gate-resource-negative.log`.

Sous MSVC, le projet amont référence notamment Tesseract et Extract malgré les options Cargo. La surcharge de projet [mupdf-mvp.targets](../../../apps/desktop/src-tauri/mupdf-mvp.targets) retire les références et modules hors profil. L’inspection `dumpbin` du résultat doit réussir avant lancement. Toute dérive exige un nouvel examen. La lecture des sources MSBuild et la préparation de la commande ne qualifient ni les archives, ni les DLL, ni les termes des composants installés sur l’hôte.

| Contrôle | Linux GNU x86_64 | Windows 11 x64 MSVC |
|---|---|---|
| Profil et droits du prototype | PASS sur le périmètre GNU ci-dessus | NOT_RUN pour les artefacts et prérequis locaux |
| Compilation et tests | PASS, deux builds et 23 tests Rust | NOT_RUN, smoke PowerShell préparé |
| Bureau et IPC réels | PASS, Tauri/WebKitGTK avec sélecteurs instrumentés puis profil normal | NOT_RUN, WebView2 |
| Dialogues système | PASS, GTK via Zenity, ouverture, annulation et copie | NOT_RUN W1–W3 |
| Intégrité et réouverture | PASS, WebView, QPDF, pypdf et Poppler | NOT_RUN W4–W5 |
| Runtime sans Python | PASS, PATH limité au répertoire du binaire en QA, à Zenity en mode normal. Aucun serveur lancé. | NOT_RUN W1 et dépendances du binaire |
| Fermeture et relance | PASS, croix, code 0, relance et nouvelle sortie 0 | NOT_RUN W6 |
| Répertoire de développement | PASS, binaire debug avec assets intégrés et notices, WebView et bibliothèques système requises | NOT_RUN |
| Paquet autonome sur poste vierge | NOT_RUN, bibliothèques et sélecteur système à qualifier | NOT_RUN, SDK, CRT, DLL, WebView2 et installation à qualifier |

### Rejeu et résultats

Hôte Debian 12 x86_64 GNU, noyau 6.6.87.2-microsoft-standard-WSL2, Rust 1.94.0, GCC 12.2, libclang 14, Node 22.22.0, npm 10.9.4, WebKitGTK 2.50.6 et GTK 3.24.38. Outils de recette Python 3.11.2, pypdf 6.14.2, QPDF 11.3.0 et Poppler 22.12.0. Les outils manquants ont été préparés localement sous `.cache/mvp002`. Les journaux, captures, copies et binaires sont des preuves locales ignorées par Git. Les PDF versionnés sont synthétiques et reproductibles.

Sur un poste Linux équipé, suivre les [prérequis et commandes](../../getting-started/DEVELOPMENT.md#prototype-desktop-natif). Depuis la racine, `npm ci --prefix apps/web` puis `npm ci --prefix apps/desktop`. Lancer `npm --prefix apps/desktop run native:dev` pour les vrais dialogues ou `npm --prefix apps/desktop run native:qa` pour les choix instrumentés. Dans ce conteneur, compilation et exécution ont été séparées pour fournir à WebKit ses chemins système sous PRoot. Le test a utilisé Xvfb et Openbox avec rendu logiciel. Le script npm combiné de lancement reste à rejouer sur un poste équipé normalement.

| Commande ou essai exécuté | Résultat et preuve |
|---|---|
| `npm ci` dans les deux applications, puis dans apps/web `npm run lint`, `npm run typecheck`, `npm run typecheck:e2e`, `npm run build` | PASS 0. Avertissement de taille des chunks Vite. |
| Dans apps/web `npm test -- --run src/native` et `npm test -- --run --maxWorkers=2` | PASS 0, 4 tests ciblés puis suite complète de 459 tests sur 85 fichiers. Premier passage sans limitation de workers pendant la compilation, FAIL 1 avec 2 délais dépassés et 3 recherches de couche d’édition infructueuses. Rejeu sans changement des assertions. Voir `vitest.log` et `vitest2.log`. |
| `npm --prefix apps/desktop run native:build` puis même commande avec `-- --qa` | PASS 0 pour les deux. Après ajout du relevé GNU, `cmp` confirme les mêmes exécutables que ceux lancés et les deux notices de profil conformes au dépôt. Voir `stage-normal.log` et `stage-qa.log`. |
| Dans apps/desktop/src-tauri, `cargo fmt --all -- --check` et `env -u TAURI_CONFIG cargo check --locked` | PASS 0, format et shell historique. Un essai natif initial sans configuration embarquée a été rejeté par build.rs. Utiliser le build npm avant les contrôles natifs. |
| Dans ce même dossier avec `export TAURI_CONFIG="$(cat tauri.native.conf.json)"`, `cargo test --workspace --locked --features native-mvp` | PASS 0, 6 Core + 12 bibliothèque + 5 binaire. Quatre threads successifs, huit cycles chacun, alternent échec d’ouverture, composition et réouverture. Couverture des erreurs de plan, des fichiers malformés et protégés, des alias et de l’écriture interrompue. Voir `final-suite.log`. |
| `cargo clippy --workspace --locked --features native-mvp --all-targets -- -D warnings` et `cargo clippy --locked --features native-qa --bin pdf-studio-local -- -D warnings` | PASS 0. |
| Dans experiments/migration-native/MIG-MVP-002, `python -B generate.py` puis `python -B verify.py` | PASS 0, régénération à l’identique et vérification des quatre SHA sources. Les originaux ont aussi été contrôlés après chaque série d’exports. |
| `python -B verify.py --source NOM COPIE` sur pages, complex et geometry | PASS 0 pour les trois sorties Rust dans `data/output/MIG-MVP-002/core-final-Hfg2Ig` via `PDF_CORE_QA_DIR` pointant sur un répertoire neuf absolu. QPDF puis pypdf strict contrôlent la syntaxe, les références de pages, rotations, cinq boîtes, UserUnit, texte, flux vectoriels, images et métadonnées. Geometry donne 180°, 0°, 270°. |
| Tauri instrumenté `native-qa-oEEGmi/pdf-studio-local` | PASS 0, `native-qa PASS step=9`. Ouverture de complex, édition, undo/redo, annulation puis copie, réouverture, zoom, thème et lecture seule de gref-a, puis destruction réelle de la fenêtre. Journal `replay-fixedqa.log`. |
| Tauri normal `native-mvp-ZG4ieM/pdf-studio-local` piloté via xdotool | PASS 0 avec dialogues GTK de Zenity. Les premières saisies automatisées ont manqué le champ ou la sélection de page. Rejeu après attente de la fenêtre active. Captures opened, undo, redo, cancel, confirm et reopen dans `data/output/MIG-MVP-002/linux-final-RxWUVJ`. |
| `python -B verify.py` pour pages et `--source complex` pour la QA desktop, `pdftotext`, `pdftoppm -cropbox -r 72 -png` sur sources et copies | PASS 0. D/A/B confirmé, B à 90°. Sur les deux parcours, D et A identiques au rendu source. Après rotation du rendu source de B, 77 pixels différents sur 50 784, soit 0,152 %. Les flux sont identiques. La comparaison visuelle ne garantit aucune fidélité universelle. |
| PowerShell 7.4.19 GNU, analyse du script via `Parser.ParseFile` et exécution isolée de `Invoke-Checked` sur `/bin/true` et `/bin/false` | PASS 0 pour la syntaxe et la remontée d’un code non nul. Aucun MSVC ni WebView2 exécuté. |
| `python3 -B docs/migration-native/check.py` et `python3 -B -m unittest discover -s docs/migration-native -p 'test_session.py'` depuis /workspace | PASS 0, 71 tickets, 104 arêtes, 34 niveaux et 6 tests. Le même test lancé depuis le sous-dossier refuse le mauvais checkout comme prévu. |
| Pytest FastAPI, Playwright navigateur complet, macOS, installation vierge et tests de panne du processus C | NOT_RUN. Le moteur historique et les composants partagés sont inchangés. Le parcours visé passe par la WebView desktop. Aucune parité générale déduite. |

**Fermeture.** Avant correction, la croix et Alt+F4 laissaient la fenêtre présente. Les deux instances bloquées ont été arrêtées explicitement (143). La fermeture validée par `onCloseRequested` appelle `destroy()`. Le profil natif autorise désormais exclusivement `main` à effectuer cette opération. La QA demande la fermeture et attend l’événement Destroyed et une sortie 0. Avec la copie rouverte, fermeture par la croix, puis relance et deuxième fermeture, codes 0 dans `replay-fixed.log` et `replay-fixed2.log`. Les deux enfants WebKit étaient terminés mais non récoltés par le PID 1 du conteneur (état Z). Lors du rejeu avec un parent de test utilisant `PR_SET_CHILD_SUBREAPER`, les deux enfants ont été récoltés par `wait` après la fermeture normale, aucune tâche restante, code 0 en QA et dans le profil normal. Aucun Ctrl+C utilisé pour conclure à un crash.

**Empreintes des preuves locales** sous `apps/desktop/build` pour les exécutables et `data/output/MIG-MVP-002` pour les copies. Les empreintes des copies identifient ces essais précis. L’oracle porte sur le contenu et l’intégrité.

| Artefact | SHA-256 |
|---|---|
| Profil normal, également `native-mvp-N16BYj` | `3ab3e2ae6c29cad5de273aabed4ea95e2e6b720e93fdf837ef262a59d744f599` |
| Profil QA, également `native-qa-zdzRrG` | `5f10e7293d5a2f45c4199bb6bc19b7cfb8699bddad55ed152cbf9c14f89f37e8` |
| `linux-final-RxWUVJ/copy.pdf` et `core-final-Hfg2Ig/pages.pdf` | `ecc1889066190429664da26c9aa337ba2507e5ce5464f50076d70a997794250b` |
| `desktop-VfTG4z/copy.pdf` | `87bd62d35fbb1aaf9f2f184161d0a965de502f99884dca912b73ec1c793e8920` |
| `core-final-Hfg2Ig/complex.pdf` | `76db32e15d897c0879041ef0fcd6cd899d1fe3ff7b807ea3215a4140f90c1fa4` |
| `core-final-Hfg2Ig/geometry.pdf` | `b3eae0c097ba41ca8a9539c0847e091fd0cdc3c903c046a7a26090d1d8ade4c0` |

### Couverture et remise Git

- [ADR-001](../adr/ADR-001-core.md) et [ADR-002](../adr/ADR-002-processus.md), progrès pour MIG-006, MIG-008 et MIG-010. Restent la qualification de la greffe générale, l’audit de sûreté FFI et la décision mesurée sur le worker de MIG-007.
- [ADR-003](../adr/ADR-003-contrats.md) et [ADR-004](../adr/ADR-004-integrite.md), progrès pour MIG-011, MIG-012 et MIG-014. Restent le contrat complet, la supervision, le comparateur de MIG-009 et les épreuves Windows. Aucun effacement sécurisé ni validation de signature.
- [ADR-005](../adr/ADR-005-distribution.md), préparation du banc de MIG-020 et de l’assemblage de MIG-015. Restent les postes vierges, le relevé Windows, les visas et la distribution. Les cinq ADR conservent leur état PROPOSED.

| Commit local | Périmètre |
|---|---|
| `db4bca6` | Registre, contrôle des deux mandats et tests de session |
| `910a688` | Core MuPDF, Cargo, Make/MSBuild, corpus synthétique, provenance et oracles |
| `0e45da1` | Contrôle d’archives, commandes Tauri, publication, React et pilote WebView |
| `df79d38` | Permission de fermeture limitée au prototype et test de destruction |
| `66fa1e4` | Cycles FFI, témoins supplémentaires, smoke PowerShell et guide W1–W6 |
| `c04cb2938576c7bd74f9e6aafe1b59b5fa6c6c65` | HEAD de réalisation, relevé Cargo GNU et assemblage des notices |

Le commit documentaire suivant contient ce journal, le registre PARTIAL, README, DEVELOPMENT, DESKTOP et MVP_STATUS. Pour relever sa tête exacte sans autoréférence, exécuter `git log -1 --format=%H -- docs/migration-native/tickets/MIG-MVP-002_MUPDF_NATIVE_BACKEND.md`. Contrôles de remise avec `git status --short --branch`, diff et index `--check` et `--stat`, `git worktree list --porcelain`, `git show --stat --oneline HEAD` et diff depuis `01cb25c`. À la remise, le contrôle de propreté exige une sortie vide de `git status --porcelain` après le commit documentaire. Branche initiale conservée, aucun push, changement de branche, tag, fusion ou lancement du ticket suivant.

## 13. Preuves Windows à compléter par le mainteneur

Après revue des commits et application locale autorisée sur l’hôte via `make agent-apply`, suivre le [guide Windows](QA_WINDOWS_MIG_MVP_002.md). Depuis la racine dans Developer PowerShell x64, exécuter [le script](../../../scripts/windows-mig-mvp-002.ps1) avec `.\scripts\windows-mig-mvp-002.ps1`, puis lancer le profil normal comme indiqué dans le guide. Prévoir un retour synthétique unique avec SHA appliqué, Windows, MSVC, WebView2, résultat du smoke, W1–W6 et les éventuels messages filtrés.

| Preuve | État au 20 décembre 2026 | Résultat et preuve à joindre |
|---|---|---|
| Versions, profil, archives C, dépendances DLL, tests et WebView2 | NOT_RUN | Transcription filtrée, SHA et versions |
| W1 · ouverture, moteur, absence de Python | NOT_RUN | |
| W2 · rotation, ordre, suppression, historique | NOT_RUN | |
| W3 · annulation et copie neuve | NOT_RUN | |
| W4 · réouverture et contrôle indépendant | NOT_RUN | |
| W5 · objet compressé et widget en lecture seule | NOT_RUN | |
| W6 · fermeture par la croix et relance | NOT_RUN | |

## 14. Revue indépendante

En attente. Le relecteur distinct de l’auteur consignera identité, date, SHA, contrôles relancés, observations sur les droits et l’intégrité, preuves Windows, risques résiduels et verdict. Aucun passage à REVIEW, VALIDATED ou DONE sur la seule base de ce journal.

## 15. Reprise du 20 décembre 2026 — E0425 sur MSVC x64

Le mainteneur a signalé un échec de compilation du wrapper `mupdf 0.8.0` avec
LLVM 23.1.7, Rust 1.97.1 et MSVC 14.44.35207. Le constat Windows porte sur la
compilation initiale. La nouvelle recette Windows reste à effectuer.

### Diagnostic et correction

L’[issue amont 284](https://github.com/messense/mupdf-rs/issues/284) décrit
l’absence de `max_align_t` dans les bindings C générés avec MSVC. Dans le
constructeur générique de `NativeDevice`, Rust doit résoudre le nom du type
avant de pouvoir vérifier l’alignement. Le tag publié 0.8.0, commit
`deaacc87c4cea6a2146e90e00e0d5658c911277b`, ne contient pas la définition locale.

Le [commit amont b6220a0](https://github.com/messense/mupdf-rs/commit/b6220a0ec675f92068ca073fea4dab649151b39a)
corrige ce cas et renomme aussi des API de lecture. Seul le bloc de neuf lignes
de [src/device/native.rs](../../../apps/desktop/src-tauri/vendor/mupdf-0.8.0/src/device/native.rs)
a été repris sur la version publiée. Sous `cfg(target_env = "msvc")`, le type local
`#[repr(C, align(8))] struct max_align_t(f64);` prend le pas sur l’import générique,
même si une version de bindgen émet à nouveau ce nom. Les autres cibles conservent
le type C généré. L’assertion constante `align_of::<D>() <= align_of::<max_align_t>()`
reste inchangée et rejette à la compilation un type trop aligné.

Le [workspace Cargo](../../../apps/desktop/src-tauri/Cargo.toml) utilise
`[patch.crates-io]` pour le wrapper seul. La [provenance de la copie](../../../apps/desktop/src-tauri/vendor/README.md)
et le [profil local](../../../experiments/migration-native/MIG-MVP-002/PROFIL_MUPDF.md)
décrivent les contrôles de contenu. Aucun fichier du registre Cargo modifié par
le correctif. Aucune mise à niveau de mupdf-sys, bindgen ou MuPDF C, aucune
modification du contrat IPC ou des fonctionnalités PDF. Le verrou conserve le
SHA-256 de mupdf-sys. Cargo ne fournit pas de checksum de dépendance locale,
donc le lanceur vérifie l’empreinte des 67 fichiers de la copie et le manifeste
effectivement compilé avant de préparer le prototype.

### Preuves de la reprise

- Branche fournie `agent/20261220T232232228955Z`, base propre
  `5e3efc65c74e2a14cb06cdab6a92e1527ba2782e`, identique à la référence locale
  `migration/python-to-native`. Les sept commits de la livraison précédente sont
  présents dans cette base sous les identifiants locaux `c667f5b`, `380d647`,
  `66ea4c5`, `2730fef`, `afb7728`, `c197c06` et `5e3efc6`.
- Debian 12 x86_64 GNU, Rust 1.97.1, GCC 12.2, libclang 14 et bindgen 0.72.1.
  Toolchain, cible Rust MSVC et bibliothèques Linux préparées sous
  `.cache/mvp002-msvc` dans cette session. Les premières compilations ont
  identifié des dépendances de l’hôte absentes (libclang/ICU, zlib, protocoles
  X11 et shared-mime-info). Elles ont été fournies localement.
- PASS 0 pour `cargo metadata --locked --format-version 1 --features native-mvp --filter-platform x86_64-pc-windows-msvc`.
  Un seul wrapper 0.8.0, résolu dans `vendor/mupdf-0.8.0`, et mupdf-sys 0.8.0
  issu de crates.io. Le diff du verrou retire uniquement les champs source et
  checksum du wrapper.
- PASS ciblé de compilation croisée avec `rustc --target x86_64-pc-windows-msvc --edition=2021 --crate-type=lib --emit=obj`.
  Le banc local a extrait l’import, la déclaration et le bloc constant des
  sources avant/après, puis instancié des types alignés sur 8, 16 et 32 octets.
  Sans définition générée, la version initiale reproduit E0425 dans les trois cas.
  Avec le correctif, 8 compile en objet PE x86-64, 16 et 32 échouent par E0080
  comme attendu. Même résultat avec une définition homonyme présente dans
  l’import. Les 12 cas ont donné le résultat attendu (`cross.log`).
  Ce banc isolé ne compile ni le C sous MSVC ni l’application Windows.
- PASS 0 pour `cargo test --locked -p pdf-core` avant et après correction,
  6/6 à chaque passage. PASS 0 pour `cargo fmt --all -- --check` et
  `cargo clippy --locked --offline -p pdf-core --all-targets -- -D warnings`.
  Commandes Cargo lancées depuis `apps/desktop/src-tauri`.
- Contrôle du profil sur copies isolées, échec attendu si la somme de mupdf-sys,
  un fichier du wrapper ou le chemin du manifeste Cargo est modifié. Un verrou
  en CRLF est accepté. Comparaison avec l’archive vérifiée, un seul fichier Rust
  différent et licence inchangée.
- PASS 0 sous Linux pour `node experiments/migration-native/MIG-MVP-002/check-alignment.mjs`.
  Le [test versionné](../../../experiments/migration-native/MIG-MVP-002/check-alignment.mjs)
  instancie le véritable `Device::from_native` de la bibliothèque compilée. Le
  `max_align_t` généré sur GNU x64 a un alignement de 16 octets. Les cas 8 et 16
  compilent, le cas 32 échoue sur l’assertion avec E0080. Une compilation
  limitée à `cargo check` ne suffirait pas pour ce test.
- PASS 0 pour `npm --prefix apps/desktop run native:build` puis la variante
  `-- --qa`. Le profil et les archives ont été vérifiés pour les deux builds.
  PASS 0 pour `cargo test --workspace --locked --features native-mvp` avec
  `TAURI_CONFIG` chargé depuis tauri.native.conf.json, 23 tests sur 23.
- PASS 0 pour le binaire QA Linux `native-qa-oOx9QS/pdf-studio-local` sous
  Xvfb et PRoot avec WebKitGTK 2.50.6 et les choix de fichiers instrumentés,
  `native-qa PASS step=9` et sortie de l’application 0. Les deux enfants
  WebKit terminés restent en état Z sous le PID 1 de ce conteneur comme au §12.
  PASS 0 pour `python3 -B experiments/migration-native/MIG-MVP-002/verify.py --source complex data/output/MIG-MVP-002/desktop-5w9mSW/copy.pdf`
  avec QPDF 11.3.0 et pypdf 6.14.2. SHA-256 de cette copie
  `b393847b09c1ddff1aa888bf469dbbe14ffb891212d719a6f1af8bd76564e64b`.
  Aucune nouvelle recette des dialogues système pour ce correctif de compilation.
- PASS 0 pour `python3 -B docs/migration-native/check.py` et les 6 tests de
  session lancés depuis la racine. Preuves locales ignorées dans
  `.cache/mvp002-msvc`, notamment `baseline.log`, `core.jsonl`, `cross.log`,
  `align-final.log`, `desktop-final.log`, `workspace.log` et `qa-run.log`.

### Remise au mainteneur

**PARTIAL maintenu.** Windows natif indisponible dans cette session. Rejouer
[le contrôle ciblé E0425](QA_WINDOWS_MIG_MVP_002.md#rejeu-ciblé-de-lerreur-e0425)
dans Developer PowerShell x64 avec la toolchain signalée. Le script Windows complet
inclut ce test avant le build Tauri. Sous MSVC, le cas 8 doit compiler et les
cas 16 et 32 doivent être rejetés par E0080. Ajouter le résultat de ce contrôle
au retour du §13. Les autres preuves Windows et la revue restent ouvertes.
MIG-001 et la suspension de redistribution restent inchangés.

Commits locaux de reprise sur la branche fournie, sans push ni intégration.
`517767d` enregistre la reprise, `b9d3c60` intègre le rétroportage et le contrôle
de provenance, `11380af` ajoute le test de compilation et le rejeu Windows.

## 16. Vérification du socle le 21 décembre 2026 pour MIG-MVP-003

Le mainteneur rapporte un **PASS automatisé Windows x64 MSVC** pour le build, les archives
MuPDF, Rust/TS, WebView2, les oracles, les quatre SHA-256 source et QPDF sur la copie.
Il indique `data/output/MIG-MVP-002/windows-20261220T234216340Z`. Ce dossier local
n’est pas présent dans cette session Linux. Aucune validation manuelle Windows n’en est déduite.

Au départ `4ca1ca2441dcd4d55cbd9f7e08933dcbe45b3220`, les commits `40c07c2`, `810eedf`
et `842daba` sont présents. Le patch Cargo vise le wrapper local 0.8.0. Le type aligné sur
8 octets sous MSVC conserve l’assertion de NativeDevice. Le contrôle du profil vérifie le
vendor, le verrouillage de mupdf-sys et les archives C. Sous Linux GNU, Core 6/6 et Tauri
WebKitGTK étape 9 ont réussi avant extension. QPDF et pypdf ont validé
`data/output/MIG-MVP-002/desktop-tcEwq1/copy.pdf` (SHA-256
`e74a666c0e0040103ff6759269b53abd5dcd3736301a9000ac61af3db4ad636d`).
Le [rapport de la suite](MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md#exécution-du-21-décembre-2026)
détaille le nouveau test d’intégration et l’adaptation des chemins de recherche rustc à Cargo 1.100.1.
MVP002 reste **PARTIAL**. Revue, recette manuelle Windows, autonomie du paquet et droits
de redistribution restent ouverts.
