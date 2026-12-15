# ARCH-002 — Contre-audit indépendant de la migration native

**Avis au mainteneur du 15 décembre 2026 · GO WITH CONDITIONS pour la préparation et les études.** La réalisation du produit reste à suspendre jusqu’aux preuves indiquées ci-dessous. Cet avis ne change aucun statut.

| Repère | Périmètre vérifié |
|---|---|
| Remise ARCH-001 | Branche `migration/python-to-native`, worktree `/workspace/.cache/arch-001`, HEAD `fab4e6c1f3ef6a4c433e6492dccb81e818aa6808` |
| Base applicative et `main` locale | `6f7ad881c9c6084d225e5a1d19b5435e306035b5`. Quatre commits d’avance, aucun en sens inverse, 102 fichiers ajoutés uniquement sous `docs/migration-native` et `experiments/migration-native` |
| Lecture | Dossier complet de la remise, cinq ADR, 70 cahiers des charges et leurs journaux, registre, graphe, contrôle, empreintes et huit fichiers d’expérience. Confrontation ciblée au code, aux tests, aux scripts, aux configurations de livraison et aux sources des deux archives 0.8.0 |
| Limites | Revue statique, recalculs sur données existantes et contrôles documentaires. Aucun prototype, build natif, essai installé, test applicatif relancé ou avis juridique. Aucune conclusion sur un éventuel delta distant |

**Convention.** **F** désigne un fait vérifié, **H** une hypothèse ou un risque à tester, **R** une recommandation soumise à arbitrage. Les numéros à trois chiffres abrègent les identifiants du [registre](TICKET_REGISTRY.md). Les lignes de code se rapportent au SHA de référence. **P** désigne [le moteur Python](../../services/pdf-engine/app), **W** [le frontend](../../apps/web/src), **D** [le projet Tauri](../../apps/desktop/src-tauri). Les chemins des archives sont relatifs à leur racine.

## 1. Synthèse exécutive

**F.** Le [mandat](ARCH-001_MISSION.md) fixe le produit desktop hors ligne, l’abandon du runtime Python distribué et la conservation de React, Tauri et PDF.js. Les cinq décisions détaillées restent proposées. Le registre porte `PLAN_APPROVAL_REQUIRED` et 70 lignes `BACKLOG`. L’inventaire des opérations est solide. Les preuves existantes mesurent surtout Python et le navigateur. Aucune ne démontre la parité du futur moteur.

**H.** La migration est plausible. Son coût dépend surtout de la préservation des objets PDF, de la maîtrise de la frontière C et des six sorties de conversion. Un PDF qui s’ouvre et ressemble à l’original peut avoir perdu ses liens, ses valeurs ou ses restrictions. Le gain de performance global reste inconnu.

**R.** Décider en trois temps.

1. Après accord humain sur le plan amendé, ouvrir les cinq études de départ décrites en §10. Conserver la possibilité de conclure à l’abandon d’une technologie.
2. Exiger une décision technique **avant 010, 011 ou 016 selon le périmètre touché**. Le G00 actuel intervient après la création du Core, de la façade, du worker et des premiers paquets. Garder G00 comme revue de leur intégration.
3. N’activer une combinaison de fonctions qu’après preuve sur son entrée réelle, jusqu’au fichier relu si elle écrit. Réserver le retrait à G08 et la décision de publication au mainteneur.

**F.** Les 103 arêtes et les 39 niveaux sont exacts. Six arêtes sont transitives. **H.** Une autre répartition des travaux permettrait de ramener la profondeur à 34, à périmètre de simulation constant. Ce résultat ne donne aucune durée. **R.** Traiter en premier les dépendances manquantes et les preuves impossibles à produire dans l’ordre actuel.

