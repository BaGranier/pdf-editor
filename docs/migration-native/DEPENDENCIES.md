# Graphe exécutable et coordination

Les arêtes exactes sont les dépendances obligatoires du [registre](TICKET_REGISTRY.md). Sens prérequis **vers** consommateur, toutes cumulatives et **intégrées** avant la session du ticket consommateur. Une conception ou preuve reste obligatoire même sans import de code. Le graphe autorise plusieurs ordres. Le [protocole séquentiel](FIRST_WAVE.md) conserve un seul ticket en cours dans le checkout partagé. Le [plan](MIGRATION_PLAN.md) indique les décisions. L’état d’exécution et la disponibilité réelle ne se déduisent pas du rang.

```text
Exemple dans /workspace, sous réserve des visas et des moyens
  Session MIG-003 → remise au coordinateur
  Session MIG-005 → remise au coordinateur
  Session MIG-009 → seulement après revue et intégration des deux parents DONE
```

## Vagues au plus tôt

Version ARCH-003, **71 tickets, 104 arêtes directes, 34 niveaux**. [Première vague, commandes et prompts](FIRST_WAVE.md). Les [conditions d’entrée](MIGRATION_PLAN.md) s’ajoutent aux liens du graphe. Les cinq racines sont passées à READY pour réservation lors de l’[approbation du plan](PLAN_APPROVAL.md). Seul le registre donne leur état courant.

Rang = 1 + maximum du rang des prérequis, racines au rang 1. Les IDs sont abrégés par leur numéro. Le [contrôle](check.py) compare cette table au calcul réel. L’intégrateur ordonne les écritures partagées même à rang égal. Les vagues n’imposent pas de barrière globale. En particulier les recherches OCR/DOCX ne doivent pas retarder une tâche indépendante du même rang.

<!-- WAVES -->
| Rang | Tickets indépendants sous réserve des verrous |
|---|---|
| 1 | 001, 002, 003, 004, 005 |
| 2 | 006, 009, 020 |
| 3 | 007, 008, 011, 017, 018 |
| 4 | 010, 016 |
| 5 | 012, 013 |
| 6 | 014, 015 |
| 7 | 019 |
| 8 | 101, 102, 602 |
| 9 | 100, 103, 105 |
| 10 | 104, 106 |
| 11 | 107, 108 |
| 12 | 109 |
| 13 | 201, 202, 203, 302, 501, 601 |
| 14 | 204, 303, 403, 502 |
| 15 | 205, 503, 504, 505 |
| 16 | 209, 506 |
| 17 | 301, 401 |
| 18 | 304, 402, 404 |
| 19 | 309 |
| 20 | 405 |
| 21 | 406 |
| 22 | 409 |
| 23 | 509 |
| 24 | 603 |
| 25 | 609 |
| 26 | 701, 702, 703 |
| 27 | 704 |
| 28 | 709 |
| 29 | 801 |
| 30 | 802 |
| 31 | 803 |
| 32 | 809 |
| 33 | 901, 902 |
| 34 | 909 |
<!-- END WAVES -->

Un des plus longs chemins compte 34 sommets, **sans pondération temporelle**, avec branches de même longueur. Vérifier par `python docs/migration-native/check.py`. La voie OCR/DOCX peut devenir déterminante si les essais nécessitent une autre technologie ou si une machine manque.

<!-- CHAIN -->
001 → 006 → 007 → 010 → 012 → 014 → 019 → 101 → 100 → 106 → 107 → 109 → 201 → 204 → 205 → 209 → 301 → 304 → 309 → 405 → 406 → 409 → 509 → 603 → 609 → 701 → 704 → 709 → 801 → 802 → 803 → 809 → 901 → 909
<!-- END CHAIN -->

### Tous les tickets du chemin critique à durées unitaires

<!-- CRITICAL -->
2 304 chemins maximaux, 47 tickets concernés.

001, 003, 006, 007, 008, 010, 012, 013, 014, 015, 017, 018, 019, 100, 101, 102, 103, 106, 107, 108, 109, 201, 203, 204, 205, 209, 301, 304, 309, 405, 406, 409, 509, 603, 609, 701, 702, 703, 704, 709, 801, 802, 803, 809, 901, 902, 909
<!-- END CRITICAL -->

Un ticket appartient à cette liste s’il est sur au moins un plus long chemin. Le contrôle remonte de 909 vers tous les parents de rang immédiatement inférieur et additionne les chemins de même longueur. Utiliser les durées observées et la disponibilité des hôtes dès les premières revues.

