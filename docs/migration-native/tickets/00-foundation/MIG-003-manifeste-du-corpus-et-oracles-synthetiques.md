# MIG-003 — Manifeste du corpus et oracles synthétiques

- Type : QA
- Lot : 00-foundation
- Priorité : P0
- Complexité : M
- Risque : élevé
- Statut initial : BACKLOG
- Dépendances obligatoires : —
- Tickets impactés / ADR / contrats : MIG-006, MIG-009 · ADR-003 · corpus
- Parallélisable avec / conflits connus : MIG-001, MIG-002, MIG-004 sous réserve de périmètres séparés. Sérialiser toute intervention sur corpus.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

apps/web/e2e/fixtures, scripts/generate-qa-pdfs.py, prepare-qa-assets.py, tests/test_tagged_redaction_copy.py. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Indexer les fichiers suivis et leurs générateurs.

## 3. Périmètre et exclusions

Livrable limité à corpus. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de la décision de plan. Comparer les références du §1 à la base. Après visa humain, obtenir READY et réservation. Consigner les inconnues, sans engager de choix irréversible.

## 5. Architecture et contraintes

Contrat et exemples contrôlés hors produit. Préserver une référence en lecture seule et des cas volontairement divergents. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

## 6. UX, accessibilité et interactions

N/A pour la modification d’interface, ce livrable reste hors UI. Vérifier les effets consommés par les clients sans retoucher leur présentation.

## 7. Modèle, coordonnées et historique

N/A pour une mutation d’état, les données du banc ou du dossier sont des entrées en lecture seule.

## 8. Backend, intégrité et compatibilité

N/A pour une écriture produit. Ne modifier ni originaux ni décisions de distribution. Conserver la référence exploitable indépendamment du candidat.

## 9. Sécurité, licences et performances

Utiliser les fixtures autorisées, éviter contenu, chemins et secrets dans les traces. Consigner charge et limites applicables. Aucune dépendance majeure sans accord et fiche de redistribution préalable.

## 10. Ordre de travail et fichiers

1. Établir le témoin et le cas limite du §12 depuis les références du §1.
2. Ajouter petits cas de boîtes décalées, scripts multilingues, signatures factices, pièces jointes, corruption et révisions. Générer la charge lourde hors Git.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC et validation positive et négative des jeux de données ou du schéma, PY sur les oracles utilisés. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Inclure un PDF volontairement tronqué dont le résultat attendu est un refus. Un générateur indisponible doit empêcher de déclarer son cas reproductible.

## 12. Non-régression et acceptation

- [ ] C1 · Deux générations dans des répertoires neufs donnent les mêmes attentes sémantiques.
- [ ] C2 · Contrôler SHA des entrées figées, provenance, licences, refus attendus et témoins positifs et négatifs par page.
- [ ] C3 · Aucun document privé.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Geler la référence précédente et invalider les résultats dérivés de toute entrée incorrecte. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Sol
- Effort de raisonnement recommandé : High
- Escalade : si l’héritage des objets ou l’indépendance d’un oracle est ambigu, passer à Astra 6.3 High.
- Revue indépendante : obligatoire · oracles PDF

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Compléter les 34 hashes avec les témoins non vides GREF de TEST_STRATEGY, dont pdf-links-layout, pdf-acroform et le cas combiné. Publier le manifeste attendu par occurrence et vérifier qu’une annotation supprimée à rendu constant est détectée. Inclure aussi droits, annulation et sentinelles d’expurgation.

## 16. Journal d’exécution

Ajouter une entrée par tentative, sans effacer les précédentes.

- Date, agent, tentative, branche, worktree et SHA de départ —
- Prérequis intégrés, réservation, inspection et constats —
- Décisions, dérogations et écarts, lien ADR ou amendement —
- Implémentation, fichiers, contrats, compatibilité, sécurité et intégrité —
- Tests par couche (commande, environnement, nombre, résultat, code de sortie, preuve) —
- Mesures, protocole, référence, écarts et limites —
- QA manuelle, accessibilité et plateformes réellement couvertes —
- Chaque critère C1… et contrôle transversal, PASS / FAIL / NOT_RUN / BLOCKED / N/A motivé —
- Blocages, limites, documentation, dette et suites pour les dépendants —
- SHA des commits de réalisation, diff, état Git final et worktree —
- Proposition REVIEW ou BLOCKED, push non effectué —


### 19 décembre 2026 · tentative 1

