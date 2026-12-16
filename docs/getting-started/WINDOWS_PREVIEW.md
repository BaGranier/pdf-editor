# PDF Studio Local — Windows Preview

Windows x64 uniquement. Linux et macOS ne sont pas supportés par cette Preview.
Le NSIS est l'installateur officiel ; le MSI est secondaire.

La Preview est **non signée** : Windows/SmartScreen peut afficher un avertissement.
WebView2 est requis. S'il manque, l'installateur télécharge son bootstrapper :
une connexion Internet est alors nécessaire. Aucun runtime offline n'est embarqué.

L'impression intégrée est expérimentale. Enregistrez/exportez le PDF puis imprimez
depuis votre lecteur PDF. Save/Export natif est limité à **25 Mio par PDF généré**.
Les autres limites du périmètre sont dans [MVP_STATUS.md](../product/MVP_STATUS.md).

## Reconstruction et dossier de redistribution

Prérequis de build : Node 22, Python 3.11.9, uv, Rust >=1.90, MSVC/SDK Windows,
outils Tauri Windows. Installer les dépendances depuis les lockfiles :
`npm ci --prefix apps/web`, `npm ci --prefix apps/desktop`,
`uv sync --locked --directory services/pdf-engine`.

Depuis un commit propre (l'audit non suivi peut rester présent) :

```powershell
npm --prefix apps/desktop run desktop:build
npm --prefix apps/desktop run release:sources
uv run --locked --with pyinstaller==6.16.0 --project services/pdf-engine python -m scripts.release-inventory --output data/output/release-006/component-inventory.json
npm --prefix apps/desktop run release:verify
npm --prefix apps/web run qa:mvp
```

Le build prépare automatiquement les langues OCR, fontes et notices Python,
puis collecte les modules frontend émis. La collecte finale des preuves Rust a
lieu après compilation et avant création de l'installateur, y compris au premier
build d'un clone sans cache Cargo. Les sources tierces
et notices téléchargées sont verrouillées par hash. `release:sources` utilise
`git archive BUILD_COMMIT`, jamais les fichiers non suivis, puis ajoute les sources
PyMuPDF/MuPDF/NSIS et celles des crates retenues. Le contenu applicatif conserve
ses manifests, lockfiles, scripts, licences et instructions de compilation.

Sorties ignorées : `data/output/release-006/RELEASE_MANIFEST.json`, archive
`PDF-Studio-Local_<version>_<commit>_sources.zip`, `THIRD_PARTY_NOTICES.zip`.
L'inventaire détaillé et les notices sont aussi installés sous
`licenses/redistribution/`. Livrer les sources et notices **avec** le NSIS,
pas seulement un lien vers un dépôt privé. Ne pas partager si le manifest porte
`NEEDS_REVIEW` ou si `release:verify` renvoie 2.

VM clean : **À VALIDER MANUELLEMENT** par le propriétaire. Aucun résultat du poste
de développement ne constitue une preuve VM clean.

RELEASE-006 : le CRT app-local provient exclusivement du dossier officiel VC\Redist
x64 d?couvert dans les Build Tools. Le spec impose sa provenance avant cr?ation
du sidecar ; le gate compare les DLL et leurs imports au payload final.
Voir [THIRD_PARTY_NOTICES.md](../architecture/THIRD_PARTY_NOTICES.md).

Les candidates MVP-002/003/004 sont **HISTORICAL / DO NOT TEST**. Utiliser uniquement le NSIS et les
hashes du manifest courant sous `data/output/release-006/`. Le commit de build lie
l'archive source au binaire ; un commit documentaire ult?rieur est identifi? en
`reviewCommit` et ne peut changer le code compil?. Livrer l'ensemble du kit.


Candidate finale : [RELEASE_006.md](../../RELEASE_006.md). DESKTOP-005 est inclus ;
Explorer et le scaling Windows 125 % réel sont qualifiés sur le package installé.
La prochaine étape est exclusivement la validation humaine de cette candidate sur VM clean.
