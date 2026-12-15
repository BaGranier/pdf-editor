# ARCH-003 — Remédiation et préparation de la migration native

15 décembre 2026 · Branche `migration/python-to-native` · worktree `/workspace/.cache/arch-001` · point de départ [ARCH-002](ARCH-002_INDEPENDENT_REVIEW.md) à `4626770b675abf2ba8f81222161b82730659f570`.

**Décision en attente du mainteneur.** Les six blocages disposent désormais d’exigences vérifiables, de responsables par ticket et d’une condition d’arrêt. **Aucun des six n’est levé techniquement.** Le [registre](TICKET_REGISTRY.md) reste à `PLAN_APPROVAL_REQUIRED`, les 71 tickets sont en BACKLOG et les cinq ADR restent PROPOSED. Aucune réservation, implémentation, compilation de prototype, suppression de Python, modification de main ou publication.

## 1. Bilan des corrections

Les faits de référence et les limites de l’inspection sont conservés dans le contre-audit. Les changements ci-dessous portent sur le programme à exécuter. Ils ne constituent ni une approbation du choix natif ni une mesure de ses performances.

- L’[architecture](TARGET_ARCHITECTURE.md) et les ADR séparent la décision d’engager le Core, la démonstration de chaque fonction et l’autorisation de livrer. Le [plan](MIGRATION_PLAN.md) indique les conditions **avant réservation** et les preuves de sortie par phase.
- Les [primitives](NATIVE_API.md) distinguent symboles disponibles et opérations qualifiées. La [revue de licences](LICENSE_REVIEW.md) distingue étude, intégration et distribution. Le [registre des risques](RISK_REGISTER.md) relie les six problèmes aux portes et aux preuves.
- La [stratégie QA](TEST_STRATEGY.md) précise les niveaux de preuve, de l’adaptateur de test au produit installé, et quatre protocoles de refus. Les [benchmarks](BENCHMARKS.md) exigent des séries brutes et des marges fixées avant comparaison. La [parité](FEATURE_PARITY.md) couvre aussi WebP, signatures sans tampon, révisions et choix de la source en conversion.
- Les [règles de travail](AGENTS.md) imposent une attribution explicite, une base Git vérifiée, une revue distincte et un examen de la dérive de main. Un changement pertinent invalide les preuves touchées. Le [guide de démarrage](FIRST_WAVE.md) contient les commandes et les cinq prompts.

## 2. Matrice de suivi des six blocages

« Traité » signifie que le risque, le test, le consommateur et le point d’arrêt figurent au dossier. « Ouvert » signifie qu’il manque une preuve ou une décision sur les artefacts réels. Les ID numériques abrègent MIG-NNN. Le coordinateur désigne les personnes à la réservation. À chaque réexamen, consigner responsable, date, SHA, plateforme, résultat, artefact et décision au §17 et actualiser la matrice sur preuve.

