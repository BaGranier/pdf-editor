# Référence mesurée avant migration

Application identique à `6f7ad881c9c6084d225e5a1d19b5435e306035b5`. Mesures du 15 décembre 2026 dans le worktree isolé. Debian 12 x86_64, noyau 6.6.87.2-microsoft-standard-WSL2, i7-1255U, cgroup cpu.max « max 100000 », memory.max « max ». Ces valeurs ne garantissent pas des ressources dédiées. Python 3.12.15, uv 0.13.5, PyMuPDF 1.26.3, pypdf 6.14.2, Node 22.22.0, versions [des locks](AUDIT_CURRENT_STACK.md). Charge non contrôlée, des préparations de dépendances ont pu se recouvrir. Aucune mesure Rust native. Protocole et sorties brutes dans [experiments](../../experiments/migration-native/README.md).

## Service Python réel sur loopback

`uv sync --locked --project services/pdf-engine` (0, 29 résolus, 27 vérifiés), puis baseline.py selon le lien ci-dessus, code 0. Mode app.desktop_server non gelé, jeton éphémère, port 0. 7 processus et répertoires neufs, de spawn au premier /health réussi incluant imports et attente de readiness, **1 333,86 ms médiane, 1 779,19 ms p95**. Cache système non vidé. Au septième démarrage, 94 180 Kio RSS après health. Sur ce dernier serveur réutilisé, 2 chauffes puis 20 mesures séquentielles par opération, p95 au rang supérieur ceil(0,95n), connexion HTTP neuve, multipart préparé avant chronomètre. Temps jusqu’au corps complet, inclut HTTP, décodage serveur, calcul, sous-processus éventuel et retour, exclut contrôle client postérieur et écriture par Tauri.

| Cas [bruts](../../experiments/migration-native/http.txt) | Médiane ms | p95 ms | RSS pic / fin Kio |
|---|---:|---:|---:|
| health | 1,36 | 2,98 | 94 180 / 94 180 |
| spans page 1 | 2,56 | 3,36 | 98 020 / 98 020 |
| composer 1 page | 2,93 | 4,14 | 98 148 / 98 148 |
| composer 250 pages | 40,12 | 76,50 | 111 972 / 111 972 |
| filigrane | 20,34 | 22,81 | 120 164 / 120 164 |
| biffage avec worker | 1 311,28 | 1 624,04 | 227 564 / 120 164 |
| TXT sans OCR avec worker | 967,34 | 1 065,52 | 218 380 / 120 164 |

pdf-small-1-page (491 octets), pdf-multipage-250 (46 399), conversion-simple-text (1 260), PDF généré de 400 × 400 points avec un témoin textuel (683) pour spans, filigrane Helvetica −45° opacité 0,25 et une zone de biffage. Plans v2 sans exportOptions. Le pic observé de 4 509,795 ms pour le biffage n’est pas éliminé. RSS somme serveur et descendants par /proc toutes les 10 ms, y compris chauffe, fin après 100 ms. Double compte les pages partagées, manque les pics brefs. CPU enfants cumulés pour l’ensemble 61,140 s utilisateur et 4,707 s système via RUSAGE_CHILDREN. Ni shell ni WebView dans cette mesure. Ne pas soustraire la médiane de health pour en déduire un temps de calcul.

## Calcul, transport et rendu séparés

