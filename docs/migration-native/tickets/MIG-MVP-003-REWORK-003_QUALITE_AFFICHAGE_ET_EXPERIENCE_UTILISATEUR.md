# MIG-MVP-003-REWORK-003 — Qualité d’affichage et expérience utilisateur

**Statut initial : TODO**  
**Branche cible :** `migration/python-to-native` (travail sur la branche de session existante)  
**Prérequis :** MIG-MVP-003, REWORK-001 et REWORK-002 intégrés  
**Priorité :** haute, avant MIG-MVP-004

## Contexte

Le PDF Editor est désormais un éditeur desktop local React/Vite/TypeScript + Tauri, avec un PDF Core Rust/MuPDF et le viewer existant à inspecter. L’interface historique de `main` est la référence fonctionnelle et visuelle ; les outils non migrés restent visibles et explicitement désactivés. Le runtime distribué ne doit pas dépendre de Python ni de FastAPI.

Le REWORK-002 (HEAD annoncé `7330fec`) est validé par le mainteneur : les recettes manuelles T1–T6 ont toutes été cochées sous WSL et Windows ; la recette automatisée Windows est également annoncée PASS. Dans la recette R1–R6, le refus localisé, resté non coché, est couvert par T5 sur les deux plateformes. Ne pas inventer de nouvelles preuves historiques ; conserver les résultats précédents et documenter le visa du mainteneur.

Quatre améliorations restent demandées :

1. Après rotation de la page, le texte ajouté conserve son orientation initiale et n’est donc pas nécessairement lisible dans le sens de la page affichée. Il faut également pouvoir orienter le texte lui-même.
2. Le nom du fichier exporté ne peut être modifié que dans la boîte de dialogue système Enregistrer sous.
3. Le zoom par pincement du trackpad manque dans le viewer.
4. Le PDF affiché semble moins net que dans Firefox/Mozilla, notamment à investiguer selon le zoom et la densité de pixels.

## Objectifs

- A — Texte orientable, avec orientation initiale conforme à la vue courante et export fidèle.
- B — Nom du fichier modifiable avant ouverture de la boîte de dialogue d’enregistrement.
- C — Zoom naturel au trackpad et à la souris, sans perturber le défilement.
- D — Diagnostic reproductible et amélioration de la netteté du rendu PDF, sans régression de géométrie ni de performances.

Ce ticket ne constitue pas une nouvelle migration d’architecture. Ne pas remplacer le moteur de rendu sans justification démontrée et décision explicite du mainteneur.

## Inspection préalable obligatoire

```bash
git status --short
git branch --show-current
git log -8 --oneline
git diff --stat
```

Lire les tickets MIG-MVP-003 et ses deux reworks, leurs rapports, ainsi que les scripts de qualification Windows/Linux. Vérifier la présence effective des commits correctifs ; si le dépôt ne contient pas la base attendue, signaler le bloqueur au lieu de recommencer les travaux précédents.

Identifier les implémentations réelles dans `apps/web`, `apps/desktop`, le PDF Core et les expériences de migration :

- modèle FreeText/texte ajouté et géométrie PDF ; matrices viewport, rotation intrinsèque et rotation d’édition, CropBox, transformation vers MuPDF ;
- propriétés d’édition, undo/redo, dirty state, sérialisation des payloads et apparences PDF ;
- panneau d’export, proposition de nom, dialogue Tauri, contrôles d’écrasement et transaction ;
- logique de zoom et modes d’affichage, listeners wheel/pointer/gesture, scroll, rendu canvas et couches texte/annotation ;
- version réelle de PDF.js ou autre renderer, configuration DPR, gestion des tâches de rendu, limites mémoire, tests existants.

Comparer la version historique de l’interface et la gestion du canvas avec `main` par lecture Git uniquement. Si `main` est indisponible dans le clone agent, utiliser la référence vérifiée documentée dans REWORK-001 (notamment `v0.2.0` si elle est bien la référence qualifiée). Ne pas changer de branche ni créer de worktree.

# 1. Périmètre fonctionnel

## Lot A — Orientation du texte ajouté

### Workflow

```text
Ouvrir un PDF → tourner une page → ajouter du texte
→ le texte apparaît horizontal et dans le sens de lecture de la vue courante
→ sélectionner la zone → modifier son orientation dans l’inspecteur
→ exporter → rouvrir dans un lecteur indépendant
→ même orientation, même position et texte lisible
```

- L’orientation de l’objet texte est indépendante de la rotation de page.
- Minimum obligatoire : 0°, 90°, 180°, 270° dans la vue, avec commandes claires.
- Étudier la possibilité d’un angle libre (par ex. 30° ou 45°). Le proposer seulement si sa représentation et son apparence PDF sont fiables avec les API natives verrouillées. Sinon, limiter clairement aux quarts de tour, expliquer la contrainte technique et inscrire l’angle libre en dette ; ne jamais présenter un angle comme pris en charge s’il disparaît à l’export.
- Lors d’une insertion, initialiser l’orientation relativement à la page telle qu’affichée, y compris si celle-ci possède déjà un /Rotate natif. Une rotation ultérieure du document doit transformer l’objet avec la page, pas modifier arbitrairement son orientation dans le modèle.
- Préserver le point d’ancrage choisi (centre ou autre convention explicitement documentée), les dimensions utiles, la taille et la couleur de police, la sélection, la modification et le redimensionnement. Ne pas confondre la boîte englobante axis-aligned de la géométrie tournée avec les dimensions locales de la zone de texte.
- Conserver la validation de dépassement introduite par REWORK-002 dans le repère local du texte. Pas de rognage, de réduction silencieuse de la police, de faux texte pivoté via CSS seulement ni de confusion avec un commentaire /Text.
- Ne pas élargir les familles de polices, l’édition de texte existant, ou la réédition de toutes les annotations importées au-delà des capacités déjà qualifiées.

## Lot B — Nom de fichier modifiable à l’export

- Dans la surface d’export existante, proposer un champ éditable « Nom du fichier », prérempli avec le nom actuellement suggéré.
- L’utilisateur peut modifier le nom **avant** l’ouverture de la boîte de dialogue système. Le nom doit être transmis comme valeur proposée à Enregistrer sous. Le chemin effectivement choisi dans le dialogue système reste la source de vérité.
- Préserver la sélection de dossier et les contrôles d’export existants ; aucune écriture directe du champ vers un chemin libre.
- Accepter les noms usuels (espaces, accents, caractères Unicode valides) ; traiter l’extension PDF sans double suffixe. Refuser les noms vides et basenames invalides, séparateurs de chemins, noms réservés Windows et caractères interdits selon la politique portable retenue. Ne pas transformer silencieusement le nom voulu.
- Si l’utilisateur annule le dialogue, aucune écriture, aucun changement de dirty state ni perte du nom saisi durant le workflow. L’état d’un document ne doit pas contaminer celui des autres onglets.
- Préserver l’original, la vérification d’écrasement, le choix explicite de la destination et l’atomicité de l’export.

## Lot C — Zoom trackpad