**Attribution.** Codex, modèle de la session GPT-6, variante et effort non exposés. Écart enregistré à la recommandation Sol High. Mainteneur du projet confirmé comme relecteur indépendant dans la session de lancement. Branche `agent/20261216T213020267043Z` et unique checkout `/workspace`. Dérogation du mainteneur limitée à l’isolation du worktree, avec exécution séquentielle dans ce checkout. Hôte `394aa150bf76`, Linux x86_64 WSL2 6.6.87.2, Intel Core i7-1255U, 12 CPU logiques, sans port ni service réservé. Créneau UTC `2026-12-19T15:52:52Z/2026-12-19T22:00:00Z`.

**Réservation et continuité.** Avant réservation, branche de session et branche centrale à `205811f37eef6c718aa2e0d5f90401cfd39404f1`, arbre `50bd214815ee30c272800b07f05286319c4d41bf`, blob du registre `f1cee3dcbe61d6fbad4a37d7fd0e106f77a1b805`. Aucun parent obligatoire et aucune réservation concurrente visible. Les 34 empreintes et les deux contrôles DOC de la base préalable passent. Réservation officielle et base `42932652e78b622fe133d6c1c7c0cd409188d202`, arbre `498380973d676899dbdcc92fd35c32f217b5b71f`, blob du registre `cb254e6583ea73690f29e1eee104a541ebe82518`. Avance rapide locale de la branche centrale limitée à ce commit. `python -B docs/migration-native/check.py --session MIG-003 Codex 42932652e78b622fe133d6c1c7c0cd409188d202` retourne 0 après confirmation de l’attribution. `git rev-parse --verify --quiet refs/heads/main` retourne 1. La comparaison de lot avec main reste à documenter dans le dépôt de référence.

**Réalisation.** [Banc, provenance et rejeu](../../../../experiments/migration-native/MIG-003/README.md) au commit `d0ded97ba2e443a9ce78622a0f931a85df0d492b`. [Manifeste](../../../../experiments/migration-native/MIG-003/manifest.json) des 34 références et 15 cas ajoutés, dont 14 PDF figés pour 51 628 octets. [Scénarios](../../../../experiments/migration-native/MIG-003/scenarios.json) d’ordre original, extraction, fusion A2/B1/A2, rotation relative, renvoi sur soi, collision de champs, droits, annulation et expurgation. Les 5 témoins lourds ont été générés sous sortie ignorée. Le PDF à pièce jointe mesure 53 508 898 octets. Le témoin d’expansion mesure 17 196 octets pour 16 Mio décodés. Les frontières d’image couvrent des largeurs 4 095, 4 096 et 4 097 à hauteur 4 096. Les seuils de produit restent à qualifier.

