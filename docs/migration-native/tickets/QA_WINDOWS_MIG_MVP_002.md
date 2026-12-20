# MIG-MVP-002 · Recette Windows 11 x64

Exécuter depuis la racine du dépôt hôte, après application locale des commits. Prévoir
10 à 15 minutes pour W1–W6 après la compilation. Utiliser uniquement les PDF synthétiques
ci-dessous pour les preuves partagées.

## Préparation

Ouvrir **Developer PowerShell for VS 2022** en x64. Prévoir Rust x64 MSVC avec Cargo
(1.94.0 puis 1.97.1 utilisés sous Linux), MSVC v143 avec le SDK Windows et MSBuild, LLVM x64 avec
`libclang.dll`, WebView2 Runtime, Node 22 et npm. Pour les contrôles QA uniquement,
prévoir QPDF et Python 3.11 avec `pypdf==6.14.2`, accessibles depuis ce terminal.
Aucune installation d’outil système par le script.

```powershell
# Adapter ce chemin à l'installation LLVM locale.
$env:LIBCLANG_PATH = 'C:\Program Files\LLVM\bin'
Get-Command cargo, cl, msbuild, dumpbin, node, npm.cmd, python, qpdf
Test-Path (Join-Path $env:LIBCLANG_PATH 'libclang.dll')
.\scripts\windows-mig-mvp-002.ps1
```

Le smoke test échoue si une étape obligatoire échoue. Il vérifie les sources synthétiques
et le profil MuPDF compilé, lance les tests Rust et TS et le vrai Tauri/WebView2 avec
sélecteurs instrumentés, puis contrôle les exports. Le résumé indique le dossier neuf
`data/output/MIG-MVP-002/windows-*` qui contient la transcription et les copies du Core.
Le pilote WebView imprime le chemin de sa copie. Conserver la ligne `Profil MuPDF local vérifié`
et vérifier dans la sortie de `dumpbin /dependents` l’absence de DLL Python. La syntaxe du
script et la propagation des erreurs ont été testées avec PowerShell 7.4.19 sous Linux.
Le build GNU, le pilote et les oracles ont été exécutés sous Linux. Le script complet,
MSVC et les dialogues Windows restent à exécuter sur le poste hôte.

### Rejeu ciblé de l’erreur E0425

Le smoke test inclut ce contrôle. Pour le lancer seul avant le build Tauri, utiliser
le même terminal x64 et la même variable `LIBCLANG_PATH`. Python et QPDF ne sont
pas nécessaires pour ce contrôle isolé.

```powershell
$env:CARGO_TARGET_DIR = Join-Path (Get-Location) '.cache/mvp002/windows-msvc'
rustc -vV
$env:VCToolsVersion
(Get-Item (Join-Path $env:LIBCLANG_PATH 'libclang.dll')).VersionInfo.FileVersion
node experiments/migration-native/MIG-MVP-002/check-alignment.mjs
$LASTEXITCODE
```

Le build doit sélectionner le wrapper local 0.8.0 et vérifier les archives MuPDF.
Résultat attendu sous MSVC x64, trois lignes PASS pour `align(8): OK`,
`align(16): E0080` et `align(32): E0080`, puis code 0. Le script provoque et vérifie
les deux refus de compilation. Une E0425 ou une erreur de liaison fait échouer le test.
Aucune édition du registre Cargo ni purge du cache n’est nécessaire.

## Parcours manuel

Lancer le **profil normal** depuis la racine dans le même terminal. Le terminal et le
pied de fenêtre doivent indiquer `mupdf-1.27.2-rs-0.8.0`.

```powershell
$env:CARGO_TARGET_DIR = Join-Path (Get-Location) '.cache/mvp002/windows-msvc'
npm.cmd --prefix apps/desktop run native:dev
$LASTEXITCODE  # 0 après la fermeture en W6
```

La commande affiche le chemin du prototype local.
Pour la recette, créer un dossier de destination neuf depuis un deuxième PowerShell.

