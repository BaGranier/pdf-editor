"""Generate synthetic PDF witnesses in a new directory."""

from __future__ import annotations

import argparse
import importlib
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE14 = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
CATALOG = "<< /Type /Catalog /Pages 2 0 R"
PAGE = "<< /Type /Page /Parent 2 0 R"
RESOURCES = "/Resources << /Font << /F1 3 0 R >> >>"
MEDIA = "/MediaBox [0 0 240 180]"
GROUP = "/Group << /S /Transparency /CS /DeviceRGB /I true /K false >>"


def direct(value: str) -> bytes:
    return value.encode("ascii")


def stream(data: bytes, dictionary: str = "", *, compress: bool = False) -> bytes:
    if compress:
        data = zlib.compress(data, level=9)
        dictionary += " /Filter /FlateDecode"
    return (
        direct(f"<< {dictionary} /Length {len(data)} >>\nstream\n")
        + data
        + b"\nendstream"
    )


def text(value: str, x: int = 36, y: int = 135) -> bytes:
    escaped = value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return direct(f"BT /F1 14 Tf {x} {y} Td ({escaped}) Tj ET\n")


def serialize(objects: list[str | bytes], trailer: str = "") -> bytes:
    output = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(direct(f"{number} 0 obj\n"))
        output.extend(direct(body) if isinstance(body, str) else body)
        output.extend(b"\nendobj\n")
    xref = len(output)
    output.extend(direct(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"))
    for offset in offsets:
        output.extend(direct(f"{offset:010d} 00000 n \n"))
    output.extend(
        direct(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R {trailer} >>\n"
            f"startxref\n{xref}\n%%EOF\n"
        )
    )
    return bytes(output)


def image(samples: bytes, width: int, height: int) -> bytes:
    return stream(
        samples,
        f"/Type /XObject /Subtype /Image /ColorSpace /DeviceRGB "
        f"/BitsPerComponent 8 /Width {width} /Height {height}",
        compress=True,
    )


def gref(source: str, fault: str = "") -> bytes:
    """A1 and A2 share an image. B1 reuses A's field name and object numbers."""
    combined = source == "A"
    value = "ALPHA" if combined else "BRAVO"
    page_id = 5
    target = 4 if combined and fault != "destination" else page_id
    note_refs = "11 0 R 12 0 R " if fault != "annotation" else ""
    kids = "4 0 R 5 0 R" if combined else "5 0 R"
    label = "A2" if combined else "B1"
    res = (
        "/Resources << /Font << /F1 3 0 R >> /XObject << /Im 8 0 R >> "
        "/ExtGState << /Half << /CA 0.5 /ca 0.5 >> >> >>"
    )
    paint = (
        b"q 18 0 0 18 48 55 cm /Im Do Q\n"
        b"q /Half gs 0 0 1 rg 0.25 w 45 93 118 18 re B Q\n"
    )
    samples = bytes.fromhex("b02040 20b040 2040b0 b0b020" if combined else "101010" * 4)
    parent = 2 if fault == "parent" else 9
    note = (
        f"<< /Type /Annot /Subtype /Text /Rect [190 112 210 132] /P 5 0 R /F 2 "
        f"/NM (note-{label}) /T (QA) /Contents (HIDDEN NOTE {label}) /Popup 12 0 R >>"
    )
    popup = (
        "<< /Type /Annot /Subtype /Popup /Rect [142 82 206 110] /P 5 0 R "
        "/F 2 /Open false /Parent 11 0 R >>"
    )
    return serialize(
        [
            f"{CATALOG} /AcroForm 15 0 R >>",
            f"<< /Type /Pages /Count {2 if combined else 1} /Kids [{kids}] >>",
            BASE14,
            f"{PAGE} {MEDIA} {res} /Contents 6 0 R >>" if combined else "<< >>",
            f"{PAGE} {MEDIA} /CropBox [12 8 225 160] {res} {GROUP} /Contents 7 0 R "
            f"/Annots [{note_refs}13 0 R 10 0 R 16 0 R] >>",
            stream(text("GREF A1") + paint) if combined else "<< >>",
            stream(text(f"GREF {label}") + paint),
            image(samples, 2, 2),
            f"<< /FT /Tx /T (code) /V ({value}) /Ff 2 /Kids [10 0 R] >>",
            f"<< /Type /Annot /Subtype /Widget /Rect [45 20 154 42] /F 4 /P {page_id} 0 R "
            f"/Parent {parent} 0 R /AP << /N 14 0 R >> >>",
            note if note_refs else "<< >>",
            popup if note_refs else "<< >>",
            "<< /Type /Annot /Subtype /Link /Rect [48 115 147 130] "
            "/QuadPoints [48 130 147 130 48 115 147 115] /P 5 0 R /F 0 "
            f"/Border [0 0 0] /Dest [{target} 0 R /XYZ 40 135 null] >>",
            stream(
                b"0.9 g 0 0 109 22 re f 0 g\n" + text(value, 6, 5),
                f"/Type /XObject /Subtype /Form /BBox [0 0 109 22] {RESOURCES}",
            ),
            "<< /Fields [9 0 R] /NeedAppearances false /DA (/F1 14 Tf 0 g) "
            "/DR << /Font << /F1 3 0 R >> >> >>",
            "<< /Type /Annot /Subtype /Link /Rect [155 115 180 130] /P 5 0 R /F 0 "
            "/Border [0 0 0] /Dest [5 0 R /Fit] >>",
        ]
    )


def geometry() -> bytes:
    return serialize(
        [
            f"{CATALOG} >>",
            "<< /Type /Pages /Count 4 /Kids [4 0 R 5 0 R 6 0 R 7 0 R] "
            "/MediaBox [-40 -25 220 165] /CropBox [-12 -5 184 149] >>",
            BASE14,
            *[
                f"{PAGE} {RESOURCES} /Rotate {angle} /UserUnit 2 /Contents 8 0 R >>"
                for angle in (0, 90, 180, 270)
            ],
            stream(text("GEOMETRY 4 OCCURRENCES", 0, 100) + b"0.25 w 0 0 70 70 re S"),
        ]
    )


def article() -> bytes:
    glyphs = {
        "alef": "0 0 m 440 700 l 390 700 m 110 480 l 110 420 l 40 40 m 90 40 l 300 340 l",
        "cjk": "100 140 400 400 re 300 40 m 300 650 l",
        "ligature": "80 40 m 80 500 l 150 620 l 280 620 l 20 420 m 280 420 l "
        "320 40 m 320 420 l 320 550 m 320 590 l",
        "sum": "510 620 m 80 620 l 335 330 l 80 40 l 510 40 l",
        "bet": "65 630 m 355 630 l 480 530 l 480 80 l 35 80 m 560 80 l",
    }
    names = " ".join(f"/{name}" for name in glyphs)
    procedures = " ".join(
        f"/{name} {number} 0 R" for number, name in enumerate(glyphs, 8)
    )
    cmap = b""" /CIDInit /ProcSet findresource begin 12 dict begin begincmap
/CIDSystemInfo << /Registry (QA) /Ordering (QA) /Supplement 0 >> def
/CMapName /SyntheticUnicode def /CMapType 2 def
1 begincodespacerange <01> <05> endcodespacerange
5 beginbfchar <01> <05d0> <02> <4e2d> <03> <fb01> <04> <2211> <05> <05d1> endbfchar
endcmap CMapName currentdict /CMap defineresource pop end end"""
    content = (
        text("SYNTHETIC ARTICLE", 24, 230)
        + text("Column one: data", 24, 200)
        + text("Column two: result", 160, 200)
        + b"BT /Glyphs 22 Tf 78 130 Td <01> Tj  -16 0 Td <05> Tj ET\n"
        + text("CJK and ligature", 160, 145)
        + b"BT /Glyphs 26 Tf 160 110 Td <020304> Tj ET\n"
        + b"BT /Missing 11 Tf 22 70 Td (Fallback witness) Tj ET\n"
        + b"0.2 w 24 217 m 296 217 l S q /Alpha gs 0 0.7 0.2 rg 159 88 100 8 re f Q\n"
    )
    return serialize(
        [
            f"{CATALOG} >>",
            "<< /Type /Pages /Count 1 /Kids [4 0 R] >>",
            BASE14,
            f"{PAGE} /MediaBox [0 0 320 260] {GROUP} /Contents 5 0 R "
            "/Resources << /Font << /F1 3 0 R /Glyphs 6 0 R /Missing 13 0 R >> "
            "/ExtGState << /Alpha << /ca 0.35 >> >> >> >>",
            stream(content),
            "<< /Type /Font /Subtype /Type3 /Name /QASyntheticSubset /FontBBox [0 0 600 720] "
            f"/FontMatrix [0.001 0 0 0.001 0 0] /CharProcs << {procedures} >> "
            f"/Encoding << /Type /Encoding /Differences [1 {names}] >> "
            "/FirstChar 1 /LastChar 5 /Widths [600 600 600 600 600] "
            "/ToUnicode 7 0 R /Resources << >> >>",
            stream(cmap),
            *[
                stream(direct(f"600 0 0 0 600 720 d1 55 w {path} S"))
                for path in glyphs.values()
            ],
            "<< /Type /Font /Subtype /Type1 /BaseFont /AbsentSyntheticQAFont >>",
        ]
    )


def signed_shape() -> bytes:
    """A deliberately invalid test signature with a structurally correct ByteRange."""
    placeholder = "[0000000000 0000000000 0000000000 0000000000]"
    data = serialize(
        [
            f"{CATALOG} /AcroForm << /Fields [6 0 R] /SigFlags 3 >> >>",
            "<< /Type /Pages /Count 1 /Kids [4 0 R] >>",
            BASE14,
            f"{PAGE} {MEDIA} {RESOURCES} /Contents 5 0 R /Annots [6 0 R] >>",
            stream(text("TEST SIGNATURE PLACEHOLDER")),
            "<< /Type /Annot /Subtype /Widget /FT /Sig /T (TestOnly) /P 4 0 R "
            "/Rect [26 24 184 56] /V 7 0 R >>",
            f"<< /Type /Sig /Filter /Adobe.PPKLite /SubFilter /adbe.pkcs7.detached "
            f"/ByteRange {placeholder} /Contents <{'00' * 64}> >>",
        ]
    )
    gap_start = data.index(b"<" + b"00" * 64 + b">")
    gap_end = gap_start + 130
    byte_range = (
        "["
        + " ".join(f"{n:010d}" for n in (0, gap_start, gap_end, len(data) - gap_end))
        + "]"
    )
    return data.replace(direct(placeholder), direct(byte_range), 1)


def revised(
    data: bytes, object_number: int, body: str, size: int, extra: str = ""
) -> bytes:
    old_xref = int(data.rsplit(b"startxref\n", 1)[1].splitlines()[0])
    update = direct(f"{object_number} 0 obj\n{body}\nendobj\n")
    return (
        data
        + update
        + direct(
            f"xref\n{object_number} 1\n{len(data):010d} 00000 n \n"
            f"trailer\n<< /Size {size} /Root 1 0 R /Prev {old_xref} {extra} >>\n"
            f"startxref\n{len(data) + len(update)}\n%%EOF\n"
        )
    )


def exp_source(variant: str) -> bytes:
    content = (
        text("PUBLIC LEFT", 10, 160)
        + text("PUBLIC RIGHT", 130, 25)
        + text(f"EXP GLYPH {variant}", 64, 105)
        + direct(f"BT /F1 10 Tf 3 Tr 64 95 Td (EXP OCR {variant}) Tj ET\n")
        + direct(f"/Span << /ActualText (EXP ALT {variant}) >> BDC EMC\n")
        + b"/OC /Hidden BDC q 1 0 0 rg 90 62 25 12 re f Q EMC\n"
        + b"q 30 0 0 20 70 60 cm /Image Do Q q /Form Do Q\n"
        + b"q 8 0 0 8 104 65 cm BI /W 1 /H 1 /BPC 8 /CS /RGB /F /AHx ID ff00ff> EI Q\n"
    )
    pixel = bytes.fromhex("f01020" if variant == "A" else "10f020")
    data = serialize(
        [
            f"{CATALOG} /AcroForm << /Fields [12 0 R] "
            "/XFA [(datasets) 13 0 R] >> "
            "/OCProperties << /OCGs [9 0 R] /D << /OFF [9 0 R] /Order [9 0 R] >> >> "
            "/Names << /EmbeddedFiles << /Names [(qa.txt) 10 0 R] >> >> >>",
            "<< /Type /Pages /Count 1 /Kids [4 0 R] >>",
            BASE14,
            f"{PAGE} {MEDIA} /CropBox [4 4 236 176] /Rotate 90 /Contents 5 0 R "
            "/Resources << /Font << /F1 3 0 R >> /XObject << /Image 7 0 R /Form 8 0 R >> "
            "/Properties << /Hidden 9 0 R >> >> /Annots [6 0 R 12 0 R] >>",
            stream(content, compress=True),
            f"<< /Type /Annot /Subtype /Text /Rect [112 64 128 80] /P 4 0 R /F 2 "
            f"/Contents (EXP ANNOT {variant}) >>",
            image(pixel * 4, 2, 2),
            stream(
                text(f"EXP FORM {variant}", 66, 122),
                f"/Type /XObject /Subtype /Form /BBox [58 50 176 135] {RESOURCES}",
                compress=True,
            ),
            f"<< /Type /OCG /Name (EXP OCG {variant}) >>",
            "<< /Type /Filespec /F (qa.txt) /EF << /F 11 0 R >> >>",
            stream(
                direct(f"EXP ATTACH {variant}"), "/Type /EmbeddedFile", compress=True
            ),
            f"<< /Type /Annot /Subtype /Widget /FT /Tx /T (PrivateField) /Rect [70 50 159 65] "
            f"/P 4 0 R /F 2 /V (EXP FIELD {variant}) >>",
            stream(direct(f"<datasets>EXP XFA {variant}</datasets>"), compress=True),
            f"<< /Title (EXP OLD {variant}) >>",
        ],
        "/Info 14 0 R",
    )
    return revised(data, 14, f"<< /Title (EXP META {variant}) >>", 15, "/Info 14 0 R")


def exp_clean(leak: bool = False) -> bytes:
    """Positive closed image graph with two colored neighbors and a black middle band."""
    rows = bytes.fromhex("c02020 000000 000000 2020c0") * 2
    objects = [
        f"{CATALOG} >>",
        "<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 172 232] "
        "/Resources << /XObject << /Im 5 0 R >> >> /Contents 4 0 R >>",
        stream(b"q 172 0 0 232 0 0 cm /Im Do Q\n"),
        image(rows, 4, 2),
    ]
    if leak:
        objects.append(stream(b"EXP RESIDUAL LEAK", compress=True))
    return serialize(objects)


def ocr_layer(path: Path) -> None:
    import fitz

    witness = "SYNTHETIC SCAN TEXT"
    raster = importlib.import_module("scripts.generate-qa-pdfs").create_scan_image(
        witness
    )
    with fitz.open() as pdf:
        page = pdf.new_page(width=612, height=792)
        page.insert_image(page.rect, stream=raster)
        page.insert_text((55, 220), witness, fontsize=30, render_mode=3)
        pdf.save(path, garbage=4, deflate=True, no_new_id=True)


def restricted_pdf(path: Path, permissions: int | None = None) -> None:
    import fitz

    with fitz.open() as pdf:
        pdf.new_page(width=240, height=180).insert_text((36, 45), "RESTRICTED WITNESS")
        pdf.save(
            path,
            encryption=fitz.PDF_ENCRYPT_AES_256,
            user_pw="synthetic-read",
            owner_pw="synthetic-control",
            permissions=fitz.PDF_PERM_PRINT if permissions is None else permissions,
        )


def generate(output: Path, legacy: bool = False, heavy: bool = False) -> None:
    if not output.resolve().is_relative_to(ROOT / "data/output/MIG-003"):
        raise ValueError("use a new directory under data/output/MIG-003")
    output.mkdir(parents=True, exist_ok=False)
    fixtures = {
        "gref-a.pdf": gref("A"),
        "gref-b.pdf": gref("B"),
        "gref-missing-note.pdf": gref("A", "annotation"),
        "gref-wrong-parent.pdf": gref("A", "parent"),
        "gref-wrong-target.pdf": gref("A", "destination"),
        "gref-truncated.pdf": gref("A").split(b"\nxref\n", 1)[0],
        "geometry.pdf": geometry(),
        "article.pdf": article(),
        "signature-placeholder.pdf": signed_shape(),
        "exp-a.pdf": exp_source("A"),
        "exp-b.pdf": exp_source("B"),
        "exp-clean.pdf": exp_clean(),
        "exp-residual.pdf": exp_clean(leak=True),
    }
    for name, data in fixtures.items():
        (output / name).write_bytes(data)
    ocr_layer(output / "ocr-layer.pdf")
    restricted_pdf(output / "restricted.pdf")
    if legacy:
        importlib.import_module("scripts.generate-qa-pdfs").generate(heavy, output)
        importlib.import_module("scripts.generate-protection-ocr-fixtures").generate(
            output
        )
        # Its fixed relative output path is anchored to the script's location.
        mirror = output / "isolated-redaction"
        mirrored_output = mirror / "apps/web/e2e/fixtures"
        mirrored_output.mkdir(parents=True)
        copied_script = mirror / "scripts/generate-redaction-fixture.py"
        copied_script.parent.mkdir()
        shutil.copyfile(ROOT / "scripts/generate-redaction-fixture.py", copied_script)
        subprocess.run([sys.executable, "-B", str(copied_script)], check=True)
        (mirrored_output / "redaction-stamps.pdf").rename(
            output / "redaction-stamps.pdf"
        )
    if heavy:
        if not legacy:
            importlib.import_module("scripts.generate-qa-pdfs").write_large_pdf(output)
        build_heavy(output)


def build_heavy(output: Path) -> None:
    # Compact, highly compressible 16 MiB embedded stream. This never enters Git.
    (output / "expansion-16m.pdf").write_bytes(
        serialize(
            [
                f"{CATALOG} /Names << /EmbeddedFiles << /Names [(qa.bin) 6 0 R] >> >> >>",
                "<< /Type /Pages /Count 1 /Kids [4 0 R] >>",
                BASE14,
                f"{PAGE} {MEDIA} {RESOURCES} /Contents 5 0 R >>",
                stream(text("BOUNDED EXPANSION WITNESS")),
                "<< /Type /Filespec /F (qa.bin) /EF << /F 7 0 R >> >>",
                stream(
                    b"QA00" * (4 * 1024 * 1024), "/Type /EmbeddedFile", compress=True
                ),
            ]
        )
    )
    for edge in (4095, 4096, 4097):
        (output / f"image-edge-{edge}.pdf").write_bytes(
            serialize(
                [
                    f"{CATALOG} >>",
                    "<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
                    f"{PAGE} {MEDIA} /Resources << /XObject << /Im 5 0 R >> >> /Contents 4 0 R >>",
                    stream(b"q 100 0 0 100 15 15 cm /Im Do Q"),
                    image(bytes.fromhex("806040") * edge * 4096, edge, 4096),
                ]
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--legacy", action="store_true")
    parser.add_argument("--heavy", action="store_true")
    args = parser.parse_args()
    generate(args.output, args.legacy, args.heavy)
