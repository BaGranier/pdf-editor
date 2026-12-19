# Contrat commun de migration · v1 proposée

Le [schéma neutre](contract.schema.json) définit la disponibilité du moteur, les requêtes A02–A13, les événements, les artefacts et leurs effets disque. Le [schéma historique](legacy.schema.json) fige les modèles Pydantic existants, sans les réimplémenter à la main. Le service et le frontend restent les références de comportement historique. Les [exemples](examples.json) et le [banc de validation](test_contract.py) distinguent la forme des messages, les validations du service et les invariants d’admission ou d’engagement. Les ADR restent soumis à la décision du mainteneur. [ADR-003](../../../docs/migration-native/adr/ADR-003-contrats.md) · [ADR-004](../../../docs/migration-native/adr/ADR-004-integrite.md)

Le coordinateur est propriétaire du schéma commun. Les changements doivent être revus par UI, shell, moteur et QA. Le [générateur](generate.py) produit des déclarations structurales TypeScript et Rust depuis les deux schémas. La validation JSON et les contrôles contextuels restent nécessaires à l’exécution. Rust représente les valeurs nulles et les champs omis séparément avec `Nullable<T>` et `Option<T>`. Les déclarations sont compilables et n’installent aucun sérialiseur. Les exemples sont également compilés contre les déclarations TypeScript. Les projections générées sont des sorties dérivées.

## Opérations et adaptation de la voie historique

