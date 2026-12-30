# Registre officiel d’intégration

PLAN_APPROVED
PLAN_DECISION 2026-12-15 be3a13f56ba0c72282a040cc21c2118e9974bf20 Mainteneur du projet, décision explicite après ARCH-003, lancement progressif sous dépendances, critères d’acceptation et portes du programme.

[Décision et limites du mandat](PLAN_APPROVAL.md) · [Plan](MIGRATION_PLAN.md) · [Graphe](DEPENDENCIES.md) · [Protocole](AGENTS.md). Codex tient le registre en tant que coordinateur et intégrateur. L’accord ne lève aucun blocage technique et ne décide aucun ADR. Une cellule vide est représentée par un tiret long. Les dépendances restent obligatoires.

Les colonnes Modèle, Effort et Revue sont des recommandations d’affectation et le domaine de contrôle obligatoire. Agent reste réservé à l’identité de l’exécutant. Les conditions d’escalade et les critères ajoutés figurent au §15 de chaque fiche. La dernière valeur amendée prime sur l’en-tête et le §4 historiques. Lire les [conditions d’entrée](MIGRATION_PLAN.md), les [preuves manquantes](ARCH-003_PLAN_REMEDIATION.md) et les [commandes de la première vague](FIRST_WAVE.md).

Pour DONE, inscrire dans Commits les SHA complets **intégrés** séparés par une virgule et une espace. Garder les correspondances d’origine, base, rapport, tests et visas en §17. Le contrôle Git vérifie l’ascendance à HEAD. Le coordinateur vérifie le contenu et l’autorité des décisions.

READY indique qu’une réservation peut être instruite. Avant IN_PROGRESS, le coordinateur confirme auteur, relecteur distinct, périmètre, outillage, hôte, créneau et verrous dans un commit dédié. L’agent et la branche restent vides jusque-là. Les [conditions locales de la première vague](FIRST_WAVE.md) précisent les moyens à réunir, notamment pour les essais desktop. Le profil DOC reste obligatoire avant validation.

