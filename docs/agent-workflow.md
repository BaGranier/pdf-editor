# Réalisation et qualification par fonctionnalité

Le [registre de migration](migration-native/TICKET_REGISTRY.md) conserve une réservation unique avec la branche de session, la base Git, le périmètre, les prérequis et le responsable. Le [protocole du programme](migration-native/AGENTS.md) reste applicable. La [continuité Git](migration-native/CONTINUITE_GIT.md) décrit le transfert entre sessions. Les mandats ciblés utilisent le [modèle par fonctionnalité](migration-native/FEATURE_TICKET_TEMPLATE.md).

## Relais dans le même checkout

1. L’ORCHESTRATEUR confirme l’autorisation, réserve, puis transmet le ticket, la base et la liste des chemins autorisés.
2. DEV livre ses changements et ses contrôles rapides. L’ORCHESTRATEUR enregistre le SHA candidat et attend la fin de la phase avant d’ouvrir QA.
3. QA indépendante vérifie le candidat avec les critères et les oracles. Un échec confirmé va vers FIX, puis vers une nouvelle tentative QA. Un PASS admissible ouvre la recette USER.
4. Le mainteneur effectue la recette et consigne son visa. L’intégrateur applique uniquement la réalisation autorisée et vérifie le résultat avant l’inscription DONE.

| Rôle | Mission et écriture autorisée | Arrêt et remise |
|---|---|---|
| ORCHESTRATEUR | Vérifier autorité, base, SHA et portes. Écrire réservation, état, rapports et documentation de coordination. Tout correctif produit requiert un mandat DEV ou FIX. | Arrêter en cas de base divergente, de réservation concurrente, de périmètre litigieux ou d’échec bloquant. Remettre un mandat borné accompagné des références et du résultat attendu. |
| DEV | Implémenter le périmètre, lire les contrats et la base, ajouter les tests associés, écrire le rapport DEV. | Livrer le candidat, le diff, les résultats et les limites. Signaler toute exigence hors périmètre ou preuve manquante. |
| QA | Rejouer les critères et les oracles sur le SHA reçu. Écrire les tests de qualification additionnels autorisés et le rapport QA. Le rôle QA ne modifie pas le code produit et ne supprime ni n’affaiblit aucune assertion existante. | Remettre un verdict, les commandes, les résultats et les anomalies reproductibles. Arrêter devant une base divergente ou un environnement incompatible. |
| FIX | Corriger les anomalies confirmées dans le périmètre, écrire les tests de régression nécessaires et le rapport FIX. | Remettre un nouveau SHA avec la trace du défaut et du correctif. Toute correction produit exige une nouvelle qualification du candidat, dont les contrôles affectés et les non-régressions. |
| USER | Réaliser la recette indépendante sur les postes et fichiers autorisés, puis renseigner le visa humain et ses réserves. | Confirmer ou refuser sur le SHA de recette. Le mainteneur arbitre les exigences, exceptions et limites. |

DEV et QA sont deux exécutants distincts. Pour QA, préférer un contexte neuf. Transmettre d’abord le mandat immuable, le SHA candidat, les critères et l’environnement requis. Confier ensuite à FIX uniquement les anomalies établies et leurs reproductions. Un seul agent modifie le produit à la fois. Après deux cycles FIX → QA, consigner le blocage et la décision attendue du mainteneur. Toute évolution des exigences passe par un amendement approuvé et daté.

