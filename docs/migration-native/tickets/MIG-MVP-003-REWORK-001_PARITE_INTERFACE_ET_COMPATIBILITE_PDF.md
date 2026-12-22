# MIG-MVP-003-REWORK-001 — Parité de l’interface de main et compatibilité des PDF réels

**Nature :** ticket correctif majeur, préalable à la clôture de MIG-MVP-003.  
**Statut initial :** READY — recette mainteneur MIG-MVP-003 non validée.  
**Priorités :** parité UX avec `main`, ouverture des PDF réels et édition sûre des structures complexes.  
**Cibles :** Windows x64 MSVC et Linux x86-64, de même priorité.  
**Modèle conseillé :** Astra High / Extra High si la complexité du graphe PDF, de la compatibilité ou du refactoring le justifie ; ne pas créer un mandat d’architecture séparé.  
**Livraison :** commits locaux sur la branche de session existante ; aucun push ni changement de branche.

## Contexte et constat du mainteneur

PDF Editor est une application desktop locale AGPL v3. La migration `migration/python-to-native` conserve React/TypeScript/Vite, Tauri/WebView et PDF.js pour le rendu. Le backend natif passe par IPC Tauri, PDF Core Rust indépendant, MuPDF-rs/mupdf-sys et MuPDF C. Le frontend historique et le backend Python de `main` servent de référence ; Python/FastAPI ne doivent pas revenir au runtime de l’application native.

MIG-MVP-002 a validé le socle MuPDF ; MIG-MVP-003 a livré le multi-document, l’organisation et six familles d’édition sur des cas qualifiés. Son rapport du 21 décembre 2026 décrit 33 tests Rust, 475 Vitest, 12 Playwright (dont un scénario natif avec IPC simulée), et des parcours Tauri Linux réels. Le profil natif utilise cependant un inspecteur et des contrôles spécifiques. La recette mainteneur a mis en évidence **deux défauts majeurs** :

1. **L’interface n’est pas celle de la version de production de `main`.** Les outils, leur emplacement et les workflows diffèrent. Comparer les versions et conduire les tests de parité est difficile. Le mainteneur exige la même interface que celle de `main`, y compris les contrôles historiques non encore migrés, qui doivent être visibles mais désactivés et identifiés explicitement.
2. **La compatibilité de l’édition des PDF réels est insuffisante.** De nombreux PDF utilisés manuellement affichent : « Lecture seule. Structure ou opération non prise en charge (actions, formulaires, liens ou annotations complexes). » Les réussites concernent surtout les témoins synthétiques. Le mainteneur refuse de considérer cette recette comme PASS. L’ouverture et les opérations courantes doivent fonctionner sur les PDF usuels et complexes réels, et non uniquement sur une famille étroite de fixtures.

Le statut MIG-MVP-003 doit rester `PARTIAL` / recette mainteneur `FAIL` ou équivalent précis tant que ces deux points bloquants ne sont pas corrigés et requalifiés. Ne pas réécrire le résultat historique des tests Linux qui ont effectivement réussi ; ils ne suffisent simplement pas à établir la parité demandée. Ce ticket **n’est pas MIG-MVP-004** et ne doit pas servir à décaler ces défauts vers un chantier sans fin.

Le projet a déjà beaucoup de tickets de migration : capitaliser sur les références existantes, ne pas refaire un audit massif ou une nouvelle roadmap. MIG-001 reste BLOCKED pour la redistribution ; ce mandat n’autorise pas une publication publique, ni l’ajout de dépendances non qualifiées.

## Objectif

Restaurer la véritable interface historique de `main`, branchée au backend natif, et rendre la lecture/édition des PDF réels suffisamment comparable à la version de production pour que le mainteneur puisse enfin réaliser une recette significative.

```text
Version main : même interface et mêmes gestes utilisateurs
                         ↓
Version native : même workspace React, mêmes composants et outils
                         ↓
Adaptation de capacité + IPC → PDF Core → MuPDF
                         ↓
PDF réel ouvert → actions compatibles disponibles → édition / export fidèle
                         ↓
Outils non migrés visibles, désactivés et motivés ; refus limité à l’action risquée.
```

