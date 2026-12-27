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

## Exécution du 27 décembre 2026

**Statut proposé — PARTIAL.** Le prototype progresse sur les deux priorités P0. La parité historique et la recette mainteneur restent ouvertes.

### Références et visa

- Base Git `e192b1ff78b17aa23d0466c2a6a92deb66524add`, branche `agent/20261227T180850748016Z` issue de `migration/python-to-native`.
- `main`, le tag `v0.2.0` et `8443a8d` sont absents du clone. Le commit historique `6f7ad881c9c6084d225e5a1d19b5435e306035b5`, déjà identifié comme `v0.2.0` dans les reworks, est un ancêtre vérifié. `git diff` confirme que `services/pdf-engine` est identique à la base. App, commandes, plans et moteur historiques servent de référence fonctionnelle et d’interface. Les mesures d’affichage comparent la base REWORK-003 intégrée et le correctif, avec les lecteurs indépendants. Une révision ultérieure de `main` et son rendu ne sont pas vérifiables ici.
- Rework intégré dans `30b9763`, `3ed9ab8`, `5edbe97` et `a476d0c`. Visa REWORK-003 Windows favorable pour U1, U2, U5, U3 hors pincement et U4 hors comparaison Firefox contrôlée. WSL avait affiché `PASS step=15` pour le parcours Tauri précédent. Recette manuelle WSL et oracles mainteneur non exécutés. MIG-001 reste BLOCKED.
- [Matrice avant/après, familles et tickets historiques](../FEATURE_PARITY.md#profil-natif-du-27-décembre-2026) et [contrats](../NATIVE_API.md#évolutions-du-27-décembre-2026).

| Lot | État | Modifications et preuves | Limites |
|---|---|---|---|
| A | PARTIAL | 16 PDF publics, 12 réellement tournés et annotés et 7 déplacés. Libellés plats et cibles explicites ou nommées conservés. Retrait et duplication sur D11 et témoins avec annotations/champs. Greffe multipage, Annuler/Rétablir et export dans Tauri. | Retrait sur PDF balisés et greffe des pages annotées non qualifiés. Permutation des cinq AcroForms avec actions refusée. Aucun import de deux formulaires indépendants. |
| B | PARTIAL | Mesures à 25–200 %, DPR 1/1,25/1,5/2, Firefox ESR intégré et Poppler. Gain à 50–100 % sur plusieurs DPR fractionnaires. 250 pages et cinq onglets. Diapositive conservée pendant le changement de page. | Parité visuelle Windows/Firefox, mise à l’échelle réelle et pincement NOT_RUN. WebKitGTK réel utilisé pour le parcours intégré. Comparatif de pixels réalisé dans Chromium et Firefox. |
| C | PARTIAL | Flèche, fonds de formes, masque réversible, ajout de texte et filigrane simple accentués. QPDF, pypdf, Poppler et tests de géométrie. | Biffage, images, signature image, tampons, création de liens, fontes libres, filigranes pavés/image, finalisation et impression restent indisponibles. |
| D | BLOCKED pour le produit | Sonde locale Tesseract avec six pages reconnues et lecture indépendante. | Le profil natif verrouillé exclut les bibliothèques OCR. Décision de distribution et liaison native à prendre. |
| E | PARTIAL | TXT, HTML, PNG, JPEG, DOCX texte et DOCX visuel écrits via Tauri. Lectures indépendantes de chaque format. | L’ordre de lecture est celui des fragments PDF.js. Mode éditable sans reconstruction des tableaux, colonnes, styles ou images et sans OCR automatique. Word/LibreOffice visuellement NOT_RUN. |
| F | PARTIAL | Suites Rust, Vitest, historique et Playwright, smoke Tauri Linux et oracles exécutés. Une commande de smoke par plateforme. | Windows et WSLg de ce ticket NOT_RUN. Les dialogues de destination réels sont à valider au poste. |

### A · Organisation des PDF

Le manifeste [corpus.jsonl](../../../experiments/migration-native/MIG-MVP-004/corpus.jsonl)
donne les URL, SHA-256, tailles, capacités et résultats par PDF. D01–D11 ont les
empreintes de REWORK-001. C01–C05 sont cinq formulaires publics vierges de
l’Administrative Office of the U.S. Courts. Les copies publiques restent dans
`.cache/m4/corpus` et `.cache/m4/courts`. Les URL peuvent servir de nouvelles versions.
Aucun fichier du corpus public n’est versionné ou redistribué.

| Famille | Natif avant → après sur le corpus | Historique éprouvé |
|---|---|---|
| D01–D04, sources protégées | 4 refus de chaque opération, lecture seule. | Édition non tentée. |
| D05–D10, PDF balisés et liens | 6 rotations, 6 annotations et 4 → 6 déplacements sur six. 6 refus de retrait et de duplication. | 5 exports sur 6 pour rotation et déplacement. Pour annotation, 3 exports, 2 délais dépassés (110 s) et 1 PdfReadError. |
| D11 NASA, 526 pages, sommaire vide | Rotation, déplacement, annotation, retrait et répétition réussis. Retrait et répétition nouvellement permis. | PdfReadError pour rotation, réorganisation et annotation. |
| C01–C05 AcroForms publics | 5 rotations et 5 annotations vérifiées. 5 refus de déplacement, retrait et répétition avec actions `/AA` et de widget. | Exporte les trois opérations essayées sur les cinq. L’essai historique contrôle le nombre de pages. |

Au total, 12 mutations réussies et 4 refus en rotation et annotation, 7 succès
et 9 refus en déplacement, 1 succès et 15 refus en retrait et duplication sur
les 16 documents. Le décompte porte sur des opérations réouvertes et vérifiées,
pas sur la seule ouverture. D06 NIST (492 pages, 7 692 liens, `OpenAction`) et D08
IRS (142 pages, 2 958 annotations et liens, `PageLabels`) progressent. L’oracle
vérifie l’ordre des objets pages, flux, boîtes, rotations, annotations, cibles
nommées, champs, drapeaux et libellés, puis QPDF et Poppler relisent une page.
Aucune perte détectée dans ces contrôles. Les 16 empreintes source sont stables.
L’égalité des objets indirects de l’oracle compare désormais la référence et la
valeur. Les instances de lecteurs pypdf sont distinctes d’un fichier à l’autre.

Les cibles explicites de signets et d’ouverture restent épinglées. La table de
destinations nommées qualifiée est une feuille triée. La suppression d’une cible
ou d’une page portant un widget est refusée avant export. Les témoins `named.pdf`,
`navigation.pdf`, `repeated.pdf` et `merged.pdf` vérifient les destinations, les
préfixes et compteurs de labels, le popup et ses deux liens, les champs et les
boîtes héritées. L’import crée de nouvelles références au moyen d’une table de
greffe par donneur et conserve le catalogue propriétaire. Les identifiants
des pages importées restent stables. Un donneur dont l’historique dépend déjà
du destinataire ne peut pas être utilisé pour créer une dépendance circulaire.
Les champs indépendants de même nom sont refusés à la greffe. Les protections
signature, permissions, chiffrement et XFA restent en place. Les PDF balisés
peuvent rester en préservation à taille constante selon leur graphe.

Le parcours Tauri reprend deux pages du second original dans l’ordre inverse,
annule puis rétablit l’insertion, déplace une page, tourne et exporte. La copie
rouverte présente quatre pages dans l’ordre texte français, B, texte anglais,
A, aux angles `0,90,0,0`. En UI, la copie d’un sous-ensemble se prépare par retrait
des pages éligibles et enregistrement dans une nouvelle copie. La référence
historique inspectée ne présentait ni outil d’extraction dédié ni bouton page
vierge. Le Core conserve sa primitive de page vierge. Le retrait n’est pas une
suppression confidentielle des objets.

### B · Rendu à taille effective égale

Scénarios et mesures [display.csv](../../../experiments/migration-native/MIG-MVP-004/display.csv).
Chromium 151.0.7922.34, PDF.js 6.2.108 et Firefox ESR 140.12.0. Firefox a chargé
le même témoin vectoriel dans son lecteur intégré, piloté via Marionette après
l’échec de Playwright Firefox dans le conteneur. Mesures du bitmap original PDF
dans Firefox à DPR 1, et du canvas tel que composé à l’écran dans Chromium.
À 25, 50, 75, 100, 150 et 200 %, les fenêtres donnent respectivement 150×200,
300×400, 450×600, 600×800, 900×1 200 et 1 200×1 600 pixels au DPR 1.
Le niveau interne de Firefox est ajusté pour retrouver ces dimensions.

Le choix conserve le raster de PDF.js calculé directement à densité du dispositif
et supprime un lissage supplémentaire de composition à zoom ≤ 100 % lorsque la
densité du bitmap est celle du dispositif. Images candidates comparées à taille
physique égale avec interpolation automatique, composition directe et essais de
suréchantillonnage. Les canvas plafonnés et le haut zoom conservent leur chemin
d’affichage. Là où le raster coïncide avec la grille, l’effet peut être nul.

| Zone | Taille CSS et bitmap | Bords par encre, auto → retenu | Poppler / Firefox |
|---|---|---|---|
| Vectoriel 50 %, DPR 1 | 300×400 / 300×400 | 1,722 → 1,722 | 1,770 / 1,792 |
| Vectoriel 50 %, DPR 1,25 | 300×400 / 375×500 | 1,024 → 1,838 | 1,871 / — |
| Vectoriel 75 %, DPR 1,5 | 450×600 / 675×900 | 1,405 → 1,840 | 1,905 / — |
| Vectoriel 150 % puis 200 %, DPR 1 | 900×1 200 puis 1 200×1 600, CSS = bitmap | 1,695 et 1,457, chemin identique | 1,712 et 1,465 / 1,609 et 1,347 |
| D07 p15, 75 %, DPR 1,25 | Capture de la zone visible à sa taille native | 0,454 → 0,598 | — |

Ces rapports mesurent les contours et dépendent du placement subpixel. Le trait
à 50 % et DPR 1 reste à 103 de contraste dans l’éditeur contre 204 pour Poppler.
Le canvas Firefox donne 103 sur le même trait. Une campagne répétée donne des
rapports légèrement différents avec la même correction. La lisibilité réelle
et le fort zoom restent à comparer au poste. Le collecteur contrôle canvas,
couches et recalcul du DPR. Modes Continu, Page unique et Présentation essayés
sur témoins. 41 comparaisons Poppler sans remise à l’échelle après capture et
40 captures D07. Captures et métadonnées conservées localement sous
`.cache/m4/base`, `.cache/m4/final3`, `.cache/m4/real` et `.cache/m4/ff-*.png`.

Sur la dernière campagne, médiane de 107 ms pour le vectoriel, d’après la fin
du geste jusqu’à stabilisation. Sur 250 pages à 200 %, DPR 2 et cinq onglets,
179 ms, 30,90 Mio de canvas visibles et 775 Mio RSS Chromium. Le pic des canvas
sur la série atteint 40,01 Mio. Les temps de base et finaux proviennent de
passages distincts dans le conteneur. Le RSS comprend les processus Chromium
et ne représente pas uniquement le canvas. Ctrl+molette ancré vérifié avec IPC
simulée. Geste physique et WebView2/WSLg NOT_RUN.

### C à E · Export, OCR et formats

Les flèches utilisent `/Line`, `/LE` et une apparence, les fonds `/IC` et une
apparence remplie. Le masque ajoute une annotation visuelle et laisse le
texte source extractible. Le FreeText et le filigrane simple utilisent Courier
avec le sous-ensemble Latin-1 imprimable encodable en WinAnsi, et stockent
l’inscription Unicode dans `/Contents`. Les quatre orientations cardinales
restent couvertes. Le remplacement de texte, la signature dessinée et le
verrouillage d’AcroForm gardent leur portée initiale. La matrice répertorie les
fonctions toujours désactivées et les contrats qui manquent.

Les ressources binaires d’édition restent à raccorder au plan natif avec
contrôle de format, limites et cycle de vie (MIG-201). Le contrat d’apparence
sur lequel s’appuient les tampons ne couvre pas encore leurs réglages
indépendants de texte, date, contour et fond (MIG-204). Pour les liens ajoutés
et retouchés, il reste à valider la destination après déplacement et à
restreindre les actions externes (MIG-104). Pour la finalisation et
l’impression, il reste à qualifier le PDF final transmis au lecteur cible
avec les options destructrices explicites (MIG-106/108/304). Les masques ne
constituent pas une preuve de biffage et ne modifient pas les flux d’origine.


OCR éprouvé uniquement dans la campagne QA. Tesseract 5.3.0 et Leptonica
1.82.0 proviennent des paquets Debian 12. Les données `tessdata_fast` Debian
`eng` (4 113 088 octets) et `fra` (1 130 365 octets) portent la licence Apache
2.0, comme Tesseract. Leptonica utilise une licence de type BSD. Les modèles
sont fournis localement. Poppler produit le raster à 180 ppp, Tesseract produit
une couche texte seule et QPDF la superpose. Vérifications sur scan français,
90°, mixte, document de trois pages, langue inexistante et délai forcé. La
campagne compare les pixels avant/après, vérifie les mots, la position du
premier mot accentué, l’absence de relecture de la page numérique et les SHA
source. Le délai QA borne un processus de test, la charge de production et le
redressement robuste restent hors qualification. `with_ocr` du wrapper est
conditionné par la feature Tesseract, absente du profil. La compilation GNU
fixe `USE_TESSERACT=no` et MSVC exclut Tesseract/Leptonica. Prochaine décision
pour D après audit du packaging et des licences, choisir une liaison native
maintenable avec modèles hors ligne versionnés et annulation. Aucun OCR ni
processus Python dans l’application native.

La conversion lit le PDF source en mémoire et utilise le rendu ou les glyphes
de PDF.js avec les assets locaux. Le Core valide les données et le shell publie
un nouveau fichier relu. Annulation disponible pendant la lecture et le rendu,
ainsi qu’au dialogue. Les oracles ont rouvert les six sorties réelles avec
Python-docx, lxml, Pillow et zipfile. DOCX éditable de deux pages, accents et
saut de page contrôlés. DOCX visuel de deux sections avec une image 150 ppp par
page, non éditable. HTML échappé sans références externes, TXT UTF-8, PNG
multipage dans un ZIP et JPEG de la seule page 2 confirmés par leur contenu.
Les scans sont convertibles en image ou DOCX visuel. Une page sans texte
interrompt les formats textuels avec une erreur OCR explicite. L’aperçu et les
modifications non enregistrées de l’onglet restent en dehors de ce contrat.
Aucune nouvelle dépendance majeure. `crc32fast` 1.5.0, déjà verrouillée, devient
une dépendance directe pour vérifier les éléments des archives ZIP.

### Campagnes exécutées dans le conteneur

Debian 12 x86-64, Node 22.22.0, Rust 1.101.0, MuPDF 1.27.2 / mupdf-rs 0.8.0,
WebKitGTK 2.50.6 sur Xvfb et rendu logiciel. Python 3.12.16 côté QA, QPDF 11.3.0,
Poppler 22.12.0, pypdf 6.14.2, Pillow 13.0.0, python-docx 1.2.0 et lxml 6.1.1.
Premier `uv sync` hérité de l’environnement conteneur vers `/opt/venv`. Les
opérations suivantes ciblent explicitement `.cache/m4/venv`. Les preuves et
copies restent dans les répertoires ignorés.

| Commande ou campagne | Code et résultat | Preuve locale |
|---|---|---|
| `cargo test --workspace --locked --features native-mvp` | 0, 47 réussis | `.cache/m4/rustfinal.log`, `.cache/m4/core.4HIamQ/` |
| `cargo fmt --all -- --check`, `cargo clippy --workspace --locked --features native-mvp --all-targets -- -D warnings`, `cargo clippy --locked --features native-qa --bin pdf-studio-local -- -D warnings` | 0, 0, 0 | `.cache/m4/{fmt,clippy,clippyqa}.log` |
| `npm test -- --run --maxWorkers=3` dans `apps/web` | 0, 504 réussis dans 90 fichiers | `.cache/m4/vitest3.log` |
| `npm run lint`, `npm run typecheck:e2e`, `npm run build` dans `apps/web` | 0, 0, 0. Vite signale la taille de certains chunks. | `.cache/m4/{lint3,e2etype3,webbuild3}.log` |
| `python -B -m pytest -q tests/{test_conversion*,test_ocr*,test_export_organize,test_editor_export_profiles}.py` depuis le moteur historique | 0, 179 réussis, 16 ignorés par la suite | `.cache/m4/py3.log` |
| `playwright test -c e2e/native/playwright.config.ts` sous Vite en mode natif | 0, 5 réussis, Chromium et IPC simulée. La lecture radio inclut la copie de Tauri. | `.cache/m4/e2e-final.log` |
| `npm --prefix apps/desktop run native:smoke` | 0, deux builds et inspections MuPDF, vrai Tauri `PASS step=15` avec sélecteurs de fichiers instrumentés | `data/output/MIG-MVP-004/smoke-BP6NEG/result.log`, copies `data/output/MIG-MVP-002/desktop-XCIy3F/` |
| `npm --prefix apps/desktop run native:start` sous Xvfb | Démarrage normal confirmé. Code 124 après l’arrêt volontaire par `timeout 10`. | `.cache/m4/start-final.log` |
| `campaign.py` avec `--core` compilation courante, `--before` Core de la base et `--organize` | 0 pour D01–D11, 0 pour C01–C05 avec `--reference`. Référence historique aussi réexécutée sur D05–D11. | `.cache/m4/{public4,courts2}.jsonl`, `.cache/m4/reflog` et manifeste versionné |
| `display.mjs` avec `QA_COMPARE_SAMPLING=1`, `verify.py --display`, `firefox.py` | 0. Analyse des variantes et des captures natives. | `.cache/m4/final3/`, `.cache/m4/ff-verify.log` et CSV versionné |
| `ocr_probe.py .cache/m4/ocr-final` | 0, 6 pages, cas mixtes et erreurs | `.cache/m4/ocr-final.log` |
| Oracles autonomes MVP002/003/004 et contrôle SHA-256 des fichiers source de Tauri | 0 au total par script et empreintes inchangées | `.cache/m4/{v2,v3,vdesk,cardinal,visual,v4,conv}.log`, `.cache/m4/inputs.sha` |
| `ruff check` sur les scripts QA modifiés et `python3 -B docs/migration-native/check.py` | 0, 0 | Sortie des contrôles de session |

La campagne historique utilise OCRmyPDF 16.10.4 avec Ghostscript 10.03.1 et
pikepdf 9.11.0 dans la QA locale. Ghostscript 10.00.0 et pikepdf 10.19.0
échouaient respectivement sur `skip-text` et l’API `Pdf.check()`. Un premier
Vitest avait chargé PDF.js trop tôt dans un test de hook. L’import est différé
et la suite complète passe avec le correctif de cadrage de présentation.
Le conteneur utilise un environnement graphique isolé avec les chemins
WebKit/DBus des paquets extraits et une adaptation de lancement QA au Xvfb
local. Le parcours n’a pas utilisé Python dans le binaire. Les sélecteurs et le
choix de destination système sont instrumentés dans le binaire QA. Le test de
refus d’écrasement et la vérification des octets publiés sont effectifs.

Pour réexécuter les contrôles approfondis, `PDF_CORE_QA_DIR` désigne un
répertoire neuf de sorties dans le dépôt et `PDF_DESKTOP_QA_DIR` le parent de
`copy.pdf` affiché par le smoke. Avec les dépendances QA du conteneur, depuis
la racine exécuter les commandes suivantes.

```bash
D=experiments/migration-native
python -B "$D/MIG-MVP-002/verify.py" --source complex "$PDF_DESKTOP_QA_DIR/copy.pdf"
python -B "$D/MIG-MVP-003/verify.py" "$PDF_CORE_QA_DIR"
python -B "$D/MIG-MVP-003/verify.py" --desktop "$PDF_DESKTOP_QA_DIR/edited/copy.pdf"
python -B "$D/MIG-MVP-003/visual.py" "$PDF_CORE_QA_DIR" --desktop "$PDF_DESKTOP_QA_DIR/edited/copy.pdf"
python -B "$D/MIG-MVP-003-REWORK-003/verify.py" --cardinals "$PDF_CORE_QA_DIR/cardinal-text.pdf"
python -B "$D/MIG-MVP-004/verify.py" "$PDF_CORE_QA_DIR"
python -B "$D/MIG-MVP-004/conversions.py" "$PDF_DESKTOP_QA_DIR"
```

### Recette mainteneur

Après les [prérequis desktop](../../getting-started/DEVELOPMENT.md#prototype-desktop-natif)
et le premier `npm ci --prefix apps/web`, lancer une commande depuis la racine.
Elle affiche les étapes, le verdict et le dossier de preuve
`data/output/MIG-MVP-004/smoke-*/result.log`. Aucun oracle n’est requis.
La recette réelle de ce ticket est **NOT_RUN sous Windows** et **NOT_RUN sous WSLg**.

| Plateforme | Build et smoke | Lancement normal sans reconstruction |
|---|---|---|
| Windows · Developer PowerShell x64 avec MSVC et WebView2 | `npm.cmd --prefix apps/desktop run native:smoke` | `npm.cmd --prefix apps/desktop run native:start` |
| WSL · shell dans une session WSLg avec WebKitGTK 4.1 | `npm --prefix apps/desktop run native:smoke` | `npm --prefix apps/desktop run native:start` |

Copier la checklist une fois pour chaque poste. Compter 15–25 minutes hors
installation et build. Toutes les destinations doivent être neuves. Un lecteur
PDF distinct et un éditeur Word ou LibreOffice suffisent pour la recette.

- [ ] **M1 — PDF complexe (4 min)**. Ouvrir D07 du manifeste sous
  `data/input/recette-mvp4/p15.pdf`. Tourner sa première page et déplacer la
  deuxième. Exporter. Un lien interne doit atteindre la même section et les
  signets rester lisibles. Attendre le refus du retrait sur ce PDF balisé.
  Dans `experiments/migration-native/MIG-MVP-003/fixtures/workspace.pdf` retirer
  la page 3, tourner et déplacer l’une des deux pages restantes. Vérifier le
  champ `code` et le lien dans le lecteur indépendant.
- [ ] **M2 — Duplication et import (3 min)**. Dans le même `workspace.pdf`
  partir de l’original, dupliquer la page 3 et ajouter depuis l’onglet
  `experiments/migration-native/MIG-MVP-002/fixtures/complex.pdf` les pages 2 puis
  1 si proposées. Annuler puis rétablir. Vérifier l’ordre de la copie et les
  onglets source. Essayer de prendre une page annotée de `workspace.pdf` comme
  donneur et constater le refus sans changement du plan.
- [ ] **M3 — Zoom (4 min)**. Ouvrir `apps/web/e2e/fixtures/pdf-render-sharpness.pdf`
  dans les deux lecteurs. Aligner la largeur effective de page à 300, 450 et
  600 px à DPR 1 pour les zooms 50/75/100 % de l’éditeur. Ajuster Firefox à largeur
  équivalente et reproduire à fort zoom. Faire un Ctrl+molette à un point de
  la page et comparer les couches. Joindre deux captures à taille native si
  l’écart persiste. Pincement physique à noter séparément, NOT_RUN si absent.
- [ ] **M4 — Graphisme (3 min)**. Sur `experiments/migration-native/MIG-003/fixtures/geometry.pdf`
  ajouter une flèche, une forme remplie, un masque et le texte « Été ». Annuler,
  rétablir et rouvrir dans un autre lecteur. Le masque est visible et le texte
  d’origine reste récupérable. Biffage et tampons N/A pour ce prototype.
- [ ] **M5 — Conversion (3 min)**. Ouvrir `apps/web/e2e/fixtures/conversion-simple-text.pdf`.
  Exporter Word éditable, Word visuel ou TXT. Contrôler « été, élève, Noël » et
  la deuxième page. Le visuel comporte deux images et le texte éditable figure
  dans le mode correspondant. Avec `apps/web/e2e/fixtures/conversion-scan-french.pdf`,
  tester PNG et le refus de TXT si aucun texte n’est présent. OCR produit NOT_RUN.
- [ ] **M6 — Socle (3 min)**. Ouvrir `experiments/migration-native/MIG-MVP-003/fixtures/radio.pdf`,
  sélectionner B, demander le verrouillage pour l’export puis réouvrir la copie
  et vérifier que A est inaccessible en remplissage normal. Sur un autre onglet
  ajouter un texte tourné et une note, vérifier la demande de confirmation
  en fermant avant sauvegarde. Tester un nom accentué en choisissant une nouvelle
  copie.

### Suite recommandée et Git

1. Rejouer M1–M6 sur les deux postes et confirmer en priorité la netteté
   fractionnaire et le déplacement réel. Garder la preuve matérielle du pincement
   distincte. Un écart perceptible à taille égale appelle un correctif ciblé.
2. Étendre l’organisation aux graphes passifs encore refusés, aux arbres de
   destinations imbriqués et aux cas de formulaires indépendants. Exiger une
   conservation démontrée des relations avant de lever les restrictions.
3. Décider du profil OCR et de son installation hors ligne. Qualifier les
   heuristiques DOCX et les chemins avancés encore désactivés selon leurs
   tickets. GO avec réserves pour les travaux indépendants de MVP-005, sans
   fermer les écarts P0 ni lever la porte de distribution MIG-001.

Commits locaux de réalisation, dans l’ordre de la branche

- `456bcb7` réservation et contrôle documentaire
- `61daaac` relations explicites, libellés et duplication
- `83d15c3` greffe multipage et plan propriétaire
- `5c67c2c` netteté à faible zoom
- `7e92987` flèches, fonds, masques et texte accentué
- `7a2fb41` sonde OCR hors application
- `3137a24` formats de conversion et vérifications
- `27097aa` garde des historiques intersources
- `5a3fd3f` continuité des diapositives
- `bc090ef` destinations nommées
- `3fb7f27` smoke et résultats de campagne

HEAD de réalisation `3fb7f27d031803882a7ecf195e66eac9fcada467`.
Le commit documentaire suit ces commits. Arbre de travail vérifié après
livraison. Aucun push.
