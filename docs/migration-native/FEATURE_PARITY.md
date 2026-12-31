# Parité observable et écarts historiques

L’[index par fonctionnalité](../features/README.md) renvoie aux identifiants Fxx
et aux chantiers MIG correspondants, avec le contrat et la preuve datée de
chaque famille. Ajouter aux nouveaux tickets les identifiants réellement
concernés et leur profil. Les verdicts et limites des campagnes ci-dessous
restent attachés à leur date et à leur périmètre.

Le [registre](TICKET_REGISTRY.md#clôture-des-missions-mig-mvp) consigne les
clôtures dans le périmètre accepté. `PARTIAL` qualifie ici la couverture
fonctionnelle et les preuves de la campagne, y compris pour un ticket clos.

## Profil natif du 27 décembre 2026

[Campagnes, limites et recette](tickets/MIG-MVP-004_FONCTIONNALITES_AVANCEES_ET_PDF_COMPLEXES.md#exécution-du-27-décembre-2026).
Les tableaux datés ci-dessous décrivent les étapes antérieures. L’état courant est PARTIAL.

| Fonction et ticket | PDF ou usage | Base e192b1f | Profil livré et limites |
|---|---|---|---|
| MIG-103 · Tourner, déplacer, sélectionner une plage | PDF passif, liens, signets, formulaire, balisage | Rotation et permutation selon le graphe. D06 et D08 bloqués au déplacement. | D06 et D08 déplacés avec leurs relations. Graphe inconnu, actions en chaîne, scripts ou actions de widget peuvent encore bloquer le déplacement. |
| MIG-103/104 · Retirer, dupliquer, extraire par composition | Pages et catalogue passifs | Duplication globale bloquée par la présence d’annotations. | Disponibilité par page. Cibles de navigation et widgets protégés. Copie d’un sous-ensemble par retrait des autres pages qualifiées puis export. PDF balisés et catalogues complexes limités à la préservation des pages. |
| MIG-103/104 · Ajouter et fusionner | Feuilles autonomes, onglets PDF | Plan mono-source. | Greffe des feuilles d’origine dans l’ordre choisi. Les éléments du destinataire restent associés à ses pages. Pages donneuses annotées ou champs, signets et catalogues donneurs incompatibles refusés avant mutation. |
| F36 · Rendu | Faible zoom, DPR entier ou fractionnaire | Rendu PDF.js recalculé après changement de DPR. Interpolation du navigateur. | Échantillonnage direct jusqu’à 100 % lorsque la densité du canvas le permet. Gain mesuré en DPR fractionnaire. Comparaison Windows/Firefox et pincement physique à qualifier. |
| MIG-202/301 · Flèches, formes, dessin, masque | Annotations visuelles | Tracés, formes sans fond, notes, markup. | Flèche, fonds de formes et masque réversible exportés. Le texte sous un masque reste extractible. Biffage irréversible indisponible (MIG-401/402/405/406). |
| MIG-203/403/404 · Texte ajouté, remplacement | Texte numérique, blocs et flux compatibles | Courier ASCII et remplacement borné aux spans qualifiés. | Courier ASCII et Latin-1 imprimable, orientations cardinales. Polices importées, Unicode général, rotation libre et remplacement hors spans qualifiés restent ouverts. |
| MIG-201/204/205/104/105 · Image, signature, tampon, lien, filigrane | Objets visuels et liens | Signature tracée et filigrane texte simple. | Signature tracée toujours disponible. Filigrane texte simple accentué, réglages d’angle et d’opacité existants. Image, recadrage, signature image, tampons, création de liens et pavage désactivés. |
| MIG-106/108/302–304 · Verrouillages, traitement final, impression | Copie PDF | Sauvegarde standard et ReadOnly AcroForm qualifié. | Même contrat. Compression, aplatissement, chiffrement et impression restent indisponibles pour ce profil. |
| MIG-017/501 · OCR, deskew, orientation | Scan, mixte | Désactivé. | Désactivé. Sonde Tesseract locale en QA, intégration et distribution à décider. |
| MIG-502/503/504 · Formats texte et image | PDF numérique ou image | Désactivés. | TXT UTF-8 et HTML autonome depuis texte présent, PNG/JPEG depuis rendu à 96/150/300 ppp. ZIP d’images en multipage. |
| MIG-018/505/506 · DOCX | PDF numérique et scan | Désactivé. | Éditable avec lignes de texte et sauts de page sur PDF textuel. Images de page à 150 ppp en mode visuel. Reconstruction éditable de tableaux, styles, images et colonnes en attente. |


## Correctif du 24 décembre 2026

[Preuves et limites](tickets/MIG-MVP-003-REWORK-002_STABILISATION_GEOMETRIE_TEXTE_FORMULAIRES.md#exécution-du-24-décembre-2026) · PARTIAL, Windows et T1–T6 à rejouer.

| Parcours | Résultat Linux sur témoins |
|---|---|
| Ancrage et sélection | CropBox décalée, rotation 90°, zoom 50/100/150 %, DPR 1/2 en Chromium. Rectangles exacts sur la copie Tauri. |
| Texte ajouté et note | Cadre et avance Courier en points, rejet local des dépassements. FreeText affiché après réouverture, note Text modifiable séparément. |
| Formulaires | Cadenas temporaire distinct de la demande d’export. ReadOnly sur les parents et champs fusionnés qualifiés. Radio contrôlé dans Tauri et PDF.js autonome. |
| Refus | Suppression GREF bloquée avant mutation, rotation permise. D08 conserve ses labels et refuse le changement d’ordre. |

## Organisation intradocument du 30 décembre 2026

[PAGES-001](tickets/PAGES-001.md#revue-qa-indépendante-du-30-décembre-2026) : candidat `ea40c6ea652b23a61ae1105be840e7e967b8ad1b`, QA indépendante **PARTIAL**. Sur les témoins synthétiques, suppression et duplication de pages complexes conservent les relations, la géométrie et le rendu contrôlés ; insertion vierge et historique sont vérifiés dans des limites documentées. Le C02 à signet invalide refuse le changement de cardinalité. Le parcours Tauri réel reste NOT_RUN, les non-régressions P10–P11 restent partielles et la recette mainteneur reste à faire. Aucune parité générale ni intégration ne sont déduites.

La [reprise Core](tickets/PAGES-001.md#qa-indépendante-de-la-reprise-core-du-30-décembre-2026) a qualifié la conservation des liens URI directs passifs en rotation et déplacement, ainsi que l’organisation intradocument avec des vignettes raster autonomes. La QA reste bornée aux profils testés. Les références de catalogue pendantes étudiées continuent à bloquer les changements du nombre de pages.

Le [correctif ciblé T2](tickets/PAGES-001.md#qa-indépendante-du-correctif-ciblé-t2--31-décembre-2026) qualifie dans le Core le traitement des entrées explicitement libres sur les deux clés visées et la duplication de liens URI directs. Les témoins manquants, occupés illisibles et actifs gardent leurs restrictions. La QA couvre les cinq opérations sur les trois profils autorisés. P12 WebView et la recette mainteneur restent à qualifier.

## Interface commune du 22 décembre 2026

[Preuves comparatives, documents et limites](tickets/MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md#exécution-du-22-décembre-2026).
Le constat manuel initial de MIG-MVP-003 reste **FAIL**. Le correctif reste **PARTIAL**.

| Usage | Profil natif actuel | Qualification |
|---|---|---|
| F02, F08–F09 | App, onglets, thèmes, modes, zoom et inspecteurs communs, 12 sources temporaires | 11 paires de captures en Chromium, historique et fermeture sous Tauri Linux |
| F10–F13 | Plages, rotation, déplacement selon le graphe, retrait et duplication sur sources qualifiées | 8 rotations et 6 permutations vérifiées sur le corpus incluant la charge |
| Annotations | Gestes directs, dessin, formes sans remplissage, marquage, contenu de notes texte réouvertes | 8 ajouts indépendants au corpus, copie Tauri et témoins synthétiques |
| Champs, F14–F16 | Widgets simples, Tj Helvetica initial, texte Courier, signature dessinée, filigrane unique | Contrôles sur témoins, aucune modification des formulaires publics protégés |
| Outils en attente | Conversion, OCR, biffage, images, liens externes, finalisation et impression indisponibles | Groupes conservés, commandes désactivées. Recette Windows et mainteneur à faire |

## Parcours vérifiés dans le prototype du 21 décembre 2026

[Résultats et témoins MIG-MVP-003](tickets/MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md#exécution-du-21-décembre-2026).
Le tableau historique qui suit reste la référence du produit complet. La colonne de droite porte sur Linux x86-64 et des PDF synthétiques. Windows reste à qualifier.

| Usage historique | MVP002 | Restauration MVP003 | Critère observé et preuve |
|---|---|---|---|
| F02, F08, F09 · onglets | Un document | Six sources au plus, historique et vue séparés en mémoire | Tauri étapes 9–15, deux copies homonymes, deux états modifiés, changement pendant IPC et réouverture |
| F10–F13 · pages et relations | Annotations exclues | Plage contiguë, rotation, déplacement, suppression conditionnelle. Copie et page vierge sur sources simples | GREF et workspace, cibles indirectes, parent, apparences, flux, rotation et refus contrôlés par Core, pypdf et Poppler |
| Commentaires, formes et marquage | Absents | Sélection, déplacement et édition des objets ajoutés, annotations PDF imprimables | WebView et edits.pdf, rectangles, QuadPoints, couleurs, opacité et rendu des tracés |
| F14, F16 · ajout de texte, signature et filigrane | Absents | FreeText, tracé Ink et tampon texte | edits.pdf, apparences vectorielles, contenu et géométrie dans verify.py |
| Formulaires | Lecture seule | Champs simples, cases, radio sur une page, choix unique | pdf-acroform.pdf, radio.pdf et copie WebView, valeurs et états contrôlés, champs verrouillés intacts |
| F15 · texte natif | Absent | Première chaîne Helvetica qualifiée et remplacement borné | Changement local de Tj, extraction EDIT 2, refus du dépassement et texte voisin conservé |

## Inventaire historique

État à la base, par périmètre et non par plateforme. OK = témoin ciblé passé ici, partiel = limites ou preuve incomplète, NT = non testé ici, KO réservé à une reproduction établie. La présence d’un test n’atteste pas son succès. Aucun port natif validé. Voir [état des exécutions](BENCHMARKS.md) et [entrées API](AUDIT_CURRENT_STACK.md). Tickets MIG-NNN indiquent aussi le lot par le premier chiffre.

Replis **U** garder la vue et sa session, **L** fermer la capacité et proposer l’opération historique complète sur la source après accord, **C** bloquer la publication et réconcilier la destination avant toute nouvelle demande, **S** idem C et isoler la sortie pour contrôle de confidentialité. Aucune reprise d’écriture automatique. Les libellés de tests renvoient à W/src, e2e/specs ou aux tests Python selon [l’audit](AUDIT_CURRENT_STACK.md).

| ID et parcours | Référence | Test ou fixture | Remplacement et phase | Parité à vérifier | Repli |
|---|---|---|---|---|---|
| F01 démarrage, erreur, relance | partiel | application-startup, backend.test.ts | handshake MIG-012 | démarrage propre, panne visible, relance sans enfant double | L |
| F02 fichiers PDF, associations, onglets et réactivation | partiel | pdf-opening, files.test.ts | registre MIG-101, MIG-014 | noms Unicode, lot mixte, fichier vide, chemin opaque, même identité | U |
| F03 document verrouillé | OK ciblé Python | test_passwords, password-protection | MIG-101 | vide vs omis, owner, restrictions, sessionOnly et fermeture sans reprise | S |
| F04 PNG/JPEG et WebP statique normalisé en PNG | NT | image-documents, image-open-render | MIG-105 | IMAGE-003, format valide mal étiqueté admis, WebP animé ou EXIF non pris en charge refusé, budgets après normalisation, fond, crop/rotation/miroir, original intact | L |
| F05 zoom, défilement, page, vis-à-vis, miniatures, clavier | partiel | viewer-modes, zoom-and-scroll, document-navigation | PDF.js maintenu MIG-102, MIG-902 | alignement CSS aux quatre rotations, focus, netteté et bornes de buffers | U |
| F06 présentation et retour | OK sur 20 pages Chromium, overlays partiels | editor-export-presentation, search-watermark | MIG-004, MIG-016, MIG-209 | aucune frame vide ni zone révélée, focus, Escape et retour au zoom | U |
| F07 rechercher, sélectionner, copier et naviguer | partiel | pdf-search, searchGeometry.test.ts | PDF.js MIG-402, MIG-404 | résultat unique par occurrence UTF-16, annulation et ordre de lecture | U |
| F08 onglets, undo/redo, calques, dirty, presse-papiers | partiel | multi-document, layerOrder.test.ts, editing-interactions | React MIG-011, MIG-109, MIG-209 | 100 états, action groupée, document actif et état d’une révision concurrente | U |
| F09 persistance et quota | partiel | persistence, storage-upgrade, web-restoration-extremes | IndexedDB MIG-011, MIG-109 | reprise v1/v2, anciens edits, pruning et exclusion des données temporaires | U |
| F10 rotation, suppression, déplacement, copie | OK ciblé Python | test_export_organize, organize-pages | MIG-103 | texte, boîtes, ordre, rotation relative et xref uniques | L |
| F11 extraction par plan, fusion et doublons | partiel | global-composition, pdf-landscape-portrait.pdf | MIG-103, MIG-209 | GREF en A2/B1/A2, /Annots, /Group, apparences, références et edits par occurrence | L |
| F12 métadonnées, signets, destinations | partiel | test_pdf_links, pdf-links-layout.pdf | MIG-100, MIG-104 | catalogue en ordre original, écarts de reconstruction explicités | L |
| F13 liens existants ou locaux | OK ciblé Python | test_pdf_links, pdf-links-layout-sidebar | MIG-104 | URI filtrées, GoTo, xref supprimé, cible absente ou répétée | L |
| F14 texte ajouté, polices locales et embarquées | partiel | text-position-fidelity, fontRegistry.test.ts | MIG-203 | style, métriques, accents, extraction, avertissement de débordement | L |
| F15 spans existants, suppression, aperçu et fonte | OK ciblé Python | test_native_text_edit | MIG-403, MIG-404 | rejet si cible déplacée, voisin intact, PNG et PDF cohérents | L |
| F16 placement d’image et signature visuelle | partiel | signature-editing, asset-stress | MIG-201 | crop, transparence, partage de ressource et ordre conservés | L |
| F17 document signé ou certifié | NT, pas de création CMS | test_stamp_export, SIGNATURE_NUMERIQUE_004 | MIG-100, MIG-106, MIG-107, MIG-204 | toute réécriture, détection, refus tampon, informer de l’invalidation possible des signatures | C |
| F18 formes, flèches, dessin, masque visuel | partiel | test_shape_export, freehand-controls | MIG-202 | traits vectoriels, opacité, superposition, texte sous masque récupérable | L |
| F19 tampon texte/image/date | OK ciblé | test_stamp_export, redaction-stamps | MIG-204 | proportions, orientation, date figée et image lisible | L |
| F20 filigrane plage, groupe ou grille | partiel | test_watermark_export, sidebar-tiling, search-watermark | MIG-205 | aperçu non persistant, validation unique, édition liée, impression et opacité | L |
| F21 markup, commentaire et note source | NT intégration | text-markup, comments, comment-navigation | MIG-301 | quads, contenu et auteur relus, marqueur unique et navigation | L |
| F22 AcroForm, listes, cases, radio et verrou | OK ciblé Python | test_forms, pdf-forms | MIG-302, MIG-303 | /V /AS /AP, choix et read-only persistants, refus après réorganisation incompatible | C |
| F23 aplatir annot ou formulaire | OK ciblé Python | test_editor_export_profiles | MIG-304 | vérifier les quatre combinaisons et ce qui reste interactif | C |
| F24 biffage manuel, sélection et recherche OCR | partiel | test_redaction_index, test_redaction_search | MIG-401, MIG-402, MIG-404 | A08 → UI → A10 et A09 distincts, occurrences, editedOnly, génération et incertitude | S |
| F25 expurger et vérifier | partiel | test_secure_redaction, test_tagged_redaction_copy, search-watermark | MIG-405, MIG-406 | toutes les pages reconstruites, absence de résidus, source préservée, confirmation et fichier relu | S |
| F26 Save, Save As, annuler, copie de développement | partiel | save-editing, mvp-boundaries, tests lib.rs | MIG-107 | TX, premier Save séparé, deux effets, collisions, ACK perdu, réconciliation sans rejeu | C |
| F27 exporter, nommer, rouvrir ou télécharger | partiel | export, clean-integration | MIG-106, MIG-107 | contenu final unique, warnings, nom sûr, pas de double application | C |
| F28 compresser et protéger | OK ciblé Python | test_editor_export_profiles | MIG-106, MIG-108 | xref partagés, vecteurs, AES-256, droits et réponse chiffrée non rouverte | C |
| F29 impression expérimentale | NT | print-workflow, print.test.ts | MIG-309, MIG-902 | PDF composé, aperçu, annulation et fallback explicite, Windows externe | C |
| F30 OCR, orientation et réouverture | NT ici | ocr, ocr-orientation | MIG-017, MIG-501 | recherche, skip-text/force-ocr, rotation des pixels, deskew selon profil | L |
| F31 options de conversion, pages, OCR automatique | partiel | test_conversion, conversion | MIG-502 | source active distincte de la copie expurgée, zones en attente, OCR 0/1/7/8 caractères et livraison typée | L |
| F32 TXT et HTML | partiel, TXT HTTP | conversion-simple-text.pdf, conversion-images.pdf | MIG-503 | séparateurs, texte, échappement, images autonomes | L |
| F33 PNG/JPEG et ZIP | NT | conversion-landscape.pdf, conversion | MIG-504 | qualité et DPI, archive valide, pages ordonnées | L |
| F34 DOCX visuel | NT | conversion-docx-fidelity.pdf | MIG-505 | taille physique, sections et rendu de pages | L |
| F35 DOCX éditable expérimental | NT | conversion-table.pdf, conversion-two-columns.pdf | MIG-506 | contenu réellement modifiable, tables et pertes qualifiées | L |
| F36 thèmes, langues, raccourcis, accessibilité et panneaux | partiel | themes, shortcuts-audit, accessibility-robustness, sidebar-icons | React MIG-011, MIG-602, MIG-902 | focus et messages FR/EN, préférences et navigation sans modification du fichier | U |
| F37 corruption, limites et récupération | partiel | pdf-corrupted.pdf, test_robustness | MIG-603, MIG-902 | refus borné et ouverture suivante valide, aucune perte | C |

## Défauts et incertitudes à isoler

| ID | Fait ou signalement, reproduction à effectuer | Porte et traitement |
|---|---|---|
| H1 | Filigrane backend signalé. Cas synthétique simple passé, pas de cause établie. Capturer plan exact après preview et validation, pavage, objets, pages mixtes et messages serveur. | MIG-004, MIG-016, MIG-205 avant G02 si perte |
| H2 | Biffage backend signalé. Tests de copie passés sur sous-ensemble. Distinguer A08, A09 strict, A10 aplati, refus OCG/XFA, absence de preuve, 25 Mio au dialogue et expiration de worker. | MIG-004, MIG-016, MIG-406. Toute fuite ou ambiguïté bloque activation et retrait |
| H3 | Filigrane en présentation. Scénario Chromium sur document actif passé. Comparer page secondaire importée, groupe validé, crop et swap avant/après Escape. Le filtre App.tsx est un indice. | MIG-004, MIG-016, MIG-209. Divergence écran/export non arbitrée bloque |
| H4 | Biffage en présentation. L’index interactif est inhibé, les edits sont transmis à la couche inert. Vérifier par pixels chaque frame, navigation rapide et sortie avec zones non appliquées. | MIG-004, MIG-016, MIG-409. Révélation visuelle bloque |
| H5 | Défaut historique de recompression de ressources partagées, contournement documenté dans export_options.py et [QA](../qa/runs/2026-12-01-compression-reg-003.md). | MIG-108, MIG-109. Rejouer avant tout changement de version |
| H6 | Impression Windows, temp après crash, RAM après exports et HiDPI restent des qualifications ouvertes dans [la dette](../product/TECHNICAL_DEBT.md). | MIG-309, MIG-603, MIG-701, MIG-902 avant livraison |
| H7 | Ancien refus sur PDF balisé, changement historique documenté dans [la recette 0.2.3](../qa/runs/2026-12-01-secure-export-002.md). Le profil de compression a ensuite évolué. | MIG-405, MIG-406. Tester ActualText, OCG et absence de révisions |

Un témoin rouge sur la base est historique, rouge seulement sur le candidat est une régression. Deux résultats identiques mais contraires à l’oracle restent un échec. Conserver les deux traces, ouvrir un amendement ou un ticket de correction distinct avant de changer la référence. Un simple défaut de runner reste NT ou BLOCKED.

## MIG-MVP-004 · inspection avant développement du 27 décembre 2026

Référence en lecture seule `v0.2.0`, moteur historique identique dans la base e192b1f.
La comparaison des surfaces porte sur App, pagePlan, la barre d’outils et les plans d’export.
Le clone ne permet pas de vérifier une évolution ultérieure sur main.

| Parcours historique | Documents | Natif e192b1f et cause |
|---|---|---|
| MIG-103/104, tourner, déplacer et retirer | Signets, liens, formulaires | Rotation et permutation par référence. OpenAction et PageLabels bloquent même une permutation sûre. Suppression limitée au catalogue simple, hors cibles et widgets. |
| MIG-103, dupliquer, ajouter depuis un PDF ouvert | Plusieurs sources | Duplication globale interdite dès une annotation. Greffe absente du contrat mono-source. Aucune commande dédiée de page vierge ou extraction trouvée dans la référence. |
| F36, lire à 25–100 % | Vectoriel, scan | DPR dynamique corrigé, raster direct PDF.js. Écart Firefox signalé. |
| MIG-201–205, 301–304, 403–405 | Édition | Encre et signature tracée, commentaire, formes simples et texte Courier ASCII disponibles. Flèches, fonds, images, liens, tampons, masques, biffage et polices libres sans contrat complet. |
| MIG-106/108, finalisation et impression | Toute copie | Publication PDF standard uniquement. Profil et garanties de conservation à qualifier. |
| MIG-017/018, 501–506 | Scan, mixte, texte, tableaux | OCR, TXT/HTML, PNG/JPEG, DOCX visuel et éditable désactivés. Le profil MuPDF exclut Tesseract et Extract. |
