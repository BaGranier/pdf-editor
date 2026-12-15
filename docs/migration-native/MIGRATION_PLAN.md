# Ordre, critères de passage et restauration

**PLAN_APPROVAL_REQUIRED.** [Registre](TICKET_REGISTRY.md) = état officiel. [Graphe](DEPENDENCIES.md) = dépendances et conflits. Les gates ci-dessous définissent les décisions attendues. Aucune durée ni version cible. Un ticket en début de vague reste interdit tant que le mainteneur n’a pas donné son accord explicite dans une nouvelle demande. G00 doit intervenir avant les lots métier.

## Chemin de livraison

| Lot et revue | Travail à intégrer | Preuve GO et arrêt spécifique |
|---|---|---|
| 00 · MIG-019 | audit de droits, mesure desktop, corpus, défauts et schéma, puis essais ABI/IPC/OCR/DOCX, comparateur, Core, façade, supervision, CI et assemblage précoce | ADR décidés, sources et composants autorisés, baseline avant tout changement applicatif, génération fiable, reprise démontrée et WebView réelle par cible. Aucune capacité métier ouverte par simple compilation |
| 01 · MIG-109 | sources, droits, politique des signatures, géométrie, page plan, extraction, catalogue, liens, images-document, crypto, profils et Save | contrôle par lecteur tiers, destinations et erreurs transactionnelles sur mono et multi-documents. Stop si perte de source, de droits ou de révision |
| 02 · MIG-209 | assets, dessin, texte ajouté, paraphe, tampons, filigranes | recouvrements, rotation et transparence vérifiés normalement, en présentation et dans le PDF. Pas de conversion en bitmap pour éviter une difficulté de polices |
| 03 · MIG-309 | annotation, widget, lock et aplatissements | apparence, valeur et interactivité contrôlées indépendamment. Refus explicites préservés |
| 04 · MIG-409 | index, preuves, spans, réindexation, copie irréversible et contre-expertise | deuxième contrôle indépendant de l’expurgation jusque sur disque. Un résidu, une projection ambiguë ou une sortie non vérifiable bloque immédiatement |
| 05 · MIG-509 | OCR et six sorties logiques (TXT, HTML, PNG, JPEG, DOCX visuel et éditable) | intégration de la voie entamée après G01. Tous les modes fonctionnent hors ligne ou ont leur refus historique qualifié. Aucun mode supprimé ou dégradé sans arbitrage |
| 06 · MIG-609 | files, mémoire, concurrence, diagnostic local et injection de pannes | comparer le coût global aux budgets ratifiés. Aucun orphelin, blocage ou rejeu d’écriture |
| 07 · MIG-709 | installateurs et recettes propres par OS, audit des octets livrés | produits natifs de qualification sans Python, coexistence encore disponible dans le programme, inventaire et licences validés |
| 08 · MIG-801 puis MIG-809 | répétition et visa, retrait produit MIG-802, nettoyage CI MIG-803, nouveau build et contrôle | sept conditions ci-dessous avant retrait, puis preuves renouvelées sur les builds réellement nettoyés |
| 09 · MIG-909 | documentation, campagne complète du candidat figé et dossier de décision | autorisation humaine distincte pour tout merge principal puis pour publication. Aucune publication dans le programme de tickets |

Dès G00, tests et packaging accompagnent chaque lot. Avant GO, examiner au SHA d’intégration les témoins historiques et indépendants, écarts de [parité](FEATURE_PARITY.md), régressions UI, modes des deux moteurs, métriques, crashs, [risques](RISK_REGISTER.md), licences et validité des ADR. Consigner dans le ticket de revue qui tranche et pourquoi, sur quels OS et versions. Un NO-GO peut être un résultat utile d’étude mais ne satisfait pas une dépendance d’implémentation. Geler les descendants, préparer un amendement approuvé, nouveaux IDs si scission et recalcul du graphe avant reprise.

## Portes transversales

- Après accord du plan, MIG-001 à MIG-005 sont les racines à proposer au coordinateur. Aucune migration applicative avant mesures de référence du périmètre et licence du composant. Les recherches initiales sont isolées, aucun prototype promu directement. Une absence de paquet historique sur un OS demande une décision documentée sur la référence comparable, par exemple shell source avec backend historique sur ce même OS. Aucune dérogation implicite.
- MIG-006 à MIG-008 valident dépendances, risques FFI et coût du worker. MIG-017 et MIG-018 conditionnent les options OCR et DOCX. Changement de moteur, de fonctionnalités, coût de licence, dépendance majeure, contrat ou affaiblissement d’intégrité imposent arbitrage humain et révision des tickets liés. G00 n’est pas franchi sur un simple plan de résolution.
- Activation limitée à une combinaison complète de capacités acceptée. En cas d’écart, couper la capacité, geler les sorties, contrôler les destinations et restaurer le snapshot original. Refuser toute bascule silencieuse. Avant retrait, retour explicite au profil historique seulement pour une nouvelle opération. Si le défaut touche aussi l’historique, bloquer les deux. Après retrait, réinstaller hors ligne la dernière distribution qualifiée sur profil de test, vérifier lecture des données et sources sans écraser un fichier, puis soumettre la décision de restauration. Jamais de reset Git ni d’altération de l’original.
- Reprise après analyse de cause, ajout d’un test de non-régression, correction autorisée, nouvelle revue et requalification des combinaisons affectées. Une modification de main peut rouvrir l’audit d’un endpoint ou d’une dépendance. Procédure dans [AGENTS](AGENTS.md).

## G08 · Sept verrous cumulatifs avant MIG-802

1. Chaque A01–A13, fonction F01–F37, dépendance de production et worker auxiliaire dispose d’une réponse native validée ou d’une justification N/A préalablement approuvée pour l’outillage seul. Maintenir les fonctions expérimentales.
2. Chaque critère de parité et d’intégrité est satisfait, défauts bloquants résolus et vérifiés, seconde lecture du biffage signée.
3. Tests obligatoires et E2E natifs exécutés sur versions cibles, toute dérogation de test nominative, motivée, datée et bornée au SHA concerné.
4. Chaque profil de livraison visé fonctionne hors ligne sans Python installé ou requis, sans toolchain, y compris OCR et conversions. Mesures de l’arbre et des paquets disponibles.
5. Validation des droits, notices et sources correspondantes par artefact, incluant la fermeture native et les ressources.
6. Répétition du retour historique et de la restauration de session sur copies, journal d’engagement et contrôle des originaux concluants.
7. Approbation explicite du mainteneur de la **bascule définitive**, avec périmètre, SHA et date, distincte de celle du présent plan.

Un candidat de qualification natif seul est nécessaire **avant** le retrait du profil historique. La variante transitoire et la référence restent constructibles jusque-là. La suppression des chemins de production n’impose pas la suppression des outils Python de QA. Le [futur viewer](FUTURE_RENDERER.md) ne figure dans aucun verrou.
