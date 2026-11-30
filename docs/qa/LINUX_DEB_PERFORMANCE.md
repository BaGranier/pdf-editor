# LINUX-DEB-OPT-001 — État de la qualification

## Baseline et environnement

L’inspection du 30 novembre 2026 a commencé sur un clone propre à
`a747e31`. La branche locale `fix/linux-deb-performance-stability`
pointait déjà sur ce commit. Ce clone ne contient ni branche `main` ni
remote. `6880885`, le merge de BUILD-LINUX-001, sert de référence de code
pour les comparaisons possibles.

| Élément | Relevé |
| --- | --- |
| Système disponible | Debian 12 bookworm amd64, noyau hôte Ubuntu 6.8.0-151 |
| Ressources visibles | 12 CPU logiques, 4,70 Gio de RAM totale, 1,33 Gio disponibles au premier relevé, 3,41 Gio de swap dont 801 Mio utilisés |
| Affichage | Pas de session X11/Wayland, ni de périphérique DRM visible. DPI et accélération de la VM cible inconnus |
| Paquet | `dpkg-query -s pdf-editor` et `dpkg-query -L pdf-editor` confirment son absence. Aucun DEB disponible dans le clone |
| Dépendances verrouillées | Tauri 2.12.5, tauri-plugin-shell 2.3.5, PDF.js 6.2.108, PyMuPDF 1.26.3, pypdf 6.14.2 |
| Outils de recette source | Node 22.22.0, CPython 3.12.16. OCR intégré exercé avec les ressources eng/fra/osd épinglées et vérifiées. L’en-tête Tesseract associé à MuPDF 1.26.3 dans l’inventaire du dépôt indique 5.0.0-alpha et son SHA-256 correspond à l’empreinte attendue. WebKitGTK, GTK, JavaScriptCoreGTK et Tesseract système absents de l’environnement initial |

La [recette BUILD-LINUX-001](../getting-started/LINUX_DESKTOP.md) mentionne
un DEB 0.2.0 amd64 sous Ubuntu 22.04.5 avec WebKitGTK 2.50.4. Cette
recette historique ne permet pas d’identifier le paquet du signalement.

| Symptôme | Reproduction et preuve | Cause et fichiers | Sévérité |
| --- | --- | --- | --- |
| Échec d’export biffé | Deux fixtures synthétiques passent par le gestionnaire `POST /pdf/export/organize`. À `6880885`, chacune lève HTTP 422, « Biffage sécurisé refusé : contenu alternatif ou calque non qualifié. » La pile passe par `export_organize_pdf` → `export_organized_pdf` → `_check_redaction_source`. Les deux cas passent sur le code livré dans ce clone. | Faux positif confirmé sur le moteur source. Le contrôle précédent interprétait `BDC /ActualText` dans un commentaire ou une chaîne littérale comme du contenu alternatif. `app/main.py`, `app/redaction_forms.py`, `tests/test_secure_redaction.py`. Le rapprochement avec l’erreur du paquet utilisateur reste ouvert. | P0 |
| Texte absent | Le build frontend Linux produit le worker et les ressources CMap/polices standard. Le texte absent sous WebKitGTK reste à reproduire. | Les commits existants ajoutent les ressources à la distribution et ajustent la CSP Linux. Couche en défaut et rôle des polices/CSP restent à établir. | P1 |
| Mémoire élevée | Aucune mesure du viewer installé possible ici. | Le code Linux rend les miniatures proches du viewport et annule les tâches qui en sortent. PSS WebKitGTK, backing stores et rétention à mesurer. | P1 |
| OCR lent | Le mode source peut exercer le worker MuPDF et les ressources intégrées. Le coût du démarrage gelé et les pics du paquet restent à mesurer. | Le moteur gelé Linux groupe jusqu’à quatre pages après la première et revient au traitement par page en cas d’échec. Les pages texte sans image ni dessin à analyser évitent le worker. Le coût relatif du lancement et du traitement reste à qualifier sur la cible. | P1/P2 |

## Profilage OCR source

