# Stratégie de qualification

Les profils du §11 de chaque ticket sont obligatoires avec les précisions du §15 et les étapes ci-dessous. Les seuls résultats de mission figurent dans [BENCHMARKS](BENCHMARKS.md) et le [rapport](README.md). Voir aussi [QA existante](../qa/QA_AUTOMATION.md).

## Corpus

[34 fichiers suivis](../../apps/web/e2e/fixtures), 31 PDF et trois images, 1 943 969 octets à la base. [Empreintes](fixtures.sha256) vérifiables par `sha256sum -c docs/migration-native/fixtures.sha256` depuis la racine. Origine synthétique du projet. Les droits des ressources incorporées doivent être tracés avant redistribution. Liste par préfixe, extensions .pdf sauf précision.

| Famille | Noms ou suffixes inventoriés | Oracle initial |
|---|---|---|
| pdf- | small-1-page, small-5-pages, long, multipage-250, landscape-portrait, render-sharpness, text-position, native-text, acroform, links-layout, corrupted | pages, boîtes, orientation, finesse, spans, widgets, destinations, refus puis ouverture valide |
| conversion- | simple-text, two-columns, table, images, scan, scan-french, mixed, landscape, docx-fidelity | ordre, textes, tableaux, détection scan, images et pagination |
| ocr-oriented- | 0, 90, 180, 270, contrast, multipage, skew-negative, skew-positive | témoin ORIENTATION WITNESS et accents, trois pages pour multipage |
| divers | password-protected, redaction-stamps, editor-slides-20, editor-image.png, editor-image.jpg, editor-image-oriented.jpg | authentification, expurgation, navigation sans vide, alpha, rotation EXIF |

Sources `scripts/generate-qa-pdfs.py`, generate-protection-ocr-fixtures.py, generate-redaction-fixture.py. prepare-qa-assets.py vérifie sémantiquement des groupes d’assets. Pour le stress à la demande, pdf-large.pdf ignoré, editor-robustness-fixtures.py, generate-clean-integration-fixtures.py, generate-mvp-save-fixtures.py et recettes des [expériences](../../experiments/migration-native/README.md). Ne jamais lire data/input ni accepter implicitement une fixture à origine externe. Les scénarios privés DOCX et le fichier sous tests/fixtures/docx_regression à provenance non établie ici sont exclus.

MIG-003 complète un manifeste versionné par cas avec ID, générateur et seed, hash des entrées figées, provenance/licence, version des fonts, versions des outils, dimensions, profil et résultat attendu par couche. Les ID de chiffrement peuvent varier, comparer les propriétés. Ajouter un article scientifique synthétique (formules, ligatures, colonnes), RTL et CJK, fontes subset et manquantes, vecteurs fins et transparences, scan déjà OCRisé, objets partagés, pages quasi identiques, CropBox décalée, MediaBox négative et UserUnit, formulaires hiérarchiques/XFA, annotations cachées, OCG, documents signés de test, PDF tronqués et invalide après réparation, forte expansion et limites de pixels. Générer les gros volumes en sortie ignorée, conserver leur recette.

## Progression des preuves

Chaque critère C et A reçoit une ligne au §16 puis un avis au §17. Relever cas et version, préconditions, action ou panne, observation attendue et interdite, oracle, tolérance, commande, plateforme, code, SHA, hash de sortie, résultat et limites. Un critère de sécurité ne se compense pas par une moyenne. L’absence de matériel ne fournit aucun résultat.