Dans le bac à sable Podman, le clone est monté sous `/workspace`. Les phases partagent les dépendances, les caches et les rapports autorisés. Garder le runtime et le checkout en place pendant les relais. `make agent-stop` relève du cycle du runtime et préserve le clone et l’état hôte. `make agent-apply` relève de la reprise autorisée par le mainteneur sur l’hôte, avec runtime arrêté et contrôles Git du lanceur. Voir [le cycle Podman](agent.md#agent-session-lifecycle).

Le coordinateur garde dans le journal du ticket l’état de reprise, la branche, le SHA de réservation, le dernier candidat, la phase en cours, les chemins de rapports et la prochaine action. Sortir les preuves nécessaires des temporaires du conteneur avant un arrêt. À la reprise, vérifier racine, branche, HEAD, état Git, réservation et disponibilité des preuves, puis reprendre la phase consignée. Suspendre et demander la confirmation du coordinateur si la reprise change l’identité, la base ou les chemins. La [politique de conservation](artifact-retention.md) décrit la promotion des preuves et le traitement des caches.

## État de reprise et registre

| État du registre | Conditions pour un ticket par fonctionnalité |
|---|---|
| BACKLOG | Le brief ou le mandat attend un prérequis ou un visa. L’inscription ne réserve aucun travail. |
| READY | Le coordinateur a confirmé autorisation et prérequis. Une réservation nominative reste nécessaire. |
| IN_PROGRESS | Une réservation active. Suivre la phase DEV, QA, FIX ou la préparation du dossier, chacun avec son propre résultat. |
| REVIEW | Le candidat et le rapport sont soumis. Revue indépendante ou résultat de revue à instruire sur le SHA exact. |
| VALIDATED | La revue indépendante est satisfaite sur le candidat. USER et autorisation d’intégration restent des champs explicites. |
| BLOCKED | Un échec, un accès manquant, une incompatibilité ou un arbitrage empêche la progression. Indiquer le critère encore ouvert et la condition de reprise. |
| DONE | L’intégrateur a appliqué le candidat autorisé après le visa ou l’exception écrite du mainteneur, vérifié l’état intégré et enregistré les SHA. |

Dater chaque tentative et conserver l’historique. Reporter séparément `base_sha`, `candidate_sha`, `qa_tested_sha`, le SHA de recette, `integrated_sha` et les résultats des quatre étapes. DEV IMPLEMENTED atteste la réalisation déclarée. QA PASS atteste la qualification indépendante exécutée sur son SHA. USER ACCEPTED porte la décision du mainteneur. INTEGRATED porte l’application vérifiée. Un contrôle omis reste NOT_RUN, même si d’autres contrôles mécaniques passent. Une assertion obligatoire en échec ferme la porte. Une exception du mainteneur doit délimiter le SHA, l’essai, le motif, le risque, la compensation et les critères restant ouverts, avec date de réexamen. Elle conserve le résultat réellement observé.

L’autorisation explicite de passer au prochain ticket fonctionnel peut établir
l’acceptation implicite du périmètre livré. L’ORCHESTRATEUR consigne la clôture,
la date, le SHA et les réserves au registre selon la [convention de
clôture](migration-native/AGENTS.md#clôture-sur-autorisation-de-passage).
Le compte rendu de recette USER, les verdicts QA et l’état d’intégration
conservent leurs propres preuves.

## Modèles et exécution

| Phase | Préférence à vérifier dans le lanceur |
|---|---|
| ORCHESTRATEUR | Terra ou Sol Medium |
| DEV | Terra ou Sol Medium/High selon difficulté. Appliquer le profil du ticket et les règles historiques pour les missions MIG. |
| QA | Luna si réellement proposé. Les scripts déterministes couvrent les contrôles mécaniques et servent de preuves à l’exécutant indépendant. |
| FIX | Terra ou Sol selon l’anomalie. |
| Escalade | Astra ponctuellement pour une difficulté d’architecture ou un blocage complexe établi. Demander l’accord du mainteneur si le coût ou le périmètre change significativement. |

Observation du 28 décembre 2026 pour WORKFLOW-001. Le lanceur Codex de cette session expose un mandat textuel, l’héritage du contexte ou un contexte neuf et, avec contexte neuf, les champs de sélection du modèle et de l’effort. Terra, Sol et Astra figurent au catalogue. Luna n’y était pas proposé. La sélection est propre au lanceur et à la session. Les cibles Make et `scripts/agent.py` lancent des harnais Codex ou Claude Code dans le clone partagé, sans profils versionnés de roster par phase. L’automatisation de sélection pour d’autres lanceurs reste à qualifier. Les mandats textuels suffisent pour une reprise manuelle séquentielle sans modifier les configurations personnelles.

Le coordinateur note le modèle et l’effort réellement observables à chaque phase et les tokens seulement si le lanceur en donne le relevé par rôle. Il transmet un contexte ciblé, privilégie les contrôles rapides en DEV, proportionne la campagne QA au risque, réutilise les caches actifs et garde les logs sur disque. Si le modèle préféré est indisponible, confier le mandat et le SHA à un autre relecteur distinct explicitement autorisé. Garder QA à NOT_RUN tant qu’aucun relecteur habilité n’a exécuté la qualification ou si le mandat exige exclusivement un modèle indisponible. Les scripts déterministes peuvent être lancés et leurs résultats consignés en attendant cette revue. La recette USER reste une étape humaine séparée.

## Exemple pédagogique PAGES-001

Ce scénario sans réservation illustre une fiche utilisant le [modèle par fonctionnalité](migration-native/FEATURE_TICKET_TEMPLATE.md). Les SHA entre chevrons sont à renseigner à partir d’une réservation et d’un candidat réels, et aucune preuve d’exécution n’est jointe à l’exemple.

- **Mandat** · Qualifier le déplacement d’une plage dans un catalogue passif. Profil desktop natif. Références F10–F13, MIG-103/104 et le [témoin GREF](migration-native/TEST_STRATEGY.md#gref--copie-extraction-fusion-et-greffe). Champ limité à la permutation et à l’historique. Les opérations de duplication, greffe et extraction font l’objet de [PAGES-002](features/README.md#briefs-à-instruire).
- **ORCHESTRATEUR → DEV** · Transmettre `<base_sha>`, branche, chemins autorisés, un C01 synthétique avec pages identifiables, labels, lien et signet, et un témoin hors contrat. Définir les attendus avant réalisation. Pour la plage B/C de A–B–C–D déplacée en tête, attendre B–C–A–D, lien et signet pointant vers les mêmes contenus après publication, et hash de la source identique. Un graphe hors contrat doit produire un refus explicite, sans modification ni destination créée.
- **DEV → ORCHESTRATEUR** · Remettre `<candidate_sha>` et le journal §16 avec commandes et résultats des tests rapides. Joindre l’inspection du plan de pages, une vérification d’annulation/rétablissement et le test de la publication sur copie.
- **ORCHESTRATEUR → QA** · Donner le mandat conceptuellement figé, `<candidate_sha>`, les témoins et les critères. Demander la reproduction en [WebView Tauri](getting-started/DEVELOPMENT.md#campagne-de-qualification-approfondie), un inventaire indépendant des pages et destinations avec pypdf et la validation structurelle de la copie avec `qpdf --check CHEMIN_COPIE`. Utiliser le [vérificateur MIG-MVP-004](../experiments/migration-native/MIG-MVP-004/verify.py) comme référence pour lire les destinations nommées. Avant réservation, fixer la commande adaptée au candidat et les versions dans la fiche. Pour un témoin refusé, relever l’état en mémoire, l’absence de destination et les hashes de source avant/après.
- **QA → FIX → QA** · Exemple d’anomalie à transmettre. Le signet atteint C dans la source et B dans la copie. Fournir l’identifiant du témoin et la commande qui relève les deux destinations, puis qualifier de nouveau le SHA corrigé, avec cas positif, refus et annulation.
- **QA → USER** · Après un PASS admissible, remettre le SHA qualifié et la recette (5 à 10 minutes hors build). Démarrer avec `npm --prefix apps/desktop run native:start` si le binaire du SHA est préparé. Ouvrir le témoin positif, déplacer B/C, annuler puis rétablir, enregistrer une copie dans un dossier de test, la rouvrir et suivre le signet. Répéter sur le témoin refusé, vérifier le message et l’absence de copie. Le mainteneur renseigne son verdict et le SHA, puis décide de l’autorisation d’intégration.
