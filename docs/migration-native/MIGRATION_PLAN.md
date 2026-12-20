# Ordre, critères de passage et restauration

**20 décembre 2026** · Le mainteneur remplace la séquence des 71 tickets par [MIG-MVP-001](tickets/MIG-MVP-001_NATIVE_BACKEND_MVP.md). Le graphe historique reste un référentiel de couverture. Les droits, les contraintes d’intégrité et les revues demeurent applicables.

**PLAN_APPROVED** · [Décision du mainteneur du 15 décembre 2026](PLAN_APPROVAL.md) sur `be3a13f56ba0c72282a040cc21c2118e9974bf20`. Le [registre](TICKET_REGISTRY.md) fixe le statut de chaque ticket. Le [graphe](DEPENDENCIES.md) décrit les dépendances et conflits. Le lancement progressif est autorisé après réservation et satisfaction des conditions ci-dessous. Les visas particuliers restent requis. G00 doit intervenir avant les lots métier.

## Conditions d’entrée par phase

Ce plan intègre les amendements documentaires [ARCH-003](ARCH-003_PLAN_REMEDIATION.md). L’état technique des six blocages reste ouvert. Chaque ligne s’ajoute aux dépendances du registre. Seul un prérequis DONE intégré, avec preuves applicables à la base, est utilisable. Le rang n’accorde aucune permission. Une étude négative peut être documentée, mais ne libère pas la voie rejetée. Le coordinateur bloque les consommateurs tant que l’arbitrage manque.

| Avant de réserver | Preuves et décisions nécessaires |
|---|---|
| Études MIG-001 à MIG-005 | Accord sur le plan et lancement progressif enregistrés. Confirmer les ressources autorisées, la réservation et le tiers de revue. Appliquer le [guide de lancement](FIRST_WAVE.md) |
| Bancs MIG-020, MIG-006 et MIG-009 | Dès 001, 020 peut étudier les triples autorisés sur banc isolé. 006 exige aussi le corpus 003. 009 attend 003 et le schéma 005. Vérifier séparément le droit d’utiliser chaque dépendance. Aucune attente globale de 002 pour ces bancs |
| Bancs MIG-007, MIG-008, MIG-017, MIG-018 | Après preuve 006, bancs distincts pour sûreté, OCR et DOCX. La mesure IPC attend aussi 002 et 005. Une alternative majeure requiert autorisation préalable |
| Façade historique MIG-011 puis MIG-016 | Accord explicite sur ce travail applicatif limité, droits 001, mesures 002, contrat 005 et comparateur 009. Trancher B3, entrées OCR/conversion et compatibilité ADR-003/004. Conserver le mode historique par défaut. 016 exige en plus 004 et une décision par cause. Aucune capacité native activée |
| Core MIG-010 | **Décision technique intermédiaire** ci-dessous, distincte du visa d’étude. Sans elle aucun branchement au produit de la voie native |
| Supervision et CI MIG-012/013 | 010 intégré et contrat figé. 012 attend aussi 011, choix de processus, plafonds et règles d’autorisation décidés. 013 dispose de runners autorisés. Réserver les écritures communes |
| MIG-014/015 puis G00 | 012 et 013 intégrés, cibles accessibles. 014 pilote le binaire de test, 015 assemble séparément les profils applicatifs. 019 rapproche leurs preuves installées, les décisions des cinq ADR et la référence après 016 |
| Documents MIG-101/102 et diagnostic MIG-602 | G00 positif. 602 consomme les événements existants sur les seules capacités livrées. Le mainteneur décide de la politique des signatures en 100 avant 106, 106 précède 107. Interdire toute sortie non qualifiée |
| Graphisme, widgets, OCR et ressources | G01 positif pour 201–203, lecture 302, OCR 501, optimisation 601. 303 reste dans son module de test. 502 attend 501. Extraction 403 après 203, sans écriture partagée |
| Annotations et opérations sensibles | G02 avant 301 et 401. 401 exige aussi 501. 304 réunit 301 et 303. 402 et 404 travaillent en profil de test. G03 ne suffit pas à autoriser la copie sécurisée. 405 exige G03, 402 et 404. Sorties en quarantaine puis contre-expertise 406 et G04 avant activation |
| Jonction OCR et conversions, résilience | G04 et les encodeurs 503, 504, 506 avant G05. G05, 601 et 602 avant 603. Rejouer toutes les capacités avant G06 |
| Installations puis répétition | G06 avant 701–703 sur la même définition du produit. 704 réconcilie les trois cibles. G07 avant 801. Maintenir les deux profils |
| Retrait puis validation | Sept verrous et 801 avant 802, puis 803 et G08 sur produit reconstruit. G08 avant 901 et 902. Guides uniquement externes au paquet pour rester parallèles. G09 exige les deux sur la même candidate |