| Problème identifié | Modification du plan | Tickets concernés et arrêt | Preuves encore nécessaires | Documentaire | Technique |
|---|---|---|---|---|---|
| **B1** · La greffe simple omet /Annots et /Group. Le témoin à pages vides ne révèle pas cette perte | [ADR-001](adr/ADR-001-core.md), protocole GREF sur PDF non vide, catalogue original et reconstruction par occurrence, classification des objets même sans edit | 003, 006 avant 010. 103, 104, 109 avant sortie native. 301–304, 309 pour les interactions | Inventaire et rendu indépendants avant/après copie, extraction, fusion A2/B1/A2 et greffe. Notes cachées, widgets, apparences, destinations, transparence, ressources et doublons. Détecter la perte à pixels identiques. Une classe non prouvée bloque la voie native et reste un écart de parité | Traité | **Ouvert** |
| **B2** · Pointeurs privés, erreurs C hors macros, droits réduits à un booléen et fermeture incertaine | [ADR-001](adr/ADR-001-core.md), matrice par primitive, patch versionné ou opération C autonome, audit du cycle de vie entier | 006, 008, 017, 018, 020 avant 010. Rejeu 101, 106, 501, 505 et 603 | Builds liés par triple, instrumentation et fautes à l’initialisation, allocation, greffe et fermeture. Aucun saut vers Rust, double destruction, faux succès ou permission accrue. Décision sur l’ABI et les correctifs | Traité | **Ouvert** |
| **B3** · La copie secondaire peut précéder le dialogue. Un remplacement peut avoir réussi sans accusé | [ADR-003](adr/ADR-003-contrats.md) et [ADR-004](adr/ADR-004-integrite.md), deux engagements et reçus, droits distincts, journal durable, relecture et état inconnu sans rejeu | 005 avant 011/012. 100 avant 106, puis 107, 109, 409, 502, 603 et 801 | Arbitrage de coexistence, preuve TX sur chaque OS. Alias, concurrence, disque plein, perte de réponse et coupures autour du remplacement. Révisions 8/9 et sources intactes. Livraison non PDF et politique de signature décidées | Traité | **Ouvert** |
| **B4** · La résolution A09 ne prouve ni la sélection A08 → UI → A10 ni l’irréversibilité du fichier | [ADR-004](adr/ADR-004-integrite.md), contrôle hors ligne systématique, reçu complet, hash recalculé par le shell, expertise QA indépendante hors MuPDF | 005, 008 et arbitrage avant 010. 401–406, 409 avant activation, puis 509, 603, 902 | EXP sur les deux trajets, pages exactes, editedOnly, zones et doublons, trois profils avec/sans AES. Paire ne variant que sous le masque, inspection avant normalisation et mutations de fuite. Visa indépendant G04 | Traité | **Ouvert** |
| **B5** · Build, ressources et démarrage historiques supposent un sidecar et une URL | [ADR-005](adr/ADR-005-distribution.md), paquet témoin précoce, profils applicatifs séparés et disponibilité typée sans URL native | 001 → 020 avant 010. 011–015, 019 avant G00. 701–704, 709, 801–803, 809, 902 | Témoin Rust/C réellement lié puis produit construit sur arbre propre, installé hors ligne par cible, sans binaire factice, Python ou port PDF. Panne du worker, association OS, inventaire et requalification des hashes après nettoyage | Traité | **Ouvert** |
| **B6** · Saturation des flux, vue non fiable et risque de droits excessifs du processus | [ADR-002](adr/ADR-002-processus.md), crédits et plafonds locaux, drainage continu, contrôle séparé, droits par fenêtre et invalidation des générations | 002, 005, 006 → 007, rapprochement 017 avant 010. 012, 014, 019 puis 601–603 et 609 | SAT sur charge réelle, lecteur bloqué, annulation et trames invalides. Terminal unique, mémoire et délais mesurés, refus interfenêtre, reprise sur octets immuables, arbre terminé. Arbitrage du risque OS résiduel | Traité | **Ouvert** |

## 3. Tickets et attribution des modèles

**Un ajout, aucune suppression, 70 fiches amendées.** [MIG-020](tickets/00-foundation/MIG-020-compilation-rust-c-et-paquet-temoin-autonome.md) isole la première preuve de build et de paquet. Il peut commencer dès 001 intégré, sur fixture existante, sans attendre la génération de corpus, la fin des mesures ou le Core. 006 conserve le travail de fidélité et de greffe. Les deux bancs partent des mêmes versions candidates et confrontent leurs manifestes avant 010. 015 reste chargé des configurations du vrai produit.

Tous les ID existants sont conservés. Les rubriques initiales et journaux des 70 fiches sont inchangés. Le §15 fournit les exigences complémentaires et rectifie les clauses incompatibles, notamment les parents rappelés au §4. La dernière valeur amendée prime. Le [modèle de ticket](TICKET_TEMPLATE.md) reprend les champs de recommandation et de revue. Les critères C et A sont cumulatifs, sauf remplacement explicitement indiqué.

| Lot | Tickets modifiés | Principale modification |
|---|---|---|
| 00 | 001–019, ajout 020 | Contrat, droits, bancs, décision intermédiaire, neutralité historique, IPC, pilote et double profil |
| 01 | 100–109 | Signatures avant finalisation, objets importés, WebP, chiffrement et engagement transactionnel |
| 02 | 201–205, 209 | Ressources, ordre, métriques figées, défauts historiques et séparation assemblage/revue |
| 03 | 301–304, 309 | Lecture des widgets anticipée, jonction avant aplatissement et conservation des annotations |
| 04 | 401–406, 409 | Voies d’indexation distinctes, réindexation, quarantaine et confidentialité |
| 05 | 501–506, 509 | Session temporaire, OCR à 0/1/7/8 caractères, source des conversions, DOCX réellement édité et rouvert |
| 06 | 601–603, 609 | Files et diagnostic anticipés, pannes croisées et budgets sur état complet |
| 07 | 701–704, 709 | Autonomie et inventaire par cible, installation et mise à niveau |
| 08 | 801–803, 809 | Sept verrous sur artefacts identifiés, restauration et nouvelles preuves après retrait |
| 09 | 901, 902, 909 | Guides externes et campagne sur candidat gelé, décisions finales distinctes |