**Priorité absolue :** ne pas sacrifier l’intégrité du document pour faire disparaître la lecture seule. La demande « lire tout type de PDF » signifie atteindre au minimum le niveau de compatibilité de lecture de `main` sur un corpus représentatif et élargir concrètement les opérations d’édition sur les PDF valides usuels et complexes. Elle ne signifie pas garantir l’ouverture de tous les fichiers corrompus, contourner un mot de passe, modifier silencieusement des signatures cryptographiques, ou autoriser une opération dont l’intégrité n’est pas démontrée.

## Inspection préalable obligatoire, courte et opérationnelle

```bash
git status --short
git branch --show-current
git log -5 --oneline
git rev-parse HEAD
git rev-parse --verify refs/heads/main
```

- Le container est préparé à partir de `migration/python-to-native`, généralement sur une branche de session `agent/...`. Relever la branche réelle et **y rester impérativement** (voir section Git). Ne pas basculer le checkout sur `main`.
- Identifier la référence exacte de `main` (SHA) disponible localement ; si elle manque, utiliser une référence Git locale fiable autorisée, ou demander au mainteneur de fournir la référence avant de prétendre établir la parité. Ne pas choisir arbitrairement une ancienne version.
- Examiner le code de `main` en lecture seule avec `git show`, `git ls-tree`, `git diff/difftool` ciblés sur `apps/web` et les ressources pertinentes. Un `git archive` de la référence vers un répertoire temporaire non suivi peut servir à reproduire le frontend historique pour QA si nécessaire, sans changer de branche ni créer de worktree, sans copier ni démarrer le backend historique dans le produit natif.
- Inspecter le frontend natif effectif, ses points d’entrée/profils Vite, l’état du workspace, les composants historiques, les adaptateurs, les contrats IPC, les capacités et les chemins d’export. Ne pas présumer les noms ou l’emplacement exact des abstractions.
- Lire le rapport MIG-MVP-003, le complément MVP002, `FEATURE_PARITY.md`, `NATIVE_API.md`, `TARGET_ARCHITECTURE.md`, `TEST_STRATEGY.md`, `CONTINUITE_GIT.md`, les restrictions documentées et les tests du Core. Examiner notamment les causes réelles de la mise en lecture seule, catalogues/relations, actions, formulaires, liens, annotations, signets/labels, limites six documents / 50 Mio cumulés, etc., sans présumer qu’elles sont toutes encore présentes.
- Reproduire au moins un refus global sur un PDF non synthétique fourni/autorisé ou un exemple public licitement disponible ; identifier la condition exacte. Si les fichiers privés du mainteneur ne sont pas accessibles, le signaler, demander une copie de test anonymisée ou préparer une recette locale ; ne jamais échouer en leur substituant silencieusement uniquement des fixtures générées.
- Produire seulement deux tableaux opérationnels : (1) écarts UI `main` → natif et composants à réutiliser ; (2) catégories de refus PDF et opérations réellement à risque. Les utiliser immédiatement pour implémenter, pas pour lancer une phase d’audit autonome.

# 1. Périmètre fonctionnel

## Lot A — Parité visuelle et interactionnelle avec `main` (obligatoire)

### A1. Une seule interface produit

- La référence est l’interface de production de **la branche `main`**, et non le prototype natif des MVP précédents. Restituer le workspace historique lui-même, pas une imitation simplifiée ou une seconde interface qui reprend seulement les couleurs et les icônes.
- Réutiliser les composants React, styles, tokens, types, assets, inspecteurs, menus, popovers, barre d’outils, onglets, liste de pages/miniatures, navigation, zoom, modes de vue, présentation, raccourcis et dispositions historiques, dans la mesure où ils existent effectivement dans `main` à la référence retenue.
- Conserver les améliorations de sessions et d’intégrité du backend natif. Adapter l’interface au Core via une couche d’adaptation / hooks / services / contrats typés neutres, plutôt que réécrire le Core pour reproduire des appels HTTP historiques. Le choix technique dépend de l’inspection réelle du repository.
- Éviter la duplication durable d’un `App` ou workspace natif divergent. Supprimer la divergence de l’interface MVP si elle est devenue inutile, après avoir préservé les fonctions natives et tests associés. Les profils navigateur et QA peuvent continuer d’exister, mais ne doivent pas imposer un autre design au produit desktop.
- Ne pas remplacer un écran fonctionnel de `main` par des champs manuels grossiers (coordonnées, champs plan, boutons de démonstration etc.) si le workflow historique propose une interaction directe. Les composants qui sont principalement des helpers de QA ne doivent pas devenir l’interface du produit.

