"""Verify the migration dossier from any working directory, Python 3.11+."""

import argparse
import ast
import re
import subprocess
import sys
import tomllib
from datetime import UTC, date, datetime
from graphlib import TopologicalSorter
from pathlib import Path
from urllib.parse import unquote, urlsplit

DOC = Path(__file__).resolve().parent
ROOT = DOC.parents[1]
ID = r"MIG-\d{3}"
FEATURE_ID = r"[A-Z][A-Z0-9]*(?:-[A-Z][A-Z0-9]*)*-[0-9]{3}(?:-REWORK-[0-9]{3})?"
FEATURE_SECTION = "## Mandats documentaires et par fonctionnalité"
FEATURE_HEADER = "| Mandat | Agent | Statut | Branche |"
STATES = {"BACKLOG", "READY", "IN_PROGRESS", "REVIEW", "VALIDATED", "DONE", "BLOCKED"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return path.read_text(encoding="utf-8")


def integrated(sha: str, label: str) -> None:
    require(re.fullmatch(r"[a-f0-9]{40}", sha), f"{label} full SHA required")
    obj = subprocess.run(
        ["git", "cat-file", "-t", sha], cwd=ROOT, capture_output=True, text=True
    )
    require(obj.stdout.strip() == "commit", f"{label} unknown commit {sha}")
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", sha, "HEAD"], cwd=ROOT
    )
    require(result.returncode == 0, f"{label} not integrated at HEAD: {sha}")


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", "--no-optional-locks", *args], cwd=ROOT, text=True
    ).strip()


def check_session(ticket: str, owner: str, base: str) -> None:
    """Read-only preflight, after the normal plan, registry and graph checks."""
    require(ROOT == Path("/workspace") == Path.cwd(), "Wrong checkout")
    require(
        re.fullmatch(ID, ticket) and re.fullmatch(r"[a-f0-9]{40}", base), "ID or base"
    )
    path = "docs/migration-native/TICKET_REGISTRY.md"
    central = "refs/heads/migration/python-to-native"
    require(git("rev-parse", central) == base, "Coordinator base changed")
    require(git("rev-parse", "HEAD") == base, "Session base changed")
    require(not git("status", "--porcelain", "--untracked-files=all"), "Dirty checkout")
    content = read(ROOT / path).strip()
    require(content == git("show", f"{central}:{path}"), "Registry mismatch")
    lines = content.splitlines()
    rows = [s for s in lines if s.startswith(f"| [{ticket}]")]
    log = [s for s in lines if s.startswith(f"| {ticket} |")]
    require("PLAN_APPROVED" in lines and len(rows) == 1 and log, "Missing reservation")
    fields = [v.strip() for v in rows[0].strip("|").split("|")]
    branch = git("branch", "--show-current")
    require(
        fields[9:12] == [owner, "IN_PROGRESS", branch] and fields[13] == "—",
        "Wrong author, state, branch or blocker",
    )
    entry = [v.strip() for v in log[-1].strip("|").split("|")]
    require(
        len(entry) == 9 and all(v not in {"", "—"} for v in entry), "Incomplete log"
    )
    require(
        entry[2] == owner and entry[3].casefold() != owner.casefold(), "Review identity"
    )
    reservation = git("log", "-1", "--format=%H", base, "--", path)
    require(
        re.fullmatch(r"[a-f0-9]{40}", entry[1])
        and entry[1] == git("rev-parse", reservation + "^"),
        "Wrong prior SHA",
    )
    start, end = entry[5].split("/")
    require(start.endswith("Z") and end.endswith("Z"), "UTC required")
    require(
        datetime.fromisoformat(start)
        <= datetime.now(UTC)
        < datetime.fromisoformat(end),
        "Outside reservation window",
    )
    require(
        git("rev-parse", central) == git("rev-parse", "HEAD") == base
        and git("branch", "--show-current") == branch
        and not git("status", "--porcelain", "--untracked-files=all"),
        "Checkout changed during checks",
    )
    print(f"{ticket} {branch} {base} — verify resources and permissions separately")