- Permettre le pincement pour zoomer/dézoomer dans la zone de lecture du PDF. Prendre en charge Ctrl+molette (et équivalent plateforme si pertinent) à partir du mécanisme de zoom existant.
- Le point du document sous le centre du geste/pointeur reste au même endroit à l’écran, sous réserve des limites naturelles du scroll. Utiliser les coordonnées réelles du viewer et du document avant/après zoom.
- Le défilement vertical/horizontal à deux doigts ordinaire reste un défilement ; il ne doit pas zoomer.
- Ne pas zoomer toute l’interface Tauri/WebView ; ne pas déclencher deux fois le même geste via des listeners concurrents. Aucun hijack global du navigateur, ni des champs d’édition.
- Respecter les bornes de zoom, les modes fit/page et la politique existante du mode Présentation. Vérifier page unique, continu et multi-document.
- Coalescer les événements et les rendus intermédiaires ; le zoom final est précis et net. Éviter les sauts, le jitter, la dérive du point d’ancrage ou la mise en file d’une longue succession de rendus obsolètes.
- Examiner les événements réellement transmis par WebView2 et WebKitGTK/WSLg. Une simulation wheel ne prouve pas la réception d’un pincement physique. Si WSLg n’expose pas le geste, fournir les preuves de la limitation et maintenir Ctrl+molette ; ne pas prétendre avoir validé le trackpad.

## Lot D — Netteté du rendu

Il s’agit d’un problème **observé par le mainteneur**, dont la cause reste à établir. Firefox est une référence visuelle (il utilise lui aussi PDF.js pour son lecteur intégré), pas une preuve qu’un moteur doit être remplacé.

### D1 — Reproduction et mesures avant changement

- Choisir un petit corpus : PDF vectoriel (petits glyphes, traits fins), PDF scanné, PDF complexe avec champs et annotations, portrait/paysage. Utiliser les fixtures et documents autorisés déjà présents.
- Comparer la même page, la même zone, la même taille physique d’affichage et le même facteur d’échelle système, dans PDF Editor et Firefox (si disponible sur la plateforme). Ne pas confondre zoom affiché nominalement et échelle réelle en pixels CSS.
- Capturer l’état initial sans rééchantillonnage des captures : zoom 50/100/150/200 % et DPR 1/1,25/1,5/2 selon disponibilité. Distinguer DPR simulé et facteur système mesuré sur WebView natif.
- Relever la version du renderer, le viewport CSS, la taille CSS et le backing store réel du canvas, le DPR, le transform appliqué au rendu, les plafonds de dimensions et la présence éventuelle d’un redimensionnement CSS d’un ancien bitmap.
- Examiner spécialement le rendu après zoom/resize, le changement de moniteur, l’alignement des couches texte/annotation et le mode Présentation.
- Si Firefox ne peut pas être exécuté, documenter l’absence et utiliser aussi une référence raster indépendante à résolution équivalente. Ne pas déclarer une comparaison Firefox effectuée.

### D2 — Correction ciblée

- En régime normal (hors plafond mémoire documenté), produire une résolution effective adaptée au viewport et au DPR : dimensions du backing store cohérentes avec la taille CSS × DPR, à l’arrondi de pixel près, et transformation de rendu cohérente. Ne pas appliquer deux fois le DPR, ni déformer la géométrie.
- Rerendre à la résolution finale après zoom, resize et changement effectif de DPR, plutôt que conserver indéfiniment une mise à l’échelle CSS d’un bitmap basse résolution.
- Un aperçu transitoire est acceptable pendant le geste si le rendu final net remplace celui-ci. Annuler/ignorer proprement les rendus obsolètes et conserver les limites mémoire du projet.
- Ne pas ajouter de filtre d’accentuation artificiel ; un PDF scanné ne peut pas récupérer des détails absents de sa source.
- Maintenir la sélection de texte, les liens, l’annotation et les overlays au même emplacement indépendamment de la densité de pixels.
- Si la netteté est déjà conforme sur certains appareils, expliquer les résultats et ne pas modifier inutilement le renderer.

### D3 — Preuves attendues

Fournir avant/après, captures PNG à taille native (pas seulement des captures redimensionnées), mesures de tailles CSS/backing store/DPR, comparaison de détails vectoriels avec la référence et latences de stabilisation après zoom. Utiliser une mesure répétable de netteté/contraste de traits ou de résolution effective adaptée au corpus ; justifier ses limites. Une différence d’antialiasing entre navigateurs n’exige pas l’identité pixel à pixel. Montrer que le résultat est net après stabilisation et que le défaut reproduit a disparu ou est expliqué par un facteur externe démontré.

Mesurer les temps de rendu et la consommation mémoire sur un scénario identique avant/après, notamment PDF volumineux et plusieurs onglets. Documenter les budgets/plafonds existants, les éventuelles dégradations et leurs raisons ; pas de canvases géants ou de cache non borné pour obtenir une meilleure capture. Si un défaut de netteté connu persiste sans explication, le lot reste PARTIAL.

# 2. UX et accessibilité

Conserver l’interface de référence de main, les thèmes clair/sombre et la compacité du workspace. Ajouter l’orientation dans les propriétés du texte, le nom dans la surface d’export déjà existante. Pas de nouvelle barre d’outils ni de panneau permanent inutile.

L’orientation affiche sa valeur et son unité ; commandes et champ du nom accessibles au clavier, focus visible, labels et erreurs explicites. Le zoom respecte les interactions des champs et les raccourcis existants. Préserver les outils non migrés désactivés.

# 3. Modèle et coordonnées

- Une propriété canonique d’orientation du texte, si nécessaire, avec valeur de compatibilité pour les anciens objets/payloads. Vérifier la sémantique actuelle avant de choisir cette valeur : ne pas réorienter rétroactivement les objets existants.
- Normaliser et valider les valeurs, distinguer angle de page et angle d’objet. Formaliser la composition/inversion des transformations PDF↔viewport et PDF↔MuPDF ; prendre en compte origine, unités PDF, CropBox/MediaBox décalées, rotation native et rotation planifiée. Ne pas ajouter une seconde conversion parallèle à celle déjà qualifiée.
- Coordonnées PDF comme source de vérité ; DPR uniquement pour la rasterisation. Préserver les oracles exacts de REWORK-002, notamment le rectangle du commentaire QA.
- Nom proposé : état UI par document ou par session d’export selon architecture existante, jamais mutation implicite de l’original.
- Zoom ancré et état du renderer isolés par document ; traiter désabonnement des listeners et cancellation des tâches.

# 4. Historique / dirty state

- Modification d’orientation : une entrée d’historique logique ; undo et redo restaurent exactement orientation/ancrage et rendu ; document dirty.
- Création et manipulation de texte continuent d’utiliser les transactions existantes.
- Défilement, zoom, rerender, changement de proposition de nom, ouverture/annulation du dialogue et consultation des propriétés ne rendent pas le PDF dirty et n’ajoutent pas d’entrée d’édition.
- Les changements persistants d’état du PDF et l’export suivent la politique déjà qualifiée. Préserver historique, état et autres actions compatibles si une opération est refusée.

# 5. PDF Core, export et compatibilité

- Inspecter les APIs réellement disponibles de MuPDF-rs/MuPDF C verrouillées. Réutiliser les mécanismes FreeText + apparence déjà implémentés. Le texte doit être réellement orienté dans le PDF et vérifiable après réouverture ; pas d’overlay écran en guise d’export ni de rasterisation intégrale des pages.
- Si un angle n’est pas représentable de manière interopérable, le refuser localement avec message clair. Les quatre orientations cardinales sont requises.
- Maintenir les annotations, liens, signets, formulaires, flags /Ff, valeurs et apparences qualifiés, ainsi que les permissions et limites de sécurité. Original inchangé (SHA-256).
- Valider les payloads anciens, les nouveaux angles et les entrées invalides côté Rust/IPC. Les tests Python peuvent servir d’oracles hors runtime ; aucune réintroduction de Python/FastAPI en production.
- Ne pas modifier le vendor MuPDF ni les versions de dépendances pour faciliter un test sans nécessité démontrée et justification documentée.

