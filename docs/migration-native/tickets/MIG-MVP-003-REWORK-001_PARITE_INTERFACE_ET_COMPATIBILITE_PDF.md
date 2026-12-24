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

## Exécution du 22 décembre 2026

**PARTIAL · GO WITH CONDITIONS pour la recette locale · NO GO pour clôture ou diffusion.**
MIG-MVP-003 reste PARTIAL, recette initiale du mainteneur **FAIL**. Sa nouvelle
recette est NOT_RUN, tout comme Windows x64 MSVC. Aucun PDF personnel n’a été
consulté. Les résultats Linux du 21 décembre restent valables sur leurs témoins.

Responsable Codex, revue réservée au mainteneur. Branche de session inchangée
`agent/20261222T095330104845Z`, départ propre à
`e4773484d107a3d9c2722c1a9d4ec3a2dd67f40d`, identique à la branche locale
`migration/python-to-native`. La commande `git rev-parse --verify refs/heads/main`
échoue dans ce clone. La [trace d’approbation](../PLAN_APPROVAL.md) identifie
`6f7ad881c9c6084d225e5a1d19b5435e306035b5` comme main. Le tag local `v0.2.0`
pointe sur ce SHA. C’est la référence utilisée, sans affirmation sur une tête distante
plus récente. Inspection par `git show`, `git ls-tree` et `git diff` ciblés.
Archive isolée dans `.cache/rework/main`. Les fichiers de dépendances web et
`services/pdf-engine` sont identiques à cette référence au départ de la session.

### Interface et fonctionnement constatés

| Écart observé face à la référence | Composants communs et correction | Limite observable |
|---|---|---|
| Le profil Vite natif montait ses propres pages, CSS et inspecteur | Entrée `native/main.tsx` réduite à la négociation et à `App`. Même barre, onglets, rail `SidebarNavigation`, menus, `PdfViewer`, thèmes et raccourcis | Le bandeau indique une session temporaire. Le menu desktop comporte Enregistrer en plus du menu web |
| Manipulation indirecte dans le prototype | `OrganizePages`, miniatures, gestes dans `PdfEditLayer`, inspecteurs, `PdfFormLayer`, `NativeTextLayer`, annotations et dialogue de signature | Maj+clic sur les coches pour une plage. Insertion de page vierge disponible dans le Core seulement. Les éditions suivent la page source sur ses duplicatas |
| Outils absents ou sans explication | Groupes, options et propriétés historiques conservés. `native/profile.ts` fournit les raisons, titres et descriptions. Le PDF signé, le texte non remplaçable et une fonction non migrée ont des raisons différentes | Désactivation de l’OCR, conversion, images, liens à créer ou à ouvrir sur le Web, biffage, masque, tampons, flèches, remplissage, polices importées, signature image, filigrane répété, verrou PDF, ajout intersource, compression, finalisation et impression |
| Historique séparé du produit | Plan et éditions dans un instantané par onglet. `native/adapter.ts` transpose les points PDF avant rotation, les champs, tracés, marques et remplacements en opérations IPC | Le brouillon est local. Le cycle Core, réouverture PDF.js, acceptation puis publication se fait à l’export. Une opération trop large peut être refusée à ce stade. Le brouillon reste modifié |
| Confusion lecture et édition | PDF.js garde rendu, navigation, recherche et signets. Les apparences non qualifiées restent au canvas des formulaires mixtes. Les notes texte simples rouvertes sont modifiables dans l’inspecteur | Texte ajouté et filigrane sur une ligne ASCII, remplacement d’un Tj Helvetica initial dans sa largeur, widgets simples et contenus de notes passives seulement |

Les captures Chromium, 1 440 × 960 à DPR 1, proviennent des mêmes gestes sur
`pdf-small-5-pages.pdf` et `pdf-acroform.pdf`. À gauche le build web de référence,
à droite le frontend natif avec dialogue et IPC simulés. Les PNG originaux restent
dans `.cache/rework/shots`. Les planches réduites ne contiennent que des témoins synthétiques.

