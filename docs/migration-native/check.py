"""Verify the migration dossier from any working directory, Python 3.11+."""

import ast
import re
import sys
import tomllib
from graphlib import TopologicalSorter
from pathlib import Path
from urllib.parse import unquote, urlsplit

DOC = Path(__file__).resolve().parent
ROOT = DOC.parents[1]
ID = r"MIG-\d{3}"
STATES = {"BACKLOG", "READY", "IN_PROGRESS", "REVIEW", "VALIDATED", "DONE", "BLOCKED"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return path.read_text(encoding="utf-8")


def registry():
    content = read(DOC / "TICKET_REGISTRY.md")
    gate = re.findall(r"^PLAN_(APPROVED|APPROVAL_REQUIRED)$", content, re.M)
    require(len(gate) == 1, "Missing or ambiguous plan decision")
    rows = {}
    branches = set()
    owners = set()
    for line in content.splitlines():
        if not line.startswith("| [MIG-"):
            continue
        label, lot, priority, size, risk, deps, agent, state, branch, commits, block = (
            v.strip() for v in line.strip("|").split("|")
        )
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
        for field, value in (
            ("Lot", ticket.parent.name),
            ("Priorité", priority),
            ("Complexité", size),
            ("Risque", risk),
            ("Dépendances obligatoires", deps),
        ):
            baseline = body.split("## 1. ")[0]
            amendments = body.split("## 15. ")[1].split("## 16. ")[0]
            active = re.findall(
                r"^- " + re.escape(field) + r" : (.+)$", baseline + amendments, re.M
            )
            require(active and active[-1] == value, f"{key} {field}")
        require(
            state in STATES and (gate == ["APPROVED"] or state == "BACKLOG"),
            f"{key} gate",
        )
        if state in {"IN_PROGRESS", "REVIEW", "VALIDATED"}:
            require(
                branch.startswith("migration/" + key + "-") and branch not in branches,
                f"{key} branch collision",
            )
            require(
                agent not in owners and agent != "—", f"{key} concurrent assignment"
            )
            branches.add(branch)
            owners.add(agent)
        if state == "DONE":
            require(re.search(r"\b[0-9a-f]{7,40}\b", commits), f"{key} commit")
        if state == "BLOCKED":
            require(block not in {"", "—"}, f"{key} missing reason")
        parents = [] if deps == "—" else deps.split(", ")
        require(len(parents) == len(set(parents)), f"{key} duplicate edge")
        rows[key] = (ticket, parents, state)
    require(
        rows and {v[0] for v in rows.values()} == set((DOC / "tickets").rglob("*.md")),
        "Missing or unregistered tickets",
    )
    for key, (_, parents, state) in rows.items():
        for dep in parents:
            require(dep in rows, f"{key} unknown {dep}")
            require(
                state in {"BLOCKED", "BACKLOG"} or rows[dep][2] == "DONE",
                f"{key} depends on unfinished {dep}",
            )
    return {k: v[1] for k, v in rows.items()}


def graph(edges):
    chains = {}
    for key in TopologicalSorter(edges).static_order():
        chains[key] = max((chains[p] for p in edges[key]), key=len, default=[]) + [key]
    chain = max(chains.values(), key=len)
    lines = ["| Rang | Tickets indépendants sous réserve des verrous |", "|---|---|"]
    for i in range(1, len(chain) + 1):
        ids = sorted(k[4:] for k, c in chains.items() if len(c) == i)
        lines.append(f"| {i} | {', '.join(ids)} |")
    text = read(DOC / "DEPENDENCIES.md")
    for tag, part in (
        ("WAVES", "\n".join(lines)),
        ("CHAIN", " → ".join(k[4:] for k in chain)),
    ):
        block = f"<!-- {tag} -->\n{part}\n<!-- END {tag} -->"
        if block not in text:
            print(block)
            raise ValueError(f"{tag} differs from calculated graph")
    require(set(chains) == ancestors(edges, "MIG-909"), "Unconnected to final review")
    print(
        f"{len(edges)} tickets, {sum(map(len,edges.values()))} edges, {len(chain)} levels"
    )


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
    try:
        data = registry()
        graph(data)
        links(data)
        coverage()
    except (ValueError, OSError, KeyError) as error:
        sys.exit(str(error))
