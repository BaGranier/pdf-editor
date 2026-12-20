"""Independent QA with QPDF and pypdf. Only use these synthetic witnesses."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import subprocess

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parent / "MIG-003" / "fixtures"
WITNESSES = {
    "pages": (HERE / "fixtures/pages.pdf", "243240a23a80b21f3bb8d420a471256e4b94054a32ad0826caf5728013058cfd"),
    "complex": (HERE / "fixtures/complex.pdf", "5d04ab27ad8b1cd986746523ef3b00d30d405c3ffa7241f9c2458e1696a5be3a"),
    "geometry": (CORPUS / "geometry.pdf", "f57796e67987cb4d84554f93a9ffb5460aa3ee5d723d92b3c5de5764e1472a81"),
    "annotation": (CORPUS / "gref-a.pdf", "b274eee0aaa2867a4246849ea1d9f39b87725f8de9c859bfe10e7df1dc8dbfed"),
}


def image_resources(page):
    resources = page["/Resources"] if "/Resources" in page else {}
    objects = resources.get("/XObject")
    if objects is None:
        return {}
    images = {}
    for name, reference in objects.get_object().items():
        image = reference.get_object()
        assert image["/Subtype"] == "/Image"
        attributes = [image[key] for key in ("/Width", "/Height", "/BitsPerComponent", "/ColorSpace")]
        images[name] = (attributes, image.get_data())
    return images


def verify(source_key: str, copy: Path) -> None:
    source, _ = WITNESSES[source_key]
    assert not copy.samefile(source), "Source et copie identiques"
    subprocess.run(["qpdf", "--check", str(copy)], check=True)
    before = PdfReader(source, strict=True)
    after = PdfReader(copy, strict=True)
    assert len(before.pages) == 4 and len(after.pages) == 3
    assert dict(before.metadata or {}) == dict(after.metadata or {})
    plan = [(1, 90), (0, 0), (3, 0)] if source_key == "geometry" else [(3, 0), (0, 0), (1, 90)]
    for target, (index, delta) in zip(after.pages, plan, strict=True):
        original = before.pages[index]
        assert target.indirect_reference.idnum == original.indirect_reference.idnum
        assert target.rotation == (original.rotation + delta) % 360
        assert target.user_unit == original.user_unit
        for box in ("mediabox", "cropbox", "trimbox", "bleedbox", "artbox"):
            assert list(getattr(target, box)) == list(getattr(original, box))
        assert target.extract_text() == original.extract_text()
        assert target.get_contents().get_data() == original.get_contents().get_data()
        assert b" re S" in target.get_contents().get_data()
        assert image_resources(target) == image_resources(original)
    print(f"PASS {source_key}: {hashlib.sha256(copy.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run QA with assertions enabled")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", choices=("pages", "complex", "geometry"), default="pages")
    cli.add_argument("copy", type=Path, nargs="?")
    args = cli.parse_args()
    for path, digest in WITNESSES.values():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path.name
    print("PASS SHA-256 des quatre sources synthétiques")
    if args.copy:
        verify(args.source, args.copy.resolve(strict=True))
