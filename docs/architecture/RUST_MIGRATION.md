# Migration progressive vers Rust — PDF-EDITOR-ARCH-005

Audit du 4 décembre 2026 à partir de `0c9deb6`, branche
`agent/20261204T163114268136Z`, arbre Git initial propre. La coquille native
se trouve dans `apps/desktop/src-tauri`. Web et Desktop utilisent le même
frontend `apps/web`. Le moteur FastAPI local, avec PyMuPDF et l’OCR local,
porte les opérations sur les documents et la vérification des exports.

## Inventaire

Les chemins TypeScript ci-dessous sont relatifs à `apps/web/src`. Les
scénarios Playwright sont dans `apps/web/e2e/specs`.

| Module existant | Responsabilité | Consommateurs web/desktop | Décision | Gain attendu | Risque | Tests existants |
| --- | --- | --- | --- | --- | --- | --- |
| `desktop/files.ts`, ouverture | Matérialiser le fichier natif et classifier son type MIME | Desktop, dialogue et file de démarrage | Priorité, pilote Rust natif | Supprimer le tableau JSON par octet et déplacer la classification à la source | Moyen, contrat des deux commandes et transport WebKitGTK/WebView2 | `files.test.ts`, `ExportPresentationApp.test.tsx`, recettes Desktop et associations de fichiers |
| `pdf/search.ts`, `searchGeometry.ts`, `editing/redactionIndex.ts` | Normaliser la recherche, retrouver les offsets et préparer les zones | Web et Desktop | Étudier Rust+WASM sur le noyau pur de Ctrl+F | Volume important sur les PDF longs et les pages riches en texte, à profiler | Élevé, locale, Unicode, UTF-16 de PDF.js, progression, annulation et preuves du biffage | `search.test.ts`, `searchGeometry.test.ts`, `redactionSearch.test.ts`, `pdf-search.spec.ts`, tests Python de biffage |
| `images/imagePolicy.ts`, `jpegOrientation.ts`, parsing dans `imageDocument.ts` | Lire les en-têtes et appliquer les limites avant décodage | Web et Desktop, ouverture et insertion d’images | Étudier Rust+WASM pour le parsing borné | Vérification des bornes et corpus commun de fichiers mal formés, coût de copie à mesurer | Moyen, formats anciens, EXIF, animation et budgets mémoire | `imagePolicy.test.ts`, `jpegOrientation.test.ts`, `imageDocument.test.ts`, specs image et stress |
| `editing/freehandGeometry.ts`, `objectGeometry.ts`, `coordinates.ts`, `images/crop.ts`, `pdf/selectionGeometry.ts`, `textMarkupHitTest.ts` | Géométrie, hit-tests et conversions liées au viewport | Web et Desktop | Étudier en lots, Rust+WASM pour les calculs purs groupés | Potentiel sur tracés longs, appels unitaires par mouvement probablement trop petits | Moyen à élevé, précision, origine, rotations, interactions | Tests Vitest de géométrie et specs freehand, zoom, rotation et texte |
| `editing/watermarkTiling.ts`, `stampLayout.ts`, `watermarks.ts`, `stamps.ts` | Aperçu et placement des filigranes/tampons | Web et Desktop, export Python | Conserver TS, étudier si une dérive ou un coût est mesuré | Cohérence interlangages, déjà couverte par des cas communs pour le pavage | Moyen, rendement limité si le moteur d’export n’utilise pas le même contrat | `watermarkTiling.test.ts`, `stampLayout.test.ts`, `sidebar-tiling.spec.ts`, tests d’export Python |
| `organize/pagePlan.ts`, `editing/state.ts`, `layers.ts`, `comments.ts`, `toolTransition.ts` | Plan, mutations, historique et état d’édition | Web et Desktop | Conserver TS, réévaluer les transformations groupées sur mesure | Le coût documenté est surtout le rendu et la persistance, bénéfice à démontrer | Élevé, undo/redo, dirty state et anciens objets | `pagePlan.test.ts`, `state.test.ts`, `layerOrder.test.ts`, specs organisation, édition et composition |
| `storage/viewerStorage.ts`, `fonts/*`, `pdf/documentLoading.ts`, `documentLifecycle.ts` | IndexedDB, localStorage, Blob, fontes et cycle PDF.js | Web et Desktop | Conserver TS | APIs du navigateur et migrations de données déjà en place | Élevé, restauration et stockage ancien | `viewerStorage.test.ts`, `fontRegistry.test.ts`, specs persistance, restauration et mise à niveau |
| `saving/*`, `api/*`, `conversion/*`, `ocr/*`, `pdf/passwords.ts`, `desktop/startupDiagnostics.ts`, écriture dans `desktop/files.ts` | Orchestrer Fetch, export, annulation, impressions, noms et écriture | Web et Desktop, adaptateurs selon le runtime | Conserver TS, validation/finalisation par Rust ou Python selon la frontière existante | Aucune charge de calcul significative isolée pour ce ticket | Élevé pour l’export sécurisé, états d’erreur et compatibilité des noms | Tests payload/API et specs export, protection, OCR, conversion et impression |
| `App.tsx`, `components/*`, `hooks/*`, `viewer/*`, `commands/*`, intégrations PDF.js dans `pdf/*`, décodage Canvas dans `images/*` | JSX, DOM, événements, rendu, navigation, gestion de l’asynchrone | Web et Desktop | Conserver TS | Réutilisation des API UI et navigateur existantes | Élevé, montage React, rendu WebKitGTK et coordonnées DOM | Vitest App/composants et Playwright Chromium/Firefox |
| `apps/web/e2e`, Vite, scripts Node et scripts de qualification | Tests, génération d’assets et builds | Outillage | Conserver les langages actuels | Réutilisation du runner et des scripts | Faible, rendement limité | CI web et Desktop, génération des fixtures |
| FastAPI, PyMuPDF, workers OCR et d’export sécurisé | OCR, vérification géométrique du biffage, aplatissement vérifié et PDF final | Backend des deux frontends | Hors périmètre | Contrats et contrôles Python existants | Critique pour la confidentialité | Tests pytest, surtout `test_secure_redaction.py`, `test_tagged_redaction_copy.py`, `test_editor_export_profiles.py` |