def feature_mandates(content: str, approved: bool) -> dict[Path, str]:
    lines = content.splitlines()
    require(lines.count(FEATURE_SECTION) == 1, "Missing or duplicate feature section")
    start = lines.index(FEATURE_SECTION) + 1
    end = next(
        (i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines)
    )
    section = lines[start:end]
    require(section.count(FEATURE_HEADER) == 1, "Missing or duplicate feature table")
    rows = {}
    for i, line in enumerate(lines):
        line = line.strip()
        if not line.startswith("|"):
            continue
        if not start <= i < end:
            require(
                not re.match(r"\|\s*\[(?!MIG-)" + FEATURE_ID + r"\]", line),
                "Feature mandate outside its table",
            )
            continue
        if line in {FEATURE_HEADER, "|---|---|---|---|"}:
            continue
        match = re.fullmatch(
            rf"\| \[({FEATURE_ID})\]\(([^)]+)\) \| ([^|]+) \| (\w+) \| ([^|]+) \|",
            line,
        )
        require(match, f"Malformed feature mandate: {line}")
        key, link, owner, state, branch = match.groups()
        owner, branch = owner.strip(), branch.strip()
        require(not key.startswith("MIG-"), f"{key} reserved migration namespace")
        require(link == f"tickets/{key}.md", f"{key} noncanonical ticket path")
        ticket = DOC / link
        require(ticket not in rows, f"{key} duplicated")
        require(
            re.fullmatch(rf"# {key} — .+", read(ticket).partition("\n")[0]),
            f"{key} title mismatch",
        )
        require(state in STATES and (approved or state == "BACKLOG"), f"{key} gate")
        rows[ticket] = state
        if state in {"BACKLOG", "READY"} or (
            state == "BLOCKED" and owner == branch == "—"
        ):
            require(owner == branch == "—", f"{key} unexpected assignment")
            continue
        require(
            owner not in {"", "—"}
            and re.fullmatch(rf"(?:agent/|migration/{key}-)[A-Za-z0-9][A-Za-z0-9_-]*", branch),
            f"{key} invalid assignment",
        )
        log = [line for line in lines if re.match(rf"\|\s*{key}\s*\|", line)]
        require(log, f"{key} missing reservation log")
        entry = [value.strip() for value in log[-1].strip("|").split("|")]
        require(
            len(entry) == 9
            and all(value not in {"", "—"} for value in entry)
            and re.fullmatch(r"[a-f0-9]{40}", entry[1])
            and entry[2] == owner
            and entry[3].casefold() != owner.casefold(),
            f"{key} invalid reservation log",
        )
        dates = entry[5].split("/")
        require(
            len(dates) == 2 and all(value.endswith("Z") for value in dates),
            f"{key} reservation interval must be UTC",
        )
        require(
            datetime.fromisoformat(dates[0]) < datetime.fromisoformat(dates[1]),
            f"{key} invalid reservation interval",
        )
        if state == "IN_PROGRESS":
            integrated(entry[1], f"{key} reservation base")
    return rows