# 6. Tests automatisés

Écrire des tests ciblés qui reproduisent les comportements avant correction puis les vérifient. S’appuyer sur les tests existants, sans affaiblir leurs assertions.

| Domaine | Cas minimaux |
|---|---|
| A frontend | Insertion sur page à 0/90/180/270°, rotation d’objet, sélection/redimensionnement, dépassement en coordonnées locales, undo/redo, payload ancien |
| A Rust et oracles | Export des quatre orientations, /Rotate initial et rotation d’édition, CropBox décalée, contrôle position/angle/apparence dans un lecteur/rasteriseur indépendant ; cas invalide et refus localisé |
| B frontend et IPC | Nom initial/modifié, accents, extension, nom vide/invalide, transmission au dialogue, destination choisie, annulation et refus d’écrasement selon politique existante, isolation inter-onglets |
| C frontend/E2E | Ctrl+wheel, flux événements simulé, ancrage et bornes, défilement ordinaire, champs et modes, multi-document, annulation des rendus obsolètes |
| D rendu | Dimensions backing store/CSS et transform aux DPR 1/1,25/1,5/2 ; zoom final net, resize, changement de DPR, superposition des couches et limites mémoire |
| Non-régression | Recettes MIG-MVP-002/003 pertinentes, contrôles stricts REWORK-002, radio verrouillé après réouverture, intégrité structurelle et SHA-256 |

Les attentes géométriques doivent être établies indépendamment de la logique testée. Toute tolérance nouvelle doit être justifiée par la quantification ou le moteur ; pas de correction de l’oracle pour masquer une dérive.

Ajouter/adapter les scénarios Playwright représentatifs, en distinguant IPC simulée et vrai desktop. Exécuter le parcours natif Tauri existant et l’étendre si nécessaire ; vérification de dialogue natif pour B. Une réussite navigateur ne remplace ni WebView2 ni WebKitGTK réel.

Exécuter les suites Rust, Vitest, les contrats/pytest concernés, Clippy, lint, typecheck, builds et E2E disponibles. Contrôler les PDF exportés par QPDF, pypdf et Poppler (ou les oracles indépendants réellement présents dans le projet), y compris le rendu visuel de l’angle, pas seulement la syntaxe. Les tests doivent être relancés après la dernière modification pertinente.

# 7. Recette mainteneur — à reproduire sous Windows et WSL

Préparer des fixtures identifiées et des chemins/commandes exacts. La recette est à effectuer deux fois, les résultats séparés par plateforme. Insérer les commandes réellement disponibles dans le rapport (build contrôlé, script de validation et lancement de l’exécutable normal sans recompilation via `native:start` s’il est toujours présent).

## U1 — Orientation

- [ ] Ouvrir un PDF normal et ajouter un texte horizontal.
- [ ] Tourner la page de 90° puis ajouter un nouveau texte : il est horizontal dans la vue.
- [ ] Répéter à 180° et 270°, et avec un PDF dont la rotation initiale est déjà non nulle.
- [ ] Changer l’orientation du texte à 90/180/270/0°, indépendamment de la page.
- [ ] Déplacer/redimensionner le texte tourné ; contrôler dépassement, undo/redo et position.
- [ ] Exporter, rouvrir dans PDF Editor et dans un lecteur indépendant ; vérifier visuellement position, angle, texte et autres annotations.
- [ ] Si angle libre effectivement pris en charge, tester également 30° et 45°.

## U2 — Export

- [ ] Modifier le nom directement dans la surface d’export.
- [ ] Le nouveau nom apparaît comme suggestion dans Enregistrer sous.
- [ ] Enregistrer sous une autre destination ou un autre nom dans le dialogue ; le chemin choisi est respecté.
- [ ] Tester nom avec accents/espaces, extension .pdf, nom invalide et annulation.
- [ ] Vérifier absence de modification de l’original et isolation entre deux documents.

## U3 — Zoom

- [ ] Pincer avec un vrai trackpad dans les deux sens lorsque le geste est transmis ; vérifier sa fluidité et l’ancrage visuel.
- [ ] Utiliser Ctrl+molette ; vérifier les bornes de zoom.
- [ ] Défiler à deux doigts normalement : pas de zoom.
- [ ] Tester modes Continu et Page unique, changement d’onglet, zoom pendant une sélection ou une édition sans altérer les objets.
- [ ] Consigner le comportement en Présentation et les limitations spécifiques à WSLg éventuelles.

## U4 — Qualité du rendu

- [ ] Examiner le même PDF vectoriel dans Firefox et PDF Editor à taille effective comparable (ou documenter le comparateur disponible).
- [ ] Comparer petits textes et traits fins après stabilisation à 100/150/200 %, zoom rapide puis arrêt.
- [ ] Vérifier à une échelle système > 100 % si disponible, et après resize/changement de moniteur si possible.
- [ ] Vérifier PDF scanné, sélection texte, commentaires, miniatures, formulaires et présentation.
- [ ] Ouvrir simultanément plusieurs PDF dont un volumineux ; vérifier fluidité, absence de crash et consommation raisonnable.

## U5 — Non-régression

- [ ] Interface de main conservée, ouverture, navigation et multi-document.
- [ ] Géométrie du commentaire, texte ajouté distinct, bounding box, formulaire radio verrouillé dans le PDF final.
- [ ] Refus limité à l’opération incompatible, undo/redo, export et intégrité des sources.
- [ ] Fermeture d’un document dirty et relance.

# 8. Hors périmètre et ordre de travail

Hors périmètre : migration complète du renderer, suppression de PDF.js, changement général de design, nouvelles familles d’édition, OCR, conversion, signature, biffage avancé, qualification de redistribution MIG-001 et traitement de dette indépendante. Ne pas lever les limitations existantes sans tests, ni réintroduire de backend Python.

Ordre recommandé :

1. Audit et reproduction des quatre constats ; mesures D1 avant changement.
2. A : transformations, modèle, UX puis export natif et oracles.
3. B : nom et dialogue, tests de sécurité et annulation.
4. C : événements, ancrage et interaction avec le renderer.
5. D : correction guidée par les mesures, stabilisation et non-régression de C.
6. Builds, suites automatisées, Tauri réel, contrôle indépendant du PDF, mesures après.
7. Documentation, préparation de la double recette mainteneur et commits propres.

# 9. Documentation, dette et Git

Inscrire ce ticket sous `docs/migration-native/tickets/` et ajouter à la fin le rapport d’exécution daté, sans réécrire les exigences initiales. Mettre à jour uniquement les documents réellement affectés et les instructions de lancement/validation. Documenter les preuves, chemins, fixtures, commandes, restrictions (angles libres, événements trackpad, résolution plafonnée), et les suites non exécutées.

