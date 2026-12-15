# Première vague après validation humaine

**État de remise · aucune autorisation, aucune réservation.** Le [registre](TICKET_REGISTRY.md) fait foi. Les commandes ci-dessous sont une procédure future. Il faut une décision explicite sur le plan, son SHA et les études permises, puis l’attribution de chaque ticket. Aucun code applicatif dans cette vague.

## Répartition et ressources

| ID et suffixe de branche | Agent recommandé | Livrable réservé et revue par un tiers |
|---|---|---|
| MIG-001 · droits | Astra 6.3 High | Dossier par composant, versions/triples et variantes, étude/intégration/diffusion. Relecture licences et distribution, décision humaine sur toute inconnue |
| MIG-002 · mesures | Sol High | Référence desktop par hôte, campagnes brutes, marges et refus. Relecture performance sur hôte exclusif |
| MIG-003 · corpus | Sol High | Manifeste des 34 fixtures et générateurs synthétiques GREF. Relecture indépendante du graphe PDF et des oracles |
| MIG-004 · historique | Sol High | Traces H1–H4 sur la base historique, page étrangère et fichier rouvert. Relecture UI et confidentialité |
| MIG-005 · contrat | Astra 6.3 Extra High | Schéma neutre et exemples, générations et effets. Relecture croisée frontend, shell, moteur et QA |

Chaque branche réserve sa fiche et uniquement son sous-dossier `experiments/migration-native/MIG-NNN/` pour recettes, petits témoins textuels ou relevés filtrés. Préparer les sorties volumineuses ou sensibles dans le répertoire ignoré de test de ce worktree. Ne jamais intégrer de données personnelles, profils, secrets ou binaires de build. Toute extension de périmètre passe par le coordinateur. Le registre, le plan, les ADR et les interfaces applicatives restent hors de ces cinq réservations.

Les cinq études n’ont aucun parent. Démarrer en priorité 001 et 003 pour la chaîne native, réserver les machines de 002 immédiatement et préparer 005 en parallèle. 004 peut lire les fixtures existantes sans attendre 003. Réserver un autre hôte ou un autre créneau que 002 pour toute charge, y compris les builds et la génération lourde. Si trois exécutants sont disponibles, commencer par 001, 002, 003 puis attribuer 005 et 004 dès libération. Un reviewer distinct doit rester disponible pour chaque résultat.

## 1. Contrôle du coordinateur

Depuis le worktree d’intégration, avant puis après chaque réservation. Lire [AGENTS](AGENTS.md). Comparer la référence de main, les deux HEAD, les arbres et les verrous, sans actualisation distante.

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

Conserver le code du contrôle global. Les deux erreurs historiques et la décision nécessaire pour DOC sont décrites dans le [rapport](ARCH-003_PLAN_REMEDIATION.md). Arrêter sur toute nouvelle erreur. Ne jamais transformer un échec en PASS. Le coordinateur consigne l’accord puis, sous verrou exclusif, les passages READY et IN_PROGRESS autorisés, l’agent réel, la branche, le reviewer, les chemins, l’hôte et le créneau. Vérifier la ligne et HEAD avant chaque écriture. Commit de réservation central séparé. Communiquer à l’exécutant son SHA complet et son périmètre. Aucun agent ne se réserve lui-même.

## 2. Création et lancement contrôlés

Exécuter le bloc Bash suivant **une seule fois par réservation**, dans un terminal du coordinateur depuis l’intégration propre. Saisir l’ID, le nom exact de l’agent et le SHA du commit de réservation convenu, qui doit encore être HEAD. Si le registre a avancé, le coordinateur revérifie les verrous et communique une nouvelle base commune avant création. Les entrées attendues sont les identifiants affichés dans le registre. Aucun secret.

