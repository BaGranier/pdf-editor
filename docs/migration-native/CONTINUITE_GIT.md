# Continuité Git entre sessions Codex

## Vérification du 16 décembre 2026

La [décision du mainteneur](PLAN_APPROVAL.md) conserve **be3a13f56ba0c72282a040cc21c2118e9974bf20**. Son arbre complet est `2c10a5ae86ead1aea75fb8b5cef0496f76fd9513`. La décision est consignée à `a39a9681310ce610f82c8f454572e81ee39ce4fd` dans la lignée locale. Le plan, la décision et la base de réservation sont trois références différentes.

Le clone initial, non superficiel, ne contenait aucun des huit commits originaux, même parmi les objets inaccessibles. Le reflog commence sur la lignée déjà transformée à d5dbdff. Les six commits ARCH ont le même horodatage de validation (15 décembre, 17 h 54 min 57 s +0100). Les deux commits MIG-001 ont celui du 16 décembre à 01 h 00 min 55 s +0100. Les auteurs, leurs dates UTC, les messages et les arbres sont conservés. Une réapplication en deux lots est compatible avec ces observations. Ni la commande exacte, ni le logiciel, ni l’opérateur ne sont identifiables depuis ce clone. La session suivante a conservé d7faaa6 tel quel.

Pour chaque commit, le coordinateur a remis dans le champ `committer` la date et le fuseau de `author`, ainsi que le SHA original du parent lorsque celui-ci différait. Le calcul Git sur les octets obtenus reproduit **exactement les huit SHA attendus**. Les trois premières références viennent du [bilan ARCH-001](README.md), puis des [revues ARCH-002](ARCH-002_INDEPENDENT_REVIEW.md) et [ARCH-003](ARCH-003_PLAN_REMEDIATION.md), de la décision et de la [remise MIG-001](MIG-001_REPRISE.md). Les bases communes sont 6f7ad88 pour ARCH et a39a968 pour MIG-001. Le changement de SHA se propage par le parent. Il n'y a pas de changement de fichiers dans les paires.

| Remise | Original | Lignée locale | Arbre final commun |
|---|---|---|---|
| Mesures HTTP | 600c91f | 9f8b820 | 67078af22f30d804d47749963daf41afa49f9f71 |
| Mesures Chromium | 1e82437 | adc489e | 86fbc34c46463acc2d89f61b971b807d088f6d30 |
| ARCH-001 | 6a05f6a | 8e3390c | dc5f0ac29e7fdcc107e6cab33b989be1d685b1f6 |
| Remise ARCH-001 | fab4e6c | f223cd0 | 69ab24cbadc31facf3366b175fd0fbb57aeff08a |
| ARCH-002 | 4626770 | 70e9907 | ef9f4964ac71353ac95ad24ad6eb297375b61733 |
| ARCH-003 | be3a13f | e0eb795 | 2c10a5ae86ead1aea75fb8b5cef0496f76fd9513 |
| MIG-001 réalisation | 42a3e05 | b4e918d | 307f7c74fdcb3e208f63c32d2ecf696db666bed5 |
| MIG-001 rapport | e4ee75b | d5dbdff | cb1153d32535d1c18caf52b56a0a56114cfeccea |

Après vérification des SHA, les huit objets ont été restaurés localement par ajout. Le [vérificateur](verify_history.py) reproduit ce calcul sans écriture et contrôle les objets, les deux arbres parents et finaux et les diffs binaires complets de chaque paire. Il affiche les deux identifiants complets, l’arbre et le SHA-256 du diff. Les identifiants restent distincts. Aucune signature d’auteur n’est déduite de l’égalité des contenus.

La branche centrale a avancé de d5dbdff à d7faaa6 en avance rapide pour conserver le protocole séquentiel. Avec l’accord explicite du mainteneur, le raccordement local `994e3e046d324c6232243ea4edad1eff7f83ca71` (stratégie Git `ours`) relie **uniquement la chaîne originale du plan** au premier parent `d7faaa6b626f8f68e1377c777724e866b651ed99`. Les deux arbres du raccordement et de son premier parent valent `d65cf0420e9425e61002bcb3172e4136ec5bed26`. Le second parent est le SHA approuvé. Les deux originaux MIG-001 sont conservés séparément sous `refs/archives/migration/MIG-001-original`. Aucun passage de ticket à DONE.

## Transmission par le coordinateur