Le [registre](TICKET_REGISTRY.md) indique **pour chaque agent potentiel** modèle, effort et spécialité de revue, sans attribuer d’identité. Les 71 fiches précisent le motif d’escalade. Sol High est privilégié pour les implémentations circonscrites. Les dossiers complexes et décisions nécessitent Astra. Pour chaque lot, un tiers vérifie les résultats. En 406, l’expert est indépendant du moteur et de ses oracles.

| Modèle et effort | Fiches | Règle de recours |
|---|---:|---|
| Sol Medium | 1 | Guides hors paquet. Passer à High en cas d’impact produit |
| Sol High | 34 | Implémentation ou mesure délimitée. Passer à Astra 6.3 High si la condition du §15 apparaît |
| Astra 6.3 High | 20 | Choix techniques, opérations sensibles, revues. Passer à Extra High en cas de risque non borné |
| Astra 6.3 Extra High | 16 | Arbitrages transversaux et intégrité critique. Suspendre et saisir un second expert et le mainteneur au plafond |

## 4. Évolution du graphe

Le [graphe détaillé](DEPENDENCIES.md) donne les parents avant/après des 18 fiches existantes concernées et du nouvel ID, les 34 rangs, un chemin maximal, **les 47 tickets présents sur au moins un tel chemin** et les conflits de fichiers. Les 52 autres listes historiques de parents restent identiques. 16 arêtes retirées et 17 introduites. Aucune arête transitive superflue détectée dans le nouveau graphe.

| Mesure | ARCH-002 | ARCH-003 |
|---|---:|---:|
| Tickets / dépendances | 70 / 103 | 71 / 104 |
| Profondeur en sommets | 39 | 34 |
| Racines / pic d’un rang au plus tôt | 5 / 5 | 5 / 6 |
| Paires sans ordre imposé / largeur maximale | 216 / 7 | 307 / 9 |
| Chemins maximaux / tickets concernés | 1 152 / 50 | 2 304 / 47 |

Les décisions amont renforcées et la réduction transitive laissent la profondeur à 39. La lecture des widgets dès G01 gagne un niveau. Le lancement de l’index après graphisme et OCR, et de l’extraction après stabilisation des fontes, en gagne deux. La revue G03 reste indispensable avant 405. Anticiper file et diagnostic en gagne un, puisque 603 attend toujours G05. Le dernier niveau est gagné en dissociant guides externes et campagne après 809. Si les guides modifient le paquet, rétablir l’ordre, reconstruire et rejouer. Les onze revues ou visas comparés conservent **tous** leurs ancêtres initiaux.

Ces chiffres supposent des tâches de même durée et des ressources disponibles. Aucune réduction calendaire n’est garantie. Le chemin de retrait reste strict. Les hôtes de mesure, les sessions installées, les fichiers de configuration et les reviewers peuvent imposer un ordre plus restrictif.

## 5. Première vague proposée après autorisation

| Ticket | Agent | Résultat requis et conflit principal |
|---|---|---|
| MIG-001 | Astra 6.3 High | Versions, variantes, triples et matrice des droits. Seul auteur du dossier d’étude des composants |
| MIG-002 | Sol High | Référence desktop et séries par profil. Hôte exclusif pendant la mesure |
| MIG-003 | Sol High | Corpus et oracles GREF. Écrit les générateurs isolés, conserve les originaux |
| MIG-004 | Sol High | Traces H1–H4 sur fixtures historiques en lecture seule. Autre hôte ou autre créneau que 002 |
| MIG-005 | Astra 6.3 Extra High | Contrat neutre, événements et engagements. Seul auteur du schéma expérimental |

Ces cinq racines sont indépendantes sous réserve des machines et verrous. Le [guide de lancement](FIRST_WAVE.md) fournit le protocole de réservation, les commandes Bash et les prompts. Après intégration des seuls prérequis nécessaires, préparer 020 dès 001, 006 dès 001 et 003, puis 009 dès 003 et 005. 007 attend maintenant 002, 005 et 006. Les bancs 008, 017 et 018 peuvent avancer simultanément après 006. Les rangs restent indicatifs. Aucun travail applicatif n’est inclus dans le visa d’étude proposé.

## 6. Décisions réservées au mainteneur