def registry() -> dict[str, list[str]]:
    content = read(DOC / "TICKET_REGISTRY.md")
    gate = re.findall(r"^PLAN_(APPROVED|APPROVAL_REQUIRED)$", content, re.M)
    require(len(gate) == 1, "Missing or ambiguous plan decision")
    decisions = re.findall(r"^PLAN_DECISION (.*)$", content, re.M)
    if gate == ["APPROVED"]:
        require(len(decisions) == 1, "Dated PLAN_DECISION required")
        when, sha, reference = decisions[0].split(maxsplit=2)
        require(date.fromisoformat(when).isoformat() == when, "Invalid decision date")
        require(reference.strip() != "—", "Missing decision reference")
        integrated(sha, "Approved plan")
    else:
        require(not decisions, "Decision conflicts with pending plan")
    features = feature_mandates(content, gate == ["APPROVED"])
    # The maintainer's cross-cutting mandates are registered outside the 71-node DAG.
    missions = {
        "MIG-MVP-001": "MIG-MVP-001_NATIVE_BACKEND_MVP.md",
        "MIG-MVP-002": "MIG-MVP-002_MUPDF_NATIVE_BACKEND.md",
        "MIG-MVP-003": "MIG-MVP-003_RESTAURATION_FONCTIONNALITES.md",
        "MIG-MVP-003-REWORK-001": "MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md",
        "MIG-MVP-003-REWORK-002": "MIG-MVP-003-REWORK-002_STABILISATION_GEOMETRIE_TEXTE_FORMULAIRES.md",
        "MIG-MVP-003-REWORK-003": "MIG-MVP-003-REWORK-003_QUALITE_AFFICHAGE_ET_EXPERIENCE_UTILISATEUR.md",
        "MIG-MVP-004": "MIG-MVP-004_FONCTIONNALITES_AVANCEES_ET_PDF_COMPLEXES.md",
    }
    active_missions = 0
    for ticket_id, filename in missions.items():
        entries = re.findall(
            rf"^\| \[{ticket_id}\]\(tickets/{re.escape(filename)}\) "
            r"\| ([^|]+) \| (IN_PROGRESS|PARTIAL|BLOCKED|REVIEW) \| (agent/[\w-]+) \|$",
            content, re.M,
        )
        mission = DOC / "tickets" / filename
        require(len(entries) == 1 and read(mission).startswith(f"# {ticket_id} — "), "MVP mandate")
        owner, status, _ = entries[0]
        active_missions += status == "IN_PROGRESS"
        require(owner.strip() not in {"", "—"} and gate == ["APPROVED"], "MVP reservation")
        require(
            re.search(rf"^\| {ticket_id} \| [a-f0-9]{{40}} \| " + re.escape(owner) + r" \|", content, re.M),
            "Missing MVP reservation log",
        )
    rows = {}
    branches = set()
    owners = set()
    peers = {}
    for line in content.splitlines():
        if not line.startswith("| [MIG-") or any(line.startswith(f"| [{ticket}]") for ticket in missions):
            continue
        (
            label,
            lot,
            priority,
            size,
            risk,
            deps,
            model,
            effort,
            review,
            agent,
            state,
            branch,
            commits,
            block,
        ) = (v.strip() for v in line.strip("|").split("|"))
        match = re.fullmatch(r"\[(" + ID + r")\]\(([^)]+)\) (.+)", label)
        require(match, label)
        key, link, title = match.groups()
        require(key not in rows, f"{key} duplicated")
        ticket = DOC / link
        require(ticket.parent.parent == DOC / "tickets", link)
        require(
            ticket.name.startswith(key + "-")
            and ticket.parent.name.startswith(lot + "-"),
            key,
        )
        body = read(ticket)
        require(body.startswith(f"# {key} — {title}\n"), f"{key} title mismatch")
        sections = re.findall(r"^## (\d+)\. ", body, re.M)
        require(sections == list(map(str, range(1, 18))), f"{key} sections")
        require(re.search(r"^- \[[ xX]\] C1 ", body, re.M), f"{key} acceptance")
        require("**Cas directeur obligatoire**" in body, f"{key} case")
        baseline = body.split("## 1. ")[0]
        amendments = body.split("## 15. ")[1].split("## 16. ")[0]
        metadata = baseline + amendments
        require(model in {"Sol", "Astra 6.3"}, f"{key} model")
        require(effort in {"Medium", "High", "Extra High"}, f"{key} effort")
        require(review not in {"", "—"}, f"{key} independent review")
        require(
            re.search(r"^- Escalade : si .+, .+", metadata, re.M), f"{key} escalation"
        )
        if "ARCH-003" in amendments:
            require(
                re.search(r"^- \[[ xX]\] A1 ", amendments, re.M), f"{key} amendment"
            )
        parallel = re.findall(
            r"^- Parallélisable avec / conflits connus : (.+)$", metadata, re.M
        )
        require(parallel, f"{key} parallelism")
        peers[key] = re.findall(ID, parallel[-1].split(".")[0])
        for field, value in (
            ("Lot", ticket.parent.name),
            ("Priorité", priority),
            ("Complexité", size),
            ("Risque", risk),
            ("Dépendances obligatoires", deps),
            ("Modèle recommandé", model),
            ("Effort de raisonnement recommandé", effort),
            ("Revue indépendante", "obligatoire · " + review),
        ):
            active = re.findall(r"^- " + re.escape(field) + r" : (.+)$", metadata, re.M)
            require(active and active[-1] == value, f"{key} {field}")
        require(
            state in STATES and (gate == ["APPROVED"] or state == "BACKLOG"),
            f"{key} gate",
        )
        if state in {"IN_PROGRESS", "REVIEW", "VALIDATED"}:
            require(
                (
                    branch.startswith("migration/" + key + "-")
                    or re.fullmatch(r"agent/[A-Za-z0-9][A-Za-z0-9_-]*", branch)
                )
                and branch not in branches,
                f"{key} branch collision",
            )
            require(
                agent not in owners and agent not in {"", "—"},
                f"{key} concurrent assignment",
            )
            branches.add(branch)
            owners.add(agent)
        if state == "DONE":
            for commit in commits.split(", "):
                integrated(commit, key)
        if state == "BLOCKED":
            require(block not in {"", "—"}, f"{key} missing reason")
        parents = [] if deps == "—" else deps.split(", ")
        require(len(parents) == len(set(parents)), f"{key} duplicate edge")
        rows[key] = (ticket, parents, state)
    require(
        sum(state == "IN_PROGRESS" for _, _, state in rows.values())
        + active_missions
        + sum(state == "IN_PROGRESS" for state in features.values())
        <= 1,
        "Multiple tickets in progress",
    )
    require(
        rows and {
            *(DOC / "tickets" / name for name in missions.values()),
            *(v[0] for v in rows.values()),
            *features,
        } == set((DOC / "tickets").rglob("*.md")) - {DOC / "tickets" / "QA_WINDOWS_MIG_MVP_002.md"},
        "Missing or unregistered tickets",
    )
    for key, (_, parents, state) in rows.items():
        for dep in parents:
            require(dep in rows, f"{key} unknown {dep}")
            require(
                state in {"BLOCKED", "BACKLOG"} or rows[dep][2] == "DONE",
                f"{key} depends on unfinished {dep}",
            )
    edges = {k: v[1] for k, v in rows.items()}
    for key, candidates in peers.items():
        for peer in candidates:
            require(peer in edges, f"{key} unknown peer {peer}")
            require(
                key not in ancestors(edges, peer) and peer not in ancestors(edges, key),
                f"{key} cannot run alongside {peer}",
            )
    return edges


