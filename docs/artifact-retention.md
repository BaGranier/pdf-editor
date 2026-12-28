# Conservation des artefacts

Le checkout de travail et le clone monté dans la sandbox Podman conservent leurs caches pendant DEV, QA et FIX. Une archive de session ou d’expérimentation sert à reprendre le travail ou à vérifier la campagne à partir de sources et preuves sélectionnées. Un dossier de release conserve les binaires qualifiés et leur provenance, selon les [portes de distribution](product/NEXT_STEPS.md), les [exigences de licences](migration-native/LICENSE_REVIEW.md) et le [contrat desktop](architecture/DESKTOP.md).

| Artefacts | Travail actif | Archive sélective |
|---|---|---|
| Sources, lockfiles, scripts, configurations de build et recettes | Conserver. | Inclure ou référencer par SHA précis et accessible. Conserver toute source autorisée dont la récupération par référence n’est pas garantie, y compris les commits locaux nécessaires. |
| Rapports DEV, QA, FIX et USER, logs significatifs et manifestes | Conserver avec le SHA de la tentative. | Inclure les extraits filtrés, rapports, inventaires et preuves nécessaires ou publier leur référence récupérable et vérifiée dans un espace approuvé. |
| Fixtures synthétiques autorisées et oracles | Conserver manifestes et commandes de reproduction. | Inclure ou référencer sources, attentes et empreintes reproductibles. |
| PDF réels, secrets, identifiants, configuration personnelle et données de compte | Protéger localement dans les emplacements prévus. | Exclure par défaut. Les originaux de recette restent privés. Toute exception pour un document exige une autorisation explicite, une provenance vérifiée et une destination autorisée. Les secrets et configurations de compte restent hors des livrables. |
| Cible Cargo effective, dont `apps/desktop/src-tauri/target/` quand utilisée | Garder les artefacts compilés pour les phases successives. | Exclure l’arbre de cible par défaut pour tous les profils et cibles, y compris `debug/deps`, `debug/build`, `debug/incremental` et `debug/.fingerprint`. |
| `node_modules/`, `.venv/`, caches npm, uv, Python, dist et builds intermédiaires | Garder selon les besoins. | Exclure par défaut, dont `apps/desktop/build/native-mvp-*`, `apps/desktop/build/native-qa-*` et `apps/web/build/native/`. |
| `.cache/`, `data/output/`, temporaires et captures | Garder selon les besoins. Protéger `.cache/arch-001` contre toute purge. | Trier et promouvoir les preuves requises avant toute exclusion du reste. Filtrer les chemins et données privées des logs, sorties et captures. |
| Exécutables et symboles de debug | Conserver selon le besoin de diagnostic. | Exception motivée pour reproduire un crash ou pour un diagnostic indispensable, avec SHA, version, portée et contrôle de la destination. |
| Installateurs et binaires de release | Selon le besoin de qualification. | Déposer sélectivement dans l’espace de release avec version, preuve de build, SHA source et empreinte binaire, notices, provenance et verdict applicables. |

La recette décrit comment exécuter. La preuve établit ce qui a été exécuté. Conserver les deux pour les critères importants. Le dossier de preuve relie SHA testé, OS et architecture, versions des outils et dépendances, configuration et fonctionnalités Cargo, commandes, conditions, résultats et, selon l’essai, empreintes des sources et sorties. Garder les exports ou leurs références récupérables quand le rapport seul ne suffit pas à démontrer leur intégrité. Une reconstruction peut produire des octets différents.

Un fichier ignoré par Git reste présent sur le disque. Vérifier séparément le mécanisme de constitution de l’archive. Avant de retirer un fichier ignoré, répertorier les preuves qui n’existent que sous `.cache/`, `data/output/` ou dans le runtime. Les transférer vers un emplacement de rapport approuvé ou contrôler que la référence filtrée et datée permet de les récupérer. Ne pas parcourir le contenu des documents privés pour constituer l’archive.

## Inspection du mécanisme existant au 28 décembre 2026