**Outillage et ressources.** CPython 3.12.16, uv 0.13.5, zlib 1.2.13, PyMuPDF 1.26.3, pypdf 6.14.2, pytest 8.3.4, Ruff 0.8.4. QPDF 11.3.0 et Poppler 22.12.0 avec polices Liberation de Debian Bookworm et cache fontconfig isolé. Tesseract 5.3.0 et eng/fra/osd épinglés par `scripts/prepare-ocr-resources.py` dans le cache du ticket. Source de Noto Sans 2.015 sous OFL 1.1 contrôlée par empreinte. Les outils externes ont été préparés pour la QA locale. Aucun changement de lock ni de dépendance applicative, aucun usage d’un composant candidat sous suspension MIG-001. [Notices du banc](../../../../experiments/migration-native/MIG-003/README.md#provenance-et-droits)

| Artefact d’outillage | SHA-256 |
|---|---|
| QPDF `11.3.0-1+deb12u1` | `85679049865b2fa7b15e84d95452ee235ddc129fbd014958d11e99fb4b7fbc13` |
| Poppler-utils `22.12.0-2+deb12u3` | `7e328919d626d9d988832eb1e4adff4ceed275abcdabcb61ec0b3bf2dc64260d` |
| Liberation `1:1.07.4-11` | `efd381517f958b01969343634ffcbdd60056be7779af84c6f53a005090430204` |
| Tesseract `5.3.0-2` | `311fed91c7311cfee54c28a0f21d700377b8131a9d114628d36d2563f99e1730` |
| Ghostscript 10.08.1, archive officielle AGPL, cache QA | `54b2f1316127cafc02e5d474a6433831fb71efdcb2187474077c8e0f0abcf714` |

**Commandes et résultats.** `cache=/workspace/.cache/MIG-003/<base>`, `sortie=/workspace/data/output/MIG-003/4293265`. Les commandes Python utilisent les répertoires uv, venv, temporaires et caches de cette tentative. L’environnement d’exécution des oracles fixe `LC_ALL=C.UTF-8`, `PYTHONPATH=/workspace`, le PATH et les bibliothèques QPDF/Poppler extraites. Le profil système emploie le répertoire Tesseract local avec modèles épinglés et configuration PDF Debian. OCRmyPDF 16.13.0 est dans un venv distinct. Le binaire Ghostscript 10.08.1 du snap officiel est lancé seul par un chargeur glibc 2.41 extrait sous cache, avec libstdc++ 14.2.0. Les autres processus utilisent le runtime de l’hôte. L’accès `services/pdf-engine/build/ocr` demandé par les tests historiques a utilisé un lien ignoré temporaire vers les modèles épinglés.

| Contrôle | Commande depuis la racine sauf mention | Résultat et preuve |
|---|---|---|
| DOC | `python -B docs/migration-native/check.py`, `python -B scripts/check-doc-links.py`, `sha256sum --quiet -c docs/migration-native/fixtures.sha256`, contrôles diff/index/statut | PASS, tous code 0. 71 tickets, 104 dépendances, 34 niveaux, zéro lien cassé et 34 empreintes historiques vérifiées. |
| Continuité | `GIT_NO_REPLACE_OBJECTS=1 python -B docs/migration-native/verify_history.py`, `git merge-base --is-ancestor` sur plan, raccordement et réservation, `git diff --exit-code 994e3e0^1 994e3e0` | PASS, tous code 0. Huit couples vérifiés et arbres du raccordement identiques. |
| PY, environnement et lint | Dans `services/pdf-engine`, `uv sync --locked` puis `uv run --no-sync ruff check .`. Depuis la racine, `ruff format --check --config services/pdf-engine/pyproject.toml experiments/migration-native/MIG-003` et `ruff check --config services/pdf-engine/pyproject.toml experiments/migration-native/MIG-003` | PASS, tous code 0. 27 dépendances installées depuis le lock. |
| PY, oracles et jeux de données | `pytest -q --basetemp "$sortie/oracles-final" -o cache_dir="$cache/pytest-cache-oracles" --junitxml "$sortie/oracles-final.xml" experiments/migration-native/MIG-003` | PASS, code 0, 66 réussites, 0 échec et 0 ignoré, 5 avertissements SWIG, 9,57 s. Deux générations complètes neuves, contenu et droits comparés aux attentes puis aux références figées. |
| PY, référence historique système | Dans `services/pdf-engine`, `uv run --no-sync pytest -rs --ignore=tests/test_docx_real_document.py --ignore=tests/test_docx_cover_page.py --ignore=tests/test_docx_corteva_regression.py --basetemp "$cache/pytest-backend-system-final" -o cache_dir="$cache/pytest-cache-backend" --junitxml "$sortie/backend-system-final.xml"` | PASS, code 0, 559 réussites, 0 échec et 5 ignorés, 5 avertissements SWIG, 133,14 s. Trois tests visuels LibreOffice indisponibles, un contrôle AES pypdf optionnel sans cryptography dans le venv verrouillé, un cas OCR embarqué exécuté dans la série ciblée. |
| PY, OCR embarqué ciblé | Dans `services/pdf-engine`, `PDF_ENGINE_OCR_RUNTIME="$cache/ocr" uv run --no-sync pytest -q -rs tests/test_conversion.py tests/test_conversion_filenames.py tests/test_redaction_index.py --basetemp "$cache/pytest-backend-embedded" -o cache_dir="$cache/pytest-cache-backend-embedded"` | PASS, code 0, 64 réussites, 0 échec et 0 ignoré, 5 avertissements SWIG, 55,71 s. |
| Contrôles plateforme | Inspection visuelle des rendus Poppler de A2, de l’article et du masque fermé. Rendu A/A et A/mutation sur A2 à 144 DPI. | PASS sous Linux sans affichage. Formulaire ALPHA visible, note cachée, caractères témoins de chaque écriture et bandes rouge/noire/bleue visibles. WEB, DESK, tests d’accessibilité, Rust et packaging N/A pour ce banc. |

**Écarts observés et reprises.** La première exécution de la suite d’oracles retourne 1 sur deux erreurs du vérificateur, la matérialisation de CropBox par pypdf et le type de chaîne de Contents dans la signature. La version corrigée inspecte le graphe brut via QPDF et les octets originaux de Contents. Une relance retourne 1 car le second ID OCR a été sérialisé sous forme littérale. Désormais seul le champ trailer `/ID` est normalisé dans les scans OCR. Le premier `git diff --cached --check` retourne 2 sur les espaces réglementaires des entrées xref PDF classées comme texte. L’attribut Git binaire local corrige cette classification. Les relances après modification réussissent.

La première exécution PY globale avec runtime embarqué dans l’environnement retourne 1, 525 réussites, 10 échecs et 29 ignorés. Les tests de la voie système prennent alors la voie embarquée. La deuxième exécution, système avec Tesseract seul, retourne 1, 544 réussites, 5 échecs et 15 ignorés. Quatre conversions demandent OCRmyPDF et un test d’index OCR requiert la configuration PDF de Tesseract. La reprise ciblée avec OCRmyPDF 16.13.0 et Ghostscript Bookworm 10.0.0 retourne 1, 5 réussites, 4 échecs, 1 ignoré et 34 désélectionnés. OCRmyPDF refuse explicitement ce Ghostscript. La commande OCR hors backend retourne 3 sur cette combinaison. Le snap 10.08.1 lancé directement retourne 1 sur la glibc de l’hôte. Le chargeur isolé permet ensuite au même binaire de faire passer la commande OCR hors backend, code 0. Les résultats des suites se recouvrent.

**Preuves filtrées.** SHA-256 du manifeste `012190ef3fc47b4295d850e326fdbdd774cab93ff9e04c61b304c8ce75b65412` et des scénarios `83781097c29d27d2d093ff018b911a24311cde971a2ad1c1a28adc170cc9e3c4`. Rapport XML des oracles `783ca1ce2215ad294cee62362dcec5fe57820a267b6768f3e9ad5690404b0f8a` et rapport XML PY système `aa0ad77e7562eedb003ac62d28a21fafc362e6cc331a0d73a3357450c6d859b8`. Les deux rasters Poppler de 426 × 304 de A2 avec et sans note ont le même SHA-256 `aff7b2471f0554f385c8500659193551f455741cd6db9e0fbab55e0fe0a08d3e`. Les rapports, rasters et générations restent sous `sortie` ignorée. Les codes QPDF 2 et les refus pypdf strict des deux entrées tronquées/corrompues font partie des résultats attendus. La signature factice produit le diagnostic CMS et le verdict de non-validation chez pdfsig.

| Critère | État et justification |
|---|---|
| C1 | PASS. Deux arborescences neuves. 39 cas identiques octet pour octet, 8 OCR stables hors `/ID`, 2 chiffrés stables par propriétés. |
| C2 | PASS. Les 34 SHA historiques et les 14 nouveaux SHA figés sont vérifiés avant et après lecture. Cas sans recette rejeté. Attentes par page, refus, licences et provenance documentés. |
| C3 | PASS. Recettes synthétiques et entrées suivies autorisées seules utilisées. Suite PY exécutée avec exclusion explicite des trois modules DOCX à données privées ou de provenance non établie. |
| A1 | PASS pour le banc. GREF indépendant, note et popup supprimées à pixels constants, parent rompu, destination détournée, droits élargis et sentinelle résiduelle détectés. Annulation vérifiée sur traces et effets disque synthétiques. |
| Référence et contrôle transversal | PASS pour le périmètre. Les tests de consommation de la référence et les oracles passent sur les profils indiqués. Les cinq ignorés du profil système sont explicités et le contrôle AES indépendant via QPDF est exécuté. |

**Limites et suites.** Le banc prépare les invariants de greffe pour MIG-006 et les données de comparaison pour MIG-009. MIG-006 doit exécuter les plans sur candidat autorisé après MIG-001 et vérifier navigation, édition, impression et isolation des doublons. MIG-009 doit conserver les attentes indépendantes, qualifier les écarts historiques et calibrer les tolérances inter-moteurs. La signature factice prouve le refus d’un conteneur CMS invalide et la cohérence structurelle des plages. L’annulation porte sur le contrat et le disque de test. L’expurgation vérifie une projection analytique et un graphe fermé stylisé. Ces preuves laissent à MIG-405/MIG-406 la validation des véritables sorties, y compris les variantes de compression. Windows et macOS restent hors qualification de cette exécution.

**Git et remise.** Réservation `42932652e78b622fe133d6c1c7c0cd409188d202`. Réalisation `d0ded97ba2e443a9ce78622a0f931a85df0d492b` et commit de rapport séparé identifiable par le sujet `docs(MIG-003): record corpus execution and review evidence`. Le delta de réalisation contient 21 fichiers exclusifs au banc. Le rapport ajoute uniquement cette entrée. `git diff --check`, `git diff --cached --check` et `git diff --check BASE..HEAD` au code 0. Contrôle du périmètre et de l’arbre propre après commit. Branche centrale à la réservation, `/workspace` seul worktree, aucun push. Proposition **REVIEW** au mainteneur et au coordinateur, revue à renseigner au §17.

## 17. Revue et intégration

À ajouter par relecteur puis intégrateur, avec date et identité.

- Commits relus, conformité au contrat, ADR et amendements —
- Couverture critère par critère, tests relancés, environnement, codes et artefacts —
- Écarts, risques, régressions, corrections attendues et décision motivée —
- Autorisation, résolution de conflits, anciens et nouveaux SHA, commit de rapport —
- Contrôles après intégration, état du registre, statut final et porte de lot —

### 19 décembre 2026 · verdict du mainteneur

Le mainteneur du projet, relecteur indépendant désigné à la réservation, a confirmé avoir relu MIG-003 et a validé le ticket dans la session de coordination. Le verdict porte sur la réalisation `d0ded97ba2e443a9ce78622a0f931a85df0d492b` et le rapport `1271d8091b49a0bd450c8e421be009d6170988df`. Codex consigne ce verdict en tant que coordinateur.

- **Preuves de revue.** Les résultats pour C1, C2, C3 et A1, les cinq tests ignorés et les limites sont consignés au §16. Le mainteneur a communiqué son verdict. Aucun rejeu indépendant supplémentaire n’a été communiqué.
- **Contre-vérifications du coordinateur.** Continuité Git, ascendance du plan et du raccordement, contrôles DOC, 48 empreintes figées du manifeste et diff du périmètre au code 0 sur Linux x86_64 WSL2. `git rev-parse --verify --quiet refs/heads/main` retourne 1 dans ce clone.
- **Décision de branche.** Le mainteneur demande de poursuivre sur la branche de migration, sans fusion sur `main`. Les preuves restent sur la branche de session `agent/20261216T213020267043Z`. La branche centrale du chantier est `migration/python-to-native`. Cette décision porte sur la destination des travaux.
- **Statut.** `VALIDATED` dans le registre. La comparaison pré-intégration avec `main` reste à obtenir du dépôt de référence. L’intégration des commits de réalisation et de rapport, la vérification des SHA intégrés et le passage à `DONE` suivent ce contrôle. Aucun push.

### 19 décembre 2026 · intégration locale

Le mainteneur a confirmé sa validation et autorisé l’intégration locale de MIG-003 sur `migration/python-to-native` après le signalement de l’absence de `refs/heads/main`. Le coordinateur applique cet accord en reportant la comparaison avec `main` pour cette intégration seule. `git rev-parse --verify --quiet refs/heads/main` retourne 1 et aucun dépôt distant n’est configuré dans ce clone. La comparaison reste due au contrôle de lot sur le dépôt de référence. Aucun changement de `main` ni de la politique des autres intégrations.

- **Réalisation.** `d0ded97ba2e443a9ce78622a0f931a85df0d492b` → `52a7a3c561bcd1d4a1d192b289b5b72d4b31b04a`.
- **Rapport.** `1271d8091b49a0bd450c8e421be009d6170988df` → `cd143e638caf2c8ef5ba4852555cae3ee3af0713`.
- **Application.** Codex a appliqué les deux commits par cherry-pick avec provenance `-x` depuis `97ccf28cb9e323cc7475d45e1a41d913193935c3`, dans le checkout unique. Aucun conflit à résoudre. L’arbre du banc est identique à la réalisation relue. Les chemins applicatifs et scripts partagés sont identiques à la base d’intégration.
- **Contrôles intégrés.** `python -B docs/migration-native/verify_history.py`, `python -B docs/migration-native/check.py`, `python -B scripts/check-doc-links.py`, `sha256sum --quiet -c docs/migration-native/fixtures.sha256`, contrôles de diff et Ruff du banc au code 0. Sous Linux x86_64 WSL2 avec l’environnement épinglé du §16, `pytest -q --basetemp data/output/MIG-003/integration-cd143e6/oracles -p no:cacheprovider --junitxml data/output/MIG-003/integration-cd143e6/oracles.xml experiments/migration-native/MIG-003` retourne 0, 66 réussites, 5 avertissements SWIG et 0 ignoré. SHA-256 du XML `e7d518b197d7438eca021debcf818d7296246da44f5f2fa9ea34c5ead0c3b03e`.
- **Clôture.** Le coordinateur enregistre les deux SHA intégrés au registre dans un commit dédié. L’intégration du corpus ne lève aucun blocage de MIG-001 ni aucune condition de licence. Aucun push.