| ID et spécification | Lot | Priorité | Complexité | Risque | Dépendances | Modèle | Effort | Revue indépendante | Agent | Statut | Branche | Commits | Blocages |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [MIG-001](tickets/00-foundation/MIG-001-provenance-et-compatibilite-des-composants.md) Provenance et compatibilité des composants | 00 | P0 | L | critique | — | Astra 6.3 | High | droits des composants | — | BLOCKED | — | — | C1 et A1 · droits, sources, notices, cibles et visas non établis. [Preuves et reprise](MIG-001_REPRISE.md) |
| [MIG-002](tickets/00-foundation/MIG-002-reference-desktop-et-budgets-reproductibles.md) Référence desktop et budgets reproductibles | 00 | P0 | L | critique | — | Sol | High | mesure desktop | — | READY | — | — | — |
| [MIG-003](tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md) Manifeste du corpus et oracles synthétiques | 00 | P0 | M | élevé | — | Sol | High | oracles PDF | Codex | DONE | agent/20261216T213020267043Z | 52a7a3c561bcd1d4a1d192b289b5b72d4b31b04a, cd143e638caf2c8ef5ba4852555cae3ee3af0713 | — |
| [MIG-004](tickets/00-foundation/MIG-004-reproduction-historique-en-presentation-et-a-lexport.md) Reproduction historique en présentation et à l’export | 00 | P0 | L | élevé | — | Sol | High | QA de présentation | — | READY | — | — | — |
| [MIG-005](tickets/00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md) Schéma commun et règles de compatibilité | 00 | P0 | L | critique | — | Astra 6.3 | Extra High | contrat UI, shell, moteur et QA | Codex | DONE | migration/MIG-005-schema-commun | 350d0f3e1f44c7f05db53eaaa199c1c4421a63e1, 5bf1c3b2f41eb1b49d1435d6e7ccc1f1a130a1b0 | — |
| [MIG-006](tickets/00-foundation/MIG-006-ouverture-composition-et-ecriture-mupdf-rs.md) Ouverture, composition et écriture MuPDF-rs | 00 | P0 | L | critique | MIG-001, MIG-003 | Astra 6.3 | Extra High | greffe PDF et ABI | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-007](tickets/00-foundation/MIG-007-mesure-ipc-et-decision-worker.md) Mesure IPC et décision worker | 00 | P0 | L | élevé | MIG-002, MIG-005, MIG-006 | Astra 6.3 | Extra High | IPC et sûreté du processus | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-008](tickets/00-foundation/MIG-008-qualification-ffi-secrets-et-objets-pdf.md) Qualification FFI, secrets et objets PDF | 00 | P0 | L | critique | MIG-006 | Astra 6.3 | Extra High | sécurité FFI | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-009](tickets/00-foundation/MIG-009-comparateur-differentiel-et-reference-python.md) Comparateur différentiel et référence Python | 00 | P0 | L | critique | MIG-003, MIG-005 | Sol | High | différentiel indépendant | — | READY | — | — | — |
| [MIG-010](tickets/00-foundation/MIG-010-core-interne-et-adaptateur-borne.md) Core interne et adaptateur borné | 00 | P0 | L | critique | MIG-007, MIG-008, MIG-009, MIG-017, MIG-018, MIG-020 | Astra 6.3 | Extra High | architecture et FFI | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-011](tickets/00-foundation/MIG-011-facade-typescript-et-adaptateur-historique.md) Façade TypeScript et adaptateur historique | 00 | P0 | L | élevé | MIG-001, MIG-002, MIG-009 | Sol | High | compatibilité frontend et effets disque | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-012](tickets/00-foundation/MIG-012-supervision-ipc-et-selection-par-requete.md) Supervision, IPC et sélection par requête | 00 | P0 | L | critique | MIG-010, MIG-011 | Astra 6.3 | Extra High | supervision, IPC et ACL | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-013](tickets/00-foundation/MIG-013-controles-continus-sur-le-graphe-rust.md) Contrôles continus sur le graphe Rust | 00 | P0 | M | élevé | MIG-010 | Sol | High | CI multiplateforme | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-014](tickets/00-foundation/MIG-014-e2e-de-la-webview-et-de-lipc-reel.md) E2E de la WebView et de l’IPC réel | 00 | P0 | L | élevé | MIG-012, MIG-013 | Sol | High | WebView et droits IPC | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-015](tickets/00-foundation/MIG-015-assemblage-de-transition-et-inventaire-par-cible.md) Assemblage de transition et inventaire par cible | 00 | P0 | L | élevé | MIG-012, MIG-013 | Astra 6.3 | High | build et installation | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-016](tickets/00-foundation/MIG-016-traitement-des-anomalies-historiques-confirmees.md) Traitement des anomalies historiques confirmées | 00 | P0 | L | élevé | MIG-004, MIG-011 | Sol | High | régression historique | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-017](tickets/00-foundation/MIG-017-preuve-ocr-natif-et-orientation.md) Preuve OCR natif et orientation | 00 | P0 | L | critique | MIG-006 | Astra 6.3 | High | OCR natif et sûreté C | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-018](tickets/00-foundation/MIG-018-choix-docx-editable-et-visuel.md) Choix DOCX éditable et visuel | 00 | P0 | L | critique | MIG-006 | Astra 6.3 | High | DOCX et sûreté du writer | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-019](tickets/00-foundation/MIG-019-revue-des-fondations.md) Revue des fondations | 00 | P0 | M | critique | MIG-014, MIG-015, MIG-016 | Astra 6.3 | Extra High | revue G00 et distribution | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-020](tickets/00-foundation/MIG-020-compilation-rust-c-et-paquet-temoin-autonome.md) Compilation Rust/C et paquet témoin autonome | 00 | P0 | L | critique | MIG-001 | Astra 6.3 | High | construction native et ABI | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-100](tickets/01-documents/MIG-100-metadonnees-signatures-numeriques-et-sauvegardes.md) Métadonnées, signatures numériques et sauvegardes | 01 | P0 | L | élevé | MIG-101 | Astra 6.3 | High | politique de signature | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-101](tickets/01-documents/MIG-101-sources-immuables-inspection-et-dechiffrement.md) Sources immuables, inspection et déchiffrement | 01 | P0 | L | élevé | MIG-019 | Astra 6.3 | High | droits et données temporaires | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-102](tickets/01-documents/MIG-102-geometrie-pdf-et-occurrences.md) Géométrie PDF et occurrences | 01 | P0 | L | élevé | MIG-019 | Sol | High | géométrie PDF | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-103](tickets/01-documents/MIG-103-organisation-extraction-et-fusion.md) Organisation, extraction et fusion | 01 | P0 | L | critique | MIG-101, MIG-102 | Astra 6.3 | High | intégrité du graphe PDF | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-104](tickets/01-documents/MIG-104-liens-internes-uri-et-signets.md) Liens internes, URI et signets | 01 | P0 | L | élevé | MIG-103 | Sol | High | navigation et structure PDF | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-105](tickets/01-documents/MIG-105-images-ouvertes-comme-documents.md) Images ouvertes comme documents | 01 | P1 | L | élevé | MIG-101, MIG-102 | Sol | High | décodage et budgets image | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-106](tickets/01-documents/MIG-106-finalisation-standard-chiffrement-et-permissions.md) Finalisation standard, chiffrement et permissions | 01 | P0 | L | critique | MIG-100, MIG-103 | Astra 6.3 | High | finalisation PDF et cryptographie | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-107](tickets/01-documents/MIG-107-enregistrement-transactionnel-et-reprise.md) Enregistrement transactionnel et reprise | 01 | P0 | L | critique | MIG-106 | Astra 6.3 | Extra High | transactions disque | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-108](tickets/01-documents/MIG-108-compression-conservatrice-par-ressource.md) Compression conservatrice par ressource | 01 | P1 | L | élevé | MIG-106 | Sol | High | compression et ressources | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-109](tickets/01-documents/MIG-109-revue-des-operations-documentaires.md) Revue des opérations documentaires | 01 | P0 | M | élevé | MIG-104, MIG-105, MIG-107, MIG-108 | Astra 6.3 | Extra High | revue G01 et intégrité | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-201](tickets/02-graphics/MIG-201-ressources-signatures-visuelles-et-crop.md) Ressources, signatures visuelles et crop | 02 | P1 | L | élevé | MIG-109 | Sol | High | images et transparence | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-202](tickets/02-graphics/MIG-202-formes-traces-et-masque-visuel.md) Formes, tracés et masque visuel | 02 | P1 | M | élevé | MIG-109 | Sol | High | tracés et visibilité | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-203](tickets/02-graphics/MIG-203-ajout-de-texte-et-pipeline-de-fontes.md) Ajout de texte et pipeline de fontes | 02 | P0 | L | élevé | MIG-109 | Sol | High | fontes et métriques | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-204](tickets/02-graphics/MIG-204-tampons-texte-date-et-image.md) Tampons texte, date et image | 02 | P1 | L | élevé | MIG-201, MIG-203 | Sol | High | tampons et signatures | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-205](tickets/02-graphics/MIG-205-filigranes-groupes-et-pavage.md) Filigranes groupés et pavage | 02 | P0 | L | élevé | MIG-204 | Sol | High | filigranes et présentation | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-209](tickets/02-graphics/MIG-209-composition-ordonnee-et-revue-graphique.md) Composition ordonnée et revue graphique | 02 | P0 | L | élevé | MIG-202, MIG-205 | Astra 6.3 | High | revue G02 graphique | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-301](tickets/03-annotations/MIG-301-annotations-importees-markup-et-commentaires.md) Annotations importées, markup et commentaires | 03 | P1 | L | élevé | MIG-209 | Sol | High | annotations et apparences | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-302](tickets/03-annotations/MIG-302-lecture-et-classification-des-formulaires.md) Lecture et classification des formulaires | 03 | P0 | L | élevé | MIG-109 | Sol | High | lecture AcroForm | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-303](tickets/03-annotations/MIG-303-sauvegarde-des-valeurs-et-verrouillage.md) Sauvegarde des valeurs et verrouillage | 03 | P0 | L | critique | MIG-302 | Astra 6.3 | High | écriture AcroForm | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-304](tickets/03-annotations/MIG-304-aplatissements-selectifs.md) Aplatissements sélectifs | 03 | P0 | L | élevé | MIG-301, MIG-303 | Sol | High | aplatissement sélectif | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-309](tickets/03-annotations/MIG-309-revue-annotations-et-formulaires.md) Revue annotations et formulaires | 03 | P0 | M | élevé | MIG-304 | Astra 6.3 | High | revue G03 des formulaires | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-401](tickets/04-advanced/MIG-401-index-natif-et-ocr-progressif-du-biffage.md) Index natif et OCR progressif du biffage | 04 | P0 | L | critique | MIG-209, MIG-501 | Astra 6.3 | High | index et exhaustivité OCR | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-402](tickets/04-advanced/MIG-402-resolution-exacte-des-occurrences.md) Résolution exacte des occurrences | 04 | P0 | L | critique | MIG-401 | Astra 6.3 | High | résolution des occurrences | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-403](tickets/04-advanced/MIG-403-extraction-des-spans-et-compatibilite-des-fontes.md) Extraction des spans et compatibilité des fontes | 04 | P0 | L | élevé | MIG-203 | Sol | High | extraction et empreintes | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-404](tickets/04-advanced/MIG-404-remplacement-de-texte-apercu-et-reindexation.md) Remplacement de texte, aperçu et réindexation | 04 | P0 | L | critique | MIG-403, MIG-401 | Astra 6.3 | High | édition et réindexation | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-405](tickets/04-advanced/MIG-405-reconstruction-irreversible-de-la-copie-biffee.md) Reconstruction irréversible de la copie biffée | 04 | P0 | L | critique | MIG-309, MIG-402, MIG-404 | Astra 6.3 | Extra High | confidentialité et reconstruction | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-406](tickets/04-advanced/MIG-406-contre-expertise-independante-de-confidentialite.md) Contre-expertise indépendante de confidentialité | 04 | P0 | L | critique | MIG-405 | Astra 6.3 | Extra High | expertise de confidentialité hors MuPDF | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-409](tickets/04-advanced/MIG-409-revue-de-surete-et-des-interactions-complexes.md) Revue de sûreté et des interactions complexes | 04 | P0 | M | critique | MIG-406 | Astra 6.3 | Extra High | revue G04 indépendante | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-501](tickets/05-ocr-conversions/MIG-501-pdf-ocrise-rotation-et-langues-hors-ligne.md) PDF OCRisé, rotation et langues hors ligne | 05 | P0 | L | critique | MIG-109 | Sol | High | OCR et session temporaire | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-502](tickets/05-ocr-conversions/MIG-502-orchestration-des-conversions-et-noms.md) Orchestration des conversions et noms | 05 | P0 | L | élevé | MIG-501 | Sol | High | contrat de conversion | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-503](tickets/05-ocr-conversions/MIG-503-conversion-txt-et-html-autonome.md) Conversion TXT et HTML autonome | 05 | P1 | M | élevé | MIG-502 | Sol | High | autonomie HTML | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-504](tickets/05-ocr-conversions/MIG-504-conversion-png-jpeg-et-zip.md) Conversion PNG, JPEG et ZIP | 05 | P1 | M | élevé | MIG-502 | Sol | High | images et archive ZIP | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-505](tickets/05-ocr-conversions/MIG-505-docx-visuel.md) DOCX visuel | 05 | P1 | L | élevé | MIG-502 | Sol | High | OOXML visuel | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-506](tickets/05-ocr-conversions/MIG-506-docx-editable-et-heuristiques-de-mise-en-page.md) DOCX éditable et heuristiques de mise en page | 05 | P0 | L | critique | MIG-505 | Sol | High | DOCX éditable | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-509](tickets/05-ocr-conversions/MIG-509-revue-ocr-conversion-et-exports-combines.md) Revue OCR, conversion et exports combinés | 05 | P0 | L | critique | MIG-503, MIG-504, MIG-506, MIG-409 | Astra 6.3 | High | revue G05 et confidentialité | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-601](tickets/06-resilience/MIG-601-ressources-file-et-annulation.md) Ressources, file et annulation | 06 | P1 | L | élevé | MIG-109 | Sol | High | ressources et annulation | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-602](tickets/06-resilience/MIG-602-diagnostic-local-pour-developpeurs.md) Diagnostic local pour développeurs | 06 | P2 | M | élevé | MIG-019 | Sol | High | diagnostic et vie privée | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-603](tickets/06-resilience/MIG-603-campagne-de-pannes-bornes-et-recuperation.md) Campagne de pannes, bornes et récupération | 06 | P0 | L | critique | MIG-509, MIG-601, MIG-602 | Astra 6.3 | High | résilience et reprise | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-609](tickets/06-resilience/MIG-609-revue-des-budgets-et-de-la-bascule-reversible.md) Revue des budgets et de la bascule réversible | 06 | P0 | L | élevé | MIG-603 | Astra 6.3 | High | revue G06 des budgets | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-701](tickets/07-distribution/MIG-701-installation-windows-x64-hors-ligne.md) Installation Windows x64 hors ligne | 07 | P0 | L | critique | MIG-609 | Sol | High | installation Windows | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-702](tickets/07-distribution/MIG-702-installation-linux-amd64-hors-ligne.md) Installation Linux amd64 hors ligne | 07 | P0 | L | critique | MIG-609 | Sol | High | installation Linux | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-703](tickets/07-distribution/MIG-703-installation-macos-et-qualification-webkit.md) Installation macOS et qualification WebKit | 07 | P0 | L | critique | MIG-609 | Sol | High | installation macOS | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-704](tickets/07-distribution/MIG-704-correspondance-binaires-sources-et-notices.md) Correspondance binaires, sources et notices | 07 | P0 | L | critique | MIG-701, MIG-702, MIG-703 | Astra 6.3 | High | inventaire binaire et droits | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-709](tickets/07-distribution/MIG-709-revue-installee-des-candidats-natifs.md) Revue installée des candidats natifs | 07 | P0 | L | critique | MIG-704 | Astra 6.3 | High | revue G07 de distribution | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-801](tickets/08-retirement/MIG-801-repetition-de-bascule-et-visa-de-retrait.md) Répétition de bascule et visa de retrait | 08 | P0 | L | critique | MIG-709 | Astra 6.3 | Extra High | visa de retrait et restauration | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-802](tickets/08-retirement/MIG-802-retrait-de-fastapi-et-python-du-produit.md) Retrait de FastAPI et Python du produit | 08 | P0 | L | critique | MIG-801 | Astra 6.3 | Extra High | retrait du service produit | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-803](tickets/08-retirement/MIG-803-separation-definitive-qa-et-chaine-produit.md) Séparation définitive QA et chaîne produit | 08 | P0 | L | élevé | MIG-802 | Sol | High | CI et isolement de la référence | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-809](tickets/08-retirement/MIG-809-requalification-apres-retrait.md) Requalification après retrait | 08 | P0 | L | critique | MIG-803 | Astra 6.3 | Extra High | revue G08 après retrait | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-901](tickets/09-final-validation/MIG-901-documentation-du-produit-et-de-la-maintenance.md) Documentation du produit et de la maintenance | 09 | P1 | M | élevé | MIG-809 | Sol | Medium | guides et reproductibilité | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-902](tickets/09-final-validation/MIG-902-campagne-finale-de-non-regression.md) Campagne finale de non-régression | 09 | P0 | L | critique | MIG-809 | Sol | High | campagne finale indépendante | — | BACKLOG | — | — | Prérequis non intégrés |
| [MIG-909](tickets/09-final-validation/MIG-909-dossier-de-decision-de-la-candidate.md) Dossier de décision de la candidate | 09 | P0 | L | critique | MIG-901, MIG-902 | Astra 6.3 | Extra High | revue G09 et décision humaine | — | BACKLOG | — | — | Prérequis non intégrés |

