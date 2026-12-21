"""QA only. Check synthetic Core witnesses with readers independent of MuPDF."""
import argparse
import hashlib
from pathlib import Path
import subprocess

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
GREF = HERE.parent / "MIG-003/fixtures/gref-a.pdf"
WORKSPACE = HERE / "fixtures/workspace.pdf"
FORM = HERE.parents[2] / "apps/web/e2e/fixtures/pdf-acroform.pdf"


def read(path: Path) -> PdfReader:
    subprocess.run(["qpdf", "--check", str(path)], check=True)
    return PdfReader(path, strict=True)


def check_relations(source: Path, copy: Path) -> None:
    assert not source.samefile(copy)
    before = PdfReader(source, strict=True)
    after = read(copy)
    assert len(after.pages) == 2
    assert [p.rotation for p in after.pages] == [90, 0]
    for old, new in zip(reversed(before.pages[:2]), after.pages, strict=True):
        assert old.indirect_reference.idnum == new.indirect_reference.idnum
        assert old.get_contents().get_data() == new.get_contents().get_data()
        assert old.extract_text() == new.extract_text()
        assert list(old.cropbox) == list(new.cropbox)
        assert list(old.mediabox) == list(new.mediabox)
        assert old["/Resources"]["/XObject"]["/Im"].get_data() == new["/Resources"]["/XObject"]["/Im"].get_data()
    page = after.pages[0]
    assert page["/Group"]["/S"] == "/Transparency"
    old = before.pages[1]["/Annots"]
    items = [ref.get_object() for ref in page["/Annots"]]
    for original, obj in zip(old, items, strict=True):
        assert original.idnum == obj.indirect_reference.idnum
        assert original.get_object()["/Rect"] == obj["/Rect"]
        assert obj.raw_get("/P").idnum == page.indirect_reference.idnum
    note, popup, link, widget, own = items[:5]
    assert note["/Contents"] == "HIDDEN NOTE A2" and note["/F"] == 2
    assert popup.raw_get("/Parent").idnum == note.indirect_reference.idnum
    assert note.raw_get("/Popup").idnum == popup.indirect_reference.idnum
    assert link["/Dest"][0].idnum == after.pages[1].indirect_reference.idnum
    assert link["/Dest"][1:4] == ["/XYZ", 40, 135]
    assert own["/Dest"][0].idnum == page.indirect_reference.idnum
    assert widget["/Parent"]["/V"] == "ALPHA"
    assert after.root_object["/AcroForm"]["/Fields"][0].idnum == widget.raw_get("/Parent").idnum
    assert widget["/AP"]["/N"].get_data() == old[3].get_object()["/AP"]["/N"].get_data()
    if source == WORKSPACE:
        assert items[5]["/A"]["/URI"] == "https://example.invalid/qa"


def verify(root: Path) -> None:
    for source in (GREF, WORKSPACE):
        check_relations(source, root / source.name)
    copies = read(root / "copies.pdf").pages
    assert len({p.indirect_reference.idnum for p in copies}) == 3
    assert copies[0].extract_text() == copies[2].extract_text() != ""
    assert copies[1].get_contents() is None
    assert [p.rotation for p in copies] == [180, 90, 270]
    print("PASS relations, widgets, destinations, copies")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", type=Path)
    args = parser.parse_args()
    for path, digest in (
        (WORKSPACE, "d70e581094c69662c0719633b58fa718ee9ff84302804bff037cdc769f704267"),
        (GREF, "b274eee0aaa2867a4246849ea1d9f39b87725f8de9c859bfe10e7df1dc8dbfed"),
        (FORM, "068acafc0f70b2a86f104ba38b1f2932f88e8f1bd95282aded9549bbc79a4de7"),
    ):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    print("PASS SHA-256 des trois sources")
    if args.root:
        verify(args.root)
