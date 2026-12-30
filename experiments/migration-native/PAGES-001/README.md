# Vérifier l’organisation intradocument

La campagne utilise uniquement les [six PDF publics synthétiques](../QA-CORPUS-001/README.md) et les témoins historiques publics du Core. Elle contrôle QPDF, les objets pypdf et le rendu Poppler à 144 DPI. Les correspondances d’occurrences dans [le vérificateur](verify.py) sont déclarées avant la lecture des résultats. Les différences attendues portent sur les relations des occurrences retirées. Les images des pages conservées ou copiées sont comparées aux pages du PDF source. L’option `--negative` construit un PDF structurellement valide dont un lien vise une autre page et exige que le contrôle relève l’erreur.

Depuis la racine, configurer Rust 1.90, les outils des [oracles publics](../QA-CORPUS-001/README.md#rejouer-depuis-la-racine) et leurs fontes. Dans le checkout DEV, `source .cache/PAGES-001/tasks/core-env.sh` configure ces outils et le cache Cargo. Exécuter avec un répertoire neuf et un venv contenant pypdf.

```bash
mkdir -p data/output/PAGES-001
run=$(mktemp -d "$PWD/data/output/PAGES-001/rejeu.XXXXXX")
export PDF_CORE_QA_DIR="$run"
(
  cd apps/desktop/src-tauri
  cargo test --locked -p pdf-core
)
python -B experiments/migration-native/PAGES-001/verify.py "$run" \
  --negative "$run/negative-target.pdf"
npm --prefix apps/web test -- --run src/NativeOrganizeApp.test.tsx
```

Le test web simule l’ouverture côté Tauri et exécute ensuite le parcours de l’interface dans jsdom. Le Core génère des copies de test dans le répertoire ignoré. Le contrôle par WebView réelle, le dialogue de publication et la recette du mainteneur relèvent des phases distinctes prévues au [mandat](../../../docs/migration-native/tickets/PAGES-001.md).

## Reprise Core du 30 décembre 2026

[Le générateur](compat_fixtures.py) crée sept PDF minimaux à partir d’objets
synthétiques. Il isole un lien URI direct et un arbre de noms JavaScript
résolu. Il combine le lien avec l’arbre résolu, puis avec deux références à
des entrées libres de xref, l’une dans l’arbre de noms et l’autre dans le
catalogue des signets. Une chaîne d’actions et une référence de vignette qui
désigne une page servent de cas négatifs. Le témoin de vignette positive
contient un flux image raster incorporé.

Exécuter les tests Core avec le répertoire de preuves neuf indiqué ci-dessus,
puis vérifier les exports de la reprise depuis la racine.

```bash
python -B experiments/migration-native/PAGES-001/verify_compat.py "$run"
```

[L’oracle](verify_compat.py) vérifie que les entrées de catalogue et les liens
directs restent identiques, que les occurrences dupliquées partagent le flux
image et que les nouvelles pages sont vierges. QPDF produit la référence
indépendante pour la rotation. Poppler compare les pixels à résolution
commune. Un lien modifié dans une copie structurellement valide doit être
détecté.