### A2. Visibilité des fonctions non migrées

- Tous les outils et contrôles visibles dans la version de référence doivent rester reconnaissables, à leur place, y compris ceux dont la migration est incomplète.
- Outil disponible : fonctionnement natif conforme au workflow historique, avec ses propriétés et restrictions réellement prises en charge.
- Outil non migré : contrôle visible mais désactivé ; tooltip ou autre signal accessible expliquant « Non disponible dans cette version native » et, si utile, la raison. Une fonctionnalité dépendante du document doit expliquer sa restriction distinctement d’une fonctionnalité pas encore implémentée.
- Ne pas afficher un bouton visuellement actif qui déclenche un no-op, une erreur générique, un faux succès, un export vide, un appel vers Python ou une modification uniquement graphique non exportable.
- En cas de sélection de document incompatible avec une opération, désactiver l’opération concernée, pas automatiquement toute la barre d’édition. Désactiver l’ensemble uniquement si une contrainte réelle de sécurité ou un risque structurel global l’exige, avec diagnostic explicite.

### A3. Démonstration comparative

- Constituer des captures de la version `main` de référence et de la version native sur les mêmes scénarios : workspace vide, PDF ouvert, multi-onglets, organisation des pages, outil texte, annotation, formulaire, menus et thèmes clair/sombre ; inclure les modes historique continu/page unique/présentation et zones d’inspection si présents.
- Utiliser, autant que possible, la même dimension de viewport, le même DPI et le même thème. Les différences propres au chrome natif Windows/Linux sont acceptables ; les écarts de structure, hiérarchie, position des outils ou workflows doivent être justifiés et corrigés.
- Compléter par tests automatisés contrôlant présence et emplacement logique des composants, contrôles désactivés et parcours de l’utilisateur. Ne pas considérer une unique capture d’écran ou la présence de quelques boutons comme une preuve de parité.
- Si la référence historique ne peut être exécutée pour une raison d’environnement, relever le SHA et reproduire son interface à partir des composants effectivement inspectés ; noter clairement la limite de la comparaison visuelle, préparer la comparaison pour le mainteneur et ne pas annoncer un PASS de parité visuelle non vérifié.

## Lot B — Ouverture et édition des PDF réels complexes (obligatoire)

### B1. Séparer lecture, capacités d’édition et export

- L’ouverture et l’affichage d’un PDF valide ne doivent pas dépendre de sa compatibilité avec toutes les mutations. Dissocier l’admission en lecture, la disponibilité des opérations par document/page/objet, et l’autorisation d’export d’une version modifiée.
- Une annotation existante, un lien, un formulaire, un signet, un label de page, une action ou une entrée de catalogue inhabituelle ne doivent pas, **à eux seuls**, rendre automatiquement un PDF intégralement non éditable. Analyser leur impact réel sur l’opération demandée. Un catalogage conservateur ne doit pas bloquer la simple consultation.
- Réutiliser PDF.js et le viewer historique pour affichage, navigation, miniatures, sélection de texte, recherche et zoom dans les cas supportés. Si le Core n’autorise pas encore certaines mutations, conserver un document consultable avec un état/capacités explicites et sans fallback Python. Ne pas exécuter des actions PDF actives pour augmenter artificiellement la compatibilité.
- Traiter explicitement les PDF chiffrés (mot de passe requis et permissions), signés, malformés ou partiellement récupérables, XFA/structures non supportées, fichiers non PDF, et erreurs de ressources. Ne pas les présenter comme éditables si une mutation contournerait les droits ou compromettrait une signature. Ne pas promettre un support universel d’un format hostile, corrompu ou inaccessible.

### B2. Remplacer les refus globaux par des capacités contextualisées

Inspecter et corriger le classificateur actuel. Revoir la présence éventuelle d’un unique booléen lecture seule couvrant l’ensemble du document. Faire évoluer les contrats de façon cohérente vers des capacités exploitables par l’UI (noms indicatifs, réutiliser l’existant) : consultation, rotation, déplacement, suppression, ajout/duplication, annotation, texte ajouté, édition d’une annotation existante, valeurs de formulaires, édition de texte existant, export.

