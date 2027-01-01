# PAGES-001 — Organisation intradocument des PDF complexes

**Famille :** PAGES  
**Priorité :** P0  
**Statut initial :** à réserver  
**Profil cible :** desktop natif Tauri / PDF Core Rust / MuPDF  
**Orchestrateur :** Sol Medium  
**DEV :** Sol High  
**QA indépendante :** Luna si disponible ; Terra Medium en repli  
**FIX :** Sol Medium ou Sol High selon la difficulté  
**USER :** mainteneur

## 1. Contexte et objectif

MIG-MVP-004 reste PARTIAL. Sur douze PDF complexes non protégés de sa campagne, la rotation a été obtenue sur douze, le déplacement sur sept, mais la suppression et la duplication sur un seul. Le mainteneur a constaté que certaines opérations ordinaires d'organisation ne répondent toujours pas à ses besoins, notamment l'ajout et la suppression de pages.

Le ticket QA-CORPUS-001 a fourni six PDF synthétiques, des attentes indépendantes et des oracles vérifiés. INFRA-002 permet de mettre à disposition les trois références privées hors Git par montage optionnel en lecture seule. La qualification du montage après renouvellement par agent-apply reste à consigner séparément. Ne pas traiter ces tickets comme une preuve de qualification du produit.

**Objectif de PAGES-001 :** rendre utilisables les modifications du nombre et de l'ordre des pages dans un même document, sans corruption silencieuse du catalogue, des relations, des annotations ou du contenu des pages restantes.

Priorités :

1. Suppression d'une ou plusieurs pages.
2. Duplication d'une ou plusieurs pages dans le même PDF.
3. Insertion de page vierge, notamment à partir de la primitive native existante si son état est confirmé.
4. Non-régression du déplacement, de la rotation, de l'annulation/rétablissement et de l'export.

**Découpage assumé :** ce mandat couvre les opérations intradocument. L'ajout depuis un autre PDF, l'extraction vers un nouveau document et la fusion interdocument relèvent de PAGES-002. Ne pas élargir le présent ticket à la greffe générale.

## 2. Inspection préalable, diagnostic et réservation

