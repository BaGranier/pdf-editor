# QA-CORPUS-001 — Corpus PDF complexe et oracles de qualification indépendants

**Type :** QA / infrastructure de qualification  
**Priorité :** P0  
**Statut initial :** à réserver  
**Orchestrateur :** Sol Medium  
**DEV :** Sol High  
**QA indépendante :** Luna si disponible ; Terra Medium en repli  
**FIX :** Sol Medium ou Sol High selon la difficulté  
**USER :** mainteneur

## 1. Contexte et objectif

Le profil desktop natif de PDF Studio Local (React/PDF.js, Tauri, PDF Core Rust/MuPDF) reste PARTIAL, notamment pour l'organisation des pages de documents complexes, le texte natif, l'OCR et le biffage. Les campagnes MIG-MVP ont apporté des preuves ciblées, mais les nombreux tests verts ne démontrent pas à eux seuls la compatibilité des PDF utilisés quotidiennement.

WORKFLOW-001 a défini les relais séquentiels DEV → QA → FIX → QA → USER. INFRA-001 a livré l'archivage sélectif et une procédure de copie contrôlée du corpus privé ; le mainteneur l'a accepté dans son périmètre, avec les réserves de qualification et de libération d'espace conservées. Ne pas inventer un visa de recette exécutée, un SHA intégré ou une validation Podman inexistante.

Le présent mandat constitue le socle de qualification des futurs tickets PAGES, TEXT, OCR, REDACT et EXPORT. Il doit créer **des reproductions structurelles synthétiques, publiques et déterministes**, inspirées des caractéristiques techniques de trois documents réels, ainsi que des attentes et des oracles indépendants capables de détecter les corruptions silencieuses.

Il ne doit pas intégrer ou corriger les fonctionnalités du produit, ni déclarer une quelconque progression de la parité sur la seule base de la création de fixtures.

## 2. Inspection préalable, prérequis et réservation

