"""Synthetic qualification: inspect final bytes, decoded objects, text and pixels."""

import asyncio
import io
import json
import math
import random

import fitz
import pytest
from fastapi import HTTPException, UploadFile
from pydantic import ValidationError
from pypdf import PdfReader

from app import main
from app.redaction_forms import DPI

SECRET = "SECRET_TEST_12345"


def zone(page=1, rect=(30, 260, 210, 310)):
    return {
        "id": f"redact-{page}",
        "type": "redaction",
        "page": page,
        "rect": dict(zip(("x0", "y0", "x1", "y1"), rect, strict=True)),
    }


def export(source, zones, **extra):
    with fitz.open(stream=source, filetype="pdf") as doc:
        pages = [{"sourcePageIndex": i} for i in range(len(doc))]
    plan = main.OrganizeExportPlan.model_validate(
        {"pages": pages, "redactions": zones, **extra}
    )
    return main.export_organized_pdf({"source": source}, plan)


def assert_no_secret(output):
    assert SECRET.encode() not in output
    with fitz.open(stream=output, filetype="pdf") as doc:
        for page in doc:
            assert not page.get_text()
            assert len(page.get_images()) == 1
            assert not page.get_fonts()
            assert not page.search_for(SECRET)
            assert not list(page.annots() or [])
        for xref in range(1, doc.xref_length()):
            assert SECRET not in doc.xref_object(xref)
            if doc.xref_is_stream(xref):
                stream = doc.xref_stream(xref)
                assert SECRET.encode() not in stream
                assert SECRET.encode().hex().encode() not in stream.lower()


def image_samples(page):
    [image] = page.get_images(full=True)
    pixels = fitz.Pixmap(page.parent, image[0])
    assert not image[1] and pixels.n == 3 and not pixels.alpha
    return pixels


def assert_preserved_area(source, copy, rect):
    """Compare the extracted RGB image with the source raster outside the mask."""
    source.set_rotation(0)
    expected = source.get_pixmap(dpi=DPI, colorspace=fitz.csRGB, alpha=False)
    actual = image_samples(copy)
    assert (expected.width, expected.height) == (actual.width, actual.height)
    expected.set_origin(0, 0)
    scale = DPI / 72
    bounds = (fitz.Rect(rect) * fitz.Matrix(scale, scale)).irect
    assert any(value < 240 for value in expected.samples)
    assert all(
        expected.pixel(x, y) == actual.pixel(x, y)
        for y in range(bounds.y0, bounds.y1)
        for x in range(bounds.x0, bounds.x1)
    )


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("crop", [False, True])
def test_native_text_rotation_crop_and_neighbor(rotation, crop):
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        page.insert_text((40, 220), "PUBLIC_NEIGHBOR")
        if crop:
            page.set_cropbox(fitz.Rect(20, 20, 380, 380))
        page.set_rotation(rotation)
        source = doc.tobytes()
    result = export(source, [zone()])
    assert_no_secret(result)
    with (
        fitz.open(stream=result, filetype="pdf") as doc,
        fitz.open(stream=source) as original,
    ):
        page = doc[0]
        offset = 20 if crop else 0
        assert_preserved_area(
            original[0], page, (30 - offset, 203 - offset, 170 - offset, 228 - offset)
        )
        assert page.rotation == rotation
        page.set_rotation(0)
        # Native PDF (50, 290) corresponds to MuPDF (50, 110), offset by CropBox.
        assert page.get_pixmap().pixel(
            50 - (20 if crop else 0), 110 - (20 if crop else 0)
        ) == (0, 0, 0)
    with fitz.open(stream=source, filetype="pdf") as original:
        assert SECRET in original[0].get_text()


def test_redaction_zone_and_metadata_are_checked_separately():
    outside = "OUTSIDE_ZONE_WITNESS"
    metadata = "METADATA_WITNESS"
    with fitz.open() as source:
        page = source.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        page.insert_text((40, 220), outside)
        source.set_metadata({"subject": metadata})
        original_bytes = source.tobytes()

    result = export(original_bytes, [zone()])
    assert_no_secret(result)
    with (
        fitz.open(stream=result, filetype="pdf") as copy,
        fitz.open(stream=original_bytes) as original,
    ):
        assert_preserved_area(original[0], copy[0], (35, 205, 200, 230))
        assert copy.metadata["subject"] == ""
    with fitz.open(stream=original_bytes, filetype="pdf") as source:
        assert source[0].search_for(SECRET)
        assert source.metadata["subject"] == metadata


