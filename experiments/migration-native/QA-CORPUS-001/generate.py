"""Write the public synthetic corpus into a fresh directory."""

from __future__ import annotations

import argparse
import hashlib
import runpy
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FONTS = ROOT / "apps/web/public/fonts"
WRITER = runpy.run_path(str(HERE.parent / "MIG-003" / "generate.py"))
serialize = WRITER["serialize"]
stream = WRITER["stream"]
image = WRITER["image"]
FILES = (
    "report-navigation.pdf",
    "slide-overlays.pdf",
    "slide-missing-outline.pdf",
    "scan-raster-only.pdf",
    "scan-invisible-text.pdf",
    "scan-hybrid.pdf",
)


class Document:
    def __init__(self) -> None:
        self.objects: list[str | bytes] = ["", ""]
        self.pages: list[int] = []

    def add(self, body: str | bytes = "") -> int:
        self.objects.append(body)
        return len(self.objects)

    def put(self, ref: int, body: str | bytes) -> None:
        self.objects[ref - 1] = body

    def page(self, box: str, resources: str, content: bytes, extra: str = "") -> int:
        page = self.add()
        self.pages.append(page)
        self.finish_page(page, box, resources, content, extra)
        return page

    def finish_page(
        self, page: int, box: str, resources: str, content: bytes, extra: str = ""
    ) -> None:
        content_ref = self.add(stream(content, compress=True))
        self.put(
            page,
            f"<< /Type /Page /Parent 2 0 R /MediaBox [{box}] /Resources {resources} "
            f"/Contents {content_ref} 0 R {extra} >>",
        )

    def finish(self, extra: str = "") -> bytes:
        self.put(1, f"<< /Type /Catalog /Pages 2 0 R {extra} >>")
        kids = " ".join(f"{page} 0 R" for page in self.pages)
        self.put(2, f"<< /Type /Pages /Count {len(self.pages)} /Kids [{kids}] >>")
        return serialize(self.objects)


def pdf_text(
    value: str, x: int, y: int, *, font: str = "Body", size: int = 14, mode: int = 0
) -> bytes:
    encoded = value.encode("cp1252").hex()
    return f"BT /{font} {size} Tf {mode} Tr 1 0 0 1 {x} {y} Tm <{encoded}> Tj ET\n".encode()


def base_font(doc: Document, font: str) -> int:
    return doc.add(
        f"<< /Type /Font /Subtype /Type1 /BaseFont /{font} /Encoding /WinAnsiEncoding >>"
    )


def cid_font(doc: Document) -> int:
    font_file = (FONTS / "NotoSans-Regular.ttf").read_bytes()
    if hashlib.sha256(font_file).hexdigest() != (
        "bfb7bb691513f12e734dc346c03a03f784912432d7e3fa8e56efcf906fe86b3d"
    ):
        raise ValueError(
            "Noto Sans changed. Review cmap, metrics and fixture provenance."
        )
    font = doc.add(stream(font_file, f"/Length1 {len(font_file)}", compress=True))
    descriptor = doc.add(
        f"<< /Type /FontDescriptor /FontName /NotoSans-Regular /Flags 4 "
        f"/FontBBox [-621 -508 2800 1067] /ItalicAngle 0 /Ascent 1069 /Descent -293 "
        f"/CapHeight 714 /StemV 80 /FontFile2 {font} 0 R >>"
    )
    # The five glyph IDs and advances are from the pinned font's cmap and hmtx.
    cid_to_gid = doc.add(stream(struct.pack(">6H", 0, 367, 3, 353, 381, 21)))
    unicode_map = doc.add(
        stream(
            b"""/CIDInit /ProcSet findresource begin 12 dict begin begincmap
/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def
/CMapName /SyntheticUnicode def /CMapType 2 def
1 begincodespacerange <0001> <0005> endcodespacerange
5 beginbfchar
<0001> <03A3>
<0002> <0020>
<0003> <0394>
<0004> <03B1>
<0005> <0032>
endbfchar
endcmap CMapName currentdict /CMap defineresource pop end end"""
        )
    )
    cid = doc.add(
        f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /NotoSans-Regular "
        f"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
        f"/FontDescriptor {descriptor} 0 R /CIDToGIDMap {cid_to_gid} 0 R "
        f"/W [1 [572 260 639 623 572]] >>"
    )
    return doc.add(
        f"<< /Type /Font /Subtype /Type0 /BaseFont /NotoSans-Regular /Encoding /Identity-H "
        f"/DescendantFonts [{cid} 0 R] /ToUnicode {unicode_map} 0 R >>"
    )


