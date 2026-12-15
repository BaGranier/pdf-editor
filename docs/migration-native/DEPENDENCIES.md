# Graphe exécutable et coordination

Les arêtes exactes sont les dépendances obligatoires du [registre](TICKET_REGISTRY.md). Sens prérequis **vers** consommateur, toutes cumulatives et **intégrées** avant création de la branche consommatrice. Une conception ou preuve reste obligatoire même sans import de code. Les lots sont des portes d’intégration de capacités, pas une sérialisation des études de domaines indépendants. Le [plan](MIGRATION_PLAN.md) indique les décisions. L’état d’exécution et la disponibilité réelle ne se déduisent pas du rang.

```text
main
  └─ migration/python-to-native
        ├─ migration/MIG-003-corpus       (après visa et réservation)
        ├─ migration/MIG-005-contrats     (autre worktree)
        └─ migration/MIG-009-comparateur  (après intégration des deux)
```

## Vagues au plus tôt

Rang = 1 + maximum du rang des prérequis, racines au rang 1. Les IDs sont abrégés par leur numéro. Le [contrôle](check.py) compare cette table au calcul réel. L’intégrateur ordonne les écritures partagées même à rang égal. Les vagues n’imposent pas de barrière globale. En particulier les recherches OCR/DOCX ne doivent pas retarder une tâche indépendante du même rang.

<!-- WAVES -->
| Rang | Tickets indépendants sous réserve des verrous |
|---|---|
| 1 | 001, 002, 003, 004, 005 |
| 2 | 006, 007, 009 |
| 3 | 008, 011, 017, 018 |
| 4 | 010, 016 |
| 5 | 012, 013 |
| 6 | 014, 015 |
| 7 | 019 |
| 8 | 101, 102 |
| 9 | 100, 103, 105 |
| 10 | 104, 106 |
| 11 | 107, 108 |
| 12 | 109 |
| 13 | 201, 202, 203, 501 |
| 14 | 204, 502 |
| 15 | 205, 503, 504, 505 |
| 16 | 209, 506 |
| 17 | 301, 302 |
| 18 | 303 |
| 19 | 304 |
| 20 | 309 |
| 21 | 401, 403 |
| 22 | 402, 404 |
| 23 | 405 |
| 24 | 406 |
| 25 | 409 |
| 26 | 509 |
| 27 | 601, 602 |
| 28 | 603 |
| 29 | 609 |
| 30 | 701, 702, 703 |
| 31 | 704 |
| 32 | 709 |
| 33 | 801 |
| 34 | 802 |
| 35 | 803 |
| 36 | 809 |
| 37 | 901 |
| 38 | 902 |
| 39 | 909 |
<!-- END WAVES -->

Un des plus longs chemins compte 39 sommets, **sans pondération temporelle**, avec branches de même longueur. Vérifier par `python docs/migration-native/check.py`. La voie OCR/DOCX peut devenir déterminante si les essais nécessitent une autre technologie ou si une machine manque.

<!-- CHAIN -->
001 → 006 → 008 → 010 → 012 → 014 → 019 → 101 → 103 → 106 → 107 → 109 → 201 → 204 → 205 → 209 → 302 → 303 → 304 → 309 → 401 → 402 → 405 → 406 → 409 → 509 → 601 → 603 → 609 → 701 → 704 → 709 → 801 → 802 → 803 → 809 → 901 → 902 → 909
<!-- END CHAIN -->

MIG-501 commence après G01, car son moteur de reconnaissance sert aussi à MIG-401. La preuve MIG-017 précède G00, la livraison OCR rejoint G05 par MIG-509. Le chemin en parallèle de G02 ne doit pas écrire le répartiteur commun ou les modèles de géométrie. Même principe pour MIG-506 pendant les formulaires. Le branchement de chaque capacité passe par la revue de lot après tests, avec activation uniquement en profil de test pendant sa réalisation.

## Verrous et propriétaires fonctionnels

| Contrat, fichiers à réserver | Propriétaire de conception puis gardien | Règle de parallélisme |
|---|---|---|
| Modèle v1, options, erreurs, événements, code généré et payload | MIG-005 puis intégrateur contrats | version et témoins figés avant MIG-009, MIG-010 et MIG-011. Un seul auteur modifie le schéma par amendement |
| Corpus, hashes, oracles et jeux de référence | MIG-003 puis QA MIG-009 | MIG-004 peut seulement lire les fixtures présentes. Les ajouts futurs utilisent des sous-dossiers réservés |
| Cargo.toml, Cargo.lock, build.rs, unsafe et versions C | MIG-010 puis responsable Core | implémentations par module, réservation exclusive pour dépendance, feature ou modification de registre de modules. MIG-006, MIG-007, MIG-008, MIG-017 et MIG-018 ont chacun leur banc isolé |
| api, App.tsx, desktop/files.ts et capacités frontend | MIG-011 puis référent frontend | isoler la façade avant migration. MIG-016 et MIG-010 sur domaines différents. Toute modification d’App.tsx, JSX commun ou préférences est sérialisée |
| lib.rs, permissions, cycle worker et protocole | MIG-012 puis référent shell | séparer MIG-013 sur workflows. MIG-014 et MIG-015 ne partagent ni config ni script, commit commun au préalable si nécessaire |
| Géométrie, sources et graphe PDF | MIG-102, MIG-101 puis MIG-103 | types figés avant portages, aucune modification concurrente du pipeline de composition. MIG-100 observe les signatures sans écrire la composition |
| Finalisation, publication, ordre et reçus | MIG-106, MIG-107, MIG-209 puis MIG-405 selon domaine | MIG-107 côté shell et MIG-108 côté Core. Fusion des couches par un seul intégrateur. Expurgation jamais activée avant MIG-406 |
| OCR, providers et conversions | MIG-501 puis MIG-502 | API commune figée avant TXT/HTML, images et DOCX. Chacun modifie son encodeur. Le conteneur OOXML visuel précède l’éditable |
| CI, bundles, notices et manifeste final | MIG-013, MIG-015 puis intégrateur distribution | MIG-701 à MIG-703 possèdent les overrides spécifiques. Séquencer la configuration de base, package.json et les locks par un seul propriétaire, puis MIG-704 |
| Registre, arbitrages, mises à jour de ce graphe | coordinateur mandaté | verrou exclusif et commit de réservation central. Chaque agent n’écrit que son ticket et ses fichiers convenus |

Les mentions de parallélisme dans les tickets désignent des possibilités de planification, jamais la permission de modifier simultanément un fichier commun. Si une interface manque, suspendre, faire approuver et intégrer un prérequis dédié, puis recalculer la fermeture. Protéger les ports et machines, une seule mesure de performance par hôte réservé. Les travaux indépendants de main (documentation utilisateur non liée, ergonomie sans changement de contrat, corrections séparées) suivent leurs propres branches. Une nouveauté produit ou une montée de dépendance impose relecture du delta, inventaire et réconciliation explicite selon [AGENTS](AGENTS.md).