def test_scan_pixels_and_vector_content_removed():
    with fitz.open() as image_doc:
        page = image_doc.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        page.insert_text((40, 220), "PUBLIC")
        png = page.get_pixmap().tobytes("png")
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.insert_image(page.rect, stream=png)
        page.draw_line((40, 100), (200, 100), color=(1, 0, 0))
        page.draw_line((40, 240), (200, 240), color=(0, 0, 1))
        source = doc.tobytes()
    result = export(source, [zone()])
    with fitz.open(stream=result, filetype="pdf") as doc:
        page = doc[0]
        assert page.get_pixmap().pixel(50, 110) == (0, 0, 0)
        assert not page.get_drawings()
        images = page.get_images(full=True)
        assert len(images) == 1
        pixels = fitz.Pixmap(doc, images[0][0])
        # Pixel data itself is replaced, not merely hidden by a black rectangle.
        scale = DPI / 72
        for y in range(260, 380):
            assert all(pixels.pixel(x, y) == (0, 0, 0) for x in range(100, 550))
        assert pixels.pixel(int(50 * scale), int(240 * scale)) == (0, 0, 255)


def test_shared_image_is_rasterized_independently_on_each_page():
    pixels = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 100, 100), False)
    pixels.clear_with(255)
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        xref = page.insert_image(
            fitz.Rect(0, 0, 400, 400), stream=pixels.tobytes("png")
        )
        doc.new_page(width=400, height=400).insert_image(
            fitz.Rect(0, 0, 400, 400), xref=xref
        )
        source = doc.tobytes()
    with fitz.open(stream=export(source, [zone()])) as copy:
        assert image_samples(copy[0]).pixel(150, 300) == (0, 0, 0)
        assert image_samples(copy[1]).pixel(150, 300) == (255, 255, 255)


@pytest.mark.parametrize("kind", ["form", "layer", "attachment", "alternative"])
def test_complex_source_guard_and_fresh_image_output(kind):
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        if kind == "form":
            widget = fitz.Widget()
            widget.field_name = "private"
            widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
            widget.field_value = SECRET
            widget.rect = fitz.Rect(30, 90, 220, 120)
            page.add_widget(widget)
        elif kind == "layer":
            layer = doc.add_ocg("Synthetic hidden layer", on=False)
            page.insert_text((40, 110), "HIDDEN_WITNESS", oc=layer)
        elif kind == "attachment":
            doc.embfile_add("private.txt", SECRET.encode())
        else:
            xref = page.get_contents()[0]
            doc.update_stream(
                xref,
                b"/Span << /ActualText (ALTERNATE_WITNESS) >> BDC\n"
                + doc.xref_stream(xref)
                + b"\nEMC",
            )
        source = doc.tobytes()
    with pytest.raises(HTTPException) as error:
        main._check_redaction_source(source)
    assert error.value.status_code == 422
    if kind == "layer":
        assert "/OCProperties" in error.value.detail
    if kind == "alternative":
        assert "flux PDF (/ActualText)" in error.value.detail
        assert "ALTERNATE_WITNESS" not in error.value.detail
    flattened = export(source, [zone()])
    assert_no_secret(flattened)
    reader = PdfReader(io.BytesIO(flattened), strict=True)
    assert all(
        key not in reader.trailer["/Root"]
        for key in (
            "/OCProperties",
            "/StructTreeRoot",
            "/AcroForm",
            "/Names",
            "/Metadata",
            "/OpenAction",
        )
    )
    with fitz.open(stream=flattened) as copy:
        assert image_samples(copy[0]).pixel(150, 300) == (0, 0, 0)


def test_refuses_a_zone_without_a_corresponding_output_page(tmp_path, monkeypatch):
    with fitz.open() as document:
        document.new_page()
        document.new_page().insert_text((40, 110), SECRET)
        source = document.tobytes()
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    with pytest.raises(HTTPException, match="absente du PDF de sortie") as error:
        asyncio.run(
            main.export_organize_pdf(
                plan=json.dumps(
                    {
                        "pages": [{"sourcePageIndex": 0}],
                        "redactions": [zone(page=2)],
                        "saveToOutputDir": True,
                    }
                ),
                file=UploadFile(io.BytesIO(source), filename="synthetic.pdf"),
            )
        )
    assert error.value.status_code == 422
    assert not list(tmp_path.iterdir())


