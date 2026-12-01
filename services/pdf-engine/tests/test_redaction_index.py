import asyncio
import io
import json
import shutil

import fitz
import pytest
from fastapi import UploadFile

from app import main
from app.ocr_runtime import bundled_runtime
from test_secure_redaction import (
    SECRET,
    assert_no_secret,
    assert_preserved_area,
    export,
    image_samples,
    zone,
)


def index(source, **options):
    async def collect():
        upload = UploadFile(io.BytesIO(source), filename="synthetic.pdf")
        response = await main.index_redaction_text(upload, json.dumps(options))
        return [json.loads(line) async for line in response.body_iterator]

    return asyncio.run(collect())


def text(lines):
    return " ".join("".join(glyph for glyph, _ in line) for line in lines)


def find_zone(page, key, term):
    for line in page[key]:
        content = "".join(char for char, _ in line)
        start = content.find(term)
        if start >= 0:
            rect = fitz.Rect()
            for _, bounds in line[start : start + len(term)]:
                rect |= fitz.Rect(bounds)
            return zone(
                page["page"], (rect.x0 + 0.05, rect.y0, rect.x1 - 0.05, rect.y1)
            )
    raise AssertionError(f"{term!r} not recognized in {text(page[key])!r}")


def test_large_mixed_size_index_and_export():
    with fitz.open() as doc:
        for number in range(250):
            page = doc.new_page(width=300 + number % 3 * 20, height=420)
            page.insert_text((40, 80), "Témoin " + str(number))
            page.insert_text((40, 120), SECRET)
            page.set_rotation((number % 4) * 90)
        source = doc.tobytes()
    indexed = index(source)
    assert len(indexed) == 250
    assert all(not page["issue"] for page in indexed)
    result = export(source, [find_zone(page, "native", SECRET) for page in indexed])
    assert_no_secret(result)
    with fitz.open(stream=result) as doc, fitz.open(stream=source) as original:
        assert doc.page_count == 250
        assert_preserved_area(original[-1], doc[-1], (35, 65, 110, 89))
        assert doc[249].rotation == 90


@pytest.mark.parametrize("rotation", [0, 90, 270])
def test_partial_unsaved_text_and_comment_anchor(rotation):
    edit = {
        "id": "unsaved",
        "type": "add_text",
        "page": 1,
        "rect": {"x0": 40, "y0": 200, "x1": 350, "y1": 300},
        "text": f"Début {SECRET} FIN",
        "style": {"fontFamily": "Helvetica", "fontSize": 15, "color": "#111111"},
    }
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.set_cropbox(fitz.Rect(10, 10, 390, 390))
        page.set_rotation(rotation)
        page.insert_text((40, 320), "UNTOUCHED")
        source = doc.tobytes()
    [indexed] = index(source, editedOnly=True, edits=[edit])
    redaction = find_zone(indexed, "native", SECRET)
    anchor = find_zone(indexed, "native", "UNTOUCHED")["rect"]
    result = export(
        source,
        [redaction],
        edits=[edit],
        comments=[
            {
                "id": "selection-note",
                "type": "comment",
                "page": 1,
                "rect": anchor,
                "rects": [anchor],
                "content": "Note sur la sélection",
            }
        ],
    )
    with fitz.open(stream=result, filetype="pdf") as doc:
        page = doc[0]
        assert not page.get_text()
        assert page.rotation == rotation
        assert not list(page.annots())
        coordinates = redaction["rect"]
        with fitz.open(stream=source) as original:
            source_page = original[0]
            source_page.set_rotation(0)
            rect = fitz.Rect(*(coordinates[key] for key in ("x0", "y0", "x1", "y1")))
            rect *= source_page.transformation_matrix
        pixels = image_samples(page)
        scale = 200 / 72
        assert pixels.pixel(
            int((rect.x0 + rect.x1) * scale / 2), int((rect.y0 + rect.y1) * scale / 2)
        ) == (0, 0, 0)
        scanline = int((rect.y0 + rect.y1) * scale / 2)
        assert any(
            pixels.pixel(x, scanline)[0] < 180
            for x in range(int(rect.x1 * scale) + 5, int(rect.x1 * scale) + 90)
        )
        for xref in range(1, doc.xref_length()):
            if doc.xref_is_stream(xref):
                assert (
                    SECRET.encode().hex().encode() not in doc.xref_stream(xref).lower()
                )