def graph_blocks(edges: dict[str, list[str]]) -> dict[str, str]:
    chains = {}
    counts = {}
    for key in TopologicalSorter(edges).static_order():
        chains[key] = max((chains[p] for p in edges[key]), key=len, default=[]) + [key]
        counts[key] = (
            sum(counts[p] for p in edges[key] if len(chains[p]) + 1 == len(chains[key]))
            or 1
        )
    end = "MIG-909"
    require(set(chains) == ancestors(edges, end), "Unconnected to final review")
    critical = {end}
    for key in reversed(chains):
        if key in critical:
            critical.update(
                p for p in edges[key] if len(chains[p]) + 1 == len(chains[key])
            )
        for parent in edges[key]:
            require(
                not any(
                    parent in ancestors(edges, other)
                    for other in edges[key]
                    if other != parent
                ),
                f"Redundant edge {parent} -> {key}",
            )
    chain = max(chains.values(), key=len)
    lines = ["| Rang | Tickets indépendants sous réserve des verrous |", "|---|---|"]
    for i in range(1, len(chain) + 1):
        ids = sorted(k[4:] for k, c in chains.items() if len(c) == i)
        lines.append(f"| {i} | {', '.join(ids)} |")
    paths = f"{counts[end]:,}".replace(",", " ")
    return {
        "WAVES": "\n".join(lines),
        "CHAIN": " → ".join(k[4:] for k in chain),
        "CRITICAL": f"{paths} chemins maximaux, {len(critical)} tickets concernés.\n\n"
        + ", ".join(sorted(k[4:] for k in critical)),
    }


def graph(edges: dict[str, list[str]]) -> None:
    text = read(DOC / "DEPENDENCIES.md")
    blocks = graph_blocks(edges)
    for tag, part in blocks.items():
        block = f"<!-- {tag} -->\n{part}\n<!-- END {tag} -->"
        if text.count(f"<!-- {tag} -->") != 1 or block not in text:
            print(block)
            raise ValueError(f"{tag} differs from calculated graph")
    levels = blocks["WAVES"].count("\n") - 1
    print(
        f"{len(edges)} tickets, {sum(map(len, edges.values()))} edges, {levels} levels"
    )
    print(blocks["CRITICAL"].splitlines()[0])


def ancestors(edges, end):
    pending, seen = [end], set()
    while pending:
        key = pending.pop()
        if key not in seen:
            seen.add(key)
            pending.extend(edges[key])
    return seen


def links(edges):
    total = 0
    for path in DOC.rglob("*.md"):
        body = read(path)
        require(
            set(re.findall(r"\b" + ID + r"\b", body)) <= edges.keys(),
            f"Unknown ID in {path}",
        )
        for raw in re.findall(r"\]\(([^)]+)\)", body):
            url = urlsplit(raw)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            require(
                target.is_relative_to(ROOT) and target.exists(), f"{path} missing {raw}"
            )
            total += 1
    print(f"{total} local links, all migration IDs resolved")


def coverage():
    service = ROOT / "services/pdf-engine"
    audit = read(DOC / "AUDIT_CURRENT_STACK.md")
    routes = set()
    for path in (service / "app").rglob("*.py"):
        for node in ast.walk(ast.parse(read(path))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    if (
                        isinstance(dec, ast.Call)
                        and isinstance(dec.func, ast.Attribute)
                        and dec.func.attr in {"get", "post", "put", "delete", "patch"}
                        and dec.args
                        and isinstance(dec.args[0], ast.Constant)
                    ):
                        routes.add(dec.args[0].value)
    lines = re.findall(r"^\| A\d\d .*", audit, re.M)
    require(
        len(lines) == len(routes) and len({line[2:5] for line in lines}) == len(lines),
        "route count",
    )
    for route in routes:
        require(sum(route + " |" in line for line in lines) == 1, f"route {route}")
    packages = tomllib.loads(read(service / "uv.lock"))["package"]
    inventory = read(DOC / "PYTHON_INVENTORY.md")
    for pkg in packages:
        require(pkg["name"] + " " + pkg["version"] in inventory, pkg["name"])
    print(f"{len(routes)} explicit endpoints, {len(packages)} uv records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", nargs=3, metavar=("ID", "OWNER", "BASE"))
    args = parser.parse_args()
    try:
        data = registry()
        graph(data)
        links(data)
        coverage()
        if args.session:
            check_session(*args.session)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