- Déterminer le risque en fonction de **la mutation et des objets réellement concernés** : par exemple, mettre en évidence une page non concernée par un formulaire ne doit pas être refusé uniquement parce qu’un autre champ complexe existe dans le document ; vérifier cependant que la méthode de sauvegarde préserve la structure.
- Qualifier progressivement la rotation, le déplacement et la suppression de pages pour des documents comportant annotations, liens internes/externes, AcroForm, signets, labels, ressources héritées, objets et flux compressés, géométries variées, contenu vectoriel et images. Gérer les liens, cibles et relations avec des remappages déterministes lorsqu’ils sont nécessaires et démontrés ; une opération intrinsèquement destructrice ou ambiguë peut rester bloquée et expliquée.
- Permettre l’ajout d’annotations/formes/texte quand la structure du document est préservée par le chemin d’écriture. L’accès aux fonctions d’édition doit être amélioré concrètement sur des PDF existants, pas uniquement sur les objets créés dans une session de test. L’édition d’un objet rouvert doit être restaurée pour les types historiques usuels lorsque la représentation native le permet ; limites restantes explicites.
- Permettre de renseigner les champs AcroForm des types usuels, sans modifier les champs non concernés ; protection de widgets, valeurs, apparences et relations, respect des permissions. Ne pas interpréter le succès d’un rendu comme preuve d’un export fidèle.
- Édition de texte : distinguer texte ajouté et vrai remplacement d’un contenu existant ; enlever les limitations artificielles si un chemin d’édition fiable existe, préserver les polices/encodages/layout. Ne pas promettre l’édition arbitraire de tout texte PDF. Un refus localisé de remplacement d’un texte complexe n’est pas une raison pour bloquer rotation, annotation ou autres opérations qualifiées sur le document.
- Aucun contournement par suppression d’actions, d’annotations, de formulaires, de signets ou de liens non concernés ; aucun aplatissement ou rasterisation globale pour rendre le document « compatible » à son insu. Décrire précisément les comportements lorsqu’un objet effectivement visé par une suppression doit disparaître ou perdre sa cible.
- Conserver le modèle transactionnel, le fichier original immuable, la protection des alias, et le comportement de refus sans mutation partielle. Vérifier la réouverture et la structure de la copie exportée. La suppression de contenu/page n’est jamais présentée comme un biffage sécurisé.

### B3. Taille et documents du quotidien

- Évaluer les limites artificielles qui empêchent l’ouverture de documents valides, notamment le budget 50 Mio cumulés et six sources rapporté par MVP003. Ne pas supprimer brutalement des limites mémoire sans stratégie. Si elles sont toujours présentes, réduire les copies, libérer les ressources des onglets fermés, adapter le budget ou la politique de chargement, et fournir un message explicite en cas de ressources insuffisantes.
- Le corpus doit inclure un PDF réel volumineux (ou un document de référence représentatif de 250 pages et un PDF dont le poids dépasse 50 Mio) et une session avec plusieurs PDF ordinaires. Tester navigation et fermeture, et, pour les opérations qualifiées, export, ressources et intégrité. Si les limites restent nécessaires, les quantifier et justifier ; un état `PARTIAL` est requis lorsqu’elles rendent l’usage courant non comparable à `main` sur ce corpus. Ne pas prétendre avoir testé des tailles qui n’ont pas été exécutées.

# 2. UX / interface

La référence produit est `main`. Aucun changement esthétique ou réorganisation de la barre d’outils non demandés. Conserver thèmes, libellés, interactions directes, comportements de zoom et modes d’affichage, menus contextuels, états et raccourcis existants. Le seul écart structurel autorisé sans validation explicite est l’adaptation des états de disponibilité et erreurs natives. Ne pas ajouter en permanence des boutons ou panneaux uniquement pour satisfaire un smoke test.

Les raisons d’indisponibilité doivent être lisibles et spécifiques : fonctionnalité non migrée, opération incompatible, droits insuffisants, document protégé, etc. Remplacer le message générique du mainteneur par un motif exploitable lorsque le refus est nécessaire. Ne pas masquer les limitations par une interface prétendument identique mais inerte.

# 3. Modèle / état frontend et IPC

