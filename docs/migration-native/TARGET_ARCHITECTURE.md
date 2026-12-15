# Architecture desktop-first proposée

Contraintes validées dans [la mission](ARCH-001_MISSION.md). Choix nouveaux **PROPOSED**. Examiner les conditions [avant chaque phase](MIGRATION_PLAN.md) et les [six blocages](ARCH-003_PLAN_REMEDIATION.md). Décider sur [preuves API](NATIVE_API.md), [baseline](BENCHMARKS.md), [licences](LICENSE_REVIEW.md) et essais G00. Les noms de types, trames, commandes futures et chemins ci-dessous sont des propositions. Inventaire actuel et identifiants A01–A13 dans [l’audit](AUDIT_CURRENT_STACK.md).

## Frontières de processus

Existant, flèches = échanges, crochets = processus ou groupe de processus.

```text
[WebView React + PDF.js et son worker]
    ├── invoke / octets ── [Tauri, registre, dialogues, disque]
    │                              └── lance et surveille ──┐
    └── HTTP multipart loopback ──────────────────── [Uvicorn FastAPI]
                                                        ├─ pypdf + fitz
                                                        └─ [workers OCR, conversion ou copie sécurisée]
```

Transition par requête complète, mode navigateur limité au premier adaptateur ou aux fixtures.

```text
[WebView / état React / PDF.js]
    └── BackendPort ─┬── LegacyAdapter ── HTTP ── [référence Python]
                     └── NativeAdapter ── IPC ── [Tauri] ── pipes ── [worker Core]
                           artefact vérifié ────────┘
                  [Tauri, seul propriétaire de la destination choisie]
```

Cible distribuée après G08, aucun port de service PDF.

```text
[WebView / React / PDF.js] ⇄ commandes, événements et binaire ⇄ [Tauri]
                                                               ├─ fichiers et journal local
                                                               └─ canaux privés ⇄ [worker Rust]
                                                                                   ├─ Core
                                                                                   ├─ MuPDF C
                                                                                   └─ OCR / conversions natifs
```

## Alternatives et choix de processus

| Option | Intégration, coûts | Sûreté et reprise | Distribution et décision |
|---|---|---|---|
| Bibliothèque dans Tauri | moins de traversées et activation simple, calcul hors thread UI indispensable | crash C ou OOM menace la session entière, interruption d’un appel bloqué difficile | unique binaire, comparaison MIG-007, réserve si coût du worker rédhibitoire |
| Worker supervisé | encadrement, copies, latence à froid et peak RAM à mesurer, partage possible entre tâches successives | crash confiné en partie, génération invalidable, arrêt dur, droits utilisateur potentiellement identiques | second exécutable par triple, ABI et signature à qualifier, préférence ADR-002 |
| Serveur local | réutilise tous les clients et Playwright, multipart répété | gestion origine/jeton différente selon OS, port et délais supplémentaires | conserver uniquement en transition, exception finale soumise au mainteneur |

Proposer un worker persistant, **un seul travail actif au départ**. Les mesures de sous-processus actuels ne donnent aucun gain natif prévisible. Comparer jetable/persistant et bibliothèque. Une sandbox OS éventuelle est une décision de sécurité distincte. Sans sandbox, limiter les handles hérités, répertoires et fonctionnalités du parseur réduit l’exposition sans supprimer les droits du compte.

## Découpage minimal

Étendre au besoin le workspace à partir de D/Cargo.toml, membres proposés `crates/pdf-core` et `crates/pdf-worker` sous D, un lock coordonné par MIG-010. Ajouter chaque membre avec sa première fonction testée, publish=false, pas de dépôt ni d’API publique. Le shell ne lie pas le moteur C dans le profil worker. Laisser les types de transport partagés entre les deux exécutables dans un module généré à partir du schéma commun ou une petite crate interne seulement après constat de deux consommateurs. Ne pas recréer packages/shared avec des modèles copiés.