Un seul checkout dans /workspace. Conserver les objets et les parents Git en reprenant le même dépôt. Une copie de fichiers, un patch ou une réapplication de commits peut perdre cette propriété. Après chaque décision ou réservation, transmettre le relevé ci-dessous par le canal de coordination, avec le nom de la branche de session, l’identité et le créneau. Conserver les valeurs hors du clone éphémère. Le relevé du responsable de ticket inclut aussi sa base confirmée, les SHA des commits, le diff depuis cette base et les [résultats du §5](FIRST_WAVE.md).

```bash
set -eu
cd /workspace
export GIT_NO_REPLACE_OBJECTS=1
central=refs/heads/migration/python-to-native
test "$(git symbolic-ref HEAD)" = "$central"
test -z "$(git --no-optional-locks status --porcelain --untracked-files=all)"
git worktree list
git log -1 --format='%H %T %P' "$central"
git rev-parse "$central:docs/migration-native/TICKET_REGISTRY.md"
git merge-base --is-ancestor be3a13f56ba0c72282a040cc21c2118e9974bf20 "$central"
python -B docs/migration-native/check.py
sha256sum --quiet -c docs/migration-native/fixtures.sha256
python -B scripts/check-doc-links.py
```

Si le dépôt risque de changer, le coordinateur peut préparer une archive Git incrémentale locale, après contrôle des chemins, depuis le dépôt qui possède les originaux. Elle suppose la base 6f7ad88 et ses ancêtres chez le destinataire. Ce bloc inclut le registre central et l’archive MIG-001. Pour des travaux non encore remis, conserver séparément la branche de session et ses objets. Ne pas publier ces archives. Les caches ignorés peuvent disparaître.

```bash
set -eu
cd /workspace
export GIT_NO_REPLACE_OBJECTS=1
python -B docs/migration-native/verify_history.py
git diff --exit-code 994e3e046d324c6232243ea4edad1eff7f83ca71^1 994e3e046d324c6232243ea4edad1eff7f83ca71
mkdir -p .cache/coordination
receipt=$(mktemp -d .cache/coordination/remise.XXXXXXXX)
bundle="$receipt/migration.bundle"
git bundle create "$bundle" refs/heads/migration/python-to-native refs/archives/migration/MIG-001-original ^6f7ad881c9c6084d225e5a1d19b5435e306035b5
git bundle verify "$bundle"
git bundle list-heads "$bundle"
sha256sum "$bundle"
```

Communiquer aussi l’empreinte par le canal de coordination. Un clone ordinaire peut omettre la référence d’archive et faire échouer la vérification historique des deux objets MIG-001. L’archive est destinée au coordinateur. Avant toute restauration autorisée, comparer son SHA-256, ses têtes et ses prérequis avec le relevé. Ne jamais écraser une branche ni improviser un nouveau raccordement.

## Réception dans la session suivante

Recevoir BASE, ARBRE et REGISTRE du coordinateur, indépendamment du checkout. La base pour exécuter un ticket inclut sa réservation. Une remise de coordination sans réservation permet uniquement les vérifications préparatoires. Comparer les parents imprimés au relevé. En cas d’écart, arrêter avant écriture et transmettre les deux séries de références, même si les arbres concordent.

```bash
set -eu
cd /workspace
export GIT_NO_REPLACE_OBJECTS=1
git worktree list
git --no-optional-locks status --short --branch
test -z "$(git --no-optional-locks status --porcelain --untracked-files=all)"
test "$(git rev-parse HEAD)" = "${BASE:?}"
test "$(git rev-parse refs/heads/migration/python-to-native)" = "$BASE"
test "$(git rev-parse 'HEAD^{tree}')" = "${ARBRE:?}"
test "$(git rev-parse HEAD:docs/migration-native/TICKET_REGISTRY.md)" = "${REGISTRE:?}"
git log -1 --format='%H %T %P'
git merge-base --is-ancestor be3a13f56ba0c72282a040cc21c2118e9974bf20 HEAD
git merge-base --is-ancestor 994e3e046d324c6232243ea4edad1eff7f83ca71 HEAD
python -B docs/migration-native/check.py
```

Reprendre ensuite la [procédure de session](FIRST_WAVE.md#3-ouvrir-la-session), y compris le contrôle de réservation et les vérifications humaines. Aucune correspondance documentaire ne se substitue à l’ascendance, aux droits ou à une revue.
