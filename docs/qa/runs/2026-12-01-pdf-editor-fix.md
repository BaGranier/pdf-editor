# PDF-EDITOR-FIX-2026-12-01

## Inventaire

Le dépôt visible est `/workspace`. Au départ, `main` et
`agent/20261130T144635477667Z` pointaient vers `e2a7863` et le checkout
était propre. Le seul worktree Git est `/workspace`, sur la branche de
session. Aucun dépôt principal distinct ni répertoire `.agent` n’est
visible dans le dépôt. `.cache/jammy-build/root/build` est une copie de
compilation sans métadonnées Git. La base Ubuntu 24.04 de recette est
isolée dans `.cache/noble-qa`. Aucun workspace obsolète n’a été identifié.

`data/input` contient uniquement `.gitkeep`. La recette ne peut établir ni
l’extension de `jbl`, ni l’objet responsable du refus sur ce document.
L’hôte accessible est Debian 12 x86_64, sans session graphique, sans
`sudo` et sans paquet `pdf-editor` installé. Le paquet 0.2.0 existait dans
`data/output/linux-release` et dans le système Ubuntu 22.04 de compilation.

## Résultats

- Paramètres. Le bouton de réinitialisation reprend la roue dentée de
  `ToolbarIcon`, la classe destructive et les couleurs de thème existantes.
  Les recettes ont vérifié l’annulation de la confirmation et la
  conservation du document. La confirmation positive est couverte par Vitest.
- Navigation. Changer de groupe d’outils, d’onglet de document ou de volet
  latéral quitte Organiser et purge sa sélection. Le plan, les rotations,
  l’état dirty et l’historique continuent de servir au viewer Lecture.
  Les tests vérifient le retour immédiat dans Organiser, les miniatures et
  l’absence de requête d’export pendant la navigation.
- Biffage. Au commit `e2a7863`, une requête d’export avec une zone sur une page
  exclue du plan aboutit et omet la zone. Le backend rejette maintenant le
  plan par un 422 avant d’écrire. L’interface exige l’en-tête
  `X-Pdf-Secure-Redaction: verified` après application, réécriture et contrôle.
  Rust relit et compare les octets de la destination pour une copie biffée.
  Une révision plus récente du brouillon reste dirty et l’interface le
  signale. L’incident intermittent signalé reste non reproduit sur les
  parcours normaux exécutés.
- Qualification. Le moteur conserve le refus des calques et contenus
  alternatifs. Un PDF synthétique avec un OCG masqué déclenche
  `rule=object marker=/OCProperties xref=1`. Une autre fixture avec
  `/Span << /ActualText (...) >> BDC` déclenche le refus du flux avec
  `marker=/ActualText`. Les marqueurs textuels situés dans les commentaires
  et chaînes littérales restent couverts. Les logs de qualification
  contiennent règle, marqueur et numéro d’objet, sans nom de fichier ni texte.
- Crashs. Aucun arrêt inattendu du shell, des processus WebKit ou du sidecar
  pendant les scénarios synthétiques et la période échantillonnée. Aucun
  incrément d’`oom_kill` dans le cgroup visible. Le journal utilisateur et les
  coredumps de la session signalée sont indisponibles. L’accès au journal
  kernel est refusé. Aucun correctif de crash ni changement de protection
  graphique. Les avertissements EGL/DRI3 et portail proviennent du profil
  Xvfb et ne permettent pas d’attribuer le crash signalé.
  La session Noble est restée ouverte 5 min 21 s. Sur 13 échantillons
  en 120 s pendant les interactions, le maximum RSS du renderer était
  de 763 Mio, celui du shell 171 Mio et celui du processus Python 111 Mio.
  Ces maxima RSS par processus incluent des pages partagées. Les trois
  relances qui ont suivi se sont terminées avec un code 0 et un port fermé.

## Matrice

| Scénario | Web | DEB Ubuntu 24.04.5 isolé | Windows desktop |
| --- | --- | --- | --- |
| Réinitialisation, roue rouge, thèmes clair et sombre | Vitest et Chromium | Contrôlé dans l’interface, annulation confirmée | Validation native requise |
| Organiser → autre onglet → Lecture | Vitest et Chromium | Passage Pages → Texte, viewer revenu en Lecture | Validation native requise |
| Biffage puis réouverture sur disque | Pytest, Chromium, réouverture dans un profil neuf | Recherche native et OCR, copies distinctes avec espaces et accents, vérification Poppler/Tesseract, redémarrages | Validation native requise |
| Recherche sur `jbl` | Fixture indisponible | Fixture indisponible | Validation native requise |
| OCG et représentation alternative | Refus Pytest | OCG refusé dans l’interface, contenu alternatif refusé par le moteur installé | Validation native requise |
| Erreur ou absence de confirmation de biffage | Pytest, Vitest et Chromium | Choix de la source comme destination refusé, source identique et brouillon visible | Validation native requise |
| Stabilité | Sans objet pour Tauri | Xvfb/Openbox à 1440 × 960, multionglets, zoom, OCR, exports, fermetures et relances | Sans objet pour le signalement Linux |

