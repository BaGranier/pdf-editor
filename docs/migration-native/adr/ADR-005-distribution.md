# ADR-005 — Distribution hors ligne et retrait conditionnel

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

La distribution actuelle embarque un sidecar gelé et des ressources OCR. Les workflows Linux ne valident pas les trois systèmes. Voir [constats et limites](../LICENSE_REVIEW.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Assembler tôt des profils de cohabitation et de qualification native. Vérifier droits, sources, ABI et machine propre par cible. Retrait après les sept verrous, puis requalification des paquets et référence Python limitée à la QA.

## Conditions de décision proposées par ARCH-003

MIG-001 fixe les variantes et triples soumis à autorisation, MIG-002 qualifie les références et hôtes. Dès MIG-001 intégré, MIG-020 construit un paquet témoin isolé Rust/C sans Python à l’usage. Avant G00, MIG-015 doit produire sur arbres propres les deux profils applicatifs, y compris build.rs, scripts, vérificateurs, overrides, amorçage et ressources. Interdire faux binaire, URL fictive ou repli implicite. Vérifier association installée en MIG-019. Contrôler par cible les archives, les processus, les modules chargés et les appels PATH. Requalifier après signature ou changement de hash. Maintenir le profil historique jusqu’au visa de MIG-801. Les décisions de retrait, d’intégration sur main et de publication restent distinctes.

## Alternatives

Installer Python ou OCRmyPDF chez l’utilisateur viole la cible. Remplacer DOCX éditable par le seul mode visuel ou livrer avant accès au matériel ne démontre pas la parité.

## Conséquences et réexamen

Maintenir temporairement deux chaînes. Rouvrir sur changement de modèle, triplet, dépendance, licence ou disponibilité hors ligne. Aucun paquet ni API Core publié par ce plan.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-015, MIG-017, MIG-018, MIG-704, MIG-801, MIG-809. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