1. **Avant démarrage**, approuver ou réviser le plan sur un SHA identifié, autoriser la portée des études, nommer coordinateur et relecteurs, confirmer les machines et statuer sur le traitement DOC des deux liens historiques. Toute dépendance majeure demande son propre accord.
2. **Avant la façade historique**, décider des effets d’export, de l’entrée OCR/conversion en présence de zones en attente et du statut de livraison des formats non PDF. Autoriser explicitement ce périmètre applicatif et les éventuels correctifs historiques.
3. **Avant le Core**, examiner le rapprochement de preuves défini dans le [plan](MIGRATION_PLAN.md). Décider des ADR concernés, du moteur et de ses patches, des droits, du vérificateur hors ligne, des limites IPC, de l’isolation, de la couverture deskew, de la fidélité DOCX et des cibles. Confirmer les cinq décisions avant G00. Un banc négatif impose révision.
4. **Avant activation**, statuer sur chaque porte et les écarts de parité, notamment signatures, objets importés, expurgation et tolérances mesurées. Aucun contournement de licence ou d’intégrité.
5. **Avant suppression**, visa spécifique, daté, au périmètre et aux SHA de 801 après les sept verrous. L’absence de preuve maintient les deux profils. Après retrait autorisé, reconstruire et requalifier. L’intégration vers main et la publication demandent encore deux autorisations distinctes.

## 7. Contrôles de remise

Depuis la racine du worktree, Python 3.11+ et historique Git local. Le script de comparaison est indépendant du calcul de rangs de [check.py](check.py). Les deux instantanés sont lus sans modification.

```bash
python -B docs/migration-native/check.py
sha256sum --quiet -c docs/migration-native/fixtures.sha256
python -B scripts/check-doc-links.py
```

```python
from pathlib import Path
from subprocess import check_output
import re
source = "4626770b675abf2ba8f81222161b82730659f570"
path = "docs/migration-native/TICKET_REGISTRY.md"
def parse(text):
    rows = (s.strip("|").split("|") for s in text.splitlines() if s.startswith("| [MIG-"))
    return {re.search(r"MIG-(\d{3})", c[0])[1]: set(re.findall(r"MIG-(\d{3})", c[5]))
            for c in rows}
def analyze(g):
    past, rank, counts = {}, {}, {}
    while len(rank) < len(g):
        ready = {k for k in g if k not in rank and g[k] <= rank.keys()}
        assert ready, "cycle ou parent absent"
        for k in ready:
            past[k] = g[k].union(*(past[p] for p in g[k]))
            rank[k] = 1 + max((rank[p] for p in g[k]), default=0)
            counts[k] = sum(counts[p] for p in g[k] if rank[p] == rank[k]-1) or 1
    assert past["909"] == g.keys() - {"909"}
    print(len(g), sum(map(len, g.values())), rank["909"], counts["909"],
          len(g)*(len(g)-1)//2 - sum(map(len, past.values())))
    return past
old = parse(check_output(["git", "show", source + ":" + path], text=True))
new = parse(Path(path).read_text())
before, after = analyze(old), analyze(new)
for key in "019 109 209 309 409 509 609 709 801 809 909".split():
    assert before[key] <= after[key], key
assert new.keys() - old.keys() == {"020"} and not old.keys() - new.keys()
print("11 revues, aucun ancêtre perdu")
```

- **Contrôle du dossier** · 71 fiches de 17 rubriques, 82 critères supplémentaires, correspondance modèle/effort/revue, 796 liens locaux vérifiés, 13 opérations HTTP et 29 enregistrements uv. Les 34 empreintes de fixtures sont inchangées. Les 70 cahiers historiques et leurs journaux ont été comparés à la base hors §15.
- **Graphe et garde-fous** · comparaison des onze fermetures, détection des cycles, dépendances redondantes et binômes incompatibles. Dix-huit mutations en mémoire rejetées, dont décision absente ou invalide, SHA inexistant, double réservation, prérequis inachevé, modèle divergent, escalade absente et revue déconnectée. Le contrôle résout les SHA complets et vérifie leur ascendance à HEAD. Il ne vérifie ni la légitimité d’un approbateur ni la réalité d’un test.
- **Liens globaux** · code 1 avant modification (863 liens) et après indexation (1 090 liens). Les deux erreurs sont inchangées sur `docs/architecture/THIRD_PARTY_NOTICES.md:32` et `docs/getting-started/WINDOWS_PREVIEW.md:61`, tous deux vers `RELEASE_006.md`. Aucune dérogation accordée ici. Traiter ces deux références dans leur périmètre ou autoriser une exception DOC bornée. Toute nouvelle erreur reste bloquante.
- **Périmètre** · contrôles documentaires, syntaxe du guide, Ruff du vérificateur et Git uniquement. Aucune exécution des commandes de lancement, des bancs ou des tests applicatifs. Vérifier la remise avec `git show --stat HEAD`, `git diff --check 4626770..HEAD`, `git status --short --branch` et `git worktree list`. Le commit local se repère par le sujet `docs(migration): prepare ARCH-003 execution plan and evidence gates`.