- Core synchrone sans dépendance Tauri, HTTP ni chemins UI. Modules modèle et validation, géométrie, composition, graphisme, formulaires, texte, finalisation, expurgation, OCR et sorties au fil des lots. Interface interne Engine avec inspect, exécution de plan, conversion et lecture par capacité, entrées immuables et contrôle d’annulation. Le domaine ne connaît ni pointeurs ni xref persistants non qualifiés. Adaptateur mupdf seul propriétaire des handles. Tests Cargo et exécutable de banc sans WebView.
- Worker, décodage et revalidation, ressources et limites, délégation Core, terminaison contrôlée. Shell, capacités de fenêtre, fichiers, contraintes OS, génération, supervision et engagement des artefacts. WebView, présentation et choix explicite. Le Core ne modifie aucune destination utilisateur.
- Une source neutre versionnée sous contrôle MIG-005 décrit union des opérations, options et événements. Générer les types Rust/TS et vérifier la régénération en CI. Les modèles Pydantic existants restent la référence de compatibilité de l’adaptateur historique, avec tests d’exemples croisés. Réserver les changements de schéma au propriétaire. Pas de nouvelle dépendance majeure sans accord.

## Port frontend et protocole proposés

Le statut de démarrage est une union discriminée. En historique, `ready` exige l’URL du service et les attributs de session du profil. En natif, `ready` exige une génération et un handshake avec le worker identifié, sans URL. Une erreur de démarrage ne sélectionne aucun autre moteur. La vue ne peut ni inventer une URL ni choisir l’exécutable. Tester la file d’ouverture dès le démarrage et en seconde instance.

`capabilities()` retourne major/minor, build moteur, profil, limites par opération, langues et options disponibles. A01 devient un échange de disponibilité. `register(bytes, policy)` retourne sourceId opaque lié à la fenêtre et à la génération, `release(id)` décrémente les références. Distinguer id d’onglet, id de source immuable, destination opaque de sauvegarde et handle worker révocable. Les fichiers natifs sont lus une fois par le shell, la vue conserve le File nécessaire à PDF.js. Entrées web, déchiffrées et OCR enregistrées par segments. Ne jamais rouvrir silencieusement le chemin d’origine pour reconstruire une révision. Si les octets et leur empreinte ne sont plus disponibles, demander une nouvelle ouverture.

`submit` accepte une union typée dont les variantes correspondent à A02–A13. Exemples de champs sans contenu sensible dans les traces.

```json
{
  "v": [1, 0],
  "kind": "request",
  "generation": 3,
  "requestId": "q17",
  "operation": "compose",
  "sources": [{"id":"s1","revision":8,"externalRevision":2}],
  "planRevision": 4,
  "plan": {"schemaVersion":2,"pages":[{"sourceDocumentId":"s1","sourcePageIndex":0,"rotation":90}]},
  "assets": [],
  "deadlineMs": 600000
}
```

La version IPC est indépendante de schemaVersion PDF. Major inconnu refusé avant lecture des segments, minor négocié par capacités. Tout champ susceptible de changer la sécurité ou l’effet d’écriture doit être reconnu. Valider à l’entrée JS, shell et worker, éviter les nombres JSON au-delà des entiers sûrs, rejeter tailles débordantes, NaN, ID en double, références absentes, chemins et options incompatibles. Portage de chaque alias, valeur absente/vide, codes et avertissements de l’audit. A08 donne une suite ordonnée de pages et un événement terminal, A05 PNG, A10/A11 PDF, A12 MIME adapté, toutes avec type, taille et nom proposé. Les deux marqueurs historiques constituent un minimum sur la voie historique. En natif, exiger un reçu lié au résultat et le contrôle indépendant décrit ci-dessous. Ne jamais fabriquer une preuve native à partir des en-têtes.

