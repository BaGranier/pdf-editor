# Développement et contrats locaux

## Prototype desktop natif

Prévoir Node 22, npm, Rust (1.94.0 testé) et les prérequis Tauri. Sous Linux,
le build MuPDF utilise un compilateur C/C++, Make, binutils et libclang. Le lancement
utilise WebKitGTK 4.1, GTK 3 et une session graphique avec portail de sélection de
fichiers ou Zenity. Sous Windows, utiliser un terminal développeur x64 avec MSVC
v143, MSBuild, le SDK Windows, LLVM x64 et WebView2 Runtime.
[Prérequis desktop](../architecture/DESKTOP.md) · [Recette Windows](../migration-native/tickets/QA_WINDOWS_MIG_MVP_002.md)

Depuis la racine, sur un poste de développement équipé

```bash
npm ci --prefix apps/web
npm ci --prefix apps/desktop
npm --prefix apps/desktop run native:dev
```

Le script construit et lance une copie locale du binaire debug avec les assets intégrés.
`native:build` assemble seulement le répertoire neuf `apps/desktop/build/native-mvp-*`.
Le nom exact s’affiche en fin de commande. Les bibliothèques système restent nécessaires.
Ni Vite ni un serveur PDF ne sont lancés à l’exécution. Le profil usuel `desktop:dev`
conserve le backend historique et son propre démarrage.

Pour essayer le profil, ouvrir `experiments/migration-native/MIG-MVP-002/fixtures/pages.pdf`,
tourner B de 90°, déplacer D au début et supprimer C. Enregistrer sous un **nouveau**
nom en .pdf puis rouvrir la copie. Le résultat attendu est D/A/B avec B à 90°.
Ctrl/Cmd+O, S, W, Z et Maj+Z permettent d’ouvrir, exporter, fermer, annuler et rétablir.
Changer d’onglet avec Ctrl+Tab ou les flèches depuis les onglets. Maj+clic sur une
miniature étend la sélection. Les pages et modifications restent en mémoire pendant la
session. Retirer une page ou remplacer un texte ne garantit aucune confidentialité.

Ouvrir également `experiments/migration-native/MIG-MVP-003/fixtures/workspace.pdf`.
En page 2, choisir **Modifier**, puis **Objet** pour accéder à `code` ou à `GREF A2`.
Pour créer un objet, choisir **Nouvel objet**, puis l’outil et sa zone sur la page.
Maj permet de dessiner par-dessus une cible. Cliquer sur **Appliquer** avant de quitter
le panneau. Les pointillés montrent un brouillon. Une fois la modification acceptée,
PDF.js affiche la copie préparée par Rust. Les marques ajoutées restent éditables
jusqu’à la fermeture du document. La réouverture relit les objets PDF enregistrés.

### Vérifier le profil natif

Avec QPDF, pypdf 6.14.2, Poppler et Pillow pour les contrôles indépendants, exécuter
depuis la racine dans un shell Bash. Utiliser un dossier neuf à chaque passage.

```bash
mkdir -p data/output/MIG-MVP-003
export PDF_CORE_QA_DIR="$(mktemp -d "$PWD/data/output/MIG-MVP-003/core-XXXXXX")"
node experiments/migration-native/MIG-MVP-002/check-alignment.mjs
(
  cd apps/desktop/src-tauri
  export TAURI_CONFIG="$(cat tauri.native.conf.json)"
  cargo test --workspace --locked --features native-mvp
)
for source in complex geometry pages
do
  python -B experiments/migration-native/MIG-MVP-002/verify.py --source "$source" "$PDF_CORE_QA_DIR/$source.pdf"
done
python -B experiments/migration-native/MIG-MVP-003/verify.py "$PDF_CORE_QA_DIR"
python -B experiments/migration-native/MIG-MVP-003/visual.py "$PDF_CORE_QA_DIR"
(cd apps/web && ./node_modules/.bin/playwright test -c e2e/native/playwright.config.ts)
npm --prefix apps/desktop run native:qa
```

Playwright requiert Chromium installé et simule l’IPC. Le dernier lancement utilise
Tauri et des choix de fichiers instrumentés. Pour la ligne `native-qa PASS step=15 output=...`,
affecter le chemin affiché à `copy`, puis contrôler les **deux** sorties.

