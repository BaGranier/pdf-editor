# Faisabilité Rust et C au 15 décembre 2026

## Organisation intradocument proposée le 30 décembre 2026

Le candidat [PAGES-001](tickets/PAGES-001.md#rapport-de-réalisation-dev-du-30-décembre-2026)
conserve le couple IPC/moteur `1.1` et `mupdf-1.27.2-rs-0.8.0`.
`native_info` ajoute `canInsertBlank` et `organizationRestriction`. Ce
dernier distingue le catalogue, les objets des pages, les libellés, les
destinations, les signets et le graphe d’annotations ou de champs lorsque la
suppression, la duplication et l’insertion ne sont pas qualifiées.
`canDelete` et `duplicablePages` permettent de refuser une page portant des
widgets tout en autorisant les pages passives du même document.

Les identifiants `pN`, `pN-copyR` et `pN-blankR` conservent leur sens même
si une copie précède l’original ou lui survit. Les destinations visant
l’original demeurent liées à celui-ci. Si l’occurrence est retirée, le Core
élague sa destination nommée, retire son action d’ouverture, neutralise les
liens concernés et conserve les signets parents utiles comme rubriques.
Les copies ont leurs propres dictionnaires de page et d’annotation. Les
apparences et autres ressources immuables peuvent rester partagées.

La page vierge est insérée après la page active. Elle reprend ses boîtes, son
unité et son orientation affichée, avec des ressources vides. En présence de
libellés explicites, les pages existantes et leurs copies conservent leur
libellé et les pages vierges reçoivent `Vierge 1`, `Vierge 2` et ainsi de
suite dans l’ordre du plan. En l’absence de `PageLabels`, la numérotation
ordinaire reste positionnelle.

## Évolutions du 27 décembre 2026

Le contrat ci-dessous s’ajoute à celui du 24 décembre. Le couple IPC/moteur reste `1.1` et `mupdf-1.27.2-rs-0.8.0`.

- `native_info` ajoute `duplicablePages`, `importablePages` et `acceptsImports`.
  La duplication tient compte des cibles, widgets et annotations de la page. Les libellés de pages à arbre plat suivent leurs pages.
- `ownerId` désigne la source propriétaire d’un plan avec import. Les occurrences
  `pN-importR` désignent une page donneuse. Le shell vérifie les sources, les indices,
  les permissions et la cohérence du plan. Au moins une page propriétaire reste dans
  la composition. Le Core greffe les pages originales qualifiées, avec leurs ressources
  et boîtes héritées. Les éditions non exportées du donneur restent dans son onglet.
  Les sources restent ouvertes tant qu’un historique peut les réutiliser.
- `mark` accepte `fill` RGB pour les rectangles et ellipses, et `arrow` avec quatre points
  normalisés. Le masque visuel utilise un rectangle rempli. Les inscriptions
  Courier ajoutées et le filigrane texte acceptent le sous-ensemble Latin-1 imprimable
  encodable en WinAnsi, avec Unicode dans `/Contents`.
- `native_convert` reçoit le nombre d’octets du JSON (u32 little-endian), le JSON UTF-8
  `{id, format, name, indices, sizes, dpi}`, puis les données de chaque page.
  Formats `txt`, `html`, `docx`, `visual`, `png` et `jpeg`. Les indices sont uniques,
  dans l’ordre demandé et basés sur zéro. Le maximum de la trame est de 96 Mio.
  Les parties contiennent des chaînes UTF-8 ou des bitmaps du PDF source rendus
  localement. Le Core contrôle les plages, l’accès, les formats, les dimensions
  (8 192 px par axe, 16 777 216 pixels) et assemble les sorties. Le mode Word
  visuel réserve 1 pt en hauteur par page et utilise des PNG à 150 ppp.
- La commande ouvre un dialogue de destination, valide le nom et publie vers un
  fichier neuf. Elle relit les octets après publication et retourne le nombre de
  pages converties. Le client peut annuler la collecte ou le rendu avant l’IPC.
  Le dialogue de destination est annulable. Une fois la publication engagée, la
  commande termine le contrôle d’intégrité.

## Contrat du profil natif au 24 décembre 2026

Le reste du document conserve l’étude de faisabilité initiale. La réalisation locale est dans
`apps/desktop/src-tauri/crates/pdf-core`, `src/native` du shell et `apps/web/src/native`.
Le [profil MuPDF](../../experiments/migration-native/MIG-MVP-002/PROFIL_MUPDF.md) et le correctif MSVC versionné du wrapper 0.8.0 restent ceux de MVP002. Le Core interdit `unsafe`. Les commandes sont réservées à la fenêtre principale locale.

| Commande | Contrat du profil expérimental |
|---|---|
| `native_status` | IPC 1.1, profil native, moteur mupdf-1.27.2-rs-0.8.0, compose, annotations, forms et native-text. Le client exige ce couple de versions. |
| `native_open`, `native_info(id)` | Le dialogue renvoie une trame binaire avec nom et identifiant opaque, ou `{existing}` pour le même chemin canonique. Info renvoie rotations, canDelete par page, canDuplicate, canReorder, editError et controls par page source. Un contrôle absent n’autorise aucune écriture de champ ou de texte source. |
| `native_preview(input)` | Prépare la révision suivante en mémoire depuis les octets immuables. Retour binaire après réouverture Core. En cas d'échec côté PDF.js, la révision acceptée reste intacte. |
| `native_accept(input)` | Après vérification du nombre et de la rotation des pages par PDF.js, accepte uniquement le même JSON préparé. Le prochain aperçu peut remplacer une préparation abandonnée. |
| `native_compose(ipc,input)` | Exige [1,1], le propriétaire et la révision acceptée, puis publie les octets vérifiés avec le protocole de copie MVP002. À la révision zéro, seule l’identité sans changement est admise. Une publication incertaine bloque les exports de la session. |
| `native_release(id)` | Supprime la source et les préparations du registre. La libération attend le verrou hors du fil de la fenêtre. Une identité inconnue est refusée. |

Le JSON reprend le sous-ensemble mono-source du plan v2 de MIG-005 avec `planRevision`,
`occurrences` et une extension locale `changes: [{occurrenceId, edit}]`. Les identifiants
`pN`, `pN-copyR`, `pN-blankR` suivent l’occurrence pendant les déplacements. N est l’index source
à partir de zéro, R la révision de création choisie par le client. Le shell vérifie unicité,
index, identité source et rotation. Les variantes strictes sont `mark` (kind, rect, color, opacity,
size, text, points, author, angle et offset facultatifs pour les trois derniers),
`field` (name, value), `note` (id, value) et `replace` (original, value).
Les rectangles sont en coordonnées PDF absolues avant rotation, les points de tracé normalisés
dans le rectangle. Aucune commande ne reçoit de chemin, d’opérateur PDF ou de script à exécuter.

Le verrou du registre sérialise les travaux, y compris les dialogues. Les onglets restent
sélectionnables. Limites de 12 sources et 192 Mio d’originaux cumulés, 96 Mio par PDF, 3 000 pages,
150 000 entrées xref, profondeur 32, 1 Mio par plan et 256 Kio de contrôles par source,
256 changements par plan et au plus 64 champs et 64 notes exposés par page. Les allocations de rendu
et les aperçus s’ajoutent aux sources. Les refus comprennent `Unsupported`, `PermissionDenied`,
`ResourceLimit`, `Conflict`, `IntegrityFailed` et l’erreur locale `TextOverflow`.
[Restrictions détaillées](../product/TECHNICAL_DEBT.md#prototype-mig-mvp-003).

### Texte, notes et verrouillage du formulaire

Les coordonnées CSS du geste sont rapportées aux dimensions du viewport avant
`convertToPdfPoint`. Le DPR concerne le canvas. `mark.kind=text` peint du texte
vectoriel extractible dans le contenu de l’occurrence. `comment` crée une
annotation `/Text` et `replace` modifie un span source qualifié. Courier normal,
une ligne imprimable ASCII ou Latin-1 dans le sous-ensemble WinAnsi, non vide et
de 256 caractères au plus. Pour n caractères et
une taille s en points (Core 4–96, inspecteur 6–96), largeur minimale 2 + 0,6 × s × n,
hauteur minimale 1,25 × s, ligne de base à s du haut et retrait gauche de 1 pt.
L’aperçu SVG et la validation utilisent les dimensions PDF avant rotation et la
précision f32 du Core. La copie réouverte conserve l’apparence de texte. La
duplication reprend les éditions associées à la page dans le même instant
d’historique. Chaque édition ultérieure vise l’ID stable de son occurrence.
Seules les notes simples admissibles alimentent l’inspecteur de commentaires natifs.

`native_info.formLocked` vaut null si le verrouillage est indisponible, false si
possible et true si tous les champs portent déjà ReadOnly. L’état temporaire du
cadenas reste propre à l’onglet. La commande persistante ajoute une mutation
documentaire à l’historique. Elle transmet `plan.formLocks` avec une seule entrée
`{sourceDocumentId, locked: true}`, identique de l’aperçu à la publication. Le shell
refuse les doublons, les autres sources, false et une mutation sans préparation.

Après remplissage, le Core écrit `Ff | 1` sur les champs terminaux qualifiés
(y compris le parent radio), puis vérifie leurs identifiants et flags à la relecture.
Le graphe passif complet est requis, avec 1 à 256 champs, types et bits admis,
sans redéfinition de Ff ou V dans les widgets enfants. Une zone multiligne passive
peut être verrouillée sans devenir éditable. Le retrait d’une demande en cours
ne supprime jamais les flags initiaux. ReadOnly concerne le remplissage ordinaire.
Il ne chiffre pas le document et ne protège pas sa structure contre un éditeur PDF.

### Autorisations du workspace commun

`native_info` décrit les pages source avant rotation. Les widgets radio possèdent une
liste `widgets` de rectangles dans l’ordre des options. Les notes admissibles exposent
`id`, `rect`, `content`, `author`. Une note réouverte ne permet que le changement du
message. Le shell vérifie les contrôles annoncés pour l’occurrence et le Core contrôle
l’objet sur la page. Les champs au-delà du budget restent affichés par PDF.js.

`Organize` impose le graphe strict pour supprimer ou dupliquer. `Preserve` conserve
toutes les pages une fois, avec déplacement seulement si `canReorder`. Sans permutation,
la hiérarchie des pages reste intacte. `Protected` et `ReadOnly` interdisent toute
mutation, y compris via un IPC construit à la main. Une table xref réparée peut être
consultée après validation de l’arbre, des flux et des boîtes, sans droit d’écriture.

Dans le profil expérimental, React conserve le brouillon et l’historique. Le cycle
`preview → accept → compose` intervient à chaque export. Une seule préparation reste
en attente dans la session. Le dialogue consomme la copie acceptée même en cas
d’annulation. Toute nouvelle tentative prépare une nouvelle révision. La confirmation
de longueur, SHA-256 et révision ne marque propre que le document et l’état exportés.
Le profil natif interdit les appels à `backendFetch` et ne démarre aucun moteur HTTP.

## Contrat effectivement utilisé par MIG-MVP-003 au 21 décembre 2026

Le contrat antérieur est décrit dans le [rapport initial](tickets/MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md#exécution-du-21-décembre-2026).
Il limitait la session à six sources et 50 Mio cumulés, avec 25 Mio, 500 pages et
10 000 entrées xref par fichier. Il ne transmettait ni `canReorder` ni les notes
réouvertes. Le profil de la présente session est décrit en tête de ce document.

## Étude initiale du 15 décembre

**PROPOSED, revue de sources uniquement.** Aucun crate ajouté ni bibliothèque compilée. `command -v cargo rustc clang` ne trouve pas ces exécutables ici. La lecture des sources tranche plusieurs questions de couverture, pas les performances ni la sûreté effective. Avant tout choix, MIG-001, MIG-006 à MIG-008, MIG-017, MIG-018 et MIG-020 conditionnent le choix avant MIG-010. Les [mesures](BENCHMARKS.md) portent sur l’existant.

## Échantillon verrouillable et provenance

Choix d’étude `mupdf = "=0.8.0"` et résolution exacte `mupdf-sys 0.8.0` à vérifier dans le futur Cargo.lock, sans se fier à latest. La dépendance du wrapper accepte une plage compatible. Archives officielles téléchargées dans le cache ignoré, hashes calculés par sha256sum. Les deux .cargo_vcs_info.json indiquent deaacc87c4cea6a2146e90e00e0d5658c911277b. Le fichier livré `mupdf/include/mupdf/fitz/version.h` indique FZ_VERSION **1.27.2**, différent du couple historique 1.26.3. Recontrôler le moteur lié, correctifs de sécurité et versions au départ du ticket.

| Source primaire | SHA-256 de l’archive |
|---|---|
| [mupdf 0.8.0](https://static.crates.io/crates/mupdf/mupdf-0.8.0.crate) | `185fb74927a40c569b7152c01c73f4c0206059b8b3d37c7eb007cc3f63453b64` |
| [mupdf-sys 0.8.0](https://static.crates.io/crates/mupdf-sys/mupdf-sys-0.8.0.crate) | `1c20755e9694e43da4ce8ee2e0211d63883cccd68d314ea4d518c031efee7d8e` |

Pour reproduire, télécharger les deux URL avec curl -fL dans un répertoire neuf et comparer les empreintes avant extraction par tar. Références de lignes propres aux archives. Voir [code Rust figé](https://github.com/messense/mupdf-rs/tree/deaacc87c4cea6a2146e90e00e0d5658c911277b/src), [code de liaison](https://github.com/messense/mupdf-rs/tree/deaacc87c4cea6a2146e90e00e0d5658c911277b/mupdf-sys), [en-têtes C 1.27.2](https://github.com/ArtifexSoftware/mupdf/tree/1.27.2/include/mupdf) et [API 0.8.0](https://docs.rs/mupdf/0.8.0/mupdf/). En cas de divergence, comparer les archives effectivement liées.

## Matrice des primitives

D = symbole direct constaté, R = composition métier Rust, C = écart de binding à envelopper ou éviter, A = alternative, ? = preuve manquante. Les lettres ne certifient pas les effets secondaires. Chemins Rust relatifs à src, C à mupdf/include/mupdf. Effort relatif par famille, détaillé dans le [registre](TICKET_REGISTRY.md).

| Primitive actuelle | Preuve et classification | Effort, obstacle et ticket |
|---|---|---|
| fitz.open, PdfReader, pages, besoins de mot de passe, metadata, signets | D PdfDocument::from_bytes, Document::{needs_password,page_count,metadata,outlines,load_page}, pdf/document.rs:585 et document.rs | M, réparation silencieuse et distinction des lecteurs à qualifier, MIG-101 |
| authenticate et permissions | C Document::authenticate renvoie Result<bool, Error>, wrapper/document.c réduit en bool. pdf/document.h pdf_authenticate_password retourne un int dont le masque 4 indique le propriétaire. PdfDocument::permissions utilise unwrap_or_else(Permission::all) en cas de bits inconnus | L, ne jamais déduire le niveau de droit d’un succès booléen. Shim contrôlé ou refus, MIG-008, MIG-101 |
| clone_document_from_reader, add_page, rotate, insert_pdf, select | D/R PdfDocument::{insert_pdf,select_pages,duplicate_page,move_page,delete_pages,new_page_at}, PdfPage::set_rotation. pdf/document.rs:448 refuse la copie sélective. La greffe sous-jacente omet /Annots et /Group même avec les options par défaut | L, catalogue et références partagées à contrôler séparément, MIG-103 |
| trailer, xref_object, xref_stream, update_object, update_stream, dictionnaires hérités | D/R pdf/document.rs catalog, trailer, xref_len, xref_object, xref_stream, add_stream. pdf/object.rs get_dict_inheritable, dict_put, write_object, write_raw_stream_buffer | L, ne pas recycler un objet après mutation ni déduire l’absence de résidu d’une simple extraction, MIG-108, MIG-405 |
| URI, /GoTo, signets et destinations | R pdf/page.rs resolved_links, link_annotations, add_links, PdfObject et PdfDocument::set_outlines | L, reconstituer la logique pypdf de destination, aucune promesse de reconstruction générale, MIG-104 |
| Rect, Matrix, page.transformation_matrix, crop, rotate | D/R PdfPage::{ctm,media_box,crop_box,rotation,set_rotation}, Matrix et Quad | M, sens de la matrice, CropBox non nulle et UserUnit à prouver, MIG-102 |
| get_text dict/rawdict, traces, search_for, lignes OCR, empreinte | R Page::{to_text_page,search,words,drawings}, TextPage::{raw_structured,blocks,words}, caractères avec quad/origin/font/argb. Pas d’équivalence garantie de get_texttrace ou du tri | L, segmentation, ligatures, espaces et preuve NFC, MIG-401 à MIG-404 |
| Font, has_glyph, insert_font, insert_text, insert_textbox | D Font::{from_bytes,encode_character,advance_glyph_with_wmode}, PdfPage::insert_font. R encodage, alignement, métriques, wrapping et émission par insert_contents(&mut doc, bytes, overlay) dans pdf/page.rs:992 | L, recoder la composition, contrôler ToUnicode et fonts substituées, MIG-203, MIG-404 |
| Shape, trait, alpha, tampon et filigrane | R PdfPage::{wrap_contents,insert_contents,register_ext_gstate}, Path et primitives PDF. add_stamp_annotation existe mais sémantique différente d’un contenu page | L, protéger q/Q, ressources, ordre et métriques, MIG-202, MIG-204, MIG-205 |
| insert_image, rectangles d’utilisation, transcodage et crop | D/R PdfPage::{images,insert_image,replace_image}, Pixmap, PdfObject. C pixmap.rs:12 ImageFormat propose PNG/PNM/PAM/PSD/PS sans JPEG. fitz/write-pixmap.h fz_write_pixmap_as_jpeg accepte qualité | L, shim ou codec natif audité. Masques, ICC, grand usage partagé et réécriture brute à prouver, MIG-008, MIG-105, MIG-108, MIG-201, MIG-504 |
| annots, Text/Highlight, popup, flags et metadata | D/R PdfPage::{annotations,create_annotation,add_text_annotation,add_highlight_annotation}, PdfAnnotation::{set_flags,set_quad_points,set_contents,update} | M/L, préserver couche existante, date et commentaire caché, MIG-301 |
| widgets, update_page_form_field_values, radio, lock, XFA | D/R PdfPage::widgets, PdfWidget::{name,value,field_flags,is_signed,set_value}, pdf/widget.rs:215 prend document, valeur et ignore_trigger_events. PdfDocument::{has_acro_form,has_xfa_form,bake} | L, /AP /V /AS /Kids et hiérarchie à coder et vérifier, MIG-302 à MIG-304 |
| add_redact_annot et apply_redactions pour span | D/R PdfPage::{add_redact_annotation,apply_redactions_with_options}, PdfRedactOptions et méthodes image/trait/texte, pdf/page.rs:531 | L, différencier édition de texte et expurgation, MIG-404 |
| export_flattened_redaction et ContentStream pypdf | R/? Page::to_pixmap, Pixmap::{samples_mut,set_rect}, nouvelle page et image. Aucun appel de biffage seul ne prouve la liste fermée des objets ni le rejet des calques ambigus | L, parseur de contrôle indépendant, rebâtir et vérifier les pixels, MIG-405, MIG-406 |
| tobytes, save, bake, AES-256 et permissions | D PdfDocument::bake(annots,widgets), write_to_with_options, PdfWriteOptions::{set_incremental,set_garbage_level,set_encryption,set_permissions,set_user_password,set_owner_password}, Encryption::Aes256. C do_use_objstms dans pdf/document.h sans setter public relevé | L, setters avec assert de taille et C string, écriture tamponnée puis io::copy (pdf/document.rs:861). Preuve sur taille, /Prev et flux avant décision d’extension, MIG-008, MIG-106 |
| pdfocr_tobytes, Tesseract TSV, rotation et deskew | D/R DocumentWriter::with_ocr sous tesseract, begin_page/end_page, Page::run. C fitz headers fz_new_ocr_device, A API Tesseract/Leptonica pour positionnement et deskew | L, emplacement tessdata, erreurs à la fermeture, précision et mémoire inconnus, MIG-017, MIG-501 |
| TXT, HTML, PNG/JPEG, ZIP | R TextPage::{to_text,to_html,raw_structured}, Pixmap::write_to. Le HTML applicatif demande extraction d’images et échappement distincts. A codeur ZIP et JPEG à choisir | M/L, témoins d’ordre et autonomie, MIG-502 à MIG-504 |
| DOCX OOXML, détection de tableaux, sections et couvertures | ? DocumentWriter::new(path, format, options) et C fz_new_docx_writer dans fitz/writer.h, feature docx-output. Aucun équivalent métier prouvé de find_tables, python-docx ou de la pagination | L par mode, comparer Extract à assemblage OOXML déterministe, MIG-018, MIG-505, MIG-506 |
| multiprocessing, fichiers, surveillance et délais | R std::process, E/S bornées, adaptateur shell. D Page::run_with_cookie pour certains rendus seulement | L, annulation dure par processus en dernier recours, MIG-007, MIG-012, MIG-603 |

## Conditions de sûreté et de construction

Le code observé dans context.rs crée une base sous Mutex, un clone fz_clone_context par thread et des Drop. wrapper/context.c fournit les verrous et fitz/context.h définit setjmp et les macros. Échec de clonage susceptible de panic. Un document, sa page et ses objets dérivés restent sur un thread du worker. Durée de vie des octets garantie, handles enfants détruits avant document, contexte en dernier. Ne pas partager le document entre threads, y compris via un verrou ajouté ad hoc. Tester répétition, pression mémoire, panne d’allocation et annulation. Aucun Send/Sync manuel sans démonstration. Un éventuel pool traite des documents indépendants.

Le C personnalisé doit capturer fz_try/fz_always/fz_catch **entièrement en C**, protéger les variables modifiées par fz_var si nécessaire, libérer sans lancer dans always, retourner un code et des tailles vérifiées. Pas de longjmp traversant Rust, de callback pouvant paniquer ou d’ownership partagé implicite. Scope unsafe réduit à l’adaptateur, invariant écrit pour chaque pointeur, allocateur et keep/drop. wrapper/internal.h utilise TRY_CATCH, sans garantie pour toute la surface. Exemple à auditer avant activation, document_writer.rs:70 appelle fz_close_document_writer directement dans Drop. Tester la fermeture sur volume plein et exiger une finalisation explicite reportant l’erreur, via shim ou correctif revu si nécessaire. Sanitizers C sur runner compatible, tests de fautes et crash isolé. Le worker limite les conséquences, il ne justifie aucune FFI non contrôlée.

`mupdf-sys/build.rs` utilise bindgen, sélectionne Msbuild sur MSVC et Make ailleurs. Certaines options make_bool ne passent que par Make. Vérifier archives, symboles et modules réellement liés sur les trois toolchains, libclang, SDK et compilateur C/C++ inclus. Préférer linkage statique versionné dans le worker pour éviter résolution ABI machine. ABI dynamique uniquement avec version exacte, recherche bornée et vérification au chargement. Évaluer sans default-features, réactiver explicitement les fontes requises, tester tesseract et docx-output séparément. Ne pas activer JS sans exigence validée. Qualifier les polices Base14 avant de désactiver les fontes système. Pin du graphe, archives, flags, correctifs, build à froid hors réseau et comparaison des artefacts par triple.

Si le graphe d’objets bloque, [lopdf 0.38.0](https://docs.rs/lopdf/0.38.0/lopdf/struct.Document.html) expose get_object et permet une étude d’inspection indépendante. Aucun moteur de rendu de substitution démontré. [PDFium, interface d’édition](https://pdfium.googlesource.com/pdfium/+/refs/heads/main/public/fpdf_edit.h) est un candidat de contrôle ou de remplacement à évaluer en cas d’impasse de licence ou fidélité, avec deuxième build C++, nouvelle surface ABI et OCR/DOCX encore séparés. QPDF pour la structure et Poppler pour le rendu restent d’abord des oracles QA. Aucune alternative retenue sans nouvelle preuve, inventaire et accord.

## Points d’arrêt avant intégration

Détails de l’[inspection de sources](ARCH-002_INDEPENDENT_REVIEW.md), à revalider sur les archives effectivement utilisées.

- **MIG-006.** La chaîne insert_pdf ou duplicate_page → mupdf_pdf_graft_page → pdf_graft_mapped_page ne copie que neuf clés dans pdf-graft.c:235–246. Aucun transfert de l’arbre AcroForm démontré. Opposer au témoin simple les cas non vides GREF. Produire un inventaire de ce qui est copié, reconstruit ou refusé.
- **MIG-008.** as_raw, from_raw et accès au contexte sont internes. Comparer un patch minimal de la crate à une opération autonome C sur octets et résultats typés. Ni transmutation ni hypothèse sur le layout. Revoir avant et après les macros, en particulier pdf_count_pages dans wrapper/pdf_document.c:271–283, le chemin de contexte détruit dans wrapper/context.c:67–82 et la fermeture du writer dans Drop. Instrumenter l’échec de chaque étape. Un booléen ne prouve aucun droit, les masques utilisateur et propriétaire peuvent se combiner, et needs_password essaie le mot de passe vide.
- **MIG-020 et MIG-006.** Épingler le même socle par triple. Vérifier les hashes de font.c et store.c après transformation, bloquer tout patch manquant même réduit à un avertissement. Comparer Make et projet MSBuild, CRT, objets réellement présents, imports et modules chargés, JS, Tesseract et Extract inclus. Séparer génération de ressources au build et appels à l’installation ou à l’usage. Réconcilier toute différence avant le Core.
- **MIG-017 et MIG-018.** Tester les writers dans leurs propres bancs sans échanger de handles. Au rapprochement avant MIG-010, appliquer l’audit de sûreté commun aux appels réels, y compris les erreurs de fermeture. L’absence de résultat vérifiable interdit la promotion.
