# MIG-MVP-003-REWORK-002 — Stabilisation géométrique, texte ajouté et verrouillage des formulaires

**Nature :** correctif ciblé de MIG-MVP-003, après REWORK-001.  
**Statut initial :** READY ; MIG-MVP-003 et REWORK-001 restent PARTIAL.  
**Cibles :** Windows x64 MSVC et WSL/Linux x86-64.  
**Modèle conseillé :** Sol High (Sol Extra High si nécessaire) ; escalade vers Astra High seulement si le diagnostic révèle un problème d’architecture ou de FFI complexe.  
**Livraison :** commits locaux sur la branche de session existante ; aucun push ni changement de branche.

## Contexte

PDF Editor est une application desktop locale AGPL v3. La migration vers le backend natif conserve le workspace React/TypeScript de `main`, Tauri/WebView, PDF.js pour le rendu et IPC Tauri vers PDF Core Rust / MuPDF-rs 0.8.0 / MuPDF C 1.27.2 (versions rapportées, vérifier les lockfiles). Python/FastAPI demeure une référence et un outil de QA, jamais une dépendance runtime du profil natif.

REWORK-001 a restauré l’interface historique, amélioré l’ouverture/édition des PDF complexes et laissé visibles les outils non migrés avec des raisons d’indisponibilité. Le rapport du 22 décembre 2026 fait état de 35 tests Rust, 479 Vitest, 12 Playwright, 15 étapes Tauri Linux et 22 copies exportées et vérifiées sur un corpus public. Le dernier HEAD agent annoncé est `359a68b` ; les SHA peuvent différer après réapplication des commits.

La nouvelle recette mainteneur WSL, communiquée le 24 décembre 2026, comporte **22/23 cases cochées** : R1, R2, R3, R5, R6 et trois critères de R4 sont validés par le mainteneur. Le critère « refus limité à l’opération incompatible » n’est pas encore validé. Des défauts supplémentaires ont été constatés sur les outils texte et formulaires. La recette Windows automatisée a compilé et exécuté WebView2 jusqu’à l’étape 15 mais échoue sur un oracle de géométrie ; la recette manuelle Windows est NOT_RUN. Ne pas transformer ces retours en PASS complet.

## Objectif

Corriger les quatre anomalies précises ci-dessous, confirmer la non-régression de REWORK-001, puis fournir une recette Windows/WSL reproductible et courte permettant la clôture du périmètre de MIG-MVP-003. **Pas de refonte d’interface, pas de nouveau plan de migration, pas de restauration exhaustive de fonctionnalités avancées.**

```text
Ajouter/modifier une annotation ou du texte via l’interface historique
→ géométrie stable et cohérente au zoom et à la rotation
→ enregistrer une nouvelle copie fidèle, réouvrir et vérifier indépendamment

Remplir un formulaire → le verrouiller → exporter sous un autre nom
→ réouvrir dans PDF Editor et un autre lecteur en mode remplissage normal
→ champs verrouillés non modifiables, valeurs et apparences conservées.
```

## Inspection préalable obligatoire

Exécuter `git status --short`, `git branch --show-current`, `git log -5 --oneline` et relever le SHA de départ. Le conteneur est issu de `migration/python-to-native` et possède une branche de session `agent/...`. **Ne jamais quitter cette branche.**

Inspecter les fichiers réellement présents, notamment :

- `docs/migration-native/tickets/MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md` et `MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md`, leurs rapports, `NATIVE_API.md`, la matrice de parité et les guides de QA natifs ;
- le workspace React historique partagé et ses composants de texte/commentaire/formulaire, transformations PDF.js, `native/profile.ts`, `native/adapter.ts` si toujours présents, état par onglet et mécanismes d’export ;
- les commandes et tests du shell/Core Rust, schémas de mutations et capacités par document/page/objet, création d’annotations, génération des apparences, AcroForm et flags de champ ;
- `experiments/migration-native/MIG-MVP-003/verify.py`, scripts `windows-mig-mvp-003.ps1` et `windows-mig-mvp-002.ps1`, pilote WebView `native-qa`, tests de géométrie et fixtures ;
- la logique historique correspondante sur la référence Git `main` obtenue **en lecture seule** (`git show`, `git diff` ciblés). Si `main` est absent dans le clone, relever la référence historique validée (`v0.2.0`, SHA annoncé `6f7ad881c9c6084d225e5a1d19b5435e306035b5`) et vérifier qu’elle correspond ; ne pas créer de branche ou worktree. Retrouver notamment la décision produit historique concernant le verrouillage des formulaires, si disponible.

Réutiliser les abstractions et tests existants. Reproduire/diagnostiquer les défauts avant de modifier les attentes des oracles. Une courte note des causes et preuves dans le journal suffit ; aucun audit global préalable.

# 1. Périmètre fonctionnel

## Lot A — Échec géométrique Windows : commentaire QA COMMENT

### Symptôme exact (preuve du mainteneur)

La recette Windows du 24 décembre a compilé `pdf-studio-local`, vérifié le profil MuPDF, exécuté `native-qa PASS step=15` et validé les SHA-256 des sources et QPDF sur les copies. L’échec survient ensuite dans `experiments/migration-native/MIG-MVP-003/verify.py`, ligne 94 de la version testée :

```python
assert added[0]["/Rect"] == [86.25, 73, 104.25, 91]
```

La copie concernée, sur le PC du mainteneur : `data/output/MIG-MVP-002/desktop-sYauqY/edited/copy.pdf`. Journal rapporté : `data/output/MIG-MVP-003/windows-20261224T090805850Z`. Ces chemins peuvent être absents du container ; ne pas prétendre avoir consulté leurs octets si ce n’est pas le cas.

La lecture indépendante pypdf communiquée donne, sur la page 1 :

```text
/Text [190, 112, 210, 132] HIDDEN NOTE A2
/Popup [142, 82, 206, 110] None
/Link [48, 115, 147, 130] None
/Widget [45, 20, 154, 42] None
/Link [155, 115, 180, 130] None
/Text [87, 73, 105, 91] QA COMMENT
/Square [26.4125, 8, 186.4125, 128] None
/Highlight [58.5, 73, 178.5, 95] None
```

| Valeur | Oracle | Windows | Écart |
|---|---:|---:|---:|
| x min | 86,25 | 87 | +0,75 |
| y min | 73 | 73 | 0 |
| x max | 104,25 | 105 | +0,75 |
| y max | 91 | 91 | 0 |
| largeur | 18 | 18 | 0 |
| hauteur | 18 | 18 | 0 |

Il s’agit d’une translation horizontale de 0,75 point PDF, pas d’une erreur de dimension de ce commentaire. Une quantification des événements pointeur ou un écart WebView2/WebKitGTK est une hypothèse, **pas une cause démontrée**. Ce commentaire QA est distinct de l’ajout de texte signalé dans le lot B.