- [Profils](../../experiments/migration-native/profiles.json), `scripts/measure-editor-export.py` code 0. Une exécution par couple, appel direct Python et validation du nombre de pages et du texte témoin hors chronomètre, pic de processus 176 596 Kio. Maximum/équilibré/réduit en ms, vecteur 1,83 / 1,36 / 1,15, image 93,47 / 56,27 / 28,20, mixte 87,85 / 49,79 / 30,61, dix placements d’un asset 173,61 / 383,51 / 395,68. RGB aléatoire 1 200², seed 41. Sorties du dernier cas 4 326 005 / 190 663 / 16 765 octets. Les valeurs sont exploratoires.
- [Adaptateur Node](../../experiments/migration-native/open.jsonl) et [stress](../../experiments/migration-native/stress.jsonl), codes 0. 2 chauffes et 10 répétitions, GC avant essai, SHA et nom contrôlés. Copie ArrayBuffer simulée jusqu’au File JS, ni IPC réel ni affichage. 491 octets 0,089 ms, scan 28 104 octets 0,093 ms, 250 pages légères 0,093 ms, redaction-stamps 1 209 octets 0,070 ms. 250 pages enrichies de 17 images RGB déterministes de 1 024², 53 524 372 octets, **59,73 ms** et delta médian heapUsed + arrayBuffers **102,10 Mio**. Ce dernier chiffre ne mesure pas la RAM totale.
- [Chromium](../../experiments/migration-native/browser.json) Headless Shell 151.0.7922.34, Vite dev et backend locaux 5173/8000, un worker, nouveaux contextes, caches OS non purgés. Sept répétitions intercalées par Playwright, p95 = maximum pour n=7. Navigation jusqu’à openApp 511,63 / 1 241,90 ms, ouverture jusqu’à onglet/région/première page visible 292,14 / 305,72 ms (pdf-small-5-pages, 1 216 octets), huit onglets successifs du même petit fichier 1 784,68 / 1 829,48 ms. Pas de garantie de dernière peinture. Sur editor-slides-20, 9 611 octets, une traversée 1 432,59 ms, 62 observations, zéro frame vide ou monochrome, maximum deux canvases. Pas d’oracle de confidentialité sur ces images.
- [OCR intégré](../../experiments/migration-native/ocr.json) modèles eng/fra/osd préparés et hachés, commandes du [protocole](../../experiments/migration-native/README.md) sorties 0. 11 cas, un processus Python isolé par cas avec PATH vide, fra+eng force-ocr. Temps interne hors imports, un essai par configuration. Scan droit 405 ms, CPU 406 ms, pic 95 764 480 octets. Trois pages 1 101 ms, CPU 1 096 ms, pic 109 576 192 octets. Témoin absent sur les trois orientations non corrigées et retrouvé sur les trois corrections manuelles. Aucun taux de reconnaissance général déduit.

## Contrôles réellement exécutés

Depuis apps/web après `npm --prefix apps/web ci --no-audit --no-fund --fetch-retries=1` depuis la racine (0). `npm test -- --run --maxWorkers=2` (0, 455/455, 84 fichiers), `npm run lint`, `npm run typecheck`, `npm run typecheck:e2e`, `npm run build` (chacun 0, avertissement taille du bundle). `du -sb apps/web/dist` donne 14 153 238 octets, pas une taille installateur. binaire local Playwright car npx absent (127). Première tentative en cours d’extraction des bibliothèques Chromium, 3 lancements en échec, 2 réussites, exit 1. Dépendances Debian téléchargées et extraites sous cache local sans installation système, LD_LIBRARY_PATH et FONTCONFIG_FILE locaux et fontes Liberation. Relance après préparation complète, 0 pour les deux commandes, 5/5 puis 21/21. Preuves locales test-results/results.json remplacées entre campagnes, durées conservées ci-dessus.

```bash
node_modules/.bin/playwright test --project=chromium --workers=1 --timeout=120000 application-startup.spec.ts search-watermark.spec.ts redaction-stamps.spec.ts editor-export-presentation.spec.ts --grep 'QA-E2E-001|search redaction watermark|redaction stays pending|two pages, history|EXPORT-PRESENTATION-003-4'
node_modules/.bin/playwright test --project=chromium --workers=1 --repeat-each=7 --timeout=120000 application-startup.spec.ts pdf-opening.spec.ts --grep 'QA-E2E-001|QA-E2E-002|huit|8 documents'
```

Depuis services/pdf-engine, commandes Bash. Journaux locaux ignorés à la racine du worktree .cache/pytest.log, extra.log et conv.log. Résultats non additifs.

```bash
uv run --no-sync pytest -q tests/{test_watermark_export,test_stamp_export,test_secure_redaction,test_tagged_redaction_copy,test_redaction_index,test_redaction_search,test_editor_export_profiles,test_forms,test_export_organize,test_passwords,test_native_text_edit,test_pdf_links,test_shape_export}.py
uv run --no-sync pytest -q -rs tests/{test_ocr,test_ocr_orientation,test_ocr_runtime,test_conversion,test_conversion_filenames,test_docx_headers_footers,test_docx_logical_lines,test_docx_paragraph_geometry}.py
PDF_ENGINE_OCR_RUNTIME="$PWD/build/ocr" uv run --no-sync pytest -q -rs tests/test_conversion.py tests/test_conversion_filenames.py
```