Le gros volume du pilote vient du fichier lui-même. La réponse binaire
`tauri::ipc::Response` est fournie par Tauri v2. Le navigateur conserve son
`File` issu du sélecteur HTML et n’a pas besoin d’un artefact WASM.
[Documentation Tauri sur les réponses binaires](https://v2.tauri.app/develop/calling-rust/#returning-array-buffers)

## Pilote intégré

Les commandes Tauri `open_pdf` et `get_startup_pdfs` produisent le même
format. Le module `native_open_payload.rs` détermine le MIME d’après le nom
natif et assemble la réponse. `desktop/files.ts` vérifie les bornes, puis
remet les objets `File` à l’application par l’interface existante. Chaque
chemin sélectionné ou transmis par le système reste dans le processus natif.
L’identifiant opaque garde les mêmes règles de réutilisation et de sauvegarde
que précédemment.

| Partie de la réponse | Contrat interne |
| --- | --- |
| Début | Octets des fichiers concaténés dans l’ordre d’ouverture |
| Métadonnées | JSON UTF-8 `{ files: [{ documentId, fileName, mimeType, byteLength }], errors: string[] }` |
| Fin | Taille du JSON sur quatre octets non signés en little-endian |
| Cas vides | Le dialogue annulé et la file vide produisent `files: []` et `errors: []` |
| Erreurs | Une erreur du dialogue rejette la commande. La file rapporte les erreurs par chemin dans `errors` et conserve les ouvertures valides. Une trame incohérente est rejetée côté TypeScript. |
| Transport | Tauri retourne un `ArrayBuffer` sur le chemin binaire. L’adaptateur accepte aussi le tableau d’octets du transport de repli Tauri. |

Un seul fichier reste dans le tampon issu de la lecture, avec de la place
réservée pour le pied de trame. Un lot concatène ses fichiers et peut
occasionner une réallocation côté Rust. Le navigateur crée ensuite un
`File` à partir d’une vue d’octets. La lecture native et le transport restent
groupés par commande. Le pilote conserve le budget image, la vérification
des chemins et l’absence de progression spécifique à cette lecture locale.
Un traitement en flux serait une évolution distincte.

L’export normal ou sécurisé, les octets sauvegardés, la progression de l’OCR,
la recherche, les coordonnées et le schéma IndexedDB gardent leurs contrats
existants. La vérification des copies biffées et l’aplatissement restent sous
la responsabilité du backend Python. La restauration Web d’une base IndexedDB
v1 est couverte par le scénario Playwright existant.

## Mesures avant/après

Même conteneur Debian 12, Intel Core i7-1255U, Linux x86-64, Node 22.22.0.
Pour les mesures du pont, le script charge la fonction TypeScript réellement
livrée pour chaque version. Il simule la livraison Tauri par
`JSON.parse` ou par copie d’un `ArrayBuffer`, puis mesure jusqu’à la création
du `File`. Dix répétitions après deux passages de chauffe par document,
comparaison systématique du nom et du SHA-256. Le delta mémoire est la somme
de `heapUsed` et `arrayBuffers` juste après l’appel, comparée au point de
départ après GC. Le pic RSS, la lecture disque, la sérialisation Rust, le
transfert réel WebView et le rendu PDF.js sont hors de cette mesure. Les
temps sur petits fichiers sont sensibles à la charge de la machine.

| Fixture | Octets source | Octets réponse JSON → binaire | Temps médian, ms | Delta mémoire médian, Mio |
| --- | ---: | ---: | ---: | ---: |
| `pdf-small-1-page.pdf` | 491 | 1 678 → 625 | 0,357 → 0,224 | 0,017 → 0,009 |
| `conversion-scan.pdf` | 28 104 | 88 739 → 28 239 | 1,701 → 0,334 | 0,486 → 0,059 |
| `pdf-multipage-250.pdf` | 46 399 | 150 858 → 46 536 | 1,090 → 0,327 | 0,800 → 0,094 |
| `redaction-stamps.pdf` | 1 209 | 4 141 → 1 344 | 0,187 → 0,297 | 0,025 → 0,008 |
| `ocr-oriented-multipage.pdf` | 143 423 | 495 948 → 143 566 | 13,833 → 0,221 | 2,466 → 0,279 |
| `pdf-text-position.pdf` | 489 | 1 678 → 624 | 0,148 → 0,148 | 0,012 → 0,007 |
| `pdf-landscape-portrait.pdf` | 1 043 | 3 499 → 1 184 | 0,133 → 0,168 | 0,022 → 0,008 |
| `pdf-annotated-redacted-rotated.pdf` | 1 374 | 4 608 → 1 523 | 0,418 → 0,377 | 0,032 → 0,010 |
| `pdf-250-stress.pdf` | 25 209 914 | 89 994 900 → 25 210 051 | 1 591,949 → 41,093 | 432,760 → 48,090 |

Le dernier fichier reprend la fixture de 250 pages et ajoute huit images
RGB déterministes au moyen de PyMuPDF. Le cas composite applique un biffage
de texte synthétique, une annotation et une rotation à une page. Les cas de petit PDF, scan, OCR,
formats de page mixtes, contenu textuel et biffage utilisent des fixtures
du dépôt. `data/input/jbl.pdf` était absent.

| Mesure hors du pont | Avant | Après |
| --- | ---: | ---: |
| Build Web `du -sb apps/web/dist` | 14 152 599 octets | 14 153 238 octets |
| JavaScript principal non compressé | 1 128 357 octets | 1 128 996 octets |
| JavaScript principal gzip (Vite) | 346,00 ko | 346,24 ko |
| Exécutable Linux de développement, sans symboles de debug | 37 320 112 octets | 37 321 712 octets |
| Démarrage Web Chromium 151, médiane de 10 contextes neufs | 866 ms | 814 ms |
| Démarrage Web Firefox 153, médiane de 10 contextes neufs | 728 ms | 789 ms |
| Démarrage Linux Tauri, lot de deux PDF et premier rendu, un passage par version | 7,094 s | 7,210 s |
| Démarrage Linux Tauri, PDF synthétique lourd de 250 pages et premier rendu, un passage par version | 40,117 s | 21,705 s |

Le démarrage est mesuré depuis la navigation jusqu’à l’affichage du titre et
du bouton d’ouverture, sur les deux builds Vite de production servis à la
même URL de loopback, en alternant les versions. Les plages se chevauchent
largement sur Chromium (412–1 372 ms et 376–1 657 ms) et sur Firefox
(473–1 124 ms et 406–2 277 ms). Ces mesures ne permettent pas de conclure
à un effet du pilote sur le démarrage Web. La mesure Linux inclut le lancement
du processus Tauri, le moteur Python, l’ouverture du lot et un premier rendu
PDF.js. Un passage unique donne un ordre de grandeur.

### Reproduction

Depuis la racine, avec les dépendances npm et Python verrouillées du dépôt.

```bash
npm --prefix apps/web ci
uv sync --locked --project services/pdf-engine
mkdir -p data/output/arch-005/fixture
uv run --project services/pdf-engine python - <<'PY'
import random
import pymupdf

random_bytes = random.Random(5)
pdf = pymupdf.open("apps/web/e2e/fixtures/pdf-multipage-250.pdf")
for page in list(pdf)[:8]:
    pixels = random_bytes.randbytes(1024 * 1024 * 3)
    image = pymupdf.Pixmap(pymupdf.csRGB, 1024, 1024, pixels, False)
    page.insert_image(page.rect, pixmap=image)
pdf.save("data/output/arch-005/fixture/pdf-250-stress.pdf")

pdf = pymupdf.open("apps/web/e2e/fixtures/pdf-text-position.pdf")
page = pdf[0]
page.insert_text((60, 180), "SYNTHETIC TARGET 005")
page.add_redact_annot(page.search_for("SYNTHETIC TARGET 005")[0])
assert page.apply_redactions()
assert "SYNTHETIC TARGET 005" not in page.get_text()
page.add_text_annot((40, 60), "Annotation synthétique")
page.set_rotation(90)
pdf.save("data/output/arch-005/fixture/pdf-annotated-redacted-rotated.pdf", garbage=4, deflate=True)
PY
for mode in json binary; do
  node --expose-gc --experimental-strip-types scripts/measure-native-open.mjs "$mode" \
    apps/web/e2e/fixtures/{pdf-small-1-page,conversion-scan,pdf-multipage-250,redaction-stamps,ocr-oriented-multipage,pdf-text-position,pdf-landscape-portrait}.pdf \
    data/output/arch-005/fixture/{pdf-250-stress,pdf-annotated-redacted-rotated}.pdf
done
```

Compiler `apps/web` avec `npm run build` sur la référence et sur le pilote
pour les tailles. La comparaison des binaires Linux utilise
`CARGO_PROFILE_DEV_DEBUG=0 cargo build --locked` sur les deux versions.
Pour reproduire le démarrage de production, servir chaque
`dist` à tour de rôle avec Vite Preview et lancer
`application-startup.spec.ts` avec `QA_SKIP_WEBSERVERS=1`,
`QA_BASE_URL` vers Preview et le backend local déjà démarré. Le rapport QA
indique la mesure `frontend-startup`.

## Validation par environnement

| Environnement | Validation et risque restant |
| --- | --- |
| Web Chromium 151 | Ouverture sans Tauri, démarrage, PDF corrompu puis valide, ouverture Desktop simulée, limite de sauvegarde, restauration IndexedDB v1, export multi-document, copie biffée et tampons vérifiés par Playwright. |
| Web Firefox 153 | Ouverture Web et pont Desktop simulé, démarrage, restauration IndexedDB v1, limite de sauvegarde, exports, images et biffage vérifiés par Playwright. Le conteneur exigeait une configuration Firefox locale de QA pour éviter des échecs de processus liés à `chroot`. |
| Linux x86-64 | Rust 1.96, GTK 3.24 et WebKitGTK 2.50. Build de développement, formatage, Clippy strict et 12 tests Cargo réussis. Le binaire Tauri a démarré son moteur et ouvert dans la vraie WebView sous Weston headless un lot de deux PDF (nom Unicode, page annotée, tournée et biffée) et le PDF de 250 pages. Le dialogue natif est couvert par simulation Web. L’installateur Linux reste à qualifier. |
| Windows | Non exécuté. Le dialogue et le transport WebView2 doivent être qualifiés sur Windows avec des fichiers simples, des noms Unicode et une ouverture multiple. |
| FastAPI / PyMuPDF | 154 tests ciblés réussis, 3 ignorés. La passe complémentaire OCR et orientation compte 49 réussites et 21 cas ignorés faute de chaîne OCR complète. Les suites se recouvrent. |

Vitest passe avec 455 tests. Le lint, les vérifications TypeScript applicative
et E2E et le build Vite passent. Un premier passage Playwright plus large
(13 réussites sur 32) a rencontré des dépassements de délai, un problème de
sélecteur et des arrêts du processus Firefox. Les parcours ciblés ont été
rejoués avec succès. Le scénario de limite Save As confirme
désormais le formulaire et vérifie l’alerte dans le dialogue avant de le fermer.

```bash
(cd apps/desktop/src-tauri && cargo fmt --check && cargo test --locked && \
  cargo clippy --locked --all-targets -- -D warnings && cargo build --locked)
(cd apps/web && npm test -- --run --maxWorkers=2 && npm run lint && \
  npm run typecheck && npm run typecheck:e2e && npm run build)
(cd apps/web && npx playwright test pdf-opening.spec.ts application-startup.spec.ts \
  storage-upgrade.spec.ts mvp-boundaries.spec.ts export.spec.ts redaction-stamps.spec.ts \
  image-documents.spec.ts image-open-render.spec.ts --grep-invert @slow --workers=1 --timeout=180000)
(cd services/pdf-engine && uv run pytest -q tests/test_secure_redaction.py \
  tests/test_tagged_redaction_copy.py tests/test_editor_export_profiles.py \
  tests/test_export_organize.py tests/test_ocr.py)
```

Les mesures et journaux de la session se trouvent dans `data/output/arch-005/`.
Les rapports Playwright du premier passage sont dans `apps/web/test-results/`.
Le binaire Linux expérimental dans
`data/output/arch-005/desktop-linux-experimental/pdf-studio-local` est un
build de développement local. La recette headless utilise les
bibliothèques de l’espace de travail et un remappage PRoot des auxiliaires
WebKitGTK, avec un serveur loopback pour le frontend de production.

## Lots suivants, par ordre d’étude

1. Profiler la recherche Ctrl+F sur les documents longs. Isoler la
   correspondance et les offsets UTF-16 du flux PDF.js. Prototyper un noyau
   Rust+WASM si le coût de transfert et la parité Unicode sont satisfaisants.
   La préparation du biffage demande une qualification spécifique.
2. Mesurer le parsing d’en-têtes image sur des lots lourds. Tester les mêmes
   corpus valides et tronqués côté navigateur et moteur avant de décider si
   le contrôle des bornes mérite un module Rust+WASM.
3. Profiler les tracés libres et les hit-tests groupés. Garder les conversions
   de viewport proches de PDF.js tant que le coût de frontière dépasse le calcul.
4. Réexaminer la composition du plan de pages et le placement de filigranes
   seulement si un coût ou une divergence est observé sur les cas documentés.
