# Première vague · réservation et lancement individuel

[Plan approuvé le 15 décembre 2026](PLAN_APPROVAL.md) · [Registre](TICKET_REGISTRY.md) · [Prompts prêts à copier](FIRST_WAVE_PROMPTS.md)

Les cinq racines sont **READY pour réservation** à l’enregistrement de la décision. Aucune n’est attribuée. Le coordinateur Codex tient le registre sur `migration/python-to-native`. Lui seul confirme le passage à IN_PROGRESS. Aucun agent ne réserve sa propre fiche. Les cinq études excluent les modifications applicatives.

## 1. Choisir le ticket et les moyens

| Ticket et prompt | Modèle et effort | Travail possible après réservation | Ressource à confirmer et domaine de revue |
|---|---|---|---|
| [MIG-001](FIRST_WAVE_PROMPTS.md#mig-001) | Astra 6.3 High | Provenance, droits et variantes, sans compilation produit | Sources épinglées autorisées, environnement propre, tiers licences et distribution |
| [MIG-002](FIRST_WAVE_PROMPTS.md#mig-002) | Sol High | Référence HTTP, web et desktop par profil | Hôte exclusif par cible, version installée comparable, écran et conditions stables, tiers performance. Pas de preuve DESK sans hôte réel |
| [MIG-003](FIRST_WAVE_PROMPTS.md#mig-003) | Sol High | Manifeste, oracles synthétiques et essais GREF | Générateurs et outils de lecture indépendants, tiers structure PDF. Décaler les charges lourdes de 002 |
| [MIG-004](FIRST_WAVE_PROMPTS.md#mig-004) | Sol High | Reproduction H1–H4 sur les fixtures existantes | Navigateurs et desktop historique, profil et capture dédiés, tiers UI et confidentialité. Autre créneau ou autre hôte que 002 |
| [MIG-005](FIRST_WAVE_PROMPTS.md#mig-005) | Astra 6.3 Extra High | Schéma et générations hors produit | Outils de génération TS et Rust, parsing Pydantic et revue croisée UI, shell, moteur et QA |

**Sur le poste de coordination**, privilégier les volets documentaires de 001, le manifeste de 003 et le contrat de 005 une fois les auteurs et relecteurs désignés. Les cinq peuvent avancer sur des environnements indépendants. L’absence de poste graphique ici empêche les campagnes desktop de 002 et 004. Les travaux web ou préparatoires seuls ne les valident pas. Si les moyens requis manquent à l’attribution ou pendant l’étude, consigner le périmètre bloqué et sa condition de reprise selon [AGENTS](AGENTS.md). Ne jamais valider sur une simple disponibilité théorique.

## 2. Contrôles et réservation par le coordinateur

Depuis l’intégration propre, comparer les deux branches sans actualisation distante. Inspecter le résultat de chaque commande. Refaire le contrôle juste avant d’écrire le registre, puis avant de créer l’arbre.

```bash
cd /workspace/.cache/arch-001
git status --short --branch
git worktree list --porcelain
git branch --list 'migration/*'
git rev-parse HEAD refs/heads/main
git merge-base HEAD refs/heads/main
git log --left-right --cherry-pick --oneline HEAD...refs/heads/main
git diff --stat HEAD...refs/heads/main
git diff --stat refs/heads/main...HEAD
python -B docs/migration-native/check.py
sha256sum --quiet -c docs/migration-native/fixtures.sha256
python -B scripts/check-doc-links.py
```

Conserver le code 1 des [deux liens historiques](PLAN_APPROVAL.md) tant qu’ils subsistent. Toute nouvelle erreur impose l’arrêt. Appliquer le profil DOC avant validation, sans dérogation implicite.

1. Vérifier le SHA courant, la ligne READY unique, ses prérequis, les portes et les journaux. Examiner les autres réservations, y compris dans les clones distincts. Vérifier que le nom de branche et le chemin sont libres. Un seul coordinateur traite les demandes en série.
2. Confirmer l’auteur, le modèle et l’effort, un relecteur différent, les chemins, l’hôte, les outils, le profil, les ports et le créneau UTC. Vérifier les conflits décrits au §4. Si le SHA, la ligne ou une ressource a changé, suspendre et réexaminer.
3. Dans un **commit local de réservation distinct**, passer la ligne à IN_PROGRESS, inscrire l’agent et la branche exacte, puis ajouter l’entrée au journal du registre avec le SHA antérieur. Contrôler le diff, le registre et les verrous. Le SHA du commit de réservation ou un descendant reconfirmé devient la base de travail. Ne pas utiliser le seul SHA du plan.
4. Communiquer à l’agent son identité, la base complète, le créneau, l’hôte, les droits et le relecteur. Créer uniquement l’arbre réservé. Tout transfert, expiration ou abandon exige une vérification centrale. Conserver les travaux existants.

## 3. Créer la branche et le worktree ensemble

Définir cette fonction dans le terminal Bash du coordinateur. Elle refuse une ligne sans réservation, un autre agent, une base périmée ou un emplacement occupé. Elle ne modifie aucun statut et ne lance aucun agent. Vérifier manuellement la disponibilité et l’échéance des ressources avant chaque appel.

```bash
creer_worktree_migration() (
  set -euo pipefail
  cd /workspace/.cache/arch-001
  local id=${1:?ID requis} suffixe agent base branche arbre
  case "$id" in
    MIG-001) suffixe=droits ;;
    MIG-002) suffixe=mesures ;;
    MIG-003) suffixe=corpus ;;
    MIG-004) suffixe=historique ;;
    MIG-005) suffixe=contrat ;;
    *) echo "ID hors première vague" >&2; exit 2 ;;
  esac
  read -r -p "Agent inscrit au registre " agent
  read -r -p "SHA complet confirmé après réservation " base
  branche="migration/$id-$suffixe"
  arbre="/workspace/.cache/$id-$suffixe"
  test "$(git branch --show-current)" = migration/python-to-native
  test "$(git rev-parse HEAD)" = "$base"
  test -z "$(git status --porcelain)"
  git merge-base --is-ancestor be3a13f56ba0c72282a040cc21c2118e9974bf20 "$base"
  python -B docs/migration-native/check.py
  python -B - "$id" "$agent" "$branche" <<'PY'
from pathlib import Path
import subprocess
import sys

ticket, owner, branch = sys.argv[1:]
lines = Path("docs/migration-native/TICKET_REGISTRY.md").read_text(encoding="utf-8").splitlines()
rows = [line for line in lines if line.startswith("| [" + ticket + "]")]
log = [line for line in lines if line.startswith("| " + ticket + " |")]
if "PLAN_APPROVED" not in lines or len(rows) != 1 or not log:
    sys.exit("Accord, ligne unique ou journal de réservation manquant")
fields = [cell.strip() for cell in rows[0].strip("|").split("|")]
if fields[5] != "—" or fields[9:12] != [owner, "IN_PROGRESS", branch] or fields[13] != "—":
    sys.exit("Réservation, branche, blocage ou prérequis incompatibles")
entry = [cell.strip() for cell in log[-1].strip("|").split("|")]
if len(entry) != 9 or any(value in {"", "—"} for value in entry):
    sys.exit("Réservation incomplète")
if entry[2] != owner or entry[3] == owner:
    sys.exit("Vérifier l’auteur et le tiers de revue")
if len(entry[1]) != 40 or any(c not in "0123456789abcdef" for c in entry[1]):
    sys.exit("SHA avant réservation invalide")
subprocess.run(["git", "merge-base", "--is-ancestor", entry[1], "HEAD^"], check=True)
PY
  test -z "$(git branch --list "migration/$id-*")"
  test ! -e "$arbre"
  test ! -L "$arbre"
  git -C /workspace check-ignore -q ".cache/$id-$suffixe"
  git worktree list --porcelain
  test "$(git rev-parse HEAD)" = "$base"
  test -z "$(git status --porcelain)"
  git worktree add -b "$branche" "$arbre" "$base"
  test "$(git -C "$arbre" rev-parse --show-toplevel)" = "$arbre"
  test "$(git -C "$arbre" branch --show-current)" = "$branche"
  test "$(git -C "$arbre" rev-parse HEAD)" = "$base"
  git -C "$arbre" status --short --branch
)
```

Exécuter la fonction seule, hors condition Bash et sans masquer son code de sortie. Choisir **uniquement la ligne du ticket réservé**. Les commentaires indiquent les branches attendues. Les chemins sont sous `/workspace/.cache/` et portent le nom de la branche sans le préfixe `migration/`.

```bash
creer_worktree_migration MIG-001  # migration/MIG-001-droits
creer_worktree_migration MIG-002  # migration/MIG-002-mesures
creer_worktree_migration MIG-003  # migration/MIG-003-corpus
creer_worktree_migration MIG-004  # migration/MIG-004-historique
creer_worktree_migration MIG-005  # migration/MIG-005-contrat
```

Ne pas rejouer la création sur un arbre existant. En cas d’interruption, vérifier l’identité du worktree, la base et la réservation avec le coordinateur avant de reprendre. Aucun nettoyage, remplacement ou changement de branche automatique.

## 4. Fichiers, ports, caches et ressources

| Ressource | Partage et prévention des conflits |
|---|---|
| Fichiers suivis | Chaque auteur modifie uniquement sa fiche dans `docs/migration-native/tickets/00-foundation/` et `experiments/migration-native/MIG-NNN/` pour ses recettes, exemples et relevés filtrés. Les autres fiches, le schéma commun hors banc, les fixtures existantes, l’application, les locks, les scripts partagés et les ADR sont en lecture seule. Registre réservé au coordinateur |
| Résultats | Répertoires propres à chaque worktree. Sorties lourdes, captures et témoins temporaires sous `data/output/MIG-NNN/` ignoré. Aucun fichier personnel, secret, profil ou binaire produit versionné. 004 lit les fixtures initiales sans consommer les nouveaux cas de 003 |
| Vite et FastAPI | Les serveurs Playwright intégrés lancent 5173/8000 et peuvent réutiliser un processus existant. Vérifier PID et propriétaire. Sérialiser ces ports par défaut. Pour deux environnements sans mesure concurrente, proposer 5173/8000 et 5174/8001 après contrôle de disponibilité. CORS de développement autorise 5173 et 5174 |
| Serveurs distincts | Démarrer ses propres services sur loopback dans le bon arbre. Par exemple pour le second, backend sur 127.0.0.1:8001 et Vite sur 127.0.0.1:5174 avec `VITE_PDF_ENGINE_URL=http://127.0.0.1:8001`. Fournir à Playwright `QA_SKIP_WEBSERVERS=1`, `QA_BASE_URL=http://127.0.0.1:5174` et `QA_BACKEND_URL=http://127.0.0.1:8001`. Changer les URL seules ne change pas les ports des commandes intégrées. Ne jamais arrêter un service tiers |
| Caches et outils | Isoler node_modules, npm, uv, environnement virtuel, navigateurs, Cargo et rapports. Playwright impose aussi `.uv-cache` à la racine de son worktree. Le build Linux force `apps/desktop/src-tauri/target`. Vérifier les chemins réellement utilisés, ne pas partager de répertoire inscriptible ni purger `/workspace/.cache/arch-001` |
| OS et mesures | Verrou exclusif sur l’hôte de 002 durant les séries, y compris CPU, GPU, mémoire, disque et charge thermique. Pas de 004, build, OCR ou génération lourde sur cet hôte au même moment. Sérialiser les tests desktop partageant profil, association OS ou instance unique. `PDF_STUDIO_QA_DATA_ROOT` est limité au debug sous data/output. Vérifier PID et hash du binaire. Les worktrees n’isolent pas une session OS |

Dans chaque terminal d’agent, **depuis son worktree confirmé**, appliquer ces réglages aux outils utilisés. Vérifier les caches préparés sur l’hôte et ne pas inclure leur installation dans les séries de référence.

```bash
WT=$(git rev-parse --show-toplevel)
export npm_config_cache="$WT/.cache/npm"
export UV_CACHE_DIR="$WT/.cache/uv" UV_PROJECT_ENVIRONMENT="$WT/.cache/venv"
export CARGO_TARGET_DIR="$WT/.cache/target"
export PLAYWRIGHT_BROWSERS_PATH="$WT/.playwright-browsers"
```

## 5. Démarrage indépendant et sortie

Ouvrir une session dans le worktree vérifié et y envoyer le bloc complet correspondant dans les [cinq prompts indépendants](FIRST_WAVE_PROMPTS.md). Les prompts n’exigent aucune substitution. Le nom de l’agent et la base sont ceux communiqués par le coordinateur et contrôlés localement. Un agent travaillant dans le mauvais arbre ou sans réservation doit s’arrêter.

Pour le lanceur Codex, vérifier les identifiants réellement disponibles et l’effort dans l’interface ou via l’aide locale. Exemples pour un catalogue qui les expose, `gpt-6.2-sol` et `gpt-6.3-astra`, efforts `high` ou `xhigh`. Consulter la [référence des commandes](https://developers.openai.com/codex/cli/reference/) et des [réglages](https://developers.openai.com/codex/config-reference/). Ne pas substituer silencieusement un modèle, étendre les permissions ou confondre recommandation et identité réservée.

L’auteur transmet ses commits et ses preuves. Le tiers vérifie indépendamment et renseigne §17. Après intégration autorisée seulement, l’intégrateur contrôle le résultat et renseigne les SHA intégrés avant DONE. Vérifier `git merge-base --is-ancestor "$SHA_INTEGRE" "$BASE"` pour chaque dépendance sur la base prévue.

- **001 seul** rend 020 éligible sous réserve des droits et des cibles. **001 et 003** rendent 006 éligible. **003 et 005** rendent 009 éligible. Leurs locks et bancs doivent rester séparés.
- **006** ouvre 008, 017 et 018. **002, 005 et 006** ouvrent 007. **001, 002 et 009** permettent de soumettre 011, sous réserve de l’autorisation applicative et de la décision B3.
- Pour 010 et les suivants, appliquer la [décision intermédiaire et les conditions par phase](MIGRATION_PLAN.md). Les [rangs et verrous](DEPENDENCIES.md) indiquent les autres travaux simultanés possibles. Aucune libération par simple arrivée au rang suivant.