Conserver la branche de session existante depuis `migration/python-to-native` ; aucun switch de branche, nouveau worktree, modification de main ou push. Ne pas modifier de travaux non liés ni amender les commits précédents. Ne pas versionner caches, builds lourds ou preuves volumineuses non nécessaires. Proposer des commits locaux distincts par lot cohérent, puis documentation.

```bash
git diff --check
git status --short
git diff --stat
# Après les commits :
git status --short
git log -6 --oneline
git show --stat --oneline HEAD
```

Adapter les commandes de test aux scripts réellement présents ; ne jamais inventer un script existant. Réutiliser les répertoires de cache compatibles et les recettes natives qualifiées ; éviter des recompilations redondantes et surveiller l’espace disque, compte tenu des difficultés précédentes sous Windows.

# Critères d’acceptation

- [ ] A : texte inséré dans le sens de lecture de la page affichée ; angles cardinaux configurables et réellement exportés, géométrie vérifiée ; undo/redo et dirty corrects.
- [ ] B : nom modifiable avant dialogue, repris comme suggestion système, destination finale confirmée et export transactionnel préservé.
- [ ] C : zoom ancré, défilement inchangé, pincement physique qualifié sur plateformes où transmis, limitations démontrées et explicites sinon.
- [ ] D : diagnostic avant/après mesurable ; rendu final à résolution effective adaptée, netteté contrôlée avec référence indépendante, aucune régression significative inexpliquée de géométrie, stabilité ou mémoire.
- [ ] Interface historique et comportement des PDF complexes déjà qualifiés conservés.
- [ ] Suites automatisées réellement exécutées, oracles précédents préservés, builds/lint/typecheck verts, PDF exportés valides et sources inchangées.
- [ ] Recette Windows MSVC/WebView2 et WSL/Linux WebKitGTK documentée avec preuves, recette manuelle U1–U5 du mainteneur effectuée.
- [ ] Documentation et dette restantes explicites, commits locaux propres, aucun push.

**Statut :** PASS seulement si les exigences obligatoires et les deux qualifications sont remplies. PARTIAL si une plateforme, une preuve obligatoire, ou une recette mainteneur reste non exécutée ou un défaut persiste. FAIL/BLOCKED pour un échec ou bloqueur majeur selon les conventions du projet. Les limitations démontrées et acceptées par le mainteneur doivent rester explicites ; ne pas assimiler simulation et matériel réel.

# Rapport final attendu (à ajouter au ticket)

- Base Git inspectée, branche, référence historique, état initial et visa REWORK-002.
- Tableau A/B/C/D : comportement, cause, correction, PASS/FAIL/PARTIAL/NOT_RUN, preuves.
- Modèle d’orientation, conventions de coordonnées, angles pris en charge et restrictions.
- Comportement export et tests du dialogue ; événements de zoom réellement reçus par plateforme.
- Tableau de mesures de netteté avant/après (document/page, OS, zoom réel, DPR, CSS, backing store, latence, mémoire, référence) et captures à consulter.
- Tests exécutés avec commandes, résultats exacts, dates et environnements ; aucun PASS fictif pour Windows ni WSL.
- Mode opératoire pour une nouvelle compilation / qualification et pour relancer le dernier exécutable sans rebuild ; recette manuelle U1–U5 en deux exemplaires.
- Restrictions restantes, dette, fichiers documentés ; recommandation motivée de passage ou non à MIG-MVP-004.
- Commits locaux, HEAD final, état du worktree ; push : non effectué.

## Exécution du 26 décembre 2026

**Statut proposé · PARTIAL.** Réalisation locale sur la branche `agent/20261226T212953589860Z`. La recette U1–U5 du mainteneur et les qualifications matérielles Windows et WSLg restent ouvertes. Le passage à MIG-MVP-004 est à différer jusqu’à ce visa, en particulier sur la livraison du geste et la netteté sur les écrans concernés.

### Base Git et visa REWORK-002

