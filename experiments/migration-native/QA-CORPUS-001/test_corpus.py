"""Inject independently written mutations into disposable synthetic copies."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from generate import generate
from oracle import (
    HERE,
    CheckError,
    checked_source,
    digest,
    ocr_metrics,
    read_json,
    render,
    verify,
    verify_corpus,
    visual_equal,
)
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from pypdf.generic import ArrayObject, DecodedStreamObject, NameObject, NumberObject

EXPECTATIONS = read_json(HERE / "expectations.json")
MANIFEST = read_json(HERE / "manifest.json")
FIXTURES = {entry["id"]: HERE / entry["path"] for entry in MANIFEST["fixtures"]}


def check(profile: str, candidate: Path, reference: Path | None = None) -> dict:
    return verify(
        candidate, EXPECTATIONS["profiles"][profile], EXPECTATIONS["pages"], reference
    )


def changed(profile: str, tmp_path: Path, mutate) -> Path:
    source = FIXTURES[profile]
    original_sha = digest(source)
    writer = PdfWriter(clone_from=source)
    mutate(writer)
    candidate = tmp_path / "mutation.pdf"
    with candidate.open("xb") as output:
        writer.write(output)
    checked_source(source, original_sha)
    return candidate


def content_replace(page, before: bytes, after: bytes) -> None:
    data = page.get_contents().get_data()
    assert data.count(before) == 1
    stream = DecodedStreamObject()
    stream.set_data(data.replace(before, after))
    page.replace_contents(stream)


def test_reproduction_twice_and_font_provenance(tmp_path):
    for entry in MANIFEST["source_resources"]:
        checked_source(HERE.parents[2] / entry["path"], entry["sha256"])
    first, second = tmp_path / "first", tmp_path / "second"
    generate(first)
    generate(second)
    assert sorted(p.name for p in first.iterdir()) == sorted(
        path.name for path in FIXTURES.values()
    )
    for entry in MANIFEST["fixtures"]:
        name = Path(entry["path"]).name
        for generated in (first / name, second / name):
            checked_source(generated, entry["sha256"])
            assert generated.stat().st_size == entry["bytes"]


def test_public_corpus():
    result = verify_corpus(EXPECTATIONS, MANIFEST, HERE / "fixtures")
    assert set(result) == set(FIXTURES)
    assert result["C02-MISSING-OUTLINE"]["structure"] == "NÉGATIF_DÉTECTÉ"
    assert all(
        value["structure"] == "SAIN"
        for key, value in result.items()
        if key != "C02-MISSING-OUTLINE"
    )


@pytest.mark.parametrize(
    "plan", [[1, 0, 2, 3, 4, 5, 6, 7], [0, 1, 2, 3, 5, 6, 7], [0, 8, 2, 3, 4, 5, 6, 7]]
)
def test_wrong_page_plan(tmp_path, plan):
    def mutate(writer):
        if 8 in plan:
            source = PdfReader(FIXTURES["C01-SYN"], strict=True)
            writer.add_page(source.pages[0], excluded_keys=("/Annots",))
        tree = writer.root_object["/Pages"]
        kids = tree["/Kids"]
        tree[NameObject("/Kids")] = ArrayObject([kids[index] for index in plan])
        tree[NameObject("/Count")] = NumberObject(len(plan))

    candidate = changed("C01-SYN", tmp_path, mutate)
    with pytest.raises(CheckError, match="organisation"):
        check("C01-SYN", candidate)


def test_valid_reordered_scenario(tmp_path):
    def mutate(writer):
        root = writer.root_object
        tree = root["/Pages"]
        kids = tree["/Kids"]
        tree[NameObject("/Kids")] = ArrayObject(kids[2:4] + kids[:2] + kids[4:])
        writer.set_page_label(0, 1, "/D", prefix="Body-", start=10)
        writer.set_page_label(2, 3, "/r", prefix="Intro-", start=1)
        writer.set_page_label(4, 5, "/D", prefix="Body-", start=12)
        writer.set_page_label(6, 7, "/A", prefix="Ann-", start=1)

    candidate = changed("C01-SYN", tmp_path, mutate)
    assert check("C01-MOVE-RANGE", candidate)["pages"] == 8
    for new_index, old_index in enumerate((3, 4, 1, 2, 5, 6, 7, 8), 1):
        visual_equal(
            render(candidate, new_index), render(FIXTURES["C01-SYN"], old_index)
        )
    assert (
        check("C01-MOVE-RANGE", candidate, FIXTURES["C01-SYN"])["visual"]
        == "RÉFÉRENCE_IDENTIQUE"
    )


def test_redirected_named_destination(tmp_path):
    def mutate(writer):
        dests = writer.root_object["/Names"]["/Dests"]["/Kids"][0].get_object()[
            "/Names"
        ]
        dests[3][0] = writer.pages[5].indirect_reference

    candidate = changed("C01-SYN", tmp_path, mutate)
    with pytest.raises(CheckError, match="relations: named"):
        check("C01-SYN", candidate)


def test_redirected_bookmark(tmp_path):
    def mutate(writer):
        child = writer.root_object["/Outlines"]["/First"]["/First"]
        child["/Dest"][0] = writer.pages[3].indirect_reference

    candidate = changed("C01-SYN", tmp_path, mutate)
    with pytest.raises(CheckError, match="relations: outlines"):
        check("C01-SYN", candidate)


def test_lost_annotation(tmp_path):
    def mutate(writer):
        page = writer.pages[2]
        del page["/Annots"][0]

    candidate = changed("C01-SYN", tmp_path, mutate)
    visual_equal(render(candidate, 3), render(FIXTURES["C01-SYN"], 3))
    with pytest.raises(CheckError, match="relations: annotations"):
        check("C01-SYN", candidate)


def test_lost_labels(tmp_path):
    def mutate(writer):
        del writer.root_object["/PageLabels"]

    candidate = changed("C01-SYN", tmp_path, mutate)
    with pytest.raises(CheckError, match="relations: labels"):
        check("C01-SYN", candidate)


@pytest.mark.parametrize(
    ("before", "after", "result"),
    [
        (b"1 0 0 1 48 164 Tm", b"1 0 0 1 78 164 Tm", "géométrie"),
        (b"R\xe9f\xe9rence".hex().encode(), b"Temoin".hex().encode(), "mot"),
    ],
)
def test_text_change(tmp_path, before, after, result):
    candidate = changed(
        "C02-SYN",
        tmp_path,
        lambda writer: content_replace(writer.pages[0], before, after),
    )
    with pytest.raises(CheckError, match=f"texte: C02-P01 {result}"):
        check("C02-SYN", candidate)


def test_unexpected_scan_text(tmp_path):
    def mutate(writer):
        source_with_layer = PdfWriter(clone_from=FIXTURES["C03-LAYER"])
        source_page = source_with_layer.pages[0]
        dest = writer.pages[0]
        dest[NameObject("/Resources")][NameObject("/Font")] = source_page["/Resources"][
            "/Font"
        ].clone(writer)
        source_stream = source_page.get_contents()
        dest.replace_contents(source_stream.clone(writer))

    candidate = changed("C03-SCAN", tmp_path, mutate)
    with pytest.raises(CheckError, match="couche: C03-P01 scan attendu sans texte"):
        check("C03-SCAN", candidate)


def test_removed_scan_layer(tmp_path):
    def mutate(writer):
        page = writer.pages[0]
        stream = DecodedStreamObject()
        stream.set_data(page.get_contents().get_data().split(b"BT", 1)[0])
        page.replace_contents(stream)

    candidate = changed("C03-LAYER", tmp_path, mutate)
    with pytest.raises(CheckError, match="couche: C03-P01 texte invisible"):
        check("C03-LAYER", candidate)


def test_visible_render_change(tmp_path):
    def mutate(writer):
        content_replace(writer.pages[0], b"0.12 0.28 0.36 rg", b"0.7 0.1 0.1 rg")

    candidate = changed("C02-SYN", tmp_path, mutate)
    with pytest.raises(CheckError, match="rendu: pixels divergents"):
        check("C02-SYN", candidate, FIXTURES["C02-SYN"])


def test_changed_source(tmp_path):
    source = tmp_path / "synthetic-source.pdf"
    source.write_bytes(FIXTURES["C02-SYN"].read_bytes())
    original_sha = digest(source)
    with source.open("ab") as file:
        file.write(b"% synthetic mutation\n")
    with pytest.raises(CheckError, match="source: SHA-256 modifié"):
        checked_source(source, original_sha)


def test_passive_graph_negative_is_not_healthy():
    bad = FIXTURES["C02-MISSING-OUTLINE"]
    assert check("C02-MISSING-OUTLINE", bad)["structure"] == "NÉGATIF_DÉTECTÉ"
    with pytest.raises((CheckError, PdfReadError), match="Outlines|[Oo]bject"):
        check("C02-SYN", bad)
    with pytest.raises(CheckError, match="se résout"):
        check("C02-MISSING-OUTLINE", FIXTURES["C02-SYN"])


def test_qpdf_rejects_truncation(tmp_path):
    broken = tmp_path / "truncated.pdf"
    broken.write_bytes(FIXTURES["C02-SYN"].read_bytes().split(b"\nxref\n")[0])
    with pytest.raises(CheckError, match="structure: QPDF code"):
        check("C02-SYN", broken)


def test_ocr_metrics_normalization_and_faults():
    assert ocr_metrics("Forêt   Alpha-QA", "fore\u0302t ALPHA–QA\n") == {
        "character_errors": 0,
        "word_errors": 0,
        "cer": 0.0,
        "wer": 0.0,
    }
    assert ocr_metrics("café 12", "cafe") == {
        "character_errors": 4,
        "word_errors": 2,
        "cer": 4 / 7,
        "wer": 1.0,
    }


def check_slides_cli(*args: str | Path) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-B", str(HERE / "oracle.py"), "check", "C02-SYN", *args],
        capture_output=True,
        check=False,
        timeout=30,
    )


def test_cli_positive_and_negative():
    positive = check_slides_cli()
    assert positive.returncode == 0
    assert b"SAIN" in positive.stdout
    assert json.loads(positive.stdout)["visual"] == "PROFIL_SEUL"
    negative = check_slides_cli(FIXTURES["C02-MISSING-OUTLINE"], "--profile-only")
    assert negative.returncode == 1
    assert b"FAIL" in negative.stderr


def test_cli_requires_reference_for_full_visual_check(tmp_path):
    def mutate(writer):
        page = writer.pages[0]
        stream = DecodedStreamObject()
        stream.set_data(
            page.get_contents().get_data() + b"\nq 1 0 0 rg 300 45 100 100 re f Q\n"
        )
        page.replace_contents(stream)

    reference = FIXTURES["C02-SYN"]
    candidate = changed("C02-SYN", tmp_path, mutate)
    missing = check_slides_cli(candidate)
    assert missing.returncode == 2
    assert b"requires --visual-reference" in missing.stderr
    assert not missing.stdout

    profile_only = check_slides_cli(candidate, "--profile-only")
    assert profile_only.returncode == 0
    assert json.loads(profile_only.stdout)["visual"] == "PROFIL_SEUL"

    altered = check_slides_cli(candidate, "--visual-reference", reference)
    assert altered.returncode == 1
    assert b"rendu: pixels divergents" in altered.stderr

    kept = tmp_path / "copy.pdf"
    kept.write_bytes(reference.read_bytes())
    exact = check_slides_cli(kept, "--visual-reference", reference)
    assert exact.returncode == 0
    assert json.loads(exact.stdout)["visual"] == "RÉFÉRENCE_IDENTIQUE"

    same = check_slides_cli(candidate, "--visual-reference", candidate)
    assert same.returncode == 1
    assert "référence distincte requise" in same.stderr.decode("utf-8")
