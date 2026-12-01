# PDF-EDITOR-REG-003 — Recette 0.2.4

L’historique `64f250b` et `8a4e261` confirme les profils Qualité maximale,
Équilibré et Taille réduite. La version 0.2.3 masquait le choix pour les PDF
biffés. La version 0.2.4 expose les profils dans Exporter / Finaliser,
Organiser et Enregistrer sous. Qualité maximale est la valeur initiale.
Le raccourci de sauvegarde rapide garde son parcours habituel.

Le PDF standard conserve le texte et les formes vectoriels. Les profils
historiques réduisent les images compatibles au-delà des seuils de 225 et
125 DPI, vers 180 DPI avec JPEG 85 et 100 DPI avec JPEG 65. Les copies
biffées restent des PDF neufs exclusivement constitués d’images. La
compression reçoit uniquement les pixels expurgés. Les deux profils réduits
choisissent JPEG lorsque son flux est plus petit que le flux sans perte.
Le moteur vérifie l’empreinte des pixels décodés, les dimensions et la structure
du PDF après réouverture.

Les tests vérifient que remplacer la source dans une zone biffée donne
exactement le même flux d’image pour les trois profils. Ils contrôlent
aussi l’absence de texte extractible, le fond opaque, le rendu des zones
hors masque et le chiffrement d’une copie biffée. Un JPEG peut adoucir les
bords du masque. L’identité des flux démontre que cette compression
n’encode aucune différence entre les contenus recouverts par la zone.

## Mesures sur les PDF synthétiques réouverts

Tailles en octets, pour une page avec texte et image de test, son scan
simulé à 260 DPI et un PDF balisé contenant un `/ActualText` synthétique.

| Corpus | Qualité maximale | Équilibré | Taille réduite |
|---|---:|---:|---:|
| Texte et image, standard | 3 379 819 | 386 670 | 34 821 |
| Scan, standard | 2 463 309 | 375 734 | 42 344 |
| Scan, biffé | 1 350 475 | 371 589 | 39 892 |
| PDF balisé, biffé | 1 385 203 | 411 054 | 41 730 |

## Tests communs

- 543 tests backend réussis, 26 sautés, et Ruff valide.
- 454 tests frontend réussis, lint, contrôle TypeScript E2E et build Vite valides.
- 12 tests Playwright réussis, six sur Chromium et six sur Firefox. Les
  scénarios couvrent les trois profils standard, Enregistrer sous, le biffage
  balisé en Équilibré, l’annulation et le rejet d’un export non vérifié.
  Firefox a été exécuté avec un réglage de sandbox propre à ce processus de
  recette dans l’environnement isolé.
- `data/input/jbl.pdf` est absent du checkout. Le corpus synthétique balisé
  couvre `BDC` et `/ActualText`. Windows natif reste à valider. Les tests
  communs sont passés et le script de recette Windows a été adapté au
  dialogue de compression d’Enregistrer sous.

## Paquet Linux

Build du commit `5c15fd995c404eec2b429b89b6e2b151905d8ccd` avec le script
de distribution Ubuntu 22.04.5, moteur embarqué reconstruit. Paquet
`pdf-editor` version `0.2.4`, architecture `amd64`, 77 554 852 octets.
SHA-256 `a5e731cd98743f1405c72921102e5464ae4bbbd07740d7fb4ac027ca15a3bf7a`.

Le paquet a été installé et réinstallé par APT dans Ubuntu 24.04.5 isolé.
`dpkg -V` passe et les empreintes des deux exécutables installés correspondent
à celles de l’archive. L’entrée d’application a été lancée sous Xvfb et
Openbox. Le dialogue À propos a affiché la version Linux 0.2.4.

Enregistrer sous en Équilibré a écrit un PDF de 386 670 octets avec texte
sélectionnable. Sur le PDF balisé, Recherche → Biffer → Exporter avec
Taille réduite a produit un fichier de 41 802 octets. Poppler a isolé
une image RVB à 100 DPI et n’a extrait aucun texte. Le fichier a été
rouvert dans le paquet après redémarrage. Sur les copies biffées des trois
profils du scan et du PDF balisé, Tesseract a reconnu le texte témoin hors
masque et aucun terme biffé. Les SHA-256 des trois fichiers sources
correspondent après la recette.

La session Ubuntu de l’utilisateur et son installation 0.2.3 étaient
inaccessibles. L’archive de livraison est disponible sous
`/workspace/data/output/linux-release/PDF Editor_0.2.4_amd64.deb`.