- Commandes Tauri bornées pour submit/status/cancel, réception binaire par Response et InvokeBody::Raw, événements légers par requête. Pas de tableau JSON par octet. Entre shell et worker, deux pipes hérités privés, stdout réservé au protocole, stderr filtré. Proposition de trame `u32 LE longueur JSON + JSON UTF-8 + segments de longueurs déclarées`. Contrôle du cumul avant allocation, limite d’en-tête négociée, gros plans comme segments, séquence et validation d’intégrité avant utilisation. Rejeter troncature ou segment supplémentaire. Canal de contrôle indépendant ou lecteur dédié pour cancel pendant un calcul. Limiter les messages non acquittés. Évaluer des fragments de 1 Mio sur charges réelles avant gel. Aucun nouveau plafond produit imposé sur cette hypothèse.
- Cycle `hello → ready → queued → running → progress/page → result | cancelled | failed`. Un seul terminal. Progression par phase avec compte et total facultatif, jamais de faux pourcentage. Le shell fait autorité sur délais monotones et annulation. Valeurs initiales à comparer aux 20 s de démarrage, 600 s OCR et copie sécurisée, 180 s du worker conversion. Distinguer attente de file, calcul, transfert et dialogue utilisateur. Contrôle entre pages et cookie si supporté, grâce bornée à mesurer puis arrêt de l’arbre. EOF inattendu, protocole invalide ou crash invalident génération et sorties non vérifiées. Redémarrage borné sur action explicite, aucune boucle de relance. Fermeture, arrêter admissions, annuler, attendre, terminer les descendants et purger les ressources propres.
- Erreur sérialisée `{requestId,generation,stage,code,retryable,effect,details}`. Codes discriminés PasswordRequired/Invalid, PermissionDenied, InvalidPdf, Unsupported, Conflict, ResourceLimit, IntegrityFailed, Cancelled, Timeout, EngineUnavailable, Io, CommitUnknown. Conserver une cause technique filtrée et un message localisable. Effet none, staged, committed ou unknown prime sur retryable. Les avertissements de texte et de copie restent distincts des erreurs fatales.

### Contrôle IPC et mémoire (B6)

Un plafond local initial s’applique avant lecture de l’en-tête et négociation. La négociation ne peut que le réduire. Valider chaque addition, produit et conversion d’entiers, y compris quantités d’objets, données développées et pics du moteur. Refuser les clés répétées ou séquences incohérentes. Facturer toute mémoire en vol par requête et session dès l’admission, y compris les résultats en attente, les copies dans la vue, les tampons d’entrée MuPDF et la sortie intégrale. La fragmentation ne rend pas le writer incrémental.

Réserver une voie de contrôle utilisable même quand les données saturent les deux sens. Drainer en continu stdout et stderr séparés du calcul, filtrer et borner les diagnostics, créditer à la consommation, suspendre ou rejeter les producteurs sans bloquer la vue. Limites de file, octets, attente, transfert, calcul et grâce établies en MIG-007 puis éprouvées en MIG-012. Le shell arbitre une seule terminaison même en course résultat/annulation/crash. L’état d’un engagement disque reste indépendant.

Limiter les commandes Tauri explicitement par fenêtre, origine et profil. Vérifier aussi côté Rust l’appelant réel et le droit sur chaque handle, jamais une identité déclarée par la vue. Isoler le loopback historique, retirer ses permissions du profil natif. Hériter seulement des descripteurs et variables indispensables. Après panne ou opération sensible, purger les dérivés et recycler selon la politique éprouvée. Le mainteneur doit statuer sur le risque résiduel si le worker conserve les droits OS du compte.

## Sources de vérité et bascule

