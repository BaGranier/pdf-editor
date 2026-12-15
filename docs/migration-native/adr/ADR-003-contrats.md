# ADR-003 — Compatibilité du plan et choix explicite

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

Les clients fetch sont répartis sur plusieurs domaines. Le plan mélange index zéro et pages à partir de un. Les révisions externes et la sauvegarde ne sont pas la même chose. Voir [constats et limites](../TARGET_ARCHITECTURE.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Port typé, contrat neutre versionné, adaptateurs temporaires historique et natif. Sélection sur toutes les capacités du snapshot. React conserve l’état, PDF.js reste le rendu.

## Conditions de décision proposées par ARCH-003

MIG-005 définit des versions distinctes pour le transport, le plan et l’extraction. Régénérer à l’identique Rust et TS. Geler moteur, build, capacités de tous les objets importés et identités des entrées. Invalider les dérivés lors d’un changement de génération, source, révision, édition ou fonte. Distinguer ready historique avec URL et ready natif avec handshake sans URL. Un terminal par requête, deux états d’engagement possibles. Valider avant MIG-011 la compatibilité des effets historiques, la sélection de l’entrée OCR/conversion et les garanties de livraison. Tester désordre, perte de réponse et résultat d’un ancien moteur en MIG-012 et MIG-014.

## Alternatives

Remplacer chaque URL dans les composants disperse la politique de reprise. Un document mutable dans deux moteurs rend le rejeu ambigu. Déplacer undo/redo ou changer le viewer est hors périmètre.

## Conséquences et réexamen

Les schémas nécessitent génération et tests croisés. Réviser si les identités de spans ou du catalogue ne survivent pas. Toute perte de compatibilité exige un amendement.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-005, MIG-009, MIG-011, MIG-102, MIG-403. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