Médianes de trois essais alternés entre le code de référence `6880885` et
le code candidat `a747e31`. Le test appelle directement le handler
`/pdf/redaction/index`, consomme tout le flux NDJSON et utilise le vrai
worker MuPDF avec les mêmes ressources OCR dans les deux variantes. Sur le
candidat, le test force `app.main.use_batched_ocr` à renvoyer `True` pour
exercer la branche du sidecar Linux gelé depuis Python source.

| Scénario | Durée index avant → après | CPU parent + workers avant → après | Pic RSS parent avant → après | Lancements worker |
| --- | ---: | ---: | ---: | ---: |
| Scan 1 page | 0,270 → 0,271 s | 0,878 → 0,875 s | 107,7 → 107,7 Mio | 1 → 1 |
| Scan 10 pages | 2,656 → 1,398 s | 3,141 → 1,875 s | 107,6 → 107,7 Mio | 10 → 4 |
| Texte natif 10 pages | 0,009 → 0,009 s | 0,632 → 0,634 s | 94,8 → 94,9 Mio | 0 → 0 |

Sur ce scan de dix pages, la durée d’indexation baisse de 47 % et le temps
CPU cumulé de 40 %. Les réponses NDJSON normalisées sont identiques dans
les deux variantes, y compris les boîtes de chaque caractère. La fixture
répète une page synthétique simple. Les mesures incluent le démarrage du
worker Python source. L’échantillon du pic RSS des enfants retournait la
même valeur que celui du parent dans les cas avec worker. Il est donc
écarté comme mesure du pic propre au worker.

Pour reproduire la mesure source, extraire par `git archive` le répertoire
`services/pdf-engine/app` du commit de référence dans un dossier ignoré.
Installer l’environnement verrouillé du candidat et exécuter
`python -m scripts.prepare-ocr-resources` avec cet interpréteur depuis la
racine. Exporter `PDF_ENGINE_OCR_RUNTIME` vers le répertoire absolu
`services/pdf-engine/build/ocr`. Générer une page PyMuPDF de 360 × 240 pt
avec `REDACTION BENCHMARK` en Helvetica 20 pt en (30, 80). Pour le scan,
rasteriser à 200 dpi et insérer le PNG sur toute la page, puis répéter
l’opération sur une ou dix pages. Pour le cas natif, conserver le texte
vectoriel. Dans un processus Python neuf par essai, sélectionner la
version à l’aide de `PYTHONPATH`, appeler
`index_redaction_text(UploadFile(io.BytesIO(pdf)))` et consommer
`body_iterator`. Mesurer cette dernière opération avec `perf_counter`,
compter les appels à `app.redaction_index.capture_process`, comparer les
NDJSON et relever `getrusage` en fin de processus. La colonne CPU inclut
aussi les imports et la génération de la fixture.

## Mesures et recette à terminer sous Ubuntu 22.04

| Scénario du DEB | Avant | Après |
| --- | --- | --- |
| Repos 30 s et 2 min, PSS et RSS par processus | À mesurer | À mesurer |
| PDF 3 pages, zoom 50/100/150 %, navigation et recherche | À mesurer | À mesurer |
| PDF 50/250 pages et 3/8 documents, scroll et miniatures | À mesurer | À mesurer |
| Cinq cycles ouverture/fermeture, PSS après repos | À mesurer | À mesurer |
| OCR 1/10 pages, PSS, CPU et latence | À mesurer | À mesurer |
| Export biffé et réouverture | À mesurer | À mesurer |

- Sur la VM cible, conserver les deux DEB et leurs SHA-256, relever les
  versions par `dpkg-query` et noter RAM/vCPU/swap, X11/Wayland, résolution,
  DPI et accélération. Comparer l’ancien et le nouveau paquet sur la même
  VM avec profil de recette, lancement depuis le menu et fixtures
  identiques. Contrôler le contenu et les dépendances avec
  `dpkg-deb --info` et `dpkg-deb --contents`.
- Utiliser `pdf-native-text.pdf`, `conversion-scan-french.pdf`,
  `conversion-mixed.pdf`, `pdf-landscape-portrait.pdf` et
  `pdf-multipage-250.pdf`. Utiliser des copies avec espaces et accents.
  Pour 10 et 50 pages, composer des variantes synthétiques dans un dossier
  ignoré. Relever le PSS pour le shell, chaque WebKit, le sidecar et ses
  workers à partir de `/proc/<pid>/smaps_rollup`. Additionner uniquement les
  PSS. Suivre les pics RSS par processus et leur temps CPU entre les
  mêmes points de départ et de fin. Répéter chaque série trois fois.