Adapter les types et services de l’interface principale à l’IPC natif en conservant une source de vérité cohérente. Réutiliser MIG-005 et les extensions du Core quand pertinentes. Différencier disponibilité globale d’un outil et capacités par document/page/objet. Toute mutation doit viser l’identifiant de session, la révision et la page/objet adéquats ; un résultat asynchrone ne peut être appliqué à l’onglet actif par défaut. Ne pas contourner les permissions de Tauri ni réintroduire de serveur HTTP.

# 4. Coordonnées et viewer

Réutiliser les mécanismes historiques d’interaction, de sélection et de conversion coordonnées PDF/viewport. Couvrir zoom, resize, DPR, CropBox/MediaBox, rotations et déplacement de pages. Préserver la référence stable des pages/objets. Les outils ne doivent pas être uniquement des formulaires de coordonnées ; conserver les gestes historiques utilisables et la cohérence aperçu/export. Aucun calque double des annotations réouvertes.

# 5. Undo / redo et # 6. Dirty state

Préserver et tester l’historique indépendant par document de MIG-MVP-003, les opérations atomiques, les règles de point propre après export et les confirmations de fermeture. Les outils utilisant l’interface de `main` doivent appliquer réellement les mutations au Core. Un changement d’onglet, zoom, simple sélection, action refusée ou dialogue annulé ne doit pas modifier l’historique/dirty state. Vérifier undo/redo des opérations complexes qualifiées et après réouverture/export selon les contrats existants.

# 7. Backend / export PDF

- PDF Core Rust indépendant de Tauri/React, bindings MuPDF vérifiés ; pas de Python/FastAPI au runtime, pas de parseur de substitution. Conserver la version et le profil MuPDF actuels sauf nécessité démontrée et décision documentée. Ne jamais modifier `.cargo/registry` ni désactiver les vérifications d’ABI/alignement. Conserver les exigences d’absence de Rust `unsafe` dans le Core ; si une extension FFI est réellement nécessaire, documenter son contrat et demander décision, ne pas l’introduire silencieusement.
- Préserver les objets non ciblés, contenu, texte, vecteurs, apparences, références et structures de haut niveau ; utiliser des primitives adaptées à la conservation du graphe, avec remappage et tests structurels lorsque nécessaire. Ne pas reconstituer artificiellement un PDF en perdant des structures.
- Conserver export transactionnel et persistance sûre d’une nouvelle copie ; validation indépendante au-delà de `qpdf --check` : structure, contenu/texte, relations, rendu quand pertinent, valeurs de formulaire, annotations et invariants par opération. Les sources restent SHA-256 inchangées.

# 8. Rétrocompatibilité

Comparer précisément ce que `main` ouvre et permet d’éditer avec ce que le backend natif accepte sur les mêmes documents et actions. La matrice doit révéler les régressions effectives et les limites intentionnelles. Les protections natives peuvent être plus conservatrices que `main` lorsque justifiées, mais une restriction documentée ne suffit pas à valider le besoin si elle empêche les workflows courants du mainteneur. Préserver les formats historiques compatibles, ne pas réintroduire une dépendance runtime au moteur historique.

# 9. Accessibilité

Les boutons désactivés doivent exposer leur état et une raison accessible ; préserver navigation clavier, focus, raccourcis et comportement historique des champs texte. Ne pas utiliser la couleur seule pour indiquer l’indisponibilité. Les différences de comportement entre contrôles désactivés et contrôles disponibles doivent être compréhensibles.

# 10–12. Tests frontend, backend, E2E et recette comparative sur PDF réels

## Corpus obligatoire (ne pas se limiter aux fixtures synthétiques)

