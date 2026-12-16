# Première vague · une session par ticket

[Plan approuvé le 15 décembre 2026](PLAN_APPROVAL.md) · [Registre](TICKET_REGISTRY.md) · [Prompts prêts à copier](FIRST_WAVE_PROMPTS.md)

**Mode séquentiel du 16 décembre 2026.** Un seul checkout de travail, `/workspace`, et une session distincte par ticket. La préparation, l’exécution, la revue et l’intégration ont des responsables identifiés. Ne jamais ouvrir deux sessions d’écriture simultanées. Ne créer aucun worktree individuel. Les chemins d’ARCH-001 et les affectations d’exemple historiques ne sont pas des consignes de lancement.

Les cinq racines étaient READY à l’enregistrement de la décision. Au 16 décembre, MIG-001 est **BLOCKED** et MIG-002 à MIG-005 restent READY, sans réservation. Vérifier le registre à chaque session. Le coordinateur Codex tient le registre sur `migration/python-to-native`. Lui seul confirme le passage à IN_PROGRESS. Aucun agent ne réserve sa propre fiche. Les cinq études excluent les modifications applicatives.

## 1. Choisir le ticket et les moyens

| Ticket et prompt | Modèle et effort | Travail possible après réservation | Ressource à confirmer et domaine de revue |
|---|---|---|---|
| [MIG-001](FIRST_WAVE_PROMPTS.md#mig-001) | Astra 6.3 High | Provenance, droits et variantes, sans compilation produit | Sources épinglées autorisées, environnement propre, tiers licences et distribution |
| [MIG-002](FIRST_WAVE_PROMPTS.md#mig-002) | Sol High | Référence HTTP, web et desktop par profil | Hôte exclusif par cible, version installée comparable, écran et conditions stables, tiers performance. Pas de preuve DESK sans hôte réel |
| [MIG-003](FIRST_WAVE_PROMPTS.md#mig-003) | Sol High | Manifeste, oracles synthétiques et essais GREF | Générateurs et outils de lecture indépendants, tiers structure PDF. Décaler les charges lourdes de 002 |
| [MIG-004](FIRST_WAVE_PROMPTS.md#mig-004) | Sol High | Reproduction H1–H4 sur les fixtures existantes | Navigateurs et desktop historique, profil et capture dédiés, tiers UI et confidentialité. Autre créneau ou autre hôte que 002 |
| [MIG-005](FIRST_WAVE_PROMPTS.md#mig-005) | Astra 6.3 Extra High | Schéma et générations hors produit | Outils de génération TS et Rust, parsing Pydantic et revue croisée UI, shell, moteur et QA |

**Sur le poste de coordination**, privilégier le manifeste de 003 et le contrat de 005 une fois les auteurs et relecteurs désignés. Sélectionner un seul ticket selon les moyens de la session. L’absence de poste graphique ici empêche les campagnes desktop de 002 et 004. Les travaux web ou préparatoires seuls ne les valident pas. Si les moyens requis manquent à l’attribution ou pendant l’étude, consigner le périmètre bloqué et sa condition de reprise selon [AGENTS](AGENTS.md). Ne jamais valider sur une simple disponibilité théorique.

### Préparation de MIG-003 au 16 décembre 2026

**READY sans réservation.** Aucun parent, aucun besoin d’attendre la levée de MIG-001 pour le corpus indépendant. Aucun droit du futur moteur présumé. [Fiche et §15](tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md) · [prompt de la prochaine session](FIRST_WAVE_PROMPTS.md#mig-003).

- Déjà vérifiés en coordination sur ce checkout, ascendance du plan, DOC, 34 empreintes et présence des chemins du §1. Aucun générateur lancé. Refaire les contrôles sur la base de réservation. La comparaison avec main, absente ici, reste à obtenir du dépôt de référence pour le contrôle de lot.
- À confirmer avant attribution, auteur Sol High ou écart justifié, relecteur indépendant des oracles PDF, hôte, créneau UTC, branche de session, disponibilité et droits des générateurs, lecteur structurel indépendant et second rendu. Python, uv, Node et npm présents ici. qpdf, pdftoppm et mutool absents du PATH au relevé. Vérifier des outils adaptés et leurs versions, sans présumer une installation ni imposer un exécutable particulier.
- Prévoir le verrou exclusif corpus, aucun port par défaut, caches et sorties ignorés par tentative, hors mesures MIG-002. Seules écritures suivies prévues pour l’auteur, sa fiche et experiments/migration-native/MIG-003/. Les fixtures, générateurs communs, le registre et l’application restent en lecture seule.
- Pour la future session, conserver les exigences C1–C3 et A1, DOC, PY, GREF, témoins négatifs, générations indépendantes et escalade Astra 6.3 High du §15. Ne lancer le prompt qu’après le commit de réservation et la remise de sa base confirmée.

## 2. Contrôles et réservation par le coordinateur

Le coordinateur contrôle le registre officiel sur `migration/python-to-native` dans son environnement de référence. Inspecter chaque résultat, sans actualisation distante, et refaire les vérifications avant la réservation. Si main manque dans un clone de session, ne jamais la fabriquer. Effectuer les comparaisons requises depuis le dépôt de coordination qui possède les deux références et transmettre les SHA et le résultat. Si ce contrôle est dû et impossible, le signaler et suspendre le passage concerné.

```bash
cd /workspace
git status --short --branch
git worktree list --porcelain
git branch --list 'migration/*' 'agent/*'
git branch --show-current
git rev-parse refs/heads/migration/python-to-native
git rev-parse HEAD refs/heads/main
git merge-base HEAD refs/heads/main
git log --left-right --cherry-pick --oneline HEAD...refs/heads/main
git diff --stat HEAD...refs/heads/main
git diff --stat refs/heads/main...HEAD
python -B docs/migration-native/check.py
sha256sum --quiet -c docs/migration-native/fixtures.sha256
python -B scripts/check-doc-links.py
```

Les [deux liens historiques](PLAN_APPROVAL.md) sont corrigés. Exiger désormais zéro lien cassé et conserver tout code d’échec. Appliquer le profil DOC avant validation, sans dérogation implicite.

1. Vérifier le SHA courant, la ligne READY unique, ses prérequis, les portes et les journaux. Examiner les autres réservations, y compris dans les clones distincts. Vérifier l’absence de ligne IN_PROGRESS et de travaux non remis. Écarter toute réservation périmée ou concurrente par réexamen explicite. Pour un ticket ayant déjà proposé BLOCKED au §16, traiter cette proposition avant une nouvelle attribution, même si sa ligne affiche encore READY.
2. Confirmer l’auteur, le modèle et l’effort, un relecteur différent, les chemins, l’hôte, les outils, le profil, les ports et le créneau UTC. Vérifier les conflits décrits au §4. Si le SHA, la ligne ou une ressource a changé, suspendre et réexaminer.
3. Dans un **commit local de réservation distinct**, passer la ligne à IN_PROGRESS, inscrire l’agent et la branche exacte, puis ajouter l’entrée au journal du registre avec le SHA complet antérieur. Renseigner les neuf colonnes, avec un créneau UTC de forme `2026-12-17T09:00:00Z/2026-12-17T12:00:00Z` (exemple fictif, fin exclue). La branche réservée peut être `agent/<identifiant>` fournie par le lanceur, ou `migration/MIG-NNN-<objet>`. Pour une branche automatique, relever d’abord son nom en lecture seule et le communiquer au coordinateur. Si le lanceur ne permet pas de le prévoir, le coordinateur peut préparer la branche nommée dans le checkout existant. Ne pas s’attribuer une branche existante. Contrôler le diff, le registre et les verrous. Le SHA du commit de réservation ou un descendant reconfirmé devient la base de travail. Ne pas utiliser le seul SHA du plan.
4. Communiquer à l’agent son identité, la base complète, le créneau, l’hôte, les droits et le relecteur. Transmettre aussi la branche, le SHA de réservation et le périmètre. Avant le lancement, le coordinateur vérifie que le checkout de session et la référence locale d’intégration pointent sur la base exacte. Ne pas avancer une référence pour simuler cet accord. Tout transfert, expiration ou abandon exige une vérification centrale. Conserver les travaux existants.

## 3. Ouvrir la session

Ouvrir une nouvelle session dans `/workspace` sur la branche convenue. Appliquer la [réception du relevé Git](CONTINUITE_GIT.md) avant le contrôle ci-dessous. Lire les deux AGENTS.md et le [parcours de lecture](README.md), puis la fiche avec ses amendements et les journaux parents. Les trois valeurs ci-dessous viennent de l’attribution du coordinateur. Ne pas déduire BASE de HEAD. Aucun changement de branche automatique. En cas d’écart, préserver l’état, transmettre le constat et attendre une nouvelle confirmation.

```bash
cd /workspace
git rev-parse --show-toplevel
git status --short --branch
git worktree list --porcelain
git log -3 --format='%H %T %P %s'
git rev-parse HEAD refs/heads/migration/python-to-native
python -B docs/migration-native/check.py --session "${ID:?}" "${AUTEUR:?}" "${BASE:?}"
```

Exiger le code 0 avant toute écriture. Le [contrôle](check.py) conserve les vérifications DOC de la migration, dont l’ascendance du plan et des parents DONE. Il vérifie en plus la racine, la propreté, la branche, l’accord des deux bases et du registre, l’unicité du ticket en cours, la dernière attribution et le créneau. La dernière modification du registre sur cette base doit être le commit de réservation ou de renouvellement, avec son parent dans le journal. Tout autre changement du registre exige une reconfirmation traçable. Un ticket en REVIEW, VALIDATED ou BLOCKED ne peut pas reprendre comme IN_PROGRESS sans intervention du coordinateur.

Comparer manuellement l’identité réelle du tiers indépendant, l’hôte, les droits par composant, le modèle et l’effort, les ressources, les portes et les limites de chemins au mandat. Un code 0 ne prouve aucun de ces accords. Vérifier les SHA complets intégrés de chaque parent contre la base. Si les identifiants changent entre sessions, comparer parents, arbres, diff, chemins et empreintes des preuves, conserver les deux séries de SHA et soumettre la correspondance au coordinateur. Un contenu identique ne rétablit pas une ascendance Git manquante. Aucun remplacement silencieux du SHA approuvé, de la réservation ou des commits DONE.

## 4. Fichiers, ports, caches et ressources

| Ressource | Partage et prévention des conflits |
|---|---|
| Fichiers suivis | Chaque auteur modifie uniquement sa fiche dans `docs/migration-native/tickets/00-foundation/` et `experiments/migration-native/MIG-NNN/` pour ses recettes, exemples et relevés filtrés. Les autres fiches, le schéma commun hors banc, les fixtures existantes, l’application, les locks, les scripts partagés et les ADR sont en lecture seule. Registre réservé au coordinateur |
| Résultats | Répertoires distincts par ticket et tentative, sans présumer la persistance des caches entre sessions. Sorties lourdes, captures et témoins temporaires sous `data/output/MIG-NNN/` ignoré. Aucun fichier personnel, secret, profil ou binaire produit versionné. 004 lit les fixtures initiales sans consommer les nouveaux cas de 003 |
| Vite et FastAPI | Les serveurs Playwright intégrés lancent 5173/8000 et peuvent réutiliser un processus existant. Vérifier PID et propriétaire. Sérialiser ces ports par défaut. Pour deux environnements sans mesure concurrente, proposer 5173/8000 et 5174/8001 après contrôle de disponibilité. CORS de développement autorise 5173 et 5174 |
| Serveurs distincts | Démarrer ses propres services sur loopback dans le bon arbre. Par exemple pour le second, backend sur 127.0.0.1:8001 et Vite sur 127.0.0.1:5174 avec `VITE_PDF_ENGINE_URL=http://127.0.0.1:8001`. Fournir à Playwright `QA_SKIP_WEBSERVERS=1`, `QA_BASE_URL=http://127.0.0.1:5174` et `QA_BACKEND_URL=http://127.0.0.1:8001`. Changer les URL seules ne change pas les ports des commandes intégrées. Ne jamais arrêter un service tiers |
| Caches et outils | Isoler node_modules, npm, uv, environnement virtuel, navigateurs, Cargo et rapports. Playwright impose aussi `.uv-cache` à la racine du checkout. Le build Linux force `apps/desktop/src-tauri/target`. Vérifier les chemins réellement utilisés, ne pas partager de répertoire inscriptible ni purger `/workspace/.cache/arch-001` |
| OS et mesures | Verrou exclusif sur l’hôte de 002 durant les séries, y compris CPU, GPU, mémoire, disque et charge thermique. Pas de 004, build, OCR ou génération lourde sur cet hôte au même moment. Sérialiser les tests desktop partageant profil, association OS ou instance unique. `PDF_STUDIO_QA_DATA_ROOT` est limité au debug sous data/output. Vérifier PID et hash du binaire. Les worktrees n’isolent pas une session OS |

Après le contrôle, utiliser la base confirmée pour distinguer les tentatives. Réserver les chemins fixes qui échappent à ces variables. Vérifier leur état et l’identité des artefacts avant toute réutilisation. Si une preuve doit être reconstruite, préparer les entrées épinglées hors chronométrage. Préserver les données existantes.

```bash
cache="/workspace/.cache/$ID/$BASE"
export npm_config_cache="$cache/npm"
export UV_CACHE_DIR="$cache/uv" UV_PROJECT_ENVIRONMENT="$cache/venv"
export CARGO_TARGET_DIR="$cache/target"
export PLAYWRIGHT_BROWSERS_PATH="$cache/playwright"
export PDF_STUDIO_QA_DATA_ROOT="/workspace/data/output/$ID/$BASE/debug"
```

La dernière variable concerne uniquement les essais debug qui la prennent en charge. La recette MIG-001 utilise son propre cache verrouillé et des répertoires temporaires neufs par rejeu.

## 5. Remettre les preuves et fermer la session

Utiliser le [prompt du ticket](FIRST_WAVE_PROMPTS.md) avec l’attribution confirmée. Un changement de session n’hérite ni d’un visa implicite ni d’une exemption de test.

Pour le lanceur Codex, vérifier les identifiants réellement disponibles et l’effort dans l’interface ou via l’aide locale. Exemples pour un catalogue qui les expose, `gpt-6.2-sol` et `gpt-6.3-astra`, efforts `high` ou `xhigh`. Consulter la [référence des commandes](https://developers.openai.com/codex/cli/reference/) et des [réglages](https://developers.openai.com/codex/config-reference/). Ne pas substituer silencieusement un modèle, étendre les permissions ou confondre recommandation et identité réservée.

Le coordinateur conserve le [relevé de transmission](CONTINUITE_GIT.md) à chaque changement de base. L’auteur exécute les contrôles Git et les profils requis, sépare réalisation et rapport §16, puis transmet le relevé suivant au coordinateur. Les fichiers ignorés peuvent disparaître entre sessions. Conserver les commandes, les hashes et les preuves filtrées nécessaires à leur reconstruction dans le périmètre autorisé.

```text
Ticket, tentative, auteur, relecteur, branche et racine
SHA de réservation, base, parents DONE, réalisation, rapport, HEAD et arbre Git
Chemins modifiés, état final, commandes et codes, preuves, limites, ressources libérées
Proposition REVIEW ou BLOCKED, motifs, actions, responsable et conditions de reprise
```

Arrêter uniquement ses propres services. Signaler toute modification non remise ou ressource encore occupée. Le coordinateur accuse réception, protège la branche et les commits, puis consigne le statut officiel avant de préparer la session suivante sur une base propre confirmée. Ne jamais transporter automatiquement les modifications du ticket précédent dans une autre étude. Pour une reprise, préserver le §16 et ajouter une tentative avec nouvelle réservation. La présence d’un rapport dans l’historique ne vaut ni validation ni intégration autorisée.

Le tiers vérifie indépendamment et renseigne §17. Après intégration autorisée seulement, l’intégrateur contrôle le résultat et renseigne les SHA intégrés avant DONE. Vérifier `git merge-base --is-ancestor "$SHA_INTEGRE" "$BASE"` pour chaque dépendance sur la base prévue.

- **001 seul** rend 020 éligible sous réserve des droits et des cibles. **001 et 003** rendent 006 éligible. **003 et 005** rendent 009 éligible. Leurs locks et bancs doivent rester séparés.
- **006** ouvre 008, 017 et 018. **002, 005 et 006** ouvrent 007. **001, 002 et 009** permettent de soumettre 011, sous réserve de l’autorisation applicative et de la décision B3.
- Pour 010 et les suivants, appliquer la [décision intermédiaire et les conditions par phase](MIGRATION_PLAN.md). Les [rangs et verrous](DEPENDENCIES.md) indiquent les autres tickets indépendants à planifier dans des sessions distinctes. Aucune libération par simple arrivée au rang suivant.
