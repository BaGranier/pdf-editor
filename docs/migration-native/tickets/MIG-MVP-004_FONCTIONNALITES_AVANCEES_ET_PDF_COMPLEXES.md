# MIG-MVP-004 — Fonctionnalités avancées et édition des PDF complexes

**Statut initial : TODO — mandat de réalisation**  
**Date du mandat : 27 décembre 2026**  
**Base cible :** `migration/python-to-native`, travail sur la branche de session existante.  
**Priorité :** obtenir la parité d'usage avec la version historique de l'éditeur, en commençant par l'organisation des vrais PDF complexes.

## Contexte et décision du mainteneur

PDF Editor est un éditeur PDF local. Son profil natif utilise React/Vite/TypeScript, Tauri, le PDF Core Rust indépendant et MuPDF-rs/MuPDF C. Le rendu actuel reste assuré par PDF.js. Le dépôt et ses versions verrouillées sont la source de vérité. Aucun runtime Python/FastAPI n'est requis pour les fonctions natives déjà migrées.

MIG-MVP-001, 002, 003 et les REWORK-001/002 ont établi le socle, restauré l'interface historique et amélioré la compatibilité des PDF. REWORK-003 a livré l'orientation cardinale du texte, le nom de copie, le zoom ancré et la correction du backing store du canvas en cas de changement de DPR (HEAD de session annoncé `8443a8d`, à confirmer dans l'ascendance réelle).

Retour du mainteneur du 27 décembre :

- La checklist transmise porte des coches dans la section WSL, mais le mainteneur précise n'avoir réalisé la recette manuelle que **sous Windows**. Enregistrer les résultats sur Windows : U1 et U2 satisfaisants, U3 sauf pincement physique, U4 sauf comparaison contrôlée avec Firefox, U5 satisfaisant. Ne pas convertir l'hypothèse d'équivalence WSL en preuve d'exécution. Le parcours Tauri WSL a bien affiché PASS step=15 ; les oracles supplémentaires n'ont pas été qualifiés localement (problèmes d'environnement). Les preuves automatisées Linux du conteneur restent valides.
- Le pincement physique au trackpad reste non qualifié ; distinguer NOT_RUN d'un échec effectivement observé.
- **Le texte des PDF demeure moins lisible à faible zoom que dans Firefox**, selon le mainteneur. À fort zoom le rendu est meilleur, mais Firefox reste visuellement préférable. Le défaut de DPR dynamique reproduit et corrigé en REWORK-003 ne résout donc pas tout le besoin utilisateur.
- Le mainteneur autorise le passage à MIG-MVP-004 avec ces réserves. Ne pas déclarer rétroactivement REWORK-003 PASS complet. Reporter explicitement la netteté et la livraison du geste dans ce mandat.
- La possibilité de modifier l'organisation des pages de PDF complexes du quotidien est une priorité, et non une fonctionnalité facultative réservée aux fixtures simples.

Le plan MVP initial prévoyait également OCR natif, conversions documentaires, DOCX et réintégration des fonctions historiques avancées. Ce mandat les conserve et les ordonne par valeur utilisateur, faisabilité et intégrité des documents. Il ne se substitue pas silencieusement aux critères détaillés des tickets MIG existants.

## Objectifs et lots

| Lot | Objectif | Priorité |
|---|---|---|
| A | Organisation des pages sur PDF complexes, duplication, extraction et import/fusion interdocuments | P0 |
| B | Qualité de rendu à faible zoom, comparaison avec Firefox, zoom physique à qualifier | P0 |
| C | Restauration des outils d'édition et fonctionnalités documentaires historiques encore indisponibles | P1 |
| D | OCR réellement natif et export/usage du texte reconnu, selon le périmètre historique | P1 |
| E | Conversions documentaires locales, dont DOCX, et réintégration des formats historiques qualifiables | P1 |
| F | Validation intégrée, état de parité et recette mainteneur simplifiée | Obligatoire |

Livrer par lots cohérents. Si un lot avancé est bloqué par une dépendance, une licence, une API native ou une impossibilité de préserver la structure, documenter précisément les preuves et limites et poursuivre les lots indépendants. Ne pas retarder une correction P0 au motif que l'OCR/DOCX n'est pas terminé. Ne pas annoncer une parité complète lorsque des fonctionnalités importantes restent désactivées.

