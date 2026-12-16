# Décision du mainteneur du 15 décembre 2026

**PLAN_APPROVED** · [Registre officiel](TICKET_REGISTRY.md) · [Conditions par phase](MIGRATION_PLAN.md) · [Première vague](FIRST_WAVE.md)

| Champ | Décision enregistrée |
|---|---|
| Autorité | Mainteneur du projet, message explicite de validation du 15 décembre 2026 après la remise ARCH-003 |
| Référence approuvée | `be3a13f56ba0c72282a040cc21c2118e9974bf20` sur `migration/python-to-native` |
| Périmètre | Programme ARCH-001, ARCH-002 et ARCH-003 dans cet état. Lancement progressif des tickets sous réserve des dépendances intégrées, critères d’acceptation et portes du plan |
| Coordination et intégration | Codex, agent coordinateur et intégrateur mandaté dans ce fil. Il tient le registre sur `/workspace/.cache/arch-001`, arbitre les réservations et vérifie les intégrations autorisées. Les auteurs et les relecteurs indépendants restent à affecter |
| Effet immédiat | Levée de la condition globale. Les cinq études sans parent passent à READY pour réservation. Les 66 autres tickets restent en BACKLOG. Aucune réservation, branche de ticket ou exécution créée par cet enregistrement |

## Portée de l’autorisation

La décision remplace les mentions historiques d’attente d’approbation du plan. Les rapports ARCH-001 à ARCH-003, les statuts initiaux et les amendements des fiches restent les témoins de leur date de rédaction. Le SHA approuvé identifie le plan. Le SHA de départ d’un agent doit aussi inclure **sa réservation**.

- Les [six blocages B1 à B6](ARCH-003_PLAN_REMEDIATION.md) restent techniquement ouverts. Les cinq ADR restent **PROPOSED**. Aucune preuve de build, de sûreté, de parité ou de distribution n’est acquise par ce vote.
- Les décisions spécifiques du plan demeurent nécessaires, notamment les dépendances majeures et les droits des composants, la façade historique, le choix du Core, les étapes de qualification et le visa de retrait avant MIG-802. Aucun accord de suppression de Python, d’intégration sur main, de publication ou de push.
- Aucun test n’est dispensé. Le contrôle global des liens échoue déjà sur les deux références à `RELEASE_006.md` dans `docs/architecture/THIRD_PARTY_NOTICES.md:32` et `docs/getting-started/WINDOWS_PREVIEW.md:61`. Suivre [DOC](TEST_STRATEGY.md) et conserver le code 1. Avant validation d’une première étude, faire statuer le mainteneur sur une correction séparée ou une dérogation précise et bornée. Aucun nouvel échec admis.

## État constaté à l’enregistrement

- La tête de la branche d’intégration correspond exactement au SHA approuvé. Base commune et main à `6f7ad881c9c6084d225e5a1d19b5435e306035b5`. Aucun changement propre à main depuis la base commune. Le delta de la branche approuvée est limité à la documentation et aux expériences de migration.
- Les 71 sommets, 104 dépendances, 34 niveaux et 34 empreintes de fixtures sont inchangés. Seuls MIG-001 à MIG-005 n’ont pas de parent. Les branches et chemins proposés étaient libres au contrôle initial. Ce constat ne les réserve pas.
- L’hôte de coordination est Linux x86_64 sous WSL2, sans affichage X11 ou Wayland configuré. Python, uv, Node et npm sont présents. Les commandes Rust/Cargo, qpdf et Poppler ne sont pas trouvées dans le PATH de cette session. Les caches ignorés d’ARCH-001 ne sont pas fournis par un nouveau worktree. Vérifier les outils et hôtes réels avant affectation. Les essais desktop de MIG-002 et MIG-004 exigent des moyens distincts de cette seule session.

Le contrôle des réservations a utilisé cinq attributions fictives en mémoire, une par racine, sans création d’arbre. Les cinq ont passé les vérifications d’identité, de branche et de journal. Les 50 essais négatifs ont été rejetés, notamment en cas d’auto-revue, d’agent déjà occupé, de mauvais SHA, de prérequis inachevé ou d’absence de réservation. Les blocs Bash ont été vérifiés avec `bash -n`. Les tests ne réservent ni hôte ni port.

Pour l’état courant, consulter le [registre](TICKET_REGISTRY.md). Les [commandes du coordinateur](FIRST_WAVE.md) et les [cinq prompts indépendants](FIRST_WAVE_PROMPTS.md) sont prêts pour une réservation nominative. Les rôles, hôtes et créneaux suggérés ne constituent pas une affectation.

## Suivi du 16 décembre 2026

Le [contrôle de continuité](CONTINUITE_GIT.md) confirme l’arbre et l’ascendance du SHA approuvé après raccordement local autorisé. La décision et les critères restent inchangés. La coordination se fait désormais sur le checkout unique de /workspace selon le [protocole séquentiel](FIRST_WAVE.md). Les deux liens hérités sont corrigés par `7aea01b61b98c2273e7675a856f244738a799ee9`. DOC exige le succès des deux contrôles. Aucune dérogation. Consulter le [registre](TICKET_REGISTRY.md) pour les états actuels.