### Travail attendu

- Identifier la chaîne complète : géométrie du viewport PDF.js, dimensions CSS réelles, événement du pilote ou geste utilisateur, conversion viewport→coordonnées PDF, payload IPC, adaptation rotation/boîtes, rectangle final généré par MuPDF, oracle indépendant. Vérifier également l’identification non ambiguë de l’annotation testée (type, page, identifiant/contenu) plutôt qu’une hypothèse d’ordre des objets.
- Distinguer une divergence réelle d’un artefact du pilote de test (click arrondi, scroll, layout, focus, métrique CSS). Corriger d’abord la conversion ou le pilote si nécessaire. Pour un point intentionnellement déterministe, établir l’attendu à partir d’une géométrie indépendante et connue, pas à partir du résultat exporté.
- Si et seulement si l’écart résiduel correspond à une quantification normale démontrée, introduire une tolérance bornée, documentée en points PDF et liée à la précision réelle de l’interaction. Contrôler position **et** dimensions, page, subtype, contenu, orientation et les autres assertions. Ne pas remplacer une assertion géométrique par `qpdf --check` ni rendre l’oracle permissif par opportunisme.
- Tester au moins zoom 50/100/150 %, page tournée, boîte décalée, viewport redimensionné et DPR 1/2 lorsque disponibles. Couvrir plusieurs rectangles/positions, dont une régression capable de détecter un décalage volontairement significatif. Ne pas spécialiser le code produit pour `QA COMMENT` ni une fixture.
- Rejouer le pilote et **l’intégralité** de l’oracle MVP003 : le premier échec a masqué d’éventuels échecs ultérieurs. Linux ne valide pas Windows ; préparer la recette Windows si aucun MSVC/WebView2 réel n’est disponible dans le container.

## Lot B — Texte ajouté : distinction du commentaire et bounding box incohérente

### Symptôme mainteneur (WSL)

L’utilisateur sélectionne l’outil d’ajout de **texte**, et non celui de commentaire. Le résultat est considéré/présenté comme un commentaire ; la bounding box de la zone de texte diffère du texte affiché. Il peut arriver que l’ajout ou l’export renvoie une erreur de taille alors que l’interface n’indiquait pas d’erreur.

Ne pas confondre cette fonctionnalité avec la modification du texte existant d’un PDF. REWORK-001 documentait notamment du texte ajouté sur une ligne ASCII, avec Courier ; la présente mission ne doit pas introduire silencieusement une prise en charge universelle des polices, encodages ou textes existants.

### B1 — Sémantique et comportement historique

- Reproduire le chemin historique d’ajout de texte et celui de commentaire depuis `main`/référence vérifiée. Le choix de l’outil doit créer un objet de la bonne famille dans le modèle frontend, son inspecteur, les calques, le plan natif et la copie exportée.
- Le texte ajouté doit être distingué des notes/commentaires : libellés, sélection, propriétés, édition, liste de commentaires, suppression, historique et réouverture selon le comportement historique. Ne pas classer indistinctement tous les objets d’annotation comme des commentaires.
- Une annotation PDF `FreeText` peut être une représentation légitime du texte ajouté ; un `/Text` est une note de type commentaire. Déterminer la représentation historiquement attendue et celle compatible avec le Core. Ne pas changer arbitrairement le format interne, rasteriser ou aplatir l’ensemble de la page pour masquer le défaut. L’interface et le résultat exporté doivent rester cohérents.
- Ajouter un test démontrant que le même document reçoit un véritable commentaire et un texte ajouté, et que chaque outil produit un résultat distinct et vérifiable. Réouvrir la copie dans PDF Editor et un lecteur indépendant ; les objets non concernés restent préservés.

### B2 — Une géométrie de texte cohérente de bout en bout

- Reproduire au moins un cas de dimension incohérente ou faux `TextOverflow`/erreur de taille. Identifier les contraintes réelles de largeur/hauteur, taille de police, métriques, ascendants/descendants, padding et bordure, interligne si applicable, unités PDF/CSS, rotation et transformations. Examiner les limites exactes actuellement imposées par l’adaptateur et le Core.
- Faire converger les dimensions utilisées par l’outil, son cadre de sélection (bounding box), son rendu/aperçu, son payload et les dimensions/flux d’apparence finaux. Préférer une représentation commune en points PDF et une règle de mise en page partagée/démontrée ; ne pas ajouter un facteur empirique différent pour Windows et Linux.
- Les cas autorisés doivent prévisualiser et exporter le texte à la position et aux dimensions attendues, sans rejet injustifié, texte tronqué ni chevauchement imprévu. Les dépassements réels ou caractères/polices non supportés doivent être signalés au bon moment, idéalement avant l’application/l’export, avec une raison fidèle. Ne pas désactiver la protection contre l’overflow pour faire disparaître les erreurs.
- Vérifier le déplacement, le redimensionnement (selon outils historiques), la modification de taille/contenu, l’undo/redo, les zooms et la rotation. Si le texte tient dans une zone validée par l’interface mais est rejeté au Core, démontrer et corriger la divergence ; si une contrainte n’est connue qu’au Core, synchroniser validation et message avec le frontend.
- Couvrir les cas de texte court/long dans la limite actuellement prise en charge, zone étroite, ajustement de taille, caractère non supporté, page tournée et plusieurs DPI. Vérifier indépendamment la présence du texte et géométrie des objets/flux d’apparence (et rendu lorsque pertinent) ; distinguer un rectangle de sélection d’un vrai débordement de contenu visible.

## Lot C — Verrouillage des formulaires non persistant après export

### Symptôme exact (WSL)

Sur le fichier de test `radio.pdf`, le mainteneur a activé le verrouillage du formulaire dans PDF Editor, puis utilisé Enregistrer sous. Dans un autre éditeur PDF, il pouvait encore modifier la valeur du champ radio de la copie exportée. La persistance du verrouillage n’est donc pas validée. La preuve actuelle est une observation utilisateur ; les flags de la copie concernée n’ont pas encore été inspectés ici. Ne pas conclure automatiquement à une cause précise (UI, payload, Core, écriture ou lecteur contournant volontairement une restriction).

### Travail attendu