L’arbre initial était propre, au commit `aec2a9d09e8a2bbbe62f0644ee34080da660e2fb`, également tête locale de `migration/python-to-native`. Les corrections de géométrie, de texte, de verrouillage et de QA `9420169`, `ffda733`, `eaa22b6`, `08f6491` et leur rapport `f12e611` sont présentes dans son ascendance. Le SHA `7330fec` mentionné dans le visa est absent du clone. Le mainteneur confirme sa recette T1–T6 sur Windows et WSL ainsi que la recette automatisée Windows de REWORK-002. Le refus localisé de R1–R6 est couvert par T5 selon ce visa. Les journaux historiques restent consultables dans le [rapport REWORK-002](MIG-MVP-003-REWORK-002_STABILISATION_GEOMETRIE_TEXTE_FORMULAIRES.md#exécution-du-24-décembre-2026).

Le clone ne contient pas `main`. La comparaison Git en lecture seule utilise le tag vérifié `v0.2.0` à `6f7ad881c9c6084d225e5a1d19b5435e306035b5`. Le workspace React conserve ses panneaux, outils désactivés et modes historiques. Le canvas historique utilisait déjà PDF.js, un bitmap intermédiaire et l’échelle de sortie. Le lock installé fixe PDF.js à **6.2.108** et le PDF Core reste MuPDF-rs **0.8.0** avec MuPDF C **1.27.2**. Le profil desktop de cette branche charge ses assets embarqués et communique par IPC Tauri.

| Lot | Cause et changement | Conclusion |
|---|---|---|
| A · Texte | Le texte suivait systématiquement l’axe PDF +X. L’insertion adopte l’axe horizontal affiché et l’inspecteur pilote une rotation indépendante. L’apparence FreeText contient la transformation effective. | PASS automatisé et contrôle Poppler/QPDF. U1 à qualifier sur les deux postes. |
| B · Nom | Le shell proposait toujours `copie.pdf`. Le dialogue historique Enregistrer sous et la barre d’organisation permettent de le modifier avant le sélecteur système. | PASS Playwright et Tauri Linux pour la suggestion et l’annulation instrumentées. Sélecteur système réel U2 à qualifier. |
| C · Zoom | Les événements modifiés déclenchaient un pas fixe sans ancrage. La position du document sous le pointeur est conservée lorsque le scroll le permet. | PARTIAL. PASS pour Ctrl+molette, flux simulé, bornes, ancrage et isolation en Chromium. Pincement physique NOT_RUN. |
| D · Rendu | Le DPR observé manquait aux dépendances de rendu et le zoom réduit suréchantillonnait même à DPR 1. Le canvas final suit la densité effective et remplace l’aperçu transitoire après stabilisation. | PASS sur les mesures synthétiques avec Poppler. PARTIAL pour le rendu et la mémoire sur les deux plateformes mainteneur. |

### Coordonnées et comportement

- L’orientation canonique est un angle antihoraire de **0°, 90°, 180° ou 270° dans le repère PDF non tourné**. Un objet ancien sans propriété conserve 0° dans ce repère. La valeur de l’inspecteur vaut `rotation totale de la page − orientation PDF` modulo 360°. La rotation totale comprend le `/Rotate` initial et le delta du plan. Une rotation ultérieure de la page conserve l’angle canonique et transforme le bloc avec la page.
- PDF.js inverse le geste depuis le viewport CSS réel. Le rectangle enregistré est l’emprise alignée sur les axes PDF, avec la CropBox et l’origine de la page. Pour un quart de tour impair, largeur et hauteur locales correspondent respectivement à la hauteur et à la largeur de l’emprise. Un changement d’orientation conserve le centre, les dimensions locales, la police et la couleur. Une orientation dont l’emprise sortirait de la page est refusée dans l’inspecteur. Le redimensionnement utilise les poignées locales et conserve la taille de police dans le profil natif. L’état d’édition enregistre l’angle et le rectangle en une transaction.
- Le Core écrit directement dans le repère PDF la `/Rect`, la `/BBox` et la matrice orthogonale du flux `/AP`. La construction d’objets PDF existante ne passe pas par un second adaptateur de coordonnées MuPDF. Courier, validation locale du dépassement et distinction `/FreeText` / `/Text` sont préservés. Les quatre témoins Poppler ont un `/Rotate` final de 90°, avec des rotations intrinsèques et des deltas différents, une CropBox `[-12,-5,184,149]` et `/UserUnit 2`. Le Core conserve l’orientation même après réouverture dans un lecteur indépendant.
- L’angle libre reste en dette. Un flux PDF peut contenir une matrice oblique, comme le filigrane existant. Le contrat FreeText qualifié exige en plus un rectangle de sélection et une zone locale dont les dimensions restent indépendantes, une détection de dépassement, un redimensionnement et une apparence interopérable sur des pages déjà tournées. Seuls les quarts de tour disposent de ces garanties ici.
- Le champ de nom accepte les basenames Unicode portables et les espaces internes. Les suffixes PDF adjacents sont ramenés à un seul, avec la casse du premier suffixe. Les chemins, noms DOS réservés, contrôles et ponctuations interdites sont rejetés, avec une limite de 255 octets UTF‑8. Le nom proposé est vérifié par Rust. Le chemin explicitement retourné par le sélecteur détermine la publication. Le protocole de prévisualisation, confirmation, publication exclusive et contrôle après écriture reste en place. Le pilote Linux transmet deux fois `Épreuve QA.PDF`, annule la première tentative, puis choisit `copy.pdf` comme destination et relit cette copie.
- Un seul écouteur `wheel` dans le lecteur traite Ctrl ou Cmd et laisse le défilement habituel suivre son chemin. Les champs sont exclus. Les deltas sont regroupés par frame, avec bornes de 25 à 400 %. L’ancrage utilise la position réelle de la surface PDF avant et après le changement de layout. Le zoom manuel quitte l’ajustement automatique du document. La Présentation conserve son ajustement initial et restaure le zoom précédent en sortant. Le zoom manuel durant la présentation est transitoire.
- Chromium offre un événement `wheel` annulable pour le pincement de pavé tactile et WebView2 distingue la magnification de la page du zoom de layout. Le test Chromium a relevé un événement modifié annulable, suivi d’un zoom local sans variation de `visualViewport.scale`. Debian/Xvfb ne fournit ni trackpad ni WSLg. La session ne conclut donc rien sur les événements effectivement livrés par le matériel Windows ou WSLg. [Code Chromium](https://chromium.googlesource.com/chromium/src/+/HEAD/content/browser/renderer_host/input/) · [Propriété WebView2](https://learn.microsoft.com/ja-jp/microsoft-edge/webview2/reference/winrt/microsoft_web_webview2_core/corewebview2settings?view=webview2-winrt-1.0.992.28#ispinchzoomenabled) · [API de magnification WebKitGTK](https://bugs.webkit.org/show_bug.cgi?id=317322).

### Rendu · protocole et mesures

La reproduction initiale a précédé toute modification de PDF.js ou des règles de rasterisation. Les quatre premiers témoins sont versionnés. Le cinquième sert à la mesure multi-onglets.

| Témoin | Pages et contrôles |
|---|---|
| `apps/web/e2e/fixtures/pdf-render-sharpness.pdf` | Page 1, 600 × 800 pt, petits glyphes et traits fins. Tous les couples 50/100/150/200 % et DPR 1/1,25/1,5/2. |
| `apps/web/e2e/fixtures/conversion-scan.pdf` | Page 1, scan, 100/200 % aux quatre DPR. |
| `experiments/migration-native/MIG-MVP-002/fixtures/complex.pdf` | Page 1, document complexe de quatre pages, 100/200 %, widgets et annotations conservés dans le fichier. |
| `apps/web/e2e/fixtures/pdf-landscape-portrait.pdf` | Page 1 portrait et page 2 paysage, ajustement, redimensionnement et Présentation. |
| `apps/web/e2e/fixtures/pdf-multipage-250.pdf` | Page 1 d’un document de 250 pages, quatre autres onglets ouverts, 100/200 % aux quatre DPR. |

Le banc Chromium utilise de vrais PDF et le workspace en profil natif avec IPC simulée. DPR simulés sur Debian 12 x86-64, Chromium **151.0.7922.34**. Le test de transition modifie uniquement le DPR à CSS constant via CDP. Pour chaque niveau, la mesure relève le rectangle CSS du canvas et des couches, les dimensions du bitmap et les coefficients de `page.render()`. Le plafond par bitmap reste de **8 192 px par axe et 16 777 216 px**. Le stockage RGBA d’un bitmap peut donc atteindre 64 Mio, avec un second bitmap temporaire pendant le rendu d’une page. Le lecteur garde sa fenêtre de rendu bornée, efface les bitmaps détachés et annule les tâches devenues obsolètes. Les zooms successifs attendent une pause de 75 ms avant d’allouer le nouveau bitmap. Le changement de densité ne recrée pas la couche texte. Un observateur de densité partagé dispose d’une vérification de secours toutes les 250 ms pour les hôtes qui ne notifient pas le changement.

Firefox Playwright 153 s’arrête à l’ouverture de la page dans cette session. Poppler **22.12.0** est le comparateur indépendant. Ses témoins sont rasterisés à `72 × zoom réel × DPR` ppp, puis recadrés sur la même grille, sans redimensionnement. Le rapport `contrast.json` mesure la somme des gradients entre pixels voisins normalisée par l’encre sur les petits glyphes, ainsi que l’assombrissement maximal moyen des lignes sur le premier trait fin. Ces indicateurs dépendent de l’antialiasing et de la phase de la grille sur un trait sous-pixel. Ils complètent les dimensions et les captures, avec des seuils géométriques indépendants pour les annotations. La netteté d’un scan reste limitée par l’image source.

Extrait des 61 relevés de chaque passe, avant → après. La latence part du dernier clic du lot ou du changement de densité détecté et inclut l’attente du canvas final. RSS est la somme `VmRSS` des processus Chromium énumérés par CDP, avec les pages mémoire partagées éventuellement comptées plusieurs fois. RGBA compte les bitmaps des canvas montés au moment du relevé. Ces valeurs ne représentent ni un pic de mémoire ni une mesure du Core natif.

| Témoin, page | Zoom réel | DPR | CSS px | Bitmap px avant → après | Stabilisation ms | RGBA Mio | RSS Mio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vectoriel p1 | 50 % | 1 | 300 × 400 | 600 × 800 → 300 × 400 | 51 → 115 | 1,9 → 0,6 | 475 → 464 |
| Vectoriel p1 | 100 % | 1 | 600 × 800 | 600 × 800 → 600 × 800 | 30 → 116 | 1,9 → 1,9 | 484 → 473 |
| Vectoriel p1 | 150 % | 1 | 900 × 1200 | 900 × 1200 → 900 × 1200 | 56 → 122 | 4,2 → 4,2 | 493 → 485 |
| Vectoriel p1 | 200 % | 1 | 1200 × 1600 | 1200 × 1600 → 1200 × 1600 | 51 → 105 | 7,4 → 7,4 | 508 → 496 |
| Vectoriel p1, changement DPR | 200 % | 2 | 1200 × 1600 | 1200 × 1600 → 2400 × 3200 | > 1 250 → 194 | 7,4 → 29,7 | 518 → 582 |
| 250 pages p1, 5 onglets | 200 % | 1 | 680 × 960 | 680 × 960 → 680 × 960 | 83 → 100 | 7,7 → 7,7 | 739 → 717 |
| Vectoriel p1 | 50 % | 1,25 | 300 × 400 | 600 × 800 → 375 × 500 | 35 → 107 | 2,0 → 0,9 | 484 → 479 |
| Vectoriel p1 | 100 % | 1,25 | 600 × 800 | 750 × 1000 → 750 × 1000 | 35 → 103 | 3,0 → 3,0 | 495 → 489 |
| Vectoriel p1 | 150 % | 1,25 | 900 × 1200 | 1125 × 1500 → 1125 × 1500 | 61 → 115 | 6,6 → 6,6 | 513 → 505 |
| Vectoriel p1 | 200 % | 1,25 | 1200 × 1600 | 1500 × 2000 → 1500 × 2000 | 96 → 165 | 11,6 → 11,6 | 534 → 520 |
| 250 pages p1, 5 onglets | 200 % | 1,25 | 680 × 960 | 850 × 1200 → 850 × 1200 | 103 → 115 | 12,1 → 12,1 | 726 → 726 |
| Vectoriel p1 | 50 % | 1,5 | 300 × 400 | 600 × 800 → 450 × 600 | 51 → 96 | 2,1 → 1,3 | 477 → 470 |
| Vectoriel p1 | 100 % | 1,5 | 600 × 800 | 900 × 1200 → 900 × 1200 | 37 → 108 | 4,4 → 4,4 | 493 → 482 |
| Vectoriel p1 | 150 % | 1,5 | 900 × 1200 | 1350 × 1800 → 1350 × 1800 | 48 → 117 | 9,5 → 9,5 | 523 → 508 |
| Vectoriel p1 | 200 % | 1,5 | 1200 × 1600 | 1800 × 2400 → 1800 × 2400 | 65 → 179 | 16,7 → 16,7 | 559 → 537 |
| 250 pages p1, 5 onglets | 200 % | 1,5 | 680 × 960 | 1020 × 1440 → 1020 × 1440 | 113 → 111 | 17,4 → 17,4 | 775 → 723 |
| Vectoriel p1 | 50 % | 2 | 300 × 400 | 600 × 800 → 600 × 800 | 28 → 106 | 2,3 → 2,3 | 487 → 477 |
| Vectoriel p1 | 100 % | 2 | 600 × 800 | 1200 × 1600 → 1200 × 1600 | 32 → 101 | 7,7 → 7,7 | 519 → 492 |
| Vectoriel p1 | 150 % | 2 | 900 × 1200 | 1800 × 2400 → 1800 × 2400 | 50 → 132 | 16,9 → 16,9 | 566 → 536 |
| Vectoriel p1 | 200 % | 2 | 1200 × 1600 | 2400 × 3200 → 2400 × 3200 | 64 → 159 | 29,7 → 29,7 | 627 → 587 |
| Paysage p2, resize | 82 % | 2 | 590,39 × 295,19 | 1180 × 590 → 1180 × 590 | — | 3,5 → 3,5 | 1024 → 632 |
| Paysage p2, Présentation | 164 % | 2 | 1180,8 × 590,39 | 2361 × 1180 → 2361 × 1180 | — | 10,6 → 10,6 | 1055 → 648 |
| 250 pages p1, 5 onglets | 200 % | 2 | 680 × 960 | 1360 × 1920 → 1360 × 1920 | 109 → 160 | 30,9 → 30,9 | 899 → 778 |

À DPR fixe, les zones déjà rasterisées à la bonne taille restent stables. À 50 % et DPR 1, supprimer la réduction du bitmap fait passer le pic de contraste du premier trait de **52 à 103** sur 255. Poppler donne 204 sur ce trait. Après le changement simulé de DPR à 200 %, l'indice de contours des petits glyphes passe de **0,644 à 0,809**. Celui de Poppler est de 0,791. La capture finale obtient les mêmes mesures que le lancement direct à DPR 2 et les glyphes de 6 pt retrouvent des bords nets. Le contraste maximal du trait reste à 103 dans Chromium à cette échelle, avec une répartition différente sur les lignes de pixels. La bordure du canvas, le texte sélectionnable et l’overlay d’édition partagent le même viewport CSS. Au DPR 2, le mode Présentation obtient son bitmap 2 361 × 1 180 px après l’ajustement final.

La latence médiane des zooms du témoin vectoriel est de **50,5 → 115 ms** sur une passe par phase. L’aperçu reste visible pendant la temporisation de 75 ms qui évite de lancer tous les rendus intermédiaires. Le PDF de 250 pages à 200 % et DPR 2 conserve **30,9 Mio** de bitmaps visibles dans le workspace multi-onglets. Le surcoût après changement de densité de 7,4 à 29,7 Mio sur la page vectorielle correspond aux quatre fois plus de pixels requis pour le DPR 2. Le RSS observé du cas à cinq onglets ne dépasse pas le relevé initial aux mêmes paramètres. Le RSS dépend aussi du recyclage des processus Chromium et du moment de la mesure. La mémoire des vrais WebView2 et WebKitGTK sous charge reste à mesurer en U4.

Les PNG versionnés sont les mêmes recadrages des glyphes de 6 et 8 pt à **700 × 155 pixels physiques**, sans rééchantillonnage. [Avant](../../../experiments/migration-native/MIG-MVP-003-REWORK-003/dpr-avant.png) · [Après](../../../experiments/migration-native/MIG-MVP-003-REWORK-003/dpr-apres.png) · [Poppler](../../../experiments/migration-native/MIG-MVP-003-REWORK-003/dpr-poppler.png).

Les 53 captures d’origine par passe, dont `vector-live-dpr-200-2.png` à 1 240 × 1 520 px, les références raster, les relevés CSS/bitmap/transformation et `contrast.json` sont sous `/workspace/.cache/rework-003/{before-final,after-final}`. Le banc recalcule les 17 comparaisons Poppler de chaque passe.

### Exécutions et contrôles

Environnement du 26 décembre · Debian 12 x86-64, Node 22.22.0, Rust/Cargo 1.101.0, Python 3.12.16, WebKitGTK 2.50.6, pypdf 6.14.2, QPDF 11.3.0 et Poppler 22.12.0. Dépendances d’outillage installées localement sous `.cache/rework-003`. Les profils Tauri ont été vérifiés avec Xvfb, PRoot, un bus de session, rendu logiciel et le bac WebKit désactivé pour ce banc isolé de documents synthétiques. Le profil de production reste celui du dépôt.

| Contrôle | Résultat et preuve |
|---|---|
| Web · `npm --prefix apps/web run lint`, `run typecheck:e2e`, `run build`, `run test:run -- --maxWorkers=3` | PASS, compilation historique et **498/498** Vitest dans 88 fichiers. Vite signale la taille du worker PDF.js. |
| Rust · `cargo test --workspace --locked --features native-mvp` | PASS, **40 tests** (17 PDF Core, 12 lib shell, 11 binaire natif). Témoins `.cache/rework-003/final-core.kUze`. |
| Rust · `cargo clippy --workspace --locked --features native-mvp --all-targets -- -D warnings`, `cargo clippy --locked --features native-qa --bin pdf-studio-local -- -D warnings`, `cargo fmt --all -- --check` | PASS avec `TAURI_CONFIG` natif, après build du frontend. Un premier Clippy QA avait démarré pendant le remplacement des assets. |
| Contrats historiques · `python -B -m pytest -q tests/{test_export_organize,test_forms,test_native_text_edit,test_text_markup_export,test_text_position_fidelity}.py` et `ruff check .` depuis `services/pdf-engine` | PASS, **80 pytest**, cinq avertissements PyMuPDF/SWIG. Ruff du nouvel oracle également PASS. |
| Playwright · `./node_modules/.bin/playwright test -c e2e/native/playwright.config.ts --timeout=90000` depuis `apps/web` | PASS **5/5**. IPC simulée pour le workspace, les gestes et l’orientation. Le lecteur PDF.js autonome ouvre les copies Core et desktop du radio verrouillé. |
| Playwright · `./node_modules/.bin/playwright test --project=chromium --workers=1 e2e/specs/{text-editing,comments,pdf-forms,organize-pages,native-text-editing}.spec.ts` | PASS **12/12** sur la voie historique. Vite 5174, serveur de test 8000, `QA_SKIP_WEBSERVERS=1 QA_BASE_URL=http://127.0.0.1:5174`. Une première passe concurrente au build avait expiré sur le test texte. |
| Desktop · `npm --prefix apps/desktop run native:build -- --qa` et `npm --prefix apps/desktop run native:build` | PASS, profil d’archives MuPDF vérifié. Binaires `apps/desktop/build/native-qa-Nuwzlm/pdf-studio-local` et `apps/desktop/build/native-mvp-hzte4x/pdf-studio-local`. |
| Tauri Linux · vrai WebKitGTK sous Xvfb | PASS **step=15** et fermeture propre. `.cache/rework-003/tauri-qa-final.log`. Les trois sorties sont dans `data/output/MIG-MVP-002/desktop-VRU04a`. Le pilote utilise des dialogues instrumentés. Le binaire normal démarre directement sans recompilation dans le même banc, puis est arrêté par une limite de 12 s. Le lanceur npm `native:start` sous PRoot a rendu EFAULT en ouvrant son `package.json`. |
| QPDF, pypdf et Poppler · `MIG-MVP-002/verify.py`, `MIG-MVP-003/{verify,visual}.py` et `REWORK-003/verify.py --cardinals` | PASS sur les témoins Core et sur les trois copies desktop. SHA‑256 des sources conformes, commentaire QA exactement `[86.25, 73, 104.25, 91]`, AcroForm ReadOnly effectif et radio bloqué en lecteur indépendant. Les quatre directions ont des positions et des zones d’encre contrôlées dans le raster Poppler, dont `(3, 7, 102, 29)` pour le FreeText horizontal du pilote. |
| Windows MSVC/WebView2 et WSLg | NOT_RUN sur ce correctif. Dialogue de destination réel, gestes du trackpad, changements de moniteur, mémoire native multi-onglets et recette U1–U5 réservés aux postes du mainteneur. Campagne de PDF publics complète et Firefox également NOT_RUN. |
| Documentation · `python docs/migration-native/check.py`, `python scripts/check-doc-links.py` | Contrôle migration PASS après enregistrement de ce mandat direct, DAG inchangé. Le contrôle global retrouve le lien manquant vers `vendor/mupdf-0.8.0/examples/shape_demo.rs` déjà présent à la base. |

La dernière relance a confirmé les deux bornes du geste, 25 % et 400 %, sans modification du document, ainsi que les 5 scénarios Playwright natifs en 22,2 s et les 12 scénarios historiques en 31,7 s.

Les commandes historiques Python ont été exécutées dans l’environnement uv verrouillé, séparément des builds et du pilote natifs. Pour rejouer les contrôles Playwright natifs, ouvrir Vite en profil natif sur 5173, puis fournir `QA_SKIP_WEBSERVERS=1`, `PDF_CORE_QA_DIR` et, pour l’oracle indépendant sur la copie du pilote, `PDF_DESKTOP_QA_DIR`. Le détail des contrôles et les sorties appartiennent au dossier local `/workspace/.cache/rework-003`.

### Commandes de qualification mainteneur

Exécuter depuis la racine du dépôt en relevant le SHA testé et l’espace disponible. Utiliser uniquement les témoins versionnés ci-dessus pour la campagne partagée, et `experiments/migration-native/MIG-003/fixtures/gref-a.pdf`, `geometry.pdf` et `signature-placeholder.pdf` pour la CropBox, la rotation initiale et le refus local. Le témoin radio est `experiments/migration-native/MIG-MVP-003/fixtures/radio.pdf`. Les sorties de chaque plateforme restent dans `data/output`.

#### Windows x64 MSVC et WebView2

Depuis Developer PowerShell x64 avec `LIBCLANG_PATH`, QPDF, Poppler, Python/pypdf/Pillow et les prérequis MSVC/WebView2 déjà qualifiés par REWORK-002.

```powershell
git rev-parse HEAD
Get-PSDrive -Name C
.\scripts\windows-mig-mvp-003.ps1
$proof = (Get-ChildItem data/output/MIG-MVP-003 -Directory -Filter 'windows-*' |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
python -B experiments/migration-native/MIG-MVP-003-REWORK-003/verify.py --cardinals (Join-Path $proof 'cardinal-text.pdf')
npm.cmd --prefix apps/desktop run native:start
```

Le script qualifie les deux builds, exécute le pilote WebView2 et affiche le dossier `windows-…` de la session. Si seul le binaire normal doit être reconstruit après une modification, exécuter `npm.cmd --prefix apps/desktop run native:build` puis `native:start`. Reporter le nom effectivement proposé et celui choisi dans le dialogue système lors de U2.

#### WSL/Linux et WebKitGTK

Sur un environnement WSLg avec les prérequis GNU, libclang, GTK3, WebKitGTK 4.1, Poppler, QPDF, pypdf et Pillow. Conserver le répertoire Cargo déjà qualifié et lancer les deux profils de manière séquentielle. L’export du pilote se trouve sous `data/output/MIG-MVP-002/desktop-…`.

```bash
git rev-parse HEAD
df -h .
npm --prefix apps/web ci
npm --prefix apps/desktop ci
npm --prefix apps/desktop run native:build
mkdir -p data/output/MIG-MVP-003
export PDF_CORE_QA_DIR="$(mktemp -d "$PWD/data/output/MIG-MVP-003/rework-003-core.XXXXXX")"
(
  cd apps/desktop/src-tauri
  export TAURI_CONFIG="$(cat tauri.native.conf.json)"
  cargo test --workspace --locked --features native-mvp
)
(
  set -o pipefail
  npm --prefix apps/desktop run native:qa 2>&1 | tee "$PDF_CORE_QA_DIR/tauri.log"
)
copy="$(sed -n 's/^native-qa PASS step=15 output=//p' "$PDF_CORE_QA_DIR/tauri.log")"
test -f "$copy"
export PDF_DESKTOP_QA_DIR="$(dirname "$copy")"
test -f "$PDF_DESKTOP_QA_DIR/edited/copy.pdf"
python -B experiments/migration-native/MIG-MVP-003/verify.py "$PDF_CORE_QA_DIR"
python -B experiments/migration-native/MIG-MVP-003/verify.py --desktop "$PDF_DESKTOP_QA_DIR/edited/copy.pdf"
python -B experiments/migration-native/MIG-MVP-003/visual.py "$PDF_CORE_QA_DIR" --desktop "$PDF_DESKTOP_QA_DIR/edited/copy.pdf"
python -B experiments/migration-native/MIG-MVP-003-REWORK-003/verify.py --cardinals "$PDF_CORE_QA_DIR/cardinal-text.pdf"
npm --prefix apps/desktop run native:start
```

Pour isoler la livraison du geste physique, ouvrir les DevTools de la WebView en build debug. Coller cet observateur dans la console, sans appeler `preventDefault`, et effectuer dans le lecteur un pincement dans chaque sens, un défilement à deux doigts et un Ctrl+molette. Relever les événements exposés, le zoom de l’application et `visualScale`, ainsi que l’OS, le runtime, le périphérique et l’échelle système. Une absence d’événement doit être comparée au Ctrl+molette au même endroit et au pincement dans un navigateur sur le même poste.

```javascript
var viewer = document.querySelector("[data-testid=pdf-viewer]");
var probe = e => console.log(e.type, e.isTrusted, e.cancelable, e.ctrlKey,
  e.metaKey, e.deltaMode, e.deltaX, e.deltaY, e.scale, devicePixelRatio,
  visualViewport.scale, document.querySelector("[data-testid=zoom-level]").textContent);
var observed = ["wheel", "gesturestart", "gesturechange", "gestureend"];
observed.forEach(type => viewer.addEventListener(type, probe, { passive: true }));
// Après les essais
// observed.forEach(type => viewer.removeEventListener(type, probe));
```

Pour reproduire la matrice du navigateur, démarrer Vite avec `VITE_NATIVE_MVP=1` et `VITE_LINUX_DESKTOP=1` au port 5173. Depuis la racine, exécuter `node experiments/migration-native/MIG-MVP-003-REWORK-003/display.mjs data/output/MIG-MVP-003/display http://127.0.0.1:5173`, puis `python -B experiments/migration-native/MIG-MVP-003-REWORK-003/verify.py --display data/output/MIG-MVP-003/display`. Le banc nécessite les binaires Chromium et, pour tenter la comparaison Firefox, les navigateurs installés par Playwright. Pour la référence, servir les fichiers `apps/web` extraits via `git archive aec2a9d apps/web` dans un dossier ignoré avec ses dépendances verrouillées. Exécuter le même banc sur ce serveur dans un autre dossier de sortie.

#### U1–U5 · Windows · NOT_RUN sur REWORK-003

- [ ] **U1** Ajouter du texte sur page normale puis à 90/180/270°, y compris sur `geometry.pdf` déjà tourné. Vérifier 0/90/180/270° dans les propriétés, déplacement, redimensionnement, dépassement et annuler/rétablir. Exporter et rouvrir dans PDF Editor et un lecteur indépendant.
- [ ] **U2** Modifier le nom dans les deux surfaces d’export, essayer `Rapport été.PDF`, un nom vide, `CON.pdf` et un chemin. Annuler puis vérifier la saisie et le dirty state. Choisir un autre dossier et un autre nom dans le dialogue, tester le refus d’écrasement et comparer les SHA‑256 d’origine. Vérifier l’isolation de deux onglets.
- [ ] **U3** Pincer avec un vrai trackpad dans les deux sens et consigner les événements. Vérifier Ctrl+molette, ancrage, défilement horizontal/vertical à deux doigts, bornes, modes Continu/Page unique, onglets, champs et sortie de Présentation.
- [ ] **U4** Comparer le témoin vectoriel à Firefox à taille effective égale. Mesurer CSS, backing store et DPR. Capturer à 50/100/150/200 %, après zoom rapide, redimensionnement et, si possible, changement d’écran. Contrôler scan, paysage, couches texte, commentaires, champs, liens, miniatures, Présentation et mémoire avec le PDF de 250 pages et quatre autres onglets.
- [ ] **U5** Rejouer l’interface de référence, l’ouverture multi-onglets, le commentaire sur CropBox, le texte ajouté, le radio verrouillé après réouverture, les refus localisés, l’export, la fermeture dirty et le relancement. Consigner le SHA de l’application et le dossier de preuves.

#### U1–U5 · WSLg · NOT_RUN sur REWORK-003

- [ ] **U1** Ajouter du texte sur page normale puis à 90/180/270°, y compris sur `geometry.pdf` déjà tourné. Vérifier 0/90/180/270° dans les propriétés, déplacement, redimensionnement, dépassement et annuler/rétablir. Exporter et rouvrir dans PDF Editor et un lecteur indépendant.
- [ ] **U2** Modifier le nom dans les deux surfaces d’export, essayer `Rapport été.PDF`, un nom vide, `CON.pdf` et un chemin. Annuler puis vérifier la saisie et le dirty state. Choisir un autre dossier et un autre nom dans le dialogue, tester le refus d’écrasement et comparer les SHA‑256 d’origine. Vérifier l’isolation de deux onglets.
- [ ] **U3** Pincer avec un vrai trackpad dans les deux sens et consigner les événements ou leur absence selon le protocole. Vérifier Ctrl+molette, ancrage, défilement horizontal/vertical à deux doigts, bornes, modes Continu/Page unique, onglets, champs et sortie de Présentation.
- [ ] **U4** Comparer le témoin vectoriel à Firefox à taille effective égale si disponible, sinon à la référence Poppler. Mesurer CSS, backing store et DPR. Capturer à 50/100/150/200 %, après zoom rapide, redimensionnement et changement d’écran si disponible. Contrôler scan, paysage, couches texte, commentaires, champs, liens, miniatures, Présentation et mémoire avec le PDF de 250 pages et quatre autres onglets.
- [ ] **U5** Rejouer l’interface de référence, l’ouverture multi-onglets, le commentaire sur CropBox, le texte ajouté, le radio verrouillé après réouverture, les refus localisés, l’export, la fermeture dirty et le relancement. Consigner le SHA de l’application et le dossier de preuves.

### Livraison Git

- `02c967594db461d3739111ee6dc1940c7ad92151` · orientation FreeText de bout en bout.
- `69670217c4a5fb2b4b27384145bd1da9a59c3007` · nom de copie et dialogue.
- `b0ec6295eaf1f33796d93f921794aaed1642bca0` · suivi d’occurrence en lecture continue et historique.
- `94f1172271652d00122409e60cc7488fb55feeb1` · zoom ancré.
- `fd47a489833329696f2ec2f06c1497cc18c9d8db` · rasterisation au DPR courant.
- `66287166e8b0ea0d91a6a482015147c451939b49` · mesures stabilisées et oracles.

Le dernier commit ajoute le contrôle de borne basse et consigne la relance finale du rapport. Son SHA se résout par `git log -1 --format=%H -- docs/migration-native/tickets/MIG-MVP-003-REWORK-003*.md`. La branche de session est conservée. L’arbre suivi est propre à la remise. Push non effectué.
