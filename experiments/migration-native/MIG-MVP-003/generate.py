"""Extend the synthetic GREF witness. Never accept arbitrary input PDFs."""

from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
qa = runpy.run_path(str(HERE.parent / "MIG-003/generate.py"))
objects = re.findall(rb"\d+ 0 obj\n(.*?)\nendobj", qa["gref"]("A"), re.S)
assert len(objects) == 16
objects[1] = b"<< /Type /Pages /Count 3 /Kids [4 0 R 5 0 R 18 0 R] >>"
objects[4] = objects[4].replace(b"16 0 R]", b"16 0 R 17 0 R]")
objects += [
    b"<< /Type /Annot /Subtype /Link /P 5 0 R /Rect [20 50 42 70] "
    b"/A << /S /URI /URI (https://example.invalid/qa) >> >>",
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 180] /Resources << >> >>",
]
(HERE / "fixtures" / "workspace.pdf").write_bytes(qa["serialize"](objects))

# The two buttons share a single parent, two normal appearances and one page.
objects = [
    b"<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [4 0 R] >> >>",
    b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << >> /Annots [5 0 R 6 0 R] >>",
    b"<< /FT /Btn /Ff 32768 /T (plan) /V /A /Kids [5 0 R 6 0 R] >>",
]
for x, name, state in ((20, "A", "A"), (60, "B", "Off")):
    objects.append(
        f"<< /Type /Annot /Subtype /Widget /Parent 4 0 R /P 3 0 R /F 4 "
        f"/Rect [{x} 60 {x+20} 80] /AS /{state} /AP << /N << /Off 7 0 R /{name} 8 0 R >> >> >>"
    )
for paint in (b"1 1 18 18 re S", b"1 1 18 18 re S 5 5 10 10 re f"):
    objects.append(
        qa["stream"](
            paint, "/Type /XObject /Subtype /Form /BBox [0 0 20 20] /Resources << >>"
        )
    )
(HERE / "fixtures" / "radio.pdf").write_bytes(qa["serialize"](objects))