def link(doc: Document, page: int, name: str, rect: str, target: str) -> int:
    return doc.add(
        f"<< /Type /Annot /Subtype /Link /P {page} 0 R /NM ({name}) "
        f"/Rect [{rect}] /Border [0 0 0] {target} >>"
    )


def appearance(doc: Document, box: str, paint: bytes) -> int:
    return doc.add(
        stream(paint, f"/Type /XObject /Subtype /Form /BBox [{box}] /Resources << >>")
    )


def report() -> bytes:
    doc = Document()
    body = base_font(doc, "Helvetica")
    heading = base_font(doc, "Times-Bold")
    math = cid_font(doc)
    tile = doc.add(image(bytes.fromhex("276887 d99b42 84b7b6 c25443"), 2, 2))
    resources = (
        f"<< /Font << /Body {body} 0 R /Title {heading} 0 R /Math {math} 0 R >> "
        f"/XObject << /Tile {tile} 0 R >> >>"
    )
    doc.pages = [doc.add() for _ in range(8)]
    p1, p2, p3, p4, p5, p6, p7, p8 = doc.pages
    direct = link(doc, p1, "direct-kept", "42 316 154 339", f"/Dest [{p6} 0 R /Fit]")
    named = link(doc, p2, "named-target", "42 316 154 339", "/Dest (eta-target)")
    action = link(
        doc, p3, "named-kept", "42 316 154 339", "/A << /S /GoTo /D (zeta-summary) >>"
    )
    uri = link(
        doc,
        p8,
        "external-passive",
        "42 316 154 339",
        "/A << /S /URI /URI (https://example.invalid/navigation) >>",
    )
    note_ap = appearance(
        doc, "0 0 24 24", b"0.96 0.81 0.24 rg 0 0 24 24 re f 0.24 g 6 8 12 7 re S"
    )
    note = doc.add(
        f"<< /Type /Annot /Subtype /Text /P {p3} 0 R /NM (note-p3) /Rect [320 350 344 374] "
        f"/Contents (Synthetic note) /F 4 /AP << /N {note_ap} 0 R >> >>"
    )
    square_ap = appearance(doc, "0 0 52 24", b"0.14 0.54 0.4 RG 3 w 2 2 48 20 re S")
    square = doc.add(
        f"<< /Type /Annot /Subtype /Square /P {p7} 0 R /NM (shape-p7) "
        f"/Rect [270 250 322 274] /Contents (Synthetic marker) /F 4 "
        f"/AP << /N {square_ap} 0 R >> >>"
    )
    annotations = {
        p1: [direct],
        p2: [named],
        p3: [action, note],
        p7: [square],
        p8: [uri],
    }
    headings = (
        "Préface",
        "Repères",
        "Calcul",
        "Interlude",
        "Cible",
        "Synthèse",
        "Schéma",
        "Annexe",
    )
    for index, (page, heading_text) in enumerate(
        zip(doc.pages, headings, strict=True), 1
    ):
        content = (
            b"0.10 0.23 0.34 rg\n"
            + pdf_text(f"C01-P{index:02}", 42, 402, font="Title", size=22)
            + pdf_text(heading_text, 42, 365, font="Title", size=19)
            + pdf_text("Données fictives", 42, 325)
            + pdf_text("Mesure 42", 220, 325)
            + pdf_text("Échantillon stable", 42, 295)
            + pdf_text("Résultat voisin", 220, 295)
            + b"BT /Math 20 Tf 42 220 Td <00010002000300040005> Tj ET\n"
            + b"q 0.13 0.42 0.52 RG 1.5 w 42 195 m 350 195 l S Q\n"
            + b"q 48 0 0 48 42 112 cm /Tile Do Q\n"
        )
        extra = "/CropBox [24 30 380 436] /Rotate 90" if page == p4 else ""
        if page in annotations:
            refs = " ".join(f"{ref} 0 R" for ref in annotations[page])
            extra += f" /Annots [{refs}]"
        doc.finish_page(page, "0 0 420 480", resources, content, extra)

    first = doc.add(
        f"<< /Limits [(alpha-start) (eta-target)] /Names "
        f"[(alpha-start) [{p1} 0 R /Fit] (eta-target) [{p5} 0 R /XYZ 42 365 null]] >>"
    )
    last = doc.add(
        f"<< /Limits [(zeta-summary) (zeta-summary)] /Names "
        f"[(zeta-summary) << /D [{p6} 0 R /FitH 402] >>] >>"
    )
    branch = doc.add(
        f"<< /Limits [(zeta-summary) (zeta-summary)] /Kids [{last} 0 R] >>"
    )
    dests = doc.add(f"<< /Kids [{first} 0 R {branch} 0 R] >>")
    outline, begin, child, finish = (doc.add() for _ in range(4))
    doc.put(
        outline, f"<< /Type /Outlines /First {begin} 0 R /Last {finish} 0 R /Count 3 >>"
    )
    doc.put(
        begin,
        f"<< /Title (Overview) /Parent {outline} 0 R /Next {finish} 0 R "
        f"/First {child} 0 R /Last {child} 0 R /Count 1 /Dest (alpha-start) >>",
    )
    doc.put(
        child,
        f"<< /Title (Calculation) /Parent {begin} 0 R /Dest [{p3} 0 R /Fit] >>",
    )
    doc.put(
        finish,
        f"<< /Title (Appendix) /Parent {outline} 0 R /Prev {begin} 0 R "
        f"/A << /S /GoTo /D [{p8} 0 R /Fit] >> >>",
    )
    return doc.finish(
        f"/Names << /Dests {dests} 0 R >> /Outlines {outline} 0 R "
        "/PageLabels << /Nums [0 << /P (Intro-) /S /r >> "
        "2 << /P (Body-) /S /D /St 10 >> 6 << /P (Ann-) /S /A >>] >> "
        "/OpenAction << /S /GoTo /D (alpha-start) >>"
    )


