# ARCH-001 · Mesure isolée Linux

Depuis la racine du worktree, Python ≥3.11 avec les dépendances verrouillées du service et Node 22.22.0. Les scripts ne lisent que les fixtures synthétiques suivies ou créées en mémoire. Réserver la sortie ignorée du script historique dans un worktree neuf.

```bash
uv sync --locked --project services/pdf-engine
npm --prefix apps/web ci
uv run --no-sync --project services/pdf-engine python experiments/migration-native/baseline.py
uv run --no-sync --project services/pdf-engine python scripts/measure-editor-export.py
node --expose-gc --experimental-strip-types scripts/measure-native-open.mjs binary apps/web/e2e/fixtures/{pdf-small-1-page,conversion-scan,pdf-multipage-250,redaction-stamps}.pdf
```

Dans l’ordre, stdout de référence dans [http.txt](http.txt), [profiles.json](profiles.json) et [open.jsonl](open.jsonl). Utiliser un autre fichier pour chaque nouvelle mesure. Le serveur réel se lie sur loopback, port 0, avec jeton éphémère et répertoires propres sous data/output. Exécuter sur machine de test sans données privées. Les requêtes créent une connexion par appel. Le serveur doit émettre sa ligne de disponibilité, encadrer le script par un timeout externe en automatisation. Lecture RSS via /proc, CPU cumulé des enfants terminés. Les contrôles de réouverture ne qualifient pas la confidentialité. Le script Node simule la livraison du tampon. Aucun de ces outils ne doit entrer dans un installateur ni être promu en code produit.

## Mesures complémentaires

[ocr.json](ocr.json) est la sortie de ces commandes (accès nécessaire au dépôt des modèles épinglés pour leur préparation seulement).

```bash
uv run --no-sync --project services/pdf-engine python -m scripts.prepare-ocr-resources
uv run --no-sync --project services/pdf-engine python scripts/measure-ocr-orientation.py
```

[stress.jsonl](stress.jsonl) concerne un cas synthétique dérivé du protocole ARCH-005. Sur un répertoire de résultats neuf, sans arch001-stress.pdf préexistant, exécuter depuis la racine du worktree.

```bash
uv run --no-sync --project services/pdf-engine python - <<'PY'
import random,pymupdf as m
r=random.Random(5)
with m.open("apps/web/e2e/fixtures/pdf-multipage-250.pdf") as d:
    for p in list(d)[:17]:
        p.insert_image(p.rect,pixmap=m.Pixmap(m.csRGB,1024,1024,r.randbytes(1024*1024*3),False))
    d.save("data/output/arch001-stress.pdf",no_new_id=True)
PY
node --expose-gc --experimental-strip-types scripts/measure-native-open.mjs binary data/output/arch001-stress.pdf
```

[browser.json](browser.json) retient uniquement les durées en ms de operationMetrics dans les pièces qa-diagnostics et le relevé presentation-frames des deux campagnes Chromium. Voir [commandes et conditions](../../docs/migration-native/BENCHMARKS.md). Sauvegarder le results.json de chaque campagne avant la suivante, puis décoder le champ body en base64 dans les attachments de chaque résultat. Pour la première campagne ne retenir que la présentation.
