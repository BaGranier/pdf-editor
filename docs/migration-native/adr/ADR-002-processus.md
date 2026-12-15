# ADR-002 — Worker local et transport binaire

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

Le pont d’ouverture binaire existe. Le traitement sécurisé isole déjà le rendu dans un sous-processus. Le coût desktop total demeure inconnu. Voir [constats et limites](../BENCHMARKS.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Commandes Tauri vers worker supervisé sur pipes privés. Commencer par un travail actif, trames bornées, génération, arrêt contrôlé et renouvellement explicite.

## Conditions de décision proposées par ARCH-003

MIG-007 compare les trois variantes sur les opérations réelles de MIG-006 et les budgets de MIG-002. Au rapprochement avec MIG-017 mesurer aussi une lecture derrière OCR. Exiger crédits et quotas par session et requête, drainage indépendant des deux sorties, voie de contrôle disponible sous saturation, délais et terminal unique. Restreindre l’appelant par fenêtre et les droits en Rust, révoquer les handles avec la génération et recycler après incident ou traitement sensible. Décider du risque résiduel OS et de l’isolation du service historique. Éprouver [SAT](../TEST_STRATEGY.md) en MIG-007, MIG-012, MIG-014 et MIG-603. Toute alternative intégrée doit démontrer une protection suffisante contre le blocage et le crash avant révision.

## Alternatives

La bibliothèque intégrée limite les copies mais étend le domaine de panne au shell. HTTP reste temporairement derrière la façade. Un service persistant hors de la session serait incompatible avec le cycle local.

## Conséquences et réexamen

Livrer et signer un exécutable de plus. L’isolation ne constitue pas une sandbox. Réexaminer si la comparaison intégrée/worker dépasse les budgets ou si le contrôle des descendants échoue.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-007, MIG-012, MIG-603, MIG-609. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
