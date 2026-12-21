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