MIG-501 commence après G01, car son moteur de reconnaissance sert aussi à MIG-401. La preuve MIG-017 précède G00, la livraison OCR rejoint G05 par MIG-509. Le chemin en parallèle de G02 ne doit pas écrire le répartiteur commun ou les modèles de géométrie. Même principe pour MIG-506 pendant les formulaires. Le branchement de chaque capacité passe par la revue de lot après tests, avec activation uniquement en profil de test pendant sa réalisation.

## Modifications par rapport à ARCH-002

Chaque ligne indique les parents directs, avec le numéro abrégé. Les preuves consommées restent obligatoires même lorsqu’elles arrivent par un parent intermédiaire. Les 52 autres listes historiques restent inchangées.

| Consommateur | Anciens parents | Nouveaux parents | Justification ou jonction préservée |
|---|---|---|---|
| 020 | nouveau | 001 | Banc autonome sur fixture existante dès le visa des composants. Pas de dépendance aux mesures ni au nouveau corpus |
| 007 | 005 | 002, 005, 006 | Coût du vrai calcul rapporté aux budgets et au contrat |
| 010 | 002, 005, 007, 008, 009 | 007, 008, 009, 017, 018, 020 | 002 et 005 via 007, impact OCR/DOCX et compilation avant engagement de l’ABI |
| 011 | 002, 005, 009 | 001, 002, 009 | Droits avant application, contrat 005 via 009. Façade historique isolée du Core |
| 015 | 001, 012, 013 | 012, 013 | 001 via 020 et 010. Le paquet applicatif exige toujours supervision et CI |
| 019 | 014, 015, 016, 017, 018 | 014, 015, 016 | 017 et 018 vérifiés plus tôt via 010. Relecture des preuves à G00 |
| 106 | 103 | 100, 103 | Politique de signatures obligatoire dès la finalisation |
| 109 | 100, 104, 105, 107, 108 | 104, 105, 107, 108 | 100 via 106 puis 107 et 108 |
| 302 | 209 | 109 | Lecture seule sur géométrie figée. 303 écrit en module isolé. 301 conserve 209 et rejoint 303 en 304 |
| 401 | 309, 017, 501 | 209, 501 | Index sur graphisme et OCR, 017 via 010 et G00. Les widgets restent requis avant 405 |
| 403 | 309 | 203 | Extraction sur fontes figées, sans mutation du graphe. 404 reste en test |
| 405 | 402, 404 | 309, 402, 404 | Réunir explicitement G03 et les deux voies avancées avant reconstruction |
| 501 | 109, 017 | 109 | 017 déjà intégré avant 010. Rejouer la preuve OCR et sessionOnly |
| 505 | 502, 018 | 502 | 018 déjà intégré avant 010. Conserver 505 → 506 pour le conteneur commun |
| 601 | 509 | 109 | Gestion de file sur capacités livrées, essais complets reportés à 603 |
| 602 | 509 | 019 | Événements de 012 figés, diagnostic sur fonctions présentes |
| 603 | 601, 602 | 509, 601, 602 | Exiger toutes les fonctionnalités avant l’injection de pannes complète |
| 902 | 901 | 809 | Campagne sur artefacts figés, sous condition que les guides soient hors build |
| 909 | 902 | 901, 902 | Guides et campagne réunis. Au moindre impact des guides sur les octets, rétablir 901 → 902 par amendement et requalifier |

### Profondeur cumulée

| Changement successif | Arêtes | Niveaux | Explication |
|---|---|---|---|
| Base ARCH-002 | 103 | 39 | 70 sommets |
| 020, décisions amont, signatures, retrait des liens transitifs | 102 | 39 | Un sommet supplémentaire. Aucune réduction imputée au seul nettoyage transitif |
| Lecture AcroForm dès 109 | 102 | 38 | La chaîne 302 → 303 avance pendant le graphisme |
| Index et extraction anticipés, G03 reporté à la jonction 405 | 102 | 36 | Les deux niveaux d’analyse avancent pendant la fin des formulaires |
| File et diagnostic anticipés, G05 exigé en 603 | 103 | 35 | 603 suit immédiatement la convergence fonctionnelle si les deux modules sont prêts |
| Guides externes et campagne simultanés | 104 | 34 | 909 agrège les deux résultats |

La largeur théorique passe de 7 à 9 par couplage biparti sur la fermeture transitive. Exemple de neuf tickets sans ordre mutuel si les prérequis sont déjà intégrés et que certains travaux ont été différés, 201, 202, 203, 302, 503, 504, 505, 601 et 602. Au plus tôt, le pic vaut six au rang 13. L’équipe doit réserver séparément les modules, hôtes et revues pour exploiter ce parallélisme.

