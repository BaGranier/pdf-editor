"""Reproducibility, independently authored expectations and negative controls."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from pypdf import PdfReader
from pypdf.errors import PdfReadError

import generate
import oracle as check

HERE = check.HERE
ROOT = check.ROOT
CORPUS = check.manifest()
CASES = {case["name"]: case for case in CORPUS["cases"]}
SCENARIOS = json.loads((HERE / "scenarios.json").read_text())


def validate_manifest(data: dict, root: Path) -> None:
    assert data["version"] == 1
    assert len({c["id"] for c in data["cases"]}) == len(data["cases"])
    assert len({c["name"] for c in data["cases"]}) == len(data["cases"])
    for spec in data["recipes"].values():
        assert (root / spec["file"]).is_file(), "missing generator"
        assert all((root / p).is_file() for p in spec["source_inputs"])
        assert "seed" in spec and set(spec["tools"]) <= data["tools"].keys()
    for path, digest in data["provenance"]["source_sha256"].items():
        assert check.sha((root / path).read_bytes()) == digest
    previous = {
        file: digest
        for line in (root / "docs/migration-native/fixtures.sha256")
        .read_text()
        .splitlines()
        for digest, file in [line.split()]
    }
    legacy = {}
    local = set()
    for case in data["cases"]:
        assert case["expected"] and case["recipe"] in data["recipes"]
        assert case["profile"] in {
            "conversion",
            "ocr",
            "image",
            "navigation",
            "rights",
            "gref",
            "refusal",
            "geometry",
            "text",
            "graphics",
            "redaction",
            "gref-mutation",
            "signature",
            "redaction-source",
            "redaction-closed",
            "redaction-mutation",
        }
        assert case["reproduction"] in {
            "byte-exact",
            "semantic-file-id",
            "semantic-encryption",
        }
        path = case["path"]
        if path is None:
            assert (
                case["sha256"] is None and case["reproduction"] == "semantic-encryption"
            )
            continue
        p = Path(path)
        assert not p.is_absolute() and ".." not in p.parts and p.name == case["name"]
        assert re.fullmatch(r"[a-f0-9]{64}", case["sha256"])
        if p.parent == Path("apps/web/e2e/fixtures"):
            legacy[path] = case["sha256"]
        else:
            assert p.parent == (HERE / "fixtures").relative_to(ROOT)
            local.add(p.name)
    assert legacy == previous
    assert local == {
        path.name for path in (HERE / "fixtures").iterdir() if path.is_file()
    }


@pytest.fixture(scope="session")
def generated(tmp_path_factory: pytest.TempPathFactory) -> list[Path]:
    stage = tmp_path_factory.mktemp("two-generations")
    roots = [stage / name for name in ("once", "twice")]
    for root in roots:
        generate.generate(root, legacy=True)
    return roots


def test_manifest() -> None:
    validate_manifest(CORPUS, ROOT)


def test_missing_generator_blocks_reproducibility() -> None:
    original = Path.is_file

    def missing(self: Path) -> bool:
        return (
            False
            if self == ROOT / "scripts/generate-redaction-fixture.py"
            else original(self)
        )

    with (
        patch.object(Path, "is_file", missing),
        pytest.raises(AssertionError, match="missing generator"),
    ):
        validate_manifest(CORPUS, ROOT)


def test_invalid_manifest_is_rejected() -> None:
    case = {**CORPUS["cases"][0], "sha256": "bad"}
    bad = {**CORPUS, "cases": [case, *CORPUS["cases"][1:]]}
    with pytest.raises(AssertionError):
        validate_manifest(bad, ROOT)


def page_plan(name: str) -> list[dict]:
    if name == "long-30":
        pages = [(320 + i, 520 + (i % 3) * 20, "") for i in range(30)]
    elif name == "pages-250":
        pages = [(340 + i % 25, 480 + i % 11, "") for i in range(250)]
    else:
        assert name == "slides-20"
        pages = [
            (
                600 if i % 2 == 0 else 800,
                800 if i % 2 == 0 else 600,
                f"Synthetic slide {i+1}",
            )
            for i in range(20)
        ]
    return [
        {"media": [0, 0, w, h], "text": [text] if text else [], "images": 0}
        for w, h, text in pages
    ]


def rights(path: Path, expected: dict) -> dict:
    restriction = expected["credentials"] == "restricted"
    user, owner = (
        ("synthetic-read", "synthetic-control")
        if restriction
        else (
            "synthetic-open",
            "synthetic-owner",
        )
    )
    for password in ("", "wrong-synthetic"):
        assert check.qpdf(path, f"--password={password}", "--check").returncode == 2
    user_data = check.encrypted(path, user, owner=False)
    assert check.encrypted(path, owner, owner=True) == user_data
    capability = user_data["capabilities"]
    allowed = (
        {"printlow"}
        if restriction
        else {
            "accessibility",
            "extract",
            "modify",
            "modifyannotations",
            "modifyassembly",
            "modifyforms",
            "modifyother",
            "printhigh",
            "printlow",
        }
    )
    assert {k for k, v in capability.items() if v} == allowed, "rights drift"
    assert user_data["permissions"] == (-3900 if restriction else -4)
    opened = subprocess.run(
        ["pdftotext", "-upw", user, str(path), "-"],
        capture_output=True,
        timeout=30,
        check=True,
    )
    assert expected["expected_text"].encode() in opened.stdout
    info = subprocess.run(
        ["pdfinfo", "-upw", user, str(path)],
        capture_output=True,
        timeout=30,
        check=True,
    )
    width, height = expected["dimensions"]
    assert re.search(
        rf"^Page size:\s+{width} x {height} pts".encode(), info.stdout, re.M
    )
    return user_data


def observe(path: Path, case: dict) -> list | dict:
    expected, profile = case["expected"], case["profile"]
    if profile == "image":
        data = check.image_file(path)
        assert data == expected["image"]
        return data
    if profile == "refusal":
        assert check.qpdf(path, "--check").returncode == expected["qpdf_exit"]
        with pytest.raises(PdfReadError):
            PdfReader(path, strict=True)
        return {"refusal": expected["refusal"]}
    if profile == "rights":
        return rights(path, expected)

    reader = check.pdf(path)
    if profile == "gref-mutation":
        with pytest.raises(AssertionError, match=expected["failure"]):
            check.gref(reader, CASES[expected["baseline"]]["expected"])
        return {"refusal": expected["failure"]}
    if profile == "redaction-mutation":
        with pytest.raises(AssertionError, match=expected["failure"]):
            check.exp_clean(reader, path.read_bytes(), path)
        return {"refusal": expected["failure"]}

    observed = check.page_records(reader)
    pages = (
        expected["pages"] if "pages" in expected else page_plan(expected["page_plan"])
    )
    assert len(observed) == len(pages)
    for record, wanted in zip(observed, pages, strict=True):
        check.inspect_geometry(record, wanted)
    if profile == "gref":
        if "annotated_page" in expected:
            check.gref(reader, expected)
        else:
            check.legacy_gref(reader, expected)
    if profile == "signature":
        check.signature(reader, path.read_bytes())
    if profile == "redaction-source":
        check.exp_source(reader, path.read_bytes(), expected["variant"])
    if profile == "redaction-closed":
        check.exp_clean(reader, path.read_bytes(), path)
    if expected.get("invisible_text"):
        assert b"3 Tr" in reader.pages[0].get_contents().get_data()
    if "missing_font" in expected:
        fonts = reader.pages[0]["/Resources"]["/Font"]
        assert fonts["/Missing"]["/BaseFont"] == "/" + expected["missing_font"]
        assert "/FontDescriptor" not in fonts["/Missing"]
        assert fonts["/Glyphs"]["/Name"] == "/" + expected["font"]
        cmap = fonts["/Glyphs"]["/ToUnicode"].get_data()
        assert all(
            f"<{ord(char):04x}>".encode() in cmap
            for char in expected["unicode_scalars"]
        )
    return observed


@pytest.mark.parametrize("name", sorted(CASES))
def test_frozen_and_reproduced(name: str, generated: list[Path]) -> None:
    case = CASES[name]
    paths = [root / name for root in generated]
    if case["path"]:
        frozen = ROOT / case["path"]
        paths.insert(0, frozen)
        assert check.sha(frozen.read_bytes()) == case["sha256"], "frozen byte drift"
    observations = [observe(path, case) for path in paths]
    assert all(value == observations[0] for value in observations[1:])
    if case["path"]:
        assert (
            check.sha(paths[0].read_bytes()) == case["sha256"]
        ), "frozen input was written"
    if case["reproduction"] == "byte-exact":
        assert all(path.read_bytes() == paths[0].read_bytes() for path in paths[1:])
    if case["reproduction"] == "semantic-file-id":
        arrays = [without_file_id(path.read_bytes()) for path in paths]
        assert all(value == arrays[0] for value in arrays[1:]), "variation outside /ID"


def without_file_id(data: bytes) -> bytes:
    before, delimiter, trailer = data.rpartition(b"\ntrailer\n")
    token = rb"(?:<[0-9A-Fa-f]+>|\((?:\\.|[^\\()])*\))"
    normalized, count = re.subn(
        rb"/ID\s*\[\s*" + token + rb"\s*" + token + rb"\s*\]",
        b"",
        trailer,
    )
    assert delimiter and count == 1
    return before + delimiter + normalized


def test_file_id_normalization_preserves_every_other_byte() -> None:
    data = b"before\ntrailer\n<</Root 1 0 R/ID[<AA>(x\\)y>)]/Size 4>>"
    assert without_file_id(data) == b"before\ntrailer\n<</Root 1 0 R/Size 4>>"


def test_annotation_disappears_at_identical_pixels(tmp_path: Path) -> None:
    original = HERE / "fixtures/gref-a.pdf"
    absent = HERE / "fixtures/gref-missing-note.pdf"
    baseline = check.render(original, 2, tmp_path / "source")
    assert baseline == check.render(original, 2, tmp_path / "repeat")
    assert baseline == check.render(absent, 2, tmp_path / "without")
    width, height, samples = check.ppm(baseline)
    assert (width, height) == (426, 304)
    assert len(set(samples)) > 8, "visible content must be nonempty"
    with pytest.raises(AssertionError, match="annotation inventory"):
        check.gref(check.pdf(absent), CASES["gref-a.pdf"]["expected"])


def test_annotation_loss_in_other_renderer() -> None:
    import fitz

    with (
        fitz.open(HERE / "fixtures/gref-a.pdf") as original,
        fitz.open(HERE / "fixtures/gref-missing-note.pdf") as absent,
    ):
        first = original[1].get_pixmap(dpi=144)
        second = absent[1].get_pixmap(dpi=144)
        assert (first.width, first.height) == (426, 304)
        assert first.samples == second.samples and len(set(first.samples)) > 8


def test_projected_redaction_on_source_pair(tmp_path: Path) -> None:
    """Compare the two synthetic source rasters before and after the same mask."""
    masks = []
    observed = []
    x0, y0, x1, y1 = SCENARIOS["redaction"]["source_zone"]
    for variant in ("a", "b"):
        path = HERE / f"fixtures/exp-{variant}.pdf"
        width, height, samples = check.ppm(check.render(path, 1, tmp_path / variant))
        assert (width, height) == (344, 464)
        assert check.pdf(path).pages[0].rotation == 90
        # Rotate clockwise and translate by the CropBox. At exactly 144 DPI all
        # coordinates are integer pixels. This check covers the authored case.
        left, top, right, bottom = (
            (y0 - 4) * 2,
            (x0 - 4) * 2,
            (y1 - 4) * 2,
            (x1 - 4) * 2,
        )
        assert 0 < left < right < width and 0 < top < bottom < height
        projected = bytearray(samples)
        for row in range(top, bottom):
            begin, end = (row * width + left) * 3, (row * width + right) * 3
            projected[begin:end] = bytes(end - begin)
        observed.append(samples)
        masks.append(bytes(projected))
        # Nonwhite pixels outside the band are mandatory on each side.
        assert any(p < 255 for p in samples[: top * width * 3])
        assert any(p < 255 for p in samples[bottom * width * 3 :])
    assert observed[0] != observed[1]
    assert masks[0] == masks[1]


def test_signature_invalid_in_second_reader() -> None:
    path = HERE / "fixtures/signature-placeholder.pdf"
    result = subprocess.run(
        ["pdfsig", str(path)],
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert b"TestOnly" in result.stdout
    assert b"Unknown Validation Failure" in result.stdout or b"Invalid" in result.stdout
    assert b"CMS signature" in result.stderr


def test_multilingual_second_reader() -> None:
    result = subprocess.run(
        ["pdftotext", "-layout", str(HERE / "fixtures/article.pdf"), "-"],
        capture_output=True,
        timeout=30,
        check=True,
    )
    text = result.stdout.decode()
    assert "אב" in text and "中ﬁ∑" in text and "Fallback witness" in text


def test_rights_widening_is_rejected(tmp_path: Path) -> None:
    import fitz

    changed = tmp_path / "rights-widened.pdf"
    generate.restricted_pdf(changed, fitz.PDF_PERM_PRINT | fitz.PDF_PERM_COPY)
    with pytest.raises(AssertionError, match="rights drift"):
        rights(changed, CASES["restricted.pdf"]["expected"])


def test_redaction_render_neighbor_controls(tmp_path: Path) -> None:
    path = HERE / "fixtures/exp-clean.pdf"
    clean = check.render(path, 1, tmp_path / "clean")
    residual = HERE / "fixtures/exp-residual.pdf"
    assert clean == check.render(residual, 1, tmp_path / "residual")
    width, height, samples = check.ppm(clean)
    assert (width, height) == (344, 464)
    middle = height // 2

    def color(x: int) -> bytes:
        offset = (middle * width + x) * 3
        return samples[offset : offset + 3]

    assert color(20) == bytes.fromhex("c02020")
    assert color(100) == color(245) == b"\0\0\0"
    assert color(325) == bytes.fromhex("2020c0")


def test_gref_occurrence_plan() -> None:
    for plan in SCENARIOS["gref"]:
        occurrences = plan["occurrences"]
        ids = {occurrence["id"] for occurrence in occurrences}
        assert len(ids) == len(occurrences)
        for occurrence in occurrences:
            case = CASES[occurrence["source"]]["expected"]
            assert 0 < occurrence["page"] <= len(case["pages"])
            if "self_target" in occurrence:
                assert occurrence["self_target"] == occurrence["id"]
                assert (
                    occurrence["direct_target"] is None
                    or occurrence["direct_target"] in ids
                )
                assert occurrence["field_value"] == case["widget"]["value"]
                assert occurrence["note"] == case["note"][0]


def check_cancellation(
    case: dict, observed: list[str], states: dict, wanted: dict
) -> None:
    assert observed == case["events"]
    assert sum(event in {"cancelled", "committed"} for event in observed) == 1
    assert observed[-1] == case["terminal"]
    assert states["source"] == wanted["source"]
    assert states["destination"] == wanted[case["publication"]]
    assert states["temporaries"] == case["temporaries"]


@pytest.mark.parametrize("case", SCENARIOS["cancellation"], ids=lambda c: c["id"])
def test_cancellation_contract(tmp_path: Path, case: dict) -> None:
    source, destination, temporary = (
        tmp_path / name for name in ("source", "dest", "staged")
    )
    initial = (HERE / "fixtures/gref-a.pdf").read_bytes()
    replacement = (HERE / "fixtures/gref-b.pdf").read_bytes()
    source.write_bytes(initial)
    destination.write_bytes(initial)
    if "staged" in case["events"]:
        temporary.write_bytes(replacement)
        if case["terminal"] == "committed":
            temporary.replace(destination)
        else:
            temporary.unlink()
    states = {
        "source": check.sha(source.read_bytes()),
        "destination": check.sha(destination.read_bytes()),
        "temporaries": int(temporary.exists()),
    }
    wanted = {
        "source": check.sha(initial),
        "preserve": check.sha(initial),
        "verified-replacement": check.sha(replacement),
    }
    check_cancellation(case, case["events"], states, wanted)
    with pytest.raises(AssertionError):
        check_cancellation(case, [*case["events"], "committed"], states, wanted)
    with pytest.raises(AssertionError):
        check_cancellation(
            case, case["events"], {**states, "destination": "bad"}, wanted
        )
    with pytest.raises(AssertionError):
        check_cancellation(case, case["events"], {**states, "temporaries": 1}, wanted)


def test_heavy_recipes(tmp_path: Path) -> None:
    output = tmp_path / "heavy"
    generate.generate(output, heavy=True)
    for case in CORPUS["ignored_cases"]:
        path = output / case["name"]
        result = check.pdf(path)
        assert len(result.pages) == case["pages"]
        if "attachment_bytes" in case:
            assert (
                len(result.attachments[next(iter(result.attachments))][0])
                == case["attachment_bytes"]
            )
            if case["id"] == "volume-51m":
                assert path.stat().st_size > 50 * 1024 * 1024
        else:
            image = result.pages[0]["/Resources"]["/XObject"]["/Im"]
            assert image["/Width"] * image["/Height"] == case["pixel_count"]