React conserve onglets, plan, objets ordonnés, sélection, historique, fermeture et dirty. Snapshot immuable des sources, révisions locale **et externe**, version du plan, assets nécessaires et politique sessionOnly au départ. Retour obsolète ignoré pour l’UI, un reçu disque même tardif doit être réconcilié. Ne jamais réappliquer les edits à un PDF déjà composé. Une copie rouverte devient une nouvelle source sans edits, la sauvegarde du document courant conserve la base et la révision sauvegardée. OCR et conversion actuels consomment le File source (useDocumentProcessing), le signaler dans les tests des brouillons. Bloquer les transferts temporaires vers stockage durable. Conserver reprise v1/v2 et pruning.

Au départ profil legacy par défaut. Le développeur choisit native pour les capacités qualifiées. Calculer l’ensemble des capacités sur chaque source et occurrence, y compris ressources, protection, options et objets importés sans edit. Invalider les caches d’aperçu, d’index et de spans sur changement de build, génération, version d’extraction, source, révision, édition ou fonte. Distinguer File original, plan composé et nouvelle source issue d’une copie expurgée vérifiée. Le choix de traiter l’original en présence de zones en attente doit être explicite selon la politique décidée avant MIG-011. Si une manque, proposer **avant traitement** le plan entier via legacy, avec consentement visible ou refus. Geler choix et build par requête. Aucun chaînage de demi-exports, double traitement ou bascule automatique sur erreur. Différentiel uniquement en QA synthétique, destinations distinctes et pas d’effet auxiliaire. En cas d’incident, suspendre la capacité, contrôler l’état d’écriture puis autoriser une nouvelle demande explicite sur le snapshot intact. Après retrait, restauration via paquet qualifié antérieur autorisé, jamais via téléchargement automatique.

## Géométrie et effets

- Point de référence en espace utilisateur PDF natif non tourné, origine PDF, boîtes et UserUnit du fichier. Rendre par viewport PDF.js tenant compte de la rotation source et du delta de plan une seule fois. Coordonnées DOM locales CSS corrigées du décalage et des dimensions CSS, inverse convertToPdfPoint sur tous les sommets, normalisation après transformation, DPR réservé au tampon. Côté moteur valider la matrice PDF vers page MuPDF sans rotation et son inverse, y compris CropBox décalée et MediaBox négative. Ne pas appliquer une seconde inversion manuelle de Y. Conserver pageIndex zéro-based vs edit.page un-based. Occurrence de sortie distincte du couple source/page. Afficher l’annotation importée et le marqueur local une fois, préserver modes de rendu widgets, focus, texte, swap et couches inertes.
- `prepare → verify → stage → commit → confirm`. Une requête calcule un artefact immuable. Le shell possède seul la destination autorisée par dialogue ou ID. Premier Save distinct, copie expurgée toujours séparée des sources, contrôler identité réelle, aliases, liens et destination remplacée entre autorisation et commit. Revalider taille/empreinte, refus si ambigu. Temporaire voisin exclusif, permissions privées, écriture complète, sync, validation, remplacement atomique si supporté, sync du dossier quand disponible, relecture. Ne pas dégrader vers troncature si échec. Conserver le plafond Preview jusqu’à nouvelle preuve. Copie secondaire saveToOutputDir, si activée et permise, est un effet indépendant sans écrasement et avec reçu propre.
- Registre de requêtes par session avec identifiant d’engagement et états. Avant rename, annulation supprime le temporaire et garde dirty. Pendant ou après rename, refuser une seconde publication, contrôler le fichier par lecture et empreinte. Si issue inconnue, bloquer, informer et demander réconciliation de destination, sans réessai. Après crash du shell, ne pas présumer que le journal mémoire survit. Exiger avant remplacement un marqueur durable minimal sous ACL, aucun contenu ni mot de passe, réautorisation du fichier et vérification, sinon conserver le conflit. Nettoyage uniquement des sessions mortes identifiées, jamais des sources ou sauvegardes externes. Pas de garantie d’effacement physique. Une copie contrôlée ne répare pas une signature cryptographique.
- Simultanéité bornée par budget des octets, pixels, buffers du moteur, file et mémoire de l’arbre. Éviction des dérivés sans référence seulement, mesure avant tout cache ou pool. Diagnostic dev local avec profil, version, temps de file/CPU/IPC, tailles agrégées, codes et redémarrages. Sans contenu, chemins, texte, secrets, identifiants durables ou télémétrie. Build final sans sélecteur de test, pilote, logs bruts ni CSP du serveur. Packaging selon [ADR-005](adr/ADR-005-distribution.md).