Les étapes d’anticipation supposent des interfaces réellement stables, des relecteurs disponibles et des zones d’écriture distinctes. En cas de chevauchement, réserver séquentiellement le fichier ou suspendre et recalculer le graphe avant toute modification de contrat. La revue G02 demeure nécessaire pour assembler les annotations locales. Le conteneur OOXML commun reste demandé avant le mode éditable. Le retrait 801 → 802 → 803 → 809 reste strictement séquentiel. Les [contrôles de comparaison](ARCH-003_PLAN_REMEDIATION.md) vérifient la conservation des ancêtres des revues.

## Verrous et propriétaires fonctionnels

| Contrat, fichiers à réserver | Propriétaire de conception puis gardien | Règle de parallélisme |
|---|---|---|
| Modèle v1, options, erreurs, événements, code généré et payload | MIG-005 puis intégrateur contrats | version et témoins figés avant MIG-009, MIG-010 et MIG-011. Un seul auteur modifie le schéma par amendement |
| Corpus, hashes, oracles et jeux de référence | MIG-003 puis QA MIG-009 | MIG-004 peut seulement lire les fixtures présentes. Les ajouts futurs utilisent des sous-dossiers réservés |
| Cargo.toml, Cargo.lock, build.rs, unsafe et versions C | MIG-010 puis responsable Core | implémentations par module, réservation exclusive pour dépendance, feature ou modification de registre de modules. MIG-006, MIG-007, MIG-008, MIG-017, MIG-018 et MIG-020 ont chacun leur banc isolé |
| api, App.tsx, desktop/files.ts et capacités frontend | MIG-011 puis référent frontend | isoler la façade avant migration. MIG-016 et MIG-010 sur domaines différents. Toute modification d’App.tsx, JSX commun ou préférences est sérialisée |
| lib.rs, permissions, cycle worker et protocole | MIG-012 puis référent shell | séparer MIG-013 sur workflows. MIG-014 et MIG-015 ne partagent ni config ni script, commit commun au préalable si nécessaire |
| Géométrie, sources et graphe PDF | MIG-102, MIG-101 puis MIG-103 | types figés avant portages, aucune modification concurrente du pipeline de composition. MIG-100 observe les signatures sans écrire la composition |
| Finalisation, publication, ordre et reçus | MIG-106, MIG-107, MIG-209 puis MIG-405 selon domaine | MIG-107 côté shell et MIG-108 côté Core. Fusion des couches par un seul intégrateur. Expurgation jamais activée avant MIG-406 |
| OCR, providers et conversions | MIG-501 puis MIG-502 | API commune figée avant TXT/HTML, images et DOCX. Chacun modifie son encodeur. Le conteneur OOXML visuel précède l’éditable |
| CI, bundles, notices et manifeste final | MIG-013, MIG-015 puis intégrateur distribution | MIG-701 à MIG-703 possèdent les overrides spécifiques. Séquencer la configuration de base, package.json et les locks par un seul propriétaire, puis MIG-704 |
| Modules de lecture, formulaires, texte et index | MIG-302/303, MIG-403, MIG-401 | lecture sur interfaces figées, chaque module possède ses tests. Écriture du répartiteur et de la composition par un seul intégrateur à la jonction |
| Diagnostic, files et annulation | MIG-602 puis MIG-601 sur modules distincts | ni modification parallèle des événements ni réglage global pendant une mesure. Rejouer sur toutes les capacités en MIG-603 |
| Guides et campagne | MIG-901 et MIG-902 | fichiers de guides hors build, mêmes artefacts gelés, hôtes d’essais réservés séparément |
| Registre, arbitrages, mises à jour de ce graphe | coordinateur mandaté | verrou exclusif et commit de réservation central. Chaque agent n’écrit que son ticket et ses fichiers convenus |

Les mentions de parallélisme dans les tickets désignent des possibilités de planification, jamais la permission de modifier simultanément un fichier commun. Si une interface manque, suspendre, faire approuver et intégrer un prérequis dédié, puis recalculer la fermeture. Protéger les ports et machines, une seule mesure de performance par hôte réservé. Les travaux indépendants de main (documentation utilisateur non liée, ergonomie sans changement de contrat, corrections séparées) suivent leurs propres branches. Une nouveauté produit ou une montée de dépendance impose relecture du delta, inventaire et réconciliation explicite selon [AGENTS](AGENTS.md).
