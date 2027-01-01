"""Verify synthetic PAGES-001-REWORK-001 exports using independent PDF readers."""

import argparse
import io
from pathlib import Path
import subprocess

from PIL import Image
from pypdf import PdfReader


HISTORICAL = (
    Path(__file__).resolve().parents[3]
    / "apps/desktop/src-tauri/crates/pdf-core/cardinal-text.pdf"
)


def annotations(page):
    return [ref.get_object() for ref in page.get("/Annots", [])]


def separate_markers(texts):
    return (
        [text.count("COPY-ONLY-4201") for text in texts] == [1, 0, 0]
        and [text.count("ORIGINAL-4201") for text in texts] == [0, 0, 1]
    )


def cardinal_text(pdf):
    return len(pdf.pages) == 4 and all(
        page.extract_text().count("QA ANGLE") == 1 and not annotations(page)
        for page in pdf.pages
    )


def cardinal_ink(path, page):
    raster = subprocess.check_output([
        "pdftoppm", "-q", "-r", "144", "-cropbox", "-f", str(page), "-l", str(page),
        "-singlefile", "-png", path,
    ])
    with Image.open(io.BytesIO(raster)) as image:
        mask = Image.new("L", image.size)
        mask.putdata([
            255 if red > 165 and green < 95 and 125 < blue < 230 else 0
            for red, green, blue in image.convert("RGB").getdata()
        ])
        return image.size, mask.getbbox()


def verify(directory):
    occurrences = directory / "pages-rework-occurrences.pdf"
    composed = directory / "pages-rework-composed.pdf"
    cardinal = directory / "cardinal-text.pdf"
    for path in (occurrences, composed, cardinal):
        subprocess.run(["qpdf", "--check", path], check=True, stdout=subprocess.DEVNULL)

    pages = PdfReader(occurrences, strict=True).pages
    assert len({page.indirect_reference for page in pages}) == 3
    assert [page.rotation for page in pages] == [90, 0, 0]
    texts = [page.extract_text() for page in pages]
    assert separate_markers(texts)
    assert not separate_markers([texts[0], texts[1], texts[2] + " COPY-ONLY-4201"])
    rendered_text = subprocess.check_output(["pdftotext", "-layout", occurrences, "-"])
    assert separate_markers(rendered_text.decode().split("\f")[:-1])
    assert [(a["/Subtype"], a.get("/Contents")) for a in annotations(pages[0])] == [
        ("/Text", "QA (1)"),
    ]
    assert not annotations(pages[2])
    links = [a for a in annotations(pages[1]) if a.get("/Subtype") == "/Link"]
    assert [link["/Dest"][0] for link in links] == [
        pages[2].indirect_reference, pages[1].indirect_reference,
    ]

    edited = PdfReader(composed, strict=True).pages[0]
    assert all(edited.extract_text().count(value) == 1 for value in ("EDIT 2", "QA (1)"))
    assert [annotation["/Subtype"] for annotation in annotations(edited)] == [
        "/Text", "/Popup", "/Link", "/Widget", "/Link", "/Text",
    ]
    assert annotations(edited)[-1]["/Contents"] == "QA (1)"

    assert cardinal_text(PdfReader(cardinal, strict=True))
    assert not cardinal_text(PdfReader(HISTORICAL, strict=True))
    for page in range(1, 5):
        reference = cardinal_ink(HISTORICAL, page)
        assert reference[1] is not None
        assert cardinal_ink(cardinal, page) == reference, f"page {page}: placement cardinal"
    print("PASS — occurrences, contenu de page, notes, liens, quatre rotations et deux témoins négatifs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="PDF_CORE_QA_DIR du candidat")
    verify(parser.parse_args().directory)