Les noms Sol et Astra 6.3 sont les affectations du plan. Renseigner `SOL_ID` et `ASTRA63_ID` avec les identifiants effectivement disponibles dans le lanceur autorisé. Exemples pour un catalogue qui les expose, `gpt-6.2-sol` et `gpt-6.3-astra`. Ne pas substituer de modèle sans le signaler. L’effort High correspond à `high`, Extra High à `xhigh`. Vérifier l’aide locale `codex --help` et la [référence des commandes](https://developers.openai.com/codex/cli/reference/) et des [efforts disponibles](https://developers.openai.com/codex/config-reference/). Si le lanceur diffère, utiliser le même worktree et le prompt complet dans son interface. Aucun lancement automatique en série. Après confirmation des deux identifiants, les fournir dans le terminal, par exemple avec `export SOL_ID=gpt-6.2-sol ASTRA63_ID=gpt-6.3-astra` si le catalogue local utilise ces noms. Si la protection du dépôt empêche un commit local, conserver les modifications et transmettre le blocage au coordinateur. Ne pas élargir les permissions.

```bash
(
  set -euo pipefail
  cd /workspace/.cache/arch-001
  read -r -p "ID réservé (MIG-001 à MIG-005) " ID
  read -r -p "Agent inscrit au registre " OWNER
  read -r -p "SHA complet de réservation confirmé " BASE
  case "$ID" in
    MIG-001) SLUG=droits; MODEL=${ASTRA63_ID:?}; EFFORT=high
      TASK="Établis la matrice des droits par variante, OS et triple. Distingue étude, intégration et diffusion. Fixe les entrées candidates de 006 et 020. Signale toute inconnue sans décider des droits." ;;
    MIG-002) SLUG=mesures; MODEL=${SOL_ID:?}; EFFORT=high
      TASK="Sur les hôtes réservés, mesure la référence historique par profil. Conserve les séries brutes, les refus et les budgets à ratifier. Documente tout hôte ou paquet manquant sans simuler une mesure." ;;
    MIG-003) SLUG=corpus; MODEL=${SOL_ID:?}; EFFORT=high
      TASK="Vérifie les 34 empreintes et construis les oracles synthétiques GREF, y compris annotation invisible, widget, groupe et image partagée. Prouve les deux générations et les mutations négatives." ;;
    MIG-004) SLUG=historique; MODEL=${SOL_ID:?}; EFFORT=high
      TASK="Sur le créneau réservé hors mesures, reproduis H1 à H4 sur les fixtures existantes. Compare la page étrangère, les transitions, la sélection et la sortie rouverte. Ne corrige aucun défaut." ;;
    MIG-005) SLUG=contrat; MODEL=${ASTRA63_ID:?}; EFFORT=xhigh
      TASK="Décris le contrat neutre et teste les exemples TS et Rust hors produit. Couvre les versions, générations, terminaux, deux effets disque et trois entrées de conversion. Soumets les arbitrages sans les trancher." ;;
    *) exit 2 ;;
  esac
  BRANCH="migration/$ID-$SLUG"
  WT="/workspace/.cache/$ID-$SLUG"
  test "$(git branch --show-current)" = migration/python-to-native
  test "$(git rev-parse HEAD)" = "$BASE"
  test -z "$(git status --porcelain)"
  command -v codex
  python -B docs/migration-native/check.py
  python -B - "$ID" "$OWNER" "$BRANCH" <<'PY'
from pathlib import Path
import sys
ticket, owner, branch = sys.argv[1:]
lines = Path("docs/migration-native/TICKET_REGISTRY.md").read_text().splitlines()
rows = [line for line in lines if line.startswith("| [" + ticket + "]")]
if "PLAN_APPROVED" not in lines or len(rows) != 1:
    sys.exit("Visa ou ligne unique manquante")
fields = [cell.strip() for cell in rows[0].strip("|").split("|")]
if fields[5] != "—" or fields[9:12] != [owner, "IN_PROGRESS", branch]:
    sys.exit("Réservation ou prérequis incompatibles")
PY
  test -z "$(git branch --list "migration/$ID-*")"
  test ! -e "$WT"
  test ! -L "$WT"
  test "$(git rev-parse HEAD)" = "$BASE"
  git worktree add -b "$BRANCH" "$WT" "$BASE"
  test "$(git -C "$WT" rev-parse --show-toplevel)" = "$WT"
  test "$(git -C "$WT" rev-parse HEAD)" = "$BASE"
  export CARGO_TARGET_DIR="$WT/.cache/target" UV_CACHE_DIR="$WT/.cache/uv"
  export npm_config_cache="$WT/.cache/npm" UV_PROJECT_ENVIRONMENT="$WT/.cache/venv"
  PROMPT="Traite uniquement $ID pour $OWNER sur $BRANCH, base $BASE, dans $WT.
Lis AGENTS.md et docs/migration-native/AGENTS.md, README.md, les lectures imposées,
ta fiche et ses amendements §15. Vérifie visa, identité, SHA, droits et ressources réservées.
Limite tes écritures à ta fiche et à experiments/migration-native/$ID/ dans ce worktree,
hors sorties de test ignorées. Aucune modification applicative ni du registre, des ADR ou de main.
$TASK
Relève commandes, preuves et écarts C et A au §16. En cas de manque, propose BLOCKED.
Sinon soumets REVIEW à un tiers. Commits locaux selon le protocole. Aucun autre ticket,
aucun push, aucune fusion, publication ou approbation par toi-même."
  codex --cd "$WT" --sandbox workspace-write --model "$MODEL" \
    --config "model_reasoning_effort=\"$EFFORT\"" "$PROMPT"
)
```

Le script ne choisit pas les ports, les profils d’installation ou l’outil de signature. Ces ressources dépendent de l’hôte et doivent être attribuées avant la session. Vite autorisé en développement sur 5173/5174, FastAPI par défaut sur 8000. Si deux serveurs sont nécessaires, vérifier les origines, fournir individuellement QA_BASE_URL et QA_BACKEND_URL et utiliser QA_SKIP_WEBSERVERS seulement avec ses propres serveurs. Vérifier la cible effective du build Linux. Ne pas partager le même profil installé, le même répertoire de résultats ou l’instance unique. Après une interruption, conserver l’arbre et contacter le coordinateur pour reprise, sans relancer la création.

## 3. Sortie et vagues suivantes

L’auteur transmet ses commits et son dossier de preuve. Le tiers vérifie indépendamment et renseigne §17. Après intégration autorisée seulement, l’intégrateur contrôle le résultat et renseigne les SHA intégrés avant DONE. Vérifier `git merge-base --is-ancestor "$SHA_INTEGRE" "$BASE"` pour chaque dépendance sur la base prévue.

- **001 seul** libère potentiellement 020 pour l’essai de paquet témoin. **001 et 003** rendent 006 éligible. **003 et 005** rendent 009 éligible. Leurs locks et bancs doivent rester séparés.
- **006** ouvre 008, 017 et 018. **002, 005 et 006** ouvrent 007. **001, 002 et 009** permettent de soumettre 011, sous réserve de l’autorisation applicative et de la décision B3.
- Pour 010 et les suivants, appliquer la [décision intermédiaire et les conditions par phase](MIGRATION_PLAN.md). Les [rangs et verrous](DEPENDENCIES.md) indiquent les autres travaux simultanés possibles. Aucune libération par simple arrivée au rang suivant.