```bash
python -B experiments/migration-native/MIG-MVP-002/verify.py --source complex "$copy"
python -B experiments/migration-native/MIG-MVP-003/verify.py --desktop "$(dirname "$copy")/edited/copy.pdf"
```

Sous Windows, suivre les prérequis MVP002 puis lancer `.\scripts\windows-mig-mvp-003.ps1`
depuis Developer PowerShell x64. [Recette W1–W6 et résultats](../migration-native/tickets/MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md#recette-windows-sur-le-pc-du-mainteneur).

## Environnement

Le devcontainer utilise le service `dev` de `docker-compose.yml`, construit depuis
`Dockerfile.dev` (Node 22 Bookworm), avec le dépôt dans `/workspace` et l'utilisateur
`node`. Il fournit Python, uv, les outils de compilation Debian, QPDF, Poppler,
Ghostscript, OCRmyPDF, Tesseract eng/fra et LibreOffice. Rust et WebKitGTK ne sont
pas installés : le build Tauri demande les prérequis de [DESKTOP.md](../architecture/DESKTOP.md).

Les caches npm/pip/uv et la configuration locale de l'agent sont des volumes
persistants ; ne pas copier les secrets ou fichiers d'authentification dans Git.
Les versions de uv et de la CLI installée ne sont pas épinglées par le Dockerfile.
Les dépendances applicatives sont contrôlées par les lockfiles npm, uv et Cargo.

Les ports hôte `5173`/`8000` sont publiés sur `127.0.0.1`. Dans le conteneur,
lancer Vite/FastAPI avec `--host 0.0.0.0` selon le [README](../../README.md).
Le compose n'expose pas le socket Docker ; son profil `SYS_ADMIN`, seccomp et
AppArmor désactivés est réservé au développement.

Pour le parcours OCR système Debian/Ubuntu :

```bash
sudo apt-get install ghostscript ocrmypdf qpdf \
  tesseract-ocr-eng tesseract-ocr-fra libreoffice-writer
```

QPDF contrôle les résultats PDF ; LibreOffice rend les DOCX pour la QA et
n'est pas appelé par la conversion applicative. Pour Tesseract système,
`TESSDATA_PREFIX` doit contenir langues, `configs` et `tessconfigs`.
Le runtime gelé a une stratégie distincte décrite dans [DESKTOP.md](../architecture/DESKTOP.md).

Commandes d'installation/lancement : [README.md](../../README.md).
Fixtures, navigateurs et tests : [QA_AUTOMATION.md](../qa/QA_AUTOMATION.md).
Les données privées restent sous `data/input`, les résultats sous `data/output` ;
les deux sont ignorés. Les fixtures versionnées sont exclusivement synthétiques.

Sur Ubuntu 22.04 amd64, le [guide Linux](LINUX_DESKTOP.md) décrit le build
natif du DEB et la recette depuis le paquet installé.

## API et composition PDF

Les clients typés se trouvent dans `apps/web/src/api`, `saving`, `pdf`, `ocr` et
`conversion`. FastAPI expose `/health`, `/pdf/export/organize`, `/ocr`, `/convert`,
`/pdf/forms` et les routes `/pdf/native-text*`. Les schémas Pydantic sont dans
`app/main.py` et les modules métier ; la documentation API locale est sur `/docs`.

L'export organisé reçoit en multipart :

- `files` et `documentIds` JSON dans le même ordre ;
- `plan` JSON : pages source (`sourceDocumentId`, `sourcePageIndex` zéro-based,
  `rotation` orthogonale), edits et options ;
- `imageFiles` et `imageIds` pour les assets binaires uniques, hors du champ JSON.

`PdfEdit[]` est la source de vérité de l'ordre des objets ajoutés ; le payload
en dérive `order`, puis le backend compose les objets visuels dans cet ordre.
Le contenu PDF source reste la base. Markups locaux exportés en vecteurs et
marqueurs de commentaires participent à l'ordre ; le contenu du commentaire est
conservé dans une annotation cachée. Les annotations préexistantes gardent leur
couche PDF et ne sont pas réordonnables comme objets locaux.

L'export ne modifie pas les fichiers source. `saveToOutputDir: true` demande une
copie facultative sans écrasement dans la sortie locale ; un échec de copie porte
`X-Pdf-Output-Warning` sans supprimer le téléchargement. En desktop, cette sortie
est redirigée vers les données applicatives. La destination native est gérée par
Rust, séparément de cette copie de développement.

Les profils maximum/équilibré/réduit optimisent les flux et, pour les deux derniers,
recompressent les images sans rasterisation globale : cibles 180/100 DPI,
seuils 225/125 DPI et qualités 85/65. Aucun gain universel n'est garanti.
Aplatissement des formulaires et annotations : options explicites distinctes,
perte d'interactivité et possible perte des données de commentaires/pièces jointes.
AES-256 : secrets éphémères, permissions non garanties par les lecteurs tiers ;
la sortie chiffrée est téléchargée/enregistrée sans réouverture automatique.

## Persistance et compatibilité

`apps/web/src/storage/viewerStorage.ts` maintient `pdf-editor-mvp-db` **v2** :
upgrade additif depuis v1, documents et assets dans des stores dédiés, écriture
transactionnelle. Les préférences utilisent aussi localStorage. En cas de quota,
la session peut rester utilisable sans garantie de restauration.

Les images sont référencées par ID SHA-256 et partagées avec les signatures,
sans duplication par instance/historique. Le pruning tient compte des documents,
undo/redo, signature en attente et presse-papiers. L'historique de session est borné
à 100 snapshots. Le crop normalisé `{x,y,width,height}` est non destructif.
Les documents ouverts par identifiant natif et les destinations Tauri ne sont
pas restaurés depuis IndexedDB.
Les ouvertures déchiffrées portent `sessionOnly` et sont exclues des données de
reprise, tout comme leurs copies rouvertes et leurs sorties OCR. Un plan ou un
collage ne doit pas transférer du contenu temporaire dans un document restaurable.
La fermeture retire le seul identifiant concerné. Les anciens enregistrements
sans marqueur fiable restent consultables et peuvent être retirés onglet par onglet.

Compatibilité à préserver lors d'une évolution :

- v1/v2 sans edits complets : reprise des champs historiques texte natif/formulaires ;
- crop absent : image entière ; aspect-lock absent : ratio historique ;
- plans absents : ordre stable historique ; anciennes formes/signatures conservées ;
- payload `schemaVersion: 2` émis actuellement ; backend accepte aussi v1,
  sans version/options : defaults historiques ; petits assets dataURL encore acceptés.

Avant modification de ces formats, rejouer `storage-upgrade.spec.ts`,
`persistence.spec.ts` et les tests de stockage/payload/backend concernés.
Ne recréer `packages/shared` que pour un contrat généré ou indépendant du langage
avec au moins deux consommateurs ; pas de modèles Python/TypeScript dupliqués.

## Budgets et rendu

Avertissements configurables au build : 50 Mo/PDF, 250 pages/PDF, 8 documents
ouverts (`VITE_PDF_RECOMMENDED_MAX_SIZE_MB`, `VITE_PDF_RECOMMENDED_MAX_PAGE_COUNT`,
`VITE_PDF_RECOMMENDED_MAX_OPEN_DOCUMENTS`). Ils ne bloquent pas l'ouverture/export.

Images : PNG/JPEG, 32 Mio compressés/asset, 40 Mpx, 20 000 pixels/axe ; cumul
192 Mio compressés et 512 Mio RGBA estimés pour les assets uniques, 128 assets
maximum/export. Les dimensions sont vérifiées avant décodage. Ces budgets
ne mesurent pas la RAM totale/GPU ; SVG/WebP et rotation image dédiée sont absents.
Sources : `images/imagePolicy.ts`, `app/image_dimensions.py` et `app/main.py`.

PDF.js conserve le viewport CSS pour les overlays et dimensionne les canvases
selon le DPR. Continu matérialise les pages visibles plus deux pages de marge ;
Page unique/Présentation utilisent au maximum deux buffers de page, sans cache
bitmap des pages visitées. Le swap attend la frame complète et rejette les rendus
obsolètes. Viewer/toolbar/inspecteur possèdent leurs scrolls ; le shell ne doit
pas créer de scroll global. Les tests de rendu et responsive sont dans
[QA_AUTOMATION.md](../qa/QA_AUTOMATION.md).