## Inspection préalable obligatoire

```bash
git status --short --branch
git branch --show-current
git log -8 --oneline
git diff --stat
```

Lire les tickets MVP-001 à 003 et leurs reworks, le plan de migration, les ADR, les tickets MIG associés, le registre, la matrice de parité, la dette et le rapport REWORK-003.

Inspecter :

- le frontend dans `apps/web`, les surfaces et commandes historiques, les modèles d'édition partagés, les couches PDF.js ;
- le shell dans `apps/desktop`, les IPC, les tests natifs, le PDF Core et les adaptations MuPDF verrouillées ;
- le moteur historique `services/pdf-engine` et ses contrats pour identifier précisément les fonctions à restaurer (référence/tests uniquement, jamais fallback natif) ;
- les contrôles d'intégrité, de capacité, les tests de géométrie, les corpus de PDF publics et synthétiques et les scripts de build/qualification existants.

Comparer les fonctionnalités à `main` en lecture seule. Si `main` est absente dans le clone agent, utiliser la référence Git vérifiée des reworks (le tag `v0.2.0` à `6f7ad881c9c6084d225e5a1d19b5435e306035b5` si toujours pertinente). Vérifier que la référence couvre bien les fonctions les plus récentes ; signaler les éléments impossibles à comparer.

Avant développement, produire une courte matrice **fonction × type de document × état natif**, avec les opérations effectivement désactivées, les raisons et les régressions face à la référence. Déterminer ce qui relève d'une capacité réellement non supportée, d'une erreur de détection ou d'une politique trop conservatrice. Ne pas confondre document ouvrable et document éditable.

# 1. Périmètre fonctionnel

## Lot A — Organisation fiable des PDF complexes

### A1. Opérations sur un même document

Restaurer/étendre les commandes historiques d'organisation :

- rotation de pages, déplacement individuel et groupé, suppression, réorganisation multi-sélection ;
- duplication, insertion de page vierge, extraction de pages vers une nouvelle copie lorsque présentes dans la référence ;
- combinaisons de ces opérations et éditions successives, avec une seule transaction logique par commande, prévisualisation cohérente et undo/redo.

Un PDF standard contenant des liens internes/externes, signets, annotations ou formulaires AcroForm courants **ne doit plus être automatiquement interdit d'organisation du seul fait de ces structures**. Qualifier chaque opération sur les combinaisons réelles. Préserver la protection des documents réellement non modifiables.

### A2. Import / insertion / fusion entre documents

Rétablir les commandes historiques d'import de pages d'un autre PDF, d'ajout intersource et de fusion lorsque les capacités techniques le permettent. L'utilisateur doit pouvoir choisir les pages et leur ordre, conserver les sources ouvertes et produire une nouvelle copie. Ne pas supprimer un onglet source, écraser son fichier ni mêler les historiques.

Tester plusieurs PDF distincts, mêmes numéros d'objets, mêmes noms de ressources, noms de champs identiques mais indépendants, pages réordonnées et rotations différentes. Utiliser une greffe adaptée au graphe PDF, pas une concaténation aveugle ou une reconstruction par rasterisation.

Documenter la sémantique des éléments globaux lors de la fusion/extraction : liens et destinations, signets, formulaires, labels et métadonnées. Préserver ceux qui sont applicables selon la politique historique et qualifiée. Une collision de nom de champ ne doit pas fusionner silencieusement deux formulaires indépendants. Si un remappage fiable n'est pas possible, refuser **uniquement** l'import concerné, avec raison précise, avant toute mutation. La rotation et la réorganisation qualifiées intra-document restent utilisables.

### A3. Intégrité sémantique (obligatoire)

Pour chaque opération autorisée, préserver les éléments non ciblés des pages conservées :

- contenu texte/vectoriel/images, ressources, boîtes, UserUnit, rotations, CropBox et références stables ;
- annotations, widgets, apparences, états, relations parent/enfant/popup et leurs pages ; valeurs, flags dont ReadOnly, radio group, champs partagés et ressources AcroForm ;
- liens internes et externes, destinations nommées et explicites, signets, labels de pages, autres références dépendantes de la structure des pages et métadonnées pertinentes ;
- arbres de pages, références partagées et graphes indirects, y compris si plusieurs pages partagent des ressources.

