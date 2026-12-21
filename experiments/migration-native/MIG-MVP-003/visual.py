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
    print("PASS Poppler appearance and extraction checks")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    verify(parser.parse_args().root)