- Conserver les fixtures synthétiques MIG-003, MVP002 et MVP003 pour la reproductibilité et les cas limites.
- Ajouter un **corpus non synthétique** de PDF réels et variés (au moins 8 documents distincts en cible ; étendre si nécessaire pour couvrir les familles ci-dessous). Utiliser des exemples autorisés déjà présents, des documents de test publics dont la réutilisation est permise, ou des PDF réels anonymisés fournis par le mainteneur. N’autoriser l’intégration versionnée que si les droits et la provenance sont vérifiés. Ne pas récupérer de PDF personnels/confidentiels sans autorisation, ne pas les committer, ne pas les envoyer à des tiers ; conserver les preuves locales sans données sensibles.
- Familles à couvrir : PDF bureautiques/rapports ordinaires avec signets et liens ; PDF produits par différents outils ; documents scannés ou image ; PDF annotés ; AcroForm ; ressources/boîtes/rotations variées, PDF volumineux ; exemples protégés, signés ou délicats pour les refus attendus. Un même PDF peut couvrir plusieurs familles. Qualifier les types/structures réellement rencontrés, pas simplement les noms attribués aux fichiers.
- Le mainteneur doit tester au moins plusieurs de ses PDF qui étaient bloqués lors de la recette, localement (copies de test autorisées). Fournir un mécanisme de campagne sur un dossier de PDF sélectionnés manuellement, sans log du contenu et sans mutation des sources. Si aucun document réel de ce type n’est disponible pour l’agent, explicitement `NOT_RUN` pour la reproduction mainteneur ; **ne pas déclarer DONE** avant cette validation.

## Matrice de résultats comparables

Pour chaque document, référencer un identifiant non sensible, type/structures, taille/pages, résultat d’ouverture dans `main` (SHA), résultat natif, capacités, opérations tentées dans les deux versions, verdict par opération, motif stable en cas de refus, preuve d’export et de préservation. Distinguer ouverture/lecture, outil dispo, mutation et export réussi. Exemple :

| Document / catégorie | Lecture main | Lecture natif | Rotation | Reorder | Annotation | Formulaire | Export indépendant | Motif précis |
|---|---|---|---|---|---|---|---|---|
| ID anonymisé | PASS | PASS | PASS | PASS | PASS | N/A | PASS | — |

Le tableau ci-dessus est un exemple de format, pas un résultat déjà obtenu. Les tests de compatibilité doivent démontrer un élargissement par rapport au MVP003 rejeté. **Un PASS sur uniquement des PDF synthétiques ne satisfait pas ce ticket.** Aucun fichier du corpus ne doit être rendu compatible par un traitement spécifique à son nom, à ses octets exacts ou à sa fixture.

## Vérifications techniques

- Tests React/Vitest sur les vrais composants historiques partagés, les outils désactivés, les capacités par document, les événements multi-onglets, les interactions d’édition, les coordonnées et l’historique.
- Tests Rust Core/IPC sur graphes PDF réels et synthétiques : opérations indépendantes d’objets non concernés, échecs transactionnels, links/destinations, widgets/AcroForm, signets/labels, erreurs protégées, objets et limites de taille ; preuves indépendantes QPDF, pypdf, Poppler et comparaisons adaptées.
- E2E Playwright historique/natif réellement exécutés, mais séparer serveur historique et IPC simulée du desktop réel. Tester une **vraie fenêtre Tauri Linux** et les parcours de production de l’interface commune. Windows WebView2 réel via recette automatisée et manuelle sur poste mainteneur si l’agent n’a pas accès à Windows.
- Comparer les captures sur les mêmes parcours et analyser les différences ; vérifier l’accessibilité et l’absence de contrôles faussement actifs. Exécuter les suites après la dernière modification pertinente.

# 13. Recette mainteneur (distincte des tests automatisés)

Préparer les commandes et une checklist courte pour Windows et WSL natif. Réutiliser les scripts de recette existants, leur vérification de profil MuPDF, alignements, oracles et SHA-256 ; adapter si nécessaire. Prévoir un moyen documenté de lancer **le dernier exécutable normal** généré sans recompilation systématique (réutiliser les commandes existantes ou ajouter `native:start` si pertinent ; ne pas lancer le binaire QA comme interface utilisateur). Ne pas imposer de nouveaux caches complets par ticket inutilement ; vérifier l’espace disponible avant build, conserver les rapports.

| Cas | Critère manuel |
|---|---|
| R1 | Comparer `main` et natif : même workspace, disposition, onglets, outils, thèmes et modes ; aucun outil disparu ; fonctions non portées visibles et désactivées. |
| R2 | Ouvrir les PDF personnels de test qui étaient refusés, plus un rapport volumineux ; afficher correctement les pages, zoom/nav et basculer entre plusieurs onglets. |
| R3 | Sur ces PDF complexes, tester rotation/reorder et annotation au moins sur les pages supportées ; les documents ordinaires ne tombent plus par défaut en lecture seule globale. |
| R4 | Formulaires, liens et annotations : modifier une valeur/annotation qualifiée sans affecter les autres éléments ; tester un refus contextualisé lorsque nécessaire. |
| R5 | Exporter une nouvelle copie et rouvrir dans un autre lecteur ; vérifier original inchangé, contenu, liens, signets, annotations, valeurs. Undo/redo et dirty state corrects. |
| R6 | Fermer/relancer l’application, tester confirmations, absence de crash et protections (mot de passe, signature, fichier non supporté). |