Inventorier aussi les structures plus difficiles (PDF balisés/StructTreeRoot, actions en chaîne, XFA, portfolios, champs à calcul, signatures, restrictions, pièces jointes, couches). Ne pas prétendre les supporter toutes sans contrôle. Pour une destination supprimée, définir un comportement explicite (suppression ciblée/avertissement/remappage valide ou refus local, selon politique documentée) ; jamais de redirection arbitraire ou de référence pendante. Ne pas activer d'action embarquée, exécuter de JavaScript PDF ou contacter une URL pendant l'analyse.

Les signatures cryptographiques ne restent pas valides par simple copie modifiée. Respecter les permissions et protections existantes. Ne contourner aucun verrouillage ni annoncer que le PDF conserve une signature valide si une modification l'invalide. Maintenir les refus sûrs sur les structures inconnues réellement incompatibles.

### A4. Qualification sur PDF réels

Ne pas se contenter des PDF générés en interne. Réutiliser la campagne REWORK-001 et compléter, si nécessaire, avec des PDF publics de provenance/licence documentée et des structures pertinentes, en évitant les données personnelles. Le dépôt peut ne contenir que manifeste/URL/hash et fixtures reproductibles si la redistribution des PDF publics n'est pas autorisée. Aucune récupération de PDF privés du mainteneur.

Pour chaque famille, exécuter des opérations réalistes et identifier avant/après les pages et relations. Rendre un tableau comparatif : référence historique / natif avant / natif après / résultat par opération / refus motivé. Les cas annotés et formulaires courants doivent réellement progresser. Un résultat nul sur les vrais documents n'est pas un succès de ce lot.

## Lot B — Lisibilité à faible zoom et zoom utilisateur

### B1. Reproduire le défaut réel (priorité à 25–100 %)

Le rapport REWORK-003 montre qu'à 50 % et DPR 1, le canvas final est passé de 600 × 800 à 300 × 400 px pour un viewport de 300 × 400 CSS px. La suppression d'un rééchantillonnage a amélioré un indicateur sur un trait (52 → 103), mais la référence Poppler était à 204. Le changement de DPR est corrigé ; **ce résultat ne démontre pas à lui seul une lisibilité comparable à Firefox**.

- Repartir du témoin `apps/web/e2e/fixtures/pdf-render-sharpness.pdf` et de PDF réels à petits caractères et traits fins. Tester 25, 50, 75, 100 % puis 150, 200 %, modes Continu/Page unique/Présentation et DPR réels/simulés pertinents.
- Comparer la même page, la même zone, la même taille effective en pixels et le même facteur système avec Firefox **lecteur PDF intégré** si disponible. Vérifier la différence entre le Firefox réellement utilisé comme lecteur PDF et une page exécutée dans Playwright Firefox. Une mesure Chromium contre Chromium ne constitue pas cette comparaison.
- Captures sans rééchantillonnage, détails lisibles, traits fins, glyphes, géométrie, temps de stabilisation après zoom, mémoire. La référence Poppler indépendante complète mais ne remplace pas le constat Firefox du mainteneur.
- Relever les tailles CSS/backing store, DPR, viewport/transforms, antialiasing, interpolation/downsampling, alignement aux pixels, éventuels filtres/transformations CSS, versions/options PDF.js, chargement des polices, stratégie de rendu pour faible zoom et rendu final après stabilisation. Inspecter le profil WebView2 et WebKitGTK.
- Si bien fondé, expérimenter plusieurs stratégies ciblées (p. ex. rasterisation directe à densité effective, suréchantillonnage borné avec réduction maîtrisée, alignement des pixels, réglages réels du moteur). Mesurer et retenir celle qui est la plus lisible sans régression de netteté à fort zoom, ni distorsion ni dépassement de budget. Ne pas imposer à l'avance un facteur ×2 : il peut aussi dégrader les petits traits selon le filtre.

### B2. Critères de rendu

