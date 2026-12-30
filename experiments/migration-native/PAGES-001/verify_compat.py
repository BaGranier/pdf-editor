"""Verify retained objects and visible pages after the Core compatibility tests."""
from functools import lru_cache
import io
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops
from pypdf import PdfReader
from pypdf.generic import IndirectObject

from compat_fixtures import FIXTURES, cases


PLANS = {
    "compat-active-names": {"rotate": [(0, 90), (1, 0)]},
    "compat-active-direct-link": {"rotate": [(0, 90), (1, 0)]},
    "compat-direct-link": {"rotate": [(0, 90), (1, 0)], "move": [(1, 0), (0, 0)]},
    "compat-free-names-direct-link": {
        "rotate": [(0, 90), (1, 0)], "move": [(1, 0), (0, 0)],
    },
    "compat-thumbnail": {
        "rotate": [(0, 90), (1, 0)],
        "move": [(1, 0), (0, 0)],
        "delete": [(1, 0)],
        "duplicate": [(0, 0), (0, 0), (1, 0)],
        "blank": [(0, 0), (None, 0), (1, 0)],
    },
}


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
    if "/Names" not in reader.root_object:
        return None
    entry = reader.root_object["/Names"].raw_get("/JavaScript")
    if isinstance(entry, IndirectObject) and any(
        table.get(entry.idnum, False) for table in reader.xref_free_entry.values()
    ):
        return ("free", entry.idnum, entry.generation)
    tree = entry.get_object()
    name, js = tree["/Names"]
    return (name, js.get_object()["/S"], js.get_object()["/JS"])


def outline_entry(reader):
    if "/Outlines" not in reader.root_object:
        return None
    entry = reader.root_object.raw_get("/Outlines")
    assert isinstance(entry, IndirectObject)
    assert any(table.get(entry.idnum, False) for table in reader.xref_free_entry.values())
    assert not any(entry.idnum in table for table in reader.xref.values())
    assert entry.idnum not in reader.xref_objStm
    return (entry.idnum, entry.generation)


def verify_output(original, source_path, output_path, plan):
    output = strict(output_path)
    assert javascript(output) == javascript(original), "catalog name tree"
    assert outline_entry(output) == outline_entry(original), "free outline reference"
    assert len(output.pages) == len(plan)
    assert len({page.indirect_reference for page in output.pages}) == len(plan)
    thumb_refs = set()
    for pos, (source_index, rotation) in enumerate(plan):
        page = output.pages[pos]
        pixels = render(output_path, pos)
        if source_index is None:
            assert not page.extract_text().strip()
            assert not page.get_contents() and not page["/Resources"]
            assert "/Annots" not in page and "/Thumb" not in page
            assert page.mediabox == original.pages[0].mediabox
            assert page.cropbox == original.pages[0].cropbox
            assert page.rotation == 0
            assert pixels.getextrema() == ((255, 255),) * 3
            continue
        model = original.pages[source_index]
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
        source = strict(source_path)
        for operation, plan in PLANS.get(name, {}).items():
            verify_output(source, source_path, export_dir / f"{name}-{operation}.pdf", plan)
            print(f"{name} {operation}: OK")
    source_path = FIXTURES / "compat-direct-link.pdf"
    original = strict(source_path)
    exported = export_dir / "compat-direct-link-move.pdf"
    data = exported.read_bytes()
    assert data.count(b"qa@example.invalid") == 1
    changed = export_dir / "compat-negative-link.pdf"
    changed.write_bytes(data.replace(b"qa@example.invalid", b"qb@example.invalid"))
    try:
        verify_output(original, source_path, changed, PLANS["compat-direct-link"]["move"])
    except AssertionError as error:
        if str(error) != "inline annotation changed":
            raise
        print("compat-negative-link: changement détecté")
    else:
        raise AssertionError("changement du lien passé inaperçu")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