- Inspecter et reproduire le workflow existant : commande UI de verrouillage, représentation de l’état, IPC/plan, application du verrouillage dans le Core, sérialisation et réouverture. Si le verrouillage n’est pas encore porté au natif, le rendre réellement opérationnel dans ce périmètre ; ne pas laisser un contrôle faussement actif.
- Distinguer verrouillage de structure (création/déplacement/suppression de champ), verrouillage des valeurs (remplissage), et restriction persistante inscrite au PDF. Respecter les décisions historiques de `main` ; l’exigence explicite du mainteneur pour ce ticket est **qu’un champ verrouillé ne puisse plus être rempli normalement après Enregistrer sous et réouverture dans un lecteur qui respecte les flags PDF**.
- Sur les AcroForm qualifiés, appliquer les flags de champ appropriés, notamment `ReadOnly` dans `/Ff` lorsque cette sémantique est requise. Vérifier l’héritage des attributs de champ et le champ parent des groupes radio, les widgets et autres types de champs pris en charge. Conserver les autres bits de `/Ff` (radio, obligatoire, choix, etc.) ainsi que les valeurs, `/V`, `/AS`, apparences `/AP`, identités et relations. Éviter la suppression de flags/verrous déjà présents ou le déverrouillage d’un champ dont l’édition est interdite par une protection légitime.
- Répercuter la disponibilité de l’édition dans l’interface dès le verrouillage selon le workflow attendu. Une réouverture doit retrouver l’état persistant. Tester l’annulation/rétablissement et le dirty state de cette mutation, ainsi que l’annulation du dialogue d’export. Ne pas modifier le fichier source.
- Tester radio en priorité sur `experiments/migration-native/MIG-MVP-003/fixtures/radio.pdf`, ainsi que les champs texte/case/choix qualifiés de `workspace.pdf`, `pdf-acroform.pdf` ou autres témoins effectivement disponibles. Inclure un groupe avec champ parent et plusieurs widgets, et un champ initialement verrouillé ou avec d’autres flags non concernés. Pour un formulaire mixte/non qualifié, refuser seulement les mutations non sûres et préserver les champs existants.
- Valider objectivement la copie exportée par un lecteur indépendant (pypdf, contrôle du champ et flags réellement effectifs, relation parent/widgets, valeurs et apparences) ; la seule présence d’un état UI « verrouillé » n’est pas une preuve. Rejouer l’export, réouvrir puis essayer le remplissage normal dans PDF Editor et un autre lecteur respectant les restrictions. Si un logiciel permet expressément de rééditer la structure ou de contourner un flag, distinguer cela d’un remplissage normal : un flag de formulaire n’est pas un chiffrement ou un verrou de sécurité inviolable.
- Ne pas aplatir/rasteriser le formulaire ni introduire un chiffrement, une signature ou une modification globale des permissions simplement pour rendre les champs non interactifs. Ne pas prétendre verrouiller toutes les structures PDF (XFA, signatures, champs complexes) sans qualification. Conserver les limites et protections existantes.

## Lot D — Qualification du refus localisé et non-régression

Le dernier critère R4 (« refus limité à l’opération incompatible ») n’a pas été coché ; cela signifie non validé, pas nécessairement un FAIL reproduit. Choisir au moins un document complexe connu avec une opération interdite (ex. permutation incompatible avec des relations/labels, champ non modifiable, ou remplacement de texte non supporté) et une opération adjacente autorisée (rotation, annotation/forme sur une page qualifiée).

Démontrer que le refus laisse l’autre action disponible et ne modifie ni source, plan, historique ni dirty state. Si le refus est détectable avant export, le signaler au moment pertinent ; si détectable seulement lors d’une transaction, conserver le brouillon et une raison précise, sans publication partielle. Ne pas élargir les capacités au-delà de celles prouvées sûres et ne pas neutraliser les protections de REWORK-001.

# 2. UX / interface

Conserver strictement le workspace React historique rétabli dans REWORK-001 : mêmes panneaux, outils, thèmes, modes, raccourcis et contrôles visibles. Ne pas réintroduire d’interface native de démonstration. Distinguer clairement édition de texte ajouté, note, état verrouillé et indisponibilité liée au document. Préserver les outils non migrés désactivés avec explication ; le verrouillage des formulaires couvert par ce ticket doit fonctionner réellement sur les cas qualifiés. Aucun faux succès ou no-op actif.

# 3. Modèle / état frontend et contrats IPC

Adapter les types et contrats existants au minimum nécessaire : distinction note/texte, géométrie PDF et flags de formulaire. Préserver les IDs document/session/page/champ, révisions et isolation multi-document. Ne pas introduire une seconde source de vérité concurrente. Le frontend ne doit pas considérer une modification exportable si le Core la rejette ou si le payload omet la mutation de verrouillage. Conserver codes d’erreur, capacités et protections de permission.

# 4. Coordonnées et viewer

PDF.js reste le moteur de rendu. Distinguer pixels CSS, DPR et points PDF ; vérifier viewport, zoom, redimensionnement, CropBox/MediaBox et rotation. Les coordonnées PDF restent la source de vérité permanente. Pas de correction empirique globale de +/−0,75 point. Les tests comparent des géométries attendues indépendantes et non des valeurs déduites circulairement de la sortie réelle.

# 5. Undo / redo et # 6. Dirty state

Toute mutation logique (ajout/modification de texte, commentaire, verrouillage de formulaire) doit être atomique et ne créer qu’une entrée d’historique ; état dirty propre à l’onglet. Tester undo/redo des flags de verrouillage et du texte, export annulé et export réussi, absence d’effet pour les opérations refusées et navigation. Ne pas régresser les confirmations de fermeture.

# 7. Backend / export PDF

Conserver le PDF Core Rust indépendant, MuPDF-rs/MuPDF et IPC, profil natif sans Python/FastAPI, aucune modification directe de `.cargo/registry`, aucune désactivation d’assertions ABI ou protections de graphe. Ne pas introduire de Rust `unsafe` dans le Core. Préserver la transaction d’export, les aliases/chemins, sources immuables, objets non concernés, relations, textes et vecteurs. Le verrouillage ne doit pas détruire la structure AcroForm ou transformer les champs en image. Les exports sont vérifiés après relecture indépendante, pas uniquement par le même moteur.

# 8. Rétrocompatibilité

Comparer les workflows concernés à la référence historique vérifiée ; maintenir la parité visuelle acquise, la compatibilité des PDF précédemment qualifiés, l’ouverture multi-document et les capacités contextualisées. Les limites de texte/polices et des types de champs non qualifiés restent explicites. Ne pas confondre texte ajouté avec l’édition généralisée du texte existant.

# 9. Accessibilité

Préserver navigation clavier, focus, tooltips, saisie de texte et raccourcis. Le verrouillage et les raisons de refus doivent être accessibles et pas seulement colorés ; les contrôles ne doivent pas apparaître actifs en cas d’impossibilité de mutation.

# 10–12. Tests frontend, backend et E2E