def test_redacted_copy_is_verified_and_reopened_from_disk(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path / "output")
    path = tmp_path / "Original synthétique.pdf"
    with fitz.open() as document:
        for _ in range(2):
            page = document.new_page(width=400, height=400)
            page.insert_text((40, 110), SECRET)
            page.insert_text((40, 220), "PUBLIC_NEIGHBOR")
        document.save(path)
    original = path.read_bytes()
    plan = json.dumps(
        {
            "pages": [{"sourcePageIndex": 0}, {"sourcePageIndex": 1, "rotation": 90}],
            "redactions": [zone(), zone(page=2)],
            "saveToOutputDir": True,
        }
    )
    for _ in range(3):
        response = asyncio.run(
            main.export_organize_pdf(
                plan=plan,
                file=UploadFile(io.BytesIO(path.read_bytes()), filename=path.name),
            )
        )
        assert response.headers["x-pdf-secure-redaction"] == "verified"
        assert response.headers["x-pdf-output-status"] == "saved"
    copies = list(main.OUTPUT_DIR.glob("*.pdf"))
    assert len(copies) == 3
    for copy in copies:
        assert_no_secret(copy.read_bytes())
        reader = PdfReader(copy, strict=True)
        for page in reader.pages:
            assert not page.extract_text()
            assert "/Font" not in page["/Resources"]
    assert path.read_bytes() == original
    assert not list(main.OUTPUT_DIR.glob("*.tmp"))
    impossible_directory = tmp_path / "file-as-output-directory"
    impossible_directory.write_bytes(b"existing file")
    monkeypatch.setattr(main, "OUTPUT_DIR", impossible_directory)
    response = asyncio.run(
        main.export_organize_pdf(
            plan=plan,
            file=UploadFile(io.BytesIO(original), filename=path.name),
        )
    )
    assert response.headers["x-pdf-output-status"] == "warning"
    assert_no_secret(response.body)
    assert impossible_directory.read_bytes() == b"existing file"
    assert path.read_bytes() == original


def test_prior_incremental_revisions_not_recoverable(tmp_path):
    path = tmp_path / "synthetic.pdf"
    with fitz.open() as doc:
        doc.new_page(width=400, height=400).insert_text((40, 110), SECRET)
        doc.save(path, deflate=False)
    with fitz.open(path) as doc:
        doc[0].insert_text((40, 220), "PUBLIC_NEIGHBOR")
        doc.saveIncr()
    source = path.read_bytes()
    result = export(source, [zone()])
    assert_no_secret(result)
    assert result.count(b"%%EOF") == 1
    assert path.read_bytes() == source


@pytest.mark.parametrize("rect", [(0, 0, 0, 1), (1, 2, 0, 3), (0, 0, float("nan"), 3)])
def test_invalid_rect_rejected(rect):
    with pytest.raises(ValidationError):
        main.RedactionEdit.model_validate(zone(rect=rect))


def test_outside_page_and_missing_page_refused():
    with fitz.open() as doc:
        doc.new_page(width=400, height=400)
        source = doc.tobytes()
    for edit in [zone(rect=(-1, 0, 20, 30)), zone(page=2)]:
        with pytest.raises(HTTPException):
            export(source, [edit])


@pytest.mark.parametrize("size", [(400, 600), (600, 400)])
def test_portrait_landscape_multiline_and_invisible_ocr(size):
    width, height = size
    with fitz.open() as doc:
        page = doc.new_page(width=width, height=height)
        page.insert_text((40, 110), SECRET)
        page.insert_text((40, 125), SECRET, render_mode=3)  # Invisible OCR layer.
        page.insert_text((40, 220), "PUBLIC_NEIGHBOR")
        source = doc.tobytes()
    result = export(source, [zone(rect=(30, height - 140, 230, height - 90))])
    assert_no_secret(result)
    with fitz.open(stream=result) as doc, fitz.open(stream=source) as original:
        assert_preserved_area(original[0], doc[0], (35, 203, 160, 225))


def test_malformed_and_encrypted_sources_fail_with_readable_error():
    with pytest.raises(HTTPException) as malformed:
        main._check_redaction_source(b"not a PDF")
    assert malformed.value.status_code == 422
    with fitz.open() as doc:
        doc.new_page()
        source = doc.tobytes(
            encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="synthetic-password"
        )
    with pytest.raises(HTTPException) as encrypted:
        main._check_redaction_source(source)
    assert "chiffré" in encrypted.value.detail