- Si un texte manque, comparer extraction PyMuPDF, page dans un lecteur
  PDF Linux et dans les deux navigateurs, puis canvas, sélection
  et texte ajouté dans le DEB aux trois zooms. Contrôler aussi le PDF
  exporté dans un lecteur indépendant. Relever les erreurs JS et HTTP
  avec données structurelles seules.
- Biffer des marqueurs synthétiques dans les PDF natif, scanné, mixte,
  tourné et annoté. Contrôler extraction, flux et OCR de la sortie,
  conservation des témoins, puis réouverture. Provoquer un refus
  d’écriture sur une copie et vérifier le hash de la source et la
  conservation du brouillon. Fermer l’application et vérifier
  disparition du sidecar, de ses workers et du port.
- Windows, sur VM propre avec l’installateur Windows habituel, exécuter le
  même parcours ouverture, zoom, recherche, OCR, biffage, export et
  réouverture. Contrôler l’intégrité des originaux, l’arrêt du moteur et
  relever les latences de base. Vérifier également la désinstallation.

## Portée du diff et sécurité

- Linux via configuration et drapeaux existants. Le delta de BUILD-LINUX-001
  comprend `tauri.package-linux.conf.json`, les branches
  `VITE_LINUX_DESKTOP` de `App.tsx`, `vite.config.ts` et
  `pdf/documentLoading.ts`, ainsi que le groupement OCR conditionné à
  Linux gelé dans `app/redaction_index.py`.
- Composants communs. La mise à jour du chargement dans
  `pdf/documentLifecycle.ts`, le paramètre optionnel de
  `viewer/useDevicePixelRatio.ts`, le contrôle PDF dans
  `app/redaction_forms.py` et les routes de `app/main.py` sont couverts
  par les suites existantes. Cette intervention ajoute une variante de
  `tests/test_redaction_index.py` qui exige le lot réel puis réindexe le
  PDF biffé. Le scénario Chromium de zoom a été aligné sur la borne de 25 % introduite par `aa0089f`, déjà comprise dans BUILD-LINUX-001. Il contrôle aussi le passage à 50 %. Aucun fichier applicatif ou Windows-only modifié ici.
- Les suites de biffage couvrent extraction, flux décodés, pixels des
  scans, annotations hors zone, géométrie et anciennes révisions. Le
  nouveau test conserve le texte témoin `PUBLIC` et vérifie l’absence du
  marqueur ciblé dans les couches OCR et native du résultat. Le PDF est
  réécrit intégralement. La garantie porte sur les zones et sources
  qualifiées. Métadonnées et contenu hors zone restent à contrôler
  séparément. Les pièces jointes, calques, formulaires et certains
  objets complexes entraînent un refus selon le contrôle existant.

## Packaging

La première tentative sur Debian s’est arrêtée au précontrôle. Le commit
`62f2440` a ensuite été compilé avec la même commande
`npm --prefix apps/desktop run desktop:build:linux -- --deb-only`
dans une base Ubuntu 22.04.5 amd64 isolée sous Bubblewrap.
Versions de build et de recette locale : glibc 2.35, WebKitGTK 2.50.4,
Rust 1.100.1, Node 22.22.0 et CPython 3.11.16.

- Artefact ignoré par Git : `data/output/linux-release/PDF Editor_0.2.0_amd64.deb`.
- Métadonnées DEB : `pdf-editor` 0.2.0 amd64, 79 027 606 octets.
- SHA-256 : `ee63b39a53522020f322d0ced18027e8c85e089767de75dc3f3e83fba43878d2`.
- Installation APT et vérification `dpkg --verify` réussies dans cette base.
  Aucune dépendance ELF manquante sur les deux exécutables. Le shell requiert
  au maximum GLIBC 2.34 et le lanceur du sidecar GLIBC 2.14.