- Amélioration visible et reproductible du défaut de faible zoom par rapport au REWORK-003. Pour le même PDF et la même taille effective, viser une lisibilité proche du lecteur Firefox ; expliquer toute différence restante avec preuves. Le dernier verdict de comparaison visuelle appartient au mainteneur.
- Rendu final réellement recalculé après zoom, resize et changement de DPR ; couches texte/annot alignées ; rendu vectoriel aussi fidèle que possible à la source ; limites mémoire et latence maîtrisées sur plusieurs onglets et le PDF de 250 pages. Aucun filtre de netteté artificiel global ni zoom CSS permanent d'un vieux bitmap.
- Ne pas promettre l'impossible sur des glyphes physiquement minuscules ou sur un scan peu résolu. Documenter les budgets et l'éventuel compromis bas zoom.
- Si Firefox ne peut pas être lancé dans le conteneur, établir les mesures indépendantes disponibles, fournir un comparatif prêt à reproduire sous Windows et laisser la parité visuelle non qualifiée par l'agent. Si l'écart constaté subsiste, le lot reste PARTIAL/FAIL selon sa gravité.
- Ne pas basculer le renderer entier vers MuPDF ou supprimer PDF.js dans ce ticket. Si les limites démontrées du renderer le justifient, livrer une proposition argumentée pour le chantier de rendu ultérieur, distincte du correctif immédiat.

### B3. Pincement physique

Conserver Ctrl+molette ancré, défilement à deux doigts et la géométrie qualifiés. Reprendre le protocole d'observation des événements de REWORK-003 pour WebView2/WSLg et corriger le geste si une cause côté application est démontrée. Le test simulé n'est pas une preuve matérielle. Si le mainteneur ne dispose pas d'un trackpad ou si WSLg n'expose pas l'événement, documenter NOT_RUN/limitation plateforme et ne pas bloquer les autres lots. Garder la navigation alternative praticable.

## Lot C — Fonctions historiques d'édition avancée

La liste exacte à migrer doit provenir de la matrice de parité et des contrôles actifs de la référence. Le rapport REWORK-001 signalait notamment les familles suivantes, à confirmer après REWORK-002/003 :

- annotations graphiques restantes (flèche, dessin et remplissages associés, tampons, images, signature image, liens à créer/modifier) ;
- polices et texte ajouté au-delà du cas Courier ASCII déjà pris en charge ; édition de texte existant plus générale, dans les limites démontrables des flux et polices ; aucune reconstruction approximative des pages ;
- filigranes avancés (texte/image, répétition, rotation, transparence), masques, biffage, autres propriétés historiquement exposées ;
- fonctionnalités de document réellement présentes (compression, finalisation/flatten, impression, verrouillages et autres opérations de protection), sans confusion avec verrouiller un champ AcroForm.

Pour chaque sous-famille :
1. décrire le workflow de la référence, les dépendances et la limitation actuelle ;
2. implémenter par les abstractions existantes (frontend, contrat IPC, Core Rust/MuPDF) ;
3. vérifier le contenu final, les propriétés PDF réelles, les apparences et la réouverture indépendante ;
4. préserver le refus local et garder le contrôle désactivé avec explication lorsque non qualifié.

### Sécurité et fidélité

- **Biffage irréversible :** distinguer masque visuel et caviardage effectif. Un outil présenté comme supprimant du contenu doit éliminer les contenus ciblés des flux/objets pertinents et de la copie exportée, pas juste les recouvrir ; vérifier extraction texte, images, couches, objets résiduels et historique de sauvegarde/révisions. Export complet non incrémental si nécessaire, selon le contrat d'intégrité. Si cette propriété n'est pas prouvée, laisser l'outil de biffage sécurisé indisponible ; ne pas assimiler un masque au biffage.
- Signature image ≠ signature cryptographique. Ne pas ajouter de garantie de signature cryptographique sans contrat et preuve.
- Verrouillage formulaire local et persistant restent distincts ; verrouillage global et chiffrement PDF requièrent un comportement explicite, respect des permissions et des choix utilisateur. Pas de contournement de chiffrement ni stockage de secrets dans les logs.
- Compression/finalisation ne doivent pas dégrader silencieusement la qualité, supprimer champs/annotations ou altérer le contenu non ciblé. Expliquer les options destructrices, demander confirmation le cas échéant.
- Laisser l'angle libre du FreeText comme dette si sa géométrie et son interopérabilité ne sont pas prouvées ; ne pas perturber les quatre orientations cardinales.