Noter `PASS`, `FAIL`, `NOT_RUN`, `BLOCKED`, motif et plateforme pour chacun. Les tests personnels restent une preuve rapportée par le mainteneur ; ne pas inventer leur résultat. **La recette mainteneur initiale est FAIL ; le passage à PASS exige une nouvelle recette effective.**

# 14. Non-régression

Préserver tous les comportements qualifiés de MVP002/003 ; multi-document, isolation, undo/redo, export, fermeture, contrôles Windows/Linux, profil/composants MuPDF, interdiction de biffage sécurisé, original intact. L’interface commune ne doit pas restaurer des appels réseau historiques dans le desktop natif. Ne pas régresser la compatibilité de lecture de `main` sur le corpus réel. Surveiller performance et consommation mémoire à l’ouverture/export des PDF lourds ; comparer dans des conditions équivalentes, sans promettre des gains non mesurés.

# 15. Hors périmètre

- Refonte UX, redesign du produit, migration du frontend vers autre framework, remplacement de PDF.js par MuPDF pour le rendu.
- Réintégration de l’ensemble des outils avancés non migrés (OCR, conversions, biffage sécurisé, packaging, etc.) : ils restent visibles et identifiés comme indisponibles lorsque `main` les présente. Ne pas détourner ce ticket vers leur implémentation complète.
- Isolation complète du moteur C, macOS, redistribution publique, audit global MIG-001. Pas de nouvelle roadmap séquentielle. Pas de promesse universelle d’édition de toute structure PDF.

# 16. Ordre recommandé d’implémentation

1. Vérifier HEAD/ref `main` et reproduire précisément les deux défauts ; relever causes et preuves sur des documents réels disponibles.
2. Restaurer l’interface historique commune et brancher le backend natif. Préserver les contrôles, états désactivés et tests ; faire un smoke test régulier.
3. Dissocier admission en lecture et capacités ; corriger les refus globaux en fonction des mutations ; qualifier les structures complexes courantes par des oracles indépendants ; lever les limites de volume injustifiées.
4. Rendre les workflows d’édition réellement accessibles dans l’interface restaurée, traiter les annotations réouvertes/formulaires usuels et les cas bloquants les plus fréquents ; garder les restrictions localisées démontrées.
5. Tester sur corpus réel et synthétique, comparer à `main`, construire les profils natifs, exécuter la recette comparative et fournir la recette mainteneur Windows/WSL.
6. Documenter, commits locaux et rapport. Si les PDF réels restent massivement en lecture seule ou si l’UI diverge, qualifier `PARTIAL` et traiter les causes principales plutôt que déclarer DONE.

# 17–18. Documentation / dette

Compléter le rapport initial MIG-MVP-003 sans modifier rétroactivement son cahier des charges, noter la recette mainteneur non-PASS et le présent mandat. Mettre à jour la matrice de parité, les contrats, guides et registre existants. Annexer captures comparatives, SHA de `main` de référence, matrice des PDF réels (identifiants non sensibles), restrictions restantes et preuves. Classer le backlog restant : différence UI, compatibilité insuffisante, fonctionnalité non migrée, protection volontaire, test non exécuté. Pas de faux résultat ni duplication de roadmap.

# 19. Git — impératif avant modification

Le conteneur utilise un clone de session monté dans `/workspace` à partir de `.agent/workspace/` et de la branche hôte `migration/python-to-native`. **Rester sur la branche de session effectivement ouverte.** Ne pas exécuter `git switch main`, `git checkout main`, `git switch migration/python-to-native`, ne pas créer de branche ou worktree, ne pas modifier la branche `main` ni les métadonnées du gestionnaire. Lire `main` avec des commandes Git qui ne changent pas le checkout. Ne pas réécrire l’historique, amender arbitrairement, reset destructif, ni pousser. Préserver les modifications non liées. Les commits seront appliqués depuis l’hôte par le mainteneur via `make agent-diff`, `make agent-stop`, `make agent-apply`.

