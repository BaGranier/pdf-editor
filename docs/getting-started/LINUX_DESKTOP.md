# PDF Editor sur Ubuntu

Le build natif cible Ubuntu 22.04 amd64 (glibc 2.35). Le paquet Tauri embarque
le frontend de production et le moteur FastAPI gelé avec PyInstaller. Une
session graphique GTK, WebKitGTK 4.1 et les bibliothèques déclarées par le
paquet sont nécessaires à l’exécution.

## Construire

Depuis Ubuntu 22.04 x86_64, installer les dépendances de compilation suivantes
et disposer de Node.js 22.13+ (branche 22 ou 24+), npm, uv et Rust pour
`x86_64-unknown-linux-gnu`. Le minimum du projet Rust est déclaré dans
`apps/desktop/src-tauri/Cargo.toml`. Utiliser un Rust récent qui accepte aussi
le graphe verrouillé. uv sélectionne CPython 3.11.16 et l’installe si nécessaire.

```bash
sudo apt install build-essential pkg-config lsb-release dpkg git curl file \
  libgtk-3-dev libwebkit2gtk-4.1-dev librsvg2-dev libssl-dev patchelf
npm --prefix apps/desktop run desktop:build:linux
```

La commande installe les dépendances npm verrouillées, construit et vérifie le
sidecar, vérifie une conversion DOCX avec le worker gelé, puis construit le frontend et
le DEB avec Cargo verrouillé. Elle
imprime les chemins, tailles, versions, architectures et SHA-256 des nouveaux
artefacts dans `apps/desktop/src-tauri/target/x86_64-unknown-linux-gnu/release/bundle/`
(sous-répertoires `deb/` et `appimage/`). `-- --deb-only` limite la
commande au DEB. Le premier build nécessite un accès aux registres de
dépendances et aux ressources OCR vérifiées par empreinte.

## Installer et ouvrir

```bash
bundle=apps/desktop/src-tauri/target/x86_64-unknown-linux-gnu/release/bundle
version=$(node -p "require('./apps/desktop/src-tauri/tauri.package-linux.conf.json').version")
sudo apt install "./$bundle/deb/PDF Editor_${version}_amd64.deb"
dpkg-deb --info "$bundle/deb/PDF Editor_${version}_amd64.deb"
```

Lancer **PDF Editor** depuis le menu des applications. APT résout les
dépendances système listées dans le champ `Depends` (WebKitGTK 4.1, GTK 3,
portail GTK, runtimes GCC/C++ et zlib). Le moteur embarqué
démarre à l’ouverture de l’application, même avec le PATH habituel d’un
lanceur graphique. Au premier enregistrement, choisir une destination pour la
copie. Les PDF natifs s’ouvrent par session et peuvent être rouverts depuis le
disque. Les préférences de l’interface restent dans le profil de l’utilisateur.

Pour désinstaller, fermer l’application puis exécuter
`sudo apt remove pdf-editor`. Les documents et préférences de l’utilisateur
sont conservés.

## AppImage

```bash
chmod +x "$bundle/appimage/PDF Editor_${version}_amd64.AppImage"
"$bundle/appimage/PDF Editor_${version}_amd64.AppImage"
```