## Lot D — OCR local natif

Restaurer le workflow OCR historique si présent : reconnaître du texte sur documents scannés, fournir un résultat exploitable (sélection/recherche et/ou export PDF recherchable selon contrat du produit), choix des langues et plages de pages pertinents. Inspecter les moteurs/bibliothèques réellement disponibles dans l'écosystème natif et les ADR/tickets déjà rédigés avant choix (y compris les capacités MuPDF et éventuels moteurs OCR locaux). Ne pas présumer un binding inexistant.

- Exécution locale, sans serveur Python, sans appel externe ni transfert de PDF, sans téléchargement silencieux de modèles. Dépendances natives et données de langue/modèles explicitement documentées (versions, provenance, licences, taille, installation offline).
- Respect des annulations, erreurs et limites existantes : ne pas bloquer indéfiniment l'UI, ne pas annoncer un OCR terminé en cas d'échec, ne pas appliquer un résultat partiel sans décision explicite.
- Conserver rendu image, structure et pages, proportions/rotations, texte déjà présent, absence de doublons de couche OCR sur les pages qui en disposent ; orientation, langue française et caractères accentués.
- Qualification sur scan simple, scan tourné, PDF mixte texte/image et document volumineux raisonnable, avec erreurs et langue manquante. Vérifier dans un lecteur indépendant le texte rendu recherchable/exporté et la position.
- Si une exigence de licence/distribution ou une API non disponible bloque OCR natif, fournir une épreuve minimale et la décision à prendre ; pas de retour au runtime historique Python ni de contournement du blocage.

## Lot E — Conversions documentaires / DOCX

