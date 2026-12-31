"""Verify retained objects and visible pages after the Core compatibility tests."""
from functools import lru_cache
import io
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image, ImageChops
from pypdf import PdfReader
from pypdf.generic import IndirectObject

from compat_fixtures import FIXTURES, cases


OPERATIONS = {
    # Each retained page identifies the source index, delta and copy flag.
    "rotate": [(0, 90, False), (1, 0, False)],
    "move": [(1, 0, False), (0, 0, False)],
    "delete": [(1, 0, False)],
    "delete-other": [(0, 0, False)],
    "copy-without-original": [(0, 0, True), (1, 0, False)],
    "duplicate": [(0, 0, True), (0, 0, False), (1, 0, False)],
    "blank": [(0, 0, False), (None, 0, False), (1, 0, False)],
}
NORMALIZED = {
    "compat-free-names-direct-link",
    "compat-free-names-with-dests",
    "compat-free-script-revision",
}
ACTIVE = {"compat-active-names", "compat-active-direct-link", "compat-live-script-revision"}
UNREADABLE = {"compat-unreadable-script": 9, "compat-unreadable-outlines": 10}
XREF_OCCUPIED = {**UNREADABLE, "compat-live-null-script": 9, "compat-live-script-revision": 9}


def strict(path):
    subprocess.run(["qpdf", "--check", path], capture_output=True, check=True)
    return PdfReader(path, strict=True)


@lru_cache(maxsize=8)
def render(path, index):
    pixels = subprocess.run(
        ["pdftoppm", "-cropbox", "-r", "144", "-f", str(index + 1), "-l", str(index + 1),
         "-singlefile", path],
        capture_output=True,
        check=True,
    ).stdout
    return Image.open(io.BytesIO(pixels)).convert("RGB")


def rotation_reference(source_path, output_path, source_index, rotation):
    reference = output_path.with_name(f"{output_path.stem}-rotation-reference.pdf")
    subprocess.run(
        ["qpdf", f"--rotate=+{rotation}:{source_index + 1}", source_path, reference],
        capture_output=True,
        check=True,
    )
    return reference


def javascript(reader):
    names = reader.root_object.get("/Names", {})
    if isinstance(names, IndirectObject):
        names = names.get_object()
    if "/JavaScript" not in names:
        return None
    tree = names["/JavaScript"]
    name, js = tree["/Names"]
    return (name, js.get_object()["/S"], js.get_object()["/JS"])


def verify_navigation(original, output, plan, normalized):
    if normalized:
        names = output.root_object["/Names"]
        assert "/JavaScript" not in names, "free JavaScript reference remains"
        assert "/Outlines" not in output.root_object, "free outline reference remains"
    else:
        assert javascript(output) == javascript(original), "JavaScript tree changed"
    if "/PageLabels" not in original.root_object:
        return
    original_positions = {
        source: pos for pos, (source, _, copy) in enumerate(plan)
        if source is not None and not copy
    }
    assert output.root_object["/Lang"] == original.root_object["/Lang"]
    assert output.page_labels == [
        "Vierge 1" if source is None else original.page_labels[source]
        for source, _, _ in plan
    ]
    assert {
        name: (output.get_destination_page_number(dest), dest.typ)
        for name, dest in output.named_destinations.items()
    } == {
        name: (original_positions[original.get_destination_page_number(dest)], dest.typ)
        for name, dest in original.named_destinations.items()
        if original.get_destination_page_number(dest) in original_positions
    }, "named destinations changed"
    if 0 in original_positions:
        target, fit = output.root_object["/OpenAction"]
        assert target == output.pages[original_positions[0]].indirect_reference
        assert fit == "/Fit"
    else:
        assert "/OpenAction" not in output.root_object