# 20–22. Vérifications, commits et livraison

- `git status --short`, `git diff --check`, `git diff --stat` ; exécuter les suites Rust/TypeScript, lint/typecheck/build, E2E pertinents, vrai desktop et oracles ; adapter aux scripts réellement présents. Échec Windows dû à l’environnement ≠ échec applicatif, mais Windows non exécuté reste `NOT_RUN`.
- Créer des commits locaux cohérents (interface commune ; capacités et compatibilité ; tests ; documentation), ne pas inclure de PDF confidentiels, caches ou artefacts de build. À la fin : `git branch --show-current`, `git status --short`, `git log -5 --oneline`, `git show --stat --oneline HEAD`. Branche de session inchangée, worktree propre sauf exceptions documentées, aucun push.

---

# Critères d’acceptation — bloquants

- [ ] Interface de production de `main` réellement réutilisée et comparable : même composition, composants, outils, positions et interactions. SHA de référence et preuves visuelles/esthétiques et fonctionnelles explicites.
- [ ] Outils non portés visibles à leur emplacement historique, désactivés et motivés ; outils supportés actifs, sans no-op ou fallback Python.
- [ ] Ouverture/lecture des PDF représentatifs au moins équivalente à `main`, y compris PDF réels complexes et volumineux ; refus d’ouverture uniquement pour raisons précises (protection, format invalide/non supporté, ressources, etc.).
- [ ] Corpus réel diversifié exécuté, matrice comparative renseignée et **élargissement mesurable** des opérations supportées par rapport à MVP003 ; pas de refus global systématique des PDF ordinaires comportant liens, champs, signets ou annotations.
- [ ] Les opérations courantes qualifiées (rotation, organisation, annotations notamment) fonctionnent sur PDF complexes réels. Les limitations sont contextualisées et ne neutralisent pas abusivement les autres outils. Export, réouverture indépendante et conservation des structures démontrés ; originaux inchangés.
- [ ] Multi-document, historique, dirty state, sécurité et transactions maintenus ; pas de corruption, faux succès, rasterisation/flattening implicite ni contrôle de sécurité affaibli.
- [ ] Tests Rust/TS, E2E, build, profil MuPDF, oracles et desktop Linux réellement exécutés ; Windows et recette mainteneur R1–R6 réellement validés, sinon statut `PARTIAL` et validations restantes explicites.
- [ ] Documentation, rapport, preuves, commits locaux ; pas de nouvelle branche, pas de worktree ajouté, pas de push.

# Rapport final attendu — à remplir directement dans ce ticket

**Statut :** DONE / PARTIAL / BLOCKED.  
**Verdict :** GO / GO WITH CONDITIONS / NO GO sur le périmètre qualifié, distinct de la redistribution.  
**Référence :** branche de session, HEAD de départ et de fin, SHA exact de `main`, état du worktree.

1. Causes des deux refus mainteneur, modifications réalisées et preuves de reproduction/correction.
2. Parité UI : composants réellement réutilisés, architecture d’adaptation, liste des écarts résiduels et des outils désactivés ; captures `main`/natif comparables, parcours QA et résultats.
3. Compatibilité : matrice par document et opération avec résultats réels, catégories autrefois bloquées devenues éditables, refus résiduels et causes précises, passage lecture vs édition. Taille/volumes testés et comportement mémoire, preuves de conservation, oracles.
4. Tests : commandes exactes, versions, plateforme, fixtures/corpus, nombres de tests, dates, résultats et chemins des preuves ; distinction mock/desktop ; Windows, Linux et recette mainteneur `PASS/FAIL/NOT_RUN/BLOCKED`.
5. Risques et limitations restantes, dette, documentation, commits (`hash + message`), worktree et absence de push.

Ne pas effacer le cahier des charges ; annexer le rapport. Ne pas annoncer une parité complète parce que les suites unitaires passent. **La réussite attendue est une application native utilisant la même interface que `main`, capable d’ouvrir les documents que le mainteneur utilise et d’y réaliser les opérations courantes sans mettre abusivement le document entier en lecture seule.**
