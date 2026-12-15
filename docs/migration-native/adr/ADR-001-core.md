# ADR-001 — Core interne, Rust et MuPDF sous conditions

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

P/main.py combine pypdf et fitz, sans équivalent monolithique. Le wrapper 0.8.0 expose pages, objets et widgets mais perd les bits propriétaire. La liaison observée inclut une autre version du moteur. Voir [constats et limites](../NATIVE_API.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Core Rust privé sans Tauri, ports de domaine et un adaptateur MuPDF-rs. Encapsuler le C seulement pour les lacunes démontrées. Une version par plateforme, source et ABI contrôlées.

## Conditions de décision proposées par ARCH-003

Avant MIG-010, décider sur les preuves rapprochées de MIG-001, MIG-006, MIG-008, MIG-017, MIG-018 et MIG-020. Classer chaque primitive par voie sûre, correctif versionné, opération C autonome ou refus. Le wrapper ne donne pas accès à tous ses pointeurs privés. Interdire toute hypothèse sur leur représentation. Capturer entièrement en C les erreurs, y compris avant les macros et à la fermeture. Un seul moteur lié et une destruction déterministe par objet. La greffe simple omet /Annots et /Group. Le maintien du catalogue et la reconstruction après réorganisation exigent chacun les preuves [GREF](../TEST_STRATEGY.md). Une perte ou une ABI non maîtrisée interdit de figer l’adaptateur.

## Alternatives

Réécriture de moteur exclue. Rust seul avec lopdf n’apporte pas la preuve de rendu. PDFium nécessiterait un autre portage et la qualification de nouveaux outils. Un accès C global multiplierait les obligations de sûreté.

## Conséquences et réexamen

Garder la responsabilité des règles métier dans le Core. Réviser si droits incompatibles, exceptions non contenues, perte de coordonnées ou build non reproductible.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-001, MIG-006, MIG-008, MIG-010. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
