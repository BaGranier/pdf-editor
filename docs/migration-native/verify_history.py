"""Read-only verification of the two historical Git chains, with no ref updates."""

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START = "6f7ad881c9c6084d225e5a1d19b5435e306035b5"
PLAN = "be3a13f56ba0c72282a040cc21c2118e9974bf20"
APPROVAL = "a39a9681310ce610f82c8f454572e81ee39ce4fd"
BRIDGE = "994e3e046d324c6232243ea4edad1eff7f83ca71"
PAIRS = [
    (
        "600c91fee163885e79ced4986b509671c38c3f6c",
        "9f8b8208981f3d3a8414cc23deadab14becd4361",
    ),
    (
        "1e82437bf56ccba9b037b1604083cdb08fff11a0",
        "adc489e6ba642c48fbbda937f5d8f8dc24d1553c",
    ),
    (
        "6a05f6a684ba987a87e49608054b306455cb506e",
        "8e3390cc1c724764ebd1295bde4e0d7a8118ee63",
    ),
    (
        "fab4e6c1f3ef6a4c433e6492dccb81e818aa6808",
        "f223cd0ae1a0224693f33880b1fe7a2372443bdf",
    ),
    (
        "4626770b675abf2ba8f81222161b82730659f570",
        "70e9907672fc9f27104454e0963aa47b3da43ce1",
    ),
    (
        "be3a13f56ba0c72282a040cc21c2118e9974bf20",
        "e0eb7959bc6f642dabc9e348af25b3b10d9cafef",
    ),
    (
        "42a3e05787c40356d4400af9830ebd98b01b6826",
        "b4e918de24e16ace3af88132112cdbd0d00562ca",
    ),
    (
        "e4ee75b22329671bafd4fd6f6a2d1d56a285b38c",
        "d5dbdffdb9b9ea2da10e62a7b2a66c1e96398fa1",
    ),
]


def git(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.check_output(
        ["git", "--no-replace-objects", "--no-optional-locks", *args],
        cwd=ROOT,
        input=data,
    )


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def rev(name: str) -> str:
    return git("rev-parse", "--verify", name).decode().strip()


def diff(before: str, after: str) -> bytes:
    return git(
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--binary",
        "--full-index",
        before,
        after,
        "--",
    )


def verify() -> None:
    git("merge-base", "--is-ancestor", PLAN, "HEAD")
    git("merge-base", "--is-ancestor", BRIDGE, "HEAD")
    require(rev(BRIDGE + "^2") == PLAN, "Unexpected second parent")
    require(
        rev(BRIDGE + "^1^{tree}") == rev(BRIDGE + "^{tree}"), "Bridge changed content"
    )
    registry = git("show", "HEAD:docs/migration-native/TICKET_REGISTRY.md")
    require(
        b"PLAN_DECISION 2026-12-15 " + PLAN.encode() + b" " in registry, "Plan decision"
    )
    original_parent = local_parent = START
    for original, local in PAIRS:
        if original_parent == PLAN:
            require(rev(APPROVAL + "^") == local_parent, "Wrong approval parent")
            original_parent = local_parent = APPROVAL
        git("merge-base", "--is-ancestor", local, BRIDGE + "^1")
        raw = git("cat-file", "commit", local)
        tree, parent, author, committer, message = raw.split(b"\n", 4)
        require(parent == b"parent " + local_parent.encode(), "Wrong local parent")
        require(
            author.startswith(b"author ") and committer.startswith(b"committer "), local
        )
        require(
            author.removeprefix(b"author ").rsplit(b" ", 2)[0]
            == committer.removeprefix(b"committer ").rsplit(b" ", 2)[0],
            "Identity changed",
        )
        candidate = b"\n".join(
            [
                tree,
                b"parent " + original_parent.encode(),
                author,
                b"committer " + author.removeprefix(b"author "),
                message,
            ]
        )
        digest = git("hash-object", "-t", "commit", "--stdin", data=candidate)
        require(
            digest.strip().decode() == original, "Original SHA mismatch: " + original
        )
        require(
            git("cat-file", "commit", original) == candidate, "Original commit mismatch"
        )
        for suffix in ("^^{tree}", "^{tree}"):
            require(rev(original + suffix) == rev(local + suffix), "Tree mismatch")
        delta = diff(original_parent, original)
        require(delta == diff(local_parent, local), "Diff mismatch")
        print(
            original, local, rev(local + "^{tree}"), hashlib.sha256(delta).hexdigest()
        )
        original_parent, local_parent = original, local


if __name__ == "__main__":
    try:
        verify()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