| Étape | Preuve exigible à ce stade | Preuve encore due |
|---|---|---|
| MIG-002, MIG-004, MIG-011 et corrections historiques | DESK historique, instrumentation existante, profil et limites, hôte exclusif pour mesure. Pas de dépendance au futur pilote | WebView native et vraie association installée |
| MIG-005, MIG-009 | Schéma et générations déterministes, référence et adaptateur de test. Chaque mutation doit être détectée, même si les deux côtés sont faux | Comparaison du Core puis des exécutables |
| MIG-006 à MIG-008, MIG-017, MIG-018 et MIG-020 | Bancs isolés, locks et variantes identifiées. PKG de MIG-020 limité au témoin. Rejouer les writers et la charge OCR à la jonction avant le Core | Aucune qualification applicative par ces essais |
| MIG-010 | HARNESS sur CLI sans Tauri, manifestes figés et témoins négatifs | Transport réel de la même charge |
| MIG-012 et MIG-013 | HARNESS worker, vraie commande shell sur binaire de test, workflow des couches déjà livrées sur runners identifiés. Ne pas attendre MIG-014 pour tester le protocole | Pilotage complet puis paquet installé |
| MIG-014 et MIG-015 → MIG-019 | Challenge WebView sur binaire de test en 014. Installation des profils en 015. À la jonction, association, démarrage et seconde instance sur les paquets identifiés, sans pilote dans le produit | Parité installée par capacité, puis réévaluation sur chaque hash |
| Modules métier et revues | Brancher chaque module sur le port de test réservé au profil QA, résultats en quarantaine et chemins de test privés. Vérifier les couches disponibles, UI et disque ciblés. Commit d’assemblage distinct, revue tierce sur l’intégration réelle | Les combinaisons intermodules restent obligatoires à la revue correspondante avant activation |
| MIG-603 à MIG-902 | Rejouer les campagnes sur l’état complet, distinguer témoins, candidat de coexistence, natif seul, produit nettoyé et candidat exact signé | Toute modification des octets ou de l’environnement pertinent invalide la preuve concernée |

## HARNESS et indépendance

1. Épingler SHA source, dépendances, moteurs, langues, fonts, OS, CPU et options. Générer un cas positif, un refus et une variante de frontière. Figer les octets et le même plan logique, plus l’ordre, identités et assets.
2. En processus différents, envoyer à Python par adaptateur historique et au worker par son protocole réel. Capturer erreurs et étapes, avertissements, réponses partielles, sortie et métadonnées de performance. Répertoires isolés, aucun enregistrement partagé. Contrôler SHA de toutes les sources avant et après. Ignorer seulement les champs volatils explicitement justifiés (ID de fichier, dates générées, ordre de sérialisation).
3. Utiliser `qpdf --check` puis structure décodée et flux via outil indépendant, `pdfinfo`, `pdftotext -bbox`, `pdftoppm` et inspection des images. Pour la sécurité, comparer aussi tous les objets même non atteignables et les anciennes révisions de la sortie avant normalisation. Un lecteur qui répare ne donne pas une preuve de conformité. Ajouter témoins sémantiques écrits avant exécution. Le même MuPDF dans deux langages peut reproduire la même faute.
4. Comparer arbre de pages, xref par identité logique, ordre, rotations, boîtes, liens, signets, polices, texte et positions, objets vectoriels et couleurs, interactivité, chiffrement et permissions selon profil. Faire valider chaque différence classée historique, attendue avec approbation, régression ou indéterminée. Pas d’égalité binaire de deux PDF distincts. L’octet exact reste pertinent pour préserver la source et vérifier la publication de l’artefact calculé.
5. Conserver par ID et SHA en sortie locale contrôlée manifestes, résultats machine, diff annoté et décision humaine. Injecter une régression délibérée dans le banc de test pour vérifier sa sensibilité. Ne jamais régénérer les attendus à partir du candidat seul.

Injecter isolément une valeur modifiée à apparence constante, une annotation ou un lien disparu, un droit accru, un glyphe voisin supprimé, une inversion de pages, un ancien événement et une confirmation disque sans écriture. Vérifier que les oracles externes les détectent même en reproduisant la faute des deux côtés. Conserver plan logique, ressources, langues, versions, erreurs, avertissements, étapes et effets séparément du rendu.

## Seuils proposés à calibrer dans MIG-009

Rendre les deux sorties avec la même version de Poppler, profil sRGB, fond blanc puis damier pour alpha, 144 DPI puis 288 sur suspicion. Comparer aux oracles géométriques avant les pixels. Proposition pour pages sans pertes, tolérance de 0,25 point physique (demi-pixel à 144 DPI), canal et opacité à 1/255 hors bords. Marquer comme différence une variation >8/255 par canal, séparer bande d’un pixel autour des contours de référence pour l’antialiasing. Au-delà de 0,1 % des pixels hors bande par page ou dans une zone éditée, imposer revue et arrêt jusqu’à explication. Toujours examiner les amas connexes et les régions témoins, dont les glyphes manquants même sous ce seuil. Étalonner par répétitions A/A puis décalages et pertes injectées. Sur JPEG, OCR et DOCX visuel fixer des distributions et seuils distincts approuvés par profil avant GO. Le seuil Playwright existant 0,02 de maxDiffPixelRatio porte sur des captures UI. Aucun seuil visuel n’autorise fuite, perte de texte, droits élargis ou corruption.