**Décisions à préparer.** Les [six blocages](#3-problèmes-bloquants) concernent la copie des objets PDF, la sûreté du C, les effets disque, le biffage, la construction sans sidecar historique et la supervision IPC. La [simulation](#7-propositions-damélioration-du-parallélisme) est reproductible. Les [amendements de tickets](#8-analyse-de-la-qualité-des-tickets), les [preuves de retrait](#94-conditions-de-retrait-définitif) et la [première vague](#10-première-vague-de-tickets-recommandée) peuvent être arbitrés séparément.

## 2. Points forts du programme

| F — élément vérifié | Appréciation et recommandation |
|---|---|
| L’[audit](AUDIT_CURRENT_STACK.md) relie 13 opérations à leurs clients. Le [tableau fonctionnel](FEATURE_PARITY.md) distingue 37 parcours et sept familles historiques. | **R.** Conserver les trois inventaires A, F et H. Un endpoint couvert ne garantit ni l’impression, ni la persistance, ni la composition multi-source. |
| Le [plan](MIGRATION_PLAN.md) garde la référence, choisit un seul moteur avant la requête et interdit le rejeu automatique. | **R.** Maintenir cette règle jusqu’à la réconciliation de chaque effet disque. Elle prévient notamment la double application d’éditions. |
| L’[architecture](TARGET_ARCHITECTURE.md) maintient l’historique dans React, le rendu dans PDF.js et les transformations hors de l’interface. Le [futur afficheur](FUTURE_RENDERER.md) a son propre mandat. | **R.** Préserver cette séparation pour attribuer les écarts de géométrie, de rendu et de mémoire au bon changement. |
| La [stratégie QA](TEST_STRATEGY.md) comprend témoins négatifs, lecteurs indépendants, ordre des couches, tests de panne et contrôle après écriture. 009 altère une valeur sans toucher son apparence. | **R.** Conserver ces contrôles contre les fautes communes aux deux versions de MuPDF. Généraliser cet exemple aux permissions et au biffage. |
| Le [protocole](AGENTS.md) sépare réservation, réalisation, revue et intégration. G08 exige sept preuves cumulatives et une requalification. | **R.** Garder ces décisions séparées, avec les SHA d’intégration et les empreintes des artefacts réellement testés. |

## 3. Problèmes bloquants

Chaque blocage concerne la décision indiquée. Les études indépendantes restent utiles. Les références R01 à R22 renvoient au [registre des risques](RISK_REGISTER.md).

### B1 — La greffe simple perd des objets de page · avant choix de l’adaptateur et G01

**F · R04, R11, R21.** Dans `mupdf` 0.8.0, `src/pdf/document.rs:425–463,1209–1234,1259–1320`, les trois options de copie valent vrai par défaut. La validation refuse leur désactivation sélective. `insert_pdf` et `duplicate_page` aboutissent à `mupdf_pdf_graft_page`. Dans `mupdf-sys`, `wrapper/pdf_document.c:271–284` délègue à [pdf_graft_page puis pdf_graft_mapped_page](https://raw.githubusercontent.com/ArtifexSoftware/mupdf/1.27.2/source/pdf/pdf-graft.c). La liste de neuf clés dans `mupdf/source/pdf/pdf-graft.c:235–246` inclut contenu, ressources, boîtes, rotation et UserUnit. **Elle omet /Annots et /Group.** Une nouvelle table de greffe est créée par appel à `pdf_graft_page`. Aucun transfert de l’arbre AcroForm par cette primitive.

**F.** [P/main.py](../../services/pdf-engine/app/main.py) aux lignes 1994–2016, 2418–2465 et 2610–2705 choisit entre clonage du catalogue et ajout des pages, applique valeurs, verrous, liens et couches, puis finalise. Le maintien des champs éditables exige aussi une rotation de plan nulle. Le cas directeur de [006](tickets/00-foundation/MIG-006-ouverture-composition-et-ecriture-mupdf-rs.md) demande de contrôler texte et lien. Dans `pdf-landscape-portrait.pdf`, j’ai compté quatre `/MediaBox`, aucun `/Contents`, `/Annots` ou `/CropBox` explicite. Le [générateur](../../scripts/generate-qa-pdfs.py) crée séparément les documents de liens et de formulaires.

**H.** Une comparaison sur pages vides peut réussir malgré la perte d’annotations, d’interactivité ou du groupe de transparence. La greffe page par page peut aussi multiplier les ressources partagées. La présence d’un objet dans la source suffit à créer un besoin de capacité, même sans edit explicite.

**R.** Étendre 003/006 aux fixtures `pdf-links-layout` et `pdf-acroform` et à une page synthétique combinant transparence, note, widget, lien interne et image partagée. Tester ordre original, extraction, A2/B1/A2, rotation relative et cible supprimée. Exiger un relevé avant/après des objets, des apparences et des destinations par occurrence, avec un deuxième lecteur. Séparer conservation du catalogue et reconstruction après réorganisation. Avant 010, démontrer une voie de copie complémentaire ou réviser l’adaptateur. À G01, interdire l’export natif de toute classe non qualifiée, même sur un plan « pages seules ». Un refus conservatoire pendant la transition reste une lacune de parité à G08.

### B2 — L’accès C prévu par ADR-001 n’est pas acquis · avant 010

**F · R02, R03.** [P/passwords.py](../../services/pdf-engine/app/passwords.py) distingue omission, chaîne vide, authentification propriétaire par masque `4` et ensemble des droits requis. Dans `mupdf/source/pdf/pdf-crypt.c:787–864`, les résultats utilisateur et propriétaire peuvent se combiner, et `pdf_needs_password` tente le mot de passe vide. Le wrapper `wrapper/document.c:48–50` réduit le résultat à un booléen. `PdfDocument::permissions` utilise `from_bits(...).unwrap_or_else(Permission::all)`. Les bits réservés du PDF dépassent le jeu de drapeaux Rust déclaré. Le résultat ne constitue pas une preuve d’autorisation.

**F.** Dans `mupdf`, `PdfDocument::as_raw` et `from_raw`, `Context::inner` et `context()` sont internes à la crate (`src/pdf/document.rs:561–574`, `src/context.rs:61–63,177–179`). Un adaptateur externe ne peut pas appeler ces accesseurs directement. Le [destructeur du writer](https://docs.rs/mupdf/0.8.0/src/mupdf/document_writer.rs.html) appelle `fz_close_document_writer`. De plus, `wrapper/pdf_document.c:271–283` invoque `pdf_count_pages` **avant** `TRY_CATCH_VOID`. Cette fonction peut lever une erreur sur compte invalide (`mupdf/source/pdf/pdf-page.c:47–64`). Dans `wrapper/context.c:67–82`, le chemin d’échec de l’enregistrement des gestionnaires détruit le contexte puis poursuit la configuration des callbacks.

**H.** Une extension externe improvisée pourrait exiger deux ouvertures ou une dépendance à la représentation privée des types. La sûreté du chemin nominal ne couvre pas les erreurs d’initialisation, de greffe ou de fermeture. Ces observations de source ne démontrent aucun crash exécuté.

**R.** Faire choisir à 006/008 une frontière réalisable pour chaque opération sensible. Deux options à comparer sont un correctif minimal versionné du wrapper, ou une opération C autonome possédant son contexte et ses objets, échangeant uniquement octets et résultats typés. Interdire la conversion par hypothèse de disposition mémoire. Un seul moteur lié et une seule chaîne de destruction par objet. Auditer les appels avant et après les macros, les callbacks et la fermeture explicite. Capturer les exceptions entièrement en C, documenter `keep/drop`, `fz_var` et les invariants de thread. Exiger sous instrumentation les échecs d’allocation, de fermeture et d’ouverture, ainsi que les cas utilisateur restreint, propriétaire, vide, NUL intérieur et limites UTF-8. Refaire le contrôle sur le chemin choisi pour OCR/DOCX avant son emploi.

### B3 — La publication doit être maîtrisée dès la coexistence · avant 011/012 puis 107

**F · R06, R07, R09, R12, R18.** [W/saving/exportPayload.ts](../../apps/web/src/saving/exportPayload.ts) ligne 196 transmet `saveToOutputDir` uniquement pour Export. [P/main.py](../../services/pdf-engine/app/main.py) lignes 3090–3149 peut publier cette copie par lien avant de retourner la réponse. [W/App.tsx](../../apps/web/src/App.tsx) lignes 5137–5201 attend ensuite les marqueurs et le dialogue. Une erreur peut être accompagnée du message « Aucun PDF biffé n’a été enregistré. ». Le traitement Python n’a pas de reçu interrogeable après perte de la réponse.

**F.** [D/src/lib.rs](../../apps/desktop/src-tauri/src/lib.rs) lignes 59–117, 187–242 et 782–885 réutilise un registre de chemins pour ouverture et destination. `save_pdf` accepte l’ID, `save_pdf_as` conditionne préservation et relecture à deux en-têtes de la vue. L’inscription de la destination peut échouer après remplacement. Le premier dialogue ne garantit pas à lui seul une autre identité physique. Le seuil de 25 Mio porte sur le PDF envoyé au shell.

**H.** Un export avec copie secondaire, suivi d’un refus de taille, d’une annulation du dialogue ou d’un accusé perdu, peut laisser un fichier déjà publié malgré le message affiché. Une nouvelle tentative peut créer une deuxième copie. Deux chemins distincts ou deux révisions d’un même chemin ne prouvent pas deux fichiers indépendants.

**R.** Dès 005/011, représenter deux effets séparés, chacun avec ID d’engagement, état, taille et empreinte. Pour le profil desktop historique, faire arbitrer soit une publication secondaire par le shell après calcul sans effet Python, soit un état explicite « copie secondaire inconnue » qui interdit toute répétition avant contrôle. Maintenir le contrat navigateur qualifié. Ne jamais annoncer une absence d’écriture sans preuve. Réserver à 107 la validation complète du protocole suivant.

| Moment | R — invariant et essai de levée |
|---|---|
| Autorisation | Distinguer jeton de lecture et autorisation d’écriture, liés à fenêtre, session et destination. Rejeter une source ouverte, un alias ou un remplacement externe non confirmé. Tester lien physique, lien symbolique, casse, extension ajustée et deux onglets ciblant le même fichier. |
| Préparation | Lier le résultat immuable au plan, à toutes les sources et révisions, aux ressources et au moteur. Vérifier le fichier temporaire privé voisin, son empreinte et la possibilité du remplacement. Injecter volume plein, verrou et annulation. Aucun original modifié. |
| Engagement | Enregistrer durablement l’intention minimale avant le remplacement, sérialiser par destination, revérifier l’identité au plus près de l’opération. Refuser les systèmes de fichiers dont les garanties sont insuffisantes. Synchroniser selon la plateforme et relire le résultat. |
| Reprise | Couper le shell avant et après remplacement, puis entre relecture et accusé. Réautoriser et rapprocher empreinte attendue, état antérieur et état courant. Si indéterminé, conserver `CommitUnknown`, bloquer le rejeu et informer. Ne solder que la révision sauvegardée. Aucun contenu ni secret dans le journal. |

**F · R12.** Dans `P/main.py:2372–2393`, la recherche de champs de signature, de signatures et de `/ByteRange` est conditionnée par la présence de tampons. **H.** Une autre réécriture peut invalider une signature sans déclencher ce refus. **R.** Décider en 100 des avertissements et refus pour chaque opération, avec signature factice validée extérieurement avant et après copie, champ vide, certification et paraphe visuel. L’absence de tampon ne suffit pas à autoriser une réécriture silencieuse.

### B4 — L’index, le biffage appliqué et sa preuve sont trois contrôles distincts · avant G04

**F · R04, R05, R10, R13.** `App.tsx:3908` construit des zones via [redactionEdits](../../apps/web/src/editing/redactionIndex.ts). Le chemin indexé réduit légèrement les bords horizontaux. A09 [vérifie](../../services/pdf-engine/app/redaction_geometry.py) une empreinte et élargit de 0,5 unité. Son client `prepareSearchRedactions` n’a pas d’appel produit retrouvé. [useRedactionIndex](../../apps/web/src/hooks/useRedactionIndex.ts) contrôle la cardinalité des pages et mémorise la base par `File`. Le flux historique se termine par EOF. La cible impose un terminal explicite. [P/redaction_forms.py](../../services/pdf-engine/app/redaction_forms.py) lignes 99–247 arrondit vers l’extérieur, ajoute un pixel de marge, masque avant JPEG, reconstruit toutes les pages et vérifie notamment les flux et pixels décodés.

**H.** Réussir 402 sur A09 peut laisser intacte une erreur de sélection du trajet A08 → UI → A10. Une preuve produite par le calculateur peut confirmer fidèlement un masque placé sur la mauvaise occurrence. 406 décrit un banc indépendant, sans préciser quel contrôle indépendant s’exécute dans le produit hors ligne.

**R.** Attribuer à 401/404/405 un essai du chemin UI réel avec texte ajouté, OCR mêlé, deux occurrences proches, marges du crop, rotation et page dupliquée. Vérifier l’ensemble exact des pages attendues, la passe `editedOnly`, la validité de l’index après changement de génération, les zones et la couverture des pixels. Pour chaque export, lier reçu, génération, requête, empreintes des entrées et du plan, mode, zones par occurrence et empreinte de sortie. Distinguer vérifications systématiques en production, recalcul du hash par le shell et contre-expertise QA hors MuPDF. Si un second parseur doit être distribué, décider de son coût et de sa licence avant 010. Une substitution, un terminal manquant ou une preuve incomplète interdit la publication.

### B5 — Il faut pouvoir construire et démarrer le profil natif avant le retrait · avant G00 et G07

**F · R01, R16, R17, R20.** [D/build.rs](../../apps/desktop/src-tauri/build.rs) échoue en release sans `binaries/pdf-engine-<triple>` non vide. Les [scripts npm](../../apps/desktop/package.json), [contrôles desktop](../../scripts/desktop-check.py), [build Linux](../../scripts/build-linux-desktop.sh), overrides Tauri et [recette installée](../../scripts/qualify-mvp-installed.cjs) dépendent du sidecar ou de son nom. [W/api/backend.ts](../../apps/web/src/api/backend.ts) rejette `ready` sans `baseUrl`. Le shell lance le service au démarrage. Le plan exige un produit natif seul en 709/801, avant la suppression par 802/803.

**H.** Exclure uniquement le sidecar de la liste des fichiers peut laisser le build ou l’interface inutilisable. Un fichier factice ou une adresse fictive masquerait la dépendance.

**R.** Rendre 011/012 responsables d’une disponibilité discriminée par profil, sans URL en natif. Confier explicitement à 015 les configurations de build, contrôles et lanceurs distincts pour coexistence et natif seul. Sur copie propre sans ancien binaire, construire, lancer la sonde sans socket PDF, vérifier le vrai processus et ses ressources, puis provoquer l’absence du worker. Garder le profil historique constructible séparément. 701–709 doivent ensuite démontrer la parité installée. 802 supprime les voies devenues inutiles après visa.


### B6 — Le protocole doit résister à une file saturée et à une vue non fiable · avant décision 007 et admission 012

**F · R08, R18, R22.** L’ouverture [binaire actuelle](../../apps/web/src/desktop/files.ts) accepte aussi un tableau d’octets en repli. Elle ne prouve pas l’absence de copies. [P/secure_export_worker.py](../../services/pdf-engine/app/secure_export_worker.py) joint en mémoire en-tête, sources et images, utilise `communicate` et lit le résultat entier. Les 160 Mio couvrent sources et images, hors plan. `PdfDocument::from_bytes` recopie l’entrée et `write_to_with_options` passe par un tampon complet avant `io::copy`. La fragmentation du transport ne borne donc pas à elle seule le pic du moteur.

**F.** La [capacité main](../../apps/desktop/src-tauri/capabilities/default.json) accorde `core:default`. `build.rs` appelle `tauri_build::build()`. Selon la [documentation Tauri](https://v2.tauri.app/security/capabilities/), les commandes applicatives enregistrées par `invoke_handler` sont par défaut accessibles à toutes les fenêtres et WebViews de l’application. La CSP autorise le loopback. `lib.rs:622–647` fournit un jeton sur Linux et `None` sur les autres plateformes. Il s’agit d’un constat de configuration, sans essai d’accès.

**H.** Un seul travail actif simplifie la propriété des objets mais un OCR long peut bloquer l’aperçu ou l’annulation. Deux pipes pleins, une vue suspendue ou un flot de diagnostics peuvent bloquer mutuellement calculateur et superviseur. Un worker sous le même compte conserve potentiellement les droits du compte.

**R.** Faire accepter ces garanties à 007/012 et les rejouer à 014/603.

- Isoler le calcul et la lecture de contrôle. Drainer en continu sorties et erreurs bornées, définir crédits par requête et par session, maximum d’octets en vol, quotas de file et délais distincts. Tester lecteur arrêté, saturation simultanée, annulation pendant un segment, pendant le calcul C et après résultat. Le shell doit rester réactif, émettre un seul état terminal et terminer l’arbre après le délai ratifié.
- Valider les plafonds locaux avant toute allocation ou négociation, y compris segments, plans, tailles décompressées, nombre d’objets et additions débordantes. Éprouver trame fractionnée, segments surnuméraires, doublon de clé, mauvaise séquence, ancien résultat après relance et version inconnue. Aucune commande ne peut publier des octets arbitraires de la vue sous un reçu antérieur.
- Restreindre explicitement les commandes par fenêtre et vérifier côté Rust l’appelant et les droits sur chaque ressource. Tester refus interfenêtre, handle révoqué et capacités manquantes. Limiter héritage des descripteurs, environnement, accès aux ressources et traces. Décider du risque résiduel sans confinement OS. En coexistence, isoler l’ancien service et empêcher son utilisation implicite.
- Après mort du worker, invalider génération, files et dérivés. Réenregistrer depuis les octets immuables encore détenus, jamais depuis un chemin qui a pu changer. Sinon demander une nouvelle ouverture, préserver le brouillon et les reçus disque. Tester qu’une opération sensible ne laisse aucune donnée récupérable par la requête suivante.

## 4. Problèmes non bloquants

Ces points n’empêchent pas les premières études. Les écarts de parité non résolus deviennent bloquants pour la capacité concernée et pour G08.

| F — constat | H — conséquence possible | R — correction proposée |
|---|---|---|
| F04 ne cite que PNG/JPEG. [W/images/imageDocument.ts](../../apps/web/src/images/imageDocument.ts) identifie puis normalise le WebP statique en PNG. [IMAGE-003](../../apps/web/e2e/specs/image-documents.spec.ts) accepte un WebP annoncé PNG. [P/image_documents.py](../../services/pdf-engine/app/image_documents.py) valide les octets. 105 C2 demande de refuser un « faux MIME ». | Une interprétation littérale casse un parcours testé. | Inscrire WebP dans F04 et distinguer format valide mal étiqueté, données invalides, WebP animé, EXIF WebP refusé et PNG normalisé dépassant 32 Mio. Garder la normalisation côté vue tant qu’aucun changement n’est approuvé. |
| Le registre contient 58 P0, 11 P1, un P2, 59 L, 11 M et aucun XL. Les 70 tickets sont de risque élevé ou critique, à parts égales. | Les tailles et priorités départagent peu les réservations. Même 602, seul P2, est un passage obligé de 603. | Conserver la criticité d’intégrité. Classer aussi par incertitude levée, responsable, preuve autonome, matériel et verrou. Distinguer traces indispensables et panneau de confort. |
| La [référence de mesure](BENCHMARKS.md) est limitée à un hôte. Les profils historiques système et embarqué ont des résultats différents. Les mesures Node versionnées ne gardent que les médianes. | Une comparaison avec des séries, caches ou processus différents peut suggérer un gain artificiel. | Conserver les échantillons et paramètres bruts par campagne, fixer l’instabilité maximale admissible avant A/B et séparer chaque profil. Voir §9. |
| Les rôles du registre de risques ne sont pas nominatifs. Le contrôle global des liens échoue déjà sur deux références historiques à `RELEASE_006.md`. | Décision sans responsable ou blocage indéfini du profil DOC malgré un delta sain. | Désigner pour chaque risque un responsable, une échéance de revue et une preuve de levée. Fixer la règle DOC pour ces deux écarts avec le mainteneur, conserver le code 1 et bloquer toute nouvelle erreur. |

## 5. Analyse des ADR

Tous sont **PROPOSED**. Les recommandations portent sur les preuves nécessaires à leur décision. Aucune ne vaut ratification.

| Décision | F — confrontation au dépôt | H — réserve | R — arbitrage demandé |
|---|---|---|---|
| [ADR-001 · Core](adr/ADR-001-core.md) | La chaîne pypdf puis fitz assure des rôles différents. La version 0.8.0 embarque des sources C 1.27.2. B1 et B2 montrent des limites concrètes. | Un wrapper unique peut ne pas suffire. Une autre bibliothèque augmente aussi la surface de maintenance. | Garder le domaine Rust privé, `publish=false`, sans Tauri. Fixer avant 010 la liste des opérations sûres, celles entièrement détenues en C, le coût des correctifs et les motifs d’abandon. Réexaminer sur chaque mise à jour ou défaut de sécurité. |
| [ADR-002 · processus](adr/ADR-002-processus.md) | Le traitement sécurisé actuel est jetable. Le pilote d’ouverture ne traverse pas un moteur PDF Rust. | Un worker persistant peut réduire le démarrage et retenir des ressources ou mélanger des sessions. | Préférer provisoirement le worker à un calcul actif. Comparer jetable, persistant et bibliothèque sur calcul réel. Mesurer aussi la latence d’une lecture derrière OCR. Prévoir recyclage après anomalie ou session sensible. Une option en processus doit justifier la perte d’isolation. |
| [ADR-003 · contrat](adr/ADR-003-contrats.md) | Versions de plan, numérotations et révisions diffèrent. A08 est progressif et A10 peut écrire. Les caches de `pdf/nativeText.ts` et `useRedactionIndex.ts` sont indexés principalement par `File`. | Le choix correct par requête n’empêche pas un aperçu ancien de servir à un export d’un autre moteur. | Versionner séparément IPC, plan et identité d’extraction. Invalider les dérivés sur changement de build, génération, fonte ou édition. Geler les capacités pour toutes les sources, objets importés inclus. Tester alternance volontaire puis panne, sans nouvelle exécution automatique. |
| [ADR-004 · intégrité](adr/ADR-004-integrite.md) | Un fichier validé en mémoire peut avoir une destination incertaine. Les chemins A10, impression, OCR et conversion ont des effets différents. | Confondre calcul, livraison et enregistrement validé peut solder un brouillon ou attribuer une preuve au mauvais fichier. | Appliquer B3/B4 et attribuer un propriétaire au contrat de livraison non PDF. Distinguer copie sécurisée, masque, impression et signature. Geler les combinaisons à risque jusqu’au visa indépendant. |
| [ADR-005 · distribution](adr/ADR-005-distribution.md) | Les workflows actuels ne qualifient pas trois installateurs. Le profil sans Python dépend de travaux antérieurs à 802. | Les options du lock ne décrivent pas exactement ce qui est compilé et livré. | Fixer les triples et profils dès 001/002, construire tôt en 015, réconcilier fichiers et sources en 704, recommencer sur les octets nettoyés en 809 puis sur la candidate en 902. |

### Vérification des sources, de la construction et des droits

**F.** Les SHA-256 recalculés des archives [mupdf 0.8.0](https://static.crates.io/crates/mupdf/mupdf-0.8.0.crate) et [mupdf-sys 0.8.0](https://static.crates.io/crates/mupdf-sys/mupdf-sys-0.8.0.crate) concordent avec les deux valeurs de [NATIVE_API](NATIVE_API.md). Les 139 et 110 fichiers respectivement disponibles dans les extractions locales concordent avec les entrées correspondantes. Inspection complémentaire directement dans l’archive sys. La version a été lue dans `mupdf/include/mupdf/fitz/version.h` de l’archive sys. Aucun artefact lié n’a été inspecté.

| F — repère exact dans les sources | H — risque et R — preuve requise |
|---|---|
| Le `Cargo.toml.orig` de la crate `mupdf` active notamment JS, fontes système, Base14, OCR et DOCX par défaut. Dans sys, `build.rs:49–70,125–210` copie et modifie `font.c` et `store.c` avant compilation. Certains écarts ne produisent qu’un avertissement. | **H.** Deux builds de version identique peuvent différer en repli de fontes et libération du cache. **R.** Partir d’options minimales explicites, contrôler les fonctions nécessaires, les patches réellement appliqués et les hashes après transformation. Traiter un patch attendu absent comme anomalie bloquante. |
| `build.rs:379–423` réserve `make_bool` à Make. `msbuild.rs:17–119` modifie aussi géométrie et projet de ressources, sélectionne Win32/x64 et émet `dylib`. Le projet `mupdf/platform/win32/libmupdf.vcxproj` déclare `StaticLibrary`, `HAVE_TESSERACT`, `HAVE_LEPTONICA` et `MultiThreadedDLL` en Release x64, avec références à Tesseract et Extract. | **H.** Désactiver une feature Cargo ne démontre ni l’absence d’un composant ni le mode de liaison réel. **R.** Comparer compilation, objets, carte de liens, imports et modules chargés par triple. Vérifier CRT, JS effectivement inactif, libclang/bindgen, SDK, version Rust, C++ et recherche des bibliothèques sur machine propre. |
| `mupdf/Makethird:344–365` contient des règles conditionnelles Python de génération des modèles Extract. Les sources générées existent dans l’archive. Les scripts de livraison actuels emploient également Python. | **H.** Un build réussi sur poste équipé peut cacher un générateur requis. **R.** Qualifier séparément reconstruction à froid depuis sources préparées hors ligne, dépendances de build approuvées, outillage QA et absence de Python à l’installation et à l’exécution. Journaliser les processus invoqués. Ne pas conclure à une dépendance runtime sur la seule présence d’une recette. |
| [Configuration Windows](../../apps/desktop/src-tauri/tauri.conf.json) avec `downloadBootstrapper`, Linux de distribution sur Ubuntu 22.04 amd64, CI desktop sur [Ubuntu 24.04](../../.github/workflows/desktop.yml). 703 fixe tardivement les CPU macOS. | **H.** Les essais 006, 014 et 015 pourraient viser des plateformes différentes. **R.** Arrêter préalablement versions minimales, CPU, accès machines, installation hors ligne sur Windows sans WebView2 préinstallé, dépendances DEB/portail, AppImage si retenue, signature du worker macOS, rpaths et test Finder/Gatekeeper. Si le [pilote embarqué](https://v2.tauri.app/develop/tests/webdriver/) est retenu en QA, contrôler séparément son absence du bundle final. |

**F · R01.** Le dépôt fournit [l’AGPLv3](../../LICENSE), l’override Linux indique `AGPL-3.0-only` et les manifests Rust étudiés indiquent `AGPL-3.0`. [Artifex](https://artifex.com/licensing) présente les voies AGPL et commerciale et formule une préférence pour la ligne producteur. La copie biffée actuelle exige l’absence de `/Info`.

**H.** La séparation par processus, une licence commerciale portant sur le moteur ou la publication d’un dépôt isolé ne suffisent pas à établir les droits de tous les composants. **R.** Suivre [LICENSE_REVIEW](LICENSE_REVIEW.md) en deux étapes. Avant intégration, faire examiner choix de version, auteurs du wrapper, moteur modifié, Extract, OCR, langues, codecs, fontes et droits d’incorporation. Avant diffusion, rattacher chaque hash à ses notices, sources correspondantes, instructions, exceptions système, redistribuables et responsable du visa. Arbitrer explicitement les métadonnées sans réintroduire de données sources dans une copie expurgée. Une inconnue ouverte bloque le composant ou le paquet concerné.

## 6. Analyse du graphe des dépendances

**F.** J’ai relu les dépendances des fiches et recalculé le graphe à partir des lignes du registre indépendamment de [check.py](check.py). Les rangs concordent avec [DEPENDENCIES](DEPENDENCIES.md). Les cinq racines sont 001–005. Les 69 sommets autres que 909 sont tous ses ancêtres. Le graphe est acyclique. Aucun des binômes proposés dans les fiches n’est ordonné par un chemin obligatoire dans le graphe initial.

| Mesure vérifiée | Résultat et interprétation |
|---|---|
| Sommets, arêtes, profondeur | 70, 103, 39 en comptant les sommets du chemin, soit 38 transitions |
| Arêtes reçues par lot 00 à 09 | 31, 16, 8, 6, 11, 12, 5, 7, 4, 3. Total 103 |
| Répartition des 39 rangs au plus tôt | 20 avec un seul ticket, 12 avec deux, 3 avec trois, 3 avec quatre, 1 avec cinq |
| Chemins de longueur maximale | 1 152 chemins de 39 sommets. 50 tickets appartiennent à au moins un tel chemin en pondération unitaire. Accélérer une seule branche peut laisser la profondeur intacte. |
| Parallélisme théorique | 216 paires sans ordre imposé sur 2 415. Largeur maximale 7 par couplage biparti sur la fermeture transitive. Exemple d’antichaîne dans le graphe actuel, 002, 004, 007, 008, 009, 017, 018. Les rangs au plus tôt culminent à cinq. |
| Réduction transitive | 97 arêtes nécessaires pour conserver exactement le même ordre partiel. Les six autres ne changent aucun rang. |

**F.** Les six arêtes suivantes disposent d’un autre chemin obligatoire.

| Arête directe | Autre chemin déjà imposé |
|---|---|
| 005 → 010 et 005 → 011 | Passage par 009 |
| 001 → 015 | 001 → 006 → 008 → 010 → 012 → 015 |
| 017 → 401 et 017 → 501 | 017 → 019 → 101 → 103 → 106 → 107 → 109 → 501, puis 501 → 401 |
| 018 → 505 | 018 → 019 → 101 → 103 → 106 → 107 → 109 → 501 → 502 → 505 |

**R.** Distinguer « consomme cette preuve » et « attend l’intégration de ce ticket ». Conserver les six références de preuve. N’enlever une arête de planification qu’après recalcul et contrôle des prérequis. Une réduction transitive ne découvre pas les contraintes métier manquantes.

### Justification des contraintes par lot

La colonne centrale regroupe les 103 arêtes selon le lot du ticket qui en dépend. La dernière indique celles à conserver ou à réexaminer. Une porte d’intégration peut rester justifiée même quand ses études sont parallélisables.

| Lot | F — dépendances actuelles | R — examen de nécessité |
|---|---|---|
| 00 | Droits et corpus avant moteur, schéma avant IPC, comparateur avant Core et façade, supervision et CI avant WebView et assemblage, cinq entrées de 019. | Garder ces preuves. Ajouter la référence 002 à la décision 007. Distinguer l’accord sur les choix du contrôle intégré de 019. Les bancs 017/018 attendent légitimement le build 006. |
| 01 | 101 et 102 après 019, composition et images après sources et géométrie, liens et finalisation après composition, Save et compression après finalisation. 109 réunit cinq résultats. | Garder la convergence. Le protocole de destination peut être conçu sur artefact synthétique plus tôt. Conserver 106 avant sa validation. Rendre la politique 100 opposable à toute écriture dès 109, y compris si aucun tampon n’est ajouté. |
| 02 | Assets et texte alimentent les tampons, puis le pavage. Tracés et pavage convergent en 209. | Conserver le réemploi des métriques et le contrôle de l’ordre. Distinguer l’assemblage du code de sa revue. |
| 03 | 209 précède 301 et 302. 302 précède 303. 301 et 303 alimentent 304 puis 309. | L’apparence finale demande les deux branches. La lecture des widgets n’a pas besoin d’attendre le pavage des filigranes. |
| 04 | 309 précède l’index et les spans. 501 fournit l’OCR. 401 nourrit 402 et 404. Les deux précèdent 405 puis la double revue. | Avancer extraction et index sur interfaces stables. Exiger G03 avant composition sécurisée et garder 405 → 406 → 409, même si A09 n’est pas le parcours UI courant. |
| 05 | 109 → 501 → 502, trois branches de conversion, 505 → 506, jonction avec 409 en 509. | Partager la reconnaissance. La dépendance du DOCX éditable au visuel provient du conteneur commun. Séparer ce dernier si le writer choisi le permet. Maintenir les essais croisés en 509. |
| 06 | 509 bloque 601 et 602, puis 603 et 609. | Les limites minimales et traces de mesure sont nécessaires dès 012. Réserver les essais sur toutes les capacités à la convergence de 603. |
| 07 | 609 précède les trois installations, qui convergent en 704 puis 709. | Garder la qualification finale sur le même état du produit. Avancer les essais de toolchain, de signature et d’installation en 015. |
| 08 | 709 → 801 → 802 → 803 → 809. | Conserver cet ordre strict. Préparer l’isolation de la référence avant 801, sans retirer le secours. |
| 09 | 809 → 901 → 902 → 909. | Autoriser rédaction et campagne en parallèle si les guides n’entrent pas dans le paquet. Exiger les deux preuves avant 909. |

## 7. Propositions d’amélioration du parallélisme

**H.** Simulation cumulative sur les **mêmes 70 sommets**, durées unitaires, ressources illimitées. Les chiffres mesurent uniquement l’ordre proposé. Aucune modification du registre. Les scissions suggérées au §8 sont hors simulation.

| Étape | R — modification hypothétique des parents directs | Arêtes | Niveaux | Garde-fou indispensable |
|---|---|---:|---:|---|
| Base | Aucun changement | 103 | 39 | Rangs actuels |
| A | Ajouter 002 à 007, conserver 005 | 104 | 39 | Trancher l’IPC sur un budget comparable. Un essai de transport seul peut être préparé plus tôt. |
| B | Remplacer 209 par 109 pour 302 | 104 | 38 | 302 en lecture et 303 dans son module dédié. Maintenir 209 → 301 et la jonction 301 + 303 avant 304. |
| C | Pour 401 remplacer 309 par 209, garder 017 et 501. Pour 403 remplacer 309 par 203. Ajouter 309 à 405. | 105 | 36 | Geler fontes et extraction. 404 reste en profil de test. G03, 402 et 404 tous requis avant 405. |
| D | Pour 601 remplacer 509 par 109. Pour 602 remplacer 509 par 019. Ajouter 509 à 603. | 106 | 35 | Bornes de base dans 012. Rejouer pression, confidentialité des traces, pannes et mémoire sur le produit complet en 603/609. |
| E | Remplacer 901 par 809 pour 902. Ajouter 901 à 909 en conservant 902. | 107 | 34 | Figer le même arbre produit. Si un guide est embarqué ou modifie les entrées de build, rétablir l’ordre ou reconstruire et rejouer. |

**F sur le modèle.** Après E, les rangs de 019, 109, 209, 309, 409, 509, 609, 709, 801, 809 et 909 deviennent 7, 12, 16, 19, 22, 23, 25, 28, 29, 32 et 34. Chaque revue conserve tous ses ancêtres initiaux. Le pic au plus tôt passe à six tickets. **H.** Les modifications simultanées du répartiteur, du lock ou d’App.tsx, une machine unique ou la durée réelle de 506 peuvent absorber ce gain.

**R.** Commencer par A et B. N’adopter C à E qu’après démonstration de modules autonomes et disponibilité de relecteurs. Aucun lot aval ne doit ouvrir une capacité avant sa porte. Garder un seul intégrateur pour les interfaces communes. Recalculer sur les tickets effectivement amendés puis estimer les durées à partir des premières intégrations.

<details>
<summary>Reproduire les rangs, chemins, redondances et variantes avec Python standard depuis la racine du worktree</summary>

```python
from pathlib import Path
import re

rows = Path("docs/migration-native/TICKET_REGISTRY.md").read_text().splitlines()
g = {}
for row in rows:
    if row.startswith("| [MIG-"):
        fields = row.strip("|").split("|")
        g[fields[0].strip()[5:8]] = set(re.findall(r"MIG-([0-9]{3})", fields[5]))

def measure():
    rank, paths, ancestors = {}, {}, {}
    while len(rank) < len(g):
        ready = [v for v in g if v not in rank and g[v] <= rank.keys()]
        assert ready, "cycle ou parent absent"
        for v in ready:
            top = max((rank[p] for p in g[v]), default=0)
            rank[v] = top + 1
            paths[v] = sum(paths[p] for p in g[v] if rank[p] == top) or 1
            ancestors[v] = g[v].union(*(ancestors[p] for p in g[v]))
    redundant = [(p, v) for v in g for p in g[v]
                 if any(p in ancestors[q] for q in g[v])]
    assert len(ancestors["909"]) == len(g) - 1
    print(len(g), sum(map(len, g.values())), rank["909"], paths["909"], sorted(redundant))
    if len(g) == 70 and sum(map(len, g.values())) == 103:
        tail = {}
        for v in reversed(rank):
            tail[v] = 1 + max((tail[w] for w in g if v in g[w]), default=0)
        critical = sum(rank[v] + tail[v] - 1 == rank["909"] for v in g)
        pairs = len(g) * (len(g) - 1) // 2 - sum(map(len, ancestors.values()))
        match = {}

        def augment(v, seen):
            for p in ancestors[v]:
                if p in seen:
                    continue
                seen.add(p)
                if p not in match or augment(match[p], seen):
                    match[p] = v
                    return True
            return False

        width = len(g) - sum(augment(v, set()) for v in g)
        print(critical, pairs, width)
    return ancestors

initial = measure()
gates = "019 109 209 309 409 509 609 709 801 809 909".split()
for changes in [
    {"007": "005 002"},
    {"302": "109"},
    {"401": "209 017 501", "403": "203", "405": "309 402 404"},
    {"601": "109", "602": "019", "603": "509 601 602"},
    {"902": "809", "909": "901 902"},
]:
    g.update({v: set(parents.split()) for v, parents in changes.items()})
    current = measure()
    assert all(initial[v] <= current[v] for v in gates)
```

</details>


## 8. Analyse de la qualité des tickets

**F.** Les 70 fiches ont 17 rubriques, un cas directeur et deux ou trois critères numérotés (29 et 41 fiches respectivement). Aucun journal d’exécution rempli. Le §9 est identique dans les 70 fiches. 27 emploient exactement la même prescription de tests au §11, de la comparaison Python à la WebView et aux performances. L’inspection des noms de fichiers du §1 retrouve bien les références dans le dépôt. La présence d’un nom ou d’une rubrique ne prouve pas que le contrat soit réalisable.

**H.** Le programme est bien découpé par domaine. Plusieurs tickets restent trop larges pour qu’un agent puisse en prouver seul l’achèvement. Une revue censée intégrer du code et en juger les résultats concentre deux responsabilités. Les cases génériques permettent des interprétations divergentes de la réussite.

### Dépendances implicites et critères à amender

| Tickets | F — tension constatée | R — condition d’acceptation proposée |
|---|---|---|
| 002, 004, 011, 014, 015 | DESK demande un pilote à livrer par 014 et un binaire installé. 002 prévoit une instrumentation historique, 014 cible des binaires de test mais demande aussi une association OS. Le paquet 015 est au même rang. | Définir trois preuves successives. Avant 014, parcours historique instrumenté avec limites. En 014, challenge provenant du shell sur un binaire de test identifié. En 015/019, association et lancement du paquet installé. Si l’association exige l’installateur, déplacer cet essai à la jonction. |
| 005, 009, 010, 012 | 009 utilise explicitement un adaptateur de test, 010 une sonde CLI et le profil HARNESS général demande le protocole réel du worker 012. | Distinguer qualification du comparateur par mutations en 009, comparaison du Core en 010, puis parité du même manifeste transporté par le vrai worker en 012/014. Aucun succès de double compté comme IPC réel. Exiger régénération TS et Rust déterministe sur le même schéma. |
| 006, 008, 017, 018 | Les writers peuvent être essayés en parallèle de leur audit FFI. 008 réunit authentification, fermeture, widgets et JPEG. | Scinder la preuve de sûreté commune et les preuves par primitive. Garder les essais isolés. Avant d’accepter un writer, exiger un échec de fermeture propagé sans artefact valide. Aucun emprunt de pointeur privé. |
| 010, 011, 012, 013 | 010 exclut la GUI, mais hérite de critères React. 012 réunit supervision, trames, file, annulation et sélection. 013 exige des runners réels. | Livrer séparément contrat et tests de protocole, gestion de processus, puis intégration de la façade. Chaque étape doit avoir une commande et une faute témoin. En 013 identifier un runner autorisé et sa preuve de déclenchement. Une répétition locale ne qualifie pas un workflow hébergé. |
| 016, 019 | 016 peut modifier la référence historique après 002, 009 et 011. H1 et H2 portent sur les exports filigrané et biffé, H3 et H4 sur leur présentation. Les signalements ne sont pas tous reproduits. | Un correctif par cause confirmée et approuvée. Geler les deux SHA historiques, conserver la trace rouge, recalculer les oracles et budgets affectés avant 019. Une clôture sans reproduction exige la matrice réellement tentée. |
| 100, 101, 107, 501 | Le cas directeur de 101 demande un OCR alors que 501 descend de 109, lui-même dépendant de 101. 100 est classé QA et formalise une politique sans propriétaire explicite de tous les refus. | En 101 vérifier la transmission `sessionOnly` avec le profil historique autorisé et le refus sans capacité. Rejouer le parcours natif en 501/509. N’ajouter aucune arête 501 → 101. Affecter à 106/107 le contrôle effectif de la politique 100 avant écriture. |
| 201–209, 301–309, 401–409, 501–509 | Les fiches de modules demandent des essais UI et disque avant l’assemblage complet. 209 et 509 raccordent aussi des capacités. 405 précède le visa de 406. | Définir les points d’injection réservés au profil de test. Séparer commit d’assemblage et revue indépendante. Le banc de 406 doit pouvoir examiner une sortie de quarantaine sans ouvrir la fonction aux utilisateurs. |
| 505, 506 | Le conteneur OOXML, les deux modes, les sections, les tableaux et les heuristiques ne se vérifient pas de la même façon. | Isoler le conteneur si partagé, puis le flux éditable, les tableaux, les en-têtes et les couvertures. Exiger une modification réelle enregistrée et rouverte, et un contrôle de l’ordre des paragraphes. |
| 601–609, 701–709, 801–809, 901–909 | Plusieurs campagnes « complètes » portent sur des binaires différents. Les contrôles de 802 doivent déjà fonctionner avant le nettoyage CI de 803. | Identifier par profil et hash ce qui est reconstruit, inspecté et rejoué. Préparer les contrôles de présence interdite en 015/704. 803 les rend permanents. La dernière qualification couvre les fichiers réellement proposés. |

**R.** Conserver les ID, rattacher les modifications aux amendements du §15 et créer des IDs uniquement après décision de scission. Pour chaque critère, enregistrer entrée et version, préconditions, action ou panne, observation positive, observation interdite, oracle indépendant, tolérance, plateforme, commande, résultat et hash. Exemple pour 107, couper l’accusé après remplacement de la révision 8, saisir la révision 9, puis redémarrer. Attendre une seule copie au hash de 8, l’original intact, une réconciliation sans nouvelle écriture et la révision 9 signalée comme non enregistrée si le brouillon est encore disponible. Ne pas promettre la récupération après crash d’une session volontairement non persistée.

### Couverture fonctionnelle confrontée au produit

**F.** Le relevé indépendant des décorateurs et des inclusions de routeurs retrouve un GET et douze POST. Le parcours du [lock uv](../../services/pdf-engine/uv.lock) retrouve 23 dépendances de production en incluant les options de la fermeture décrite, cinq de développement et le projet. Les modèles et binaires externes restent hors de ce décompte. Les quatre routes de documentation FastAPI ne constituent pas des fonctions d’édition identifiées. Chaque A01–A13 a un destinataire. Les réserves ci-dessous portent sur la sémantique.

| Périmètre | F — comportement vérifié | R — preuve complémentaire et responsable |
|---|---|---|
| A01, F01–F02, F37 | État du service, ouverture binaire et file de seconde instance sont distincts. Le démarrage de la vue attend la disponibilité. | 011/012/014, tester association pendant démarrage, lot mixte avec erreur, redémarrage, mauvaise génération, une seule ouverture et aucun ancien enfant. |
| A02, F03, F09 | Déchiffrement limité à 100 Mio et 500 pages. Les sources desktop et temporaires sont exclues de la restauration de documents. | 101/109/501, vérifier droits, travail temporaire, dérivés OCR, collage, caches, fermeture et absence de restauration. Distinguer sauvegarde explicitement autorisée et persistance automatique. |
| A03, F04 | 1 à 250 images, 32 Mio par image, 192 Mio au total, 20 000 pixels par axe, 40 Mpx par image et 128 Mpx cumulés. Conversion WebP côté client. | 105, comparer rotation EXIF, miroir puis crop, alpha binaire, fond, tailles physiques et budgets avant décodage. Ne pas confondre ces seuils avec ceux des assets A10. |
| A04, A05, A13, F14–F15 | `P/main.py:981–1006,1518–1571` inclut indices, texte normalisé, fonte, taille et boîte à trois décimales dans l’empreinte. Le contrôle ultérieur de la boîte tolère une unité. | 203/403/404, charger une ancienne session sur les mêmes octets. Vérifier l’empreinte avant la tolérance géométrique, le conflit sans substitution de voisin, la validation de fonte, l’aperçu 2×, le PDF et l’index actualisé. |
| A06–A07, F21–F23 | Valeur héritée, apparence, drapeaux et marqueurs de commentaires suivent des chemins distincts. | 301–309, comparer `/V`, `/AS`, `/AP`, `/Ff` et parents, quatre combinaisons de bake avec et sans AES, note cachée, impression et refus après rotation ou fusion incompatible. |
| A08–A09, F07, F24–F25 | Index de 100 Mio et 2 000 pages, erreurs OCR par page, passe éditée. A09 limite les sélections à 2 000 et peut refuser un texte ambigu. | 401–406, tester B4, plages UTF-16, NFC, ligatures, identité des lignes, fin après une page entière mais avant la dernière, codes 409/422. Préserver le client A09 même sans appel UI identifié. |
| A10, F10–F13, F16–F20 | Les édits suivent la paire source/page sur chaque occurrence. Les liens appliquent leurs propres règles. Les tampons passent par un contrôle de signatures sur les sources. | 100/103/104/201–209, tester cibles absentes et répétées, ordre d’occlusion, ressources partagées, signets, groupe de filigranes, distinction paraphe, champ vide, signature et certification. |
| A10, F26–F29 | [P/export_options.py](../../services/pdf-engine/app/export_options.py) distingue options absentes et profil explicite, compression par plus grand usage, AES et réouverture. [W/App.tsx](../../apps/web/src/App.tsx) sépare impression, export, Save et Save As. | 106–109/309, vérifier 25 Mio ± 1 octet, avertissements `expanded/partial` par objet, droits et mots de passe jusqu’à 40 octets UTF-8, profils 225→180 et 125→100 DPI, H5, copies et impression Windows H6. |
| A11, F30 | [P/ocr_worker.py](../../services/pdf-engine/app/ocr_worker.py) traite à 200 DPI, limite à 40 Mpx, neutralise puis restitue la rotation PDF. Le redressement automatique est indisponible dans la voie embarquée. | 017/501, ratifier séparément le sort du deskew système, vérifier versions et hashes des modèles, rotation des pixels, pages mixtes, qualité et coordonnées. Tester panne de modèle sans repli PATH. |
| A12, F31–F35 | [P/conversion/service.py](../../services/pdf-engine/app/conversion/service.py) sélectionne les pages avant détection. Une page sélectionnée ayant moins de huit caractères alphanumériques déclenche l’OCR auto, mais le worker embarqué `skip-text` conserve une page dès qu’elle contient du texte non blanc. Le délai de 180 s est celui du convertisseur et la limite de sortie vaut 200 Mio. | 502–509, tester 0, 1, 7 et 8 caractères et la couche effectivement obtenue. Vérifier noms NFC/réservés, pages, étapes, avertissements, TXT, HTML inerte, PNG/JPEG, ordre et CRC du ZIP, deux modes DOCX. |
| Hors HTTP, F05–F06, F08–F09, F36 | PDF.js, calques, historique, préférences et IndexedDB restent actifs. `App.tsx:1817–1850` filtre les edits d’une source étrangère aux liens et biffages, tandis que `exportPayload.ts:133–144` rassemble les edits exportables des sources requises. | 004/016/109/209/409/902, comparer écran, présentation, swap, impression et réouverture d’une page importée. Vérifier focus, FR/EN, zoom, DPR, annulation, undo, quota et restauration v1/v2. Cet indice H3 ne démontre pas à lui seul un défaut reproduit. |

**F · R14, R15.** [W/useDocumentProcessing](../../apps/web/src/hooks/useDocumentProcessing.ts) traite le `File` source actif et ouvre le résultat OCR avec la politique de session. La conversion déclenche [un téléchargement par lien Blob](../../apps/web/src/conversion/conversion.ts), sans reçu de fichier relu. [P/conversion/docx_converter.py](../../services/pdf-engine/app/conversion/docx_converter.py) lignes 43–73 et 108–116 émet un avertissement spécifique sous 50 % de rétention des mots, mesurée comme intersection de multiensembles après normalisation de casse.

**H.** Un utilisateur voyant un masque en attente peut convertir le fichier d’origine contenant encore le texte. Un résultat DOCX peut garder les mots dans un ordre inutilisable. Un clic de téléchargement peut être compté comme sauvegarde durable.

**R.** Dans 005/011/502/509, distinguer explicitement fichier source, plan composé et **copie expurgée vérifiée rouverte**. Faire arbitrer l’information ou le blocage en présence de zones en attente. Tester les trois entrées avec une sentinelle. Faire choisir pour les formats non PDF soit le téléchargement avec statut limité à la demande, soit une publication shell typée et vérifiée dans un périmètre approuvé. Ne pas les faire passer dans `raw_pdf_body`. Pour 506, tester juste sous 50 %, à 50 % et au-dessus, en plus de la fidélité de lecture. Ce seuil historique d’avertissement ne vaut pas seuil de qualité.

## 9. Recommandations de modification du plan

### 9.1 Décider sur les preuves avant de dépendre d’elles

**F.** 007 peut actuellement conclure sans 002 ni 006. 010 et 011 peuvent être intégrés avant 017/018. 019 demande alors que tous les ADR soient décidés. **H.** Une option OCR ou DOCX tardive peut imposer une autre ABI, une autre licence ou un autre modèle de flux après le gel du Core.

**R.** Distinguer la mesure de transport synthétique en 007 et la décision sur charge réelle. Utiliser une opération comparable du banc 006 avant de figer ADR-002, en plus de la référence 002. Figer les choix qui engagent le Core après B1/B2 et l’analyse d’impact de 017/018, ou garder ces interfaces explicitement expérimentales et désactivées. Exiger d’abord de 011 la neutralité du mode historique. G00 doit conclure sur les vrais binaires et le dossier intégré. Un résultat d’étude négatif documenté ne rend aucun descendant automatiquement admissible. Ces conditions supplémentaires ne sont pas toutes chiffrées dans la simulation du §7.

### 9.2 Renforcer le différentiel et les benchmarks

**F.** [Les échantillons HTTP](../../experiments/migration-native/http.txt) permettent de recalculer les huit couples médiane/p95 publiés. Le [script](../../experiments/migration-native/baseline.py) fait deux chauffes, puis vingt appels par cas sur le septième serveur. Le contrôle après retour sort du chronomètre. Pour la copie biffée, il contrôle un en-tête, l’absence de texte et le nombre d’images. La stratégie produit en exige davantage.

| F — série recalculée | Médiane | p95 par rang supérieur | Maximum |
|---|---:|---:|---:|
| Démarrage, 7 processus | 1 333,861 ms | 1 779,191 ms | 1 779,191 ms |
| Composition de 250 pages, 20 essais | 40,124 ms | 76,498 ms | 91,622 ms |
| Filigrane, 20 essais | 20,344 ms | 22,807 ms | 22,861 ms |
| Biffage, 20 essais | 1 311,280 ms | 1 624,037 ms | 4 509,795 ms |

**F.** Les 250 pages légères pèsent 46 399 octets. Le [cas chargé](../../experiments/migration-native/stress.jsonl) de 53 524 372 octets mesure dans Node 59,73 ms et un delta médian d’environ 102,10 Mio pour la mémoire JS observée. Le script [simule invoke](../../scripts/measure-native-open.mjs). Les [62 observations de présentation](../../experiments/migration-native/browser.json) détectent vide et monochromie. Les [onze cas OCR](../../experiments/migration-native/ocr.json) ont une seule mesure par configuration. La série Python historique de 156 réussites, 4 échecs et 13 ignorés et la relance embarquée de 55 réussites se recouvrent. Les résultats des suites n’ont pas été reproduits dans cette revue.

**H.** Le p95 à sept observations coïncide avec le maximum. À vingt, il écarte exactement le plus lent. Le plus grand écart A/A peut produire une tolérance excessivement large sur un hôte instable. Une image jamais vide peut révéler une zone masquée pendant une frame.

**R.** Pour 002/007/009/609/902, compléter la stratégie existante par les contrôles suivants.

1. Figer manifestes et témoins avant la comparaison. Lier ID de cas, SHA applicatif et de référence, plan logique, ressources, langues, versions de fontes et d’oracles, environnement et hash des entrées. Conserver les erreurs, avertissements, étapes et effets séparément des rendus.
2. Exécuter A/A puis A/B et B/A dans les campagnes prévues, par OS et profil, avec au moins 30 observations chaudes et 20 démarrages neufs par variante et trois campagnes. Définir une limite d’instabilité de l’hôte et une marge métier par opération avant d’observer le candidat. Publier séries, médiane, p95, maximum, dispersion et refus. Ne jamais compenser une régression critique par une moyenne globale.
3. Distinguer première page effectivement peinte, transfert, attente, calcul, fermeture, synchronisation durable et reprise. Mesurer tous les processus, mémoire privée et partagée selon OS, CPU, files, pic, retour au repos et tendance sur cycles longs. Ajouter une charge mêlant OCR, index, sauvegarde et fermeture, sur 1/8/9 documents. Distinguer les avertissements 50 Mio/250 pages/8 onglets des plafonds d’opération.
4. Mettre les deux moteurs en défaut volontairement dans le banc. Exiger la détection d’une valeur modifiée à apparence identique, d’un lien disparu, d’une permission élargie, d’un glyphe voisin supprimé, d’une page réordonnée, d’un ancien événement et d’un succès sans effet disque prouvé. Une même erreur des deux côtés reste rouge. Interdire la régénération automatique des références.
5. Conserver qpdf et Poppler, la comparaison structurelle avant normalisation et les témoins locaux en plus des seuils visuels proposés. Distinguer les 0,25 point de géométrie, le seuil pixel à calibrer et le contrôle de confidentialité sans tolérance. Qualifier séparément JPEG, taux d’erreur caractères/mots OCR, boîtes et ordre DOCX. Utiliser des captures de zones pendant les transitions, y compris les pages importées.
6. Pour 405/406, exiger aussi le test métamorphique existant [test_profile_output_image_is_independent_of_content_under_mask](../../services/pdf-engine/tests/test_secure_redaction.py). Deux entrées ne différant que sous la zone doivent produire les mêmes pixels décodés à paramètres identiques. Tester les trois profils, AES, anciennes révisions, objets non référencés, `/ActualText`, pièces jointes, OCG/XFA et altération après calcul. Contrôler le fichier final avant toute normalisation. Un OCR négatif seul ne prouve rien.

### 9.3 Collaboration, worktrees et évolutions de main

**F · R19.** L’intégration est séquentielle. [check.py](check.py) contrôle structure, graphe et états, mais pour `DONE` recherche seulement une suite hexadécimale de 7 à 40 caractères. Lors d’un essai en mémoire, remplacer le marqueur par `PLAN_APPROVED` sans décision datée et indiquer `DONE` avec `0000000` pour la première racine a été accepté par `registry()`. Cet identifiant ne résout aucun commit ici. Aucun fichier du registre n’a été modifié. Le script contrôle des chemins HTTP littéraux et les versions uv, sans contrôler les contrats complets.

**F.** Le [lanceur Playwright](../../apps/web/playwright.config.ts) utilise par défaut 5173/8000. Les origines de développement de P couvrent 5173/5174. Le build Linux fixe son propre `CARGO_TARGET_DIR`. `lib.rs:703–747,960–973` limite `PDF_STUDIO_QA_DATA_ROOT` au debug sous `data/output` et installe le plugin d’instance unique. L’identifiant d’application est commun.

**H.** Des worktrees distincts peuvent partager une WebView, un profil installé ou une instance active. Un changement de `main` portant uniquement sur un alias, un avertissement ou une dépendance native peut laisser vert le contrôle documentaire. Une branche réservée peut aussi être dépassée par un changement de contrat sans conflit Git.

**R.**

- Garder le coordinateur unique. Identifier le SHA attendu du registre, le périmètre exact des fichiers et interfaces, le responsable, le relecteur, la machine et la durée de réservation. En cas d’abandon, conserver branche et journal, confirmer le transfert et réexaminer les prérequis avant réattribution. N’autoriser aucun nettoyage de `.cache/arch-001` comme cache jetable.
- Compléter lors d’un amendement le contrôle des décisions par référence datée, résolution des SHA et vérification d’ascendance des commits **intégrés** sur la base de départ. Conserver la correspondance avec les SHA d’origine après cherry-pick. Vérifier à nouveau avant intégration les verrous, le contrat et les preuves. Séparer SHA produit testé, commit du rapport et commit de registre pour éviter l’autoréférence.
- Réserver aussi les ports réellement écoutés, les profils d’application, répertoires de résultats et ressources de mesure. Pour des serveurs distincts, vérifier URL de Vite, URL du backend et origines autorisées. Sur une même session OS, sérialiser les tests installés qui partagent l’identité applicative ou employer des environnements de QA isolés et qualifiés. Contrôler PID, hash et challenge avant d’attribuer un résultat.
- Avant chaque lot, à chaque changement de contrat et avant 801/909, comparer les deux branches depuis leur base commune. Relever les SHA exacts des deux côtés. Classer le delta par opérations, types, état persistant, sécurité, dépendances, scripts et tests. Pour chaque changement, noter ticket propriétaire, preuves invalidées, décision de reprise ou de report et date de revue. Les corrections urgentes de `main` doivent être examinées dès leur signalement.
- Si une reprise est approuvée, passer par un ticket d’intégration dédié, geler les interfaces affectées, rejouer la référence et les descendants concernés, puis rouvrir les portes invalidées. Aucun rattrapage automatique. Avant une éventuelle intégration principale, contrôler sur une base d’essai autorisée le résultat combiné, y compris l’absence de réintroduction de Python. Cette revue n’a ni actualisé ni modifié `main`.

### 9.4 Conditions de retrait définitif

**F.** Les [sept verrous G08](MIGRATION_PLAN.md) distinguent la candidate sans Python, la suppression des chemins produit et la référence de QA. **R.** Les maintenir tous et faire produire par 801 un dossier vérifiable par artefact.

| Verrou | R — preuve minimale avant 802 |
|---|---|
| 1 · couverture | Matrice A01–A13 × cas F01–F37 pertinents × profil, OS et architecture, comprenant refus et fonctions expérimentales. Chaque dépendance et auxiliaire a un sort explicite. N/A approuvé limité à l’outillage. |
| 2 · intégrité | Registre H1–H7 et risques bloquants résolus sur la candidate. Visa indépendant du biffage, des droits, des signatures, des occurrences et des sauvegardes. |
| 3 · qualification | Résultats réels de chaque profil obligatoire, binaires identifiés, dérogations nominatives bornées à l’essai et au SHA. Aucun contournement de licence ou d’intégrité. |
| 4 · autonomie | Installation et mise à niveau hors ligne sur chaque cible. Vérifier paquets extraits, archives imbriquées, bibliothèques chargées, processus enfants, appels PATH, ports et ressources OCR/DOCX. Aucun service, interpréteur ou outil utilisateur requis. Un Python de l’OS ne doit pas être invoqué. |
| 5 · droits | Correspondance hash, sources reconstruisibles, flags, correctifs, notices et visa humain pour chaque composant effectivement livré. |
| 6 · retour | Réinstaller hors ligne le paquet précédent identifié sur des copies de profils synthétiques. Tester restauration v1/v2, brouillons admissibles, éditions à empreinte historique, première sauvegarde, journal ambigu et exclusion des sessions temporaires. Vérifier toutes les sources avant/après. |
| 7 · décision | Visa explicite, daté, du mainteneur sur le périmètre et les SHA retenus. Ni l’avis ARCH-002, ni l’accord initial, ni une CI verte ne le remplacent. |

**R.** Un verrou manquant conserve les deux profils et bloque 802. Après visa, 802 retire les chemins produit, 803 isole la référence de QA, 809 reconstruit et réémet les preuves sur les nouvelles empreintes. En 902, rejouer la candidate exacte, même après signature ou modification des ressources. Si l’identité du produit change, réévaluer les visas concernés. Sur échec, suspendre, préserver les données, rétablir uniquement un paquet qualifié avec autorisation et rejouer le scénario. L’intégration sur `main` et la publication exigent deux décisions ultérieures distinctes.

## 10. Première vague de tickets recommandée

**F.** Les cinq racines sont encore en attente du visa humain. **R.** Après arbitrage des amendements, autorisation explicite dans une nouvelle demande et réservation par le coordinateur, proposer la vague suivante. L’ordonnancement ci-dessous indique les responsabilités, sans lancer les travaux.

| Ticket | Livrable de la vague | Condition d’arrêt ou de sortie |
|---|---|---|
| [MIG-001](tickets/00-foundation/MIG-001-provenance-et-compatibilite-des-composants.md) | Matrice des composants, variantes minimales, patches et droits, incluant la politique de métadonnées. | Suspendre tout composant incertain. Distinguer autorisation d’étude, d’intégration et de distribution. |
| [MIG-002](tickets/00-foundation/MIG-002-reference-desktop-et-budgets-reproductibles.md) | Cibles et hôtes confirmés, référence comparable par profil, séries brutes et budgets proposés. | Hôte exclusif pendant la mesure. Si un paquet historique manque, faire décider la référence alternative sur le même OS. |
| [MIG-003](tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md) | Manifeste des 34 fixtures et témoins non vides de greffe, droits, annulation, texte et confidentialité. | Deux générations sémantiquement cohérentes. Aucun oracle dérivé du seul candidat. |
| [MIG-004](tickets/00-foundation/MIG-004-reproduction-historique-en-presentation-et-a-lexport.md) | Reproduction H1–H4 sur la base figée, avec page étrangère, aperçu, présentation et résultat rouvert. | Lire les fixtures existantes, isoler les traces et ne pas perturber 002. Aucune correction sans cas confirmé et mandat. |
| [MIG-005](tickets/00-foundation/MIG-005-schema-commun-et-regles-de-compatibilite.md) | Contrat neutre avec exemples positifs et négatifs, sémantique des capacités, sources, terminaux et effets disque. | Faire relire par frontend, shell, moteur et QA. Ne geler ni technologie ni plafond sans mesure. |

**R.** Si les ressources sont rares, donner la priorité aux droits et à la disponibilité des machines, puis préparer le corpus et le contrat sans attendre la fin des mesures. Réserver un autre créneau à 004. Les seuls travaux suivants à envisager sont des bancs isolés 006/007/009 puis 008/017/018 selon les preuves. Soumettre les décisions de technologie et les écarts au mainteneur avant toute intégration applicative.

## 11. Décision finale

**GO WITH CONDITIONS — avis indépendant limité aux préparatifs et études après autorisation.**

**F.** Le programme est complet dans son inventaire des routes et cohérent comme graphe. Les preuves de construction native, de fidélité fonctionnelle et d’autonomie sur les trois systèmes restent ouvertes. Les contrôles documentaires de référence ont retrouvé 70 tickets, 103 arêtes, 39 niveaux, 491 liens locaux, 13 opérations et 29 entrées uv. Les 34 empreintes correspondent. Le contrôle global avant ajout du rapport a examiné 785 liens et signalé les deux erreurs historiques dans `docs/architecture/THIRD_PARTY_NOTICES.md:32` et `docs/getting-started/WINDOWS_PREVIEW.md:61`.

**H.** Le risque dominant est une perte silencieuse au passage du graphe d’objets PDF vers le rendu, puis du résultat calculé vers une destination durable. La compilation et le contrôle visuel seuls ne la détecteraient pas.

**R.** Avant réalisation, formaliser la décision technique intermédiaire, le périmètre des preuves par étape et les responsabilités de publication. Lever B1/B2 avant le choix du Core, B3/B6 avant les effets ou transports concernés, B5 avant d’accepter la chaîne de livraison et B4 avant toute activation du biffage. Conserver les sept verrous de retrait. Si une preuve critique échoue, suspendre la capacité et ses descendants, revoir l’ADR et demander un nouvel arbitrage.

Aucun ticket n’est réservé ou démarré par cette revue. Aucun ADR, statut, critère existant ou droit de retrait n’est modifié. La décision appartient au mainteneur.