- Tests unitaires frontend : sélection texte vs commentaire, géométrie et métriques/validation, interaction après zoom/rotation, verrouillage et payload, états réouverts, historique et refus contextualisés. Utiliser les composants communs réels.
- Tests Rust Core/IPC : coordonnées et assertions indépendantes, type d’objet et contenu PDF, création/écriture des champs qualifiés avec flags et parents corrects, préservation des valeurs et objets non concernés, transactions et documents protégés, fermeture et session par onglet.
- Oracles QPDF/pypdf/Poppler : contrôles structurels/visuels adaptés ; intégrer les nouveaux cas aux vérificateurs existants et démontrer qu’ils détectent les anomalies visées. Ne pas modifier les seuils d’intégrité pour faire passer la recette. Utiliser des exemples synthétiques reproductibles et au moins un document réel/complexe autorisé pour la non-régression de REWORK-001. Ne pas inclure de PDF personnels dans Git sans autorisation.
- Rejouer suites Rust/Clippy, Vitest/lint/typecheck/build, E2E ciblés et smoke test Tauri Linux **réel**, profil MuPDF et preuve native. Distinction claire entre scénarios IPC simulée, référence historique et vrai desktop. Tester le chemin de sauvegarde avec annulation et copie finale contenant texte, commentaire, formulaire verrouillé.
- Windows x64 MSVC/WebView2 : exécuter si disponible côté agent ; sinon ajouter/adapter les assertions et fournir une procédure mainteneur reproductible sans annoncer de PASS Windows. Rejouer le script existant complet `scripts/windows-mig-mvp-003.ps1` (qui délègue à son pilote), le test géométrique et toute la validation des copies, y compris le verrouillage persistant. Conserver le cache de compilation sécurisé et réutiliser `native:start` pour l’exécutable normal ; ne pas imposer de rebuild pour chaque test manuel.

# 13. Recette mainteneur ciblée (~10 à 20 minutes hors compilation)

Conserver les 22/23 vérifications WSL cochées antérieurement comme résultat du mainteneur sur REWORK-001, pas comme preuve automatique sur la nouvelle version. Marquer chaque revalidation PASS/FAIL/NOT_RUN/BLOCKED. Les réponses déjà constatées ne doivent pas être réécrites rétroactivement.

| Test | Manipulation attendue | Plateformes |
|---|---|---|
| T1 — Géométrie | Ajouter un commentaire à plusieurs zooms ; exporter et réouvrir ; vérifier position et dimensions, exécuter le vérificateur de copie | WSL + Windows |
| T2 — Texte vs commentaire | Ajouter une zone de texte et une note sur la même page ; sélectionner/modifier chacun ; vérifier présentation et export distincts | WSL + Windows |
| T3 — Dimensions | Tester texte court, zone étroite, changement de taille/zoom/rotation ; une zone valide s’exporte ; dépassement réel correctement signalé | WSL + Windows |
| T4 — Radio verrouillé | Ouvrir radio.pdf, remplir, verrouiller, exporter sous un nouveau nom, ouvrir dans PDF Editor et un lecteur indépendant en mode remplissage normal ; valeur et apparence intactes, impossible de changer la valeur via remplissage normal | WSL + Windows |
| T5 — Autres champs et refus | Sur un formulaire qualifié, vérifier lock/undo/redo et préservation de flags ; sur un PDF complexe, tenter une mutation refusée puis une mutation autorisée | WSL + Windows |
| T6 — Socle | Miniature/navigation, multi-document, export et copie indépendante, original intact, fermeture/relance ; reprendre R1–R6 Windows si pas encore fait | WSL + Windows |

Sous WSL : vérifier l’espace disponible, compiler une seule fois `npm --prefix apps/desktop run native:build`, puis lancer `npm --prefix apps/desktop run native:start`. Sous Windows : depuis Developer PowerShell x64 avec prérequis MVP002 déjà documentés, vérifier l’espace C:, `LIBCLANG_PATH`, QPDF et pypdf ; exécuter `.\scripts\windows-mig-mvp-003.ps1`, conserver le résultat et lancer `npm.cmd --prefix apps/desktop run native:start` sur le binaire normal issu de la version testée (compiler le profil normal si nécessaire). Ne pas supprimer les rapports de preuve, ni reconstruire systématiquement MuPDF à chaque lancement. Indiquer le SHA exact testé et les chemins des copies et rapports ; éviter les données personnelles dans les journaux partagés.

# 14. Non-régression

Conserver les acquis MVP002/MVP003 et REWORK-001 : interface de `main`, outils non migrés clairement désactivés, ouverture de PDF réels complexes, multi-document, limites de ressources documentées, organisation autorisée, préservation annotations/liens/signets/formulaires, original SHA-256, undo/redo, dirty state, export transactionnel et fermeture. Rejouer des témoins antérieurs ciblés, y compris ceux de la campagne publique si disponibles. Le succès de la QA n’autorise pas à conclure à une parité universelle.

# 15. Hors périmètre

- OCR, conversions, biffage sécurisé, fusion interdocument, remplacement PDF.js, UI native alternative, refonte générale, optimisation complète des caches et grands documents, packaging/distribution, audit MIG-001.
- Extension exhaustive à tous les encodages/polices ou structures AcroForm/XFA/signatures non qualifiés, création avancée de formulaires, chiffrement et verrouillage de sécurité inviolable. Les fonctionnalités non migrées restent désactivées.
- Nouvelle roadmap de dizaines de tickets ou migration complète du reste de `main`. Ne pas passer à MIG-MVP-004 dans le cadre de ce mandat.

# 16. Ordre recommandé d’implémentation

1. Inspecter le socle et le ticket précédent ; reproduire les anomalies et isoler les causes, avec les preuves déjà fournies par le mainteneur.
2. Lot A : corriger conversion/pilote/oracle de manière justifiée ; vérifier l’ensemble de la géométrie.
3. Lot B : rétablir sémantique du texte et cohérence des métriques ; tests et copies.
4. Lot C : verrouillage persistant des champs, payload/Core/écriture, flags parents et relecture indépendante.
5. Lot D : refus contextualisé, non-régression, recette native et guide Windows/WSL.
6. Documentation et commits, rapport dans le ticket. Livrer un état cohérent par lot ; si un défaut reste non reproduit ou non testé, le qualifier honnêtement, ne pas annoncer un PASS fictif.

# 17–18. Documentation / dette

Ajouter le nouveau mandat/rapport au registre et compléter le journal des deux tickets précédents sans modifier leur cahier des charges ni leurs résultats historiques. Inscrire les 22/23 contrôles WSL rapportés, le FAIL de l’oracle Windows, le détail des coordonnées et les symptômes utilisateur. Documenter les causes réelles, la politique de tolérance éventuelle, les capacités et restrictions texte/formulaires, le sens exact du verrouillage. Réutiliser la matrice, le contrat IPC, les tests et guides existants ; ne pas créer une nouvelle roadmap. MIG-001 reste BLOCKED pour redistribution.