- [La cible Make `agent-archive`](../.template/make/agent.mk) appelle le sous-programme `archive` de [`scripts/agent.py`](../scripts/agent.py). `archive_session()` valide l’état, retire le runtime et appelle `retire_session()`. Cette fonction déplace le clone entier et son fichier d’état par renommage vers `.agent/archive/<horodatage>/workspace` et `.agent/archive/<horodatage>/state.json` sur l’hôte. `refresh()` réutilise le même déplacement lorsque ses gardes le permettent. Cette conservation locale emporte le contenu du clone, y compris `.git`, les fichiers ignorés, les caches et toute donnée privée éventuellement placée dans le clone. Le déplacement ne comporte ni sélection, ni inventaire, ni dry-run. Les volumes dédiés de [Compose](../containers/compose.agent.yaml) restent à part. La disparition des temporaires de la couche writable peut emporter la seule preuve non promue.
- [`.gitignore`](../.gitignore) couvre notamment `target/`, `build/`, `node_modules/`, `.venv/`, `.cache/`, `data/input/`, `data/output/` et `.agent/`, avec les exceptions du dépôt. Aucun de ces motifs ne filtre le déplacement par renommage. Un clone de récupération local reste à traiter comme privé. Une copie de ce clone constituerait un transfert de tout ce qu’elle inclut.
- Le [build Linux](../scripts/build-linux-desktop.sh) force `CARGO_TARGET_DIR` sur `apps/desktop/src-tauri/target/`. D’autres chemins existent, par exemple dans la [campagne Windows](../scripts/windows-mig-mvp-002.ps1) sous `.cache/mvp002/windows-msvc` ou `.cache/mvp003/windows-msvc`. Vérifier le chemin effectif du profil, ses options et la configuration active avant de mesurer ou d’exclure des artefacts. [`native:start`](../apps/desktop/native.mjs) relance une copie présente dans `apps/desktop/build/native-mvp-*`. Après nettoyage, une copie conservée peut encore démarrer. Sans copie disponible, reconstruire avec `native:build` puis vérifier sa provenance.
- [`agent-disk`, `agent-clean-temp` et `agent-clean-cache`](agent.md#disk-usage-and-cleanup) servent respectivement au diagnostic disque, aux temporaires de tests et aux caches d’outillage uv/npm. Le rangement sélectif d’un dossier de preuve reste à organiser. [Le script de redistribution](../scripts/redistribution.py) constitue de son côté un ZIP de sources suivies à partir d’un commit Git. La [transmission Git du programme](migration-native/CONTINUITE_GIT.md#transmission-par-le-coordinateur) décrit un bundle local de références et d’objets Git. Aucun de ces deux formats ne représente l’archive Podman par déplacement.

INFRA-001 devra préciser les opérations distinctes de récupération intégrale locale et d’export sélectif. L’inventaire et le dry-run devront couvrir chemins suivis et ignorés, garde de périmètre, cibles configurées, montages et liens, preuves promues, données privées et composition effective après export. Avant toute application réelle, tester sur un workspace factice contenant des sentinelles privées, des caches, des rapports, des preuves ignorées et des commits locaux. Vérifier que la récupération locale conserve les travaux, que l’export contient les références et preuves attendues, et que les sentinelles, caches et volumes d’identification en sont absents. Se reporter au [brief INFRA-001](features/README.md#briefs-à-instruire).

## Contrôles avant tout nettoyage autorisé

1. Confirmer l’autorisation explicite et l’absence de phase DEV, QA ou FIX dépendante. Donner le périmètre exact et la raison dans le journal.
2. Vérifier la racine, Git et les fichiers suivis, la cible Cargo effective, les chemins résolus, les liens ou montages partagés, les processus actifs, les tailles mesurées et les preuves à préserver. Exclure tout cache global ou partagé des suppressions.
3. Produire un inventaire à blanc des inclusions/exclusions, conserver les références, puis comparer la composition avant/après de l’archive et vérifier la récupération des preuves. Se limiter aux chemins validés. Les commandes `git clean -fdx`, le reset destructif et les suppressions récursives non bornées sont proscrits.
4. Si `cargo clean` est envisagé, tenir compte du répertoire cible Cargo configuré. Sans sélection de profil, la commande supprime aussi les artefacts des profils autres que Debug. Planifier le rebuild si le prochain `native:start` ne dispose plus du binaire copié requis.

Exemples de commandes d’inspection pour un chemin dont l’existence et le rôle ont déjà été confirmés.

```bash
git rev-parse --show-toplevel
git status --short --branch
git ls-files -- apps/desktop/src-tauri/target/
git check-ignore -v apps/desktop/src-tauri/target/
du -h --max-depth=2 apps/desktop/src-tauri/target | sort -hr | head -30
```

L’inspection WORKFLOW-001 se limite au code et aux règles suivies. La taille récupérable reste à mesurer sur le workspace réellement concerné.