@pytest.mark.integration
@pytest.mark.parametrize("batch_ocr", [False, True], ids=["per-page", "batched"])
def test_real_ocr_for_scan_hybrid_and_preexisting_layer(
    monkeypatch, tmp_path, batch_ocr
):
    if batch_ocr and bundled_runtime() is None:
        pytest.skip("Bundled OCR resources are unavailable")
    if bundled_runtime() is None and shutil.which("tesseract") is None:
        pytest.skip("Tesseract is unavailable")
    monkeypatch.setattr(main, "use_batched_ocr", lambda: batch_ocr)
    batches = []
    recognize_batch = main.recognize_bundled_pages

    async def record_batch(pages, languages):
        recognized = await recognize_batch(pages, languages)
        batches.append([page.number for page in pages])
        return recognized

    monkeypatch.setattr(main, "recognize_bundled_pages", record_batch)
    term = "PRIVATE"
    with fitz.open() as raster:
        page = raster.new_page(width=440, height=320)
        page.insert_text((55, 95), "PRIVATE", fontsize=32)
        page.insert_text((55, 175), "PUBLIC", fontsize=32)
        pixels = page.get_pixmap(dpi=150)
    with fitz.open() as doc:
        for number in range(3):
            page = doc.new_page(width=440, height=360)
            page.insert_image(page.rect + (0, 0, 0, -40), pixmap=pixels)
            if number == 1:
                page.insert_text((55, 330), "NATIVE HYBRID", fontsize=20)
                page.set_rotation(90)
            if number == 2:
                page.insert_text((55, 95), term, fontsize=32, render_mode=3)
                page.insert_text((55, 175), "PUBLIC", fontsize=32, render_mode=3)
        # Distinct source image objects are required by the secure export policy.
        for number, page in enumerate(doc):
            if number:
                old = page.get_images()[0][0]
                new = doc.get_new_xref()
                doc.update_object(new, "<<>>")
                doc.xref_copy(old, new)
                resources = int(doc.xref_get_key(page.xref, "Resources")[1].split()[0])
                doc.xref_set_key(
                    resources, "XObject/" + page.get_images()[0][7], f"{new} 0 R"
                )
        source = doc.tobytes()
    pages = index(source)
    assert batches == ([[1, 2]] if batch_ocr else [])
    assert term in text(pages[0]["ocr"])
    assert term in text(pages[1]["ocr"])
    assert "NATIVE HYBRID" in text(pages[1]["native"])
    assert term in text(pages[2]["native"])
    assert term not in text(pages[2]["ocr"])
    zones = [
        find_zone(page, "native" if page["page"] == 3 else "ocr", term)
        for page in pages
    ]
    path = tmp_path / "Copie biffée synthétique.pdf"
    path.write_bytes(export(source, zones))
    with fitz.open(path) as doc:
        for i, page in enumerate(doc):
            page.set_rotation(0)
            rect = fitz.Rect(*zones[i]["rect"].values()) * page.transformation_matrix
            assert term not in page.get_text()
            center = (rect.tl + rect.br) / 2
            assert page.get_pixmap().pixel(int(center.x), int(center.y)) == (0, 0, 0)
            assert page.get_pixmap().pixel(5, 220) == (255, 255, 255)
    if batch_ocr:
        for page in index(path.read_bytes()):
            remaining = text(page["native"]) + " " + text(page["ocr"])
            assert term not in remaining
            assert "PUBLIC" in remaining


def test_ocr_failure_reports_page_and_keeps_native_text(monkeypatch):
    async def unavailable():
        raise ValueError("unavailable")

    monkeypatch.setattr(main, "redaction_languages", unavailable)
    with fitz.open() as doc:
        page = doc.new_page()
        page.draw_rect(fitz.Rect(10, 10, 40, 40))
        [page] = index(doc.tobytes())
    assert page["issue"] and "échec" in page["issue"]
    assert not page["ocr"]


@pytest.mark.parametrize("batch_fails", [False, True])
def test_linux_batches_only_visual_pages_and_preserves_progress(
    monkeypatch, batch_fails
):
    calls = []

    async def languages():
        return "fra+eng"

    async def single(page, languages):
        calls.append((page.number,))
        return [[("X", [10, 10, 20, 20])]]

    async def batch(pages, languages):
        calls.append(tuple(page.number for page in pages))
        if batch_fails:
            raise ValueError("Synthetic failure")
        return {page.number: [[("X", [10, 10, 20, 20])]] for page in pages}

    monkeypatch.setattr(main, "use_batched_ocr", lambda: True)
    monkeypatch.setattr(main, "redaction_languages", languages)
    monkeypatch.setattr(main, "recognize_page", single)
    monkeypatch.setattr(main, "recognize_bundled_pages", batch)
    with fitz.open() as doc:
        for number in range(6):
            page = doc.new_page()
            if number == 2:
                page.insert_text((100, 100), "Native text")
            else:
                page.draw_rect(fitz.Rect(10, 10, 40, 40))
        result = index(doc.tobytes())

    expected_calls = [(0,), (1, 3, 4)]
    if batch_fails:
        expected_calls.extend([(1,), (3,), (4,)])
    assert calls == [*expected_calls, (5,)]
    assert [page["page"] for page in result] == list(range(1, 7))
    assert [text(page["ocr"]) for page in result] == ["X", "X", "", "X", "X", "X"]
