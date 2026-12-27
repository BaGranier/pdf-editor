"""Read the actual native-qa outputs with independent file readers."""

from io import BytesIO
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from docx import Document
from lxml import html
from PIL import Image, ImageChops
from pypdf import PdfReader


def check(directory: Path) -> None:
    lines = [
        "Conversion locale PDF",
        "Document numérique français : été, élève, Noël.",
        "English digital document - second page.",
    ]
    text = (directory / "converted-txt.txt").read_text(encoding="utf-8")
    assert (
        text
        == f"--- Page 1 ---\n\n{lines[0]}\n{lines[1]}\n\n--- Page 2 ---\n\n{lines[2]}\n"
    )
    tree = html.fromstring(
        (directory / "converted-html.html").read_text(encoding="utf-8")
    )
    assert tree.xpath("//section/pre/text()") == ["\n".join(lines[:2]), lines[2]]
    assert not tree.xpath("//script|//*[@src]|//*[@href]")
    for name in ("docx", "visual"):
        path = directory / f"converted-{name}.docx"
        with ZipFile(path) as parts:
            assert parts.testzip() is None
            for part in parts.namelist():
                if part.endswith(".rels"):
                    assert b"External" not in parts.read(part)
        document = Document(path)
        if name == "docx":
            assert [p.text for p in document.paragraphs if p.text] == lines
            assert len(document.element.xpath('//w:br[@w:type="page"]')) == 1
            assert len(document.inline_shapes) == 0
        else:
            assert len(document.sections) == len(document.inline_shapes) == 2
            assert not document.element.xpath("//w:t")
            for section in document.sections:
                assert section.page_width.pt == 612 and section.page_height.pt == 792
    with (
        ZipFile(directory / "converted-png.zip") as pages,
        ZipFile(directory / "converted-visual.docx") as visual,
    ):
        assert pages.testzip() is None
        assert pages.namelist() == ["page-0001.png", "page-0002.png"]
        images = []
        for n, filename in enumerate(pages.namelist(), 1):
            data = pages.read(filename)
            assert data == visual.read(f"word/media/page{n}.png")
            image = Image.open(BytesIO(data))
            assert image.format == "PNG"
            assert image.width == 1275 and image.height in (1650, 1651)
            assert image.convert("L").getextrema()[0] < 60
            images.append(image.convert("RGB"))
        assert ImageChops.difference(*images).getbbox()
        jpeg = Image.open(directory / "converted-jpeg.jpg")
        assert jpeg.format == "JPEG" and jpeg.size == images[1].size

        # The single JPEG requested page 2. Compare downsampled ink positions.
        def difference(reference: Image.Image) -> int:
            diff = ImageChops.difference(jpeg.convert("RGB"), reference)
            return sum(diff.convert("L").resize((100, 100)).getdata())

        assert difference(images[1]) < difference(images[0]) / 3
    path = directory / "merged.pdf"
    subprocess.run(["qpdf", "--check", path], check=True, timeout=30)
    pdf = PdfReader(path, strict=True)
    assert [page.rotation for page in pdf.pages] == [0, 90, 0, 0]
    content = [p.extract_text().strip() for p in pdf.pages]
    assert lines[0] in content[0] and lines[2] in content[2]
    assert content[1] == "B" and content[3] == "A", content


if __name__ == "__main__":
    check(Path(sys.argv[1]))