### Décision technique intermédiaire avant MIG-010

Le coordinateur rapproche les preuves déjà intégrées de 007, 008, 009, 017, 018 et 020 avec celles de 001, 002, 003, 005 et 006. Sous la réservation des bancs, il fait rejouer les commandes fournies sur les mêmes variantes. Consigner dans les revues §17 des études concernées les SHA, résultats, écarts, responsable et référence de décision. Aucun développement implicite à cette jonction. Si une adaptation est nécessaire, suspendre, faire amender le ticket concerné et rejouer avant décision.

- **B1/B2.** GREF concluant sur objets non vides et matrice des primitives, ownership et erreurs C, y compris les fermetures des writers réellement retenus. Le mainteneur décide de l’adaptateur et des éventuels patches.
- **B5/B6.** Rapprocher les versions et ABI de 006 et 020. Rejouer le cas OCR réel de 017 avec le protocole de 007. Statuer sur le profil de build, l’isolation, les seuils de saturation, les ressources et les délais par OS.
- **B3/B4.** Définir les responsabilités de publication, la portée du reçu et le contrôle de confidentialité hors ligne. Décider du coût et des droits d’un éventuel second parseur. Aucun composant non autorisé.
- Acter les choix engageant le Core, les contrats et les interfaces OCR/DOCX dans les ADR concernés sur décision du mainteneur, avec autorisation d’implémentation bornée. Aucun désaccord ouvert ne doit être figé dans le Core. Les preuves produit et les visas ultérieurs restent nécessaires.

## Chemin de livraison

| Lot et revue | Travail à intégrer | Preuve GO et arrêt spécifique |
|---|---|---|
| 00 · MIG-019 | audit de droits, mesure desktop, corpus, défauts et schéma, puis paquet témoin MIG-020, essais ABI/IPC/OCR/DOCX, comparateur, Core, façade, supervision, CI et assemblage précoce | ADR décidés, sources et composants autorisés, baseline avant tout changement applicatif, génération fiable, reprise démontrée et WebView réelle par cible. Aucune capacité métier ouverte par simple compilation |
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

- MIG-001 à MIG-005 constituent la première vague éligible. L’attribution nominative est centralisée. Aucune migration applicative avant mesures de référence du périmètre et licence du composant. Les recherches initiales sont isolées, aucun prototype promu directement. Une absence de paquet historique sur un OS demande une décision documentée sur la référence comparable, par exemple shell source avec backend historique sur ce même OS. Aucune dérogation implicite.
- MIG-020 et MIG-006 à MIG-008 étudient dépendances, risques FFI et coût du worker. MIG-017 et MIG-018 conditionnent les options OCR et DOCX. Changement de moteur, de fonctionnalités, coût de licence, dépendance majeure, contrat ou affaiblissement d’intégrité imposent arbitrage humain et révision des tickets liés. G00 n’est pas franchi sur un simple plan de résolution.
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

MIG-801 produit une ligne par artefact, OS et architecture, croisant les opérations et les parcours applicables, y compris refus et usages expérimentaux. Joindre R01–R22 mis à jour, H1–H7, visas intégrité, inventaires des archives imbriquées, modules chargés, processus et appels PATH, installation et mise à niveau hors ligne, restauration de profils v1/v2 sur copies et état de chaque jeton d’engagement. Toutes les sources doivent conserver leur empreinte. Un seul manque suspend le retrait. Toute nouvelle signature, ressource ou réconciliation avec main impose de revoir les preuves concernées.

Un candidat de qualification natif seul est nécessaire **avant** le retrait du profil historique. La variante transitoire et la référence restent constructibles jusque-là. La suppression des chemins de production n’impose pas la suppression des outils Python de QA. Le [futur viewer](FUTURE_RENDERER.md) ne figure dans aucun verrou.
