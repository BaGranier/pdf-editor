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
