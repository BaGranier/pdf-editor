# MIG-001 · Provenance des candidats au 15 décembre 2026

**Intégration et redistribution suspendues sur les quatre cibles.** L’étude documentaire demandée porte sur des sources publiques et les fichiers suivis du projet. Aucun visa de compilation ou d’utilisation des composants dans un banc n’a été fourni. Aucun approbateur identifié. Les deux bancs restent fermés. Voir la [fiche et son journal](../../../docs/migration-native/tickets/00-foundation/MIG-001-provenance-et-compatibilite-des-composants.md).

## Lire les preuves

- [Inventaire](inventory.tsv) · 479 lignes, y compris les ressources individuelles, les outils et les inconnues. Chaque ligne distingue le droit d’étude en banc, l’intégration, la redistribution et l’approbateur. Les mentions de suspension expriment la règle conservatoire du ticket. Le symbole `?` appelle une preuve. Les titulaires se recherchent dans les avis de chaque fichier, y compris pour les lignes dont le manifeste nomme une licence.
- [Entrées vérifiées](inputs.tsv) · nom relatif au cache, SHA-256 et URL. Une notice préfixée par `@` provient de ce fichier, hors archive concernée. Les autres chemins sont relatifs à la source ou au composant. Les empreintes des arbres JSON GitHub portent sur la représentation canonique produite par `read_inputs`, limitée au SHA de révision et aux triplets triés type, chemin et identifiant Git. Pour les autres entrées, SHA-256 des octets bruts.
- [Arbres](trees.tsv) · révision et empreinte du sous-ensemble présent dans les deux crates. SHA-256 de la concaténation triée par chemin des lignes UTF-8 `sha256  chemin\n`, chemins relatifs à chaque arbre. Même règle pour les groupes de fichiers. Une empreinte de sous-ensemble exclut les autres fichiers amont. [Arêtes des deux locks](edges.tsv) · graphe résolu dans chaque archive, options, développement et plateformes confondus.
- [Tiers C](thirdparty.tsv), [points ouverts](unresolved.tsv), [transformations](patches.tsv) et [variantes par triple](variants.tsv) complètent l’inventaire. Les périmètres « toutes » s’appliquent aux cinq variantes sur les quatre triples. Les rôles Make décrivent les règles observées. Sur MSVC examiner toutes les références, même celles hors options.
- Le contrôle produit en plus `project-locks.tsv` dans la sortie ignorée. Ses 748 lignes détaillent les entrées npm, Cargo du shell et uv, avec intégrité npm, checksum Cargo ou SHA du sdist si disponible. Ces indices de sélection incluent des outils et des plateformes non livrés. Les 1 227 lignes cumulées comportent des recouvrements et ne comptent pas les composants du produit final.

## Reproduction depuis la racine

Bash, curl pour l’acquisition seule et Python 3.11+ avec sa bibliothèque standard. Dans une copie propre, préparer le cache dédié en suivant les URL figées. Aucune installation des crates. Après l’acquisition, les contrôles lisent uniquement des fichiers locaux. Ne jamais exécuter les scripts des archives pour cet audit.

```bash
set -eu
d=experiments/migration-native/MIG-001
c="$PWD/.cache/MIG-001"
mkdir -p "$c"
while IFS=$'\t' read -r name digest url; do
    [[ "$name" != */* ]]
    if [[ ! -e "$c/$name" ]]; then
        curl -qfsSL --proto '=https' --proto-redir '=https' --retry 2 --max-time 120 \
            "$url" -o "$c/$name.part"
        mv "$c/$name.part" "$c/$name"
    fi
done < "$d/inputs.tsv"
python -ISB "$d/audit.py"
bash "$d/replay.sh"
python -ISB "$d/audit.py" --gate
```

Le dernier appel doit ici retourner **2**. Le mode normal retourne 0 pour une reproduction identique, 1 si une entrée manque ou si une référence diverge. Le mode `--gate` compte les décisions manquantes et l’absence de preuves binaires. Il ne sait ni signer ni valider une décision. Le contrôle utilise les empreintes versionnées, la confiance initiale dans ces références reste à revoir indépendamment.

[Rejeu](replay.sh) copie uniquement les entrées prévues dans un répertoire neuf sous `.cache/MIG-001`, vide l’environnement sauf PATH et les paramètres explicites, isole HOME et TMPDIR et ignore les paquets Python installés. Il compare deux reconstructions sous `data/output/MIG-001`, exige le refus distinct de la notice URW et de la source Rust retirées successivement de la copie, puis contrôle le code de suspension. Sept mutations supplémentaires en mémoire couvrent champs, ligne et patch. Ce protocole ne constitue ni une VM neuve ni un essai d’installation.