Vérifications de sécurité. Les pages témoins incluent du texte natif, une
image scannée et des termes fictifs distincts. Les biffages manuels,
la recherche, le texte ajouté, les rotations et les niveaux de zoom
50/100/150 % ont été couverts entre les campagnes web et natives. Le PDF
après réouverture affiche les zones noires et conserve les termes témoins.
Les contrôles ont vérifié l’extraction Poppler, la reconnaissance Tesseract
du rendu, les pixels, le remplacement du flux d’image et l’absence de
termes dans les objets et flux décodés. Les sources sont identiques octet
pour octet. PyMuPDF 1.26.3 applique `add_redact_annot(cross_out=False)`,
`apply_redactions` avec remplacement des pixels, suppression des tracés
touchés et suppression du texte, puis une réécriture intégrale avec
`garbage=2, clean=True, deflate=True, incremental=False`. Les tests
incluent les anciennes révisions, les Form XObjects, les annotations et
les PDF à calques refusés. Les zones hors biffage et les métadonnées
restent hors garantie. [API PyMuPDF](https://pymupdf.readthedocs.io/en/latest/page.html),
[calques](https://pymupdf.readthedocs.io/en/latest/recipes-optional-content.html),
[OCR](https://pymupdf.readthedocs.io/en/latest/ocr/index.html).

Campagnes. Vitest 450 tests, TypeScript (application et E2E) et build web
réussis. Chromium 23 tests ciblés réussis. Firefox a échoué au démarrage
des pages dans l’environnement isolé avec `Sandbox: writing /proc/self/uid_map: EROFS`.
Pytest, 518 réussis, 32 ignorés et 6 désélectionnés sur le périmètre
synthétique élargi, puis 151 réussis et 2 ignorés sur le périmètre ciblé
avec le runtime OCR intégré. Ruff réussi. Cargo, 10 tests Rust réussis
sur cible Linux. L’audit du diff confirme la conservation des
configurations de packaging Windows, des sources Windows dédiées, du
manifeste et du verrou Cargo. QA native Windows non exécutée — validation
requise.

Sur chaque Ubuntu isolé, trois copies ont été enregistrées avec le dialogue
natif, puis chacune a été rouverte après arrêt complet de l’application.
Sous Ubuntu 24.04, Poppler et Tesseract ont vérifié les trois copies.
Le moteur embarqué a réindexé une copie après redémarrage et n’a retrouvé
que les témoins prévus dans les zones contrôlées.

## Paquet

Le build Ubuntu 22.04.5 x86_64 a exécuté
`npm --prefix apps/desktop run desktop:build:linux -- --deb-only`.
Version Linux 0.2.1, commit source `b0f17a2`, Tauri 2.12.5 et sidecar
PyInstaller avec Python 3.11.16. Fichier de 79 020 568 octets construit
le 1er décembre 2026 à 13:33 UTC. Le paquet ne contient aucun PDF.
[Packaging Debian Tauri](https://v2.tauri.app/distribute/debian/).

- Fichier `/workspace/data/output/linux-release/PDF Editor_0.2.1_amd64.deb`
- Identité Debian `pdf-editor 0.2.1 amd64`
- SHA-256 `7860c0bb18e54f3092e4112cf8cce21e97dc7a3691392e26846b58a77334115d`
- Dépendances `libgcc-s1, libstdc++6, zlib1g, xdg-desktop-portal-gtk, libwebkit2gtk-4.1-0, libgtk-3-0`
- Ancien paquet archivé dans `data/output/linux-release/archive`

Installé en remplacement de 0.2.0 et testé sous Ubuntu 22.04.5 et 24.04.5
isolés. `dpkg --verify` ne signale aucun écart. L’entrée installée
`/usr/share/applications/PDF Editor.desktop` a été exécutée via `gio launch`.
Les empreintes installées concordent avec celles du paquet sur les deux bases.

| Binaire installé | SHA-256 |
| --- | --- |
| `/usr/bin/pdf-studio-local` | `0f3f1cc8e1dd190d09cb40f13328618488084464710522d1e2ccf58ecb729b37` |
| `/usr/bin/pdf-engine` | `b31af25ac47b7dec06a83859829242681a1d8b0aa87d3358fa53cb4ce61c5df7` |

La session graphique Ubuntu réelle et son menu restent à vérifier.