def test_encoded_alternative_text_name_is_refused():
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        stream = page.get_contents()[0]
        doc.update_stream(
            stream,
            b"/Span << /Actual#54ext (SECRET_TEST_12345) >> BDC\n"
            + doc.xref_stream(stream)
            + b"\nEMC",
        )
        source = doc.tobytes()
    with pytest.raises(HTTPException):
        main._check_redaction_source(source)
    assert_no_secret(export(source, [zone()]))


def test_image_soft_mask_under_zone_is_replaced():
    pixels = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 100, 100), True)
    pixels.clear_with(255)
    pixels.set_alpha(bytes([128] * 10_000))
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.insert_image(page.rect, stream=pixels.tobytes("png"))
        source = doc.tobytes()
    with fitz.open(stream=export(source, [zone()])) as copy:
        assert image_samples(copy[0]).pixel(150, 300) == (0, 0, 0)


def test_annotation_objects_are_removed_and_other_appearances_remain():
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        private = page.add_text_annot((40, 100), SECRET)
        private.set_popup(fitz.Rect(100, 80, 220, 150))
        page.add_text_annot((40, 220), "PUBLIC_NOTE")
        source = doc.tobytes()
    output = export(source, [zone()])
    with fitz.open(stream=output, filetype="pdf") as doc:
        page = doc[0]
        assert SECRET not in page.get_text()
        assert not list(page.annots())
        with fitz.open(stream=source) as original:
            assert_preserved_area(original[0], page, (40, 220, 60, 240))
        for xref in range(1, doc.xref_length()):
            assert SECRET not in doc.xref_object(xref)
            if doc.xref_is_stream(xref):
                assert (
                    SECRET.encode().hex().encode() not in doc.xref_stream(xref).lower()
                )


@pytest.mark.parametrize(
    "stream_suffix",
    [
        b"\n% producer comment: BDC /ActualText\n",
        b"\nBT /helv 10 Tf 40 130 Td (PUBLIC BDC /ActualText) Tj ET\n",
    ],
)
def test_biffage_ignores_marker_spelling_in_comments_and_text(stream_suffix):
    with fitz.open() as document:
        page = document.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        page.insert_text((40, 220), "PUBLIC_NEIGHBOR")
        xref = page.get_contents()[0]
        document.update_stream(xref, document.xref_stream(xref) + stream_suffix)
        source = document.tobytes()

    response = asyncio.run(
        main.export_organize_pdf(
            plan=json.dumps(
                {"pages": [{"sourcePageIndex": 0}], "redactions": [zone()]}
            ),
            file=UploadFile(io.BytesIO(source), filename="synthetic.pdf"),
        )
    )
    assert response.status_code == 200
    assert_no_secret(response.body)
    with (
        fitz.open(stream=response.body) as document,
        fitz.open(stream=source) as original,
    ):
        assert_preserved_area(original[0], document[0], (35, 202, 180, 226))


def test_reordered_multi_source_plan_masks_all_copies_of_the_target_page():
    with fitz.open() as first, fitz.open() as second:
        first.new_page(width=400, height=400).insert_text((40, 110), SECRET)
        page = second.new_page(width=500, height=350)
        page.draw_rect((30, 95, 220, 140), color=None, fill=(0, 0, 1))
        sources = {"first": first.tobytes(), "second": second.tobytes()}
    plan = main.OrganizeExportPlan.model_validate(
        {
            "pages": [
                {"sourceDocumentId": "second", "sourcePageIndex": 0, "rotation": 90},
                {"sourceDocumentId": "first", "sourcePageIndex": 0, "rotation": 180},
                {"sourceDocumentId": "first", "sourcePageIndex": 0},
            ],
            "redactions": [{**zone(), "sourceDocumentId": "first"}],
        }
    )
    output = main.export_organized_pdf(sources, plan)
    assert_no_secret(output)
    with fitz.open(stream=output) as document:
        assert [page.rotation for page in document] == [90, 180, 0]
        assert document[0].rect == fitz.Rect(0, 0, 350, 500)
        assert image_samples(document[0]).pixel(150, 300) == (0, 0, 255)
        assert all(
            image_samples(page).pixel(150, 300) == (0, 0, 0) for page in document[1:]
        )