## Propriété des objets et intégrité des sorties

**B1 et B2 · adaptateur.** La [matrice des primitives](NATIVE_API.md) doit séparer opérations sûres de la crate, corrections versionnées et opérations autonomes entièrement détenues en C. Un seul moteur lié au processus, un propriétaire et un chemin de destruction par objet. Le domaine ne dépend jamais de la disposition mémoire privée. Le maintien du catalogue original et sa reconstruction après fusion sont deux chemins distincts. Tenir une table source, page et occurrence → objet de sortie. Remapper liens, annotations, parents, apparences et groupes de transparence. Ne pas partager les objets mutables entre occurrences. Sur classe non qualifiée, interdire la voie native avant traitement, y compris « pages seules ».

**B3 · effets.** Le contrat décrit séparément destination principale et copie secondaire, chacune avec ID d’engagement, état, révision, taille et empreinte attendues puis observées si disponibles. Un état inconnu reste explicite si une valeur manque. Le statut global ne doit jamais masquer une publication partielle. Pour la coexistence desktop, faire trancher avant MIG-011 entre calcul historique sans effet suivi d’une publication secondaire par le shell, et maintien de l’effet historique avec état inconnu bloquant en cas de réponse perdue. Sans décision, refuser ce chemin. Le navigateur conserve son contrat. Un téléchargement Blob atteste au plus de la demande. Toute écriture native de format non PDF demande un contrat spécifique autorisé.

L’autorisation de lecture ne vaut jamais permission de remplacer. Lier le résultat immuable aux sources et révisions locales et externes, ressources, plan, profil et build. Sérialiser par identité physique, contrôler les alias et toutes les sources ouvertes, borner la course entre dernier contrôle et engagement par les garanties du système de fichiers. Refuser si ces garanties manquent. Rapprocher après redémarrage état antérieur, empreinte attendue et fichier réautorisé. Un état indéterminé reste `CommitUnknown`, même après une erreur d’inscription de destination. Seule la révision confirmée est soldée. Une session volontairement non persistée n’est pas récupérable par le journal.

**B4 · expurgation.** Suivre le trajet A08 → sélection UI → A10 et la résolution A09 distinctement. Trois responsabilités sont requises. Le produit vérifie hors ligne à chaque export la sélection, la projection conservatrice, les pixels décodés et la structure fermée sur les octets finaux, y compris après chiffrement. Le shell recalcule l’empreinte sur les octets qu’il détient puis relit la destination, sans se fier à la vue. Un tiers qualifie séparément le résultat hors MuPDF. Fixer avant MIG-010 la mise en œuvre du contrôle embarqué, son indépendance, son coût et les droits de tout parseur additionnel. Un second hash seul ne valide pas les zones.

Le reçu engage génération, requête, version de calcul, révisions et empreintes des entrées, des ressources et du plan, mode, zones par occurrence et empreinte de sortie. Le shell lie les deux engagements éventuels à ce reçu sans consigner de contenu sensible. Toute divergence empêche la publication. Le banc de quarantaine reste isolé jusqu’au visa G04.

**B5 · démarrage.** Distinguer le paquet témoin MIG-020, les deux profils applicatifs de MIG-015 et les qualifications installées G07, G08 et G09. L’autonomie exige à la fois construction sans ancien sidecar, démarrage sans URL ni service PDF et inventaire vérifié du paquet et des processus. Les [essais GREF, SAT, TX et EXP](TEST_STRATEGY.md) sont les preuves attendues, encore à produire.