Depuis la racine :

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git log -5 --oneline
```

Lire les instructions applicables et inspecter les documents et fichiers réellement concernés :

- `AGENTS.md`, `docs/migration-native/AGENTS.md`, `docs/agent-workflow.md`, registre et modèle de ticket par fonctionnalité ;
- `docs/features/README.md`, `FEATURE_PARITY.md`, `TEST_STRATEGY.md`, `NATIVE_API.md` et les contrats de publication/intégrité ;
- MIG-103/104 et rapports MIG-MVP-003/004 pertinents, sans relire tout le backlog ;
- `experiments/migration-native/QA-CORPUS-001/README.md`, `manifest.json`, `expectations.json`, générateur, `oracle.py` et tests ;
- les fixtures et oracles historiques pour organisation, labels, liens, signets, annotations, géométrie, formulaires et catalogues complexes ;
- les modules Core de navigation, relations, édition et composition, les contrats IPC, l'adaptateur natif et la couche interface/historique de l'organisation.

Vérifier l'état réel du dernier candidat, de la référence centrale et des tickets préparatoires. Le mainteneur a accepté le passage à PAGES-001 ; consigner cette décision selon le registre, en préservant les résultats NOT_RUN et les réserves existantes. Ne pas déclarer une intégration ou un visa humain non démontré. Réserver PAGES-001 conformément au workflow en vigueur, sans réservation concurrente.

### Diagnostic obligatoire avant modification

Reproduire les cas pertinents sur les fixtures synthétiques actuelles. Établir une matrice **avant/après**, opération par opération, distinguant :

- opération disponible ou désactivée dans l'UI ;
- refus avant mutation du plan, ou échec lors de la composition/publication ;
- résultat de l'export et réouverture indépendante ;
- type de restriction réellement invoqué : permission, signature, relation, catalogue, widget, structure balisée, anomalie d'objet ou autre ;
- comportement de la version de référence historique si elle existe localement et est pertinente, sans modifier cette référence.

Identifier les limitations du Core et celles de l'UI. Ne pas considérer un refus générique ou un bouton désactivé comme une preuve de compatibilité. Ne pas extrapoler à partir d'une simple ouverture.

Si un cas décrit par le mainteneur n'est pas reproductible, consigner le diagnostic et ne pas inventer une cause. Conserver les preuves des échecs initiaux.

## 3. Périmètre contractuel

### A. Identité des pages et état de l'éditeur

Réutiliser le modèle natif de plan/document existant. Une page doit être identifiée par son occurrence stable dans le plan, indépendamment de son index courant.

- Suppression : seules les occurrences sélectionnées sont retirées.
- Duplication : chaque nouvelle occurrence a une identité distincte ; son contenu et ses boîtes restent ceux de la page d'origine.
- Insertion : la nouvelle page reçoit une identité distincte.
- Déplacement et rotation : préserver les identités des pages restantes.
- Les plans, historiques et états dirty des onglets ouverts restent indépendants.
- Une opération réussie est annulable/rétablissable conformément aux mécanismes existants ; une opération refusée ne crée ni entrée d'historique, ni dirty state, ni changement de sélection trompeur.
- Après modification, maintenir une sélection et une page visible cohérentes. Après suppression, sélectionner la page suivante disponible, ou la précédente si la dernière a été retirée. Ne pas laisser un index obsolète.
- Interdire la suppression de toutes les pages si le modèle produit ne supporte pas un document vide. Refus avant mutation, explication claire.

### B. Suppression de pages

Permettre la suppression d'une ou plusieurs pages sur les catalogues passifs des profils qualifiés.

Pour les pages conservées :

- préserver contenu texte, raster et vectoriel, ressources, boîtes, rotations et apparences ;
- préserver annotations et liens qui ne sont pas affectés par la suppression ;
- maintenir les destinations et signets pointant vers les mêmes **contenus**, même si leur numéro de page change ;
- préserver les hyperliens externes passifs existants sans les activer ;
- conserver les labels logiques des occurrences restantes, en adaptant les entrées PageLabels au nouvel ordre si nécessaire.

#### Politique pour une destination dont la page est supprimée

Le retrait d'une page ne doit ni laisser une référence pendante créée par l'opération, ni rediriger silencieusement le lecteur vers une autre page.

Politique proposée pour les catalogues passifs qualifiés :

1. Retirer les destinations nommées qui pointaient vers la page supprimée ; préserver les destinations valides, leur résolution et les structures nécessaires.
2. Neutraliser ou retirer les actions/liens internes qui pointaient uniquement vers cette destination ou page supprimée. Préserver, autant que possible, le contenu et l'apparence non concernés sur la page source.
3. Pour un signet dont la cible disparaît : retirer son action/destination ; retirer une feuille devenue sans objet, ou conserver un parent comme rubrique non navigable s'il possède encore des descendants valides. Préserver les descendants et leur ordre.
4. Si l'action interne d'ouverture pointait vers une page supprimée, retirer cette action plutôt que rediriger silencieusement.
5. Les références valides restent inchangées sémantiquement.

Documenter les conséquences précisément. Le traitement ne constitue pas un biffage sécurisé du contenu supprimé. Ne jamais prétendre qu'un retrait de page efface tous les résidus confidentiels du conteneur PDF.

Si un type de relation ne peut pas être traité correctement, refuser **l'opération concernée** sans modifier le plan ou le document, et préciser le motif. Ne pas retirer silencieusement l'ensemble du catalogue pour éviter la difficulté.

### C. Duplication de pages

Permettre la duplication d'une sélection dans le même PDF, via le parcours existant.

- Les copies apparaissent après la sélection ou selon la convention actuelle clairement définie et vérifiée.
- La duplication doit créer des occurrences distinctes, y compris au niveau des objets page du PDF exporté lorsque nécessaire, pas simplement répéter une référence page invalide.
- Préserver intégralement le contenu, la géométrie, le rendu et les annotations passives compatibles.
- Les annotations propres à l'occurrence dupliquée doivent être rattachées à celle-ci et rester indépendantes de l'original (y compris les relations parent/pop-up si elles existent dans les témoins pris en charge).
- Les ressources immuables peuvent rester partagées. Ne pas imposer une duplication coûteuse de tous les flux et ressources.
- Les liens de la copie gardent par défaut leurs cibles logiques d'origine. Les références entrantes, signets et destinations nommées existants ne sont pas dupliqués ni redirigés automatiquement.
- Préserver le label de l'occurrence d'origine sur la copie lorsque le format le permet ; documenter toute convention différente indispensable à la cohérence du produit.
- Vérifier l'indépendance des occurrences : supprimer ensuite une copie ou modifier son état de page ne doit pas altérer l'original.

Les widgets, champs et actions de formulaires nécessitant une duplication complexe ne sont pas à déclarer compatibles sans preuve. Préserver les formulaires non ciblés et les fonctionnalités déjà qualifiées.

### D. Insertion d'une page vierge

Inspecter l'état de la primitive native de page vierge et le parcours éventuellement existant dans l'UI. Mettre à disposition une insertion simple, dans le même document, avec un contrôle minimal cohérent avec l'interface actuelle.

- Insérer après la page active, ou avant/après si une convention UI déjà existante le prévoit.
- Ne pas introduire de nouvelle architecture : réutiliser le plan, l'historique et l'export natifs.
- La nouvelle page doit être réellement vierge, sans texte, annotation, formulaire ou ressource héritée invalidement.
- Utiliser des dimensions et une orientation cohérentes avec la page de référence active ; définir le comportement de CropBox/MediaBox et rotation de façon explicite. À défaut de référence applicable, utiliser le format par défaut du produit.
- Préserver l'ordre, les relations et le rendu des autres pages ; attribuer un label déterministe conforme à la convention documentée.
- Undo/redo, miniatures, sélection, dirty state et export/réouverture fonctionnent comme pour les autres opérations.

Aucune refonte de l'interface. Si l'insertion vierge exige une extension d'architecture disproportionnée ou que le Core ne peut pas la soutenir, isoler le blocage, conserver la portée principale et demander un arbitrage ; ne pas annoncer un PASS sur l'insertion non livrée.

### E. Compatibilité, restrictions et intégrité

Périmètre minimal à qualifier positivement : documents non protégés à catalogue passif, liens directs/nommés, signets hiérarchisés, labels, annotations passives, ressources partagées, images et scans à couche textuelle visible ou invisible. Préserver les cas déjà qualifiés de formulaires et les témoins historiques utilisés par le produit.

- Les permissions PDF, signatures cryptographiques, chiffrement et autres restrictions légitimes restent respectés. Ne pas leur substituer une édition permissive.
- Les documents balisés, arbres de structure, AcroForms avec actions ou widgets complexes, XFA et graphes actifs ne doivent pas être déclarés entièrement supportés par défaut. Ne pas les dégrader silencieusement. Cibler les restrictions restantes à l'opération et au sous-graphe réellement affectés, avec diagnostic explicite. Documenter les limites et mandats futurs.
- Pour le C02 négatif (référence passive invalide connue), distinguer l'anomalie initiale de l'opération. Étudier une prise en charge ciblée sûre (par exemple normalisation d'une référence d'outlines effectivement pendante et sans contenu récupérable) seulement si elle est démontrée. Préserver le contenu et les autres relations. Si impossible, fournir un refus localisé, documenter sa cause, garder cette compatibilité PARTIAL et ne pas annoncer qu'un simple affichage prouve l'édition.
- Ne pas rasteriser des pages numériques pour simplifier la reconstruction ; préserver texte, couche invisible et contenu vectoriel.
- Maintenir les exports transactionnels : fichier source jamais modifié ; destination nouvelle ou publication selon le contrat existant ; aucune sortie partielle présentée comme valide ; aucune altération du plan si le Core refuse l'opération.
- Ne pas modifier le moteur PDF ou le runtime au-delà de ce qui est nécessaire à ces opérations ; pas de retour au backend Python de production.

## 4. Corpus et stratégie de tests

Utiliser le corpus synthétique public QA-CORPUS-001 :

| Témoin | Usage |
|---|---|
| `report-navigation.pdf` (C01) | Catalogue, signets, destinations, labels, annotations, géométrie |
| `slide-overlays.pdf` (C02 sain) | Ressources partagées, texte natif, superpositions, rendu |
| `slide-missing-outline.pdf` (C02 négatif) | Référence passive anormale, politique de refus ou normalisation ciblée |
| `scan-raster-only.pdf` | Préservation du scan et absence de texte |
| `scan-invisible-text.pdf` | Préservation de la couche invisible et du raster |
| `scan-hybrid.pdf` | Cohérence des types de pages et de la géométrie après organisation |

Réutiliser les anciennes fixtures `workspace.pdf`, `complex.pdf`, formulaires passifs, PDF balisés et témoins utiles réellement présents. Ne pas remplacer ni régénérer silencieusement les fixtures versionnées. Si de nouveaux témoins sont nécessaires, les créer de zéro, avec provenance, attendu indépendant et négatifs ciblés.

### Corpus privé

Les trois PDF réels sont accessibles, si le montage est configuré, sous `/workspace/data/input/qa-private/`.

Ils sont destinés à la recette indépendante du mainteneur. **Ne pas contourner les instructions AGENTS.md interdisant leur inspection par un agent.** Ne pas lire, copier, rasteriser, modifier ni transmettre leurs contenus si cela n'est pas explicitement autorisé par le protocole. Le corpus synthétique suffit à l'implémentation et à la QA. L'original de recette reste protégé en lecture seule ; les tests humains utilisent des copies et des destinations séparées.

La recette USER sur les PDF réels est distincte de la réussite des tests synthétiques. Ne pas publier leurs noms réels, leurs extraits, hashes ou résultats confidentiels.

### Scénarios d'acceptation

Définir l'ordre attendu des identités indépendamment de la sortie produite. Exemple : A–B–C–D, suppression B → A–C–D ; duplication C → A–B–C–C'–D ; insertion vierge après B → A–B–V–C–D. Adapter aux identifiants réels de chaque fixture.

| ID | Scénario | Critère obligatoire |
|---|---|---|
| P01 | Suppression simple puis multiple sur C01 | Ordre exact, nombre de pages, rendu des pages conservées et liens/labels non affectés |
| P02 | Suppression d'une cible de lien/signets/destination sur C01 | Politique explicite ci-dessus, absence de référence pendante introduite, préservation des cibles et branches restantes |
| P03 | Suppression d'une page annotée | Annotations de page supprimées avec l'occurrence ; autres annotations et relations valides conservées |
| P04 | Duplication simple et multiple sur C01 | Identités et objets page distincts, contenu/boîtes/rendu, annotations et cibles conservés selon contrat |
| P05 | Suppression d'une copie et undo/redo de la duplication | Original indépendant, historique et état cohérents |
| P06 | Suppression et duplication C02 sain | Superpositions, texte natif, ressources graphiques/rendu conservés |
| P07 | C02 négatif | Diagnostic avant mutation ou normalisation ciblée démontrée ; aucune aggravation ni perte silencieuse ; distinguer la portée réellement supportée |
| P08 | Organisation des pages C03 | Préserver le raster, les propriétés visibles/invisibles du texte, le marquage et la géométrie des pages restantes/dupliquées |
| P09 | Insertion vierge | Nouvelle page effectivement vierge, position/dimensions déterministes, export, undo/redo |
| P10 | Opérations déjà qualifiées | Rotation/déplacement, onglets isolés, annotations/formulaires simples non ciblés ; aucune régression |
| P11 | Refus légitimes et cas limites | Dernière page, source protégée, graphes réellement hors contrat ; refus explicite, plan/original/destination inchangés |
| P12 | Parcours UI natif → Core → export → réouverture | Exécution réelle Tauri lorsque possible, pas seulement mock IPC ; signaler chaque environnement NOT_RUN |

Exiger des succès sur les cas positifs P01–P06 et P08–P09 pour une validation complète du périmètre principal. Les cas volontairement incompatibles ou protégés sont évalués séparément. Ne pas gonfler le taux de réussite en comptabilisant les refus légitimes comme des opérations d'organisation réussies. Présenter les résultats avant/après par fixture et opération, avec motifs des refus.

### Oracles indépendants

Utiliser QPDF, pypdf et Poppler, dans le cadre prévu par QA-CORPUS-001 et les oracles historiques :

- réouverture et validation structurelle de chaque export ;
- identités, ordre et nombre de pages ;
- relations et cibles sémantiques, labels, annotations et boîtes ;
- texte et propriété des couches C03 ;
- rendu comparé à la page/occurrence source correspondante, à résolution égale ; pour les changements intentionnels, établir l'attendu indépendamment ;
- SHA des fixtures et sources synthétiques inchangés ;
- défauts induits ou résultats négatifs ciblés pour prouver que les assertions détectent une régression.

Respecter le contrat de l'oracle QA-CORPUS-001 : une comparaison de profil (`--profile-only`) ne prouve pas une équivalence visuelle. Utiliser une référence visuelle indépendante (`--visual-reference`) et la correspondance d'occurrences prévue par scénario pour affirmer la conservation du rendu. Ne pas prendre l'export candidat comme sa propre référence. Pour une page dont un lien apparent est intentionnellement neutralisé, identifier le changement attendu et vérifier toutes les zones non affectées.

Si une fonction manque à l'oracle générique, ajouter une assertion complémentaire bornée et un négatif, sans affaiblir les contrôles du corpus.

## 5. Workflow agents et budget

Appliquer les relais de WORKFLOW-001 sur le même checkout.

- ORCHESTRATEUR : Sol Medium, contrôle la réservation et transmet le mandat, le SHA et les chemins autorisés.
- DEV : Sol High. Établit la matrice avant, inspecte les restrictions, implémente les correctifs localisés, ajoute les tests Rust et frontend ciblés, effectue les contrôles rapides.
- QA : exécutant distinct en contexte neuf, reçoit le ticket immuable, le SHA candidat et les oracles. Tenter Luna via un identifiant vérifié si le lanceur le permet, sinon Terra Medium distinct. Ne pas présumer du modèle effectif sans attestation. Les tests mécaniques sont automatisés ; la QA vérifie réellement les exports, les cas négatifs et la conformité aux critères. Aucun changement de code produit par QA.
- FIX : Sol Medium ou High selon difficulté ; reçoit l'anomalie et sa reproduction, corrige dans le périmètre, produit le nouveau SHA. Rejouer les tests affectés.
- Au maximum deux cycles FIX → QA, puis arbitrage. Escalade Astra seulement si un blocage de graphe ou d'intégrité justifié ne peut être résolu sur le périmètre ; demander accord si l'escalade change significativement le coût ou le mandat.
- USER : recette indépendante sur les postes et documents réels.

Ne pas arrêter/appliquer/recréer la sandbox pendant les relais. Conserver les caches actifs et réutiliser les scripts existants. Éviter les suites historiques complètes sans rapport, sans omettre les contrôles natifs critiques.

### Campagne de qualification

Inspecter les commandes réellement disponibles dans les manifestes et guides. Typiquement :

- tests Rust ciblés du Core et IPC, puis suite workspace native pertinente et Clippy pour le candidat QA ;
- tests Vitest ciblés du plan/organisation/UI, lint/typecheck et build frontend si modifié ;
- E2E natifs pertinents avec IPC simulée, en distinguant leurs limites ;
- vrai smoke Tauri Linux (`npm --prefix apps/desktop run native:smoke` si la commande actuelle le confirme), et scénario organisation réellement exécuté par la WebView avec réouverture indépendante de ses exports ;
- oracles et contrôles des fichiers exportés, intégrité des sources ;
- contrôleur de registre, vérification des liens, `git diff --check`.

Pour le vrai parcours Tauri, préciser si les dialogues sont instrumentés, si le runtime réel ou uniquement Chromium est utilisé. Ne jamais déclarer Windows/WSLg réel testé s'il ne l'est pas. Toute impossibilité d'environnement reste NOT_RUN avec recette USER ciblée. Ne pas exécuter des builds Windows/MSVC dans le conteneur Linux par défaut. Ne pas faire de publication ou packaging de release dans ce ticket.

La QA doit être rattachée au SHA réellement testé. Si un commit produit est ajouté après QA, requalifier le candidat corrigé.

## 6. Recette mainteneur — 10 à 20 minutes hors compilation

Fournir une checklist concise et les commandes de démarrage réellement existantes, notamment `npm --prefix apps/desktop run native:smoke` / `native:start` ou l'équivalent Windows avec npm.cmd. Une seule compilation/smoke par plateforme concernée, puis lancement normal ; ne pas demander au mainteneur de réexécuter tous les oracles automatisés.

Sur des copies des trois PDF réels, enregistrer dans des destinations neuves, séparées des originaux :

1. C01 : supprimer une page ordinaire, puis une page portant une destination ou annotation si possible. Vérifier miniatures, ordre et sauvegarde ; rouvrir dans un lecteur distinct, contrôler les signets/liens restants.
2. C01 : dupliquer une page, déplacer ou tourner la copie, annuler puis rétablir. Vérifier que l'original n'a pas changé et que la copie exportée a le bon ordre.
3. C02 : supprimer et dupliquer une page. Vérifier que fond, texte sélectionnable et éléments graphiques sont préservés après réouverture. Si le catalogue anormal est refusé, relever l'explication précise.
4. C03 : supprimer ou dupliquer une page scannée. Vérifier le nombre de pages, le rendu, la sélection du texte invisible et le marquage visuel sur les pages conservées.
5. Insérer une page vierge dans un document, vérifier position, géométrie, undo/redo et export.
6. Essayer de supprimer la dernière page restante : refus clair, aucune altération. Vérifier que deux onglets restent indépendants.

Pour chaque opération : noter PASS / FAIL / NOT_RUN, préciser si le problème est un bouton désactivé, un refus Core, un échec d'export ou un résultat exporté incorrect. Les documents réels et preuves confidentielles restent locaux.

À la prochaine intégration normale, demander au mainteneur de confirmer séparément que le montage INFRA-002 reste accessible après `make agent-stop`, `make agent-apply` et `make agent-codex`. Ce test de persistance ne doit pas être confondu avec la qualification produit.

## 7. Hors périmètre

- Import depuis un autre PDF, fusion, extraction et greffe interdocument : PAGES-002.
- Restauration générale des structures balisées, édition avancée des formulaires, graphes actifs ou réparation universelle de PDF.
- OCR natif, détection/édition du texte, biffage sécurisé, conversions, refonte du viewer/UI.
- Modification de l'outillage Podman, archivage ou corpus privé.
- Levée de MIG-001 BLOCKED, des restrictions de redistribution ou clôture globale du programme MIG-MVP-004.

## 8. Rapport et remise Git

Inscrire le ticket au registre et conserver les rapports de tentative selon WORKFLOW-001 :

- branche, base, candidats, SHA QA et commits locaux ;
- matrice avant/après, symptômes reproduits, causes établies, correctifs ;
- comportement documenté des relations lors du retrait, de la duplication et de l'insertion ;
- résultats structurels et visuels indépendants, critères testés, refus et limitations ;
- couverture Core, frontend, IPC, vraie WebView et plateforme ; distinguer les simulations et NOT_RUN ;
- modèle demandé/effectif si exposé, verdict DEV/QA/USER/intégration ;
- checklist mainteneur et prochaine action vers PAGES-002.

Un PAGES-001 accepté ne clôture pas automatiquement MIG-MVP-004 ni les limitations de greffe, OCR, biffage ou distribution. Actualiser FEATURE_PARITY.md uniquement sur les capacités effectivement démontrées.

Créer des commits locaux cohérents. Aucun push, aucun changement de branche, aucune intégration non autorisée, aucune modification des PDF originaux. Le visa et la clôture suivent la convention du mainteneur, sans transformer un NOT_RUN en PASS.

## Rapport de réalisation DEV du 30 décembre 2026

Candidat produit `e593d37069e3db9edb05ae007f9f8a41dc66925a`, sur
`agent/20261230T201626258920Z`. Base centrale
`9a95b260b033347da03a9d62a978c3743451f9f2`. Référence du diagnostic et
réservation `2a503ed91d1c846f5a8d53f2120a173b44187530`. Exécutant
`pages_dev`. Profil demandé Sol High, modèle et effort effectifs non
attestés directement dans cette phase. Verdict DEV **IMPLEMENTED**, avec la
limite de qualification P12 détaillée ci-dessous. QA indépendante et recette
USER **NOT_RUN**, intégration **PENDING**. Aucun document privé utilisé.
Les commits de corpus `fe48147` et de correctif d’oracle `ee21c47` sont
ancêtres de la réservation. Le coordinateur a confirmé leur usage avec le
rejeu public. Les objets Git historiques `011a0f2…` et `4ce349b…` étaient
indisponibles, et le verdict QA historique PARTIAL reste applicable.

### Diagnostic avant et matrice après

Le Core de référence a été compilé depuis le SHA de réservation. Les
capacités déclarées proviennent du Core réel. Le comportement initial
des commandes provient de la lecture du câblage de l’interface et de ces
capacités. Aucun dialogue système ni WebView n’a été exécuté pour cette
mesure. Les refus Core ont produit zéro octet. Les preuves sont conservées
dans `data/output/PAGES-001/dev/before/`. La matrice et la relecture
initiales portent les empreintes suivantes.

- `matrix.tsv` · `bda1bd8b0ee5f085403928ef78b5d249c5b9b346e20efc764aa490bcb6173ba1`.
- `oracles.txt` · `85cd390d3b7a2c85210e4f07f70dd94e66ce5f3c67e922befc1355ede0e33ade`.
- `corpus.json` · `d0cd3f733d12baa803eddb9d9e88bed7548fecb4e13a4a7ec989108361a2d850`.

| Critère et témoin | Référence | Candidat DEV |
|---|---|---|
| P01–P03 · C01, suppression simple, multiple, de page annotée et de cibles | UI désactivée. Core `Preserve { reorder: false }` puis `Unsupported`. L’arbre de noms imbriqué et l’action d’ouverture par nom dépassaient les analyseurs de la base. | Core et relecture indépendants PASS. P04 isolée, P05 nommée, P01 cible d’ouverture et parent de signets, puis P03/P06 dont une page annotée. Un lien dont la cible disparaît garde sa géométrie et son apparence. Les signets restants pointent vers les mêmes occurrences. |
| P04–P05 · C01, duplication, retrait d’une copie et historique | Boutons désactivés, et l’action de duplication ne traitait qu’une page lorsque l’UI sélectionnait une plage. Core `Unsupported`. | PASS Core et oracles sur les copies simples et multiples, copie précédant l’original et copie seule après suppression de l’original. Parent/pop-up indépendants et édition du texte d’une note limitée à la copie dans le Core. Tests frontend PASS pour suppression d’une copie, undo/redo et onglets isolés. |
| P06 · C02 sain, supprimer et dupliquer | P02 disponible, exports relus avec texte et pixels identiques. P01 épinglée à cause du signet, Core `Unsupported`. | PASS sur P02 et sur suppression de P01. Le signet devenu sans cible est retiré. Les superpositions et le texte de chaque occurrence restent identiques. |
| P07 · C02, référence de signet absente | UI autorisée, Core `Organize` et exports générés. pypdf signale `PdfReadError` à la résolution de `/Outlines` malgré QPDF 0 et un contenu visuel inchangé. | PASS du refus de suppression et de duplication, plus insertion indisponible. `/Outlines` est le motif explicite remonté à l’interface. Les chemins historiques de rotation et de déplacement sur ce témoin restent PARTIAL et peuvent conserver l’anomalie d’origine. |
| P08 · C03 raster, couche invisible et hybride | P02 supprimable et dupliquable sur les trois profils. Texte et pixels par occurrence relus. | PASS sur les six exports. Pixels et flux de contenu identiques, y compris les opérateurs de couche invisible et le marquage vectoriel, et géométrie et texte Poppler stables. |
| P09 · C01, insertion vierge après P04 recadrée et tournée | Aucune commande UI. Primitive Core injoignable sur C01 à cause de `Preserve`. | PASS Core et oracles. Boîtes et rotation conservées, ressources vides, texte et annotations absents, raster blanc à 144 DPI. Miniature et undo/redo exercés en frontend simulé. |
| P10 · déplacement, rotation, formulaires et onglets | Déplacement C01 refusé par le Core. Rotation C01 exportée et relue avec `/Rotate 90`. | Déplacement C01 PASS sur export et oracles. Rotation et formulaires historiques PASS en Rust. Onglets séparés PASS dans le test frontend. Greffe historique rejouée en Rust dans son périmètre antérieur. |
| P11 · limites et restrictions | Dernière page et graphes inconnus refusés. Détection imparfaite de l’anomalie C02. | Suppression de toutes les pages refusée dans l’UI et le Core. Page à widgets qualifiés conservée lors d’une autre suppression, copie du widget refusée. Tests historiques de permissions, signature, graphes actifs et xref réparée PASS. |
| P12 · vraie WebView, export et dialogue | NOT_RUN. | NOT_RUN. Le test du shell s’arrête au préalable système `gobject-2.0.pc` (code 101). WebKitGTK et session graphique absents de l’environnement testé. Le test de l’interface simule l’ouverture, et les exports relus sont produits par le Core. |

### Résultats et reprise

Debian 12 x86-64, Rust et Cargo 1.90.0, libclang 18.1.1, Node 22.22.0,
npm 10.9.4, Python 3.12.16, Pillow 11.3.0, pypdf 6.14.2, QPDF 11.3.0 et
Poppler 22.12.0. Cache local sous `.cache/PAGES-001`, commandes de
configuration dans `.cache/PAGES-001/tasks/core-env.sh`. Le profil MuPDF
reste celui du lockfile. Les dépendances produit sont inchangées.

- Synthétique initial · `oracle.py suite` code 0, cinq SAIN et un
  NÉGATIF_DÉTECTÉ. Le relevé du Core de référence et ses oracles utilisaient
  `.cache/PAGES-001/tasks/{probe.rs,matrix.sh,matrix.tsv}`. La suite web
  initiale comptait 503 PASS et un test de présentation en échec. Le rejeu
  isolé de ce fichier est passé 3/3.
- Rust · `cargo fmt -p pdf-core -p pdf-studio-local --check`,
  `cargo test --locked -p pdf-core`, `cargo build --locked -p pdf-core --lib`
  et `cargo clippy --locked -p pdf-core --all-targets -- -D warnings`,
  codes 0. Core 25 tests réussis, zéro omis.
- Oracles · la [recette reproductible](../../../experiments/migration-native/PAGES-001/README.md)
  relit 21 exports du candidat. L’injection d’un lien explicitement redirigé
  est détectée par l’oracle sémantique malgré QPDF 0. Ruff format et check
  réussis. Sorties et rapport JSON filtré conservés sous
  `data/output/PAGES-001/dev/rejeu.IwCade/`. SHA du rapport JSON
  `d20fb33ee33b7a990b8e4f8609697b487d18073ba6971f1e6f6fd6bd0038b61b`. SHA du
  témoin injecté `8fe899ad6923f00f4047aa9949eecf080e7fc16e0d9fe2438df8b44a2775aed5`.
- Frontend · `npm ci`, `npm run typecheck`, `npm run typecheck:e2e`,
  `VITE_NATIVE_MVP=1 npm run build` et
  `npm test -- --run --maxWorkers=2` codes 0, 506 tests sur 91 fichiers.
  Les deux tests ciblés d’organisation
  utilisent les composants réels avec l’ouverture simulée. La version bâtie
  émet l’avertissement Vite habituel sur la taille des chunks.
- Shell · `cargo test --locked -p pdf-studio-local --features native-mvp --lib`,
  code 101. Log local `data/output/PAGES-001/dev/shell-tests.log`. Les
  essais Playwright complets, la WebView réelle, le dialogue, le profil
  installé et les recettes des autres systèmes restent NOT_RUN.
- DOC · contrôleur du programme et liens, SHA des 34 fixtures historiques,
  contrôle Git et format. 71 tickets, 104 arêtes, 1 123 liens de migration,
  1 614 liens internes et zéro cassé, exception historique documentée.
  Les sources du corpus sont de nouveau vérifiées
  contre le manifeste par l’oracle candidat. Les tests ne modifient aucun PDF
  versionné.

Les copies se placent à la suite de la plage, dans l’ordre de sélection.
Les références entrantes conservent l’objet de l’original, y compris si une
copie le précède. Les pages à libellés explicites gardent leur libellé et
une page vierge prend `Vierge N`, selon son ordre dans le plan. Sans
libellé explicite, la numérotation est positionnelle. La page vierge reprend
l’affichage et les boîtes de la référence et devient éditable après export
et réouverture. Les changements proposés utilisent l’historique isolé de
l’onglet. Les refus annoncés par les capacités Core sont appliqués avant le
brouillon. Une erreur de composition imprévue se signale à l’export dans le
brouillon existant. Les objets inutilisés peuvent subsister dans le conteneur
après retrait de pages, ce qui exclut une garantie d’effacement confidentiel.

Remise au relecteur indépendant sur le SHA candidat. La checklist USER de la
section 6 reste à exécuter après qualification. Le passage à PAGES-002
reste soumis à la décision du mainteneur et à la clôture applicable.

## Revue QA indépendante du 30 décembre 2026

Candidat testé `ea40c6ea652b23a61ae1105be840e7e967b8ad1b`, produit
`e593d37069e3db9edb05ae007f9f8a41dc66925a`, réservation
`2a503ed91d1c846f5a8d53f2120a173b44187530` ; branche
`agent/20261230T201626258920Z`, checkout propre avant essais. QA `pages_qa`,
contexte distinct de DEV ; modèle et effort effectifs non attestés. Aucun PDF
privé consulté. Verdict **PARTIAL / non validé** : P12 reste NOT_RUN, sans
exception du mainteneur. USER et intégration restent respectivement NOT_RUN et
PENDING. Cette revue ne modifie pas le registre.

| Scénario | Verdict et portée observée |
|---|---|
| P01 | PASS synthétique Core : C01 P04 retirée, puis P03/P06 retirées ; ordre, pages, labels, relations et rendu comparés à la source. |
| P02 | PASS synthétique Core : retrait P05 nommée et P01 cible d'ouverture ; cibles survivantes et branches comparées par pypdf. |
| P03 | PASS synthétique Core : retrait P03/P06, annotations restantes et propriétaires vérifiés. |
| P04 | PASS synthétique Core : copies P03, P03/P04, copie avant original et copie seule ; objets distincts, boîtes, texte, rendu et relations vérifiés. |
| P05 | PASS borné : retrait de copie exporté et relu ; undo/redo et isolement d'onglets en jsdom avec ouverture simulée. |
| P06 | PASS synthétique Core : C02 P02 supprimée/dupliquée et P01 cible de signet supprimée ; texte, pixels et signet vérifiés. |
| P07 | PASS borné : C02 à `/Outlines` absent, restriction et refus Core vérifiés ; les chemins historiques rotation/déplacement ne sont pas qualifiés comme réparation. |
| P08 | PASS synthétique Core : suppression et copie P02 sur les trois profils C03 ; flux, géométrie, texte et rendu vérifiés. |
| P09 | PASS borné : vierge après P04 C01, géométrie, ressources, absence de texte et pixels blancs ; undo/redo en jsdom. |
| P10 | PARTIAL : déplacement C01 exporté et relu ; tests Core de rotation et formulaires, onglets en jsdom. Aucun parcours natif réel. |
| P11 | PARTIAL : tests Core dernière page, permissions, widgets, graphes actifs et xref réparée ; absence de mutation de destination sur tous les refus UI non démontrée en WebView. |
| P12 | NOT_RUN : `npm run native:smoke` code 1, affichage graphique absent ; dialogue, WebView réelle, réouverture depuis UI, Windows/WSLg et profil installé non exécutés. |

Rejeu depuis la racine avec `source .cache/PAGES-001/tasks/core-env.sh` et
`PDF_CORE_QA_DIR=$PWD/data/output/PAGES-001/qa-independent` :
`cargo test --locked --manifest-path apps/desktop/src-tauri/Cargo.toml -p pdf-core`
(code 0, 25 tests) ; `verify.py` sur ce répertoire avec `--negative` (code 0,
21 exports, QPDF, pypdf, Poppler 144 DPI ; mauvaise cible injectée détectée).
Les correspondances et les références sont les sources synthétiques, pas les
exports. Le contrôle complémentaire indépendant local `independent.py` compare
19 plans explicitement énumérés aux sources avec QPDF, pypdf strict, texte et
pixels Poppler 72 DPI ; 19 PASS. Une permutation intentionnellement erronée
échoue au premier texte (code 1). Le contrôle complémentaire ne remplace pas
l'oracle de relations ; le script et ses journaux sont conservés dans le
répertoire ignoré QA. SHA-256 du script
`fb1ae9bc5ee04d0ff271007d88cc4b71408dce6c2e53bf7929e332ebe165a500` ;
rapport de l'oracle `d20fb33ee33b7a990b8e4f8609697b487d18073ba6971f1e6f6fd6bd0038b61b`.
La suite `QA-CORPUS-001/oracle.py suite --directory .../fixtures` et
`sha256sum --quiet -c docs/migration-native/fixtures.sha256` passent. Le
vérificateur contrôle aussi les empreintes des six sources du corpus.

`cargo fmt -p pdf-core -p pdf-studio-local --check`, `cargo clippy --locked -p
pdf-core --all-targets -- -D warnings`, les deux typechecks web et le build
natif web passent. `npm test -- --run src/NativeOrganizeApp.test.tsx` : 2/2.
Les deux contrôles DOC passent : 71 tickets, 104 arêtes, 1 123 liens migration,
1 614 liens internes, aucune rupture et une exception historique documentée.
`git diff --check 2a503ed..HEAD` passe. Le smoke écrit son diagnostic sous
`data/output/MIG-MVP-004/smoke-0HFerI/result.log`.

La lecture du diff et des tests ne révèle pas de défaut produit confirmé. Les
objets retirés peuvent rester dans le conteneur : l'organisation ne garantit
pas l'effacement confidentiel. Les tests synthétiques ne démontrent ni fidélité
universelle ni recette sur PDF réels. Reprendre P12 sur poste graphique avec
runtime Tauri réel, export et réouverture indépendante, puis qualifier les
plateformes concernées ; la checklist mainteneur en section 6 reste distincte.

La suite web complète `npm test -- --run --maxWorkers=2` échoue (code 1,
505/506, 90/91 fichiers) : `ExportPresentationApp.test.tsx:67` attend la
suppression du marqueur « Modifications non sauvegardées » après le troisième
Ctrl+S simulé, mais il reste présent. Rejeu isolé
`npm test -- --run src/ExportPresentationApp.test.tsx` : 3/3, code 0. Le DEV
avait observé un échec similaire avant réalisation puis un rejeu isolé passant ;
l'intermittence et sa cause restent à investiguer, sans conclure à une
régression produit. Le contrôle complet reste FAIL pour cette tentative.

### Complément de diagnostic du test web

Sur le même candidat produit, un rejeu complet supplémentaire de
`npm test -- --run --maxWorkers=2` termine code 0 : 91/91 fichiers et 506/506
 tests, en 63,63 s. Journal conservé sous
`data/output/PAGES-001/qa-independent/web-retry.log`. L'échec précédent reste
un **FAIL** de cette exécution ; ce rejeu et le rejeu isolé ne l'annulent pas.

Le test attend successivement les messages d'annulation et d'erreur, puis
renvoie Ctrl+S et attend que le marqueur dirty disparaisse. Le raccourci est
inactif pendant `isExporting` et le traitement utilise aussi un verrou
`exportInProgress`. Une synchronisation insuffisante entre l'affichage du
message et la disponibilité de la commande est une hypothèse à vérifier ; le
journal d'échec ne relève ni le nombre d'appels du troisième essai ni l'état du
verrou, et ne permet pas de confirmer cette cause ou de distinguer une commande
ignorée d'une sauvegarde qui n'aurait pas marqué l'état comme enregistré. Les
fonctions de sauvegarde et leurs gardes existaient déjà à la réservation ; cela
ne démontre pas l'absence d'une interaction indirecte. Aucun défaut introduit
par PAGES-001 n'est confirmé par ces observations.

Rectification de l'entrée précédente : le rapport DEV mentionne un échec du
fichier de présentation avant réalisation et un rejeu isolé réussi, mais le
journal initial complet de cet échec n'a pas été retrouvé ici. Il ne permet pas
d'affirmer qu'il s'agissait du même test ou du même symptôme. Le fichier
`before/web-presentation.log` ne contient que le rejeu isolé réussi. Aucune
conclusion sur une origine antérieure n'est établie.

## Reprise Core sur autorisation du 30 décembre 2026

Le mainteneur refuse la validation et demande une reprise de compatibilité
limitée au Core Rust. Identifier les conditions exactes pour T2 (destinations
et refus de rotation/déplacement) et T3 (objets de page). Reproduire chacune
sur une fixture synthétique minimale, corriger les cas dont la conservation
peut être démontrée et vérifier les cinq opérations et la réouverture des
exports dans le Core, sans changement frontend ni campagne graphique.
Pour chaque refus restant, consigner la fonction et les conditions de levée.
Une QA distincte examine le SHA corrigé.

L'autorisation d'essais privés porte sur ces seuls fichiers et ce diagnostic
local. Préserver les originaux et exclure du suivi et des rapports publics
les documents, exports, extraits, empreintes et données confidentielles.
Le refus du mainteneur demeure distinct des verdicts techniques et aucune
intégration ou publication n'est autorisée.

### Rapport DEV de reprise Core du 30 décembre 2026

Réservation `3803c7d2370d35b8fdd5aee8b3a60e4534aa878d`, branche
`agent/20261230T201626258920Z`, référence centrale
`9a95b260b033347da03a9d62a978c3743451f9f2`. Candidat produit
`1d30b2f6b6d0e029775675b73a615ccbc66a30d2`. DEV remis en REVIEW pour le
périmètre compatible, avec un résultat privé PARTIAL. QA indépendante de
reprise NOT_RUN, visa USER refusé sur la tentative précédente, intégration
PENDING.

#### Causes et limites

- **T2 · destinations, rotation et déplacement.** `navigation::read_names`
  accepte un dictionnaire `/Names` dont l’unique entrée est `/Dests`.
  Une unique entrée `/JavaScript` dont la référence est libre dans la xref
  entraîne donc le diagnostic `Destinations`. `preserve::inspect` imposait
  aussi une identité indirecte positive et unique à chaque annotation.
  Un dictionnaire de lien URI direct faisait tomber l’accès de `Preserve`
  à `ReadOnly`. Le Core conserve maintenant les liens directs passifs dans
  leur page, compare à la réouverture l’URI, le rectangle, la bordure et
  les types, et laisse les gardes de permutation s’appliquer. La référence
  libre se résout en valeur nulle pour ces gardes et reste libre après
  export. Un arbre JavaScript résolu bloque encore le déplacement.
  Un lien direct avec des actions en chaîne reste en lecture seule.
- **T2 · suppression, duplication et insertion.** `Document::edit_occurrences`
  refuse la cardinalité hors `Organize`. Après le garde de
  `navigation::read_names`, une référence libre `/Outlines` échouerait aussi
  au contrôle de dictionnaire de `navigation::outlines`. Les liens directs
  déclencheraient ensuite le garde d’identité de `relations::inspect`.
  Pour lever ces refus, il faudrait distinguer de façon fiable les entrées
  libres des erreurs de chargement, établir quelles références du catalogue
  peuvent être neutralisées, puis qualifier la copie indépendante des liens
  directs et leur conservation après suppression. Le wrapper MuPDF peut
  retourner une valeur absente dans les deux cas et n’expose pas le statut
  de l’entrée de xref. La reprise conserve les références existantes.
- **T3 · objets de page.** `qualifies_pages` rejetait la clé `/Thumb`.
  Le Core admet maintenant un flux raster indirect et autonome avec
  paramètres scalaires qualifiés. Les originaux et leurs copies conservent
  le même flux, une page vierge n’en hérite pas et une référence non image
  garde le refus de cardinalité. La garde de greffe limite cette extension
  à l’organisation intradocument.

#### Matrice Core avant et après

Les cas sont exécutés avec les mêmes plans sur la réservation et sur le
candidat. Chaque réussite produit un PDF rouvert, contrôlé séparément.

| Cas | Rotation | Déplacement | Suppression | Duplication | Insertion |
|---|---|---|---|---|---|
| T1 | OK → OK | OK → OK | OK → OK | OK → OK | OK → OK |
| T2 | Refus → OK | Refus → OK | Refus | Refus | Refus |
| T3 | OK → OK | OK → OK | Refus → OK | Refus → OK | Refus → OK |
| Lien direct passif seul | Refus → OK | Refus → OK | Refus | Refus | Refus |
| Lien direct et références libres | Refus → OK | Refus → OK | Refus | Refus | Refus |
| Arbre JavaScript résolu seul | OK → OK | Refus | Refus | Refus | Refus |
| Lien direct et arbre JavaScript résolu | Refus → OK | Refus | Refus | Refus | Refus |
| Lien direct avec chaîne d’actions | Refus | Refus | Refus | Refus | Refus |
| Vignette raster incorporée | OK → OK | OK → OK | Refus → OK | Refus → OK | Refus → OK |
| Référence de vignette non image | OK → OK | OK → OK | Refus | Refus | Refus |

Sur les trois références privées, chaque refus ne produit aucun export et
chaque tentative de suppression totale renvoie `InvalidPlan`. Les empreintes
des originaux sont identiques avant et après le rejeu, selon le contrôle local.
Les exports produits passent QPDF et la réouverture pypdf stricte.
Le contrôle local vérifie ordre, identités, libellés, relations, géométrie,
texte, pixels Poppler et vignette quand elle existe. La référence de rotation
est produite par QPDF à partir de la source. Pour les coordonnées
d’annotation, la comparaison tient compte de la précision numérique
`f32` de MuPDF. Les preuves et exports privés restent dans les répertoires
ignorés autorisés.

#### Contrôles sur le candidat

Linux x86_64, Rust 1.90.0, MuPDF 1.27.2, QPDF 11.3.0, Poppler 22.12.0,
pypdf 6.14.2 et Pillow 11.3.0. Profil dev Core verrouillé, cache Cargo
conservé, sans port ni service graphique.

- `cargo fmt -p pdf-core --check`, `cargo test --offline --locked -p pdf-core`
  (27 tests), `cargo clippy --offline --locked -p pdf-core --all-targets -- -D warnings`
  et `cargo build --offline --locked -p pdf-core --lib` au code 0.
- Les sept témoins de compatibilité sont reproductibles et vérifiés par
  QPDF. [Leur oracle](../../../experiments/migration-native/PAGES-001/verify_compat.py)
  valide onze exports et détecte le lien volontairement modifié dans une copie
  structurellement valide. [L’oracle du corpus historique](../../../experiments/migration-native/PAGES-001/verify.py)
  valide ses 21 exports et détecte la redirection volontaire d’un lien.
  Rapports synthétiques sous
  `data/output/PAGES-001/candidate-1d30b2f.S2Dp7c/`.
- Profil DOC au code 0 à la réservation et sur la remise. Le parcours
  graphique et la recette mainteneur restent distincts de ce rejeu Core.

### QA indépendante de la reprise Core du 30 décembre 2026

QA `pages_compat_qa`, contexte distinct ; modèle et effort non attestés dans
ce compte rendu. Base de qualification propre `87c1b82e3aa728c553e98b094ae3115d745ec8ff`,
produit `1d30b2f6b6d0e029775675b73a615ccbc66a30d2`, réservation
`3803c7d2370d35b8fdd5aee8b3a60e4534aa878d`. Verdict **PASS borné de la
reprise Core**, compatibilité T2 **PARTIAL** ; ce verdict ne change pas la
QA précédente, P12, le refus USER ou l'intégration PENDING.

La lecture du code et les témoins distinguent bien l'arbre JavaScript résolu :
son déplacement reste refusé avec et sans lien direct. La rotation reste
possible comme avant ; un lien direct à chaîne d'actions reste en lecture
seule. Une entrée libre peut être vue comme nulle : la garde de déplacement
l'admet, mais le wrapper ne distingue pas tous les échecs de résolution d'une
entrée libre. Ce risque et la conservation des références pendantes demeurent
bornés, sans prétendre réparer le catalogue. T2 garde `Unsupported` pour la
suppression, la duplication et l'insertion : la levée exige la distinction
fiable des références et la qualification de la copie des liens directs et des
relations. La vignette image autonome est admise pour l'organisation locale ;
la greffe reste interdite et une vignette non image reste refusée.

Rejeu local dans un répertoire ignoré neuf, sonde recompilée depuis le produit,
attendus de succès et de refus fixés avant exécution. Les cinq opérations ont
été rejouées sur chacun des trois documents autorisés : T1, 5 exports ; T2,
rotation et déplacement exportés, 3 refus `Unsupported` sans sortie ; T3,
5 exports. La suppression totale est refusée `InvalidPlan` sans sortie pour
les trois, et les sources sont restées intactes. Sur les 12 exports, QPDF,
réouverture pypdf stricte, ordre et identité des pages, boîtes, rotations,
libellés, relations, texte, pixels Poppler et vignettes ont été comparés.
Pour T2, l'oracle contourne localement la référence pendante de signets pour
examiner les autres relations et vérifie séparément les deux références libres
et les liens directs ; il ne valide pas une résolution complète des signets.
Les pixels sont comparés à 72 DPI et les coordonnées au `f32` du moteur.
Aucun contenu ou identifiant privé n'est inclus au rapport ; les preuves restent
locales dans `data/output/PAGES-001/qa-core-independent/` ignoré.

Contrôles supplémentaires : 7 fixtures synthétiques régénérées en mémoire,
identiques aux fichiers versionnés et QPDF 0 ; `cargo test --offline --locked
-p pdf-core` : 27 tests, 0 échec ; `verify_compat.py` : 11 exports conformes et
mutation négative du lien détectée. L'oracle privé est adapté de l'outil DEV,
avec matrice de résultats et erreurs attendues ajoutées ; il ne constitue pas
une deuxième implémentation indépendante complète. Profil DOC :
`python scripts/check-doc-links.py` et `python docs/migration-native/check.py`,
code 0. Environnement graphique, interface et recette humaine non rejoués,
conformément au mandat ; pas de conclusion sur les documents hors corpus.

## Correctif ciblé T2 autorisé le 30 décembre 2026

Sur la reprise Core, le mainteneur mandate la levée des trois refus de
cardinalité de T2. Distinguer une référence absente ou libre d'une erreur
de chargement, traiter uniquement les entrées pendantes /JavaScript et
/Outlines démontrées et préserver le reste du catalogue et ses relations.
Qualifier la copie indépendante des liens URI directs. Les arbres
JavaScript résolus et autres graphes actifs non qualifiés gardent leurs
restrictions.

Créer des témoins synthétiques positifs et négatifs, dont un objet présent
dans la table des références mais illisible. Rejouer les quinze opérations
sur le corpus privé dans les limites déjà autorisées et qualifier les
exports avec QPDF, pypdf et Poppler. Les preuves privées restent locales et
ignorées, les originaux intacts. QA distincte sur le candidat Core. Aucun
changement frontend, build Tauri, push ou intégration dans cette phase.

### Remise DEV du 31 décembre 2026

DEV `pages_t2_dev`, modèle et effort non attestés dans le journal. Base
`dac873d7c2833453cb6f7af7e11b4a31f25d2104`, réservation
`a7dadf837babb8912fb5682a1d076713e558f566`, branche de session
`agent/20261230T201626258920Z`. Réalisation
`1f06084e401763239788c1a200cce6fdc5b70b07` et borne FFI
`5d705c880075faa2dd756c946833bf39087a032d`, tête produit soumise.

MuPDF 1.27.2 distingue une absence, une entrée explicitement libre et une
entrée occupée dans la table effective, y compris les révisions
incrémentales. Le Core relève ce statut avant de charger les objets visés.
Le contrôle de bornes et l’absence de table temporaire délimitent l’appel
FFI. Une entrée occupée peut se résoudre à `null` ou échouer au chargement.
La décision de retrait repose uniquement sur une entrée explicitement libre.
Le C02 historique et les références sans entrée gardent leur refus de
cardinalité. Les arbres JavaScript résolus gardent la rotation sur place et
le refus du déplacement et des changements de cardinalité. Les graphes à
actions en chaîne gardent le mode lecture seule.

Dans la transaction autorisée, le Core copie le dictionnaire `/Names` avant
d’en retirer `/JavaScript` et supprime `/Outlines` si son entrée est libre.
Il vérifie l’absence des clés traitées après réouverture. Le lien URI direct
reste direct et la copie possède son dictionnaire, son action et ses tableaux
`/Rect` et `/Border`. Un test modifie ces objets en mémoire après duplication
et vérifie l’original. Les protections documentaires, les restrictions de
greffe et l’accès historique aux champs restent en vigueur.

#### Contrôles sur la tête produit

Linux x86_64, Rust 1.90.0, MuPDF 1.27.2, QPDF 11.3.0, pypdf 6.14.2,
Poppler 22.12.0 et Pillow 11.3.0. Profil Core verrouillé et cache conservé.

- `cargo fmt -p pdf-core --check`, `cargo build --offline --locked -p pdf-core
  --lib`, `cargo test --offline --locked -p pdf-core` et `cargo clippy
  --offline --locked -p pdf-core --all-targets -- -D warnings` au code 0.
  Les 30 tests Core passent.
- [L’oracle de compatibilité](../../../experiments/migration-native/PAGES-001/verify_compat.py)
  régénère les 15 témoins à l’identique, valide 36 exports et détecte la
  mutation d’une URI dans une seule occurrence dupliquée. Les deux témoins
  occupés illisibles produisent l’avertissement QPDF prévu. Le test Core
  confirme que le statut de ces deux entrées reste occupé après la tentative
  de résolution. [L’oracle historique](../../../experiments/migration-native/PAGES-001/verify.py)
  valide 21 exports et détecte la redirection volontaire d’un lien.
- Les 15 opérations privées autorisées produisent 15 exports conformes, soit
  cinq sur chacun des trois témoins. Sur T2, QPDF et pypdf strict vérifient
  la disparition des deux références libres, la présence des autres clés
  du catalogue et les relations restantes. Le contrôle par occurrence couvre
  l’ordre, les identités, les boîtes, les rotations, les libellés, les liens,
  les vignettes, le texte et les pixels Poppler à 72 DPI. Les coordonnées
  des annotations sont comparées à la précision `f32` de MuPDF. Les trois
  suppressions totales renvoient `InvalidPlan` sans export. Les sources sont
  restées intactes. Rapports et sorties sous
  `data/output/PAGES-001/t2-candidate-5d705c8.NH3MfZ/`, répertoire ignoré neuf.
- Profil DOC au code 0. QA indépendante de ce candidat, WebView réelle et
  recette mainteneur restent à exécuter. Intégration PENDING.

### QA indépendante du correctif ciblé T2 · 31 décembre 2026

QA `pages_t2_qa`, distincte de DEV ; modèle et effort non attestés dans le
lanceur. Branche `agent/20261230T201626258920Z`, réservation
`a7dadf837babb8912fb5682a1d076713e558f566`, produit testé
`5d705c880075faa2dd756c946833bf39087a032d`, HEAD de départ et candidat QA
`2ac174d6c2ea43b35b8e31784a87b8a513316708`. Checkout initial propre.

Revue du diff Rust et de la borne FFI MuPDF 1.27.2 : la lecture de la table
xref effective précède la résolution, vérifie le document d'origine, les
bornes et l'absence de xref temporaire ; un statut inconnu ne justifie pas
une normalisation. Les entrées libres sont distinguées des entrées absentes,
occupées illisibles ou résolues, y compris dans les deux témoins à révision
incrémentale. Seules les clés `/Names/JavaScript` et `/Outlines` dont les
entrées sont libres sont retirées ; `/Names` est copié avant modification.
Les graphes actifs résolus et les références absentes gardent leurs
restrictions. Le test unitaire modifie après copie l'action et les tableaux
mutables d'un lien URI direct ainsi que le tableau d'annotations, puis
vérifie l'original ; l'oracle synthétique détecte aussi une mutation d'une
seule occurrence. La qualification ne constitue pas une preuve générale de
sûreté de MuPDF ni de tous les graphes PDF.

Environnement Linux x86_64 et cache Core conservé ; répertoire de résultats
ignoré neuf `data/output/PAGES-001/t2-independent.*`. Sonde recompilée depuis
le produit avec `rustc` et la bibliothèque Core reconstruite. Commandes :
`cargo fmt -p pdf-core --check`, `cargo build --offline --locked -p pdf-core
--lib`, `cargo test --offline --locked -p pdf-core`, `cargo clippy --offline
--locked -p pdf-core --all-targets -- -D warnings` : code 0, 30 tests réussis.
`verify_compat.py` et `verify.py --negative` sur les sorties synthétiques
neuves : code 0 ; 36 et 21 exports contrôlés respectivement, mutations
négatives détectées. QPDF, pypdf strict et Poppler recoupent structure,
relations et rendus selon les oracles. `python -B docs/migration-native/check.py`
et `python -B scripts/check-doc-links.py` : code 0.

Rejeu local des quinze opérations autorisées avec la sonde recompilée et
`verify-private.py` : 15 exports conformes aux contrôles QPDF, pypdf strict et
Poppler ; trois suppressions totales refusées `InvalidPlan` sans export.
Les trois sources sont restées intactes, vérification avant/après dans le
processus ; aucun contenu ni métadonnée privée n'est versionné. Ce rejeu
réutilise l'oracle DEV et couvre son périmètre, pas tous les PDF possibles.
Les sorties et journaux privés restent dans le répertoire ignoré neuf.

**Verdict QA : PASS borné au correctif Core et au candidat ci-dessus.** Aucun
écart reproductible relevé sur ce périmètre. P12 WebView réelle demeure
NOT_RUN, USER demeure en attente et intégration PENDING ; ce verdict ne
modifie ni la qualification antérieure ni les décisions du mainteneur.

## Reprise du démarrage desktop du 31 décembre 2026

Le mainteneur rapporte un échec de `native:start` et `native:smoke` sous
Windows et WSL à la vérification d’empreinte du wrapper MuPDF. Le résultat
Core du candidat antérieur reste rattaché à sa qualification. Cette reprise
doit identifier et vérifier la provenance des octets divergents, mettre à jour
le verrou seulement si ces changements sont autorisés et ajouter un témoin
d’intégrité avant lancement. Les contrôles d’empreinte, la provenance Cargo
et les réserves MIG-001 restent applicables.

Rejouer les contrôles Core pertinents et tenter le smoke dans l’environnement
disponible. Consigner les essais exécutés et les NOT_RUN, puis préparer la
recette USER Windows et WSL. FIX Terra Medium, QA Luna si disponible ou Terra
Medium en repli. Commits locaux uniquement.

### FIX démarrage · 31 décembre 2026

- Base centrale `8bcdb67ecbbb27e207fd0996584ffbce0af844cf`, réservation et
  HEAD de départ `306724e5bb4f16a17c0759b6eb70977ccf0f0447`, branche
  `agent/20261231T120241432899Z`, checkout propre ; produit FIX
  `73f4284` ; QA indépendante et recette USER à refaire sur le candidat,
  intégration PENDING. Aucun accès privé, aucun changement de Core ni décision
  MIG-001.
- Reproduction : `node -e 'import("./apps/desktop/mupdf-profile.mjs").then(m=>m.checkLock())'`
  échoue ligne 23 avec « Empreinte du patch MuPDF incorrecte ». Un calcul Python
  indépendant sur les 67 blobs Git triés, chemin relatif UTF-8 + NUL + octets +
  NUL, donne avant `c030e98` :
  `70b34e6266f333ded1cb56aaedfb94059dfe49de5ebe8ebcbd31893a43175cf3` ;
  au HEAD : `76d1edfe47775546139b0d4589073a7ab45251120d424817d12b3cfdd4d99d51`.
  `git diff c030e98^ HEAD` ne montre que `src/pdf/document.rs` et
  `src/pdf/mod.rs` dans le wrapper ; tous les autres octets versionnés sont
  identiques. Les commits appliqués `c030e98cfc594cae60df9fcdc4a962b338c3300e`
  et `fb7a9b1fa24fba954d0f190f94f92f68a7e8cbeb` portent les adaptations
  PAGES-001 ; ces identifiants diffèrent des SHA historiques avant application,
  dont l'objet produit `5d705c880075faa2dd756c946833bf39087a032d` n'est pas
  présent dans ce clone. `Cargo.lock`, le wrapper et le Core sont inchangés
  entre la base centrale et le produit FIX. Le verrou est actualisé sans retirer
  les contrôles de provenance, d'arborescence et d'archives.
- Linux x86_64, Node 22.22.0 : `node --test apps/desktop/mupdf-profile.test.mjs`
  PASS 1/1 : copie synthétique isolée dans le workspace, `native:start` passe
  le verrou et atteint le diagnostic de build absent ; après mutation, refus
  avant le lancement d'un faux binaire. `npm ci` web avec cache local PASS ;
  `npm run native:smoke` atteint ensuite le prérequis d'affichage absent, FAIL
  environnement, preuve `data/output/MIG-MVP-004/smoke-Zvw0qH/result.log`.
  Build et parcours WebView NOT_RUN. `cargo test --locked -p pdf-core --test pages`
  NOT_RUN : Cargo absent ; installation de Rust 1.90.0 dans `.cache` tentée,
  téléchargement de l'installateur sans progression interrompu. Les résultats
  Core précédents restent attachés à leur SHA ; aucune requalification Core ici.
  `python3 -B scripts/check-doc-links.py` et `python3 -B docs/migration-native/check.py`
  PASS ; `git diff --check` PASS.

#### Recette proposée Windows et WSL

Sur le SHA qualifié, en Developer PowerShell MSVC configuré sous Windows, ou en
session WSLg sous WSL, installer les dépendances web si absentes avec
`npm --prefix apps/web ci` (`npm.cmd` sous Windows). Exécuter
`npm --prefix apps/desktop run native:smoke`, qui construit d'abord le binaire
normal puis vérifie le parcours de démarrage `step=15`. Ensuite exécuter
`npm --prefix apps/desktop run native:start`. Ce smoke ne valide pas les cinq
opérations PAGES-001 : les exercer séparément dans la WebView avec sauvegarde,
réouverture et vérification des résultats. Consigner plateforme, SHA, résultats,
preuves et tout refus ; aucune recette USER n'est déclarée ici.

### QA indépendante du démarrage · 31 décembre 2026

- Relecteur indépendant `pages_start_qa`, Terra Medium en repli autorisé ; Luna
  absente du catalogue transmis. Base centrale `8bcdb67ecbbb27e207fd0996584ffbce0af844cf`,
  réservation `306724e5bb4f16a17c0759b6eb70977ccf0f0447`, produit
  `73f42847c4e4519dc986359bd79c13cd4be28d36`, HEAD testé
  `d264ecf41d952ef1242eea7dc12fe173b79cd9b2` ; branche attendue,
  checkout initial propre. Aucun accès aux documents privés.
- Un calcul Python indépendant sur les blobs Git, chemins triés et séparateurs
  NUL, trouve 67 fichiers à chaque révision : avant `c030e98`, SHA-256
  `70b34e6266f333ded1cb56aaedfb94059dfe49de5ebe8ebcbd31893a43175cf3` ;
  au produit, `76d1edfe47775546139b0d4589073a7ab45251120d424817d12b3cfdd4d99d51`.
  Le diff ne contient que `src/pdf/document.rs` et `src/pdf/mod.rs`, portés par
  les commits appliqués `c030e98` et `fb7a9b1` : état xref et contrôle du
  document associé. Les 65 autres blobs sont identiques. Entre base et produit,
  aucun changement au Core, au wrapper ou à `Cargo.lock`. La provenance du
  wrapper et le checksum du registre restent contrôlés ; MIG-001 reste BLOCKED,
  sans visa de droits ni modification de son statut.
- `node --test apps/desktop/mupdf-profile.test.mjs` : PASS 1/1. Sonde
  indépendante dans une copie synthétique temporaire sous le dépôt : verrou
  valide atteint le diagnostic de binaire absent ; checksum `mupdf-sys` modifié
  et octets de `src/pdf/mod.rs` modifiés sont chacun refusés, code 1, dans les
  vrais points d'entrée `node native.mjs` et `node native.mjs --start`. Lecture
  de `native.mjs` : `checkLock()` précède sélection de binaire, build web et
  Cargo ; `checkArchives()` précède copie et exécution après build. Le smoke
  appelle ce même lanceur après ses prérequis. Les archives réelles ne sont pas
  inspectées par cette sonde.
- `npm --prefix apps/desktop run native:smoke` : FAIL environnement, absence de
  DISPLAY et WAYLAND_DISPLAY, avant build ou parcours ; preuve locale ignorée
  `data/output/MIG-MVP-004/smoke-CabUoH/result.log`. Linux x86_64, Node 22.22.0.
  Le build desktop complet, la WebView et Windows/WSL restent NOT_RUN ici.
  Contrôles
  documentaires `python3 -B docs/migration-native/check.py` et
  `python3 -B scripts/check-doc-links.py` PASS ; `git diff --check` PASS.
- La recette proposée couvre `native:smoke` puis `native:start`, Windows MSVC
  et WSLg, et rappelle que les cinq opérations exigent une vérification séparée.
  Sur chaque poste, relever le SHA et préparer un build correspondant :
  `native:start` choisit le binaire `native-mvp-*` le plus récemment modifié,
  sans vérifier son SHA. Le smoke reconstruit avant le lancement ; relever aussi
  son journal `step=15`, les refus et les résultats des opérations. USER reste
  une recette humaine distincte, non réalisée ici.
- Après installation locale de Rust 1.90.0 et libclang 18.1.1 sous `.cache`
  par le coordinateur, archives officielles vérifiées par SHA-256,
  `source /workspace/.cache/pages-start-rust/core-env.sh` puis, dans
  `apps/desktop/src-tauri`, `cargo test --locked -p pdf-core` : PASS, 30 tests
  (1 unitaire, 29 intégration), 0 échec. Depuis la racine, dans le même
  environnement, `node experiments/migration-native/MIG-MVP-002/check-alignment.mjs`
  : PASS, archives Linux réellement inspectées et alignements 8/16/32 vérifiés.
  Cette preuve ne qualifie pas les archives Windows ni le build desktop complet.

**Verdict QA : PASS borné au correctif de verrou et aux contrôles ci-dessus**,
avec smoke graphique, parcours WebView et recette USER à réaliser sur les
postes appropriés ; aucune validation globale PAGES-001, aucun visa USER et
aucune intégration ne sont déduits.

## Reprise du 1er janvier 2027 · éditions par occurrence

[PAGES-001-REWORK-001](PAGES-001-REWORK-001.md) reprend les anomalies
d’indépendance des éditions, de texte exporté en FreeText et de smoke à l’étape 9.
Candidat `de4b202b5c0baa72281873ef3f12a2b3a52ced42`, QA PARTIAL, les 15 opérations
privées rejouées sur le Core. Les qualifications antérieures restent rattachées à
leurs SHA. La vraie WebView WSLg et Windows MSVC et la recette USER restent à
effectuer. PAGES-001 reste en REVIEW, intégration PENDING.