def test_encrypted_copy_keeps_masked_pixels_with_small_profile():
    with fitz.open() as document:
        page = document.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        source = document.tobytes()
    output = export(
        source,
        [zone()],
        exportOptions={"quality": "small", "openPassword": "synthetic-password"},
    )
    with fitz.open(stream=output) as document:
        assert document.is_encrypted
        assert document.authenticate("synthetic-password")
        assert not document[0].get_text()
        image = image_samples(document[0])
        assert image.width == 556
        assert image.pixel(75, 150) == (0, 0, 0)


@pytest.mark.parametrize("scanned", [False, True], ids=["tagged-text", "scan"])
def test_secure_profiles_reduce_size_and_remove_sensitive_pixels(tmp_path, scanned):
    with fitz.open() as visual:
        page = visual.new_page(width=400, height=400)
        page.insert_text((40, 110), SECRET)
        page.draw_rect((25, 205, 200, 240), color=None, fill=(0, 0, 1))
        texture = random.Random(41).randbytes(480 * 160 * 3)
        image = fitz.Pixmap(fitz.csRGB, 480, 160, texture, False)
        page.insert_image(fitz.Rect(20, 260, 380, 380), pixmap=image)
        if scanned:
            with fitz.open() as scan:
                scan.new_page(width=400, height=400).insert_image(
                    page.rect, pixmap=page.get_pixmap(dpi=250)
                )
                source = scan.tobytes()
        else:
            xref = page.get_contents()[0]
            visual.update_stream(
                xref,
                b"/Span << /ActualText (SYNTHETIC_ALT_WITNESS) >> BDC\n"
                + visual.xref_stream(xref)
                + b"\nEMC",
            )
            source = visual.tobytes()

    sizes = []
    for quality, dpi in (("maximum", 200), ("balanced", 180), ("small", 100)):
        result = export(source, [zone()], exportOptions={"quality": quality})
        path = tmp_path / f"{quality}.pdf"
        path.write_bytes(result)
        sizes.append(path.stat().st_size)
        assert_no_secret(path.read_bytes())
        reader = PdfReader(path, strict=True)
        assert "/Prev" not in reader.trailer
        assert set(reader.root_object) == {"/Type", "/Pages"}
        [page] = reader.pages
        assert not page.extract_text()
        [image_ref] = page["/Resources"]["/XObject"].values()
        assert image_ref.get_object()["/Filter"] in {"/FlateDecode", "/DCTDecode"}
        if quality == "maximum":
            assert image_ref.get_object()["/Filter"] == "/FlateDecode"
        assert b"SYNTHETIC_ALT_WITNESS" not in result
        with fitz.open(path) as output:
            pixels = image_samples(output[0])
            assert (pixels.width, pixels.height) == (math.ceil(400 * dpi / 72),) * 2
            left, top = math.floor(30 * dpi / 72), math.floor(90 * dpi / 72)
            right, bottom = math.ceil(210 * dpi / 72), math.ceil(140 * dpi / 72)
            samples = pixels.samples
            # DCT can soften edges. The interior should remain black.
            assert all(
                max(
                    samples[
                        3 * (y * pixels.width + left + 10) : 3
                        * (y * pixels.width + right - 10)
                    ]
                )
                <= 3
                for y in range(top + 10, bottom - 10)
            )
            witness = pixels.pixel(int(60 * dpi / 72), int(225 * dpi / 72))
            assert witness == pytest.approx((0, 0, 255), abs=4)
    assert sizes[0] > sizes[1] > sizes[2]


@pytest.mark.parametrize("quality", ["maximum", "balanced", "small"])
def test_profile_output_image_is_independent_of_content_under_mask(quality):
    def source_with_patch(color):
        with fitz.open() as doc:
            page = doc.new_page(width=400, height=400)
            texture = random.Random(12).randbytes(400 * 400 * 3)
            image = fitz.Pixmap(fitz.csRGB, 400, 400, texture, False)
            page.insert_image(page.rect, pixmap=image)
            page.draw_rect((60, 103, 155, 125), fill=color, color=None)
            return doc.tobytes()

    images = []
    for color in ((1, 0, 0), (0, 1, 0)):
        result = export(
            source_with_patch(color), [zone()], exportOptions={"quality": quality}
        )
        with fitz.open(stream=result) as flattened:
            [image] = flattened[0].get_images()
            images.append(flattened.xref_stream_raw(image[0]))
    assert images[0] == images[1]
