# Profil local MuPDF · MIG-MVP-002

Le mandat MIG-MVP-002 autorise l’étude et l’incorporation dans un prototype local
sous réserve des droits par composant. Le dépôt et le prototype utilisent la voie AGPL
v3. Le §2 de l’AGPL couvre la fabrication, l’exécution et la propagation sans
transmission tant que la licence est respectée. Les permissions locales ci-dessous
s’appuient sur les textes livrés ou rattachés aux sources exactes. La qualification
des sources correspondantes, notices, redistribuables et obligations de transmission
reste dans MIG-001 et MIG-704. Aucun binaire de ce prototype n’est destiné à la
distribution. [Licence d’Artifex pour MuPDF 1.27.2](https://github.com/ArtifexSoftware/mupdf/blob/1.27.2/COPYING) · [Dossier MIG-001](../MIG-001/README.md)

| Pièce | Version, provenance et texte |
|---|---|
| Wrapper Rust | `mupdf 0.8.0`, SHA-256 `185fb74927a40c569b7152c01c73f4c0206059b8b3d37c7eb007cc3f63453b64`. Le `LICENSE` livré correspond à l’AGPL v3 du commit `deaacc87c4cea6a2146e90e00e0d5658c911277b`, déclaré dans `.cargo_vcs_info.json`. [Texte amont](https://github.com/messense/mupdf-rs/blob/deaacc87c4cea6a2146e90e00e0d5658c911277b/LICENSE) |
| Bindings et shims C | `mupdf-sys 0.8.0`, SHA-256 `1c20755e9694e43da4ce8ee2e0211d63883cccd68d314ea4d518c031efee7d8e`. Même dépôt et commit, chemin `mupdf-sys`, licence AGPL déclarée par le sous-projet. L’archive omet le texte à sa racine. Le texte racine du commit s’applique au projet Rust et sa copie correspond octet pour octet à celle du wrapper. [Répertoire et sources exactes](https://github.com/messense/mupdf-rs/tree/deaacc87c4cea6a2146e90e00e0d5658c911277b/mupdf-sys) |
| Bibliothèque C | MuPDF `1.27.2`, commit `73d3100d46d8a9ad634f6ef035bbe78f0f947886` selon le gitlink du wrapper, version confirmée dans `include/mupdf/fitz/version.h`. Le copyright Artifex et les en-têtes octroient l’AGPL v3 ou ultérieure. Le `mupdf/COPYING` de l’archive et le texte du wrapper ont pour SHA-256 `57c8ff33c9c0cfc3ef00e650a1cc910d7ee479a8bc509f6c9209a7c2a11399d6`. Les patchs exécutés par le build amont concernent les fallbacks de fontes, le cache et, sous MSVC, NAN et les entrées de ressources. [Gitlink et version](https://github.com/messense/mupdf-rs/tree/deaacc87c4cea6a2146e90e00e0d5658c911277b/mupdf-sys) |
| FreeType | 2.13.3, `LICENSE.TXT` de l’archive et `docs/FTL.TXT` vérifié par le SHA de MIG-001. Voie FreeType Project License pour les modules utilisés. Crédit FreeType Project. [FTL exact](https://raw.githubusercontent.com/ArtifexSoftware/thirdparty-freetype2/42608f77f20749dd6ddc9e0536788eaad70ea4b5/docs/FTL.TXT) |
| IJG libjpeg | 9f, `jversion.h` et `README` IJG exact vérifié par le SHA de MIG-001. Le travail de l’Independent JPEG Group fait partie du logiciel. [Notice IJG exacte](https://raw.githubusercontent.com/ArtifexSoftware/thirdparty-libjpeg/7fe42a89507fac623fadf0c68fd1b10ebef66a23/README) |
| jbig2dec, OpenJPEG, zlib, Little CMS MT | 0.20 AGPL v3 ou ultérieure selon `LICENSE` et `COPYING`, 2.5.3 BSD-2 selon `LICENSE`, 1.3.1 licence zlib selon `LICENSE`, LCMS2MT 2160-2000 MIT selon `LICENSE` Marti Maria Saguer. Textes et fichiers sous `mupdf/thirdparty` dans l’archive épinglée. Les modules LCMS2MT figurent dans l’archive C du build GNU, avec le traitement ICC et ses profils embarqués désactivés. [Versions et exceptions à rapprocher pour la distribution](../MIG-001/thirdparty.tsv) |

Le [rétroportage MSVC du 20 décembre](../../../apps/desktop/src-tauri/vendor/README.md)
remplace le wrapper crates.io par une copie locale 0.8.0 via `[patch.crates-io]`.
Le bloc `max_align_t` vient du [commit b6220a0](https://github.com/messense/mupdf-rs/commit/b6220a0ec675f92068ca073fea4dab649151b39a).
Le type local est compilé uniquement pour MSVC. Les autres cibles utilisent
les définitions de bindgen. Le moteur C et son crate sys restent inchangés.

Le build Rust verrouille le wrapper et sys, avec les fonctions optionnelles désactivées.
Sur GNU, Make reçoit notamment `USE_TESSERACT=no`, `extract=no`, `html=no`
et `FONT_BIN=`. Ce dernier paramètre retire les objets URW de l’archive, car le
Makefile de 1.27.2 les ajoute même avec `TOFU_BASE14=1`. Les deux macros
`FZ_ENABLE_HYPHEN=0` et `FZ_ENABLE_ICC=0` excluent césure et profils ICC intégrés.
Les ressources embarquées par le moteur de rendu PDF.js suivent les notices web existantes.

Sous MSVC, `mupdf-mvp.targets` retire les références MSBuild Tesseract/Leptonica,
Extract, barcode, HarfBuzz, ressources et PKCS#7 externe. Le profil retire aussi la
compilation de MuJS, Brotli et Gumbo dans `libthirdparty`. Les macros Tesseract et
Leptonica du projet amont sont explicitement annulées. `mupdf-sys` sélectionne
Release côté C, y compris pour le binaire Rust debug. Le résultat MSVC reste à examiner
sur le poste Windows avec les termes de ses SDK, CRT et WebView2 installés.
La compilation utilise Rust, un compilateur C/C++ et libclang, et Make/binutils ou
les outils Visual C++. Le runtime utilise le shell et la WebView de l’OS. QPDF, pypdf,
Python et l’affichage virtuel sont des outils de recette.

`native.mjs` contrôle les deux versions et le SHA-256 de mupdf-sys dans Cargo.lock.
Cargo omet la somme des dépendances locales. Le contrôle vérifie donc le chemin du
manifeste effectivement compilé et le SHA-256 de l’arborescence locale du wrapper,
`76d1edfe47775546139b0d4589073a7ab45251120d424817d12b3cfdd4d99d51`.
Les adaptations PAGES-001 du wrapper sont décrites dans le [README vendor](../../../apps/desktop/src-tauri/vendor/README.md).
Pour chaque chemin relatif trié avec séparateurs `/`, il concatène le chemin,
un octet nul, les octets du fichier et un octet nul. Git maintient les fins de ligne LF.
Le contrôle inspecte ensuite les archives produites par le build invoqué. Il exige le symbole du writer PDF et rejette
les symboles ou objets des composants et ressources exclus reconnus. Une archive
manquante, un outil d’inspection absent ou une dérive détectée bloque la mise en
répertoire et le lancement. Ce contrôle ciblé est distinct du contrôle complet de
redistribution MIG-001. Les symboles de stub MuPDF peuvent subsister, les commandes
OCR, DOCX et validation PKCS#7 ne sont pas exposées. Les preuves binaires, les
témoins négatifs et la matrice par plateforme figurent dans le [journal du ticket](../../../docs/migration-native/tickets/MIG-MVP-002_MUPDF_NATIVE_BACKEND.md).

## Rapprochement Rust sous GNU

L’[inventaire GNU](rust-gnu.tsv) décrit les 33 archives d’origine du graphe de `pdf-core`.
Depuis le rétroportage, la ligne mupdf identifie l’archive source avant modification.
Les 32 autres archives restent verrouillées par Cargo. Depuis `apps/desktop/src-tauri`, comparer les couples nom/version de
`cargo tree --locked -p pdf-core --prefix none` avec ceux de la même commande suivie de
`--edges normal`. La colonne `build` indique les dépendances absentes du second ensemble.
Les macros procédurales du graphe normal s’exécutent à la compilation. Lors de l’inventaire initial, chaque SHA-256
a été recalculé sur le fichier `.crate` du cache Cargo et comparé à Cargo.lock.
`same` indique la présence de l’empreinte dans le fichier inputs.tsv de MIG-001.
`current-lock` identifie les versions distinctes du lock applicatif.

Les textes de licence se trouvent à la racine des archives, avec l’exception documentée
pour mupdf-sys. Les outils de génération incluent bindgen sous BSD-3, clang-sys sous
Apache 2.0 et libloading sous ISC. Les autres dépendances hors MuPDF proposent la voie
MIT, avec Unicode v3 en complément pour unicode-ident. Conserver les crédits, permissions,
clauses et exclusions de garantie applicables. L’inventaire du Core exclut les autres
branches du shell Tauri, le SDK et les outils externes. Il ne certifie pas la composition
d’un installeur. Les archives MSVC et leur liaison restent à contrôler sur Windows.

Les deux notices récupérées aux révisions ci-dessus ont donné les SHA-256
`08c135755dd589039470f1fdbb400daaabaaa50d0b366d19cebff4d22986baa1` (FTL)
et `7c25493a9f64fed34d01445467341bda77bc1cdbeccbe33558659ef173fb9ff2` (IJG).
