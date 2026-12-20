"""Independent QA for the debug desktop driver. Never invoked by the application."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[3]
CORPUS = ROOT / "experiments/migration-native/MIG-003"
OUTPUT = ROOT / "data/output/MIG-MVP-001"


def verify(path: Path) -> None:
    if (
        not path.is_relative_to(OUTPUT)
        or path.parent.parent != OUTPUT
        or not path.parent.name.startswith("desktop-")
        or path.name != "copy.pdf"
    ):
        raise ValueError("Expected a synthetic native-qa copy")
    cases = json.loads((CORPUS / "manifest.json").read_text())["cases"]
    case = next(item for item in cases if item["id"] == "geometry")
    source = ROOT / case["path"]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == case["sha256"]
    assert not path.samefile(source)
    subprocess.run(["qpdf", "--check", str(path)], check=True)
    before = PdfReader(source, strict=True)
    after = PdfReader(path, strict=True)
    assert len(before.pages) == 4 and len(after.pages) == 3
    assert before.metadata == after.metadata
    for page, index, delta in zip(after.pages, [1, 0, 3], [90, 0, 0], strict=True):
        original = before.pages[index]
        oracle = case["expected"]["pages"][index]
        assert page.indirect_reference.idnum == original.indirect_reference.idnum
        assert list(page.mediabox) == oracle["media"]
        assert list(page.cropbox) == oracle["crop"]
        assert page.user_unit == oracle["unit"]
        assert page.rotation == (oracle["rotation"] + delta) % 360
        assert page.extract_text() == original.extract_text()
        assert page.get_contents().get_data() == original.get_contents().get_data()
        assert b" re S" in page.get_contents().get_data()
        assert not page.images
    text = subprocess.check_output(["pdftotext", str(path), "-"])
    assert text.count(b"GEOMETRY 4 OCCURRENCES") == 3
    assert list(path.parent.iterdir()) == [path]
    print("PASS original, page identities, boxes, rotation, text and vector streams")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run QA with assertions enabled")
    verify(Path(sys.argv[1]).resolve(strict=True))