## Contrôles sensibles

- **Biffage.** Secret fictif unique dans glyphes, image, OCR caché, champs, alternative /ActualText, calques, formulaires XObject, pièces jointes, anciennes révisions, annotations et métadonnées. Tester textes adjacents, crop, rotation, page dupliquée, image inline, éléments ajoutés et pages non visées. Distinguer aperçu, masque récupérable et copie irréversible. Inspecter graphe fermé, /Prev et /Info absents, absence d’objets et flux supplémentaires, aucun original, masque alpha ou texte incorporé. Examiner flux décodés et chaînes en plusieurs encodages, pixels extraits et OCR indépendant. Exiger projection conservatrice des pixels, témoins voisins préservés, pas de secret dans la zone, compte et ordre corrects. Tester JPEG après masque, AES après reconstruction et relecture sur disque. Un témoin hors zone reste visible par définition. Aucun engagement d’effacement des sources ou backups. Vérifier permissions, journaux et purge des temporaires après interruption.
- **Formulaires et signatures.** Deux lecteurs sur valeurs /V, /AS, /AP, champs parent/enfant, checkbox, radio, listes, flags read-only, lock UI, refus après réorganisation et les deux bake séparés. Contrôler byte ranges et signature avant/après sur fixture factice avec outil distinct. Un paraphe visuel n’est pas une signature de certificat. Une réécriture peut invalider une signature et la politique doit l’expliciter.
- **Graphisme et texte.** Vérifier opérateurs et ressources, couleurs, taille, angle, alpha, ordre et non-rasterisation normale, groupe de filigranes, tampons, dessins et recadrage. Comparer présentation et normal sur actif et page importée, frame précédente et suivante pendant navigation rapide, DPR 1/2, zoom 50/100/200 %, quatre rotations. Tester lecture, ligatures, glyphes manquants, bbox, overflow, pas de double insertion, restauration et undo/redo pendant un calcul.
- **OCR et conversion.** Fra, eng et mélange, orientation des pixels distincte de /Rotate, scan, image et texte, erreur par page, sélection et contrôle de la couche, origine déjà OCRisée, détection autour de huit caractères alphanumériques, timeout et modèle altéré. Vérifier contenus UTF-8/HTML inertes, MIME et CRC du ZIP, DPI et ordres, OOXML relations et sections puis rendu LibreOffice et édition réelle.
- **Résilience.** Chiffrement, source vide, très grande, malformée et données tronquées. Tester avant et après limites, accès refusé, chemin Unicode, alias, volume plein, fichiers verrouillés, interruption avant et après rename, ACK perdu, enfant orphelin et récupération au redémarrage. Vérifier les modes legacy et natif, capacité manquante, génération révoquée et annulation pendant transfert/traitement.

## Qualification des tickets par fonctionnalité

Les [relais DEV, QA, FIX et USER](../agent-workflow.md) s’appuient sur les
profils existants, en choisissant les contrôles selon le risque et les critères
du mandat. Chaque tentative indique son SHA, son niveau effectivement exécuté
et ses limites. Consigner NOT_RUN pour chaque étape non exécutée.

| Niveau | Preuve attendue |
|---|---|
| Unitaire ou Core isolé | Logique déterministe, géométrie, cas limites, état et erreurs locales. |
| IPC simulée | Contrat côté interface, erreurs et transitions avec réponses contrôlées. |
| Vraie WebView Tauri et IPC | Appel au binaire candidat par la WebView de l’OS, réponses et effets vérifiés avec le Core réel. |
| Dialogues réels | Sélecteur OS dans une session graphique, annulation et destination choisie, résultat contrôlé sur disque. Un dialogue simulé conserve le niveau correspondant à ses limites. |
| Paquet installé | Installation et fonctionnement du paquet exact sur cible qualifiée, démarrage, dépendances et comportement hors ligne requis. |
| Recette matérielle USER | Gestes et environnement réels, poste et SHA relevés. Le mainteneur renseigne le visa. |