def verify_output(original, source_path, output_path, plan, *, normalized=False):
    output = strict(output_path)
    verify_navigation(original, output, plan, normalized)
    assert len(output.pages) == len(plan)
    assert len({page.indirect_reference for page in output.pages}) == len(plan)
    thumb_refs = set()
    original_ids = {page.indirect_reference.idnum for page in original.pages}
    for pos, (source_index, rotation, copy) in enumerate(plan):
        page = output.pages[pos]
        pixels = render(output_path, pos)
        if source_index is None:
            assert page.indirect_reference.idnum not in original_ids
            assert not page.extract_text().strip()
            assert not page.get_contents() and not page["/Resources"]
            assert "/Annots" not in page and "/Thumb" not in page
            assert page.mediabox == original.pages[0].mediabox
            assert page.cropbox == original.pages[0].cropbox
            assert page.rotation == 0
            assert pixels.getextrema() == ((255, 255),) * 3
            continue
        model = original.pages[source_index]
        if copy:
            assert page.indirect_reference.idnum not in original_ids
        else:
            assert page.indirect_reference.idnum == model.indirect_reference.idnum
        assert page.extract_text() == model.extract_text()
        assert page.mediabox == model.mediabox and page.cropbox == model.cropbox
        assert page.rotation == (model.rotation + rotation) % 360
        assert page.get("/Annots") == model.get("/Annots"), "inline annotation changed"
        assert not any(isinstance(a, IndirectObject) for a in page.get("/Annots", []))
        assert ("/Thumb" in page) == ("/Thumb" in model)
        if "/Thumb" in page:
            thumb_id = page.raw_get("/Thumb")
            assert isinstance(thumb_id, IndirectObject)
            thumb_refs.add(thumb_id)
            thumb = page["/Thumb"]
            assert thumb == model["/Thumb"], "thumbnail stream dictionary"
            assert thumb.get_data() == model["/Thumb"].get_data(), "thumbnail pixels"
        reference_path = (
            rotation_reference(source_path, output_path, source_index, rotation)
            if rotation else source_path
        )
        reference = render(reference_path, source_index)
        assert reference.size == pixels.size
        assert ImageChops.difference(reference, pixels).getbbox() is None, "page pixels"
    assert len(thumb_refs) <= 1, "duplicate did not reuse the original thumbnail stream"


def main(export_dir):
    for name, expected_bytes in cases().items():
        source_path = FIXTURES / f"{name}.pdf"
        assert source_path.read_bytes() == expected_bytes
        if name in XREF_OCCUPIED or name in NORMALIZED:
            xref = subprocess.run(
                ["qpdf", "--show-xref", source_path], capture_output=True, check=True,
            ).stdout
            occupied = XREF_OCCUPIED.get(name)
            for number in (9, 10):
                entry = re.search(rb"^%d/\d+: " % number, xref, re.MULTILINE)
                assert bool(entry) == (number == occupied), "unexpected effective xref"
        if name in UNREADABLE:
            check = subprocess.run(["qpdf", "--check", source_path], capture_output=True)
            assert check.returncode == 3 and b"WARNING" in check.stderr
            print(f"{name}: xref occupée, avertissement QPDF attendu")
            continue
        source = strict(source_path)
        if name in NORMALIZED or name == "compat-direct-link":
            operations = OPERATIONS
        elif name == "compat-thumbnail":
            operations = dict(OPERATIONS)
            # The earlier thumbnail test puts the original before the duplicate.
            operations["duplicate"] = [(0, 0, False), (0, 0, True), (1, 0, False)]
            del operations["delete-other"], operations["copy-without-original"]
        elif name in ACTIVE:
            operations = {"rotate": OPERATIONS["rotate"]}
        else:
            operations = {}
        for operation, plan in operations.items():
            verify_output(
                source, source_path, export_dir / f"{name}-{operation}.pdf", plan,
                normalized=name in NORMALIZED,
            )
            print(f"{name} {operation}: OK")
    source_path = FIXTURES / "compat-direct-link.pdf"
    original = strict(source_path)
    exported = export_dir / "compat-direct-link-duplicate.pdf"
    data = exported.read_bytes()
    assert data.count(b"qa@example.invalid") == 2
    changed = export_dir / "compat-negative-link.pdf"
    changed.write_bytes(data.replace(b"qa@example.invalid", b"qb@example.invalid", 1))
    try:
        verify_output(original, source_path, changed, OPERATIONS["duplicate"])
    except AssertionError as error:
        if str(error) != "inline annotation changed":
            raise
        print("compat-negative-link: changement détecté")
    else:
        raise AssertionError("changement du lien passé inaperçu")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
