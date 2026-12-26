"""Independent Poppler and pypdf checks on synthetic REWORK-003 witnesses."""

import argparse
import json
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops
from pypdf import PdfReader


def render(path: Path, page: int, dpi: float) -> Image.Image:
    ppm = subprocess.check_output(
        ["pdftoppm", "-r", str(dpi), "-singlefile", "-cropbox", "-f", str(page), str(path)]
    )
    return Image.open(BytesIO(ppm)).convert("RGB")


def verify_cardinals(path: Path) -> None:
    subprocess.run(["qpdf", "--check", str(path)], check=True)
    pdf = PdfReader(path)
    assert len(pdf.pages) == 4
    cases = (
        ([50, 30, 70, 110], b"0 1 -1 0 20.0000 0 cm", "top"),
        ([20, 60, 100, 80], None, "right"),
        ([50, 30, 70, 110], b"0 -1 1 0 0 80.0000 cm", "bottom"),
        ([20, 60, 100, 80], b"-1 0 0 -1 80.0000 20.0000 cm", "left"),
    )
    for index, (page, (rect, matrix, edge)) in enumerate(zip(pdf.pages, cases), 1):
        assert page.rotation == 90
        assert list(page.cropbox) == [-12, -5, 184, 149]
        assert page["/UserUnit"] == 2
        text, = (
            ref.get_object() for ref in page["/Annots"]
            if ref.get_object()["/Subtype"] == "/FreeText"
        )
        assert text["/Contents"] == "QA ANGLE"
        assert list(text["/Rect"]) == rect
        ap = text["/AP"]["/N"]
        assert list(ap["/BBox"]) == [0, 0, rect[2] - rect[0], rect[3] - rect[1]]
        paint = ap.get_data()
        assert b"/F0 12.0000 Tf 1 8.0000 Td (QA ANGLE) Tj ET" in paint
        assert (matrix in paint) if matrix else (b" cm" not in paint)

        image = render(path, index, 144)
        mask = Image.new("L", image.size)
        mask.putdata([
            255 if r > 165 and g < 95 and 125 < b < 230 else 0
            for r, g, b in image.getdata()
        ])
        bbox = mask.getbbox()
        assert bbox is not None, index
        # Rotate 90° maps (x,y) to (y+5,x+12) with the offset CropBox.
        # Derive pixels per point independently from Poppler's whole-page extent.
        sx, sy = image.width / 154, image.height / 196
        x0, y0, x1, y1 = [value / scale for value, scale in zip(bbox, (sx, sy, sx, sy))]
        left, top, right, bottom = rect[1] + 5, rect[0] + 12, rect[3] + 5, rect[2] + 12
        # One pixel of raster quantization and glyph-specific ink insets.
        assert left - 1 / sx <= x0 < x1 <= right + 1 / sx
        assert top - 1 / sy <= y0 < y1 <= bottom + 1 / sy
        if edge in ("top", "bottom"):
            assert x1 - x0 > 48 and y1 - y0 < 14
            assert (y0 < top + 5) if edge == "top" else (y1 > bottom - 5)
        else:
            assert y1 - y0 > 48 and x1 - x0 < 14
            assert (x1 > right - 5) if edge == "right" else (x0 < left + 5)
        image.save(path.with_name(f"cardinal-{index}.png"))
        print(f"PASS Poppler p{index}: {edge}, ink pixels {bbox}, raster {image.size}")


def ink_metrics(image: Image.Image) -> dict[str, float]:
    gray = image.convert("L")
    area = gray.width * gray.height
    darkness = sum((255 - value) * count for value, count in enumerate(gray.histogram()))
    gradient = 0
    for axis in (0, 1):
        w, h = gray.width - (axis == 0), gray.height - (axis == 1)
        shifted = gray.crop((axis == 0, axis == 1, gray.width, gray.height))
        diff = ImageChops.difference(gray.crop((0, 0, w, h)), shifted)
        gradient += sum(value * count for value, count in enumerate(diff.histogram()))
    return {"darkness": round(darkness / area, 5), "edge_per_ink": round(gradient / max(1, darkness), 5)}


def line_contrast(image: Image.Image, scale: float) -> float | None:
    x0, y0, x1, y1 = [round(v * scale) for v in (45, 356, 230, 365)]
    if x1 > image.width or y1 > image.height:
        return None
    gray = image.crop((x0, y0, x1, y1)).convert("L")
    return round(max(
        255 - sum(gray.crop((0, row, gray.width, row + 1)).getdata()) / gray.width
        for row in range(gray.height)
    ), 2)


def verify_display(directory: Path) -> None:
    report = json.loads((directory / "measurements.json").read_text())
    source = Path("apps/web/e2e/fixtures/pdf-render-sharpness.pdf")
    metrics = {}
    for shot in report["shots"]:
        if not shot["name"].startswith("vector"):
            continue
        with Image.open(directory / shot["path"]) as actual:
            scale = shot["dpr"] * shot["zoom"] / 100
            clip = shot["clip"]
            expected = (clip["width"] * shot["dpr"], clip["height"] * shot["dpr"])
            assert all(abs(n - e) <= 2 for n, e in zip(actual.size, expected)), shot
            origin = [round((clip[key] - shot["origin"][i]) * shot["dpr"]) for i, key in enumerate(("x", "y"))]
            reference = render(source, 1, 72 * scale)
            # Same physical grid and PDF rectangle. Select small glyphs at left,
            # far from the page edge or scrollbar, with zero image resampling.
            roi = tuple(round(v * scale) for v in (30, 58, 242, 170))
            if roi[2] > actual.width or roi[3] > actual.height:
                continue
            reference = reference.crop((origin[0], origin[1], origin[0] + actual.width, origin[1] + actual.height))
            reference.save(directory / ("poppler-" + shot["path"]))
            metrics[shot["path"]] = {
                "editor": {**ink_metrics(actual.crop(roi)), "line_contrast": line_contrast(actual, scale)},
                "poppler": {**ink_metrics(reference.crop(roi)), "line_contrast": line_contrast(reference, scale)},
            }
    (directory / "contrast.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"Comparaisons Poppler sans rééchantillonnage: {len(metrics)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cardinals", type=Path)
    group.add_argument("--display", type=Path)
    args = parser.parse_args()
    if args.cardinals:
        verify_cardinals(args.cardinals)
    else:
        verify_display(args.display)