# 19. Git — avant modification (impératif)

Le gestionnaire monte `.agent/workspace/` dans `/workspace`. Rester sur la branche de session `agent/...` actuellement ouverte. Ne pas basculer vers `migration/python-to-native` ou `main`, ne pas créer de branche ni worktree, ne pas modifier main, le gestionnaire ou ses métadonnées. Préserver les changements non liés ; aucun push, reset/rebase destructif ou amendement arbitraire. Le mainteneur récupérera les commits depuis le dépôt hôte via `make agent-diff`, `make agent-stop`, `make agent-apply`.

# 20–22. Vérifications, commits et livraison

Exécuter les suites réellement disponibles et pertinentes, `git diff --check`, `git diff --stat`, `git status --short`, vérifier branche et HEAD. Créer plusieurs commits locaux cohérents si les corrections sont indépendantes (par exemple géométrie, texte, formulaires, QA/documentation). Préserver les lockfiles et profils de compilation sauf justification nécessaire. Aucun cache, PDF personnel ou artefact volumineux non autorisé dans Git. À la fin : `git status --short`, `git branch --show-current`, `git log -5 --oneline`, `git show --stat --oneline HEAD`. Worktree propre sauf exceptions documentées ; aucun push.

---

# Critères d’acceptation — bloquants

- [ ] L’échec Windows du rectangle QA COMMENT est diagnostiqué avec preuve ; correction adaptée, ou tolérance strictement justifiée qui préserve les assertions de position et dimension. L’oracle complet est vert sur le périmètre testé.
- [ ] Texte ajouté et commentaire sont distincts et cohérents avec l’interface historique et le PDF final ; le modèle n’affiche pas le texte ajouté comme une simple note.
- [ ] Bounding box, aperçu, payload et dimensions exportées du texte concordent ; les faux refus de taille sont corrigés et les vrais dépassements sont contrôlés, zoom/rotation inclus.
- [ ] Un verrouillage sur un formulaire qualifié, notamment radio.pdf, est réellement inscrit dans le PDF exporté ; flags effectifs vérifiés indépendamment, autres flags/valeurs/apparences préservés. Remplissage normal impossible après réouverture ; pas de flattening ou contournement des protections.
- [ ] Le refus d’une mutation incompatible est contextualisé et non destructif ; autres actions qualifiées restent possibles, historique/dirty state préservés.
- [ ] Non-régression de l’interface et des compatibilités REWORK-001 ; originaux inchangés, export transactionnel, aucun runtime Python.
- [ ] Tests unitaires, oracles, build et vrai desktop Linux réellement exécutés ; Windows x64 et recette mainteneur réellement validés, sinon PARTIAL avec éléments précis à rejouer. Un `NOT_RUN` n’est pas un PASS.
- [ ] Rapport d’exécution annexé directement au ticket, preuves et limitations, commits locaux, branche intacte, aucun push.

# Rapport final attendu — à remplir par l’agent

**Statut :** DONE / PARTIAL / BLOCKED.  
**Verdict :** GO / GO WITH CONDITIONS / NO GO sur le périmètre qualifié ; distinct de la redistribution.  
**Référence :** branche de session, SHA de départ/de fin, SHA historique de référence, plateformes et versions utilisées.

| Anomalie | Cause réelle démontrée | Correction | Test et preuve | Résultat par plateforme |
|---|---|---|---|---|
| A — Géométrie QA COMMENT | | | | |
| B1 — Texte vs commentaire | | | | |
| B2 — Bounding box / overflow | | | | |
| C — Verrouillage persistant | | | | |
| D — Refus contextualisé | | | | |

Ajouter les commandes exactes, résultats (nombre de tests, codes de sortie, versions, dates, chemins des preuves), oracles avant/après, limites de tolérance éventuelles et leur justification, flags effectifs du PDF exporté, cas non qualifiés, tests Windows/WSL exécutés ou non, recette mainteneur restant à effectuer, fichiers de documentation modifiés, hash/message de chaque commit, état du worktree, aucun push. Ne pas effacer le cahier initial. Les preuves synthétiques, observations du mainteneur et preuves du vrai desktop doivent rester identifiées séparément.

**Consigne finale :** implémenter les corrections concrètes. Ne pas produire une simple analyse, ne pas relancer une refonte et ne pas déclarer MIG-MVP-003 terminé sur le seul résultat des tests Linux. Corriger le comportement observable, les garanties d’intégrité et les oracles plutôt que faire disparaître les symptômes des tests.

## Exécution du 24 décembre 2026

**PARTIAL · GO WITH CONDITIONS** pour la revue des quatre lots sur les témoins qualifiés.
Windows x64 MSVC/WebView2 et la revalidation manuelle WSL/Windows restent **NOT_RUN**
sur ce correctif. MIG-MVP-003 et REWORK-001 restent PARTIAL. **NO GO redistribution**,
MIG-001 BLOCKED. Les cases bloquantes initiales restent à la disposition du mainteneur.

### Traçabilité

- Branche de session unique `agent/20261224T094914173094Z`, départ propre
  `869245657273b8ac15ff455a0483cdd73c0297a6`, également tête locale de
  `migration/python-to-native`. Dernier SHA de réalisation testé
  `f5774b2b9875ee2ec1b2797551a812279fddbd81`. Aucun changement de branche,
  worktree ajouté, push ou changement de lockfile.
- `main` absent. `git rev-parse v0.2.0^{}` donne
  `6f7ad881c9c6084d225e5a1d19b5435e306035b5`. Lecture par `git show` et diff
  ciblé de l’interface et du moteur. La référence distingue l’ajout au contenu
  (`_insert_text_best_effort`), la note et le remplacement. Le cadenas local
  reste hors historique. Le second bouton demande `_apply_acroform_read_only_lock`
  qui ajoute le bit 1 sans régénérer les apparences.
- Le contrôle initial de session a signalé le ticket fourni mais non enregistré.
  Le premier commit inscrit cette mission directe dans le registre et la liste
  vérifiée par `check.py`. Aucun assouplissement du contrôle ni modification du DAG.
- Debian 12 x86-64, Node 22.22.0, Chromium 151.0.7922.34, WebKitGTK 2.50.6,
  rustc/cargo 1.100.1, MuPDF-rs 0.8.0 et MuPDF C 1.27.2, Python 3.12.16,
  pypdf 6.14.2, QPDF 11.3.0, Poppler 22.12.0, Pillow 13.0.0.
  Outils locaux, caches et journaux sous `/workspace/.cache/r2` (ci-dessous M).
  Aucune dépendance runtime Python ajoutée.

### Observations et résultats