1. Exit 0, 222 réussites et 4 ignorés, 5 avertissements SWIG. Relance identique avec -rs après préparation des modèles, même résultat (.cache/pytest2.log). Au moment de la série les deux vérifications indépendantes AES optionnelle et qpdf manquent, les deux cas OCR de l’index demandent un runtime actif. Relance ciblée avec PDF_ENGINE_OCR_RUNTIME="$PWD/build/ocr" uv run --no-sync pytest -q -rs tests/test_redaction_index.py, 9 réussites, exit 0 (.cache/idx.log). Après extraction locale de qpdf 11.3.0 et de ses bibliothèques Debian dans le cache, relance de `uv run --no-sync pytest -q -rs tests/test_editor_export_profiles.py::test_aes_with_independent_qpdf`, 1 réussite (0, .cache/qpdf.log). Le lecteur pypdf avec cryptography reste non exécuté.
2. **FAIL**, exit 1, 156 réussites, 4 échecs et 13 ignorés. Tesseract système absent dans les scénarios scan/mixte de test_reference_docx_corpus_is_openable_and_contains_expected_content et test_auto_ocr_converts_a_scan_and_mixed_pdf. Ignorés liés à OCRmyPDF, chaîne système ou LibreOffice.
3. Profil embarqué configuré explicitement, exit 0, 55 réussites incluant les quatre cas. Le profil système reste non qualifié, MIG-002, MIG-017, MIG-502. `uv run --no-sync --project services/pdf-engine ruff check experiments/migration-native` depuis la racine, exit 0.

## Budget provisoire et mesures bloquantes

Aucun paquet disponible ici, aucun runner Windows/macOS ou GUI Tauri. Rust/Cargo/clang absents du PATH. Firefox, suite Playwright complète, Pytest intégral et régressions privées, build Tauri, IPC réel, tests de prototype natif, GPU, mémoire de l’arbre desktop et installation **NOT_RUN ou BLOCKED**. Les données [ARCH-005](../architecture/RUST_MIGRATION.md) et [Linux](../qa/LINUX_DEB_PERFORMANCE.md) ne remplacent pas ces mesures. MIG-002 bloque les modifications applicatives, MIG-007 le transport et MIG-609 la bascule.

Proposition à ratifier, aucune promesse de gain. Pour triage initial sur même hôte, viser une médiane ≤ p95 historique du même cas, par exemple ≤22,81 ms pour le filigrane et ≤1 624,04 ms pour la copie biffée. La dispersion de 250 pages ou du démarrage interdit d’en faire une marge durable. Pour la décision, refaire deux séries historiques A/A puis A/B et B/A, au moins 30 observations chaudes et 20 démarrages neufs par variante, trois campagnes. Rapporter médiane, p95 par rang, maximum et dispersion inter-séries. Avant toute observation du candidat, consigner par opération, OS, statistique et profil un plafond d’instabilité de l’hôte et une marge métier ratifiée. Rejeter une campagne A/A hors plafond. Comparer à référence plus marge, sans élargir automatiquement la marge en fonction du bruit constaté. Conserver les séries brutes, maxima et refus. Même règle pour mémoire stabilisée et pic. Aucune tolérance sur atteinte à l’intégrité.

Épingler OS, matériel, énergie, affichage, accélération, langue, fonts, versions, paquet, fichier, seed, ordre et état du cache. Mesurer première frame complète, navigation, composition, sauvegarde durable, OCR et conversions, y compris échec et annulation. Capturer horloge monotone par étape, CPU par processus, RSS/PSS Linux, working set et private bytes Windows, empreinte mémoire macOS, arbre complet dont WebView/GPU, repos après 30 s, évolution sur plusieurs cycles, poids installé et compressé. Tester limites autour de 25 et 50 Mio, 250 pages et 8 onglets. Les trois derniers sont des **avertissements** dans documentLifecycle.ts. Aucun relèvement du plafond Save de 25 Mio sans nouvelle qualification.

## Rapprochement avant décision

MIG-002 réserve chaque hôte séparément et identifie les références réellement comparables. MIG-007 mesure avec l’opération de MIG-006, puis le coordinateur rejoue avec MIG-017 la latence d’une lecture derrière OCR avant la décision de processus. Les coûts du témoin MIG-020 restent exploratoires. Distinguer attente, transfert, calcul, fermeture, première peinture stable, synchronisation durable et reprise. MIG-603 et MIG-609 combinent OCR, index, sauvegarde et fermeture sur 1/8/9 documents. MIG-902 réémet les séries sur la candidate exacte. Ni médiane globale ni compensation entre profils. Approuver séparément JPEG et OCR (taux d’erreur caractères/mots et boîtes) et DOCX (ordre, édition, structure et rendu).
