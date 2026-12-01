import asyncio
import io
import json

import fitz
import pytest
from fastapi import HTTPException, UploadFile
from pypdf import PdfReader

from app import main
from app.redaction_forms import DPI

ALTERNATE = b"ALT_MARQUEUR_SYNTHETIQUE"


def tagged_pdf(*, blocker: str | None = None) -> bytes:
    with fitz.open() as document:
        page = document.new_page(width=400, height=360)
        page.insert_text((40, 100), "CIBLE SYNTHETIQUE")
        stream = page.get_contents()[0]
        document.update_stream(
            stream,
            b"/Artifact << /O /Layout >> BDC EMC\n"
            b"/Span << /ActualText ("
            + ALTERNATE
            + b") >> BDC\n"
            + document.xref_stream(stream)
            + b"\nEMC",
        )
        page.draw_rect((25, 165, 100, 235), color=None, fill=(0, 0, 1))
        page.set_cropbox(fitz.Rect(20, 20, 380, 340))
        page.set_rotation(90)
        structure = document.get_new_xref()
        document.update_object(
            structure, f"<< /Type /StructTreeRoot /ActualText ({ALTERNATE.decode()}) >>"
        )
        document.xref_set_key(
            document.pdf_catalog(), "StructTreeRoot", f"{structure} 0 R"
        )
        if blocker == "layer":
            ocg = document.add_ocg("Hidden synthetic layer", on=False)
            page.insert_text((40, 100), "HIDDEN", oc=ocg)
            page.draw_rect((30, 250, 55, 285), fill=(0, 1, 1), color=None, oc=ocg)
            visible = document.add_ocg("Visible synthetic layer", on=True)
            page.draw_rect((80, 250, 120, 285), fill=(1, 0, 0), color=None, oc=visible)
        elif blocker == "layer_marker":
            document.update_stream(
                stream, document.xref_stream(stream) + b"\n/O#43 /Example BDC EMC"
            )
        elif blocker == "attachment":
            document.embfile_add("example.txt", b"alternate")
        document.new_page(width=300, height=300).insert_text((50, 80), "PAGE TEMOIN")
        return document.tobytes()


def export(source, *, extra=None):
    return asyncio.run(
        main.export_organize_pdf(
            plan=json.dumps(
                {
                    "pages": [{"sourcePageIndex": 0}, {"sourcePageIndex": 1}],
                    "redactions": [
                        {
                            "id": "test",
                            "type": "redaction",
                            "page": 1,
                            "rect": {"x0": 30, "y0": 250, "x1": 155, "y1": 285},
                        }
                    ],
                    "saveToOutputDir": True,
                    **(extra or {}),
                }
            ),
            file=UploadFile(io.BytesIO(source), filename="synthetic.pdf"),
        )
    )


@pytest.mark.parametrize("rich_object", [None, "layer", "attachment"])
def test_tagged_documents_automatically_use_only_verified_pixels(
    tmp_path,
    monkeypatch,
    rich_object,
):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    source = tagged_pdf(blocker=rich_object)
    with pytest.raises(HTTPException):
        main._check_redaction_source(source)

    response = export(source)
    assert response.headers["x-pdf-secure-redaction"] == "verified"
    assert response.headers["x-pdf-redaction-mode"] == "flattened"
    assert response.headers["x-pdf-output-status"] == "saved"
    output = next(tmp_path.glob("*.pdf"))
    assert output.read_bytes() == response.body
    reader = PdfReader(output, strict=True)
    assert all(
        key not in reader.trailer["/Root"]
        for key in ("/StructTreeRoot", "/OCProperties", "/Names")
    )
    assert "/Prev" not in reader.trailer
    assert not any(page.extract_text() for page in reader.pages)

    with (
        fitz.open(stream=source, filetype="pdf") as original,
        fitz.open(output) as copy,
    ):
        assert len(copy) == len(original) == 2
        assert copy[0].rect == original[0].rect
        assert copy[0].rotation == 90
        assert not copy[0].get_fonts()
        for xref in range(1, copy.xref_length()):
            assert "/ActualText" not in copy.xref_object(xref)
            if copy.xref_is_stream(xref):
                assert ALTERNATE not in copy.xref_stream(xref)
        target = fitz.Pixmap(copy, copy[0].get_images()[0][0])
        original[0].set_rotation(0)
        reference = original[0].get_pixmap(dpi=DPI, colorspace=fitz.csRGB)
        scale = DPI / 72
        assert target.pixel(int(50 * scale), int(80 * scale)) == (0, 0, 0)
        assert target.pixel(int(50 * scale), int(170 * scale)) == (0, 0, 255)
        if rich_object == "layer":
            assert target.pixel(int(20 * scale), int(285 * scale)) == (255, 255, 255)
            assert target.pixel(int(80 * scale), int(285 * scale)) == (255, 0, 0)
        # An untouched page keeps the original samples even though it has no text layer.
        untouched = fitz.Pixmap(copy, copy[1].get_images()[0][0])
        assert untouched.samples == original[1].get_pixmap(dpi=DPI).samples
        assert target.samples != reference.samples


def test_unconfigured_layer_is_refused_without_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    with pytest.raises(HTTPException, match="calques sans configuration vérifiable"):
        export(tagged_pdf(blocker="layer_marker"))
    assert not list(tmp_path.iterdir())


def test_tagged_copy_follows_page_selection(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    response = export(tagged_pdf(), extra={"pages": [{"sourcePageIndex": 0}]})
    assert len(PdfReader(io.BytesIO(response.body)).pages) == 1


def test_reordered_layers_are_refused_without_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    with pytest.raises(HTTPException, match="ordre source"):
        export(
            tagged_pdf(blocker="layer"),
            extra={
                "pages": [{"sourcePageIndex": 1}, {"sourcePageIndex": 0}],
            },
        )
    assert not list(tmp_path.iterdir())
