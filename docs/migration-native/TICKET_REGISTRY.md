# Registre officiel d’intégration

PLAN_APPROVAL_REQUIRED

Le coordinateur est l’unique rédacteur. Une ligne par spécification, sources détaillées et journal via le lien. Lire [plan](MIGRATION_PLAN.md), [graphe](DEPENDENCIES.md) et [protocole](AGENTS.md). Une cellule vide est représentée par un tiret long. La branche est renseignée à la réservation, jamais déduite d’une proposition. Après approbation remplacer le marqueur unique par PLAN_APPROVED avec référence datée de la décision dans une ligne séparée. Les dépendances restent obligatoires.

| ID et spécification | Lot | Priorité | Complexité | Risque | Dépendances | Agent | Statut | Branche | Commits | Blocages |
|---|---|---|---|---|---|---|---|---|---|---|
| [MIG-001](tickets/00-foundation/MIG-001-provenance-et-compatibilite-des-composants.md) Provenance et compatibilité des composants | 00 | P0 | L | critique | — | — | BACKLOG | — | — | Plan |
| [MIG-002](tickets/00-foundation/MIG-002-reference-desktop-et-budgets-reproductibles.md) Référence desktop et budgets reproductibles | 00 | P0 | L | critique | — | — | BACKLOG | — | — | Plan |
| [MIG-003](tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md) Manifeste du corpus et oracles synthétiques | 00 | P0 | M | élevé | — | — | BACKLOG | — | — | Plan |
| [MIG-004](tickets/00-foundation/MIG-004-reproduction-historique-en-presentation-et-a-lexport.md) Reproduction historique en présentation et à l’export | 00 | P0 | L | élevé | — | — | BACKLOG | — | — | Plan |
| [MIG-005](tickets/00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md) Schéma commun et règles de compatibilité | 00 | P0 | L | critique | — | — | BACKLOG | — | — | Plan |
| [MIG-006](tickets/00-foundation/MIG-006-ouverture-composition-et-ecriture-mupdf-rs.md) Ouverture, composition et écriture MuPDF-rs | 00 | P0 | L | critique | MIG-001, MIG-003 | — | BACKLOG | — | — | Plan et amont |
| [MIG-007](tickets/00-foundation/MIG-007-mesure-ipc-et-decision-worker.md) Mesure IPC et décision worker | 00 | P0 | L | élevé | MIG-005 | — | BACKLOG | — | — | Plan et amont |
| [MIG-008](tickets/00-foundation/MIG-008-qualification-ffi-secrets-et-objets-pdf.md) Qualification FFI, secrets et objets PDF | 00 | P0 | L | critique | MIG-006 | — | BACKLOG | — | — | Plan et amont |
| [MIG-009](tickets/00-foundation/MIG-009-comparateur-differentiel-et-reference-python.md) Comparateur différentiel et référence Python | 00 | P0 | L | critique | MIG-003, MIG-005 | — | BACKLOG | — | — | Plan et amont |
| [MIG-010](tickets/00-foundation/MIG-010-core-interne-et-adaptateur-borne.md) Core interne et adaptateur borné | 00 | P0 | L | critique | MIG-002, MIG-005, MIG-007, MIG-008, MIG-009 | — | BACKLOG | — | — | Plan et amont |
| [MIG-011](tickets/00-foundation/MIG-011-facade-typescript-et-adaptateur-historique.md) Façade TypeScript et adaptateur historique | 00 | P0 | L | élevé | MIG-002, MIG-005, MIG-009 | — | BACKLOG | — | — | Plan et amont |
| [MIG-012](tickets/00-foundation/MIG-012-supervision-ipc-et-selection-par-requete.md) Supervision, IPC et sélection par requête | 00 | P0 | L | critique | MIG-010, MIG-011 | — | BACKLOG | — | — | Plan et amont |
| [MIG-013](tickets/00-foundation/MIG-013-controles-continus-sur-le-graphe-rust.md) Contrôles continus sur le graphe Rust | 00 | P0 | M | élevé | MIG-010 | — | BACKLOG | — | — | Plan et amont |
| [MIG-014](tickets/00-foundation/MIG-014-e2e-de-la-webview-et-de-lipc-reel.md) E2E de la WebView et de l’IPC réel | 00 | P0 | L | élevé | MIG-012, MIG-013 | — | BACKLOG | — | — | Plan et amont |
| [MIG-015](tickets/00-foundation/MIG-015-assemblage-de-transition-et-inventaire-par-cible.md) Assemblage de transition et inventaire par cible | 00 | P0 | L | élevé | MIG-001, MIG-012, MIG-013 | — | BACKLOG | — | — | Plan et amont |
| [MIG-016](tickets/00-foundation/MIG-016-traitement-des-anomalies-historiques-confirmees.md) Traitement des anomalies historiques confirmées | 00 | P0 | L | élevé | MIG-004, MIG-011 | — | BACKLOG | — | — | Plan et amont |
| [MIG-017](tickets/00-foundation/MIG-017-preuve-ocr-natif-et-orientation.md) Preuve OCR natif et orientation | 00 | P0 | L | critique | MIG-006 | — | BACKLOG | — | — | Plan et amont |
| [MIG-018](tickets/00-foundation/MIG-018-choix-docx-editable-et-visuel.md) Choix DOCX éditable et visuel | 00 | P0 | L | critique | MIG-006 | — | BACKLOG | — | — | Plan et amont |
| [MIG-019](tickets/00-foundation/MIG-019-revue-des-fondations.md) Revue des fondations | 00 | P0 | M | critique | MIG-014, MIG-015, MIG-016, MIG-017, MIG-018 | — | BACKLOG | — | — | Plan et amont |
| [MIG-100](tickets/01-documents/MIG-100-metadonnees-signatures-numeriques-et-sauvegardes.md) Métadonnées, signatures numériques et sauvegardes | 01 | P0 | L | élevé | MIG-101 | — | BACKLOG | — | — | Plan et amont |
| [MIG-101](tickets/01-documents/MIG-101-sources-immuables-inspection-et-dechiffrement.md) Sources immuables, inspection et déchiffrement | 01 | P0 | L | élevé | MIG-019 | — | BACKLOG | — | — | Plan et amont |
| [MIG-102](tickets/01-documents/MIG-102-geometrie-pdf-et-occurrences.md) Géométrie PDF et occurrences | 01 | P0 | L | élevé | MIG-019 | — | BACKLOG | — | — | Plan et amont |
| [MIG-103](tickets/01-documents/MIG-103-organisation-extraction-et-fusion.md) Organisation, extraction et fusion | 01 | P0 | L | critique | MIG-101, MIG-102 | — | BACKLOG | — | — | Plan et amont |
| [MIG-104](tickets/01-documents/MIG-104-liens-internes-uri-et-signets.md) Liens internes, URI et signets | 01 | P0 | L | élevé | MIG-103 | — | BACKLOG | — | — | Plan et amont |
| [MIG-105](tickets/01-documents/MIG-105-images-ouvertes-comme-documents.md) Images ouvertes comme documents | 01 | P1 | L | élevé | MIG-101, MIG-102 | — | BACKLOG | — | — | Plan et amont |
| [MIG-106](tickets/01-documents/MIG-106-finalisation-standard-chiffrement-et-permissions.md) Finalisation standard, chiffrement et permissions | 01 | P0 | L | critique | MIG-103 | — | BACKLOG | — | — | Plan et amont |
| [MIG-107](tickets/01-documents/MIG-107-enregistrement-transactionnel-et-reprise.md) Enregistrement transactionnel et reprise | 01 | P0 | L | critique | MIG-106 | — | BACKLOG | — | — | Plan et amont |
| [MIG-108](tickets/01-documents/MIG-108-compression-conservatrice-par-ressource.md) Compression conservatrice par ressource | 01 | P1 | L | élevé | MIG-106 | — | BACKLOG | — | — | Plan et amont |
| [MIG-109](tickets/01-documents/MIG-109-revue-des-operations-documentaires.md) Revue des opérations documentaires | 01 | P0 | M | élevé | MIG-100, MIG-104, MIG-105, MIG-107, MIG-108 | — | BACKLOG | — | — | Plan et amont |
| [MIG-201](tickets/02-graphics/MIG-201-ressources-signatures-visuelles-et-crop.md) Ressources, signatures visuelles et crop | 02 | P1 | L | élevé | MIG-109 | — | BACKLOG | — | — | Plan et amont |
| [MIG-202](tickets/02-graphics/MIG-202-formes-traces-et-masque-visuel.md) Formes, tracés et masque visuel | 02 | P1 | M | élevé | MIG-109 | — | BACKLOG | — | — | Plan et amont |
| [MIG-203](tickets/02-graphics/MIG-203-ajout-de-texte-et-pipeline-de-fontes.md) Ajout de texte et pipeline de fontes | 02 | P0 | L | élevé | MIG-109 | — | BACKLOG | — | — | Plan et amont |
| [MIG-204](tickets/02-graphics/MIG-204-tampons-texte-date-et-image.md) Tampons texte, date et image | 02 | P1 | L | élevé | MIG-201, MIG-203 | — | BACKLOG | — | — | Plan et amont |
| [MIG-205](tickets/02-graphics/MIG-205-filigranes-groupes-et-pavage.md) Filigranes groupés et pavage | 02 | P0 | L | élevé | MIG-204 | — | BACKLOG | — | — | Plan et amont |
| [MIG-209](tickets/02-graphics/MIG-209-composition-ordonnee-et-revue-graphique.md) Composition ordonnée et revue graphique | 02 | P0 | L | élevé | MIG-202, MIG-205 | — | BACKLOG | — | — | Plan et amont |
| [MIG-301](tickets/03-annotations/MIG-301-annotations-importees-markup-et-commentaires.md) Annotations importées, markup et commentaires | 03 | P1 | L | élevé | MIG-209 | — | BACKLOG | — | — | Plan et amont |
| [MIG-302](tickets/03-annotations/MIG-302-lecture-et-classification-des-formulaires.md) Lecture et classification des formulaires | 03 | P0 | L | élevé | MIG-209 | — | BACKLOG | — | — | Plan et amont |
| [MIG-303](tickets/03-annotations/MIG-303-sauvegarde-des-valeurs-et-verrouillage.md) Sauvegarde des valeurs et verrouillage | 03 | P0 | L | critique | MIG-302 | — | BACKLOG | — | — | Plan et amont |
| [MIG-304](tickets/03-annotations/MIG-304-aplatissements-selectifs.md) Aplatissements sélectifs | 03 | P0 | L | élevé | MIG-301, MIG-303 | — | BACKLOG | — | — | Plan et amont |
| [MIG-309](tickets/03-annotations/MIG-309-revue-annotations-et-formulaires.md) Revue annotations et formulaires | 03 | P0 | M | élevé | MIG-304 | — | BACKLOG | — | — | Plan et amont |
| [MIG-401](tickets/04-advanced/MIG-401-index-natif-et-ocr-progressif-du-biffage.md) Index natif et OCR progressif du biffage | 04 | P0 | L | critique | MIG-309, MIG-017, MIG-501 | — | BACKLOG | — | — | Plan et amont |
| [MIG-402](tickets/04-advanced/MIG-402-resolution-exacte-des-occurrences.md) Résolution exacte des occurrences | 04 | P0 | L | critique | MIG-401 | — | BACKLOG | — | — | Plan et amont |
| [MIG-403](tickets/04-advanced/MIG-403-extraction-des-spans-et-compatibilite-des-fontes.md) Extraction des spans et compatibilité des fontes | 04 | P0 | L | élevé | MIG-309 | — | BACKLOG | — | — | Plan et amont |
| [MIG-404](tickets/04-advanced/MIG-404-remplacement-de-texte-apercu-et-reindexation.md) Remplacement de texte, aperçu et réindexation | 04 | P0 | L | critique | MIG-403, MIG-401 | — | BACKLOG | — | — | Plan et amont |
| [MIG-405](tickets/04-advanced/MIG-405-reconstruction-irreversible-de-la-copie-biffee.md) Reconstruction irréversible de la copie biffée | 04 | P0 | L | critique | MIG-402, MIG-404 | — | BACKLOG | — | — | Plan et amont |
| [MIG-406](tickets/04-advanced/MIG-406-contre-expertise-independante-de-confidentialite.md) Contre-expertise indépendante de confidentialité | 04 | P0 | L | critique | MIG-405 | — | BACKLOG | — | — | Plan et amont |
| [MIG-409](tickets/04-advanced/MIG-409-revue-de-surete-et-des-interactions-complexes.md) Revue de sûreté et des interactions complexes | 04 | P0 | M | critique | MIG-406 | — | BACKLOG | — | — | Plan et amont |
| [MIG-501](tickets/05-ocr-conversions/MIG-501-pdf-ocrise-rotation-et-langues-hors-ligne.md) PDF OCRisé, rotation et langues hors ligne | 05 | P0 | L | critique | MIG-109, MIG-017 | — | BACKLOG | — | — | Plan et amont |
| [MIG-502](tickets/05-ocr-conversions/MIG-502-orchestration-des-conversions-et-noms.md) Orchestration des conversions et noms | 05 | P0 | L | élevé | MIG-501 | — | BACKLOG | — | — | Plan et amont |
| [MIG-503](tickets/05-ocr-conversions/MIG-503-conversion-txt-et-html-autonome.md) Conversion TXT et HTML autonome | 05 | P1 | M | élevé | MIG-502 | — | BACKLOG | — | — | Plan et amont |
| [MIG-504](tickets/05-ocr-conversions/MIG-504-conversion-png-jpeg-et-zip.md) Conversion PNG, JPEG et ZIP | 05 | P1 | M | élevé | MIG-502 | — | BACKLOG | — | — | Plan et amont |
| [MIG-505](tickets/05-ocr-conversions/MIG-505-docx-visuel.md) DOCX visuel | 05 | P1 | L | élevé | MIG-502, MIG-018 | — | BACKLOG | — | — | Plan et amont |
| [MIG-506](tickets/05-ocr-conversions/MIG-506-docx-editable-et-heuristiques-de-mise-en-page.md) DOCX éditable et heuristiques de mise en page | 05 | P0 | L | critique | MIG-505 | — | BACKLOG | — | — | Plan et amont |
| [MIG-509](tickets/05-ocr-conversions/MIG-509-revue-ocr-conversion-et-exports-combines.md) Revue OCR, conversion et exports combinés | 05 | P0 | L | critique | MIG-503, MIG-504, MIG-506, MIG-409 | — | BACKLOG | — | — | Plan et amont |
| [MIG-601](tickets/06-resilience/MIG-601-ressources-file-et-annulation.md) Ressources, file et annulation | 06 | P1 | L | élevé | MIG-509 | — | BACKLOG | — | — | Plan et amont |
| [MIG-602](tickets/06-resilience/MIG-602-diagnostic-local-pour-developpeurs.md) Diagnostic local pour développeurs | 06 | P2 | M | élevé | MIG-509 | — | BACKLOG | — | — | Plan et amont |
| [MIG-603](tickets/06-resilience/MIG-603-campagne-de-pannes-bornes-et-recuperation.md) Campagne de pannes, bornes et récupération | 06 | P0 | L | critique | MIG-601, MIG-602 | — | BACKLOG | — | — | Plan et amont |
| [MIG-609](tickets/06-resilience/MIG-609-revue-des-budgets-et-de-la-bascule-reversible.md) Revue des budgets et de la bascule réversible | 06 | P0 | L | élevé | MIG-603 | — | BACKLOG | — | — | Plan et amont |
| [MIG-701](tickets/07-distribution/MIG-701-installation-windows-x64-hors-ligne.md) Installation Windows x64 hors ligne | 07 | P0 | L | critique | MIG-609 | — | BACKLOG | — | — | Plan et amont |
| [MIG-702](tickets/07-distribution/MIG-702-installation-linux-amd64-hors-ligne.md) Installation Linux amd64 hors ligne | 07 | P0 | L | critique | MIG-609 | — | BACKLOG | — | — | Plan et amont |
| [MIG-703](tickets/07-distribution/MIG-703-installation-macos-et-qualification-webkit.md) Installation macOS et qualification WebKit | 07 | P0 | L | critique | MIG-609 | — | BACKLOG | — | — | Plan et amont |
| [MIG-704](tickets/07-distribution/MIG-704-correspondance-binaires-sources-et-notices.md) Correspondance binaires, sources et notices | 07 | P0 | L | critique | MIG-701, MIG-702, MIG-703 | — | BACKLOG | — | — | Plan et amont |
| [MIG-709](tickets/07-distribution/MIG-709-revue-installee-des-candidats-natifs.md) Revue installée des candidats natifs | 07 | P0 | L | critique | MIG-704 | — | BACKLOG | — | — | Plan et amont |
| [MIG-801](tickets/08-retirement/MIG-801-repetition-de-bascule-et-visa-de-retrait.md) Répétition de bascule et visa de retrait | 08 | P0 | L | critique | MIG-709 | — | BACKLOG | — | — | Plan et amont |
| [MIG-802](tickets/08-retirement/MIG-802-retrait-de-fastapi-et-python-du-produit.md) Retrait de FastAPI et Python du produit | 08 | P0 | L | critique | MIG-801 | — | BACKLOG | — | — | Plan et amont |
| [MIG-803](tickets/08-retirement/MIG-803-separation-definitive-qa-et-chaine-produit.md) Séparation définitive QA et chaîne produit | 08 | P0 | L | élevé | MIG-802 | — | BACKLOG | — | — | Plan et amont |
| [MIG-809](tickets/08-retirement/MIG-809-requalification-apres-retrait.md) Requalification après retrait | 08 | P0 | L | critique | MIG-803 | — | BACKLOG | — | — | Plan et amont |
| [MIG-901](tickets/09-final-validation/MIG-901-documentation-du-produit-et-de-la-maintenance.md) Documentation du produit et de la maintenance | 09 | P1 | M | élevé | MIG-809 | — | BACKLOG | — | — | Plan et amont |
| [MIG-902](tickets/09-final-validation/MIG-902-campagne-finale-de-non-regression.md) Campagne finale de non-régression | 09 | P0 | L | critique | MIG-901 | — | BACKLOG | — | — | Plan et amont |
| [MIG-909](tickets/09-final-validation/MIG-909-dossier-de-decision-de-la-candidate.md) Dossier de décision de la candidate | 09 | P0 | L | critique | MIG-902 | — | BACKLOG | — | — | Plan et amont |
