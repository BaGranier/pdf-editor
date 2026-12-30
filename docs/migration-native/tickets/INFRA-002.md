# INFRA-002 — Montage persistant du corpus PDF privé

Mandat direct du 30 décembre 2026. Réutiliser `QA_PRIVATE_SOURCE` et le
marqueur d'INFRA-001 pour monter un dossier dédié en lecture seule à
`/workspace/data/input/qa-private/` lors de la création du runtime Podman.
Conserver le choix local hors Git et hors checkout de session. Préserver la
copie contrôlée et les réserves et preuves historiques d'INFRA-001.

Inspecter arrêt, application, reprise et renouvellement. Refuser les sources
ambiguës, liens et dossiers trop larges, ainsi que toute destination qui
masquerait une copie ou un chemin suivi. Garder les privilèges et les archives
existants. Aucun dossier réel ni document privé utilisé pour la qualification.

Qualification : source autorisée, lecture seule et destination fixe, sans
configuration, refus sûrs, configuration conservée au redémarrage et dans un
nouveau clone après apply, absence du montage dans Git et les archives.
Distinguer contrôles simulés et exécution réelle. Préparer une recette USER
courte. DEV et FIX Terra Medium, QA Luna si disponible ou Terra Medium distinct.
Aucun build produit, nettoyage réel, push ni intégration.