Depuis la racine :

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git log -5 --oneline
```

Lire les documents applicables et inspecter les outils réellement présents :

- `AGENTS.md`, `docs/migration-native/AGENTS.md`, `docs/agent-workflow.md` et le registre ;
- `docs/migration-native/FEATURE_TICKET_TEMPLATE.md`, `FEATURE_PARITY.md`, `TEST_STRATEGY.md`, `fixtures.sha256`, `docs/features/README.md` ;
- `experiments/migration-native/MIG-003/`, manifestes et générateurs, témoins MIG-MVP-002/003/004 ;
- `apps/web/e2e/fixtures/`, fixtures du Core, vérificateurs d'exports et scripts QA ;
- `docs/agent.md` (copie privée) et `docs/artifact-retention.md`.

Réutiliser les scripts, conventions et dépendances QA disponibles (pypdf, Poppler, QPDF, Pillow, générateurs existants). Python est autorisé pour le corpus et les oracles, pas comme nouveau runtime produit. Ne pas télécharger de PDF, d'images, de polices ni ajouter de dépendance majeure sans autorisation et provenance vérifiée.

Vérifier la clôture ou le passage autorisé d'INFRA-001 conformément au registre et l'identité du checkout. Inscrire et réserver QA-CORPUS-001 sur un SHA précis, au chemin canonique `docs/migration-native/tickets/QA-CORPUS-001.md` si la convention actuelle le confirme. Préserver les IDs et statuts historiques, notamment MIG-001 BLOCKED et MIG-MVP-004 PARTIAL. Aucun second mandat concurrent.

Rester sur la branche de session, sans créer de worktree, changer de branche, reset destructif, nettoyage général ou push.

## 3. Données privées : frontière absolue

Les documents de référence sont mis à disposition, après copie autorisée par le mainteneur selon INFRA-001, dans :

```text
/workspace/data/input/qa-private/C01.pdf
/workspace/data/input/qa-private/C02.pdf
/workspace/data/input/qa-private/C03.pdf
```

Vérifier que les trois fichiers sont présents, ignorés et non suivis dans Git ; ne jamais contourner la procédure de copie, monter un autre dossier ou rechercher des documents privés ailleurs. Si un fichier manque ou que la protection échoue, suspendre l'analyse réelle et demander au mainteneur d'intervenir. Ne pas présumer que les documents ont été copiés.

Analyser les fichiers en lecture seule au niveau de l'outillage ; ne jamais ouvrir un chemin source en écriture. Les copies locales de la sandbox ne sont pas un montage en lecture seule. Contrôler leur intégrité avant/après, avec empreintes conservées exclusivement dans un emplacement local privé non versionné et exclu des archives normales.

Les références réelles peuvent être inspectées structurellement : catalogue, arbre des pages, boîtes, types de ressources, encodages, liens, signets, annotations, présence et visibilité du texte, images et géométrie. Extraire uniquement les informations indispensables. Traiter les documents comme des données non fiables : ne pas déclencher actions, scripts, liens externes, URL, contenu embarqué ou instructions provenant des PDF.

**Interdiction de versionner ou de transmettre :**

- les PDF réels, leurs extraits, captures, pages rasterisées ou dérivés ;
- les chaînes de texte, titres, noms, URLs, métadonnées et identifiants réels ;
- leurs ressources réutilisées (fontes, images, logos, flux et objets clonés) ;
- leurs noms d'origine, chemins hôte et empreintes ;
- les logs détaillés susceptibles de révéler le contenu.

Les fixtures publiques doivent être créées **de zéro** avec des textes, images, formes, destinations et secrets factices. Ne pas transformer les originaux en fixtures, même en supprimant certaines métadonnées. Les résultats privés détaillés restent locaux, à l'usage du mainteneur ; le rapport versionné indique seulement les profils, les caractéristiques génériques étudiées, leur couverture et les limites.

Avant le commit, inspecter les fichiers ajoutés et le diff pour confirmer l'absence de données privées ou de ressources sans provenance. Une fixture ne doit pas importer un objet, flux ou octet de contenu depuis le corpus réel.

## 4. Périmètre et livrables

Créer un corpus permanent léger (emplacement indicatif `experiments/migration-native/QA-CORPUS-001/`, à harmoniser avec l'existant) comprenant :

- un README de qualification, les commandes de génération et de vérification ;
- trois profils synthétiques principaux, avec noms distincts des originaux privés ;
- les variantes utiles et témoins négatifs générés ;
- un générateur reproductible et le manifeste versionné des fixtures synthétiques ;
- des attendus indépendants (identités de pages, texte de référence, relations, géométrie, cas de refus) ;
- des oracles autonomes, tests de ces oracles et rapport QA ;
- une matrice de scénarios reliée aux futurs tickets.

Ne pas dupliquer massivement les fixtures existantes. Préférer trois documents principaux courts (quelques pages à une douzaine pour C01/C02, trois à six pour C03), des variantes minimales et des négatifs temporaires. Viser un corpus versionné inférieur à 15 Mo au total ; si nécessaire proposer une génération à la demande plutôt que versionner des binaires volumineux. Ce seuil est une cible de stockage, non une exigence de réduire la qualité des scans au détriment des tests.

### A. C01-SYN — Structure et navigation complexes

Le document réel C01 est un rapport numérique comportant un graphe de navigation riche (signets, destinations nommées, liens internes/externes, labels), des annotations, des polices incorporées variées, des éléments vectoriels et mathématiques.

Le témoin synthétique doit reproduire les classes de relations, pas la mise en page ni le contenu originaux :

- pages reconnaissables par identifiants visuels et textuels uniques et stables, par exemple `C01-P01` à `C01-P08` ;
- signets hiérarchisés, liens directs et liens vers destinations nommées ;
- arbre de destinations avec plusieurs niveaux ou un exemple de feuille et une variante imbriquée ;
- labels de pages avec préfixes ou séquences distinctes et action d'ouverture interne passive, sans action exécutable ;
- au moins un lien pointant vers une page qui sera supprimée ou extraite dans un futur scénario, et un lien pointant vers une page qui sera conservée ;
- annotations de types représentatifs (note, forme, texte libre et/ou dessin) sur des pages distinctes ; vérifier leurs relations et leur apparence selon les capacités des outils ;
- ressources partagées, images et contenu vectoriel, texte multiligne/colonnes, caractères accentués, une formule ou des glyphes non triviaux ;
- polices et encodages variés, dont CID avec Unicode si une ressource autorisée est disponible ; documenter les encodages non reproduits (par exemple Type 3) au lieu d'inventer une couverture ;
- au moins une combinaison de CropBox non triviale et rotation, avec géométrie de référence vérifiable.

Préparer les scénarios conceptuels suivants : suppression d'une page ordinaire, suppression d'une page ciblée, duplication, déplacement d'une plage, extraction, import d'une page annotée et fusion avec C02.

Pour chacun, expliciter l'ordre attendu des identités, le traitement des relations, et ce qui relève d'une décision fonctionnelle non encore prise. Ne pas imposer une sémantique métier arbitraire pour les liens pointant vers une page supprimée ou les signets dupliqués ; prévoir les invariants et signaler les décisions à instruire dans PAGES-001/PAGES-002. L'oracle doit savoir vérifier une attente déclarée sans dépendre de la logique du Core.

Les AcroForms et PDF balisés ne sont pas des caractéristiques constatées dans ces trois originaux ; référencer les fixtures existantes pour ces familles, sans leur substituer une couverture fictive.

### B. C02-SYN — Graphisme complexe et tolérance à une anomalie

Le document réel C02 est une présentation paysage avec superposition de fonds images, texte natif, formes vectorielles, ressources graphiques réutilisées et une référence documentaire invalide tolérée par certains lecteurs.

Créer un témoin sain et une variante négative identifiable :

- pages paysage (ratio proche de 16:9), identifiants distincts ;
- une image de fond réutilisée par référence, plusieurs images de taille différente et des blocs de texte natif superposés ;
- texte positionné en blocs et lignes, éléments graphiques et texte volontairement proche, références géométriques simples ;
- formes vectorielles et au moins un élément graphique partagé ;
- caractères français accentués et plusieurs styles autorisés ;
- lien externe factice non activé (domaine réservé ou URL de test), si utile ;
- un contenant de texte réellement numérique avec grand fond raster, afin qu'une grande image pleine page ne suffise pas à classer la page comme scan.

Variante négative C02 : introduire de manière contrôlée une référence passive invalide (par exemple destination, /Outlines ou objet absent) représentative d'un catalogue imparfait, sans script, action active, exploit, document externe ni payload. Conserver une version saine correspondante. Documenter précisément l'anomalie introduite et les résultats des outils stricts et tolérants.

Une erreur de QPDF ou pypdf strict sur ce témoin volontairement invalide n'est pas un PASS structurel ordinaire. Le manifeste doit distinguer le résultat attendu de détection, les comportements observés des lecteurs et la future politique de refus/réparation du produit. Ne pas fabriquer une compatibilité générale à partir de l'ouverture du fichier.

### C. C03-SYN — Scan, couche de texte invisible et document hybride

Le document réel C03 contient sur chaque page une image de scan pleine page avec texte invisible extractible, ainsi qu'une modification vectorielle sur une page. Créer de zéro des pages de texte synthétiques françaises/anglaises, rasterisées localement, avec mots de référence, accents, nombres, blocs et coordonnées connues.

Profils minimaux à livrer :

1. **Scan seul** : images pleine page, sans aucun texte extractible, résolution cible proche de 300 DPI ; vérité terrain textuelle externe au PDF.
2. **Scan + couche texte invisible** : même raster, couche invisible alignée (mode de rendu invisible), texte extractible connu, sans recouvrement visuel.
3. **Hybride** : au moins une page numérique et une page scannée sans couche OCR, et une page avec couche déjà présente si possible.
4. **Variantes** : au moins un cas d'orientation 90° et un cas de qualité dégradée ou d'inclinaison légère si cela demeure reproductible. Ajouter une modification vectorielle factice à une page scannée.

La couche invisible de référence est produite synthétiquement à partir du texte et des positions connues ; ne pas la présenter comme le résultat d'un OCR de production. Vérifier :

- absence réelle de texte extractible pour le scan seul ;
- visibilité et géométrie du texte de référence ;
- équivalence visuelle des rasters avant/après ajout de la couche invisible, hors modification vectorielle prévue ;
- différenciation page par page entre scan seul, scan avec texte et page numérique ;
- présence d'un secret factice à tester ultérieurement en OCR et biffage, distinct du texte voisin ;
- contrôle de la géométrie après rotation et lien avec la vérité terrain.

Fournir le texte de référence, les zones et un mode de comparaison CER/WER ou équivalent documenté, avec normalisation explicite. Les seuils de qualité OCR du produit seront fixés au ticket OCR-001 ; ne pas prétendre avoir testé l'intégration OCR native.

## 5. Manifestes et oracles indépendants

### Manifeste du corpus

Pour chaque fixture/variante publique, inclure selon pertinence :

- ID stable, chemin, provenance synthétique, licence des éventuelles ressources utilisées ;
- SHA-256, taille, nombre de pages, profil et version du générateur ;
- commande de régénération, seed, versions et dépendances nécessaires ;
- identifiants logiques de page, ordre initial, types de boîtes/rotation ;
- inventaire des capacités couvertes/non couvertes et statut attendu (sain ou négatif intentionnel) ;
- références vers les attendus et les oracles.

Le générateur doit être relançable hors ligne sur les dépendances QA qualifiées. Figer les dates/IDs aléatoires lorsque les bibliothèques le permettent et vérifier deux générations. Si une différence binaire est incontournable entre versions/environnements, documenter sa cause, définir une stabilité canonique des attentes/structures et ne pas annoncer une reproductibilité bit-à-bit non obtenue. Les fixtures versionnées restent protégées par leurs SHA ; ne pas modifier silencieusement leur manifeste ni les références historiques.

### Oracles génériques réutilisables

Privilégier les lecteurs externes à MuPDF natif pour la contre-vérification : pypdf, QPDF, Poppler. Les générateurs et les lecteurs d'oracle ne doivent pas partager une assertion tautologique. Les attendus métier sont définis séparément du mécanisme ayant écrit le PDF ; un oracle ne valide pas automatiquement une sortie en prenant ses valeurs observées pour vérité attendue.

Créer un point d'entrée de vérification documenté, permettant d'évaluer une fixture ou une future copie exportée avec une attente/scénario explicite, sans importer d'API du produit.

| Oracle | Attendu minimal |
|---|---|
| Structure | Réouverture indépendante, contrôles QPDF, statut sain/négatif, comptage des pages |
| Organisation | Identités et ordre des pages, boîtes/rotation, sélection des pages selon le scénario |
| Relations | Résolution des signets, liens directs/nommés, labels, actions passives, annotations sur les pages attendues |
| Rendu | Comparaison indépendante des pages pertinentes (Poppler), dimensions et zones avec tolérances justifiées |
| Texte | Texte attendu, caractères accentués, blocs/lignes et géométrie (pdftotext -bbox ou autre lecteur indépendant) |
| OCR | Texte de référence, présence/absence de couche, comparaison des mots, géométrie et mesure de qualité réutilisable |
| Source | Vérification de l'empreinte initiale/finale pour les entrées synthétiques ; contrôle privé séparé pour les originaux |
| Non-régression | Détection de pertes ou modifications de contenu et de relations hors périmètre |

Ne pas exiger que les numéros d'objets indirects, la représentation interne d'un arbre ou la compression restent identiques après une réécriture légitime. Comparer les relations sémantiques et les contenus. Pour les contrôles visuels, fixer la résolution, le référentiel de coordonnées, les tolérances et versions ; ne pas appliquer un seuil arbitraire à des rendus de moteurs différents.

Préparer les contrôles futurs de biffage (secret factice présent dans couche texte et/ou raster ; contexte voisin à conserver). Un simple échec d'extraction du mot ne démontre pas à lui seul l'effacement irréversible des flux, ressources et versions antérieures ; l'oracle complet d'expurgation reste un livrable du ticket REDACT-001 et des critères EXP existants.

### Tester les oracles par injection de défauts

Démontrer que les oracles échouent lorsqu'un invariant est volontairement rompu sur une copie de test, notamment :

- permutation incorrecte, page manquante ou duplication inattendue ;
- cible nommée ou signet redirigé vers le mauvais contenu ;
- annotation ou label perdu sur une page conservée ;
- décalage d'une zone de texte ou perte d'un mot connu ;
- ajout d'une couche de texte sur une page censée être sans texte, ou suppression de la couche attendue ;
- différence de rendu volontaire clairement observable ;
- modification d'une entrée par comparaison de hash ;
- graphe invalide volontaire et refus/diagnostic attendu, distinct d'une fixture saine.

Les négatifs doivent être générés à partir de synthétiques, dans des dossiers temporaires bornés. Ne pas corrompre les fixtures versionnées. Établir au moins un négatif indépendant par famille d'oracle critique. Une campagne qui ne vérifie que des cas positifs ne suffit pas.

## 6. Workflow multi-agent et maîtrise du périmètre

- ORCHESTRATEUR : Sol Medium, réserve et transmet le mandat, les chemins autorisés et le SHA.
- DEV : Sol High. Inspecte les références privées au niveau strictement nécessaire, réutilise le corpus historique, livre générateur, fixtures, manifestes, attentes et scripts de qualification.
- QA : exécutant distinct, contexte neuf. Recevoir le mandat, le SHA candidat, les fixtures synthétiques, les critères et les commandes. Les PDF réels ne sont pas nécessaires à cette phase sauf vérification privée minimisant l'accès expressément autorisée. Examiner la provenance et le diff, rejouer la génération et les oracles, produire des négatifs indépendants. Ne pas modifier le produit ni affaiblir une assertion.
- Tenter Luna si le lanceur accepte la sélection explicite d'un identifiant vérifié (par exemple `gpt-6-luna` si réellement disponible). Noter modèle demandé, accepté et effectivement attesté séparément ; basculer vers Terra Medium distinct si indisponible. Ne pas multiplier les tentatives.
- FIX : Sol Medium ou High selon l'anomalie ; requalification du SHA corrigé.
- Deux cycles FIX → QA maximum, puis arbitrage.
- USER : accepte le corpus et ses limites. Sa recette est distincte de futurs tests fonctionnels du produit.

Pas de changement de conteneur entre les phases, pas de lecture exhaustive de l'historique, pas de reconstruction du moteur natif. Aucun build Rust/Tauri ni campagne complète Vitest/Playwright pour ce chantier exclusivement QA. Ne pas lancer un OCR lourd ou multiplier les documents de charge. La qualification de grandes tailles peut réutiliser les campagnes historiques.

## 7. Critères d'acceptation et qualification

| ID | Critère | Preuve |
|---|---|---|
| Q01 | Corpus réel disponible et protégé ; aucune fuite | Prévol, intégrité locale avant/après, examen du diff sans publication de noms réels, contenu ou hashes |
| Q02 | C01 structurel synthétique | Identités, liens, destinations, labels, annotations, géométrie et ressources vérifiés par lecteurs indépendants |
| Q03 | C02 graphique synthétique et négatif | Fonds partagés, texte natif, rendu/positions ; anomalie passive volontaire détectée et documentée |
| Q04 | C03 et variantes | Scan sans texte, couche invisible, hybride et orientation vérifiés ; vérité terrain externe |
| Q05 | Reproductibilité et provenance | Régénération vérifiée, versions, manifestes et SHA publics des fixtures uniquement |
| Q06 | Oracles indépendants utilisables | Commandes de vérification et attentes calculées séparément ; échec explicite en cas de divergence |
| Q07 | Tests négatifs | Défauts injectés détectés, sans modifier les fixtures d'origine |
| Q08 | Réutilisation future | Matrice PAGES/TEXT/OCR/REDACT/EXPORT et exemples de scénarios, avec couvertures manquantes indiquées |
| Q09 | Compatibilité documentaire et Git | Contrôleur du registre, liens, diff et intégrité des fixtures historiques ; pas de régression de leur manifeste |
| Q10 | Confidentialité et stockage | Aucun document/résultat privé versionné ; tailles réelles du corpus synthétique et choix d'archivage documentés |

Un résultat de structure/rendu d'une fixture ne vaut pas PASS de la fonctionnalité produit. Pour une caractéristique impossible à reproduire avec les outils autorisés, indiquer PARTIAL/NOT_RUN, la raison et un plan de couverture future. Ne pas remplacer une exigence essentielle manquante par un témoin simple en prétendant reproduire la structure complexe.

Exécuter les contrôles documentaires et Git réellement disponibles, ainsi que les tests unitaires des générateurs/oracles concernés. Préserver les SHA historiques. Le rapport doit nommer précisément les versions et commandes utilisées, quelle que soit la configuration des postes.

## 8. Recette mainteneur (10–15 minutes, sans compilation)

Fournir les commandes exactes livrées :

1. Identifier les trois profils synthétiques et leurs variantes ; ouvrir un document de chaque profil dans un lecteur distinct.
2. Vérifier visuellement les identifiants de pages, signets et liens du C01 ; constater la complexité graphique et le texte sélectionnable de C02.
3. Comparer deux variantes C03 : scan nu et scan avec couche textuelle invisible ; vérifier la sélection et les zones factices.
4. Lancer une commande d'oracle positive et un négatif représentatif ; constater le PASS et le FAIL attendu.
5. Vérifier l'absence des PDF réels et de leurs données dans les fichiers suivis ; confirmer que les copies privées originales sont inchangées.
6. Accepter le périmètre ou consigner les caractéristiques à renforcer.

Ne pas demander de test produit de suppression/import/OCR à ce stade. Cette recette valide exclusivement le corpus et les outils de qualification.

## 9. Hors périmètre

- Correctifs du PDF Core ou du viewer, réorganisation de pages réelle, OCR natif, biffage, conversion ou édition de texte.
- Refonte des stratégies globales, campagne complète de performance, packaging ou migration de backend.
- Publication du corpus réel, copie de ses ressources, anonymisation de ses pages dans des fixtures publiques.
- Levée de MIG-001 BLOCKED, des restrictions de redistribution ou changement de statut de MIG-MVP-004.
- Nettoyage des archives, modification du harnais Podman, création d'un orchestrateur externe.

## 10. Rapport et remise Git

Inscrire le rapport au bon emplacement du ticket, en conservant toutes les tentatives :

- base, candidat, SHA de QA et commits locaux ;
- profils, caractéristiques synthétiques vérifiées, écarts par rapport aux classes de structures visées ;
- emplacement des fixtures et manifeste public, méthode de génération, taille totale et versions ;
- liste des oracles, scénarios, défauts injectés et résultats ;
- limitations, contrôles NOT_RUN et recettes ; distinguer verdict de corpus et couverture produit ;
- contrôle de confidentialité, intégrité locale vérifiée sans publier les empreintes des trois sources privées ;
- modèle demandé/effectif si exposé, verdict DEV/QA/USER/intégration et prochaine action vers PAGES-001.

Créer des commits locaux cohérents. Aucun push, aucune intégration non autorisée, aucun visa humain fictif. Le passage au ticket suivant suit la convention de clôture adoptée par le mainteneur.

## 16. Journal d’exécution

### 30 décembre 2026 · DEV · premier candidat synthétique

**Réservation et candidat.** Branche `agent/20261230T144910878245Z`, référence centrale `d7e09b4e4dc62bf0921e939b026775554b2e15e7`, réservation `bf538316f139a69d05db5c25b10f7c6e1bc7e6f9`, réalisation `30dbf59c4c33bf46f08b84ea57b4bffdc154994f`. Exécutant `dev corpus` dans le checkout partagé. Sol High demandé. Modèle et effort effectifs du sous-agent non attestés dans l’environnement DEV.

**Livraison.** Six PDF publics synthétiques pour 1 715 757 octets et 25 pages cumulées. Le [README du corpus](../../../experiments/migration-native/QA-CORPUS-001/README.md) fournit la recette, les commandes, les scénarios futurs et les limites. Le [manifeste](../../../experiments/migration-native/QA-CORPUS-001/manifest.json) identifie les octets et les fontes. Les [attendus](../../../experiments/migration-native/QA-CORPUS-001/expectations.json) fixent les caractéristiques et relations à comparer. Le [test de déplacement](../../../experiments/migration-native/QA-CORPUS-001/test_corpus.py) contrôle des occurrences explicites sur une copie d’essai, dont huit rendus comparés après réorganisation.

**Environnement.** Debian 12 x86_64. CPython 3.12.16, Pillow 11.3.0 avec FreeType 2.13.3, zlib 1.2.13, pypdf 6.14.2, pytest 8.3.4, Ruff 0.8.4. QPDF 11.3.0 et Poppler 22.12.0 extraits des paquets Debian dans le cache propre au ticket sous `.cache/QA-CORPUS-001/dev`. Fontconfig 2.14.1 et Liberation 1.07.4 issus des paquets Debian. Aucun build ni démarrage du produit n’a été requis. Le cache sert au rejeu dans le checkout de session. La disponibilité des mêmes outils sur un autre hôte et une reprise sans réseau avec cache vide restent NOT_RUN.

**Exécution et preuves.** Commandes du [rejeu](../../../experiments/migration-native/QA-CORPUS-001/README.md#rejouer-depuis-la-racine), avec `run=data/output/QA-CORPUS-001/dev/final.qtWf7w` pour la dernière campagne. Sorties régénérées, détails des mutations, `suite.json` et texte de référence sont synthétiques et restent localement dans ce répertoire ignoré. Les résultats essentiels sont consignés ici.

| Critère | Résultat DEV | Observation |
|---|---|---|
| Q01 | PARTIAL · volet privé NOT_RUN | Réalisation issue exclusivement des profils publics, des polices suivies et de données factices. Existence, protection locale effective, empreintes avant/après et représentativité des références privées restent à vérifier par le mainteneur. |
| Q02 | PASS synthétique | C01 a huit identités, trois signets dont un imbriqué, trois destinations nommées sur trois niveaux, six annotations dont quatre liens, trois familles de labels, une action interne, une fonte Type 0 CID TrueType incorporée et lue en Unicode, une géométrie CropBox/Rotate et une image partagée. Les sondes vérifient le rendu de la note et du carré. |
| Q03 | PASS synthétique | Quatre pages 16:9 positives avec ressources partagées, images de détail et texte natif. La référence /Outlines absente est diagnostiquée par pypdf strict. QPDF 11.3.0 retourne 0 sur ce défaut. pypdf tolérant et Poppler lisent quatre pages, avec un rendu Poppler identique au témoin sain. |
| Q04 | PASS synthétique | Scan 300 DPI sans texte, même raster avec couche invisible alignée, hybride, rotation 90° du PDF et raster incliné à contraste réduit avec marquage vectoriel. Neuf paires visuelles de l’ensemble du corpus ont les mêmes pixels à 144 DPI. Extraction de la couche de C03-P01 puis mesure contre sa transcription, CER 0 et WER 0. |
| Q05 | PASS sur l’environnement décrit | Deux régénérations indépendantes retrouvent les six SHA et tailles figés. Générateur et provenance des deux fontes documentés. Les autres environnements n’ont pas été qualifiés. |
| Q06 | PASS synthétique | `generate.py` puis `oracle.py suite --directory "$run/generated"` code 0, cinq témoins SAIN et un NÉGATIF_DÉTECTÉ. Contrôles indépendants QPDF, pypdf et Poppler. `oracle.py check` retourne 0 sur le positif et 1 quand on lui donne l’anomalie avec l’attente saine. |
| Q07 | PASS synthétique | `pytest -q -p no:cacheprovider --basetemp "$run/tests"` code 0, 20 tests en 8,54 s. Ordre, manque et duplication, destinations et signets redirigés, annotation et labels perdus, mot déplacé ou perdu, couche ajoutée ou supprimée, variation de rendu, hash modifié, défaut du catalogue et troncature sont distingués. Le premier rejeu a montré que QPDF diagnostiquait la duplication avant l’oracle d’identité. Le négatif définitif contient deux objets page distincts afin de tester la duplication de contenu. |
| Q08 | PASS documentaire | Scénarios PAGES-001/002, TEXT, OCR, REDACT et EXPORT reliés aux attentes et aux prochaines décisions métier. Les opérations du produit restent à qualifier. |
| Q09 | PASS documentaire | `python3 -B docs/migration-native/check.py` code 0, 71 tickets, 104 arêtes et 1 116 liens locaux avec le journal. `python3 -B scripts/check-doc-links.py` code 0, aucun lien cassé et exception historique WORKFLOW-001 conservée. `sha256sum --quiet -c docs/migration-native/fixtures.sha256` code 0 sur les 34 références historiques. Ruff format et check code 0. Contrôles Git et périmètre inspectés avant et après commit. |
| Q10 | PASS sur le périmètre public | Inspection du diff, des chemins et des sources des PDF ajoutés. Toutes les fixtures sont reproductibles depuis les sources suivies. Les caches d’outillage et les négatifs temporaires restent ignorés, avec recettes et résultats essentiels versionnés. |

**Remise.** Proposition REVIEW pour le candidat synthétique avec Q01 ouvert. La QA indépendante peut rejouer les contrôles publics sur le SHA candidat. Le mainteneur doit disposer d’un contrôle privé recevable ou décider de la réserve de Q01 avant une validation complète. Les PDF balisés et Type 3 relèvent des preuves historiques référencées. Le banc conserve les décisions de conservation de catalogue après suppression, greffe et duplication à instruire et ne constitue aucune qualification d’OCR natif ou d’expurgation du produit.

```yaml
base_sha: bf538316f139a69d05db5c25b10f7c6e1bc7e6f9
candidate_sha: 30dbf59c4c33bf46f08b84ea57b4bffdc154994f
qa_tested_sha: null
user_tested_sha: null
phase: DEV
dev: PARTIAL
qa: NOT_RUN
user: NOT_RUN
integration: PENDING
integrated_sha: null
next_action: Contrôle indépendant du corpus synthétique et arbitrage mainteneur sur Q01.
```

### 30 décembre 2026 · FIX 1 · Référence de non-régression visuelle

**Identité et portée.** Exécutant `dev corpus`, modèle et effort effectifs non exposés. Branche `agent/20261230T144910878245Z`, base FIX `fed851853f5cd2939ed5a164817cd3420026c098` avec le constat QA initial, candidat corrigé `011a0f291123e786f5a6d95c58a3992382025e68`. Le delta de réalisation porte sur l’oracle, son test CLI, les attendus de déplacement et le README.

**Contrat corrigé Q06–Q07.** Toute copie explicite demande une référence visuelle ou le choix délibéré du mode profil. Le mode référence compare chaque page candidate aux pixels du PDF de référence distinct et rapporte `RÉFÉRENCE_IDENTIQUE` après succès. La comparaison de déplacement suit les occurrences déclarées. Une référence absente sans mode explicite produit le code 2 sans verdict. Le mode `--profile-only` annonce `PROFIL_SEUL` et garde le diagnostic structurel, les invariants de profil et les sondes prévues. [Commandes et portée](../../../experiments/migration-native/QA-CORPUS-001/README.md#vérifier-une-copie-future).

**Rejeu FIX.** Environnement Debian 12 amd64 et outils identiques à la phase DEV. Génération et `oracle.py suite --directory "$run/generated"` code 0, cinq SAIN, un NÉGATIF_DÉTECTÉ. `pytest -q -p no:cacheprovider --basetemp "$run/tests"` code 0, 21 PASS en 11,09 s. Le test CLI ajoute un carré visible hors des sondes, vérifie les codes 2 sans mode et 1 avec référence, le verdict limité du mode profil, le succès d’une copie fidèle et le rejet d’une auto-comparaison. Le test de déplacement vérifie aussi la correspondance avec le rapport original. Les copies synthétiques de la première QA ont été relues depuis leur répertoire sans réexécuter leur générateur. Leur carré rouge reproduit les codes 2, 0 et 1 respectivement en invocation implicite, profil seul et référence. Les copies avec annotation et rotation altérées retournent toujours le code 1 en mode profil. Les preuves FIX sont sous `data/output/QA-CORPUS-001/fix.Au8veg`, dont `suite.json` et `qa-witness-recheck.txt`. Ruff format/check, contrôleurs documentaires, 34 SHA historiques et diff avec code 0.

**Remise.** Nouvelle QA indépendante attendue pour Q06–Q07 sur le SHA corrigé. Q01 privé demeure NOT_RUN, recette USER NOT_RUN et intégration PENDING.

```yaml
base_sha: fed851853f5cd2939ed5a164817cd3420026c098
candidate_sha: 011a0f291123e786f5a6d95c58a3992382025e68
qa_tested_sha: null
user_tested_sha: null
phase: FIX
fix: IMPLEMENTED
qa: NOT_RUN
user: NOT_RUN
integration: PENDING
next_action: Requalifier Q06 et Q07 sur le candidat corrigé, puis arbitrer Q01.
```

## 17. Revue, visa et intégration

### 30 décembre 2026 · QA indépendante · premier candidat

**Identité et portée.** Contexte QA distinct du DEV ; Luna demandé mais indisponible parmi les modèles du lanceur, repli Terra Medium indiqué par le coordinateur ; identité et effort effectivement attestés par l'environnement de ce sous-agent : non exposés. Branche `agent/20261230T144910878245Z`, base de réservation `bf538316f139a69d05db5c25b10f7c6e1bc7e6f9`, réalisation testée `30dbf59c4c33bf46f08b84ea57b4bffdc154994f`, HEAD de départ et arbre effectivement testé `2a2c438a5fa11abf785e9d5c9bf5ffa8d6dadeb2`. Ce dernier ajoute uniquement le rapport DEV au candidat. Checkout propre au départ ; aucun fichier privé lu ou inspecté, aucun build produit. Diff de la réservation au HEAD examiné : six PDF synthétiques, générateur, attentes, manifeste, oracle, tests et journal. Provenance des polices et génération relues ; l'origine et l'intégrité des sources privées restent non vérifiées.

**Rejeu.** Commandes de la section « Rejouer depuis la racine » du README exécutées avec `run=data/output/QA-CORPUS-001/qa.zubCoo` et les variables du cache DEV indiquées dans ce README. Génération et suite : code 0, cinq SAIN et un NÉGATIF_DÉTECTÉ ; tests : 20 PASS en 7,91 s, dont deux régénérations et vérification des SHA publics ; manifeste historique : code 0 ; contrôleur documentaire : 71 tickets, 104 arêtes, 1 116 liens locaux, code 0 ; liens : 1 603 vérifiés, zéro cassé, exception historique documentée, code 0. `git diff --check bf53831..HEAD` : code 0. Debian 12 amd64, Python 3.12.16, Pillow 11.3.0, FreeType 2.13.3, zlib 1.2.13, pypdf 6.14.2, pytest 8.3.4, QPDF 11.3.0, Poppler 22.12.0. Cache local préexistant ; installation sur une machine propre et reprise hors ligne depuis un cache vide non testées. `pip show` indisponible dans ce venv ; versions Python obtenues par `importlib.metadata`.

**Injections supplémentaires.** Script et copies exclusivement synthétiques sous `data/output/QA-CORPUS-001/qa.zubCoo/independent.py` et son répertoire ; commande `"$qa/venv/bin/python" -B data/output/QA-CORPUS-001/qa.zubCoo/independent.py` avec l'environnement du README. Changement du rectangle d'une annotation C01 : code 1, divergence des annotations. Rotation supplémentaire de C03-P02 : code 1, divergence de géométrie. Ajout sur C02-P01 d'un carré rouge visible de 100 × 100 points : `check C02-SYN copie` retourne code 0 et SAIN ; avec `--visual-reference` vers la fixture d'origine, code 1 et pixels divergents. Le défaut visuel et son diagnostic sont reproductibles depuis le script ignoré ; les fixtures suivies ne sont pas modifiées. Les négatifs du DEV couvrent séparément les autres familles et ont été rejoués, mais ne constituent pas tous des injections écrites indépendamment par cette QA.

**Verdict.** PARTIAL, sans validation complète. Q01 reste NOT_RUN pour disponibilité, protection et intégrité des sources privées ; décision ou preuve du mainteneur nécessaire. Q02–Q05 et Q08 passent sur les profils synthétiques et l'environnement décrit, sous les limites DEV. Q06–Q07 sont PARTIAL : le contrôle visuel par référence détecte le défaut, mais le contrôle `check` sans référence accepte une perte ou modification visible hors des sondes ; `SAIN` n'établit donc pas la non-régression de contenu annoncée pour une copie future. Imposer ou expliciter contractuellement la référence et faire échouer le scénario de non-régression sans elle, puis requalifier le SHA corrigé. Q09 passe pour les contrôles effectivement rejoués ; Q10 passe pour le diff public examiné, sans conclusion sur le stockage privé. Les profils et tests ne qualifient aucune fonctionnalité du produit. Recette mainteneur et visa USER non exécutés ; intégration non autorisée.

```yaml
candidate_sha: 30dbf59c4c33bf46f08b84ea57b4bffdc154994f
qa_tested_sha: 2a2c438a5fa11abf785e9d5c9bf5ffa8d6dadeb2
phase: QA
qa: PARTIAL
user: NOT_RUN
integration: PENDING
next_action: Corriger ou clarifier le contrat de non-régression visuelle, requalifier le candidat et arbitrer Q01 avec preuve privée appropriée.
```

### 30 décembre 2026 · QA indépendante · requalification du correctif

**Périmètre et identité.** Même relecteur indépendant que la première QA, après correctif `011a0f291123e786f5a6d95c58a3992382025e68` et rapport FIX ; HEAD exact testé `4ce349b02c1dff049d35f6bb3de69e3c46ef6dff`, checkout propre au départ. Diff depuis `fed8518` examiné, notamment choix explicite de mode, comparaison des occurrences et commandes documentées. Aucune lecture privée, aucun build ni test produit.

**Rejeu et injections.** Dans l'environnement et avec les versions de la première QA, commandes de rejeu du README avec `run=data/output/QA-CORPUS-001/qa2.XfgUHA` : génération, suite, SHA historiques et contrôles documentaires code 0 ; 21 tests PASS en 11,13 s, dont déplacement et correspondance des huit occurrences ; contrôleur 71 tickets, 104 arêtes et 1 117 liens ; vérificateur de liens 1 604 liens, zéro cassé, exception historique documentée. Réexécution indépendante via CLI avec `check C02-SYN` : copie fidèle et `--visual-reference` vers la fixture, code 0 et `RÉFÉRENCE_IDENTIQUE` ; copie fidèle sans mode, code 2 sans verdict ; copie modifiée au carré rouge de la première QA avec référence, code 1 `pixels divergents` ; même copie avec `--profile-only`, code 0 explicitement marqué `PROFIL_SEUL`. La comparaison complète dépend d'une référence indépendante et d'une correspondance d'occurrences adaptées au scénario ; le mode profil seul ne prouve pas l'équivalence visuelle.

**Verdict.** Le défaut initial de Q06–Q07 est levé sur ce SHA pour le contrat de modes explicite ; les contrôles et négatifs publics rejoués passent. Aucun autre défaut constaté dans le périmètre examiné. Verdict global PARTIAL : Q01 demeure NOT_RUN pour disponibilité, protection et intégrité des sources privées ; Q10 porte uniquement sur le périmètre public. Les limitations de représentativité, d'environnement et d'absence de qualification produit précédemment indiquées demeurent. Visa USER et intégration distincts et non exécutés.

```yaml
candidate_sha: 011a0f291123e786f5a6d95c58a3992382025e68
qa_tested_sha: 4ce349b02c1dff049d35f6bb3de69e3c46ef6dff
phase: QA2
qa: PARTIAL
user: NOT_RUN
integration: PENDING
next_action: Arbitrage mainteneur sur Q01 et recette du corpus synthétique.
```

### Rectification du prévol des références privées

À la suite du signalement du mainteneur : les trois PDF étaient absents du
workspace hôte après QA-CORPUS-001. La mention antérieure de leur « présence »
était trop large ; elle ne permettait pas de conclure à leur présence sur
l'hôte ou à leur conservation après la session.

Dans le `/workspace` du contexte d'exécution de la session, `rg --files
--hidden --no-ignore` filtré sur les trois noms a retourné trois chemins.
`git check-ignore` a retourné ces chemins comme ignorés ; `git ls-files` sur
le répertoire privé n'a retourné aucun fichier suivi. `git check-ignore`
contrôle des règles Git et ne prouve pas à lui seul l'existence des fichiers.
Ces observations ne prouvent ni l'identité ou le contenu des fichiers, ni
leur origine, leur intégrité, une copie vers l'hôte ou leur présence après
la session. Aucune empreinte avant/après, inspection du contenu, vérification
du montage ou contrôle du workspace hôte n'a été effectué. La cause de
l'absence signalée n'est pas établie.

Q01 privé demeure **NOT_RUN** ; les résultats et SHA de qualification du
corpus synthétique restent inchangés. Cette rectification ne constitue ni une
nouvelle campagne QA, ni une recette USER, ni une intégration. Aucun PDF privé
n'a été modifié dans le cadre de cette rectification.
