# ADR-001 — Core interne, Rust et MuPDF sous conditions

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

P/main.py combine pypdf et fitz, sans équivalent monolithique. Le wrapper 0.8.0 expose pages, objets et widgets mais perd les bits propriétaire. La liaison observée inclut une autre version du moteur. Voir [constats et limites](../NATIVE_API.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Core Rust privé sans Tauri, ports de domaine et un adaptateur MuPDF-rs. Encapsuler le C seulement pour les lacunes démontrées. Une version par plateforme, source et ABI contrôlées.

## Alternatives

Réécriture de moteur exclue. Rust seul avec lopdf n’apporte pas la preuve de rendu. PDFium nécessiterait un autre portage et la qualification de nouveaux outils. Un accès C global multiplierait les obligations de sûreté.

## Conséquences et réexamen

Garder la responsabilité des règles métier dans le Core. Réviser si droits incompatibles, exceptions non contenues, perte de coordonnées ou build non reproductible.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-001, MIG-006, MIG-008, MIG-010. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