Le fichier peut aussi être lancé depuis le gestionnaire de fichiers après avoir
activé son droit d’exécution. Le lancement direct nécessite l’accès au montage
FUSE et une session de bureau avec un portail de fichiers. En cas d’échec du
montage, consulter la [documentation FUSE d’AppImage](https://docs.appimage.org/user-guide/troubleshooting/fuse.html).
Sur Ubuntu 22.04, le paquet de compatibilité FUSE 2 est `libfuse2`.
En conteneur rootless, un montage refusé a été observé même avec `/dev/fuse`.
Le montage et le lancement direct ont fonctionné sur la VM de build.

## Fonctions et dépendances

| Fonction | Binaire ou données | Provenance à l’exécution | Vérification sur profil propre |
| --- | --- | --- | --- |
| Interface, navigation, recherche | React, PDF.js et son worker, WebKitGTK 4.1 | Frontend embarqué, WebKitGTK fourni par APT | Lancer depuis le menu et chercher dans un PDF texte |
| Enregistrement, biffage, formulaires, filigranes | PyMuPDF, pypdf, polices | Sidecar et polices embarqués | Enregistrer une copie et la rouvrir dans un autre lecteur |
| OCR eng/fra | MuPDF/Tesseract intégré au wheel PyMuPDF, données eng/fra/osd | Embarqués, langues vérifiées par empreinte | Produire un PDF interrogeable depuis `conversion-scan-french.pdf` |
| DOCX, TXT, HTML, PNG, JPEG | PyMuPDF et python-docx, worker gelé | Embarqués | Convertir un PDF simple et ouvrir les résultats |
| Impression | WebView et environnement d’impression système | Intégration expérimentale | Imprimer vers un fichier ou exporter puis imprimer dans un lecteur PDF |

OCRmyPDF, Tesseract en ligne de commande, Ghostscript, Poppler et LibreOffice
ne font pas partie de ce parcours installé. LibreOffice est utilisé pour
certaines vérifications DOCX. La reconstruction des DOCX complexes et
l’impression intégrée restent expérimentales.

## Résultats de recette — 0.2.0 amd64

- Construction sur Ubuntu 22.04.5 avec WebKitGTK 2.50.4, Node 22.23.2,
  Rust 1.98.1 et CPython 3.11.16 gelé. Le contenu DEB et les
  dépendances ELF des deux exécutables ont été contrôlés.
- Recette du DEB dans un Ubuntu 22.04.5 séparé sous Xvfb, Openbox et LXPanel,
  avec D-Bus et portail GTK. Installation APT, clic sur l’icône dans **Office**,
  ouverture du PDF, édition, enregistrement d’une copie et réouverture.
  Navigation, zoom, sélection et recherche vérifiés. La source avec accents
  et espaces est restée identique octet pour octet. La désinstallation APT
  a retiré le programme et son lanceur en conservant les PDF et le profil.
- Le second lancement a conservé le même moteur et le même port. La fermeture
  a réapé le shell et les deux processus PyInstaller et libéré le port.
  L’API a répondu 403 sans jeton ou avec une origine externe. Après arrêt
  forcé du moteur de test, **Réessayer** a rétabli la session.
- OCR français lancé depuis l’interface. Le PDF OCR a été rouvert et sa
  couche texte contrôlée. Conversion DOCX depuis l’interface. Vérification
  des cinq formats de conversion, du biffage, du filigrane et des formulaires
  par l’API du moteur installé, avec lecture des fichiers produits.
- L’aperçu d’impression s’est affiché, puis le dialogue système demandé
  ne s’est pas ouvert sous Xvfb. L’impression intégrée reste expérimentale.
- Ubuntu 24.04 amd64 minimal a résolu, installé et désinstallé le DEB via APT.
  La qualification graphique 24.04 et le bureau GNOME natif restent à faire.
- L’AppImage finale a démarré par montage FUSE sur la VM Ubuntu 22.04 avec
  un profil et un serveur Xvfb isolés. Ouverture, recherche, ajout de texte,
  enregistrement d’une copie vérifiée et fermeture du moteur ont réussi.

## Refaire la recette

Sur un Ubuntu propre, copier seulement le DEB et les PDF synthétiques nécessaires.
Installer par APT, ouvrir le menu et cliquer sur **PDF Editor**. Dans
`~/Documents`, ouvrir un PDF dont le nom contient espaces et accents.
Tester la navigation, le zoom, la sélection et la recherche. Ajouter du texte
puis enregistrer sous un nouveau nom. Fermer, relancer depuis le menu et rouvrir
la copie. Comparer la source avant et après. Tester l’OCR, la conversion et les
autres parcours avec les fixtures du dépôt. Installer Ubuntu 24.04 séparément
pour qualifier la résolution de ses paquets et son environnement graphique.

Pendant l’exécution, `ss -ltnp` doit montrer un seul moteur sur
`127.0.0.1:<port>`. Un GET sans autorisation sur `/health` doit renvoyer
403. Lancer une seconde fois et vérifier que la fenêtre existante reprend le
focus. Après fermeture, vérifier l’absence du moteur avec
`pgrep -x pdf-engine` et la disparition du port. Désinstaller par APT et
vérifier la disparition de l’entrée du menu ainsi que l’intégrité de la copie.

## Dépannage

- Si APT échoue, vérifier l’architecture `dpkg --print-architecture`, la version
  Ubuntu et la disponibilité de WebKitGTK 4.1 dans les dépôts configurés.
- Si le démarrage du moteur échoue, utiliser **Réessayer** et consulter le chemin
  de journal affiché. Par défaut, il se trouve sous
  `~/.local/share/com.local.pdfstudio/logs/pdf-engine.log`. Vérifier les
  permissions et l’espace libre dans le profil et le cache XDG. Le cache utilisé
  pour l’extraction du sidecar doit permettre le chargement de bibliothèques.
- Si la fenêtre est blanche, relever les messages WebKitGTK, vérifier la session
  D-Bus, la disponibilité de `bubblewrap` et les restrictions de namespaces de
  l’environnement. Une exécution dans une session de bureau Ubuntu standard
  permet de distinguer un problème propre à la session de validation.
- Si le dialogue de fichiers ne s’ouvre pas, vérifier que la session D-Bus
  dispose d’un portail de bureau capable de gérer les sélecteurs de fichiers.
- Si l’OCR remonte une langue ou une ressource absente, vérifier l’empreinte
  du paquet et réinstaller le paquet correspondant. Le moteur gelé utilise
  les ressources installées avec lui, indépendamment de `PATH` et de
  `TESSDATA_PREFIX`.

## Redistribution

Le paquet inclut la licence AGPL-3.0 de l’application, les notices Python
collectées pendant le build, les notices OCR et celles des polices. La
distribution externe exige de fournir les sources correspondantes selon les
termes de la licence et de vérifier les notices des composants natifs
effectivement embarqués par PyInstaller, Tauri et éventuellement linuxdeploy.
L’inventaire Windows du dépôt ne qualifie pas les bibliothèques Linux.
Consulter le [dossier de redistribution](../architecture/THIRD_PARTY_NOTICES.md)
et la [licence PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright).