```powershell
$qa = New-Item -ItemType Directory -Path ("data/output/MIG-MVP-002/manual-" + [Guid]::NewGuid().ToString('N'))
$qa.FullName
```

| Témoin depuis la racine | SHA-256 attendu |
|---|---|
| `experiments/migration-native/MIG-MVP-002/fixtures/pages.pdf` | `243240a23a80b21f3bb8d420a471256e4b94054a32ad0826caf5728013058cfd` |
| `experiments/migration-native/MIG-MVP-002/fixtures/complex.pdf` | `5d04ab27ad8b1cd986746523ef3b00d30d405c3ffa7241f9c2458e1696a5be3a` |
| `experiments/migration-native/MIG-003/fixtures/gref-a.pdf` | `b274eee0aaa2867a4246849ea1d9f39b87725f8de9c859bfe10e7df1dc8dbfed` |

## W1–W6

| ID | Parcours et résultat attendu | Résultat |
|---|---|---|
| W1 | Cliquer **Ouvrir**, choisir `pages.pdf` dans le dialogue Windows. La fenêtre indique MuPDF et affiche A/B/C/D. En sélectionnant une miniature ou en zoomant, le pied de fenêtre reste sans « Modifié ». Dans le Gestionnaire des tâches, vérifier l’application et ses processus WebView2. Aucun processus Python ou FastAPI ne doit être lancé par l’application. | PASS / FAIL / NOT_RUN |
| W2 | Sélectionner B et cliquer **Rotation +90°**. Sélectionner D et cliquer **Déplacer avant** trois fois. Sélectionner C, maintenant en quatrième place, et cliquer **Supprimer**. D/A/B, B à 90°, « Modifié ». **Annuler** restaure D/A/B/C. **Rétablir** revient à D/A/B. | PASS / FAIL / NOT_RUN |
| W3 | Cliquer **Enregistrer une copie**, annuler le vrai sélecteur. Le dossier est vide et « Modifié » demeure. Recommencer vers `copy.pdf` dans le dossier neuf. La confirmation apparaît et « Modifié » disparaît. Réessayer vers le même nom. Même après confirmation éventuelle du sélecteur, l’application refuse l’écrasement. | PASS / FAIL / NOT_RUN |
| W4 | Rouvrir `copy.pdf` dans PDF Studio Local puis Edge ou un autre lecteur. D/A/B, B à 90°. Exécuter le contrôle ci-dessous. Il valide également l’empreinte des sources, les boîtes, le texte, les vecteurs, l’image et les métadonnées. | PASS / FAIL / NOT_RUN |
| W5 | Ouvrir `complex.pdf` et refaire W2 puis exporter en `complex-copy.pdf`. L’oracle doit passer pour cette copie également. Ouvrir ensuite `gref-a.pdf`, qui contient annotations, liens et widget. Les pages sont lisibles, « Lecture seule » est visible et rotation, suppression et export sont grisés. | PASS / FAIL / NOT_RUN |
| W6 | Fermer par la croix, attendre le retour à l’invite PowerShell. Vérifier la sortie normale et l’arrêt de l’instance lancée, puis relancer une fois et fermer à nouveau. | PASS / FAIL / NOT_RUN |

```powershell
# W4, depuis le deuxième terminal
python -B experiments/migration-native/MIG-MVP-002/verify.py (Join-Path $qa.FullName 'copy.pdf')
# W5, après le second export
python -B experiments/migration-native/MIG-MVP-002/verify.py --source complex (Join-Path $qa.FullName 'complex-copy.pdf')
# W6, après chaque fermeture
Get-Process pdf-studio-local -ErrorAction SilentlyContinue
```

Envoyer un seul retour avec le commit testé, la version Windows/WebView2, le statut du smoke
test et les six valeurs W1–W6. Pour chaque échec, ajouter l’ID, le message exact et les
lignes pertinentes de la transcription après retrait des chemins privés. Un essai avec un
PDF personnel reste facultatif et local.