Les **22/23** contrôles WSL rapportés concernent REWORK-001. R1, R2, R3, R5, R6
et trois cases de R4 ont été cochés. Le refus local était à vérifier. Le parcours
Windows antérieur atteignait l’étape 15 puis échouait dans pypdf. Les répertoires
`desktop-sYauqY` et `windows-20261224T090805850Z` ne sont pas dans ce clone.
Les valeurs Windows proviennent du mainteneur. Sa copie radio n’a pas été inspectée.

| Anomalie | Diagnostic, correction et preuve | Résultat agent |
|---|---|---|
| A | Les événements synthétiques ne restituent pas tous la fraction de pixel. Le pilote vise des points PDF fixés avant export. Le calque normalise les dimensions CSS et le marqueur tourne autour de son origine. Vérification stricte des quatre côtés et identification unique par type, contenu et page. | PASS Linux, à confirmer dans WebView2 |
| B1 | Les deux plans étaient déjà distincts dans le Core. Une annotation FreeText peut apparaître dans les annotations d’un autre logiciel. Aucune conversion en note reproduite dans PDF Editor. Sélection, propriétés, contenu et liste à la réouverture vérifiés séparément. | PASS sur les témoins Linux, présentation du lecteur du mainteneur à confirmer |
| B2 | Une zone HTML multiligne pouvait accepter une chaîne refusée par le Core. Mesure Courier en points commune à la saisie et au plan, aperçu SVG, erreur accessible, création et redimensionnement bornés à 96 pt. | PASS Linux, Chromium DPR 1/2 et copie Tauri |
| C | Seul le verrou temporaire était actif au natif. La demande persistante était désactivée, sans traitement IPC/Core. Le plan transmet le verrou lié à la source. Le Core remplit puis écrit ReadOnly, relit les identités et les flags avant publication. | PASS Linux, radio réellement rouvert dans Tauri et PDF.js autonome |
| D | Sur GREF, la suppression interdite indique sa raison. Le clic laisse les deux pages, leur ordre, rotations, historique et état propre intacts. Rotation, déplacement, annotations et export restent disponibles. | PASS Linux, contrôle complémentaire D08 |

#### A · Origine de la translation

GREF A2 a pour MediaBox `[0,0,240,180]` et CropBox `[12,8,225,160]`. À 90° et
100 %, le viewport est de 152 × 213 pixels CSS. Le geste fournit des coordonnées client.
On soustrait l’origine du calque et on applique le rapport viewport/rectangle CSS,
sans multiplier par le DPR. Ici `xPDF = 12 + yLocal`, `yPDF = 8 + xLocal`.
Le modèle construit la note de 18 × 18 pt. Le plan transmet le rectangle non tourné
sur l’occurrence p1. La rotation de page est appliquée une seule fois.

Sonde avec les constructeurs du pilote initial, `clientY = top + 75` pour PointerEvent
et `top + 15` pour MouseEvent. À `top = 148.75`, WebKitGTK renvoie 223 et 163,
Chromium 223,75 et 163. Le premier donne donc x = 86,25, le second x = 87.
Avec l’origine de démonstration 148,5875, Chromium donne aussi x = 26,4125 pour
le rectangle. Les origines sont des entrées expérimentales. On ne connaît pas
le top mesuré sur le PC Windows. Le pilote de debug fournit désormais les coordonnées
client fractionnaires des cibles PDF via les événements DOM. Aucun décalage correctif
dans le produit, aucune tolérance ajoutée à l’oracle PDF.

| Objet ajouté en page 1 | Ancienne mesure Windows | Copie Tauri Linux, attente exacte |
|---|---|---|
| /Text QA COMMENT, objet 18 | [87, 73, 105, 91] | [86.25, 73, 104.25, 91] |
| /Square, objet 20 | [26.4125, 8, 186.4125, 128] | [26.25, 8, 186.25, 128] |
| /Highlight, objet 22 | [58.5, 73, 178.5, 95] | [58.5, 73, 178.5, 95], QuadPoints conservés |
| /FreeText QA TEXT, objet 24 | absent de l’ancien parcours | [12, 82, 225, 154] |

Le vérificateur de bureau cible le parcours courant. La dérogation historique pour
un carré centré qui sautait le contrôle de position a été retirée. Les identifiants
ci-dessus sont observés dans la copie, jamais utilisés pour trouver les ajouts.
Sur quatre duplicatas temporaires de même longueur, QPDF accepte la structure,
puis pypdf rejette chacune des mutations de contrôle. X translaté de +0,75 puis
+10 pt, bord droit seul à 107,25, et `/Ff 32769` remplacé par `/Ff 32768`.
Reproduction locale dans `$M/negative.py`, résultats `$M/replayed.log`.

#### B · Mesures du texte

Reproduction Chromium avec le CSS de départ, Courier 10 px, bloc 38 × 50 px,
`ABC DEF`. Dimensions client et défilables identiques à 38 × 50, alors que le
Core exige 44 pt à 100 % (`$M/oldText.log`). Pour n caractères à s points,
l’avance vaut 0,6 × s × n, avec 1 pt de chaque côté. Ligne de base à s du haut,
réserve de 0,25 × s pour les descendantes. Le cadre décrit la zone disponible,
pas le contour de l’encre. En test, six caractères à 10 pt passent à 38 × 12,5,
échouent à 37,99 × 12,5 et 38 × 12,49. Refus avant IPC des entrées hors limites,
des sauts de ligne et des glyphes non ASCII. 256 caractères imprimables maximum,
Courier normal, inspecteur 6–96 pt, Core 4–96 pt. Aucune promesse de police universelle.

Le parcours réel ajoute texte et note ensemble, passe de 60 pt refusés à 12 pt
acceptés, annule et rétablit. La copie contient un flux Courier avec BBox
`[0,0,213,72]`, `1 60.0000 Td (QA TEXT) Tj`. Poppler à 144 ppp, comparaison
avec une référence en mémoire privée uniquement de cet ajout, donne l’encre
`(264,2,286,98)` dans la ligne prévue. PDF Editor retrouve une seule note
éditable et le texte reste visible sur la page, sans bloc local rééditable.
L’original, les liens, l’image, le champ, la note masquée et le remplacement
`EDIT 2` font l’objet de contrôles séparés. Une substitution locale de police
peut modifier les contours. Le profil natif conserve FreeText avec apparence,
distinct de l’insertion dans le contenu du moteur historique.

#### C · Valeurs et flags relus indépendamment

| Témoin | /Ff initial → final | Contrôle |
|---|---|---|
| radio, parent 4, enfants 5 et 6 | 32768 → 32769 | /V /B, /AS /Off et /B, /Parent et /Kids conservés, aucune surcharge enfant, flux /AP identiques |
| GREF code, parent 9 | 2 → 3 | BRAVO dans /V et l’apparence, obligatoire conservé |
| person.name, person.notes, document.reference | 2 → 3, 4096 → 4097, 1 → 1 | Ada, multiligne passif préservé, champ initialement verrouillé intact |
| options.newsletter, person.country, person.interests | 0 → 1, 131072 → 131073, 0 → 1 | Off, Suisse, OCR, index et apparences conservés |