Après une mutation PDF, rouvrir le fichier effectivement écrit et contrôler le
résultat avec un oracle indépendant proportionné, par exemple QPDF pour la
structure, pypdf pour les objets et destinations, Poppler pour le rendu ou
l’extraction. Comparer les SHA des sources pertinentes avant et après,
inventorier les contenus non ciblés et contrôler les refus légitimes avant
mutation. Un refus systématique sur un cas ordinaire attendu compte comme un
écart de compatibilité. Le masque visuel laisse des contenus récupérables. Le
biffage sécurisé suit le protocole EXP. Une sonde ou un oracle OCR externe mesure
ses propres résultats. La qualification de l’OCR produit exige l’exécution du
profil natif concerné.

[QA-CORPUS-001](../features/README.md#briefs-à-instruire) préparera des
reproductions synthétiques déterministes et oracles pour trois profils réels.
C01 couvre la structure et la navigation. C02 couvre la complexité graphique et
les anomalies tolérables. C03 couvre un scan avec couche textuelle invisible et
modification vectorielle. Conserver les fixtures et manifestes existants.
Garder les originaux de recette privés et autoriser explicitement toute
réutilisation avec provenance vérifiée. Le corpus futur ne constitue une preuve
qu’après une exécution documentée. Suivre la [politique de
conservation](../artifact-retention.md) pour les témoins et résultats filtrés.

## Quatre protocoles de refus et de non-régression

### GREF · copie, extraction, fusion et greffe

1. MIG-003 génère en plus de pdf-links-layout et pdf-acroform une page A2 non vide avec /CropBox décalée, texte témoin, /Group transparent, note et popup, lien interne, widget avec valeur héritée et image partagée. Créer B1 avec noms et numéros d’objets pouvant coïncider. Décrire le résultat logique attendu par type et par occurrence avant tout portage. La fixture landscape-portrait ne prouve que les boîtes et l’ordre.
2. MIG-006 compare greffe simple et conservation ou reconstruction explicite. Tester ordre original, extraction, copie et fusion A2/B1/A2, rotation relative, suppression de la cible et auto-renvoi. Distinguer maintien de catalogue, remappage et refus historique. Répéter en MIG-103/104 puis G01.
3. Comparer source intacte et sortie rouverte sans réparation, avec outil structurel indépendant et second rendu. Inventorier /Annots, sous-types, /P, /Parent, /Kids, /Popup, /AP, /AS, /V, /Ff, rectangles, quads, drapeaux, auteur, contenu, destinations, AcroForm, /Group et ressources. Contrôler navigation, édition et impression. Modifier un doublon dans une copie de test, vérifier l’autre inchangé et compter les ressources réutilisées.
4. Supprimer une note masquée sans changer les pixels, casser un parent et détourner une destination dans trois témoins distincts. Tout écart non prévu doit être détecté. Une capacité manquante ferme la voie native avant export, même sans edit. Un refus nouveau reste un défaut de parité. MIG-301 à MIG-309 rejouent avec les quatre couples d’aplatissement et avec/sans AES. Distinguer la reconstruction volontairement destructive du seul profil expurgé.

### SAT · flux IPC saturé et vue non fiable

- En MIG-007 fixer par cible les limites locales et les délais soumis à décision. Tester juste en deçà, à la limite et au-delà, trames fractionnées, doublons de clé, mauvaise version ou séquence, dépassement arithmétique, expansion, segment surnuméraire et EOF avant terminal. Le refus précède l’allocation non autorisée. Mesurer les octets en vol par flux et session, les files et la mémoire de l’arbre.
- Bloquer le lecteur, suspendre la vue et saturer simultanément entrées, sorties et diagnostics pendant un calcul C. Annuler pendant transfert, calcul et après résultat. Vérifier drainage, contrôle toujours joignable, vue réactive au retour, délai de grâce, arrêt de tous les descendants et un seul terminal. Injecter une réponse tardive après changement de génération, aucun résultat ni effet supplémentaire. Mesurer aussi la latence d’une lecture derrière OCR.
- En MIG-012 puis MIG-014 et MIG-603, refuser seconde fenêtre, permission manquante, handle révoqué, ancien reçu associé à d’autres octets et appel historique non sélectionné. Inspecter variables et descripteurs hérités. Vérifier reprise sur les octets détenus après modification du chemin. Sinon réouverture explicite. Après un secret synthétique, aucune donnée accessible à la requête suivante. Une preuve de laboratoire ne qualifie pas les ACL de l’application.

### TX · deux effets de publication

| Point de coupure ou faute | Invariant et oracle disque |
|---|---|
| Réponse historique perdue après copie secondaire, annulation du dialogue ou 25 Mio ± 1 octet | Dès MIG-011, deux effets suivis séparément. Aucun message d’absence sans preuve. En cas de doute, état inconnu et blocage de la répétition. Vérifier aussi le navigateur et l’absence de faux reçu de téléchargement |
| Autorisation et préparation | MIG-107 contrôle jeton de lecture présenté en écriture, première sauvegarde sur source ou alias, lien physique ou symbolique, casse, extension corrigée, conflit entre onglets et remplacement externe. Comparer les hashes de toutes les sources avant et après. Volume plein, verrou et annulation avant engagement ne modifient aucune destination |
| Avant puis après remplacement, après relecture mais avant accusé | Temporaire voisin privé vérifié, intention durable préalable, verrou par destination, contrôle d’identité au dernier moment, remplacement atomique et synchronisation qualifiée. Couper réellement le shell à chaque étape. Interdire tout mode de troncature ou support sans garanties. Inspecter journal minimal et permissions |
| Accusé perdu ou inscription de destination en panne | Réautoriser et rapprocher état antérieur, hash attendu et fichier courant. Une seule publication de la révision 8, révision 9 toujours sale si disponible. Si indéterminé, conserver CommitUnknown sans rejeu et informer. Aucun contenu, secret ni restauration automatique de sessionOnly |

Répéter sur chaque OS, chaque effet et leur combinaison, en G01, MIG-409, MIG-603 et sur les paquets proposés. Vérifier après crash les temporaires de la seule session morte et la destination réelle avec un outil distinct du shell.

### EXP · preuve d’expurgation

1. MIG-401 et MIG-404 suivent A08 → sélection UI → A10 jusqu’aux zones. Vérifier l’ensemble exact des pages, editedOnly, événements ordonnés et terminal natif. Couper après une page valide. Tester deux termes voisins, OCR mixte, texte ajouté puis remplacé, crop, rotation et occurrence dupliquée. Contrôler indépendamment marges et projection. Tester A09 en MIG-402 sans en déduire le succès de la sélection UI.
2. En MIG-405 poursuivre dans le produit isolé jusqu’aux octets en quarantaine. Contrôle systématique hors ligne de la liste fermée des objets, couverture des pixels, documents complets et refus ambigus. Arrondir vers l’extérieur et vérifier la marge de référence, masquer avant encodage. Vérifier reçu complet selon [architecture](TARGET_ARCHITECTURE.md), hash recalculé par le shell et relecture. Altérer chaque liaison et le résultat après calcul. Tout manque bloque la publication.
3. Rejouer le test historique `test_profile_output_image_is_independent_of_content_under_mask`. Pour deux entrées ne variant que sous le masque, exiger des pixels décodés identiques à paramètres égaux, avec témoins voisins distincts préservés. Trois profils 200/180/100 DPI, avec et sans AES. Aucune tolérance de confidentialité, même sous le seuil visuel.
4. En MIG-406, un tiers refait la projection et inspecte hors MuPDF le fichier de test final avant normalisation, y compris anciennes révisions, objets non référencés, flux décodés, /ActualText, pièces jointes, champs, OCG et XFA. Injecter des fuites et des reçus substitués. Un OCR négatif seul est insuffisant. En G04 reprendre UI, disque, copie secondaire, présentation et reprise sur le même état. Suspendre toute activation sans les trois preuves, puis rejouer en G05 sur conversion de la copie expurgée rouverte.

## Profils de tests

| Code | Commandes depuis le répertoire indiqué et portée |
|---|---|
| DOC | Racine, `python scripts/check-doc-links.py` et `python docs/migration-native/check.py`, SHA fixtures, diff et statut Git. Relire le ticket et les ADR. Les deux liens historiques sont corrigés depuis le 16 décembre 2026 ([suivi](PLAN_APPROVAL.md)). Exiger les deux contrôles au code 0, comparer à la base et signaler tout échec sans masquer le code de sortie. Aucune dispense générale. |
| WEB | apps/web, `npm ci`, `npm test -- --run`, `npm run lint` et `npm run typecheck` (même tsc actuellement), `npm run typecheck:e2e`, `npm run build`. `npm run qa:e2e:quick` puis `npm run qa:e2e` à la gate. Pour cibler, `npm exec -- playwright test search-watermark.spec.ts --project=chromium` et équivalent firefox. Clavier, lecteur d’écran, focus et langues à la main. |
| PY | services/pdf-engine, `uv sync --locked`, `uv run ruff check .`, `uv run pytest -rs --ignore=tests/test_docx_real_document.py --ignore=tests/test_docx_cover_page.py --ignore=tests/test_docx_corteva_regression.py` dans clone de test sans données privées. Préparer les modèles et séparer mode système et embarqué comme dans BENCHMARKS. |
| RUST | Aujourd’hui apps/desktop/src-tauri, `cargo fmt --check`, `cargo test --locked`, `cargo clippy --locked --all-targets -- -D warnings`, `cargo build --locked`. Après workspace étendre avec --workspace aux commandes concernées et fmt --all --check. Vérifier cas limites, ownership, erreurs FFI, sanitizer compatible et destruction. |
| DESK | apps/desktop, `npm ci`, `npm run desktop:check`, `npm run desktop:dev` pour diagnostic, puis binaire installé. MIG-014 doit fournir la commande automatisée réelle. Contrôler handshake, génération, choix réel, association, dialogues, enregistrement et réouverture sur disque, arrêt et reprise. |
| PERF | [Protocole](BENCHMARKS.md), A/A puis A/B, captures de tous les processus, stades, poids et budgets. |
| CI | WEB, PY, RUST, HARNESS et DESK concernés, sur runners natifs et rapports conservés. Introduire audit Rust verrouillé et contrôle de licences après choix d’outil, audit npm et dépendances Python de référence, génération propre, builds release sans publication. |
| PKG | Sur chaîne actuelle apps/desktop, `npm run desktop:build` ou `npm run desktop:build:linux` sur hôte prévu, `npm run desktop:check-package` et `npm run release:verify` selon profil Windows. Vérifier les futurs scripts de MIG-015 avant usage. Installation, démarrage et fonctions sans réseau, sans toolchain ni appel Python, hashes et notices pour chaque OS. |

### Machines et preuves

Windows x64, WebView2 et driver compatible ou instrumentation QA existante windows-native-qa.ps1 et windows-qa-cdp.cjs, capture des dialogues OS et contrôle du Job. Linux amd64, WebKitGTK et WebKitWebDriver/tauri-driver si compatibles, session graphique réelle et portail, session headless complémentaire. macOS, pas de couverture supposée du tauri-driver classique. Évaluer le [service WebdriverIO décrit par Tauri](https://v2.tauri.app/develop/tests/webdriver/) en build de test strictement isolé ou XCUITest/Accessibility puis recette manuelle du bundle final sur chaque architecture approuvée. Jamais de mocks IPC comme preuve native. Protéger les logs du pilote et vérifier son absence du produit. Une VM ne valide pas à elle seule HiDPI, GPU, pilotes d’impression ou Gatekeeper sur les machines réelles.

Chaque rapport inclut SHA, OS et CPU, outils, commandes, nombres passés/ignorés/échoués, exit codes, hashes d’artefacts, comparaison et QA manuelle. PASS après exécution satisfaisante, FAIL pour échec observé, NOT_RUN si non lancé, BLOCKED si obstacle documenté, N/A si non applicable avec justification. Ignoré ne vaut pas PASS. Rejouer après la dernière modification pertinente. Dérogation explicite bornée et vérifiable selon [AGENTS](AGENTS.md). Une plateforme non disponible reste bloquée pour sa publication.