- L’entrée `.desktop` installée a ouvert la fenêtre sous Xvfb et le sidecar
  a démarré. Le moteur installé a réussi les vérifications HTTP, DOCX,
  OCR sur trois pages et export biffé, avec contrôle du texte et des flux
  décodés du résultat.

Il s’agit d’une installation neuve dans l’environnement isolé. La mise à
niveau depuis l’ancien paquet, la recette graphique complète et le profilage
sur la VM cible restent ouverts. Windows — non exécuté, VM Windows indisponible.

## Tests exécutés le 30 novembre 2026

| Commande ou campagne | Résultat sur Debian 12 |
| --- | --- |
| `npm run test:run` | 449 réussis sur 83 fichiers |
| `npm run lint`, `npm run typecheck:e2e`, `npm run build`, `VITE_LINUX_DESKTOP=1 npm run build` | Réussis. La variante Linux a émis CMaps, polices standard et worker PDF.js |
| `ruff check .` | Réussi |
| `pytest -q -m 'not docx_real_document and not docx_cover_page' --ignore=tests/test_docx_corteva_regression.py -k 'not (reference_docx_corpus and (expected_texts1 or expected_texts2)) and not auto_ocr_converts_a_scan_and_mixed_pdf'` | 531 réussis, 17 ignorés, 6 désélectionnés. Les quatre cas de conversion OCR désélectionnés ici ont été repris séparément avec le runtime OCR intégré. Les jeux DOCX privés ou non qualifiés comme synthétiques ont été écartés |
| `pytest -q tests/test_conversion.py -k 'reference_docx_corpus or auto_ocr_converts_a_scan_and_mixed_pdf'`, runtime OCR intégré | 8 réussis. Les quatre échecs du premier essai sans Tesseract système sont couverts ici |
| `pytest -q tests/test_redaction_index.py tests/test_secure_redaction.py`, runtime OCR intégré | 37 réussis après la dernière modification. Inclut OCR et OCR du PDF exporté |
| `pytest -q tests/test_ocr_orientation.py tests/test_ocr_runtime.py tests/test_redaction_index.py`, runtime OCR intégré avant ajout du cas lot | 26 réussis, 8 ignorés |
| `npm run desktop:check:static` / `npm run desktop:check` | Vérification statique réussie, 4 tests moteur desktop réussis. Vérification complète arrêtée par l’absence de Cargo |
| `playwright test --project=chromium redaction-stamps.spec.ts search-watermark.spec.ts desktop-recipe.spec.ts` | 10 réussis. Parcours web avec recherche, historique, annotations, texte ajouté, PDF de 250 pages, OCR et exports vérifiés |
| `VITE_LINUX_DESKTOP=1 playwright test --project=chromium pdf-search.spec.ts viewer-modes.spec.ts viewer-page-transition.spec.ts zoom-and-scroll.spec.ts organize-pages.spec.ts pdf-opening.spec.ts` | 13 réussis après correction du test de zoom. Le premier essai avait 12 réussites et une assertion obsolète à 50 % |
| `playwright test --project=chromium zoom-and-scroll.spec.ts` | 3 réussis après correction, avec la configuration web standard |
| Playwright Firefox sur les trois spécifications de biffage et d’export | Parcours non vérifiés. Les essais se terminent au démarrage du navigateur. Le test d’une page minimale échoue également sur `Sandbox: chroot: EPERM` |
| DEB Ubuntu et installateur Windows sur leurs VM cibles | Parcours installés non exécutés sur ces VM. Le smoke du DEB en environnement Ubuntu isolé figure ci-dessus |

Le runtime OCR intégré était activé pour les suites ciblées afin que la
campagne standard conserve le comportement de développement attendu par
ses mocks. L’activer globalement dans toute la suite entraîne des échecs
de ces mocks. Les bibliothèques et polices de Chromium ont été extraites
dans des dossiers ignorés du dépôt. Aucun paquet système installé pour
cette recette. Les premiers essais Chromium ne démarraient pas
correctement dans ce profil minimal. La campagne a été rejouée après
configuration des bibliothèques et de Fontconfig.

La référence pour les essais navigateur est le code source de production
partagé. La validation du rendu WebKitGTK et le profil de lancement natif
restent des critères bloquants pour la distribution.
