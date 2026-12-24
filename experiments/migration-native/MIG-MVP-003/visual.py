"""QA on synthetic witnesses only, using Poppler at two pixels per PDF point."""

import argparse
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageChops
from pypdf import PdfWriter


def render(path: Path | bytes, number: int) -> Image.Image:
    ppm = subprocess.check_output(
        [
            "pdftoppm",
            "-r",
            "144",
            "-singlefile",
            "-cropbox",
            "-f",
            str(number),
            "-" if isinstance(path, bytes) else str(path),
        ],
        input=path if isinstance(path, bytes) else None,
    )
    return Image.open(BytesIO(ppm)).convert("RGB")


def changed(a: Image.Image, b: Image.Image) -> int:
    assert a.size == b.size
    delta = ImageChops.difference(a, b)
    r, g, b = delta.split()
    return (
        a.width * a.height
        - ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()[0]
    )


def verify(root: Path) -> None:
    original = Path(__file__).parent / "fixtures/workspace.pdf"
    ordered = root / "workspace.pdf"
    edited = root / "edits.pdf"
    # Rotate the source page before rasterisation so both sides use the
    # same hinting and pixel grid. The reference never passes through MuPDF.
    writer = PdfWriter(clone_from=original)
    writer.pages[1].rotate(90)
    reference = BytesIO()
    writer.write(reference)
    rotated = render(reference.getvalue(), 2)
    assert changed(rotated, render(ordered, 1)) == 0
    before = render(ordered, 2)
    assert changed(render(original, 1), before) == 0
    after = render(edited, 2)
    assert before.size == after.size == (480, 360)
    total = changed(before, after)
    counts = []
    outside = ImageChops.difference(before, after)
    for i in range(9):
        x, y = 10 + (i % 3) * 72, 12 + (i // 3) * 30
        box = (2 * x, 2 * (180 - y - 18), 2 * (x + 56), 2 * (180 - y))
        outside.paste((0, 0, 0), box)
        counts.append(changed(before.crop(box), after.crop(box)))
    print("Nine appearances, changed pixels:", counts, "outside:", total - sum(counts))
    assert min(counts) > 0
    # Poppler antialiases the right ends of the two horizontal strokes.
    # Limit any spill to that single device column at < 8% per channel.
    for x in (132, 276):
        edge = (x, 300, x + 1, 336)
        assert all(high <= 20 for _, high in outside.crop(edge).getextrema())
        outside.paste((0, 0, 0), edge)
    assert outside.getbbox() is None
    text = subprocess.check_output(["pdftotext", "-layout", str(edited), "-"]).decode()
    assert "EDIT 2" in text and "BRAVO" in text and "GREF A2" not in text
    for name in ("radio.pdf", "pdf-acroform.pdf"):
        assert changed(render(root / name, 1), render(root / ("locked-" + name), 1)) == 0
    print("PASS Poppler appearance, locked fields and extraction checks")


def check_desktop(path: Path) -> None:
    # Render the copy with and without just the added FreeText, keeping
    # every other mark and the original content. 90° maps (x,y) to (y-8,x-12).
    writer = PdfWriter(clone_from=path)
    refs = writer.pages[0]["/Annots"]
    text, = (ref for ref in refs if ref.get_object()["/Subtype"] == "/FreeText")
    refs.remove(text)
    reference = BytesIO()
    writer.write(reference)
    delta = ImageChops.difference(render(path, 1), render(reference.getvalue(), 1))
    x0, y0, x1, y1 = delta.getbbox()
    # Ink must fit the 12 pt line, from a 1 pt inset over 7 Courier advances.
    assert 2 * (154 - 15 - 8) <= x0 < x1 <= 2 * (154 - 8)
    assert 2 <= y0 < y1 <= 2 * (1 + 7 * 12 * 0.6)
    assert y1 - y0 > 6 * 12 * 0.6 * 2
    print("PASS Poppler desktop FreeText ink", delta.getbbox())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--desktop", type=Path)
    args = parser.parse_args()
    verify(args.root)
    if args.desktop:
        check_desktop(args.desktop)
