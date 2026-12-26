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
