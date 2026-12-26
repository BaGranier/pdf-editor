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
        assert (
            old["/Resources"]["/XObject"]["/Im"].get_data()
            == new["/Resources"]["/XObject"]["/Im"].get_data()
        )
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
    assert (
        after.root_object["/AcroForm"]["/Fields"][0].idnum
        == widget.raw_get("/Parent").idnum
    )
    assert widget["/AP"]["/N"].get_data() == old[3].get_object()["/AP"]["/N"].get_data()
    if source == WORKSPACE:
        assert items[5]["/A"]["/URI"] == "https://example.invalid/qa"


def check_edits(path: Path, desktop: bool = False) -> None:
    source = GREF if desktop else WORKSPACE
    before = PdfReader(source, strict=True)
    after = read(path)
    first, second = after.pages
    original = before.pages[1]
    assert first.rotation == 90 and second.rotation == 0
    assert first.extract_text().strip() == "EDIT 2"
    assert (
        first.get_contents().get_data()
        == original.get_contents().get_data().replace(b"(GREF A2)", b"(EDIT 2)")
    )
    assert second.get_contents().get_data() == before.pages[0].get_contents().get_data()
    assert (
        first["/Resources"]["/XObject"]["/Im"].get_data()
        == original["/Resources"]["/XObject"]["/Im"].get_data()
    )
    items = [ref.get_object() for ref in first["/Annots"]]
    assert items[0]["/Contents"] == "HIDDEN NOTE A2"
    assert items[2]["/Dest"][0].idnum == second.indirect_reference.idnum
    assert items[4]["/Dest"][0].idnum == first.indirect_reference.idnum
    assert items[3]["/Parent"]["/V"] == "BRAVO"
    assert b"(BRAVO)" in items[3]["/AP"]["/N"].get_data()
    added = items[len(original["/Annots"]) :]
    if desktop:
        assert items[3]["/Parent"]["/Ff"] == 3 and "/Ff" not in items[3]
        assert items[3].raw_get("/Parent").idnum == original["/Annots"][3].get_object().raw_get("/Parent").idnum
        assert len(added) == 4
        assert list(first.cropbox) == [12, 8, 225, 160]
        assert first.indirect_reference.idnum == original.indirect_reference.idnum
        assert len(second.get("/Annots", [])) == len(before.pages[0].get("/Annots", []))
        note, = (a for a in added if a["/Subtype"] == "/Text")
        square, = (a for a in added if a["/Subtype"] == "/Square")
        highlight, = (a for a in added if a["/Subtype"] == "/Highlight")
        text, = (a for a in added if a["/Subtype"] == "/FreeText")
        assert text["/Contents"] == "QA TEXT" and text["/Subj"] == "text"
        assert text["/Rect"] == [12, 8, 84, 160]
        ap = text["/AP"]["/N"]
        assert ap["/BBox"] == [0, 0, 72, 152]
        assert ap["/Resources"]["/Font"]["/F0"]["/BaseFont"] == "/Courier"
        assert b"0 1 -1 0 72.0000 0 cm" in ap.get_data()
        assert b"/F0 12.0000 Tf 1 60.0000 Td (QA TEXT) Tj ET" in ap.get_data()
        assert note["/Contents"] == "QA COMMENT"
        assert note["/Rect"] == [86.25, 73, 104.25, 91]
        assert square["/Rect"] == [26.25, 8, 186.25, 128]
        assert highlight["/Rect"] == [58.5, 73, 178.5, 95]
        for obj in added:
            assert obj.raw_get("/P").idnum == first.indirect_reference.idnum
            assert obj["/AP"]["/N"].get_data()
        assert highlight["/QuadPoints"] == [58.5, 95, 178.5, 95, 58.5, 73, 178.5, 73]
        print("PASS edited WebView copy", hashlib.sha256(path.read_bytes()).hexdigest())
        return
    assert added[0]["/Subtype"] == "/Text" and added[0]["/Contents"] == "QA (1)"
    assert added[-1]["/Subtype"] == "/Highlight"
    assert added[0]["/Rect"] == [160, 60, 216, 78]
    assert added[1]["/QuadPoints"] == [36, 148, 92, 148, 36, 130, 92, 130]
    marks = [ref.get_object() for ref in second["/Annots"]]
    types = [
        "Underline",
        "StrikeOut",
        "Ink",
        "Ink",
        "Square",
        "Circle",
        "FreeText",
        "Stamp",
        "Line",
    ]
    for i, (a, kind) in enumerate(zip(marks, types, strict=True)):
        x, y = 10 + (i % 3) * 72, 12 + (i // 3) * 30
        assert a["/Rect"] == [x, y, x + 56, y + 18] and a["/Subtype"] == "/" + kind
        assert a.raw_get("/P").idnum == second.indirect_reference.idnum
        assert abs(float(a["/CA"]) - 0.65) < 0.0001
        assert [round(float(c) * 255) for c in a["/C"]] == [20, 80, 170]
        assert a["/F"] & 4
        ap = a["/AP"]["/N"]
        assert ap["/BBox"] == [0, 0, 56, 18] and b"/GS gs" in ap.get_data()
        if kind == "Ink":
            assert len(a["/InkList"][0]) == 6 and a["/InkList"][0][:2] == [x + 1, y + 1]
        if kind in ("FreeText", "Stamp"):
            assert a["/Contents"] == "QA (1)" and b"Tj ET" in ap.get_data()
    assert marks[3]["/Subj"] == "signature" and marks[7]["/Subj"] == "watermark"


def check_lock(before: PdfReader, after: PdfReader, *, radio=False) -> None:
    """Compare terminal dictionaries and widget appearances to a filled witness."""
    def fields(reader):
        return {r.idnum: r.get_object() for r in reader.root_object["/AcroForm"]["/Fields"]}

    def appearances(widget):
        normal = widget["/AP"]["/N"]
        if hasattr(normal, "get_data"):
            return normal.get_data()
        return {key: normal[key].get_data() for key in normal}

    original, locked = fields(before), fields(after)
    assert original and original.keys() == locked.keys()
    for number, old in original.items():
        new = locked[number]
        assert new["/Ff"] == (old.get("/Ff", 0) | 1)
        for key in ("/T", "/FT", "/V", "/I", "/Opt"):
            assert new.get(key) == old.get(key)
        assert [r.idnum for r in new.get("/Kids", [])] == [r.idnum for r in old.get("/Kids", [])]
        for ref in new.get("/Kids", []):
            child = ref.get_object()
            assert child.raw_get("/Parent").idnum == number
            assert "/Ff" not in child and child["/Parent"]["/Ff"] & 1
        print("ReadOnly", new["/T"], old.get("/Ff", 0), "->", new["/Ff"])
    for src, dst in zip(before.pages, after.pages, strict=True):
        assert src.indirect_reference.idnum == dst.indirect_reference.idnum
        for a, b in zip(src["/Annots"], dst["/Annots"], strict=True):
            left, right = a.get_object(), b.get_object()
            assert a.idnum == b.idnum and right["/Subtype"] == "/Widget"
            assert left["/Rect"] == right["/Rect"]
            assert left.get("/AS") == right.get("/AS")
            assert appearances(left) == appearances(right)
    if radio:
        parent, = locked.values()
        assert parent["/T"] == "plan" and parent["/Ff"] == 32769
        assert parent["/V"] == "/B"
        assert [r.get_object()["/AS"] for r in parent["/Kids"]] == ["/Off", "/B"]


def check_desktop_radio(path: Path) -> None:
    # Fill the expected values in memory only, retaining the original
    # streams and identities. The actual copy is produced by the WebView.
    from pypdf.generic import NameObject

    source = PdfReader(HERE / "fixtures/radio.pdf", strict=True)
    field = source.root_object["/AcroForm"]["/Fields"][0].get_object()
    assert field["/Ff"] == 32768 and field["/V"] == "/A"
    field[NameObject("/V")] = NameObject("/B")
    for kid, state in zip(field["/Kids"], ["/Off", "/B"], strict=True):
        kid.get_object()[NameObject("/AS")] = NameObject(state)
    check_lock(source, read(path), radio=True)
    print("PASS radio WebView", hashlib.sha256(path.read_bytes()).hexdigest())


def check_fields(root: Path) -> None:
    after = read(root / FORM.name)
    fields = {a.get_object()["/T"]: a.get_object() for a in after.pages[0]["/Annots"]}
    assert fields["person.name"]["/V"] == "Ada"
    assert b"(Ada)" in fields["person.name"]["/AP"]["/N"].get_data()
    check = fields["options.newsletter"]
    assert check["/V"] == check["/AS"] == "/Off" and "/Yes" in check["/AP"]["/N"]
    for name, value, index in [
        ("person.country", "Suisse", 2),
        ("person.interests", "OCR", 1),
    ]:
        assert fields[name]["/V"] == value and fields[name]["/I"] == [index]
        assert value.encode() in fields[name]["/AP"]["/N"].get_data()
    for ref in PdfReader(FORM, strict=True).pages[0]["/Annots"]:
        old = ref.get_object()
        if old["/T"] in ("person.notes", "document.reference"):
            new = fields[old["/T"]]
            assert old["/V"] == new["/V"] and old["/Ff"] == new["/Ff"]
            assert old["/AP"]["/N"].get_data() == new["/AP"]["/N"].get_data()
    radio = read(root / "radio.pdf")
    parent = radio.root_object["/AcroForm"]["/Fields"][0].get_object()
    assert parent["/V"] == "/B"
    assert [a.get_object()["/AS"] for a in parent["/Kids"]] == ["/Off", "/B"]
    for a in parent["/Kids"]:
        widget = a.get_object()
        assert widget["/AS"] in widget["/AP"]["/N"]
    check_lock(after, read(root / "locked-pdf-acroform.pdf"))
    check_lock(radio, read(root / "locked-radio.pdf"), radio=True)
    print("PASS values, appearances, radio parent and untouched fields")


def verify(root: Path) -> None:
    for source in (GREF, WORKSPACE):
        check_relations(source, root / source.name)
    copies = read(root / "copies.pdf").pages
    assert len({p.indirect_reference.idnum for p in copies}) == 3
    assert copies[0].extract_text() == copies[2].extract_text() != ""
    assert copies[1].get_contents() is None
    assert [p.rotation for p in copies] == [180, 90, 270]
    check_edits(root / "edits.pdf")
    check_fields(root)
    print("PASS relations, widgets, destinations, copies")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", type=Path)
    parser.add_argument("--desktop", type=Path)
    args = parser.parse_args()
    for path, digest in (
        (
            HERE / "fixtures/radio.pdf",
            "f765d85682233b7b8344183fc9d56332d0194ea57b2f0168b6bc34b4569659c1",
        ),
        (WORKSPACE, "d70e581094c69662c0719633b58fa718ee9ff84302804bff037cdc769f704267"),
        (GREF, "b274eee0aaa2867a4246849ea1d9f39b87725f8de9c859bfe10e7df1dc8dbfed"),
        (FORM, "068acafc0f70b2a86f104ba38b1f2932f88e8f1bd95282aded9549bbc79a4de7"),
    ):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    print("PASS SHA-256 des quatre sources")
    if args.desktop:
        check_edits(args.desktop, True)
        check_desktop_radio(args.desktop.parents[1] / "radio/copy.pdf")
    if args.root:
        verify(args.root)