Recenser les formats et directions réellement disponibles sur la version historique (PDF vers texte/images/DOCX, autres conversions et imports uniquement s'ils y existent). Distinguer conversion fidèle et approximation documentée. Ne pas inventer une nouvelle surface produit.

- Restaurer par chemins locaux natifs explicites, en réutilisant les outils qualifiés ou dépendances autorisées ; toute éventuelle dépendance externe locale optionnelle doit être clairement identifiée, sans la faire passer pour une fonction native autonome.
- Pour DOCX, inspecter l'implémentation historique et définir le contrat réel : texte, paragraphes, ordre de lecture, tableaux/images et limites de mise en page. Ne pas promettre une restitution pixel-perfect à partir de PDF arbitraires. Ne jamais présenter un PDF rasterisé inséré comme image dans un DOCX comme une conversion éditable.
- Fichiers de conversion séparés, nom et dialogue fiables, absence d'écrasement de l'original, validation des sorties et des chemins. Tests de structure et ouverture dans un lecteur adapté indépendant ; texte accentué, document multipage, tables/images si couvertes, scan avec OCR si couvert.
- Une conversion bloquée par un composant non qualifié reste visible et explicitement désactivée. Ne pas introduire Office, service cloud, Python ou dépendance lourde sans décision documentée. Prioriser les formats historiques réellement utiles ; si un sous-lot ne peut être achevé, fournir un reste à faire concret, prérequis, preuves et statut PARTIAL, pas une fausse déclaration de parité.

# 2. UX, modèle, état et accessibilité

Conserver la même interface que la référence `main`, panneaux, barres d'outils, inspecteur, modes de lecture, thèmes et interactions. Réactiver les commandes historiques **au fur et à mesure** des preuves ; les fonctions non supportées restent visibles, désactivées et expliquées. Pas de refonte visuelle.

- Utiliser le modèle partagé et les identifiants stables de documents/pages/objets ; définir le remappage après réorganisation, duplication/import, suppression puis undo/redo sans index obsolète.
- Historique isolé par document ; insertion ou déplacement multi-pages atomique, refus/annulation sans mutation, édition de propriétés regroupée ; fermeture dirty conservée.
- Géométrie en coordonnées PDF natives, transformations viewport/CropBox/rotations et DPR séparées ; préserver strictement les tests REWORK-002/003.
- États de capacités aussi locaux que possible, calculés côté Core avec raison précise, pas de simple déblocage frontend sans validation d'exécution.
- Accessibilité, focus clavier, raccourcis et labels historiques ; actions longues avec progression et annulation lorsque techniquement possible. Éviter de créer plusieurs systèmes de notification/historique.

# 3. PDF Core, export et invariants

- Core Rust indépendant de React/Tauri ; utiliser les primitives de MuPDF-rs/C réellement disponibles, pas de parseur de substitution, pas de modification de `.cargo/registry`. Respecter les contrats d'ABI/alignement et la politique FFI/unsafe du projet. Si extension FFI nécessaire, examiner les wrappers existants, fournir le contrat et demander une décision si hors mandat ; pas de contournement.
- Chemin de production exclusivement natif, aucun Python, serveur distant, fallback historique implicite ou service de conversion externe. Python autorisé pour les tests/oracles historiques uniquement, dans le conteneur QA.
- Conserver l'export transactionnel vers une nouvelle copie, validation des noms et chemins, confirmation et refus d'écrasement, annulation et contrôle après écriture. Hash SHA-256 des fichiers sources inchangé.
- Corriger les structures désignées uniquement ; préserver le graphe sémantique et éviter la rasterisation de pages pour simplifier les opérations.
- Traitements potentiellement lourds limités par les politiques du projet, pas d'augmentation arbitraire des plafonds pour faire passer un corpus.
- Ne lever ni MIG-001 (licences/provenance/distribution) ni aucune protection d'intégrité sur la base de cette seule implémentation.

# 4. Tests et preuves — responsabilité de l'agent

L'objectif est une validation exigeante mais simple à consommer par le mainteneur.

## Automatisations à effectuer côté agent

| Domaine | Contrôles attendus |
|---|---|
| A | Tests Rust/TS des plans, identités et remappages ; corpus avec liens, signets, formulaires, annotations, collisions de ressources/champs, cibles supprimées ; export après opérations cumulées ; contrôle indépendant des relations et du contenu |
| B | Mesures avant/après de faible zoom, tailles physiques comparables, captures natives sans redimensionnement, stabilité du canvas et des couches, mémoire/latence, interactions zoom ; Firefox disponible ou limitation explicite |
| C | Tests pour chaque famille migrée, contrats, état/historique, rendu et structures exportées ; preuves de suppression réelle si biffage |
| D | Tests natifs OCR, texte reconnu et géométrie, texte déjà présent, annulations, langues absentes, source inchangée |
| E | Tests structurels et sémantiques de chaque format migré et erreurs/destination |
| F | Rust, Vitest, Clippy, lint, typecheck, builds, suites de contrats historiques pertinentes, E2E Playwright et vrai Tauri Linux lorsque disponible |

Réutiliser les oracles QPDF/pypdf/Poppler et les vérifications existants ; étendre seulement lorsqu'une nouvelle propriété nécessite un contrôle indépendant. Ne pas faire dépendre la réussite d'un test d'une méthode qui produit elle-même l'attendu. Ne pas assouplir les assertions historiques pour obtenir PASS. Distinguer IPC simulée, WebView réelle, et gestes physiques.

Un PDF rejeté correctement pour une raison démontrée est un résultat de sécurité valide, mais ne compte pas comme un PDF édité avec succès. Présenter un nombre de documents **effectivement modifiés** et de refus par opération ; inclure des exports réouverts et contrôlés indépendamment. Les cas synthétiques complètent la campagne réelle, pas l'inverse.

Exécuter les suites après la dernière modification pertinente ; conserver commandes, codes de sortie, résultats, preuves et environnement. Si une étape est indisponible, la signaler explicitement PASS/FAIL/PARTIAL/NOT_RUN/BLOCKED/N/A motivé.

# 5. Recette mainteneur simplifiée (Windows + WSL)

**Ne plus demander l'installation manuelle de plusieurs outils d'oracle ni le lancement successif de scripts Python pour chaque ticket.** L'agent exécute la campagne exhaustive en conteneur et livre un seul point d'entrée de smoke test natif par plateforme lorsque nécessaire, réutilisant les scripts existants. Si un contrôle supplémentaire est indispensable sur Windows/WSL, l'intégrer à ce point d'entrée avec diagnostic clair des dépendances ; séparer les contrôles optionnels de la réussite du build/parcours de base. Aucune installation automatique de toolchain.

Dans le rapport, donner :
- une commande de build/qualification par plateforme avec un résumé et chemin de preuve (ou la commande existante réelle, si suffisante) ;
- une commande de lancement normal sans recompilation (`native:start` si toujours disponible) ;
- une petite sélection de PDF stables et les résultats attendus, avec chemins exacts ;
- une seule checklist manuelle à copier par plateforme (environ 15–25 minutes hors installation/build et tests très longs). Les cas en dehors du périmètre réellement livré restent explicitement NOT_RUN/N/A, et les fonctions attendues mais absentes restent des écarts.

| ID | Parcours utilisateur | Attendu |
|---|---|---|
| M1 | Ouvrir un PDF complexe réel avec annotations/liens/signets/champs ; tourner, déplacer et supprimer des pages | Opérations courantes effectivement disponibles ; éléments des pages conservées intacts après export indépendant |
| M2 | Dupliquer ou extraire des pages puis insérer/fusionner des pages d'un second PDF | Ordre exact, sources intactes, contenu et relations préservés ; pas de collision silencieuse des champs |
| M3 | Tester faible zoom 50/75/100 % sur le même PDF dans Firefox et PDF Editor à taille effective égale, puis fort zoom ; Ctrl+molette | Lisibilité améliorée, overlays alignés, zoom fluide ; noter l'écart restant ou joindre deux captures à taille native |
| M4 | Tester quelques outils avancés restaurés, notamment leur export et undo/redo (préciser les outils effectivement livrés) | Résultat dans un lecteur indépendant, pas seulement à l'écran ; sécurité et refus locaux maintenus |
| M5 | OCR sur un scan et conversions représentatives dont DOCX, si livrés | Texte recherchable/éditable selon contrat, fichier ouvrable indépendamment, original conservé |
| M6 | Non-régression multi-document, formulaires verrouillés, texte tourné, commentaire/formes, nom d'export et fermeture dirty | Fonctionnalités MVP-003 et intégrité maintenues |

Pincement physique à vérifier sur le poste équipé, si possible avec le protocole REWORK-003 (NOT_RUN si non testé). Ne pas refaire systématiquement les dizaines de tests précédents sur chaque poste. Rejouer la qualification exhaustive multiplateforme à l'approche d'une release, sans retarder une recette manuelle à cause d'un oracle facultatif.

# 6. Non-régression / hors périmètre

Préserver tout le socle qualifié : autonomie native, ouverture courante et complexe, multi-document, rotation/reorder/suppression, undo/redo, annotations et FreeText, bounding box, formulaire radio verrouillé, désactivation ciblée, exports indépendants, thèmes et interface historique, rendu final DPR et zoom.

Hors périmètre : réécriture du moteur PDF, remplacement intégral de PDF.js par MuPDF, refonte d'interface, version web production, nouveau worker supervisé architecture complète, packaging/release publique, macOS, publication du Core, suppression physique du backend historique avant décision, résolution juridique globale MIG-001. Les composants nécessaires à des opérations longues/sûres peuvent être adaptés à l'existant sans anticiper toute l'architecture MVP-005.

# 7. Ordre de réalisation

1. Inspecter le dépôt et la matrice de parité, vérifier le visa mainteneur et reproduire les blocages réels. Établir dès le départ les témoins de rendu à faible zoom.
2. Lot A1/A3 : organisation intra-document sur corpus complexe et règles de préservation ; puis A2/A4 interdocuments et campagne réelle. Tests/commits cohérents.
3. Lot B : corriger la netteté à faible zoom avec mesures comparatives ; examiner le pincement sans le déclarer validé matériellement.
4. Lot C : migrer les fonctions historiques restantes par sous-famille et publier une matrice précise des capacités.
5. Lots D/E : OCR et conversions, en vérifiant les dépendances/licences/contrats ; isoler les véritables blocages sans interrompre les autres lots.
6. Lot F : tests intégrés et E2E, vrai Tauri, réouverture/export, documentation, smoke tests mainteneur et rapport.

# 8. Documentation et Git

Inscrire ce mandat sous `docs/migration-native/tickets/`. Mettre à jour, selon les noms réellement présents, matrice de parité, registre, contrats natifs, journal MVP, documentation de démarrage et dette technique. Ne pas réécrire les anciennes preuves ni changer le DAG sans justification. Ajouter le rapport daté à la fin du ticket, sans modifier les exigences initiales.

Rester sur la branche de session agent existante, issue de `migration/python-to-native`. Aucun switch, worktree supplémentaire, modification de main, merge, amend de commits précédents, reset/clean destructif, push. Préserver les modifications non liées. Ne pas committer les caches, builds, sorties personnelles ou gros corpus non redistribuables.

Faire des commits locaux cohérents par lot/sous-lot ; les commits de réalisation précèdent le rapport. Réutiliser les caches compatibles, surveiller l'espace disque et éviter les builds redondants.

```bash
git diff --check
git status --short
git diff --stat
# Après livraison :
git status --short --branch
git log -8 --oneline
git show --stat --oneline HEAD
```

# Critères d'acceptation

- [ ] A : organisation courante réellement fonctionnelle sur un corpus représentatif de PDF complexes, y compris formulaires et annotations ; export et relations préservés. Import/fusion et opérations historiques avancées qualifiées sur familles supportées ; refus précis sur exceptions, pas de blocage global.
- [ ] B : amélioration démontrée de la lisibilité à faible zoom, comparaison contrôlée avec référence indépendante/Firefox et validation mainteneur visuelle ; haut zoom, DPR, couches et stabilité préservés. Pincement qualifié ou limitation explicite.
- [ ] C : restauration effective des fonctions historiques avancées retenues, avec preuve d'export et sécurité ; aucune réactivation trompeuse.
- [ ] D : OCR local qualifié sur cas historiques attendus ou bloqueur explicité, sans Python de production.
- [ ] E : conversions et DOCX qualifiés selon leur contrat historique ou bloqueur explicité, sans fallback silencieux.
- [ ] F : tests pertinents réellement exécutés, source inchangée, intégrité des PDF, absence de régression du socle, recette mainteneur courte prête.
- [ ] Statut de chaque fonction actualisé dans la matrice, limitations/dette et risques de distribution documentés ; commits locaux et arbre propre hors exceptions.

**Politique de statut :** PASS seulement si les exigences obligatoires de tous les lots sont satisfaites et la recette réellement effectuée ; PARTIAL pour fonctions non migrées, preuves incomplètes ou qualification plateforme restante. BLOCKED/FAIL pour blocage ou échec majeur. Un GO avec réserves pour poursuivre un lot indépendant est possible sans maquiller les états. La validation WSL ne doit jamais être déduite d'un test Windows. Un échec de dépendance QA locale n'est pas automatiquement une régression de l'application.

# Rapport final attendu (à ajouter au ticket)

- Base Git réelle, branche, visa mainteneur REWORK-003 avec réserves, référence historique.
- Tableau A/B/C/D/E/F (statut, modifications, preuves réellement exécutées, limitations).
- Matrice de parité actualisée : fonction, type de PDF, avant/après, conditions/refus, tickets MIG historiques concernés.
- Campagne d'organisation : nombre de PDF réels testés, mutations réussies par famille, pertes éventuelles détectées, références remappées, cas refusés et raison ; sources préservées.
- Rendu : mesures avant/après faible et fort zoom, DPR, taille CSS/bitmap, captures et référence, mémoire/latence ; résultats Firefox et WebView distingués.
- Outils avancés : contrats d'export, protections, qualification OCR et conversions, versions/licences/dépendances et limites.
- Suites et commandes réellement exécutées, codes, nombres de tests, limitations par plateforme.
- Commandes exactes de smoke test et lancement Windows/WSL, PDF de test et checklist M1–M6.
- Reste à faire hiérarchisé (sans créer automatiquement de nouveaux tickets), recommandation de passage à MVP-005 ou de correctif ciblé.
- Commits locaux, HEAD, état du worktree ; push : non effectué.
