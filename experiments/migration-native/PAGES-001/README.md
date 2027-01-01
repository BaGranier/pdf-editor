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

## Témoins de compatibilité Core

[Le générateur](compat_fixtures.py) crée quinze PDF minimaux à partir d’objets
synthétiques. Les témoins distinguent une référence libre, une entrée absente,
une entrée occupée illisible et un objet occupé dont la valeur est `null`. Deux
PDF à révisions incrémentales vérifient que l’état le plus récent prime. Les
cas avec lien URI direct couvrent aussi la copie sans page originale, les
destinations nommées, les libellés, l’action d’ouverture, un arbre JavaScript
résolu et une chaîne d’actions. Les deux témoins de vignette couvrent un flux
image raster incorporé et une référence qui désigne une page.

Exécuter les tests Core avec le répertoire de preuves neuf indiqué ci-dessus,
puis vérifier les exports de la reprise depuis la racine.

```bash
python -B experiments/migration-native/PAGES-001/verify_compat.py "$run"
```

[L’oracle](verify_compat.py) vérifie le retrait des références libres ciblées,
les autres relations du catalogue et les liens directs conservés ou copiés.
Il vérifie que les occurrences dupliquées partagent le flux image et que les
nouvelles pages sont vierges. QPDF identifie les entrées occupées et produit
la référence indépendante pour la rotation. Poppler compare les pixels à
résolution commune. L’oracle exige aussi la détection d’une modification URI
dans une seule des deux occurrences d’un lien dupliqué.

## Éditions par occurrence et texte de page

Après `cargo test --locked -p pdf-core` avec un `PDF_CORE_QA_DIR` absolu neuf,
utiliser le [vérificateur PAGES-001-REWORK-001](verify_rework.py) sur les PDF synthétiques.

```bash
python -B experiments/migration-native/PAGES-001/verify_rework.py "$PDF_CORE_QA_DIR"
```

Il vérifie avec pypdf strict, QPDF et Poppler les marqueurs par page, le texte
extrait après réouverture, les annotations et destinations légitimes et le
placement visible sur les quatre rotations. Il contrôle sa sensibilité avec le
PDF historique qui porte les ajouts en FreeText et un marqueur injecté dans le
texte extrait d’une autre page. Voir le [rapport](../../../docs/migration-native/tickets/PAGES-001-REWORK-001.md).
