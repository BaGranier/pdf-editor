# Dette technique

## Correctif du 27 décembre 2026

- Étendre la suppression et la greffe aux familles dont les relations globales, champs et balises peuvent être préservés. Les arbres nommés imbriqués et cibles non qualifiées restent limités. Le retrait de pages ne purge pas les objets résiduels.
- Restent ouverts les tampons, les images et signatures image, les liens éditables, les polices libres, le pavage, la finalisation et le biffage irréversible.
- OCR natif sans Python à intégrer après décision sur Tesseract/Leptonica, modèles hors ligne, licences, binaire MSVC et interruption des traitements. MIG-001 reste BLOCKED.
- DOCX éditable restitue les lignes en ordre d’extraction. Colonnes, tableaux, images et styles éditables nécessitent des heuristiques qualifiées. Comparaison de rendu Word/LibreOffice et recette Windows et WSLg à faire.
- [Limites, mesures et recette](../migration-native/tickets/MIG-MVP-004_FONCTIONNALITES_AVANCEES_ET_PDF_COMPLEXES.md#exécution-du-27-décembre-2026).

## Correctif du 26 décembre 2026

- Le texte ajouté natif est qualifié aux quarts de tour. Un angle libre exige un modèle de zone locale pour les emprises obliques et des oracles interopérables de sélection, de dépassement et d'apparence FreeText.
- Le canvas baisse sa densité au plafond de 8 192 px par axe ou 16 Mio de pixels. La netteté au-delà de ces plafonds dépendra d'une éventuelle rasterisation par tuiles.
- Le pincement physique, la netteté après changement d'écran et les dialogues de destination restent à qualifier sous Windows et WSLg. [Résultats et recette](../migration-native/tickets/MIG-MVP-003-REWORK-003_QUALITE_AFFICHAGE_ET_EXPERIENCE_UTILISATEUR.md#exécution-du-26-décembre-2026).

## Correctif du 24 décembre 2026

[Qualification ciblée](../migration-native/tickets/MIG-MVP-003-REWORK-002_STABILISATION_GEOMETRIE_TEXTE_FORMULAIRES.md#exécution-du-24-décembre-2026). Le lecteur peut substituer
sa police à Courier. L’avance et la ligne de base sont fixées, le dessin des glyphes
peut varier. Les lecteurs tiers peuvent ranger FreeText parmi leurs annotations.
L’édition d’un bloc après export ne fait pas partie du contrat de réouverture.
Le verrouillage des valeurs exige un graphe passif qualifié, sans XFA, signature,
action ou surcharge ambiguë sur les widgets. L’édition structurelle reste hors périmètre.
La recette mainteneur T1–T6 et MSVC/WebView2 restent ouvertes. MIG-001 reste BLOCKED.

## Correctif du 22 décembre 2026

[Résultats et restrictions actuels](../migration-native/tickets/MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md#exécution-du-22-décembre-2026).
Les états antérieurs ci-dessous sont datés.

- **Interface**. Les modifications d’occurrences dupliquées suivent la page source dans le modèle commun. L’insertion de page vierge subsiste dans le Core sans commande dans l’interface historique. La validation Core intervient à l’export. L’aperçu local peut différer des apparences PDF, notamment en typographie et sur les formulaires mixtes.
- **Compatibilité**. Les écritures AcroForm exigent encore la qualification du graphe des widgets et annotations. Les notes riches ou verrouillées, les contenus compressés à remplacer, les caractères hors alphabet accepté et les apparences complexes restent limités. Aucun rendu pixel à pixel exhaustif du corpus.
- **Protections**. Les graphes conservés bloquent suppression et duplication, certaines actions et les labels interdisent le changement d’ordre. Aucun déchiffrement interactif, aucune édition de document signé ou réparé. Le retrait logique n’efface pas les données.
- **Qualification**. Impact mémoire de l’ensemble WebView et Core, risque du moteur C dans le processus, reçus IPC perdus, passage Windows et fichiers de recette mainteneur restent ouverts. Redistribution suspendue à MIG-001.

## Prototype MIG-MVP-003

État du 21 décembre 2026, [qualification et reproductions](../migration-native/tickets/MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md#exécution-du-21-décembre-2026).

- **Priorité intégrité, refus volontaires** — `pdf-core/src/relations.rs` exige des relations locales vérifiables. Les pages ciblées ou porteuses de widgets restent obligatoires, même si le lien disparaîtrait. Pas de greffe entre sources, ni copie de pages sur document annoté. Signets, labels, actions complexes, XFA, widgets partagés entre pages, signatures et chiffrement restent bloquants pour l’écriture. Ne pas élargir sans oracle sur le graphe exporté.
- **Risque résiduel** — Le contenu retiré peut subsister dans les objets orphelins. Pas de confidentialité garantie. MuPDF C reste dans le processus. La reconstruction et la relecture à chaque action, les allocations avant limite et la perte d’accusé IPC après acceptation restent à étudier. Sauvegarder dans un nouveau fichier et contrôler toute publication incertaine avant reprise.
- **Lot C limité** — `editing.rs` et `Editor.tsx` ne rééditent que les objets créés dans le plan courant. Après réouverture les marques sont conservées. Pas de fils de commentaires, sélection sémantique du texte marqué, signature image, tracé multigeste ou filigrane en mosaïque. Formes simples, ligne diagonale et texte ASCII sur une ligne. Les brouillons non appliqués se perdent en quittant l’outil ou la page.
- **Lot C, refus locaux** — `forms.rs` ne crée ni ne verrouille de champs et ne traite pas la saisie multiligne, les scripts ou la sélection multiple. Une nouvelle apparence Courier peut changer la typographie du champ modifié. `text.rs` ne traite qu’un Tj initial strict, sans compression, césure, police embarquée ni réagencement.
- **Qualification ouverte** — Windows MSVC et W1–W6, lecteurs tiers interactifs, écrans étroits et très gros fichiers restent à tester. Le défaut de hauteur des entrées observé dans WebKitGTK a été corrigé et couvert dans le pilote natif. Aucune reprise de session au redémarrage. OCR, conversions, biffage sécurisé, signature cryptographique, isolation du moteur et packaging restent hors mission. Diffusion suspendue à MIG-001.

## MIG-MVP-001 · Prototype Rust du 20 décembre 2026

- Restreindre l’usage aux PDF simples de confiance. La primitive classique ne valide pas toute la sémantique PDF ni le coût des données décompressées par la WebView. Qualifier les autres graphes après arbitrage des droits et du worker.
- Le retrait logique conserve les objets orphelins. Garder biffage, annotations, formulaires, chiffrement et signatures hors du profil tant que leur intégrité reste ouverte.
- Qualifier les dialogues réels, la concurrence sur les répertoires parents, la récupération après crash et les erreurs d’ACK. La détection d’incertitude est limitée à la session.
- Rapprocher le profil React réduit de l’éditeur historique au fur et à mesure des capacités. Rejouer le [parcours et ses oracles](../migration-native/tickets/MIG-MVP-001_NATIVE_BACKEND_MVP.md#12-journal-du-20-décembre-2026) sur machines propres avant toute diffusion.

Le gate Windows 006 reste **NOT READY**. La décision AGPL est approuvée ; les
obligations de sources et notices transitives restent ouvertes. Les blockers
P0 actifs sont centralisés dans [NEXT_STEPS.md](NEXT_STEPS.md), sans recopier
la campagne de QA. Le périmètre Preview actif est dans [MVP_STATUS.md](MVP_STATUS.md).
L'ouverture des PDF protégés et la rotation OCR manuelle sont implémentées.
Deskew/orientation automatique et signature cryptographique restent hors MVP.

Ce document recense les travaux structurels identifiés mais volontairement
exclus des tickets de stabilisation fonctionnelle.

## Suivi de la stabilisation de novembre 2026

[STAB-2026-11](STAB-2026-11.md) relie les observations initiales
aux correctifs et aux validations disponibles. La qualification du candidat,
l'impression Windows et les mesures natives restent liées aux gates existants.
Les limites historiques des autres fonctions restent dans leurs sections
canoniques ci-dessous.

## WEB-RESTORE-006 — Restauration navigateur à requalifier

Corrigé par MVP-001 : le PDF est écrit avant publication de son onglet et le
helper QA ferme sa connexion quand le store n'existe pas encore. QA-E2E-008/010
ont passé trois répétitions par navigateur, sans retirer le reload. Une entrée
invalide ne bloque pas les documents valides et reste conservée pour récupération.
Le desktop ne restaure volontairement pas ses sources natives via IndexedDB.

## Orchestration frontend et styles

`apps/web/src/App.tsx` et `App.css` concentrent encore l'orchestration des outils,
dialogues, sauvegarde/export et layout. Les états et traitements OCR/conversion
sont isolés dans `hooks/useDocumentProcessing.ts`, avec entrées explicites
(document source, URL moteur, ouverture du résultat et feedback). Les modules documentaires,
recherche et composants extraits ne suppriment pas ce couplage.

La restauration/persistance est le prochain candidat identifié : effets de
restauration et snapshots restent mêlés au cycle de vie des documents. Extraire
progressivement un domaine à la fois, avec ses styles, sans changement
fonctionnel ni visuel associé. Conserver les tests du domaine et la gate
transverse de [QA_AUTOMATION.md](../qa/QA_AUTOMATION.md). Le découpage du bundle et
le poids du worker PDF.js demandent une mesure avant optimisation.

## SHARED-ARCH-001 — Contrats partagés

Le placeholder `packages/shared` a été supprimé : il ne contenait ni package,
ni schéma, ni consommateur. Les contrats restent pour l'instant typés dans leurs
couches respectives.

Un package commun ne devra être recréé que lorsqu'une source de vérité réellement
partageable existe, par exemple un schéma JSON/OpenAPI générant les modèles
TypeScript et Python. Dupliquer manuellement les mêmes types dans un pseudo-package
commun ne résoudrait pas le risque de divergence.

## BUILD-DISK-001 — Artefacts desktop locaux

Les sorties Rust sous `apps/desktop/src-tauri/target` sont ignorées par Git mais
peuvent occuper plusieurs gigaoctets. Pour récupérer cet espace sans modifier les
sources :

```bash
cd apps/desktop/src-tauri
cargo clean
```

Le prochain `cargo check` ou build recompilera les dépendances nécessaires.

## VIEWER-QA-001 — Validation navigateur finale des modes viewer

Les modes Continu, Page unique, Présentation et les deux vues multipages sont disponibles.
Les scénarios Playwright Chromium et Firefox sont désormais exécutables dans le
workspace. Il reste la QA manuelle sur un écran HiDPI et dans la WebView Tauri,
notamment portrait, paysage, fullscreen, sortie `Escape`, navigation clavier et
netteté du texte fin.

Le code ne contient pas de branche Firefox : le canvas PDF.js utilise le même
backing store proportionnel au DPR dans les deux navigateurs.

## Liens PDF et export réorganisé

Les signets restent en lecture seule. Les liens d’origine en URI HTTP(S) et
GoTo explicite de type Fit ou XYZ sont éditables lorsque leur annotation est
identifiable. Les destinations nommées et autres variantes GoTo restent
navigables dans la visionneuse. La navigation conserve les coordonnées utiles
de la cible. Le zoom prescrit par un lien ne modifie pas le zoom du lecteur.

Un ordre de pages identique conserve le catalogue, les signets et les
destinations nommées hors des restrictions existantes pour le biffage sécurisé
et les AcroForms réorganisés. Les liens internes d’un document réorganisé
pointent vers la première occurrence de la cible, ou vers leur propre occurrence
pour un renvoi à la même page. Une cible d’origine absente est omise. Les signets
ne sont pas reconstruits après extraction, fusion ou réorganisation des pages.

Le worker PDF.js expose le type d’action d’origine par un correctif déterministe
à revérifier lors d’une montée de version. Les contrôles de redistribution
comparent le worker livré au résultat attendu de ce correctif.

## IMAGE-MEMORY-004 — Assets et sessions longues

Les nouveaux imports/exports ont des budgets pixels/RGBA/copies et transportent
les binaires hors du champ JSON limité à 1 Mio. Dix instances partagent un asset.
La RAM après plusieurs exports ouverts reste élevée ; le stress natif sur dix
imports ne prouve pas l'absence de fuite GPU ou de références d'historique.
Qualifier vingt assets distincts, plusieurs cycles et la fermeture des documents,
puis vérifier le pruning existant, qui tient compte des documents, undo/redo,
signature en attente et presse-papiers. Les budgets portent sur la session et ne sont pas un seuil de RAM
totale. Le rapport 004 contient les snapshots, sans faux seuil de release.

## PDF-PERF-001 — Limites mémoire et exports extrêmes

Les seuils de 50 Mo, 250 pages et huit documents ouverts restent des
avertissements non bloquants. Le texte natif est chargé sur la page active en
Continu et sur les pages rendues en multipage. Le rendu mono-page utilise deux
buffers et les modes défilants partagent une fenêtre de pages visibles avec
deux pages de marge. PDF.js charge les documents
en mémoire et IndexedDB les persiste intégralement ; les exports de plusieurs
milliers de pages, les quotas navigateur, la RAM/GPU réelle et la WebView native
doivent encore être mesurés sur les machines cibles. Le warning Vite sur la
taille du bundle PDF.js reste non bloquant.

## BACKEND-TEST-001 — Multipart FastAPI d'intégration

Le ticket 004 ajoute le multipart ASGI réel avec images synthétiques de 1,4 à
10,8 Mo, sans nouvelle dépendance majeure. Les exports sont rouverts et inspectés.
Les charges extrêmes et erreurs de transport réelles restent à étendre.

## NATIVE-TEXT-002 — Shaping et transformations avancées

L'édition native couvre les spans homogènes horizontaux et les rotations
orthogonales. Le shaping complexe, les matrices arbitraires, les fontes
variables/collections TTC, le subsetting avancé et le regroupement sémantique
de spans en paragraphes restent des évolutions dédiées. Ils ne doivent pas être
contournés par rasterisation, faux style CSS ou remplacement visuel opaque.

## WINDOWS-NATIVE-QUALIFICATION-002 — Release Windows encore incomplète

La campagne native est détaillée dans
[QA_AUTOMATION.md](../qa/QA_AUTOMATION.md), avec l'état actif dans [MVP_STATUS.md](MVP_STATUS.md).
Le crash forcé du shell termine désormais les descendants backend par Job Object,
mais son dossier temporaire peut subsister. Le ticket 004 nettoie au démarrage
les dossiers de plus de 24 h munis d'une lease, seulement si le PID est prouvé
absent ; les dossiers legacy sans lease sont conservés. Restent : DPI natifs variés et
multi-écran, installation MSI avec droits administrateur, WebView2 absent/offline,
impression produite, chemins réseau/OneDrive, association par double-clic et
validation visuelle LibreOffice. Une VM sans outils dev est nécessaire pour
qualifier l'autonomie utilisateur. Le sidecar Windows embarque désormais OCR
MuPDF/Tesseract et les langues eng/fra/osd. Le smoke clean et l'écran 1080×1900
restent ENV (VM inaccessible). L'absence de deskew, la qualité des scans tournés,
les obligations de redistribution de la voie AGPL approuvée et la mémoire
cumulée des images restent à traiter. Le deskew relève des P1, la mémoire
extrême des P2 ; ils ne deviennent pas des P0 de ce gate. La baseline n'est pas
un seuil de release.

## WINDOWS-SAVE-LARGE-006 — Transport d'un export volumineux

Une candidate intermédiaire du gate 006 produisait 25 327 909 octets après
compression d'images répétées. L'API répondait, mais le dialogue Save As natif
n'apparaissait pas et la session restait occupée. La correction de compression
produit désormais des fichiers beaucoup plus petits pour cette scène ; elle ne
qualifie pas le transport IPC d'un autre PDF de taille comparable. Reproduire
avec une fixture synthétique indépendante avant de déclarer ce parcours fermé.
Les preuves restent sous `data/output/release-gate-006/`.

## WINDOWS-PRINT-006 — Dialogue Windows non obtenu

Sur l'installation finale du gate 006 (WebView2 155.0.4283.62), Ctrl+P ouvre
l'aperçu. La CSP bloquait les PDF `blob:` ; sa correction permet leur chargement
et supprime les erreurs observées. L'appel d'impression n'a cependant produit
ni dialogue Windows ni fichier Microsoft Print to PDF : statut `KO`, cause
résiduelle non isolée. Les snapshots des fenêtres de l'application, descendants
et dialogues possédés n'ont pas identifié de dialogue d'impression. Ne pas
confondre le message « dialogue demandé » avec un résultat imprimé. Requalifier
portrait multipage et paysage après correction ; aucune dépendance externe ni
rasterisation de remplacement n'est ajoutée dans ce gate.

## DESKTOP-LINUX-001 — QA native et bundle Linux

Le sidecar FastAPI local est supervisé en développement Linux et le workflow
Open / Save / Save As est borné par des commandes Rust qui conservent les
chemins dans le processus natif. Il reste à qualifier ce workflow par dialogue
interactif et après installation d'un bundle. Le lancement par argument est
implémenté, mais l'association installée, le double-clic et le second lancement
nécessitent une QA native ; il n'existe toujours pas de stratégie single-instance.
Les binaires et données OCR (OCRmyPDF, Tesseract, Ghostscript, QPDF), la QA
HiDPI, l'impression, les gros PDF, la signature Windows, la notarisation macOS
et la mise à jour applicative restent à traiter.

Cette dette est durable car elle conditionne une diffusion desktop générale ;
elle est détaillée dans le [contrat Desktop](../architecture/DESKTOP.md). Le [statut MVP](MVP_STATUS.md) porte le périmètre actif.

## Signature cryptographique après le ticket export 003

Les images manuscrites restent des signatures graphiques. L'export AES-256 et
l'aplatissement n'ajoutent pas de signature numérique. Le sous-ticket
[SIGNATURE_NUMERIQUE_004.md](SIGNATURE_NUMERIQUE_004.md) consigne l'audit initial,
la dépendance majeure à autoriser et les preuves de vérification/packaging encore
requises. Les changements partagés du ticket 003 nécessitent une requalification
Windows ; les rapports natifs existants conservent leur portée historique.
