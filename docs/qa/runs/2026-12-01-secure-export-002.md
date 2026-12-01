# PDF-EDITOR-SECURE-EXPORT-002 — Recette 0.2.3

## Diagnostic

Le checkout de départ était `b857d1934fe1`, avec la configuration Debian
0.2.2. L’hôte de travail était Debian 12 amd64, sans installation `pdf-editor`.
La recette 0.2.2 consignée dans le journal MVP avait vérifié une copie de
17 pages de `jbl.pdf`. Le dossier ignoré `data/input` de ce checkout ne
contenait que `.gitkeep`. Le fichier original était donc indisponible pour
la recette 0.2.3.

En 0.2.2, l’export d’un PDF simple biffé gardait le texte visible
sélectionnable. Sur un PDF balisé synthétique, la qualification vectorielle
refusait le catalogue `/StructTreeRoot`. L’ancien repli à 200 DPI réussissait
après confirmation. Les flux `BDC` associés à `/ActualText` expliquent le
refus historique du cas `jbl`. Le texte de remplacement peut porter un
contenu distinct des glyphes affichés. L’index de biffage de 0.2.3 utilise
les glyphes et leurs coordonnées.

## Vérification de l’export

- Les trois actions de sauvegarde et d’export emploient le même moteur.
  Une zone validée sur une page exportée suffit à activer la reconstruction
  complète à 200 DPI. L’export standard garde son comportement en l’absence
  de biffage. La copie aplatie autorise toujours le chiffrement AES-256.
- Les tests inspectent le PDF réouvert avec PyMuPDF et pypdf. Ils
  contrôlent les pixels extraits, l’empreinte des zones hors masque,
  l’absence de texte, de masque d’image et de ressources héritées,
  les dimensions, l’orientation et l’absence de révision incrémentale.
  Sources couvertes par les fixtures synthétiques comprenant texte balisé,
  calques, formulaires, annotations, XObjects, scan et couche OCR.
- La recette indépendante du paquet utilise Poppler et Tesseract sur
  un PDF balisé de deux pages et un PDF simple. `pdftotext` extrait zéro
  caractère sur les deux copies biffées. `pdfimages` extrait une image RVB
  opaque à 200 DPI par page. Tesseract reconnaît le texte témoin hors
  masque dans les trois images et ne reconnaît aucune sentinelle biffée.
  L’export simple sans biffage garde le texte sélectionnable.
- Les zones hors page et les pages absentes du plan sont refusées. Tests
  de refus pour calques non configurés, ordre modifié avec calques,
  entrées illisibles, chiffrées ou au-delà du budget. Tests d’annulation
  et de réponse non vérifiée sans téléchargement.
- Recherche et export sont testés aux zooms 50, 100 et 150 %, avec
  rotations, CropBox, pages dupliquées et réordonnées. Vérification
  supplémentaire sur deux pages A3 portrait et paysage. Le trait fin et
  la couleur hors zone restent visibles, le centre du masque est noir.

### Mesures

Corpus synthétique A4, 20 lignes de texte et un rectangle par page, une
seule zone biffée sur la première page. Mesures du moteur sur Debian 12,
hors lancement du sidecar et écriture de la destination. Le RSS correspond
au pic du processus Python sur chaque essai.

| Pages | Standard temps | Standard octets | Standard RSS | Aplati temps | Aplati octets | Aplati RSS |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,002 s | 5 366 | 91,6 Mio | 0,183 s | 149 634 | 136,3 Mio |
| 50 | 0,041 s | 249 738 | 94,8 Mio | 7,672 s | 7 769 342 | 387,3 Mio |
| 250 | 0,215 s | 1 259 694 | 111,8 Mio | 39,140 s | 39 350 066 | 455,1 Mio |

Les trois sorties ont été rouvertes. Les limites de rendu sont de
24 mégapixels par page, 1,5 gigapixel cumulé et 100 Mio d’images comprimées.
Le volume et la durée dépendent du contenu. Aucune mesure sur `jbl.pdf`
n’a été possible pour cette recette.

## Matrice plateforme

| Scénario | Web commun | Ubuntu 24.04.5 isolé, DEB | Windows natif |
|---|---|---|---|
| PDF standard, sélection du texte, tampons, formulaires | Vitest, pytest, Playwright | Standard ouvert et sauvegardé, texte vérifié avec Poppler | À valider |
| PDF balisé, recherche, biffages, export et réouverture | Playwright et corpus synthétique | Deux occurrences sélectionnées. Enregistrer sous puis Exporter / Finaliser validés. Copie rouverte après redémarrage | À valider |
| PDF simple, rectangle de biffage et Ctrl+S | Backend et Playwright | Nouveau fichier, destination précédente et source inchangées | À valider |
| Calques, OCR, Form XObjects, export échoué, annulation | Backend et Playwright | Couverture commune du moteur embarqué. Recette graphique sur les deux corpus précédents | À valider |
| Guide, thème et version | Vitest et build web 0.2.3 | Guide ouvert en clair et sombre, version runtime Linux 0.2.3 observée | À valider |
| `jbl.pdf` original | Indisponible | Indisponible | À valider |

Résultats au dernier passage ciblé. **538 tests backend validés et 26
sautés**, Ruff valide. **453 tests Vitest validés**, contrôle TypeScript
des E2E, lint et build Vite valides. **12 E2E Chromium et 12 E2E Firefox
validés**. Firefox exigeait un réglage de sandbox limité au processus du
navigateur de test dans cet environnement où `/proc` est monté en lecture
seule. Vérification desktop statique et compilation Rust/Tauri du build de
production réussies. Le packaging Windows n’a aucun changement dans le diff.

## Paquet Debian

- Source application et moteur `c11a6ac2551dfeebcf99028426639c38c812893c`.
- Build officiel sur Ubuntu 22.04.5 amd64 selon le script du dépôt.
  Frontend, moteur embarqué et ressources OCR reconstruits.
- Fichier `/workspace/data/output/linux-release/PDF Editor_0.2.3_amd64.deb`
  construit le 1er décembre 2026 à 21 h 08 UTC. Taille **79 028 266 octets**.
  Nom interne `pdf-editor`, version `0.2.3`, architecture `amd64`.
- SHA-256 `ca89c2c997438ab3c9589c3bbc3108efd92817cb6df883c5bb97c6b40a96a579`.
  L’archive ne contient aucun PDF de travail.
- Installation et réinstallation du paquet final avec APT sur Ubuntu 24.04.5
  isolé. `dpkg-query` confirme 0.2.3. Les SHA-256 du shell et du moteur
  installés correspondent à ceux extraits du paquet. `dpkg -V pdf-editor`
  passe. Lancement de l’entrée de menu installée via `gio launch` sous Xvfb
  et Openbox, WebKitGTK 2.52.6. Réouverture de la copie exportée après un
  redémarrage complet, puis fermeture du shell et du moteur.
- La session Ubuntu cible de l’utilisateur et son installation 0.2.2 étaient
  inaccessibles. QA native Windows et validation de `jbl.pdf` restent ouvertes.

```bash
sudo apt install '/workspace/data/output/linux-release/PDF Editor_0.2.3_amd64.deb'
```