- [Accueil, continu, grille et inspecteur texte](../../../experiments/migration-native/MIG-MVP-003-REWORK-001/comparaison-1.jpg). La grille, le rail et les panneaux sont en place. La police Courier et son explication décalent les propriétés. Le cadre de focus diffère après ouverture.
- [Commentaire, page unique, présentation, onglets et formulaire](../../../experiments/migration-native/MIG-MVP-003-REWORK-001/comparaison-2.jpg). Même position du dialogue et de la page. Le champ multiligne reste affiché dans le canvas natif avec un avertissement au-dessus de la page.
- [Menu Fichier, conversion, paramètres et thème sombre](../../../experiments/migration-native/MIG-MVP-003-REWORK-001/comparaison-3.jpg). Les entrées non portées sont grisées. Le menu Fichier reflète la distinction web/desktop.

Ces comparaisons couvrent des scénarios définis. Elles ne prouvent ni concordance
pixel à pixel ni équivalence complète des polices, langues, claviers et plateformes.
Le profil natif n’initialise pas le backend historique. Le garde de `backendFetch`
refuse HTTP et le scénario navigateur surveille les POST et le port 8000.

### Compatibilité des copies

**Reproduction.** Sur D07, `Document::open` du Core initial donne `ReadOnly`.
Le catalogue contient notamment Outlines, Names et StructTreeRoot, exclus de
`qualifies_catalog`. Il suffisait d’un échec de cette liste ou du contrôle global des
relations pour interdire toutes les mutations. Les plafonds de 25 Mio, 500 pages
et 10 000 entrées xref écartent aussi des documents avant qualification. Le même
exécutable de campagne compilé avec chacun des deux Core donne désormais
**22 copies vérifiées**, dont 19 sur sept originaux publics et trois sur le témoin
de charge. Les douze empreintes sources sont inchangées.

| Catégorie de refus | Risque et règle appliquée |
|---|---|
| Catalogue étendu, liens, signets, annotations ou widgets | `Preserve` conserve les pages indirectes et leurs relations. Aucune suppression, duplication ni page vierge dans ce mode. L’ajout, la rotation ou la mise à jour locale n’exigent plus que toute la structure soit duplicable |
| Labels, action d’ouverture, actions dynamiques ou en chaîne | Pas de permutation si elle peut changer une cible ou un ordre calculé. Aucune exécution d’action. La rotation et les ajouts sans changement d’ordre conservent l’arbre |
| Suppression ou copie de page | Graphe strict `Organize` requis. Cibles et pages à widgets obligatoires. Pas de duplication d’un graphe annoté. Une page retirée sort du plan, son contenu peut rester récupérable |
| Valeur, note ou texte existant | Contrôle d’identité par page et par objet. L’échec de qualification des champs n’empêche pas un rectangle ailleurs. Les notes riches ou verrouillées et les textes hors grammaire restent intacts |
| Chiffrement, droits, signature, XFA, réparation et invalidité | Mot de passe requis sans déverrouillage natif. Chiffrement même à mot de passe vide, Perms et champs de signature bloquent l’écriture. XFA non édité. Xref réparée consultable seulement si les contrôles d’arbre, flux et géométrie passent. Autres anomalies refusées |
| Ressources | 12 onglets, 192 Mio cumulés d’originaux, 96 Mio par PDF, 3 000 pages et 150 000 entrées xref. Une préparation en attente, copie acceptée consommée au dialogue, libération à la fermeture. Autres bornes dans le [contrat IPC](../NATIVE_API.md) |

