# ADR-005 — Distribution hors ligne et retrait conditionnel

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

La distribution actuelle embarque un sidecar gelé et des ressources OCR. Les workflows Linux ne valident pas les trois systèmes. Voir [constats et limites](../LICENSE_REVIEW.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Assembler tôt des profils de cohabitation et de qualification native. Vérifier droits, sources, ABI et machine propre par cible. Retrait après les sept verrous, puis requalification des paquets et référence Python limitée à la QA.

## Alternatives

Installer Python ou OCRmyPDF chez l’utilisateur viole la cible. Remplacer DOCX éditable par le seul mode visuel ou livrer avant accès au matériel ne démontre pas la parité.

## Conséquences et réexamen

Maintenir temporairement deux chaînes. Rouvrir sur changement de modèle, triplet, dépendance, licence ou disponibilité hors ligne. Aucun paquet ni API Core publié par ce plan.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-015, MIG-017, MIG-018, MIG-704, MIG-801, MIG-809. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