## Base commune proposée à MIG-006 et MIG-020

| Entrée | Valeur à confronter dans les deux bancs |
|---|---|
| [mupdf](https://static.crates.io/crates/mupdf/mupdf-0.8.0.crate) | `=0.8.0` · `185fb74927a40c569b7152c01c73f4c0206059b8b3d37c7eb007cc3f63453b64` |
| [mupdf-sys](https://static.crates.io/crates/mupdf-sys/mupdf-sys-0.8.0.crate) | résolution unique 0.8.0 · `1c20755e9694e43da4ce8ee2e0211d63883cccd68d314ea4d518c031efee7d8e` |
| [Wrapper et sys](https://github.com/messense/mupdf-rs/tree/deaacc87c4cea6a2146e90e00e0d5658c911277b) | Les deux `.cargo_vcs_info.json` indiquent `deaacc87c4cea6a2146e90e00e0d5658c911277b`. La contrainte sys du manifeste est compatible avec d’autres versions. Vérifier le verrou de chaque banc. |
| [MuPDF C](https://github.com/ArtifexSoftware/mupdf/tree/73d3100d46d8a9ad634f6ef035bbe78f0f947886) | Gitlink `73d3100d46d8a9ad634f6ef035bbe78f0f947886`, également observé pour le tag 1.27.2. `include/mupdf/fitz/version.h` annonce 1.27.2. Contrôler la version chargée. |
| Recette B | Profil release ordinaire, optimisations 3 proposées, sans debug, défauts coupés, seule feature wrapper `base14-fonts`. Sys reçoit `zerocopy,base14-fonts`. Aucune option `sys-lib*`, JS, fonte système ou fournisseur additionnel. Pas de `DOCS_RS`. |
| État à archiver après visa | SHA du lock propre à chaque banc, graphe Cargo par cible et features unifiées, versions et hashes des outils et SDK, options C/C++, bindings, fichiers transformés, objets, cartes de liens, symboles, imports, modules chargés et paquet signé. Exiger une seule version du moteur. |

2 863 blobs correspondent par leur identifiant Git calculé sur les octets livrés. On retrouve 164 fichiers du dépôt Rust, 540 du moteur hors sous-modules, et 2 159 répartis entre 17 sous-modules et le sous-module imbriqué dlg. Le contrôle rapproche les deux `Cargo.toml.orig` des manifestes Git et traite séparément les six fichiers de packaging Cargo (manifeste normalisé, lock et métadonnées par archive). Les arbres proviennent de l’API GitHub, sans vérification de signature. Un téléchargement intégral du tar du tag a expiré. Aucun octet de ce transfert partiel ne sert à la comparaison.

Le lock wrapper couvre 82 paquets et 141 arêtes, celui de sys 30 et 43. Les checksums partagés concordent. Les 82 archives ont été hachées et leurs manifestes lus. Les locks livrés ne figent pas les résolutions des consommateurs. Les deux bancs gardent leurs propres locks et sorties. Avant MIG-010 rapprocher les sous-graphes communs, les transformations et les résultats des bancs OCR et DOCX. Toute divergence rouvre la vérification.

### Options et effets à contrôler

| Variante | Demande supplémentaire sur B | Déclarations Make et lecture C |
|---|---|---|
| B | aucune | Tesseract et Extract désactivés. PDF et ICC activés par défaut dans config.h. |
| T | `tesseract` | `USE_TESSERACT` entraîne Leptonica, `HAVE_TESSERACT` et `HAVE_LEPTONICA`. Le wrapper expose `DocumentWriter::with_ocr`. Extract reste désactivé. |
| D | `docx-output` | `extract=yes`, `FZ_ENABLE_DOCX_OUTPUT=1`, chemin `fz_new_docx_writer` dans writer.c. OCR non demandé. |
| TD | les deux | Cumul à qualifier, dont fermeture des writers et erreurs. Aucune preuve de fidélité DOCX ou de qualité OCR. |
| DEF | témoin des défauts amont | Ajoute à TD JS, XPS, SVG, CBZ, IMG, HTML, EPUB, system-fonts et Brotli. Exclu de la proposition commune. |

Les valeurs dérivent des manifestes et de la lecture de `build.rs:379–446`, `make.rs:92–130`, `Makerules:14–69`, `Makethird` et `include/mupdf/fitz/config.h:240–316`. Le script vérifie les renvois Cargo et des marqueurs de ces règles. Il ne simule pas le préprocesseur. L’option `FZ_ENABLE_OCR_OUTPUT` peut subsister quand `OCR_DISABLED` neutralise la reconnaissance. La présence d’un symbole ou de tessocr.cpp dans le glob Make reste insuffisante. Contrôler le chemin d’exécution et les bibliothèques chargées.

- **Make** demande les archives statiques mupdf et mupdf-third. Les six groupes principaux hors options sont FreeType, IJG JPEG, lcms2 MT, zlib, jbig2dec et OpenJPEG. HTML fait intervenir Gumbo et HarfBuzz, JS MuJS. X11, GLUT et curl sont désactivés dans make.rs. Seuls des avis ou documents de curl et freeglut sont dans la sélection. ZXing, libzueci, Zint, JPEG XR et libarchive restent à exclure effectivement. Ne pas présumer que `sys-lib` couvre tous les cas, notamment lcms2 et JPEG XR.
- **MSBuild** ignore les appels `make_bool`. Les définitions `FZ_ENABLE_*` sont transmises via CL. `libmupdf.vcxproj:915–924,1400–1427` déclare les deux macros OCR même en Release x64 et référence entre autres Tesseract, Extract, HarfBuzz, PKCS7 et le code-barres. `libthirdparty.vcxproj` mentionne MuJS. Le projet déclare StaticLibrary et `msbuild.rs` émet `dylib` pour libmupdf et libthirdparty. Pour B comme D, aucune absence d’OCR n’est établie sur Windows. Pour B comme T, vérifier les objets Extract malgré le drapeau DOCX à zéro. Exiger le graphe effectif, y compris dépendances statiques éliminées ou conservées.

### Matrice de qualification proposée

Les minimums suivants sont des points de départ à soumettre au mainteneur. Aucun minimum produit ni ABI n’est qualifié. Les macOS 14 proposés donnent un même témoin aux deux architectures, dont la disponibilité reste à confirmer séparément.

| Triple et minimum candidat | Chaîne et ressources à confronter | Risque de compatibilité |
|---|---|---|
| x86_64-pc-windows-msvc · Windows 11 | Build Tools 2022, MSBuild, v143 proposé, SDK Windows, CL, link, bin2coff. `msbuild.rs` peut choisir v142. | Release x64 MultiThreadedDLL (/MD), contrôler CRT Rust/C/C++, imports différés et exports. Aucune extension implicite à Windows ARM. |
| x86_64-unknown-linux-gnu · Ubuntu 22.04 | Hôte du script Linux actuel, Make, GCC/G++, ar, objcopy, libstdc++ demandée avec OCR. | Versions GLIBC et GLIBCXX, libgcc, WebKitGTK, GTK et portail sur hôte propre. Vérifier chaque dépendance système et copie dans le paquet. |
| aarch64-apple-darwin · macOS 14 | Make, Xcode, SDK, Apple Clang, libc++ demandée avec OCR, ressources C générées. | Fixer deployment target, SDK et tranche arm64, vérifier dylibs, rpaths, WebKit, signature et notarisation. |
| x86_64-apple-darwin · macOS 14 | Même protocole compilé et exécuté pour Intel. | Contrôler tranche x86_64 sur hôte correspondant. Aucun résultat universel déduit de l’autre architecture. |

Le shell demande Rust 1.90 au minimum. Les locks de l’étude indiquent bindgen 0.72.1 avec libclang chargé à l’exécution du build, cc 1.2.62, pkg-config 0.3.33 et regex 1.12.3. Identifier la provenance du compilateur, les options CPU, la bibliothèque standard, l’éditeur de liens et les outils de génération sur chaque hôte. Séparer ces outils des processus aux étapes d’installation et d’usage. Aucun générateur Python à imposer à l’utilisateur.

### Transformations et ressources

Les empreintes avant et après dans [patches.tsv](patches.tsv) sont des prédictions obtenues en mémoire. `build.rs:49–70,125–210` copie le moteur et normalise les fins de ligne de deux fichiers. Cinq substitutions ajoutent les replis Noto Math, Music, Symbols, Symbols 2 et Emoji dans font.c. Elles ne fournissent aucune police. Dans store.c, le filtrage déclenche ou diffère la récupération du cache après retrait de références. L’avertissement amont en cas de motif absent est bloquant ici. Sous MSVC, huit NAN deviennent des divisions 0.0/0.0 dans geometry.c et 166 lignes han, droid, noto ou sil quittent libresources.vcxproj. Comparer les quatre sorties réelles à chaque build propre. Étudier titularité des ajouts, version, date et diff reproductible.

- **Base14**. Quinze CFF dont NimbusBoxes. Le texte [OFL d’URW](https://github.com/ArtifexSoftware/mupdf/blob/73d3100d46d8a9ad634f6ef035bbe78f0f947886/resources/fonts/urw/OFL.txt) est récupéré séparément. Relier les Type 1 et sous-ensembles à tocff.sh et tx. Les octets de quinze tableaux C et du tableau hyph-all correspondent aux entrées. Le Makefile cite hexdump.sh, absent de la crate et vérifié séparément. Contrôler la capacité de régénération, notamment hyph-std sans C préfourni. MSBuild référence les deux ZIP. Même avec HTML coupé, l’ajout d’un objet de césure par Make dépend des CFLAGS explicites.
- **Autres fontes**. Les trois crates optionnelles contiennent 165 fichiers de fontes (2 Droid, 159 Noto, 4 SIL). Vérifier Apache et NOTICE, OFL et noms réservés. Pour les 20 fontes UI, croiser [avis](../../../docs/architecture/NOTICE.md), fichiers de licence, attributions, variantes et hashes. Séparer disponibilité sur l’OS, copie dans le paquet, modification, incorporation et sous-ensemble dans le PDF. Qualifier les polices de Zint indépendamment. Les sept en-têtes ICC et les CMaps demandent leurs propres sources et conditions.
- **Langues**. Les 16 motifs standard et 48 du jeu complet correspondent aux blobs core et extra de la révision C. Les 48 fiches de tex-hyphen CTAN-2025.06.02 ont des conditions hétérogènes, dont LPPL, MIT et alternatives. Les noms extraits sont des indices. Revoir chaque texte et chaque version. Distinguer ces motifs des modèles [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast/tree/87416418657359cb625c412a48b6e1d6d41c29bd) eng, fra et osd. Les trois SHA et celui de la licence concordent avec prepare-ocr-resources.py. Aucune preuve d’installation ni de chargement.
- **OCR et DOCX**. Tesseract change de révision par rapport à audit-ocr-licenses.py, de `a3a7bfab` à `4a25c1f7`. Le fichier injecté par MuPDF annonce 5.0.0-alpha. Leptonica conserve `0dc05124` et annonce 1.85.0. Identifier les versions effectives et les avis applicables. Extract contient COPYING AGPLv3, des modèles DOCX et ODT, des C générés, du ZIP et un script Python utilisant unzip. Le seul COPYING ne résout ni l’option « ou ultérieure » ni les droits des modèles. Examiner séparément tout remplaçant OOXML, ZIP ou JPEG.

## Arbitrages à demander avant tout passage

| Étape | Preuve à fournir pour chaque ligne applicable |
|---|---|
| Étude sur banc | Autorité nominative, date, identité du composant et hash, droit d’obtenir, modifier, compiler et utiliser localement sur la cible, outils et conditions. L’accord de travail documentaire ne couvre pas ces actions. |
| Intégration | Décision distincte sur la combinaison exacte avec le projet AGPL v3, les titulaires, modifications, notices, dépendances, exceptions, confidentialité et droits d’incorporation. Toute ambiguïté suspend le composant et ses consommateurs. |
| Redistribution | Inventaire réconcilié sur les octets livrés et installés, signature, preuves d’origine, licence et avis par artefact, code source correspondant, méthode de fourniture, instructions et éventuelles informations d’installation. Visa daté pour ce paquet et ce distributeur. |

**AGPL et métadonnées.** Le [texte du projet](../../../LICENSE), le LICENSE du wrapper et le COPYING du moteur ont le même SHA-256 `57c8ff33c9c0cfc3ef00e650a1cc910d7ee479a8bc509f6c9209a7c2a11399d6`. L’override Linux indique AGPL-3.0-only. La voie v3 commune est à faire examiner. Les en-têtes de version, font.c et store.c indiquent v3 ou ultérieure. Les deux manifestes Rust utilisent [l’identifiant déprécié AGPL-3.0](https://spdx.org/licenses/AGPL-3.0.html). Sys n’a pas de licence autonome à sa racine. Déterminer l’octroi des contributeurs Rust, des shims et patchs indépendamment de celui d’Artifex. Aucun contrat commercial produit. Outre sys, dwrote, les deux pathfinder et deux archives winapi GNU sans texte racine détecté exigent une recherche complémentaire si retenus.

Revoir les §§1, 4–6 et 13 du texte du projet. Conserver mentions et garanties, signaler les changements et dates, établir le périmètre de l’œuvre combinée, joindre les sources permettant modification, installation et reconstruction (interfaces, recettes, correctifs et générateurs compris). Évaluer les exceptions système une par une, les informations d’installation et l’offre de source en cas d’interaction distante applicable. La séparation en worker ne tranche pas ce périmètre. Les choix permissifs ou multiples nécessitent eux aussi la voie retenue, les avis, les changements et, selon les fichiers, les sources et exceptions. Examiner en particulier FTL, IJG, MPL, notices Apache et clauses propres aux polices.

La [page Artifex, rubrique Producer Line & Copyright](https://artifex.com/licensing/) recommande l’attribution et la conservation de la ligne producteur. Faire déterminer la portée exacte pour le moteur modifié et chaque type de sortie. Ne réinjecter aucune donnée Info, XMP ou Producer d’origine dans une copie expurgée. Soumettre séparément l’attribution dans les notices et, seulement si compatible avec la liste fermée de l’ADR-004, une mention constante indépendante de la source. À défaut de décision, suspendre ce chemin. Le contrôleur de confidentialité embarqué reste à choisir avant MIG-010, y compris parseur, déchiffrement, décompression et contrôle des pixels finaux. Les oracles QA externes ne fournissent aucun visa pour ce rôle. Escalade §15 à Astra 6.3 Extra High et arbitrage humain requis sur l’octroi, les modifications et les métadonnées. Aucune seconde expertise réalisée ici.

**CRT et plateforme.** Les [preuves historiques](../../../docs/architecture/THIRD_PARTY_NOTICES.md) donnent trois SHA de DLL Microsoft 14.44.35211.0. Les consulter comme témoins uniquement. Vérifier l’édition réellement licenciée, les termes du titulaire et le [REDIST correspondant](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution), puis l’identité octet pour octet avec le répertoire officiel VC/Redist de la bonne architecture. Exclure debug_nonredist, copies System32 et mélanges de versions. Distinguer UCRT système, DLL app-local et runtime statique éventuel. Établir compatibilité et maintenance séparément. Traiter le loader SDK statique WebView2, ses bindings Rust, le bootstrapper et le runtime comme quatre éléments distincts. Un téléchargement à l’installation ne qualifie pas l’installation hors ligne.

**Transition et profils natifs.** En cohabitation, ajouter au shell et au frontend les entrées historiques de PyInstaller, CPython, MuPDF/PyMuPDF 1.26.3, codecs, modèles et extensions réellement gelées. Confronter Analysis, PKG, CArchive et fichiers installés avec release-inventory.py et redistribution.py. native_redistribution.py cible une ancienne candidate Windows, avec un autre SDK. Ne transférer aucun statut CRT ni notice à un nouveau hash. Pour le profil natif seul, prouver l’absence de sidecar historique, de runtime Python et d’appel à un outil externe à l’usage, y compris pour OCR et DOCX. Dans les deux profils, croiser les fichiers .d, modules Rollup, ressources Vite et le worker PDF.js 6.2.108 après pdfLinkWorker.mjs. Décomposer aussi installateur, plugins NSIS, bibliothèques OS et ressources téléchargées. MIG-015 vérifie les deux profils, MIG-704 les livrables, puis MIG-809 et MIG-902 les octets après retrait et en finale. Toute version, option, substitution ou signature nouvelle impose de reprendre les preuves concernées.

## Suivi documentaire du 16 décembre 2026

Le commit `7aea01b61b98c2273e7675a856f244738a799ee9` corrige la destination relative de deux liens vers [RELEASE_006.md](../../../RELEASE_006.md). Seule la notice THIRD_PARTY_NOTICES.md entre dans l’inventaire. Le contrôle a d’abord refusé son empreinte modifiée (code 1). La comparaison octet par octet avec la base a39a968 confirme pour cette notice le seul ajout de `../../` au lien. Sa ligne indique désormais le commit de correction et sa nouvelle empreinte. Les 478 autres lignes, les obligations et les décisions sont inchangées.

L’inventaire au §16 reste vérifiable avec `git show d5dbdffdb9b9ea2da10e62a7b2a66c1e96398fa1:experiments/migration-native/MIG-001/inventory.tsv | sha256sum` (SHA-256 `c9ecb4031cc4dd340f488bde3e9a08f4731cfb798ec264754603bf95ec80c756`). La référence après correction vaut `ec97c2b632f737aa21e756db9b6e62400b637e46f1e3ec3c192a87c224e86cde`. Deux reconstructions et les refus attendus ont été rejoués. Aucun visa ajouté.
