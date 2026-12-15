# Dépendances et remplacement du runtime

Source primaire [lock uv](../../services/pdf-engine/uv.lock), projet [pyproject](../../services/pdf-engine/pyproject.toml). Contrôle reproductible depuis la racine par `python -c 'import tomllib; print([(p["name"],p["version"]) for p in tomllib.load(open("services/pdf-engine/uv.lock","rb"))["package"]])'`. 29 entrées incluant le projet, 7 dépendances directes, 16 autres de la fermeture production toutes plateformes et extras compris, 5 réservées au développement. Les conditions de plateforme empêchent d’assimiler cette liste au contenu d’un exécutable. Aucun paquet déclaré obsolète sur le seul critère de non-import direct.

| Paquet et version | Usage vérifié ou statut | Sortie du produit et preuve |
|---|---|---|
| pdf-engine 0.1.0 | projet local, serveur et workers | MIG-802, MIG-803 référence QA séparée |
| fastapi 0.115.6 | direct, 13 routes et erreurs | MIG-011, MIG-012 commandes et façade |
| pymupdf 1.26.3 | direct, import fitz, écriture, graphisme, rendu, OCR et conversions | MIG-006, MIG-010 et lots 01–05, Rust + MuPDF C sous conditions |
| pypdf 6.14.2 | direct, lecteur/écrivain, formulaires, liens, ContentStream, contrôle pages OCR | MIG-103, MIG-104, MIG-303, MIG-405, MIG-501 objets et validation indépendants |
| python-docx 1.2.0 | direct, modes DOCX et styles | MIG-018, MIG-505, MIG-506 OOXML natif |
| pydantic 2.10.4 | direct, modèles, alias, SecretStr, contraintes | MIG-005, MIG-010 types générés et validation métier |
| python-multipart 0.0.32 | direct, parser des uploads | MIG-011, MIG-012 trames et segments |
| uvicorn 0.34.0 | direct standard, serveur ASGI et readiness | MIG-012, MIG-802 processus supervisé |
| starlette 0.41.3 | FastAPI, réponses, middleware, fin de transfert | MIG-012, MIG-107 protocole et nettoyage |
| anyio 4.14.1 | Starlette, exécution asynchrone | MIG-012, MIG-601 file et annulation |
| idna 3.18 | anyio, noms réseau | MIG-802 fin du serveur, contrôler séparément les URI MIG-104 |
| annotated-types 0.7.0 | Pydantic, contraintes | MIG-005 validation |
| pydantic-core 2.27.2 | extension native de validation liée à Python | MIG-010 retirer même si compilée |
| typing-extensions 4.16.0 | typage partagé FastAPI/Pydantic/anyio/docx | MIG-803 QA seulement |
| lxml 6.1.1 | python-docx, extension XML et bibliothèques liées | MIG-018, MIG-505 writer XML natif et inventaire |
| click 8.4.2 | CLI uvicorn | MIG-802 N/A en IPC |
| h11 0.16.0 | serveur HTTP | MIG-802 N/A en IPC |
| colorama 0.4.6 | click et extra standard Windows, également pytest | MIG-803 QA seulement |
| httptools 0.8.0 | extra standard, parser HTTP possible | MIG-802 aucun parseur HTTP requis |
| python-dotenv 1.2.2 | extra standard, lecture env non demandée par le lancement observé | MIG-802 configuration shell bornée |
| pyyaml 6.0.3 | extra standard, configuration optionnelle | MIG-802 pas de config serveur |
| uvloop 0.22.1 | extra standard, selon OS et interpréteur | MIG-601, MIG-802 boucle remplacée |
| watchfiles 1.2.0 | extra standard, reload désactivé desktop | MIG-803 absent du produit |
| websockets 16.0 | extra standard, ws none avec jeton, aucune route WS | MIG-802 absent du produit |
| pytest 8.3.4, ruff 0.8.4 | dev directs, tests et analyse | MIG-013, MIG-803 conserver en QA |
| iniconfig 2.3.0, packaging 26.2, pluggy 1.6.0 | transitifs pytest dans ce lock | MIG-803 conserver côté QA |

## Hors lock et chemins de remplacement

- CPython, stdlib (notamment asyncio, subprocess, tempfile, pathlib, hashlib, secrets, zipfile, html, unicodedata, json, shutil et os), extensions du wheel et runtime gelé. Remplacer aussi traitement Unicode, échappement, ZIP, nettoyage et supervision. Vérifier l’absence du chargeur, archives, extensions .pyd/.so Python, workers cachés, scripts et appels PATH, via MIG-704, MIG-802, MIG-809. PyInstaller, uv et hooks de build restent distincts des dépendances analysées par uv.lock.
- `scripts/prepare-ocr-resources.py` fixe tessdata_fast eng/fra/osd et manifest. MuPDF C, Tesseract et Leptonica intégrés au chemin gelé. Ligne système distincte OCRmyPDF, Ghostscript et tesseract pour dev selon installation. Remplacer le premier et sa chaîne de production, conserver modèles et moteur OCR uniquement après audit MIG-017, MIG-501. Pas de fallback vers un Python système.
- QPDF CLI et Poppler contrôlent les PDF, LibreOffice rend les DOCX hors application. Leur maintien comme oracles indépendants ne rend pas leur livraison nécessaire. Tests privés DOCX exclus. Les bibliothèques natives embarquées, CRT, polices et modèles relèvent de [LICENSE_REVIEW](LICENSE_REVIEW.md). Ne pas confondre les 23 dépendances d’environnement de production avec tous les binaires effectivement distribués.
- TypeScript et shell conservés. Graphe npm et Cargo transitif faisant foi dans les locks et inventaires de build réels, à requalifier par MIG-001 et MIG-704. Aucun retrait du plugin shell par présomption, vérifier open_pdf_web_link et usages après MIG-802.
