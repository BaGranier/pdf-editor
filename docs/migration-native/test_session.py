"""Synthetic assignments only. No writes to the registry or Git."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import check

BASE = "a" * 40
PRIOR = "b" * 40
BRANCH = "agent/session-003"
REGISTRY = check.DOC / "TICKET_REGISTRY.md"
FEATURE_ROW = "| [WORKFLOW-001](tickets/WORKFLOW-001.md) | — | READY | — |"


def assign(text: str, ticket: str, owner: str, branch: str) -> str:
    row = next(s for s in text.splitlines() if s.startswith(f"| [{ticket}]"))
    updated = row.replace(
        "| — | READY | — | — | — |", f"| {owner} | IN_PROGRESS | {branch} | — | — |"
    )
    return text.replace(row, updated) + (
        f"\n| {ticket} | {PRIOR} | {owner} | Reviewer | test | "
        "2000-01-01T00:00:00Z/2099-01-01T00:00:00Z | aucun | test | test |\n"
    )


class SessionTests(TestCase):
    def setUp(self) -> None:
        # Do not depend on the status, owner or journal of any real ticket.
        rows = ["PLAN_APPROVED", f"PLAN_DECISION 2026-12-15 {BASE} synthetic"]
        for line in check.read(REGISTRY).splitlines():
            if line.startswith("| [MIG-MVP-"):
                ticket = line.split("[", 1)[1].split("]", 1)[0]
                rows.append(line.split(" | ")[0] + " | Other | PARTIAL | agent/native |")
                rows.append(f"| {ticket} | {PRIOR} | Other |")
            elif line.startswith("| [MIG-"):
                fields = [cell.strip() for cell in line.strip("|").split("|")]
                state = "READY" if fields[5] == "—" else "BACKLOG"
                fields[9:] = ["—", state, "—", "—", "—"]
                rows.append("| " + " | ".join(fields) + " |")
        rows.extend([
            check.FEATURE_SECTION,
            check.FEATURE_HEADER,
            "|---|---|---|---|",
            FEATURE_ROW,
            "| [INFRA-001](tickets/INFRA-001.md) | — | READY | — |",
            "## Journal synthétique",
        ])
        self.text = assign("\n".join(rows), "MIG-003", "Author", BRANCH)
        self.branch = BRANCH
        self.central = BASE
        self.dirty = ""

    def git(self, *args: str) -> str:
        if args[0] == "rev-parse":
            if args[1].endswith("^"):
                return PRIOR
            return BASE if args[1] == "HEAD" else self.central
        return {
            "show": self.text.strip(),
            "branch": self.branch,
            "status": self.dirty,
            "log": BASE,
        }[args[0]]

    def run_checks(self, session: bool = True) -> None:
        read = check.read

        def synthetic(path: Path) -> str:
            return self.text if path == REGISTRY else read(path)

        with (
            patch.object(check, "read", synthetic),
            patch.object(check, "git", self.git),
            patch.object(check, "integrated") as ancestry,
            redirect_stdout(StringIO()),
        ):
            check.registry()
            ancestry.assert_any_call(BASE, "Approved plan")
            if session:
                check.check_session("MIG-003", "Author", BASE)

    def test_reserved_branches(self) -> None:
        self.run_checks()
        self.branch = "migration/MIG-003-corpus"
        self.text = self.text.replace(BRANCH, self.branch)
        self.run_checks()

    def test_overlapping_sessions(self) -> None:
        self.text = assign(self.text, "MIG-005", "Other", "agent/session-005")
        with self.assertRaisesRegex(ValueError, "Multiple tickets"):
            self.run_checks()

    def test_native_mandate_is_exclusive(self) -> None:
        for ticket in ("MIG-MVP-001", "MIG-MVP-002"):
            row = next(s for s in self.text.splitlines() if s.startswith(f"| [{ticket}]"))
            active = self.text.replace(row, row.replace("| PARTIAL |", "| IN_PROGRESS |"))
            with self.subTest(ticket=ticket), patch.object(self, "text", active):
                with self.assertRaisesRegex(ValueError, "Multiple tickets"):
                    self.run_checks()

    def test_feature_mandate_is_exclusive(self) -> None:
        self.text = self.text.replace(
            FEATURE_ROW,
            FEATURE_ROW.replace(
                "| — | READY | — |", "| Dev | IN_PROGRESS | agent/feature |"
            ),
        ) + (
            f"| WORKFLOW-001 | {PRIOR} | Dev | QA | test | "
            "2000-01-01T00:00:00Z/2099-01-01T00:00:00Z | aucun | test | test |\n"
        )
        with self.assertRaisesRegex(ValueError, "Multiple tickets"):
            self.run_checks()

        self.text = self.text.replace(
            f"| Author | IN_PROGRESS | {BRANCH} |", "| — | READY | — |"
        )
        self.run_checks(session=False)
        native = next(
            line for line in self.text.splitlines() if line.startswith("| [MIG-MVP-001]")
        )
        active = self.text.replace(native, native.replace("PARTIAL", "IN_PROGRESS"))
        with patch.object(self, "text", active):
            with self.assertRaisesRegex(ValueError, "Multiple tickets"):
                self.run_checks(session=False)

        for old, new, error in [
            ("| Dev | QA |", "| Dev | dev |", "invalid reservation log"),
            ("| Dev | QA |", "| Former dev | QA |", "invalid reservation log"),
            ("| WORKFLOW-001 |", "| PAGES-001 |", "missing reservation log"),
            ("agent/feature", "main", "invalid assignment"),
            ("2099-01-01", "1999-01-01", "invalid reservation interval"),
        ]:
            with self.subTest(error=error, new=new), patch.object(
                self, "text", self.text.replace(old, new)
            ):
                with self.assertRaisesRegex(ValueError, error):
                    self.run_checks(session=False)

    def test_feature_inventory_rejects_bad_rows(self) -> None:
        for replacement, error in [
            ("", "Missing or unregistered tickets"),
            (FEATURE_ROW + "\n" + FEATURE_ROW, "duplicated"),
            (FEATURE_ROW.replace("READY", "PARTIAL"), "gate"),
            (
                FEATURE_ROW.replace("tickets/WORKFLOW-001.md", "tickets/./WORKFLOW-001.md"),
                "noncanonical",
            ),
            (FEATURE_ROW.replace("WORKFLOW-001", "PAGES-001"), "PAGES-001.md"),
            (FEATURE_ROW.replace("WORKFLOW-001", "MIG-003"), "reserved migration namespace"),
        ]:
            with self.subTest(error=error), patch.object(
                self, "text", self.text.replace(FEATURE_ROW, replacement)
            ):
                with self.assertRaisesRegex((ValueError, FileNotFoundError), error):
                    self.run_checks()

    def test_feature_table_accepts_new_family_without_hardcoded_id(self) -> None:
        content = "\n".join([
            check.FEATURE_SECTION,
            check.FEATURE_HEADER,
            "|---|---|---|---|",
            FEATURE_ROW.replace("WORKFLOW-001", "QA-CORPUS-001"),
        ])
        ticket = check.DOC / "tickets/QA-CORPUS-001.md"
        with patch.object(check, "read", return_value="# QA-CORPUS-001 — Mandat synthétique\n"):
            self.assertEqual(check.feature_mandates(content, True), {ticket: "READY"})
        with patch.object(check, "read", return_value="# PAGES-001 — Mandat synthétique\n"):
            with self.assertRaisesRegex(ValueError, "title mismatch"):
                check.feature_mandates(content, True)

    def test_context_mismatch(self) -> None:
        for field, value, reason in [
            ("branch", "agent/other", "Wrong author"),
            ("central", PRIOR, "Coordinator base"),
            ("dirty", "?? new", "Dirty checkout"),
        ]:
            with self.subTest(field=field), patch.object(self, field, value):
                with self.assertRaisesRegex(ValueError, reason):
                    self.run_checks()

    def test_unfinished_parents(self) -> None:
        text = self.text.replace(
            "| Author | IN_PROGRESS | " + BRANCH, "| — | READY | —"
        )
        row = next(s for s in text.splitlines() if s.startswith("| [MIG-006]"))
        self.text = assign(
            text.replace(row, row.replace("| — | BACKLOG |", "| — | READY |")),
            "MIG-006",
            "Other",
            "agent/session-006",
        )
        with self.assertRaisesRegex(ValueError, "depends on unfinished"):
            self.run_checks()

    def test_bad_assignments(self) -> None:
        for source, change, reason in [
            ("Reviewer", "author", "Review identity"),
            (PRIOR, BASE, "Wrong prior SHA"),
            ("2099-01-01", "2001-01-01", "Outside reservation"),
            ("2000-01-01", "2098-01-01", "Outside reservation"),
            ("| aucun |", "| — |", "Incomplete log"),
            ("IN_PROGRESS", "REVIEW", "Wrong author"),
            (BRANCH, "main", "branch collision"),
            (BRANCH, "migration/python-to-native", "branch collision"),
            (BRANCH, "migration/MIG-004-wrong", "branch collision"),
            ("| MIG-003 | " + PRIOR, "| MIG-004 | " + PRIOR, "Missing reservation"),
        ]:
            with (
                self.subTest(change=change),
                patch.object(self, "text", self.text.replace(source, change)),
            ):
                with self.assertRaisesRegex(ValueError, reason):
                    self.run_checks()
