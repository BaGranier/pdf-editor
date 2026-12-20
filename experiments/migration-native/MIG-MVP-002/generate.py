"""Regenerate the two synthetic page-organization witnesses with QPDF 11.3.0."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

FIXTURES = Path(__file__).with_name("fixtures")


def make_pdf(nested: bool) -> bytes:
    resources = "/Resources << /Font << /F1 3 0 R >> /XObject << /Im 4 0 R >> >>"
    boxes = "/MediaBox [0 0 300 200] /CropBox [12 8 288 192]"
    kids = "13 0 R 14 0 R" if nested else "5 0 R 7 0 R 9 0 R 11 0 R"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count 4 /Kids [{kids}] {'' if nested else boxes + ' ' + resources} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceRGB "
        b"/BitsPerComponent 8 /Length 12 >>\nstream\n\xff\x00\x00\x00\xff\x00"
        b"\x00\x00\xff\xff\xff\xff\nendstream",
    ]
    for index, letter in enumerate("ABCD"):
        parent = 2 if not nested else 13 + index // 2
        objects.append(
            f"<< /Type /Page /Parent {parent} 0 R /Contents {6+2*index} 0 R >>".encode()
        )
        stream = (
            f"BT /F1 64 Tf 95 85 Td ({letter}) Tj ET\n"
            f"2 w 24 24 {70+index*21} 40 re S\nq 30 0 0 30 230 130 cm /Im Do Q\n"
        ).encode()
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"endstream")
    if nested:
        for first in (5, 9):
            objects.append(
                f"<< /Type /Pages /Parent 2 0 R /Count 2 /Kids [{first} 0 R {first+2} 0 R]"
                f" {boxes} {resources} >>".encode()
            )
    objects.append(b"<< /Title (MIG-MVP-002 synthetic) /Author (PDF Studio Local QA) >>")
    pdf = bytearray(b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for index, value in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{index} 0 obj\n".encode() + value + b"\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode()
    pdf += (
        f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R /Info {len(objects)} 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode()
    return pdf


if __name__ == "__main__":
    (FIXTURES / "pages.pdf").write_bytes(make_pdf(False))
    with TemporaryDirectory(dir=FIXTURES.parent) as temp:
        raw = Path(temp) / "nested.pdf"
        raw.write_bytes(make_pdf(True))
        subprocess.run(["qpdf", "--deterministic-id", "--object-streams=generate",
                        str(raw), str(FIXTURES / "complex.pdf")], check=True)