## Décision de coordination du 16 décembre 2026

**MIG-001 · READY → BLOCKED** sur demande du mainteneur. Codex, coordinateur, retient la proposition du [§16](tickets/00-foundation/MIG-001-provenance-et-compatibilite-des-composants.md#16-journal-dexécution). Tentative exceptionnelle sans réservation préalable, aucune attribution rétroactive ni validation. Réalisation `b4e918de24e16ace3af88132112cdbd0d00562ca` et rapport `d5dbdffdb9b9ea2da10e62a7b2a66c1e96398fa1` sur la branche centrale. Voir les [SHA d’origine et résultats](MIG-001_REPRISE.md) et le [suivi de la notice](../../experiments/migration-native/MIG-001/README.md) à `1d756dcaf029f26d66b9187f3fe0c432d1dfcb74`.

C2 et le refus C3 sont reproduits. Les 479 lignes principales restent sans approbateur et les 20 configurations sans preuve binaire. Les contrôles documentaires corrigés ne lèvent aucune suspension. MIG-006, MIG-011 et MIG-020 restent fermés. Avant retour à READY, faire arbitrer cibles et périmètre, instruire les droits distincts par artefact, préciser les preuves accessibles sur machine propre et réunir les moyens et le tiers indépendant prévus au §15. Le coordinateur réexamine ces éléments avant toute nouvelle réservation. La reprise devra compléter C1 et A1 et rejouer les contrôles sans dérogation.

## Décision de coordination du 19 décembre 2026

**MIG-003 · IN_PROGRESS → VALIDATED.** Le mainteneur, relecteur indépendant désigné, confirme sa revue et valide la réalisation `d0ded97ba2e443a9ce78622a0f931a85df0d492b` et le rapport `1271d8091b49a0bd450c8e421be009d6170988df`. Il demande de poursuivre sur la branche de migration, sans fusion sur `main`. Le verdict est consigné au [§17 de la fiche sur la branche de session](tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md#17-revue-et-intégration).

La réalisation reste à intégrer sur `migration/python-to-native` après réception du relevé de comparaison pré-intégration avec `main` du dépôt de référence. Cette référence est absente dans le clone de session. Les SHA intégrés et le passage à DONE seront enregistrés après les contrôles d’intégration.

## Clôture de MIG-003 du 19 décembre 2026

**MIG-003 · VALIDATED → DONE** après intégration locale autorisée et contrôles sur les commits intégrés. Rapport d’intégration `5df7e809c655c484aeeb61974337238ea100901f`. [Revue, correspondance des SHA et comparaison reportée](tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md#19-décembre-2026--intégration-locale).

## Décision de coordination MIG-005 du 19 décembre 2026

**MIG-005 · IN_PROGRESS → VALIDATED.** Le mainteneur du projet, relecteur indépendant désigné, donne son accord sur la réalisation `ad7b8610a039012ac8674cdb20fa80ce35b9bf8e` et le rapport `6c598d04ed666c5626053d71893f7de899669929`. [Verdict de revue](tickets/00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md#17-revue-et-intégration)

L’intégration des commits sur `migration/python-to-native` reste à autoriser et à contrôler. La référence `main` est absente dans ce clone. La comparaison pré-intégration reste due, et le report accordé pour MIG-003 ne couvre pas MIG-005. MIG-009 reste en attente des SHA intégrés de MIG-005.

## Clôture de MIG-005 du 19 décembre 2026

**MIG-005 · VALIDATED → DONE** après intégration locale autorisée et contrôles sur les commits intégrés. Rapport d’intégration `6d6bf1c647f546052159cd12ec4c956a41f9a006`. [SHA intégrés, vérifications et report de comparaison autorisé](tickets/00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md#19-décembre-2026--intégration-locale).

## Préparation de MIG-009 du 19 décembre 2026

**MIG-009 · BACKLOG → READY.** Le coordinateur vérifie les quatre SHA intégrés des parents MIG-003 et MIG-005, le corpus, le contrat et les moyens du banc Python local. Le périmètre utilise la référence historique, les lecteurs QA indépendants et un adaptateur de test. Les droits des composants candidats restent soumis à MIG-001. [Prévol des dépendances et des ressources](FIRST_WAVE.md#préparation-de-mig-009-au-19-décembre-2026) · [Message de lancement](FIRST_WAVE_PROMPTS.md#mig-009)

La préparation ne réserve ni agent ni créneau. La branche de session est préparée à partir de la tête centrale par le coordinateur. La réservation officielle, son SHA et le contrôle de session suivent le lancement par le mainteneur.

## Journal des réservations

Le coordinateur ajoute une ligne lors du passage à IN_PROGRESS, dans le même commit que l’attribution. Utiliser l’ID seul en première colonne et le SHA complet **avant** réservation en deuxième colonne. Inscrire « aucun » si aucun port n’est nécessaire. Préciser le profil système, les heures UTC de début et de fin, les chemins réservés et l’usage des ressources partagées. Consigner tout renouvellement ou transfert sur une nouvelle ligne, sans effacer l’historique. La dernière ligne d’un ID précise l’attribution, seul son statut dans la table principale autorise le travail.

| Ticket | SHA avant réservation | Agent | Relecteur indépendant | Hôte et profil | Créneau UTC | Ports | Chemins et verrous | Modèle et effort retenus |
|---|---|---|---|---|---|---|---|---|
| MIG-003 | 205811f37eef6c718aa2e0d5f90401cfd39404f1 | Codex | Mainteneur du projet (confirmé dans la session) | 394aa150bf76 · Linux x86_64 WSL2 headless · Python 3.12.16 | 2026-12-19T15:52:52Z/2026-12-19T22:00:00Z | aucun | Fiche MIG-003 et experiments/migration-native/MIG-003/ · corpus exclusif · sorties et outillage QA local isolés · aucun banc natif | Codex GPT-6 de la session · variante et effort non exposés |
| MIG-005 | 3bfea08bfe3ea5ef293f8f202680de93d97999d0 | Codex | Mainteneur du projet (confirmé dans la session) | 394aa150bf76 · Linux x86_64 WSL2 headless · Python 3.12.16, Node 22.22.0 | 2026-12-19T16:42:00Z/2026-12-20T00:42:00Z | aucun | Fiche MIG-005 et experiments/migration-native/MIG-005/ · schéma v1 exclusif · outils et sorties QA isolés · aucun banc moteur natif | Codex GPT-6 de la session · variante et effort non exposés |
| MIG-MVP-001 | 611fcf9b95387ed01ee235398dd202d8c6b71c00 | Codex | Mainteneur (revue à effectuer) | ba101f8c304f Linux x86_64 Debian 12 | 2026-12-20T11:01:00Z/2026-12-20T23:59:59Z | aucun service natif | apps/web, apps/desktop, docs, README, QA expérimentale, .cache/mvp, data/output/MIG-MVP-001 | Codex GPT-6 de la session, effort non exposé |
| MIG-MVP-002 | 01cb25c77f7cd854dc155de6f1b1350006119507 | Codex | Mainteneur (revue et recette Windows à effectuer) | 7eff5ec811b3 Debian 12 x86_64 WSL2 | 2026-12-20T12:14:47Z/2026-12-20T23:59:59Z | aucun service natif | apps/desktop, apps/web/src/native, docs, README, .gitattributes, scripts et expériences MIG-MVP-002, .cache/mvp002, data/output/MIG-MVP-002 | Codex GPT-6 de la session, variante et effort non exposés |
| MIG-MVP-002 | 5e3efc65c74e2a14cb06cdab6a92e1527ba2782e | Codex | Mainteneur (recette Windows et revue) | 1b525cfbfaf6 Debian 12 x86_64 | 2026-12-20T23:22:32Z/2026-12-21T07:22:32Z | aucun | Reprise E0425 sur agent/20261220T232232228955Z · apps/desktop, profil et tests MIG-MVP-002, .gitattributes, scripts, docs, .cache/mvp002-msvc | Codex GPT-6 de la session, variante et effort non exposés |
| MIG-MVP-003 | 4ca1ca2441dcd4d55cbd9f7e08933dcbe45b3220 | Codex | Mainteneur (recette Windows et revue) | 915f930769aa Debian 12 x86_64 | 2026-12-21T11:37:40Z/2026-12-21T23:59:59Z | Vite QA 5173 | apps/desktop, apps/web, docs, scripts, expériences MIG-MVP-003, .cache/m3 et sorties QA | Codex GPT-6 de la session, effort non exposé |
| MIG-MVP-003-REWORK-001 | e4773484d107a3d9c2722c1a9d4ec3a2dd67f40d | Codex | Mainteneur (recette et revue) | 33992421faaa Debian 12 x86_64 | 2026-12-22T09:55:00Z/2026-12-22T23:59:59Z | Vite 5173/5174, QA historique 8000 | apps/web, apps/desktop, scripts, docs, expériences migration, .cache/rework et sorties QA | Codex GPT-6, effort non exposé |
| MIG-MVP-003-REWORK-002 | 869245657273b8ac15ff455a0483cdd73c0297a6 | Codex | Mainteneur (recette et revue) | d91ed038f79b Debian 12 x86_64 | 2026-12-24T09:51:00Z/2026-12-24T23:59:59Z | Vite 5173/5174 et référence QA 8000 | apps/web, apps/desktop, scripts, docs, expériences migration, .cache/r2 et sorties QA | Codex GPT-6, effort non exposé |
| MIG-MVP-003-REWORK-003 | aec2a9d09e8a2bbbe62f0644ee34080da660e2fb | Codex | Mainteneur (recettes Windows et WSLg et revue) | Debian 12 x86-64, WebKitGTK/Xvfb | 2026-12-26 21:29Z à la remise | Vite 5173/5174/5183, référence 8000, Xvfb :77 | apps/web, apps/desktop, expériences MIG-MVP-003 et REWORK-003, documentation, .cache/rework-003 et sorties QA | Codex GPT-6, variante et effort non exposés |
| MIG-MVP-004 | e192b1ff78b17aa23d0466c2a6a92deb66524add | Codex | Mainteneur (recettes et revue) | 7b0d4cd9b45d Debian 12 x86-64 | 2026-12-27 18:10Z à la remise | Vite 5173/5174, QA 8000, Xvfb :77 | apps/web, apps/desktop, expériences migration, documentation, scripts, .cache/m4 et sorties QA | Codex GPT-6, variante et effort non exposés |
| WORKFLOW-001 | ff7880d9f47d2d73a89c6a4c62dce3eaadda160b | Codex, DEV workflow_dev | Luna si disponible, sinon revue mainteneur à organiser | /workspace · Linux x86_64 · DOC | 2026-12-28T09:26:00Z/2026-12-28T23:59:59Z | aucun | AGENTS.md, index et guides sous docs/, protocole, parité, stratégie, template, registre et fiche WORKFLOW-001 sous docs/migration-native/ · rédaction documentaire exclusive | GPT-6.2 Sol Medium demandé au lanceur pour DEV |
| INFRA-001 | 34f9dcdc89504365195beaecaa564c13a333a7bc | dev | qa indépendante Terra Medium (Luna indisponible) | /workspace · Linux · DOC | 2026-12-29T18:04:45Z/2026-12-30T23:59:59Z | aucun | scripts/agent.py, couche Make, tests agent, documentation et ticket INFRA-001, contrôleurs documentaires si nécessaire | checkout partagé, données factices exclusivement |
| INFRA-001 | f9b69bb412299fdbe2278f54e6342e8dc0a5d1ed | Codex | Terra Medium indépendante (Luna indisponible) | /workspace · Linux · DOC | 2026-12-29T18:52:58Z/2026-12-30T23:59:59Z | aucun | Procédure de libération INFRA-001, tests factices, documentation et ticket | Transfert autorisé par le mainteneur ; aucun nettoyage réel |
| QA-CORPUS-001 | d7e09b4e4dc62bf0921e939b026775554b2e15e7 | dev corpus | QA indépendante Terra Medium en repli | /workspace · Linux x86_64 · DOC | 2026-12-30T14:50:10Z/2026-12-30T23:59:59Z | aucun | experiments/migration-native/QA-CORPUS-001/, fiche et documentation QA, registre · aucun produit | Sol High demandé pour DEV ; modèle QA selon disponibilité |
| INFRA-002 | 41eba1483b04828069ecfb6c8736b711706275dd | infra002_dev | QA Terra Medium si Luna indisponible | /workspace · Linux · DOC | 2026-12-30T18:42:40Z/2026-12-31T23:59:59Z | aucun | Lanceur, Compose agent, tests synthétiques et documentation INFRA-002 | Mandat direct du mainteneur, registre central migration/python-to-native à c82d66dce349677b6ef381243fc4e11de380f910 |
| INFRA-002 | dfb3ae169aaf1a8d25e51ba77f0129668c864023 | Codex | QA Terra Medium indépendante | /workspace · Linux · DOC | 2026-12-30T18:57:39Z/2026-12-31T23:59:59Z | aucun | Garde .env suivi, tests ciblés, ticket et registre | Troisième cycle autorisé explicitement, données factices uniquement |
| PAGES-001 | 9a95b260b033347da03a9d62a978c3743451f9f2 | pages_dev | pages_qa (Terra Medium) | /workspace · Linux x86_64 · natif | 2026-12-30T20:45:34Z/2026-12-31T23:59:59Z | aucun réservé | apps/desktop, apps/web, expériences synthétiques QA, documentation et registre · accès privé interdit | DEV Sol High demandé ; QA Terra Medium distincte ; orchestration modèle non attesté |
| WORKFLOW-001 | f2d261837d61b06ef4e383525a19335d3306a4d7 | Codex | Luna si disponible, sinon Terra en contexte neuf | /workspace · Linux x86_64 · DOC | 2026-12-28T10:04:00Z/2026-12-28T23:59:59Z | aucun | Contrôleurs du registre et des liens, tests ciblés, index des fonctionnalités, registre et rapport WORKFLOW-001 | Codex en réalisation, variante et effort non exposés |

## Mandats documentaires et par fonctionnalité

Le mainteneur a mandaté directement WORKFLOW-001 sur la branche de session. Les mandats de cette table partagent la réservation unique du registre avec les lignes MIG et les missions transversales. Le tableau historique et son graphe restent les références de couverture de la migration.

Voir le [modèle par fonctionnalité](FEATURE_TICKET_TEMPLATE.md) et les [briefs à instruire](../features/README.md#briefs-à-instruire). Les briefs attendent un mandat et une inscription au registre avant réservation. Le [workflow](../agent-workflow.md#état-de-reprise-et-registre) définit la correspondance avec les statuts historiques.

| Mandat | Agent | Statut | Branche |
|---|---|---|---|
| [WORKFLOW-001](tickets/WORKFLOW-001.md) | Codex | VALIDATED | agent/20261228T095356153328Z |
| [INFRA-001](tickets/INFRA-001.md) | Codex | VALIDATED | agent/20261229T184544577775Z |
| [QA-CORPUS-001](tickets/QA-CORPUS-001.md) | dev corpus | REVIEW | agent/20261230T144910878245Z |
| [INFRA-002](tickets/INFRA-002.md) | Codex | REVIEW | agent/20261230T185548302928Z |
| [PAGES-001](tickets/PAGES-001.md) | pages_dev | IN_PROGRESS | agent/20261230T201626258920Z |

**30 décembre 2026 · passage autorisé à PAGES-001.** Le mainteneur accepte le périmètre livré INFRA-002 par son instruction de passage. Référence de livraison et rapport QA `9a95b260b033347da03a9d62a978c3743451f9f2` ; QA PASS limitée au troisième correctif, essais Podman et cycle réel NOT_RUN, USER NOT_RUN et intégration PENDING. La qualification du montage après renouvellement reste à consigner séparément. Aucune réserve ni aucun NOT_RUN ne devient PASS. Référence centrale et base avant réservation identiques : `9a95b260b033347da03a9d62a978c3743451f9f2`.

**30 décembre 2026 · remise QA-CORPUS-001.** Candidat corrigé `011a0f291123e786f5a6d95c58a3992382025e68`, QA indépendante sur `4ce349b02c1dff049d35f6bb3de69e3c46ef6dff`, rapport `faf03c7`. Contrôles publics et correctif rejoués ; verdict global PARTIAL, Q01 privé NOT_RUN, USER NOT_RUN et intégration PENDING. Au prévol, une recherche de noms a retourné trois chemins dans le `/workspace` de la session ; `git check-ignore` les a reconnus ignorés et `git ls-files` n'a retourné aucun fichier suivi sous ce répertoire. Ces commandes ne démontrent ni présence sur le workspace hôte, ni copie conforme, ni persistance après la session. Aucune lecture ni empreinte des fichiers privés n'a été effectuée ; voir la [rectification](tickets/QA-CORPUS-001.md#rectification-du-prévol-des-références-privées). Réservation de réalisation rendue ; arbitrage sur Q01 et recette mainteneur restent à faire. Aucune parité produit déduite.

**30 décembre 2026 · passage autorisé à QA-CORPUS-001.** Le mainteneur accepte INFRA-001 dans son périmètre livré avec ses réserves, par instruction de passage au présent mandat. Référence de la dernière reprise : `5119f84d98771f0b0479ba151371c86b614e5342`, QA PASS limitée à cette reprise ; QA antérieure avec I10 NOT_RUN. Aucun montage Podman réel, nettoyage réel ou recette de libération réelle n'a été exécuté ; la procédure de libération conserve ses conditions de revue, exclusivité et autorisation par fichier. USER recette NOT_RUN et intégration PENDING, sans SHA intégré. Cette acceptation ne transforme aucune réserve en PASS. Base de réservation : `d7e09b4e4dc62bf0921e939b026775554b2e15e7`, également référence locale du registre central ; aucun changement de branche ni intégration autorisée.

**29 décembre 2026 · passage autorisé à INFRA-001.** Le mainteneur accepte le périmètre documentaire de WORKFLOW-001, candidat `8650f23f008aba008b772959879aef47caff16ae` ; QA PASS, USER NOT_RUN et intégration PENDING restent distincts. Référence locale du registre central `migration/python-to-native` : `34f9dcdc89504365195beaecaa564c13a333a7bc`. Réservation INFRA-001 sur la branche de session, base de départ : commit de réservation contenant cette entrée.

**28 décembre 2026.** [Remise et recette WORKFLOW-001](tickets/WORKFLOW-001.md#exécution-du-28-décembre-2026).
Candidat `64d00f1ced989bd33842ed9f000016922fe98362`. QA indépendante par
`workflow_qa`, Luna indisponible. Qualification FAIL sur l’inventaire fermé
de `check.py` et le lien du README MuPDF. USER reste NOT_RUN, intégration PENDING.
Reprise après arbitrage du mainteneur sur les contrôles DOC. La réservation
de réalisation locale est rendue. Aucune décision sur les autres lignes.

**28 décembre 2026 · reprise après arbitrage.** [Requalification et recette](tickets/WORKFLOW-001.md#17-requalification-indépendante-et-recette).
Terra Medium a rendu PASS sur `8650f23f008aba008b772959879aef47caff16ae`
pour les contrôles du registre et des liens. L’unique exception autorisée
concerne l’exemple documentaire absent du vendor MuPDF 0.8.0. USER reste
NOT_RUN et l’intégration PENDING. La réservation de reprise est rendue.

## Mission transversale du 20 décembre 2026

Chaque mission correspond au mandat direct du mainteneur sur la branche de sa session. Les 71 lignes historiques restent le backlog de couverture. MIG-MVP-002 autorise le prototype MuPDF local selon son ticket. MIG-001 reste BLOCKED et les ADR conservent leur état. Intégration par le mainteneur sur l’hôte.

Le statut de cette table conserve le résultat historique de mission. La
[clôture](#clôture-des-missions-mig-mvp) consigne séparément l’acceptation.

| Mission | Agent | Statut | Branche |
|---|---|---|---|
| [MIG-MVP-001](tickets/MIG-MVP-001_NATIVE_BACKEND_MVP.md) | Codex | PARTIAL | agent/20261220T110103973465Z |
| [MIG-MVP-002](tickets/MIG-MVP-002_MUPDF_NATIVE_BACKEND.md) | Codex | PARTIAL | agent/20261220T232232228955Z |
| [MIG-MVP-003](tickets/MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md) | Codex | PARTIAL | agent/20261221T113740370277Z |
| [MIG-MVP-003-REWORK-001](tickets/MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md) | Codex | PARTIAL | agent/20261222T095330104845Z |
| [MIG-MVP-003-REWORK-002](tickets/MIG-MVP-003-REWORK-002_STABILISATION_GEOMETRIE_TEXTE_FORMULAIRES.md) | Codex | PARTIAL | agent/20261224T094914173094Z |
| [MIG-MVP-003-REWORK-003](tickets/MIG-MVP-003-REWORK-003_QUALITE_AFFICHAGE_ET_EXPERIENCE_UTILISATEUR.md) | Codex | PARTIAL | agent/20261226T212953589860Z |
| [MIG-MVP-004](tickets/MIG-MVP-004_FONCTIONNALITES_AVANCEES_ET_PDF_COMPLEXES.md) | Codex | PARTIAL | agent/20261227T180850748016Z |

## Clôture des missions MIG-MVP

Décisions consignées le **28 décembre 2026** selon la [convention adoptée par
le mainteneur](AGENTS.md#clôture-sur-autorisation-de-passage). La date de
chaque ligne est celle de l’autorisation ou du retour qui la justifie. Les
SHA identifient les livraisons de référence dans le checkout courant et les
commits qui documentent la décision. Les résultats restent attachés aux
versions et plateformes des rapports. Ce relevé ne consigne aucune
intégration Git ni nouvelle exécution de recette.

| Mission | Clôture et date du retour | SHA de livraison de référence | Autorisation ou réserve, avec preuve versionnée |
|---|---|---|---|
| MIG-MVP-001 | **Clos dans le périmètre livré**, passage du 20 décembre | `0d9a529f315533b2b68c8fe70ac406e2e1c56548` | Le mandat suivant, `01cb25c77f7cd854dc155de6f1b1350006119507`, rapporte la validation du parcours prototype sur PDF simple. Undo/redo, dialogue réel d’export et cas PDF non pris en charge restent réservés. La fermeture au terminal reste non concluante. [Retour dans MIG-MVP-002](tickets/MIG-MVP-002_MUPDF_NATIVE_BACKEND.md#contexte) |
| MIG-MVP-002 | **Clos dans le périmètre livré**, passage du 21 décembre | `842daba896a18776f99295ebdca99b908aac5bf7` | Le mainteneur autorise MIG-MVP-003 à `4ca1ca2441dcd4d55cbd9f7e08933dcbe45b3220` sur le socle local. PASS Windows automatisé rapporté. Recette manuelle Windows, documents complexes en lecture seule, autonomie du paquet et redistribution restent réservés. [Autorisation dans MIG-MVP-003](tickets/MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md#contexte) |
| MIG-MVP-003 | **Ouvert**, refus consigné le 22 décembre | `6329f175e93a50a646678d5668646222f4ba91f9` | Le mandat REWORK-001 `e4773484d107a3d9c2722c1a9d4ec3a2dd67f40d` consigne le FAIL manuel sur la parité d’interface et la compatibilité des PDF réels. Les recettes des correctifs établissent des résultats ciblés. Aucune levée documentée du refus sur l’ensemble de la mission. [Constat du mainteneur](tickets/MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md#contexte-et-constat-du-mainteneur) |
| MIG-MVP-003-REWORK-001 | **Clos dans le périmètre livré**, passage du 24 décembre et réserve de refus local levée sur T5 le 26 décembre | `ed1dbf28d5a37c60746d228d550d7d4b058d1875` | Le passage à REWORK-002 `869245657273b8ac15ff455a0483cdd73c0297a6` suit le retour WSL 22/23. Le visa dans `aec2a9d09e8a2bbbe62f0644ee34080da660e2fb` rattache le point restant de refus localisé à T5 sur les deux plateformes. L’échec de l’oracle Windows et le NOT_RUN de la recette manuelle Windows R1–R6 au 24 décembre sont conservés. [Retour initial](tickets/MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md#complément-du-24-décembre-2026) · [Portée de T5](tickets/MIG-MVP-003-REWORK-003_QUALITE_AFFICHAGE_ET_EXPERIENCE_UTILISATEUR.md#contexte) |
| MIG-MVP-003-REWORK-002 | **Clos dans le périmètre livré**, visa et passage du 26 décembre | `f12e61185160b05d0e946ef0967dfd67f541ea4e` | Le visa consigné dans `aec2a9d09e8a2bbbe62f0644ee34080da660e2fb` rapporte T1–T6 manuels sous Windows et WSL et le PASS automatisé Windows. Le HEAD annoncé pour la recette, `7330fec`, est indisponible dans le clone selon le rapport. Le visa couvre le correctif ciblé et ses témoins. [Visa et base](tickets/MIG-MVP-003-REWORK-003_QUALITE_AFFICHAGE_ET_EXPERIENCE_UTILISATEUR.md#base-git-et-visa-rework-002) |
| MIG-MVP-003-REWORK-003 | **Clos dans le périmètre livré, avec reports**, passage du 27 décembre | `a476d0c0af2c46e2f4b3a1a0fe4a02fad9826d72` | Le passage à MIG-MVP-004 `bf796a3ef0e6a6562235dd9e7b301ca3debde7f6` reporte explicitement la netteté à faible zoom et le pincement physique. Retour manuel Windows uniquement, comparaison avec Firefox non qualifiée, recette manuelle WSLg NOT_RUN. Le smoke WSL est limité à l’étape 15 et les oracles supplémentaires restent non qualifiés. HEAD de session annoncé `8443a8d`. [Autorisation et reports](tickets/MIG-MVP-004_FONCTIONNALITES_AVANCEES_ET_PDF_COMPLEXES.md#contexte-et-décision-du-mainteneur) |
| MIG-MVP-004 | **Ouvert**, décision du 28 décembre | `94b893d` | Les anomalies fonctionnelles demandent encore des correctifs. Conserver les limites PARTIAL et les recettes Windows et WSLg NOT_RUN de la campagne de ce ticket. [Rapport](tickets/MIG-MVP-004_FONCTIONNALITES_AVANCEES_ET_PDF_COMPLEXES.md#exécution-du-27-décembre-2026) |
