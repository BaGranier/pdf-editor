# FAMILLE-NNN — Résultat observable

| Champ | Valeur |
|---|---|
| Famille, type, priorité, taille | [Famille et couverture](../features/README.md), nomenclature du registre |
| Objectif et origine | Problème observable, signalement et témoin autorisé |
| Dépendances et portes | Tickets/SHA intégrés, parité Fxx, contrats, ADR, licences ou gates applicables |
| Profil et périmètre | Web historique, desktop historique ou natif, OS, chemins et interfaces autorisés |
| Hors périmètre | Opérations, profils et interfaces exclus du mandat |
| Réservation | Autorité, branche, SHA de base et de réservation, exécutants et créneau, à renseigner par le coordinateur |
| Configuration | Hôte, OS, versions, caractéristiques de build et chemins de preuve |

[Protocole du programme](AGENTS.md), [rôles et états](../agent-workflow.md), [stratégie QA](TEST_STRATEGY.md), [conservation des preuves](../artifact-retention.md) et [registre](TICKET_REGISTRY.md). Figer le mandat à la réservation et enregistrer tout amendement sous §15.

## Mandat et critères

| Critère | Témoin et action | Attendu observable et preuve |
|---|---|---|
| C1 · positif | Source et cas supporté | Résultat relu et oracle attendu |
| C2 · négatif | Cas hors contrat ou erreur | Refus légitime borné, message, état et sortie attendus |
| C3 · invariants | Sources et contenus voisins | SHA source avant/après pour les sources pertinentes, contenus non ciblés et relations préservés |
| C4 · non-régression | Parcours déjà qualifié et profil requis | Résultat comparé à la base et limites de la comparaison |

## DEV

Lister les points de code et contrats à inspecter, les livrables, les cas unitaires associés et les commandes de contrôle rapide existantes sur la base de départ. Transmettre la liste des chemins, le diff, le SHA candidat, les contrôles exécutés et les limites.

## QA indépendante

Pour chaque critère, préciser témoin, commande, résultat attendu, oracle et environnement. Identifier séparément tests unitaires, IPC simulée, vraie WebView/IPC Tauri, dialogues réels, paquet installé et matériel si requis. Pour une mutation PDF, prévoir réouverture et contrôle structurel ou visuel indépendant, ainsi que l’intégrité des sources. Relever les commandes, les versions, compteurs, codes de sortie et artefacts utiles pour chaque tentative sur le SHA candidat confirmé.

## FIX

Recevoir le critère, la reproduction, le SHA en échec et les chemins autorisés. Garder l’observation initiale, ajouter le correctif et le témoin de régression nécessaire. Faire requalifier le nouveau SHA avec les contrôles affectés et les non-régressions. Après deux cycles FIX → QA, rendre la décision au mainteneur.

## Recette USER

Cibler 5 à 15 minutes hors build. Indiquer comment lancer le candidat préparé, la configuration ou le poste attendu, le témoin, les gestes et l’attendu. Vérifier que les commandes existent sur le candidat. Réserver le verdict, le SHA de recette et les réserves au mainteneur. Aucune saisie par un agent.

## Git et preuves

Identifier les sources et témoins autorisés, les logs filtrés, captures et sorties nécessaires, leur emplacement et leurs empreintes. Indiquer les exclusions privées et la procédure de récupération. Commits locaux par périmètre, journal daté après les commits de réalisation, références d’origine et intégrées conservées. Toute intégration exige l’autorité décrite au registre.

## §15 Amendements approuvés

Entrées datées avec motif, décision et autorité, portée et critères complémentaires. Conserver le mandat initial.

## §16 Journal des tentatives et état de reprise

Une entrée par phase et tentative, avec date, auteur réel, modèle/effort observables, SHA, environnement, commandes, compteurs, codes, liens de preuve, limites et prochaine action. Garder les entrées précédentes. L’état de reprise indique aussi la branche, le SHA de réservation et la phase.

```yaml
base_sha:
candidate_sha:
qa_tested_sha:
user_tested_sha:
phase:
dev: PENDING # IMPLEMENTED | PARTIAL | BLOCKED
qa: NOT_RUN # PASS | FAIL | PARTIAL | BLOCKED
user: NOT_RUN # ACCEPTED | REJECTED | PARTIAL
integration: PENDING # AUTHORIZED | INTEGRATED
integrated_sha:
next_action:
```

## §17 Revue, visa et intégration

Entrées datées distinctes pour le relecteur indépendant, USER et l’intégrateur. Renseigner SHA et verdict, anomalies et requalification, visa ou exception autorisée, application des SHA ordonnés et contrôles sur le SHA intégré. Le registre seul porte le statut officiel.

Si le mainteneur autorise explicitement le passage au ticket fonctionnel
suivant, joindre la date, la source de l’autorisation, le SHA de la livraison
et les réserves au relevé de clôture du registre. Appliquer la [convention de
clôture](AGENTS.md#clôture-sur-autorisation-de-passage) et conserver séparément
le résultat de recette et le SHA intégré.