**Lecture de la matrice.** Les deux premières lectures indiquent un premier canvas
rendu dans Chromium, côté référence puis profil natif simulé. Les octets de chaque
source ont aussi été chargés séparément dans le vrai Core. Les trois lettres portent
dans l’ordre sur rotation de la première page, échange 1/2, ajout d’un rectangle.
`V` signifie export natif vérifié, `E` export historique rouvert au bon nombre de
pages, `P` protection, `R` déplacement refusé, `F` exception PdfReadError,
`T` délai de 110 s atteint deux fois et `–` non tenté. Les essais historiques
appellent directement `export_organized_pdf` du moteur de référence en QA.
Ils n’ont pas la même profondeur d’oracle que les copies natives.

| ID, pages, octets | Famille et structures relevées | Lecture réf. / natif | Core initial | Réf. | Natif | Motif ou limite |
|---|---|---|---|---|---|---|
| D01 · 2 · 279773 | Designer, XFA, 207 widgets | PASS / PASS | Protected | ––– | PPP | Perms |
| D02 · 2 · 680124 | Designer, XFA, 29 widgets | PASS / PASS | Protected | ––– | PPP | Perms |
| D03 · 6 · 140815 | Designer, XFA, 23 widgets | PASS / PASS | Protected | ––– | PPP | Perms |
| D04 · 2466 · 7607234 | Distiller, signets, signature, 1 widget | PASS / PASS | Limit | ––– | PPP | Perms, premier rendu historique obtenu en 35,7 s à la reprise |
| D05 · 126 · 4434643 | Antenna House, signets, Names, 498 liens | PASS / PASS | Limit | EET | VVV | Délai historique sur le rectangle |
| D06 · 492 · 6073678 | Adobe PDF Library, signets, 7692 liens | PASS / PASS | Limit | FFF | VRV | OpenAction, récursion côté historique |
| D07 · 60 · 1897299 | Antenna House, signets, 563 liens | PASS / PASS | ReadOnly | EEE | VVV | Refus global reproduit puis levé |
| D08 · 142 · 3088632 | Antenna House, PageLabels, 2958 liens | PASS / PASS | Limit | EET | VRV | Numérotation à préserver, permutation historique possible |
| D09 · 62 · 1851538 | Antenna House, signets, 648 liens | PASS / PASS | Limit | EEE | VVV | Graphe conservé |
| D10 · 81 · 1935425 | Antenna House, AcroForm, 816 liens | PASS / PASS | Limit | EEE | VVV | Aucun widget à remplir |
| D11 · 526 · 27842805 | Pdf.Capture, scan, signets | PASS / PASS | Limit | FFF | VVV | Dictionnaire Length dupliqué côté historique |
| D12 · 1052 · 55533521 | Charge dérivée de deux exemplaires du scan | PASS / PASS | Limit | EEF | VVV | Références cycliques signalées par le lecteur historique |