Entre exemplaires remplis et verrouillés de radio et pdf-acroform, Poppler donne
zéro pixel différent. Dans le lecteur PDF.js autonome sans React ni IPC, le clic
change A en B sur la source. Sur les copies Core et Tauri, les deux boutons sont
désactivés et le clic sur A laisse B sélectionné. Même contrôle dans le bureau.
Le brouillon conserve le choix et la demande de verrouillage après annulation du
dialogue. Une publication vérifiée rétablit l’état propre. Aucun aplatissement,
chiffrement ou changement des permissions globales. La commande porte sur le
remplissage normal, sans garantie contre l’édition de structure. Les champs
ambigus, XFA, signatures et scripts ne sont pas qualifiés. Voir le
[contrat](../NATIVE_API.md#texte-notes-et-verrouillage-du-formulaire).

#### D · Témoins réels et intégrité

Deux PDF publics IRS retrouvés avec les SHA-256 exacts de D07 et D08 de la
[campagne précédente](../../../experiments/migration-native/MIG-MVP-003-REWORK-001/resultats.jsonl).
D07 p15, 60 pages et 563 annotations, rotation, permutation et annotation vérifiées.
D08 p17, 142 pages, 2 958 annotations et PageLabels, permutation refusée avec
`Unsupported`, rotation et annotation vérifiées. Cinq copies contrôlées,
originaux inchangés. Aucun PDF du corpus ajouté à Git. Les autres témoins publics
du 22 décembre n’ont pas été rejoués dans cette campagne ciblée.

### Commandes et preuves Linux

Résultats finaux du 24 décembre, code 0 sauf indication explicite. Les journaux
et sorties mentionnés sont locaux et ignorés. Reproduction hors conteneur dans
le [guide de développement](../../getting-started/DEVELOPMENT.md#vérifier-le-profil-natif).
Les outils du conteneur sont isolés par `source /workspace/.cache/r2/env`.
Les bibliothèques GTK et libclang ont été extraites localement. Les premiers
essais manquaient de libclang puis de fichiers pkg-config. Les builds suivants
ont abouti sans modifier le registre Cargo ni le profil MuPDF.

| Commande ou groupe | Résultat et journal sous M |
|---|---|
| `npm ci` dans apps/web et apps/desktop, `uv sync --locked` dans services/pdf-engine | PASS, web.log, npm.log, engine.log |
| `node experiments/migration-native/MIG-MVP-002/check-alignment.mjs` | PASS, alignements 8 et 16 acceptés, 32 rejeté avec E0080 |
| Rust, commandes ci-dessous | 37 tests (16 + 12 + 9), fmt et deux Clippy PASS, fullRust.log, clippy.log, clippyqa.log |
| Dans apps/web, `npm test -- --run --maxWorkers=4`, `npm run lint`, `npm run typecheck:e2e`, `npm run build` | 482 tests dans 86 fichiers, contrôles et build PASS. Avertissement de taille des bundles, unitfinal.log, lint.log, e2e-type.log, build.log |
| Playwright Chromium historique | 12 PASS avec backend local, historical.log |
| Playwright Chromium natif | 4 PASS, pwfull.log. Trois parcours avec IPC simulée, dont cadre, déplacement, redimensionnement, taille, saisie, annulation et zoom sur page tournée, et un lecteur autonome. Test lecteur répété sur la dernière copie, readerfinal.log |
| Référence Python | 80 tests ciblés PASS, cinq avertissements SWIG, Ruff PASS, pytest.log, ruff.log |
| Build normal et build QA | Profils et archives MuPDF vérifiés, normal.log et qabuild.log. `native:start` a chargé le binaire normal, arrêt volontaire par timeout à 18 s, code 124, launch.log. Test de démarrage uniquement |
| Desktop réel Linux, Xvfb et WebKitGTK, dialogues instrumentés | PASS step=15 et fermeture propre, tauri.log. Un premier essai intermédiaire a échoué à l’étape 11 pendant la modification du pilote et des assets. Les builds cohérents ont ensuite réussi, dont deux passages finaux |
| Oracles MVP002 et MVP003, code du guide | PASS sur les témoins Core et sur les trois sorties du bureau. full.log, last.log, replayed.log. Les deux derniers passages donnent les mêmes SHA pour les copies texte et radio |
| Campagne publique ciblée | PASS pour les cinq sorties attendues et refus de l’autre opération, campaign.log |
| `python -B docs/migration-native/check.py`, `python -B -m unittest discover -s docs/migration-native -p 'test_session.py'`, `sha256sum --quiet -c docs/migration-native/fixtures.sha256` | PASS, 71 tickets, 104 arêtes, six tests de session, empreintes intactes |
| `python -B scripts/check-doc-links.py` | FAIL code 1, seul lien cassé dans `apps/desktop/src-tauri/vendor/mupdf-0.8.0/README.md:121` vers `examples/shape_demo.rs`, absent dès la base. Fournisseur inchangé |

Commandes principales depuis la racine. Les chemins fixes identifient cette
exécution. Pour relancer les tests Rust, prendre un répertoire neuf avec
`mktemp -d` comme dans le guide, les témoins sont créés en mode exclusif.

```bash
export PDF_CORE_QA_DIR="$PWD/data/output/MIG-MVP-003/core-eZNElg"
export PDF_DESKTOP_QA_DIR="$PWD/data/output/MIG-MVP-002/desktop-CmG5y6"
(
  cd apps/desktop/src-tauri
  export TAURI_CONFIG="$(cat tauri.native.conf.json)"
  cargo fmt --all -- --check
  cargo test --workspace --locked --features native-mvp
  cargo clippy --workspace --locked --features native-mvp --all-targets -- -D warnings
  cargo clippy --locked --features native-qa --bin pdf-studio-local -- -D warnings
)
(
  cd services/pdf-engine
  "$M/engine/bin/python" -B -m pytest -q tests/{test_export_organize,test_forms,test_native_text_edit,test_text_markup_export,test_text_position_fidelity}.py
  "$M/engine/bin/ruff" check .
)
# Référence seule, dans deux terminaux distincts pendant les 12 tests
(cd services/pdf-engine && "$M/engine/bin/python" -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000)
(cd apps/web && VITE_PDF_ENGINE_URL=http://127.0.0.1:8000 npm run dev -- --host 127.0.0.1 --port 5174)
(cd apps/web && QA_SKIP_WEBSERVERS=1 QA_BASE_URL=http://127.0.0.1:5174 ./node_modules/.bin/playwright test --project=chromium --workers=1 e2e/specs/{text-editing,comments,pdf-forms,organize-pages,native-text-editing}.spec.ts)
(cd apps/web && ./node_modules/.bin/playwright test -c e2e/native/playwright.config.ts)
(cd apps/desktop/src-tauri && cargo build -p pdf-core --locked --example campaign)
"$M/engine/bin/python" -B experiments/migration-native/MIG-MVP-003-REWORK-001/campaign.py "$M/corpus" --core "$M/target/debug/examples/campaign"
npm --prefix apps/desktop run native:build
timeout -k 3 18 env npm_config_script_shell="$M/npm-shell" npm --prefix apps/desktop run native:start
npm --prefix apps/desktop run native:build -- --qa
bash "$M/launch"
```

Le dernier lancement a eu lieu après arrêt d’Uvicorn et Vite. Le lanceur local
exécute le binaire debug dans un répertoire neuf avec PATH limité à ce répertoire,
sous PRoot pour localiser les bibliothèques WebKitGTK extraites dans la session,
avec une limite de 90 s. Le binaire QA est `apps/desktop/build/native-qa-yFTU5i/pdf-studio-local`
et le normal `apps/desktop/build/native-mvp-7xyE3L/pdf-studio-local`. Sur système
équipé, utiliser directement `npm --prefix apps/desktop run native:qa`.
Aucune exécution de serveur dans le profil natif.

```bash
for source in complex geometry pages
do
  "$M/engine/bin/python" -B experiments/migration-native/MIG-MVP-002/verify.py --source "$source" "$PDF_CORE_QA_DIR/$source.pdf"
done
"$M/engine/bin/python" -B experiments/migration-native/MIG-MVP-003/verify.py "$PDF_CORE_QA_DIR"
"$M/engine/bin/python" -B experiments/migration-native/MIG-MVP-002/verify.py --source complex "$PDF_DESKTOP_QA_DIR/copy.pdf"
"$M/engine/bin/python" -B experiments/migration-native/MIG-MVP-003/verify.py --desktop "$PDF_DESKTOP_QA_DIR/edited/copy.pdf"
"$M/engine/bin/python" -B experiments/migration-native/MIG-MVP-003/visual.py "$PDF_CORE_QA_DIR" --desktop "$PDF_DESKTOP_QA_DIR/edited/copy.pdf"
(cd apps/web && ./node_modules/.bin/playwright test -c e2e/native/playwright.config.ts reader)
```

Dernier passage bureau, répertoire `data/output/MIG-MVP-002/desktop-CmG5y6`.

| Copie | SHA-256 |
|---|---|
| copy.pdf | `9db4b7a10d4dfe090ace39e483585c0184042d497b23237ed9e958810e76129c` |
| edited/copy.pdf | `4f20d4d7f5bcffb39f986368f575e16f76f9adf25c5eac490c669d1d3883df1b` |
| radio/copy.pdf | `d3e4ec6cf3829567ffcd4d8a58423a41069552f35cb6f702e3a521b43f9a870d` |

### Recette mainteneur restante, 10 à 20 minutes hors compilation

| Contrôle sur cette version | WSL | Windows |
|---|---|---|
| T1 · Note à 50, 100 et 150 %, rotation, copie réouverte et oracle | NOT_RUN | NOT_RUN |
| T2 · Cadre de texte et note sur la même page, propriétés, modification, suppression puis Annuler, export | NOT_RUN | NOT_RUN |
| T3 · Bloc étroit, modifier taille et contenu, agrandir après avertissement, tourner, exporter | NOT_RUN | NOT_RUN |
| T4 · radio.pdf, B, cadenas puis Verrouiller le PDF pour l’export, confirmer, Enregistrer sous, tenter A dans les deux lecteurs | NOT_RUN | NOT_RUN |
| T5 · pdf-acroform.pdf, remplir, verrouiller, annuler, rétablir. Sur GREF, tenter de supprimer la première page puis tourner la deuxième | NOT_RUN | NOT_RUN |
| T6 · Miniatures, onglets, copie, SHA source, fermeture et relance | NOT_RUN | NOT_RUN |

Sous WSL, `df -h .`, `git rev-parse HEAD`, une compilation normale
`npm --prefix apps/desktop run native:build`, puis `npm --prefix apps/desktop run native:start`.
Pour les copies instrumentées, suivre le guide ci-dessus.
Sous Windows, depuis Developer PowerShell x64 avec les prérequis MVP002, lancer
la recette complète ci-dessous. Le script délégué conserve le cache
`.cache/mvp003/windows-msvc`, contrôle le profil et l’alignement, compile le normal
et le pilote, exécute les tests et relit les trois sorties par QPDF/pypdf.
Conserver le transcript `data/output/MIG-MVP-003/windows-*/smoke.txt`, le SHA et
le chemin `desktop-*` affiché. Reprendre aussi R1–R6 Windows. Le dernier lancement
réutilise le binaire normal de confiance. Aucun PASS Windows déduit de Chromium Linux.

```powershell
git rev-parse HEAD
Get-PSDrive C
Test-Path (Join-Path $env:LIBCLANG_PATH 'libclang.dll')
qpdf --version
python -c "import pypdf; print(pypdf.__version__)"
.\scripts\windows-mig-mvp-003.ps1
npm.cmd --prefix apps/desktop run native:start
```

### Commits locaux et transmission

- `5624cc8115bacafe5208ffa74fa6f96d5858fe02` · docs(migration): réserver MIG-MVP-003-REWORK-002 sur la branche de session
- `addbff6ce63d1f0855af83582bb3f61d180c66ee` · Stabiliser les gestes sur CropBox tournée et contrôler les rectangles exacts
- `3ec294967e74c733459d62f37b9b77a8bcb8757f` · Aligner aperçu et validation Courier sur le Core et distinguer FreeText des notes
- `fd711a31805b306758a5337d8ab0d809f4017cc6` · Persister ReadOnly sur les AcroForm qualifiés et vérifier les copies dans des lecteurs indépendants
- `f5774b2b9875ee2ec1b2797551a812279fddbd81` · Vérifier le refus local, les gestes au zoom et les copies du parcours Windows

Arbre propre au dernier commit de réalisation, `git diff --check` sans erreur.
Le commit documentaire suivant porte ce rapport, les compléments des deux tickets,
TICKET_REGISTRY, NATIVE_API, FEATURE_PARITY, DEVELOPMENT, TECHNICAL_DEBT et MVP_STATUS.
Son SHA et son message se lisent sans autoréférence avec
`git log -1 --format="%H %s" -- docs/migration-native/tickets/MIG-MVP-003-REWORK-002*.md`.
Transmission au mainteneur pour revue, sans intégration ni push.