def slide_background() -> Image.Image:
    raster = Image.new("RGB", (192, 108), "#102a44")
    draw = ImageDraw.Draw(raster)
    for y in range(108):
        draw.line((0, y, 191, y), fill=(16 + y // 6, 42 + y // 4, 68 + y // 3))
    draw.polygon(((92, 0), (192, 0), (192, 74)), fill="#294967")
    draw.polygon(((142, 0), (192, 0), (192, 45)), fill="#386185")
    return raster


def slides(*, invalid: bool = False) -> bytes:
    doc = Document()
    body = base_font(doc, "Helvetica")
    title = base_font(doc, "Helvetica-Bold")
    contrast = base_font(doc, "Times-Italic")
    background = slide_background()
    background_ref = doc.add(image(background.tobytes(), *background.size))
    badge = appearance(
        doc, "0 0 52 42", b"0.99 0.73 0.24 rg 0 0 52 42 re f 0.15 g 8 8 36 26 re S"
    )
    for index, caption in enumerate(
        ("Éclairage", "Trajectoire", "Échelle", "Synthèse"), 1
    ):
        size = (40 + 8 * index, 25 + 4 * index)
        detail = Image.new("RGB", size, "#347b96")
        draw = ImageDraw.Draw(detail)
        draw.ellipse(
            (6, 3, size[0] - 6, size[1] - 3), fill="#f3bf51", outline="#eae6d6"
        )
        detail_ref = doc.add(image(detail.tobytes(), *size))
        resources = (
            f"<< /Font << /Body {body} 0 R /Title {title} 0 R /Accent {contrast} 0 R >> "
            f"/XObject << /Background {background_ref} 0 R /Detail {detail_ref} 0 R "
            f"/Badge {badge} 0 R >> >>"
        )
        graphics = (
            b"q 640 0 0 360 0 0 cm /Background Do Q\n"
            b"q 152 0 0 92 428 94 cm /Detail Do Q\n"
            b"q 1 0 0 1 536 251 cm /Badge Do Q\n"
            b"0.12 0.28 0.36 rg 36 96 365 154 re f\n"
            b"0.97 0.69 0.20 RG 1.5 w 42 301 m 318 301 l S\n"
            b"q 0.92 0.77 0.31 rg 430 77 m 581 77 l 561 49 l h f Q\n"
            b"0.97 0.98 0.94 rg\n"
        )
        content = (
            graphics
            + pdf_text(f"C02-P{index:02}", 42, 314, font="Title", size=23)
            + pdf_text(caption, 48, 212, font="Title", size=27)
            + pdf_text("Données superposées", 48, 164, size=17)
            + pdf_text("Texte numérique voisin", 48, 139, font="Accent", size=16)
            + pdf_text("Référence 360", 48, 114, size=13)
        )
        doc.page("0 0 640 360", resources, content)

    outline, entry = doc.add(), doc.add()
    doc.put(
        outline, f"<< /Type /Outlines /First {entry} 0 R /Last {entry} 0 R /Count 1 >>"
    )
    doc.put(
        entry,
        f"<< /Title (Deck) /Parent {outline} 0 R /Dest [{doc.pages[0]} 0 R /Fit] >>",
    )
    return doc.finish(f"/Outlines {999 if invalid else outline} 0 R")


SCAN_LINES = (
    (
        "C03-P01",
        "Forêt claire et rivière.",
        "Station nord 2026.",
        "ALPHA-QA-7421",
        "Nearby sample remains.",
    ),
    (
        "C03-P02",
        "Équipe au dépôt sud.",
        "Les mesures donnent 315.",
        "Field record stays open.",
    ),
    (
        "C03-P03",
        "Étude de contraste.",
        "Série dégradée 708.",
        "A small tilt is intentional.",
    ),
)
SCAN_MARKS = ("#2673a2", "#a24a44", "#437650")
SCAN_BASELINES = (421, 355, 310, 240, 178)
SCAN_SIZE = (1500, 2000)
SCAN_SCALE = 300 / 72


def scan_rasters() -> list[Image.Image]:
    font = ImageFont.truetype(FONTS / "LiberationMono-Regular.ttf", 58)
    rasters = []
    for index, lines in enumerate(SCAN_LINES):
        raster = Image.new("RGB", SCAN_SIZE, "#faf8f1" if index != 2 else "#ddd8c9")
        draw = ImageDraw.Draw(raster)
        for x in range(180, 1250, 31):
            y = 1240 + (x * 211 % 480)
            draw.rectangle((x, y, x + 1, y + 1), fill="#c8c0ab")
        draw.rectangle((1050, 1750, 1350, 1840), fill=SCAN_MARKS[index])
        for baseline, line in zip(SCAN_BASELINES, lines):
            draw.text(
                (round(45 * SCAN_SCALE), round((480 - baseline) * SCAN_SCALE)),
                line,
                font=font,
                fill="#212b30" if index != 2 else "#77736e",
                anchor="ls",
            )
        if index == 2:
            raster = raster.rotate(
                -1.5, resample=Image.Resampling.BICUBIC, fillcolor="#ddd8c9"
            )
        rasters.append(raster)
    return rasters


def scans(rasters: list[Image.Image], profile: str) -> bytes:
    doc = Document()
    body = base_font(doc, "Courier")
    for index, (raster, lines) in enumerate(zip(rasters, SCAN_LINES, strict=True)):
        if profile == "hybrid" and index == 0:
            doc.page(
                "0 0 360 480",
                f"<< /Font << /Body {body} 0 R >> >>",
                pdf_text("C03-DIGITAL", 45, 421)
                + pdf_text("Page numérique témoin.", 45, 355),
            )
            continue
        scan = doc.add(image(raster.tobytes(), *raster.size))
        has_text = profile == "layer" or (profile == "hybrid" and index == 2)
        fonts = f"/Font << /Body {body} 0 R >>" if has_text else ""
        resources = f"<< {fonts} /XObject << /Scan {scan} 0 R >> >>"
        content = b"q 360 0 0 480 0 0 cm /Scan Do Q\n"
        if index == 2:
            content += b"q 0.75 0.20 0.12 RG 3 w 38 144 255 20 re S Q\n"
        if has_text:
            for baseline, line in zip(SCAN_BASELINES, lines):
                if index == 2:
                    # Same centre and angle as Pillow, in PDF's y-up coordinates.
                    content += (
                        "BT /Body 14 Tf 3 Tr 0.999657 -0.026177 0.026177 0.999657 "
                        f"{180 + (45 - 180) * 0.999657 + (baseline - 240) * 0.026177:.4f} "
                        f"{240 - (45 - 180) * 0.026177 + (baseline - 240) * 0.999657:.4f} Tm "
                        f"<{line.encode('cp1252').hex()}> Tj ET\n"
                    ).encode()
                else:
                    content += pdf_text(line, 45, baseline, mode=3)
        doc.page("0 0 360 480", resources, content, "/Rotate 90" if index == 1 else "")
    return doc.finish()


def generate(directory: Path) -> None:
    directory.mkdir()
    rasters = scan_rasters()
    contents = (
        report(),
        slides(),
        slides(invalid=True),
        scans(rasters, "raster"),
        scans(rasters, "layer"),
        scans(rasters, "hybrid"),
    )
    for name, content in zip(FILES, contents, strict=True):
        (directory / name).write_bytes(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="new directory for generated files"
    )
    generate(parser.parse_args().directory)