`x-operations` relie chaque variante à sa méthode, à sa route et aux alias multipart réellement déclarés par FastAPI. Les types des résultats normalisent les enveloppes. Les données de preuve, tailles et erreurs servent aux futurs adaptateurs. Les limites indiquées ici sont celles du produit historique ou des contraintes de représentation. [Audit historique](../../../docs/migration-native/AUDIT_CURRENT_STACK.md#matrice-de-traçabilité-http)

| ID | Adaptation historique et résultat du contrat |
|---|---|
| A01 | `GET /health` renvoie `status: ok` après contrôle de la session sur la voie historique. Le shell expose le statut prêt avec URL loopback ou avec handshake d’un worker identifié, selon le profil. Le 403 de session et le délai de démarrage restent observables séparément. |
| A02 | `file` et mot de passe facultatif. Absence et chaîne vide restent distinctes. Les secrets passent en segments éphémères dans le contrat. Résultat PDF en mémoire, historique `Cache-Control: no-store`. Distinguer mot de passe requis ou invalide, droits refusés, 100 Mio dépassés et chiffrement ou contenu non pris en charge. |
| A03 | `files` ordonnés et JSON `options` ou valeur absente par défaut. PDF issu du lot d’images. Garder les validations des formats, dimensions, pixels cumulés et budgets de lecture. Les placements et les fractions de recadrage sont vérifiés séparément de la taille des segments. |
| A04 | `file` et `pageIndex` indexé à zéro. Les spans historiques fournissent la page numérotée à partir de un, géométrie, source, poids et style. Le contrat porte la version d’extraction et regroupe les valeurs source sous `source`. Conserver indication d’éditabilité et limitation lorsque le moteur ne peut restituer le span. |
| A05 | `file` et plan JSON avec page, rotation, 1–100 edits et ressources de fonte. Aperçu PNG 2×, avec refus distinct pour cible ou empreinte incompatible. Une image d’aperçu ne devient jamais une source d’export. |
| A06 | `file` et `pageIndex`. Lecture des widgets historiques avec nom, valeur ou liste, rectangle, options, état et drapeaux. Conserver la variante `unsupported` et les erreurs de structure. |
| A07 | `file` sur le document entier. Lecture des annotations historiques, rectangle principal ou liste, auteur, contenu, dates et visibilité. Les données ne déclenchent aucune action PDF par leur simple lecture. |
| A08 | `file` et JSON `options`, par défaut `{}`. La sortie historique est NDJSON page par page, avec lignes de glyphes natives et OCR et une indication d’incertitude éventuelle. L’adaptateur conserve l’ordre et la géométrie en convertissant les tuples historiques en objets texte/rectangle. `editedOnly` réindexe les pages éditées. Les 100 Mio et 2 000 pages historiques sont conservés. Une fin de flux inattendue ne valide aucune sortie. |
| A09 | `file` et `selections`, 1–2 000 occurrences avec identifiant, page, plage textuelle et empreinte. Retour des rectangles par occurrence, 409 si la preuve diverge et 422 en cas de géométrie ambiguë. La sélection UI de A08 vers A10 reste un parcours distinct. |
| A10 | `plan`, `files`/ `documentIds` ou `file` mono-document, et `imageFiles`/ `imageIds` si ressources binaires. Maintenir les anciennes data URL, les deux marqueurs historiques de biffage, les avertissements de texte et l’effet secondaire de `saveToOutputDir`. PDF exporté et deux publications suivies indépendamment. |
| A11 | `file`, langues, mode, deskew et rotation des pixels. PDF OCRisé et nommé. Garder le défaut `fra`, `force-ocr`, deskew actif et rotation zéro. Les langues dépendent des modèles disponibles. Conserver les refus de taille, de PDF, de capacité OCR et de délai. |
| A12 | `file`, `target_format` et options de conversion, dont sélection de pages et `output_filename`. Artefact DOCX, TXT, HTML, PNG, JPEG ou ZIP pour plusieurs images. Conserver le format, la sélection, la taille et la couche de texte observés, les avertissements et les erreurs par étape. |
| A13 | `file` et plan JSON contenant l’edit à vérifier. Le succès suit l’essai de réinsertion en mémoire. Garder les refus de page, de ressource et de compatibilité des glyphes. |

Les erreurs d’admission, de transfert, de calcul, de vérification, d’effet disque et de réconciliation sont séparées. La correspondance HTTP conserve le détail légitime des 400/409/413/422 et des réponses typées OCR et conversion. L’enveloppe neutralisée publie une cause filtrée et un code stable. Les traces excluent texte, chemins, octets et secrets. Le shell contrôle l’appelant et les droits réels du handle, indépendamment de l’identité déclarée dans le message.

## Versions, unités et compatibilité A10

Le contrat v1 du document, le couple majeur/mineur IPC, le `schemaVersion` du plan et la version d’extraction ont des responsabilités distinctes. Un majeur IPC inconnu et un mineur hors de la négociation sont refusés avant le traitement des segments. Le profil, le build et la génération sont figés pour une requête. Les dérivés de texte ou d’index dépendent aussi de la source, de ses révisions locale et externe, de l’édition et des fontes. Une capacité manquante sur un objet importé ferme la voie native avant traitement, même en l’absence d’edit. Un adapter ne fractionne pas une requête entre moteurs. [Architecture cible](../../../docs/migration-native/TARGET_ARCHITECTURE.md#sources-de-vérité-et-bascule)

L’espace géométrique est l’espace utilisateur PDF non tourné, origine PDF, boîtes et `UserUnit` de la page. Les rectangles emploient `x0,y0,x1,y1`. Les coordonnées CSS passent par l’inverse du viewport et le DPR concerne le tampon d’affichage. `sourcePageIndex` et `pageIndex` commencent à 0. Les edits et renvois sur une page commencent à 1. Un identifiant d’occurrence est distinct du couple source/page. Le delta de plan est en degrés, normalisé modulo 360, après contrôle du multiple de 90. Les listes gardent l’ordre et acceptent la duplication de pages avec des occurrences distinctes.

Un plan historique sans `schemaVersion` reste v1. `exportOptions` omis et `exportOptions: null` conservent la politique historique, alors que `{}` active les défauts de la politique d’export. Un `schemaVersion: null` est refusé. Le v2 peut transporter ses images par multipart. Les listes ordonnent `files` avec `documentIds` et `imageFiles` avec `imageIds`, dont la cardinalité et l’ensemble doivent coïncider avec les ressources attendues. Un résultat HTTP sécurisé avec seulement un marqueur est refusé sur le chemin client existant. Les secrets et octets explicites restent dans les segments du profil proposé. Les corps de plans trop volumineux pour l’en-tête négocié doivent être encodés en segment par l’adaptateur. Le banc ne fige pas de seuil de transport.

Les nombres JSON doivent être finis. Les compteurs et longueurs restent représentables de manière exacte entre JS et Rust. Le banc valide la longueur annoncée, l’unicité des segments, les empreintes des octets reçus et la correspondance avec la liste des ressources du message. Les limites numériques du produit historique demeurent propres à chaque opération. Le plafond de sauvegarde Preview reste 25 Mio. Les budgets IPC, délais, crédits et seuils mémoire sont à établir en MIG-007 à partir des mesures. [Stratégie de tests](../../../docs/migration-native/TEST_STRATEGY.md#sat--flux-ipc-saturé-et-vue-non-fiable)

## Événements et engagements disque

Les événements d’une requête sont séquencés dès zéro et portent génération et identifiant de requête. `queued` précède `running`. Après admission, un échec ou une annulation peut terminer avant le calcul. La voie normale après calcul publie un seul `result`, `failed` ou `cancelled`. Les pages A08 sont ordonnées et le terminal vérifie leur compte. Un crash ou EOF produit une issue explicite via le shell. Un événement périmé est écarté de l’interface et la réconciliation d’un effet disque connu se fait séparément.

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running
    queued --> cancelled
    queued --> failed
    running --> running: progress ou page
    running --> result
    running --> cancelled
    running --> failed
    result --> [*]
    cancelled --> [*]
    failed --> [*]
```

| État de chaque effet | Données et décision attendues |
|---|---|
| `none` | Absence établie avant engagement, y compris opération sans destination. |
| `staged` | Identifiant d’engagement, destination opaque, révision, taille et empreinte attendues. Temporaire isolé à nettoyer sur annulation confirmée. |
| `committed` | Intention et taille/empreinte observées égales aux attentes. Rapprocher l’ACK à la révision confirmée. Une édition locale plus récente conserve son état modifié. |
| `unknown` | Intention conservée avec cause. Réautoriser et rapprocher l’état disque réel. Refuser le rejeu tant que l’issue est indéterminée. |

Le résultat HTTP ou IPC et la disposition de chaque destination sont trois faits distincts. A10 peut préparer deux effets avec identifiants, révisions et empreintes séparés. Le principal peut être confirmé alors que le secondaire reste inconnu après perte d’ACK. La taille et l’empreinte observées sur la voie native sont recalculées depuis les octets détenus par le shell et par relecture de la destination. Le dialogue de sauvegarde peut être annulé alors qu’un A10 historique a déjà écrit la copie secondaire. Le navigateur confirme une demande de téléchargement au plus. [Protocole TX](../../../docs/migration-native/TEST_STRATEGY.md#tx--deux-effets-de-publication)

## Expurgation, coût et décisions à instruire

Le contrat distingue le fichier source immuable, l’artefact produit par un plan composé et une nouvelle source rouverte depuis une copie expurgée vérifiée. Le flux historique OCR/conversion part aujourd’hui du fichier source. Le choix en présence d’édits en attente doit être explicite avant MIG-011. Une copie rouverte possède une nouvelle identité et ses propres révisions. Une révision antérieure garde son rôle de preuve.

Pour la voie native, le reçu engage version de preuve, moteur, génération, fenêtre, requête, identités et révisions des sources, révision du plan, ressources, zones par occurrence et artefact attendu. Le banc vérifie que ces liaisons concordent avec la projection et l’artefact observés séparément. La vérification de contenu comprend en plus la projection conservatrice des zones, le contrôle du graphe fermé et des flux, la comparaison des pixels décodés et la relecture. Le statut des deux marqueurs historiques est préservé dans l’adaptateur historique. [Protocole EXP](../../../docs/migration-native/TEST_STRATEGY.md#exp--preuve-dexpurgation) · [Corpus MIG-003](../MIG-003/README.md)

Le calcul d’empreinte lit linéairement les octets du résultat. L’inspection structurelle parcourt objets et références avec budgets de profondeur, d’objets et d’octets décodés à confirmer. La vérification de pixels croît avec le total de pixels. Traiter page par page borne la mémoire de vérification au plus grand raster, hors buffers du moteur, de l’encodage et du déchiffrement légitime. Au maximum historique de 24 Mpx/page, une seule image RGBA brute représente environ 92 Mio. Le plafond historique de 1 500 Mpx cumulés influence le temps, même avec traitement séquentiel. Les coûts à relever avant MIG-010 sont le temps d’inspection et de rendu, le pic privé et agrégé, la taille embarquée, les temporaires et l’effet sur le démarrage avant admission. Répéter par DPI, documents à objets partagés, et avec ou sans chiffrement demandé par l’utilisateur, sur des entrées synthétiques. Le budget de qualification reste à établir par mesure. [Limites historiques](../../../docs/migration-native/AUDIT_CURRENT_STACK.md#a10-et-intégrité-des-données)

QPDF (Apache-2.0) et Poppler (GPL avec notices par composant) sont des outils de preuve externe du corpus. Leur usage local n’arrête aucun choix de parseur embarqué. Établir pour tout candidat sa version et fermeture de dépendances, son droit d’étude, les droits d’intégration et de distribution par variante, les notices et les sources correspondantes. Présenter en MIG-010 le coût et le dossier de droit du vérificateur indépendant proposé. [Licences](../../../docs/migration-native/LICENSE_REVIEW.md) · [Blocage MIG-001](../../../docs/migration-native/MIG-001_REPRISE.md)

| Arbitrage à soumettre | Effets et preuves attendus |
|---|---|
| Copie secondaire historique avant MIG-011 | Option calcul sans effet puis publication par le shell, avec preuve de fidélité du parcours et du nommage. Option maintien du sidecar et registre d’incertitude sur échec de réponse, avec rapprochement avant nouvelle demande. Une absence d’ACK ou un simple avertissement n’établit pas l’absence du fichier. |
| Livraison non PDF avant MIG-011 | Option nouvelle commande dédiée à la livraison d’artefacts typés et autorisés, associée à un dialogue et un reçu disque. Option voie de livraison historique pendant la coexistence, avec qualification distincte de chaque MIME et du ZIP. Les commandes PDF actuelles et leurs limites gardent leur portée. |
| Origine OCR/conversion et confidentialité avant MIG-011, vérificateur avant MIG-010 | Rendre explicite la source choisie en présence d’édits ou de zones en attente. Soumettre séparément l’intégrité du produit, les budgets et droits des contrôleurs, puis rejouer les preuves indépendantes en MIG-405/MIG-406. |

## Rejouer

Depuis la racine, préparer le [lock Python existant](../../../services/pdf-engine/uv.lock) dans un venv par tentative. Mettre TypeScript 5.9.3 et Rust 1.90.0 sur le chemin de test. La validation JSON Schema est une dépendance QA isolée. Les vérifications locales s’exécutent ensuite hors réseau.

```bash
qa=data/output/MIG-005/rejeu
qa_cache="$PWD/.cache/MIG-005/rejeu"
export UV_CACHE_DIR="$qa_cache/uv"
export UV_PROJECT_ENVIRONMENT="$qa_cache/venv"
uv sync --locked --project services/pdf-engine
uv pip install --target "$qa_cache/validation" jsonschema==4.23.0
export PYTHONPATH="$PWD/services/pdf-engine:$qa_cache/validation"
"$UV_PROJECT_ENVIRONMENT/bin/python" -B experiments/migration-native/MIG-005/generate.py "$qa/types-a"
"$UV_PROJECT_ENVIRONMENT/bin/python" -B experiments/migration-native/MIG-005/generate.py "$qa/types-b"
diff -r "$qa/types-a" "$qa/types-b"
tsc --noEmit --strict --target ES2022 "$qa/types-a/examples.check.ts"
rustc --edition=2021 --crate-type=lib -D warnings "$qa/types-a/contract.rs" --out-dir "$qa"
"$UV_PROJECT_ENVIRONMENT/bin/python" -B -m pytest -q -p no:cacheprovider experiments/migration-native/MIG-005
python -B docs/migration-native/check.py
python -B scripts/check-doc-links.py
```

Pour la revue indépendante, lire le [§16 du ticket](../../../docs/migration-native/tickets/00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md#16-journal-dexécution). Comparer les quatre frontières UI, shell, moteur et QA, puis consigner le verdict au [§17](../../../docs/migration-native/tickets/00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md#17-revue-et-intégration).
