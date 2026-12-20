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