[Mesures par ID, catalogues et SHA-256 publics](../../../experiments/migration-native/MIG-MVP-003-REWORK-001/resultats.jsonl).
Sources téléchargées localement le 22 décembre, sans versionner les documents.
Les D01–03, D05 et D07–10 correspondent respectivement à `f1040`, `f4506t`, `fw9`,
`i1040gi`, `p15`, `p17`, `p463`, `p970` dans le répertoire public
`https://www.irs.gov/pub/irs-pdf/`, avec suffixe `.pdf`. D04 provient de
[GovInfo](https://www.govinfo.gov/content/pkg/GPO-CONAN-1992/pdf/GPO-CONAN-1992.pdf),
D06 du [NIST](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf)
et D11 de la [NASA](https://ntrs.nasa.gov/api/citations/19750013242/downloads/19750013242.pdf).
D12 a été assemblé par QPDF à partir de deux chemins distincts vers deux copies de D11.
Il ne compte pas comme un douzième original public. Les URL peuvent changer de contenu.

Les documents publics ont des rotations initiales nulles. Les rotations intrinsèques,
boîtes décalées, UserUnit, groupes, formulaires modifiables, notes, champs radio,
liens ciblés et refus malformés sont aussi couverts sur les témoins MIG-003 et
MVP002/003. Les formulaires publics protégés n’ont pas été remplis. D12 a été
navigué jusqu’à la dernière page puis fermé dans les deux profils. Le premier essai
historique de navigation avait expiré avant reprise par la miniature. Une mesure
isolée du processus Core debug pour la rotation de D12 donne 240 532 Kio de RSS
maximal et 0,76 s avec GNU time. Cela exclut WebView, dialogue et lecteurs de QA.
Le plafond d’originaux n’est pas une limite de mémoire résidente.

### Exécution technique et preuves

Hôte Debian 12 x86-64 sous WSL2 6.6.87.2, WebKitGTK 4.1 sous Xvfb, Rust 1.100.1,
Node 22.22.0, npm 10.9.4, Playwright 1.62.0, PDF.js 6.2.108, Python QA 3.12.16,
pypdf 6.14.2, QPDF 11.3.0, Poppler 22.12.0, Pillow 13.0.0. Profil MuPDF 1.27.2
et wrapper 0.8.0 conservés, aucune modification du registre Cargo ni ajout de FFI.
Outils, sysroot et caches locaux ignorés dans `.cache/rework`. Espace libre contrôlé
avant build. Les chemins de journaux ci-dessous sont relatifs à ce dossier.

- **Rust PASS**. Depuis `apps/desktop/src-tauri`, avec `TAURI_CONFIG` lu depuis
  `tauri.native.conf.json` et `PDF_CORE_QA_DIR` neuf pour les témoins,
  `cargo fmt --all -- --check`, `cargo test --workspace --locked --features native-mvp`
  donnent 35 tests, dont 15 Core, 12 bibliothèque et 8 shell. Les deux commandes
  `cargo clippy --workspace --locked --features native-mvp --all-targets -- -D warnings`
  et `cargo clippy --locked --features native-qa --bin pdf-studio-local -- -D warnings`
  passent. Voir `finalrust.log`, `clippy.log`, `clippyqa.log` et `core-final-vLke3I`.
- **Web PASS**. Dans `apps/web`, `npm test -- --run --maxWorkers=4` donne 479 tests
  dans 86 fichiers. `npm run lint`, `npm run typecheck:e2e` et `npm run build`
  passent, avec avertissement de taille du bundle Vite. Voir `finalunit.log`,
  `finallint.log`, `finalts.log`, `finalweb.log`.
- **Chromium PASS**. Le serveur historique QA seul utilisait Uvicorn local sur 8000.
  Dans l’archive historique, `vite build` puis `vite preview --port 5174 --host 127.0.0.1`
  ont isolé les modules React après un conflit de cache du mode dev. Depuis `apps/web`,
  `QA_SKIP_WEBSERVERS=1 QA_BASE_URL=http://127.0.0.1:5174 ./node_modules/.bin/playwright test --project=chromium --workers=1 e2e/specs/{organize-pages,comments,pdf-forms,native-text-editing}.spec.ts`
  donne 11/11. Avec `VITE_NATIVE_MVP=1 VITE_LINUX_DESKTOP=1 npm run dev` sur 5173,
  `QA_SKIP_WEBSERVERS=1 PDF_CORE_QA_DIR=/workspace/.cache/rework/core-final-vLke3I ./node_modules/.bin/playwright test -c e2e/native/playwright.config.ts`
  donne 1/1 à DPR 2, dont plage, dessin, annulation, changement pendant l’export et
  réouverture. Voir `historical2.log`, `npw2.log`, `browser.log`, `retry.log` et `shots2.log`.
- **Tauri Linux PASS sur témoins**. `node experiments/migration-native/MIG-MVP-002/check-alignment.mjs`
  confirme 8 et 16 acceptés, 32 rejeté par E0080. `npm --prefix apps/desktop run native:build`
  puis `npm --prefix apps/desktop run native:build -- --qa` ont vérifié les archives.
  Binaire QA réel lancé avec PATH réduit à son répertoire sous Xvfb et PRoot, lequel
  fournit les auxiliaires WebKit absents du système de base. Aucune dépendance au serveur
  historique dans ce processus. `native-qa PASS step=15` dans `finaltauri.log`.
  Dialogues instrumentés, actions DOM sur composants réels, rectangle de sélection
  fourni au menu de surlignage par événement de QA. Le geste de sélection de texte
  WebKit n’est donc pas validé. Réouverture de la note, modification et annulation,
  valeur BRAVO, remplacement EDIT 2, zoom, onglets, sauvegarde annulée puis confirmée,
  lecture seule et fermeture réelle. `npm --prefix apps/desktop run native:start`
  a choisi `native-mvp-AAPvT0` après création de `native-qa-9hpcH7`, sans recompilation.
  Le script npm a été exécuté via un shell PRoot pour fournir WebKit, puis interrompu
  après le contrôle de démarrage. Voir `start5.log`, `finalnormal.log`, `finalqabuild.log`.
- **Oracles PASS**. Les commandes du [guide](../../getting-started/DEVELOPMENT.md#vérifier-le-profil-natif)
  ont contrôlé les copies avec `MIG-MVP-002/verify.py`, `MIG-MVP-003/verify.py` et
  `MIG-MVP-003/visual.py`. Neuf apparences contrôlées par Poppler. Les deux copies
  dans `data/output/MIG-MVP-002/desktop-xtGxcC` ont pour SHA-256
  `24d16ea4e804f338dc49b12592a3691ad34b8513731e771cabee165b6918b445` et
  `561d62618c6838810e42e48e399309fe6ec2b8064b4be475df284c8ca9749152` pour
  `edited/copy.pdf`. Voir `oracles.log` et `finaldesktopverify.log`.
- **Campagne**. Depuis le workspace Cargo, `cargo build --locked -p pdf-core --example campaign`,
  puis depuis la racine `python -B experiments/migration-native/MIG-MVP-003-REWORK-001/campaign.py .cache/rework/corpus --core .cache/rework/target/debug/examples/campaign --before .cache/rework/before`.
  Voir `check.log`, `verified.jsonl`, `refs/`, `rss.log`. Les résultats joints regroupent
  les deux passes, les essais historiques bornés, les empreintes publiques et les lectures
  navigateur. La version finale du script s’arrête à la protection sans tenter d’écriture.
  `--reference` a été contrôlé sur workspace.pdf. Le contrôle par copie vérifie QPDF,
  pages et ordre, rotations, flux de contenu décodés, boîtes, identités d’annotations,
  relations et racines, puis un rendu Poppler de première page. Il ne valide pas
  visuellement chaque page ni chaque destination interactive. Ruff et son formatage
  passent sur les deux scripts Python modifiés.

### Recette à rejouer

**Windows x64 MSVC** depuis Developer PowerShell, après les [prérequis](../../getting-started/DEVELOPMENT.md#prototype-desktop-natif).
Contrôler l’espace avec `Get-PSDrive -PSProvider FileSystem`, exécuter
`.\scripts\windows-mig-mvp-003.ps1`, conserver sa transcription et les deux copies,
puis `npm --prefix apps/desktop run native:start`. Le script conserve le cache
`.cache/mvp003/windows-msvc`.

**WSL Linux x86-64** avec session graphique, contrôler `df -h .`, exécuter les
[commandes de qualification](../../getting-started/DEVELOPMENT.md#vérifier-le-profil-natif),
`npm --prefix apps/desktop run native:build` puis `npm --prefix apps/desktop run native:start`.
Pour les lancements suivants, seule la dernière commande est nécessaire.
Sur les deux postes, sélectionner plusieurs copies autorisées des PDF refusés lors de
la recette initiale et suivre la [campagne locale](../../getting-started/DEVELOPMENT.md#campagne-sur-des-copies-de-test-choisies-explicitement).
Garder chaque rapport avec le SHA testé et limiter le retour partagé aux ID et verdicts.

**R1, R2, R3, R4, R5 et R6 sont chacun NOT_RUN par le mainteneur sous Windows et
sous WSL pour ce correctif**. Le poste Windows et les fichiers privés sont absents.
Les six critères manuels du §13 restent applicables, dans l’ordre suivant.

1. Comparer les panneaux, thèmes, modes, commandes désactivées et raisons au clavier.
2. Ouvrir les anciens refus et un gros rapport, naviguer, zoomer et changer d’onglet.
3. Tourner, déplacer si autorisé, ajouter un commentaire et une forme.
4. Modifier un champ passif puis une note réouverte. Contrôler les liens et un refus.
5. Exporter sous un nouveau nom, vérifier dans un autre lecteur, comparer les SHA-256 de l’original, annuler et rétablir.
6. Fermer avec brouillon puis relancer. Essayer signature, mot de passe et fichier invalide.

Les contrôles `python -B docs/migration-native/check.py` (71 tickets, 104 arêtes,
1 025 liens locaux), `python -B -m unittest discover -s docs/migration-native -p 'test_session.py'`
(6/6) et `sha256sum --quiet -c docs/migration-native/fixtures.sha256` passent.
Les deux tickets MIG-MVP-003 conservent leur texte de départ octet pour octet.
`python -B scripts/check-doc-links.py` relève le seul défaut fournisseur décrit ci-dessous.

### Livraison locale

- `dae67df3e8ceff06c5b78158df326a98861dc7c4` · docs(migration) réserver le correctif transversal MIG-MVP-003-REWORK-001
- `24a3c1756d849087da976f1505947c43a61f941e` · feat(native) réutiliser le workspace React et ses gestes avec les capacités IPC
- `8bbab33f6d680fdea882c750aede7ae4edd9cf8a` · feat(pdf-core) préserver le graphe et qualifier séparément les opérations sur PDF complexes
- `bfde2c43d71b9830fbcfe0eea60347a43c2608e8` · test(native) comparer le corpus public et contrôler les copies du workspace commun

HEAD de réalisation et des preuves à `bfde2c43d71b9830fbcfe0eea60347a43c2608e8`,
arbre propre après ce commit. Le commit documentaire qui porte ce rapport est son
successeur, identifiable par `git log -1 --format=%H -- docs/migration-native/tickets/MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md`.
Aucune autre branche, aucun worktree ajouté, aucun push. Le [registre](../TICKET_REGISTRY.md),
la [matrice](../FEATURE_PARITY.md), le [contrat](../NATIVE_API.md), la [dette](../../product/TECHNICAL_DEBT.md)
et le [journal produit](../../product/MVP_STATUS.md) consignent les limites. MIG-001 reste
bloquant pour la redistribution. Le contrôle global des liens signale le lien fournisseur
`vendor/mupdf-0.8.0/README.md` vers `examples/shape_demo.rs`, absent dès la base.

## Complément du 24 décembre 2026

Retour mainteneur sur REWORK-001 sous WSL, **22/23**. R1, R2, R3, R5, R6 et trois
points de R4 cochés. Le refus local reste à confirmer. Sous Windows, WebView2 a atteint
l’étape 15 puis l’oracle a échoué sur la note translatée de 0,75 pt. Recette manuelle
Windows NOT_RUN. Le [correctif ciblé](MIG-MVP-003-REWORK-002_STABILISATION_GEOMETRIE_TEXTE_FORMULAIRES.md#exécution-du-24-décembre-2026) traite aussi la confusion texte/note,
le cadre et les erreurs de taille, ainsi que le verrouillage radio après export.
Résultats Linux séparés de la recette mainteneur. **PARTIAL**, sans clôture de MIG-MVP-003.
