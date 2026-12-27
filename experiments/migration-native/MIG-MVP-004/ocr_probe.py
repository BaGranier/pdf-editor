"""QA only, synthetic scans. No application entry point or private input."""

import hashlib
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
from pypdf import PdfReader

fixtures = Path("apps/web/e2e/fixtures")
out = Path(sys.argv[1])
out.mkdir()


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, timeout=30).stdout


def raster(path, page):
    return run("pdftoppm", "-f", str(page), "-singlefile", "-r", "180", "-png", path)


for name in [
    "conversion-scan-french",
    "conversion-mixed",
    "ocr-oriented-90",
    "ocr-oriented-multipage",
]:
    source = fixtures / (name + ".pdf")
    digest = hashlib.sha256(source.read_bytes()).digest()
    reader = PdfReader(source)
    result = source
    for i, page in enumerate(reader.pages, 1):
        if page.extract_text().strip():
            print(name, i, "skip-text")
            continue
        base = out / f"{name}-{i}"
        image = base.with_suffix(".png")
        image.write_bytes(raster(source, i))
        run(
            "tesseract",
            image,
            base,
            "-l",
            "fra+eng",
            "--dpi",
            "180",
            "-c",
            "textonly_pdf=1",
            "pdf",
            "tsv",
        )
        copy = out / f"{name}-copy-{i}.pdf"
        run(
            "qpdf",
            result,
            "--overlay",
            base.with_suffix(".pdf"),
            f"--to={i}",
            "--",
            copy,
        )
        run("qpdf", "--check", copy)
        assert image.read_bytes() == raster(copy, i)
        words = ET.fromstring(
            run("pdftotext", "-f", str(i), "-l", str(i), "-bbox", copy, "-")
        ).findall(".//{*}word")
        print(name, i, len(words), "words", [w.text for w in words[:4]])
        if name.startswith("ocr-oriented"):
            assert [w.text for w in words[:4]] == [
                "ORIENTATION",
                "WITNESS",
                "PAGE",
                str(i),
            ]
        if name == "conversion-mixed":
            assert [w.text for w in words] == ["SCANNED", "MIXED", "WITNESS"]
        if name == "conversion-scan-french":
            assert words[0].text == "Évaluation"
            row = next(
                line.split("\t")
                for line in base.with_suffix(".tsv").read_text().splitlines()
                if line.endswith("Évaluation")
            )
            assert abs(float(words[0].get("xMin")) - int(row[6]) * 72 / 180) < 2
            assert abs(float(words[0].get("yMin")) - int(row[7]) * 72 / 180) < 8
        result = copy
    assert hashlib.sha256(source.read_bytes()).digest() == digest
    for old, new in zip(reader.pages, PdfReader(result).pages, strict=True):
        if old.extract_text().strip():
            assert old.extract_text() == new.extract_text()

bad = subprocess.run(
    ["tesseract", image, "stdout", "-l", "missing_language"],
    capture_output=True,
    timeout=10,
)
assert bad.returncode != 0
try:
    subprocess.run(
        ["tesseract", image, "stdout"], timeout=0.001, capture_output=True, check=True
    )
except subprocess.TimeoutExpired:
    print("missing language refused, deadline enforced by QA")
else:
    raise AssertionError("timeout not observed")
