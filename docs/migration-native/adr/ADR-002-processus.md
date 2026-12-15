# ADR-002 — Worker local et transport binaire

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

Le pont d’ouverture binaire existe. Le traitement sécurisé isole déjà le rendu dans un sous-processus. Le coût desktop total demeure inconnu. Voir [constats et limites](../BENCHMARKS.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Commandes Tauri vers worker supervisé sur pipes privés. Commencer par un travail actif, trames bornées, génération, arrêt contrôlé et renouvellement explicite.

## Alternatives

La bibliothèque intégrée limite les copies mais étend le domaine de panne au shell. HTTP reste temporairement derrière la façade. Un service persistant hors de la session serait incompatible avec le cycle local.

## Conséquences et réexamen

Livrer et signer un exécutable de plus. L’isolation ne constitue pas une sandbox. Réexaminer si la comparaison intégrée/worker dépasse les budgets ou si le contrôle des descendants échoue.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-007, MIG-012, MIG-603, MIG-609. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
