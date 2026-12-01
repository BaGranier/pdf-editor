from __future__ import annotations

import base64
import binascii
import hashlib
import io
import json
import logging
import math
import re
import os
import sys
import tempfile
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import quote

import fitz
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import (
    BaseModel,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from pypdf.generic import NameObject, NumberObject

from app.pdf_links import PdfEditRect, PdfLinkEdit, apply_pdf_links
from app.image_dimensions import raster_dimensions
from app.image_documents import make_png_mask_portable, router as image_documents_router
from app.stamp_layout import layout_stamp
from app.watermark_tiling import layout_watermark_tiles
from app.stamp_font_metrics import write_stamp_unicode_map
from app.redaction_index import (
    index_batches,
    recognize_bundled_pages,
    recognize_page,
    redaction_languages,
    text_lines,
    use_batched_ocr,
    without_text_overlap,
)
from app.redaction_forms import (
    DPI,
    MAX_PAGE_PIXELS,
    MAX_TOTAL_PIXELS,
    alternative_content_marker,
    export_tagged_image_copy,
    has_optional_content_marker,
    intersects_form,
    rasterize_page,
    related_raster_pages,
    stream_digest,
)
from app.redaction_geometry import ResolveMatches, resolve_matches
from app.export_options import ExportOptions, finalize_export
from app.conversion import router as conversion_router
from app.conversion.errors import ConversionError
from app.ocr import OcrError, router as ocr_router
from app.passwords import router as password_router


class HealthResponse(BaseModel):
    status: Literal["ok"]


class OrganizeExportPage(BaseModel):
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    source_page_index: int = Field(alias="sourcePageIndex", ge=0)
    rotation: int = 0

    @field_validator("rotation")
    @classmethod
    def normalize_rotation(cls, value: int) -> int:
        if value % 90 != 0:
            raise ValueError("La rotation doit être un multiple de 90 degrés.")

        return value % 360


class PdfEditPoint(BaseModel):
    x: float = Field(allow_inf_nan=False)
    y: float = Field(allow_inf_nan=False)


class AddTextStyle(BaseModel):
    font_family: str = Field(alias="fontFamily", min_length=1, max_length=200)
    font_ref: str | None = Field(default=None, alias="fontRef", max_length=200)
    font_size: float = Field(alias="fontSize", ge=6, le=144, allow_inf_nan=False)
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    bold: bool = False
    font_style: Literal["normal", "italic"] = Field(default="normal", alias="fontStyle")


class AddTextEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["add_text"]
    source_document_id: str | None = Field(
        default=None,
        alias="sourceDocumentId",
    )
    page: int = Field(ge=1)
    rect: PdfEditRect
    text: str = Field(max_length=10_000)
    style: AddTextStyle
    order: int = Field(default=0, ge=0)


class NativeTextSource(BaseModel):
    source_id: str = Field(alias="sourceId", min_length=1, max_length=200)
    source_text: str = Field(alias="sourceText", max_length=10_000)
    source_bbox: PdfEditRect = Field(alias="sourceBBox")
    source_origin: PdfEditPoint = Field(alias="sourceOrigin")
    source_font_name: str | None = Field(
        default=None, alias="sourceFontName", max_length=200
    )
    source_font_resource_id: str | None = Field(
        default=None, alias="sourceFontResourceId", max_length=50
    )
    source_font_size: float = Field(alias="sourceFontSize", gt=0, le=1000)
    source_color: str = Field(alias="sourceColor", pattern=r"^#[0-9A-Fa-f]{6}$")
    source_rotation: Literal[0, 90, 180, 270] = Field(alias="sourceRotation")
    source_fingerprint: str = Field(
        alias="sourceFingerprint", pattern=r"^[0-9a-f]{64}$"
    )
    editable: bool = True
    limitation: str | None = None
    limitation_message: str | None = Field(default=None, alias="limitationMessage")


class NativeTextEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["native_text"]
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    page: int = Field(ge=1)
    rect: PdfEditRect
    source: NativeTextSource
    text: str = Field(max_length=10_000)
    style: AddTextStyle
    order: int = Field(default=0, ge=0)


class FontResourcePayload(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    format: Literal["ttf", "otf"]
    file_name: str = Field(alias="fileName", min_length=1, max_length=255)
    data_url: str = Field(alias="dataUrl", min_length=1, max_length=28_000_000)


class NativeTextPreviewPlan(BaseModel):
    page_index: int = Field(alias="pageIndex", ge=0)
    rotation: Literal[0, 90, 180, 270] = 0
    edits: list[NativeTextEdit] = Field(min_length=1, max_length=100)
    font_resources: list[FontResourcePayload] = Field(
        default_factory=list, alias="fontResources"
    )


class NativeTextFontValidationPlan(BaseModel):
    """A non-persistent check of the exact native-text export insertion path."""

    page_index: int = Field(alias="pageIndex", ge=0)
    edit: NativeTextEdit
    font_resources: list[FontResourcePayload] = Field(
        default_factory=list, alias="fontResources"
    )


class SignatureImagePayload(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    mime_type: Literal["image/png", "image/jpeg"] = Field(alias="mimeType")
    data_url: str = Field(default="", alias="dataUrl", max_length=45_000_000)
    width: int = Field(gt=0, le=20_000)
    height: int = Field(gt=0, le=20_000)


class SignatureEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["signature"]
    source_document_id: str | None = Field(
        default=None,
        alias="sourceDocumentId",
    )
    page: int = Field(ge=1)
    rect: PdfEditRect
    image_id: str = Field(alias="imageId", min_length=1, max_length=200)
    order: int = Field(default=0, ge=0)


class ImageCrop(BaseModel):
    x: float = Field(ge=0, le=1, allow_inf_nan=False)
    y: float = Field(ge=0, le=1, allow_inf_nan=False)
    width: float = Field(gt=0, le=1, allow_inf_nan=False)
    height: float = Field(gt=0, le=1, allow_inf_nan=False)

    @model_validator(mode="after")
    def within_source(self) -> "ImageCrop":
        if self.x + self.width > 1 + 1e-8 or self.y + self.height > 1 + 1e-8:
            raise ValueError("Crop exceeds source image")
        return self


class ImageEdit(SignatureEdit):
    type: Literal["image"]
    crop: ImageCrop | None = None
    aspect_locked: bool | None = Field(default=None, alias="aspectLocked")


class ShapeStyle(BaseModel):
    stroke_color: str = Field(alias="strokeColor", pattern=r"^#[0-9A-Fa-f]{6}$")
    stroke_width: float = Field(
        alias="strokeWidth",
        ge=0.5,
        le=50,
        allow_inf_nan=False,
    )
    fill_color: str | None = Field(
        default=None,
        alias="fillColor",
        pattern=r"^#[0-9A-Fa-f]{6}$",
    )
    opacity: float = Field(default=1, ge=0, le=1, allow_inf_nan=False)


class ShapeEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["shape"]
    line_style: Literal["line", "arrow"] = Field(default="line", alias="lineStyle")
    start: PdfEditPoint | None = None
    end: PdfEditPoint | None = None
    shape_type: Literal["rectangle", "square", "ellipse", "circle", "line"] = Field(
        alias="shapeType"
    )
    source_document_id: str | None = Field(
        default=None,
        alias="sourceDocumentId",
    )
    page: int = Field(ge=1)
    rect: PdfEditRect
    style: ShapeStyle
    order: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_geometry(self) -> "ShapeEdit":
        if self.shape_type in {"square", "circle"} and not math.isclose(
            self.rect.x1 - self.rect.x0, self.rect.y1 - self.rect.y0, abs_tol=0.01
        ):
            raise ValueError("La forme doit conserver un ratio 1:1.")
        if (self.start is None) != (self.end is None):
            raise ValueError("Les deux extrémités du trait sont requises.")
        return self


class FreehandPoint(BaseModel):
    x: float = Field(allow_inf_nan=False)
    y: float = Field(allow_inf_nan=False)


class FreehandStyle(BaseModel):
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    stroke_width: float = Field(alias="strokeWidth", ge=0.5, le=50)
    opacity: float = Field(default=1, ge=0, le=1, allow_inf_nan=False)


class FreehandEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["freehand"]
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    page: int = Field(ge=1)
    rect: PdfEditRect
    points: list[FreehandPoint] = Field(min_length=2, max_length=10_000)
    style: FreehandStyle
    order: int = Field(default=0, ge=0)


class TextMarkupEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["text_markup"]
    kind: Literal["highlight", "underline", "strikeout"]
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    page: int = Field(ge=1)
    rect: PdfEditRect
    rects: list[PdfEditRect] = Field(min_length=1, max_length=500)
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    order: int = Field(default=0, ge=0)


class PdfCommentEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["comment"]
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    page: int = Field(ge=1)
    rect: PdfEditRect
    comment_type: Literal["text"] = Field(default="text", alias="commentType")
    rects: list[PdfEditRect] = Field(default_factory=list, max_length=500)
    content: str = Field(min_length=1, max_length=10_000)
    author: str | None = Field(default=None, max_length=200)
    created_at: str | None = Field(default=None, alias="createdAt")
    modified_at: str | None = Field(default=None, alias="modifiedAt")
    source: Literal["local"] = "local"
    order: int = Field(default=0, ge=0)


class PdfAnnotationResponse(BaseModel):
    id: str
    page_index: int = Field(alias="pageIndex")
    type: str
    rect: PdfEditRect
    content: str = ""
    appearance_hidden: bool = Field(default=False, alias="appearanceHidden")
    rects: list[PdfEditRect] | None = None
    author: str | None = None
    created_at: str | None = Field(default=None, alias="createdAt")
    modified_at: str | None = Field(default=None, alias="modifiedAt")


class PdfFormFieldResponse(BaseModel):
    id: str
    page_index: int = Field(alias="pageIndex")
    name: str
    field_type: Literal["text", "checkbox", "radio", "combo", "list", "unsupported"] = (
        Field(alias="fieldType")
    )
    value: str | list[str] = ""
    rect: PdfEditRect
    read_only: bool = Field(alias="readOnly")
    required: bool = False
    multiline: bool = False
    editable: bool = False
    options: list[str] = Field(default_factory=list)
    button_value: str | None = Field(default=None, alias="buttonValue")


class PdfFormValue(BaseModel):
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    page: int = Field(ge=1)
    field_name: str = Field(alias="fieldName", min_length=1, max_length=500)
    value: str | list[str]


class PdfFormLock(BaseModel):
    """A document-scoped request to set the standard AcroForm ReadOnly flag."""

    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    locked: bool = True


class WatermarkTile(BaseModel):
    horizontal_gap_pt: float = Field(
        default=48, alias="horizontalGapPt", ge=8, le=720, allow_inf_nan=False
    )
    vertical_gap_pt: float = Field(
        default=64, alias="verticalGapPt", ge=8, le=720, allow_inf_nan=False
    )
    offset_x_pt: float = Field(
        default=0, alias="offsetXPt", ge=-720, le=720, allow_inf_nan=False
    )
    offset_y_pt: float = Field(
        default=0, alias="offsetYPt", ge=-720, le=720, allow_inf_nan=False
    )


class StampEdit(BaseModel):
    watermark_mode: Literal["single", "tiled"] = Field(
        default="single", alias="watermarkMode"
    )
    tile: WatermarkTile = Field(default_factory=WatermarkTile)
    purpose: Literal["watermark"] | None = None
    group_id: str | None = Field(
        default=None, alias="groupId", min_length=1, max_length=200
    )
    watermark_scale: float = Field(
        default=0.9, alias="watermarkScale", ge=0.1, le=1, allow_inf_nan=False
    )
    offset_x: float = Field(
        default=0, alias="offsetX", ge=-0.4, le=0.4, allow_inf_nan=False
    )
    offset_y: float = Field(
        default=0, alias="offsetY", ge=-0.4, le=0.4, allow_inf_nan=False
    )
    layout_version: Literal[2] | None = Field(default=None, alias="layoutVersion")
    font_size_mode: Literal["fit", "manual"] = Field(
        default="manual", alias="fontSizeMode"
    )
    linked_colors: bool = Field(default=True, alias="linkedColors")
    text_color: str | None = Field(
        default=None, alias="textColor", pattern=r"^#[0-9A-Fa-f]{6}$"
    )
    border_color: str | None = Field(
        default=None, alias="borderColor", pattern=r"^#[0-9A-Fa-f]{6}$"
    )
    fill_color: str | None = Field(
        default=None, alias="fillColor", pattern=r"^#[0-9A-Fa-f]{6}$"
    )
    text_opacity: float = Field(
        default=1, alias="textOpacity", ge=0, le=1, allow_inf_nan=False
    )
    border_opacity: float = Field(
        default=1, alias="borderOpacity", ge=0, le=1, allow_inf_nan=False
    )
    fill_opacity: float = Field(
        default=0, alias="fillOpacity", ge=0, le=1, allow_inf_nan=False
    )
    border_width: float = Field(
        default=2, alias="borderWidth", ge=0, le=12, allow_inf_nan=False
    )
    padding_ratio: float = Field(
        default=0.1, alias="paddingRatio", ge=0, le=0.4, allow_inf_nan=False
    )
    align: Literal["left", "center", "right"] = "center"
    id: str = Field(min_length=1, max_length=200)
    type: Literal["stamp"]
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    page: int = Field(ge=1)
    rect: PdfEditRect
    text: str = Field(default="", max_length=200)
    image_id: str | None = Field(default=None, alias="imageId", max_length=200)
    font_family: Literal["Helvetica", "Times", "Courier"] = Field(
        default="Helvetica", alias="fontFamily"
    )
    font_size: float = Field(
        default=20, alias="fontSize", ge=6, le=144, allow_inf_nan=False
    )
    color: str = Field(default="#b91c1c", pattern=r"^#[0-9A-Fa-f]{6}$")
    opacity: float = Field(default=1, ge=0, le=1, allow_inf_nan=False)
    rotation: float = Field(default=0, ge=-180, le=180, allow_inf_nan=False)
    border: bool = True
    created_at: str | None = Field(default=None, alias="createdAt", max_length=40)
    order: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_content(self) -> "StampEdit":
        if self.watermark_mode == "tiled" and (
            self.purpose != "watermark" or self.font_size_mode != "manual"
        ):
            raise ValueError(
                "Un motif répété doit être un filigrane à taille manuelle."
            )
        if self.purpose == "watermark" and (
            self.layout_version != 2
            or self.image_id
            or self.border
            or self.fill_opacity != 0
            or self.align != "center"
        ):
            raise ValueError(
                "Un filigrane doit être un texte centré de style v2, sans cadre ni fond."
            )
        if not self.image_id and not self.text.strip():
            raise ValueError("Le tampon doit contenir un texte ou une image.")
        try:
            self.text.encode("latin-1")
            if any(
                ord(char) < 32 and char != "\n" or 127 <= ord(char) < 160
                for char in self.text
            ):
                raise UnicodeEncodeError(
                    "latin-1", self.text, 0, len(self.text), "control character"
                )
        except UnicodeEncodeError as error:
            raise ValueError(
                "Tampon : seuls les caractères Latin-1 des polices standard sont pris en charge (sans € ni Œ)."
            ) from error
        return self


def _insert_stamp(
    page: fitz.Page, rect: fitz.Rect, edit: StampEdit, images: dict[str, bytes]
) -> None:
    """Vector text / embedded local bitmap, painted page content (also printable)."""
    with fitz.open() as stamp:
        canvas = stamp.new_page(width=rect.width, height=rect.height)
        color = _parse_hex_color(edit.color)
        modern = edit.layout_version == 2 and not edit.image_id
        if edit.image_id:
            if edit.image_id not in images:
                raise HTTPException(
                    status_code=422, detail="Image du tampon indisponible."
                )
            canvas.insert_image(
                canvas.rect, stream=images[edit.image_id], keep_proportion=False
            )
        elif edit.layout_version == 2:
            font_ref = {
                "Helvetica": "bundled:noto-sans:400:normal",
                "Times": "bundled:liberation-serif:400:normal",
                "Courier": "bundled:liberation-mono:400:normal",
            }[edit.font_family]
            fontname = _resolve_insert_font(
                canvas,
                AddTextStyle(
                    fontFamily=edit.font_family,
                    fontRef=font_ref,
                    fontSize=20,
                    color=edit.color,
                ),
                edit.text,
                {},
            )
            metrics = fitz.Font(
                fontfile=str(BUNDLED_FONT_DIR / BUNDLED_FONT_FILES[font_ref])
            )
            if edit.purpose == "watermark" and edit.watermark_mode == "tiled":
                size = edit.font_size
                _, lines = layout_watermark_tiles(
                    edit.text,
                    metrics,
                    rect.width,
                    rect.height,
                    size,
                    edit.rotation,
                    edit.tile.horizontal_gap_pt,
                    edit.tile.vertical_gap_pt,
                    edit.tile.offset_x_pt,
                    edit.tile.offset_y_pt,
                )
            else:
                size, lines = layout_stamp(
                    edit.text,
                    metrics,
                    rect.width,
                    rect.height,
                    edit.font_size,
                    edit.font_size_mode,
                    edit.padding_ratio,
                    edit.border_width if edit.border else 0,
                    edit.align,
                    rotation=edit.rotation if edit.purpose == "watermark" else 0,
                    scale=edit.watermark_scale if edit.purpose == "watermark" else 1,
                    offset_x=edit.offset_x if edit.purpose == "watermark" else 0,
                    offset_y=edit.offset_y if edit.purpose == "watermark" else 0,
                    watermark=edit.purpose == "watermark",
                )
            text_color = _parse_hex_color(
                edit.color if edit.linked_colors else edit.text_color or edit.color
            )
            if edit.fill_opacity > 0:
                canvas.draw_rect(
                    canvas.rect,
                    color=None,
                    fill=_parse_hex_color(
                        edit.color
                        if edit.linked_colors
                        else edit.fill_color or edit.color
                    ),
                    fill_opacity=edit.fill_opacity * edit.opacity,
                )
            text_shape = (
                canvas.new_shape() if edit.watermark_mode == "tiled" else canvas
            )
            for line, x, y in lines:
                if line:
                    text_shape.insert_text(
                        (x, y),
                        line,
                        fontname=fontname,
                        fontsize=size,
                        color=text_color,
                        fill_opacity=edit.text_opacity * edit.opacity,
                    )
            if edit.watermark_mode == "tiled":
                text_shape.commit()
        else:
            font = {"Helvetica": "hebo", "Times": "tibo", "Courier": "cobo"}[
                edit.font_family
            ]
            metrics = fitz.Font(font)
            lines = edit.text.split("\n")
            for index, line in enumerate(lines):
                length = fitz.get_text_length(
                    line, fontname=font, fontsize=edit.font_size
                )
                baseline = (
                    8 + edit.font_size * metrics.ascender + index * edit.font_size * 1.4
                )
                if (
                    length > rect.width - 16
                    or baseline - metrics.descender * edit.font_size > rect.height - 8
                ):
                    raise HTTPException(
                        status_code=422,
                        detail="Le texte du tampon dépasse son cadre. Agrandissez le tampon ou réduisez sa police.",
                    )
                x = (
                    8
                    if edit.align == "left"
                    else rect.width - 8 - length
                    if edit.align == "right"
                    else rect.width / 2 - length / 2
                )
                canvas.insert_text(
                    (x, baseline),
                    line,
                    fontname=font,
                    fontsize=edit.font_size,
                    color=color,
                )
        if edit.border:
            canvas.draw_rect(
                canvas.rect + (1, 1, -1, -1),
                color=_parse_hex_color(
                    edit.color
                    if edit.linked_colors
                    else edit.border_color or edit.color
                )
                if modern
                else color,
                width=edit.border_width if modern else 2,
                stroke_opacity=edit.border_opacity * edit.opacity if modern else 1,
            )
        if edit.purpose == "watermark" and edit.rotation:
            canvas.clean_contents()
            angle = math.radians(-edit.rotation)
            a, b, c, d = (
                math.cos(angle),
                math.sin(angle),
                -math.sin(angle),
                math.cos(angle),
            )
            cx, cy = (
                rect.width
                * (0.5 + (edit.offset_x if edit.watermark_mode == "single" else 0)),
                rect.height
                * (0.5 - (edit.offset_y if edit.watermark_mode == "single" else 0)),
            )
            e, f = cx - a * cx - c * cy, cy - b * cx - d * cy
            stream = canvas.get_contents()[0]
            matrix = f"q {a} {b} {c} {d} {e} {f} cm\n".encode()
            stamp.update_stream(stream, matrix + stamp.xref_stream(stream) + b"\nQ")
        if edit.opacity != 1 and not modern:
            canvas.clean_contents()
            state = stamp.get_new_xref()
            stamp.update_object(
                state, f"<< /Type /ExtGState /ca {edit.opacity} /CA {edit.opacity} >>"
            )
            stamp.xref_set_key(
                canvas.xref, "Resources/ExtGState/StampOpacity", f"{state} 0 R"
            )
            stream = canvas.get_contents()[0]
            stamp.update_stream(
                stream, b"q /StampOpacity gs\n" + stamp.xref_stream(stream) + b"\nQ"
            )
        if modern:
            font_xref = next(
                (item[0] for item in canvas.get_fonts() if item[4] == fontname), None
            )
            if font_xref is None:
                raise ValueError("Stamp font resource unavailable")
            write_stamp_unicode_map(stamp, font_xref, metrics, edit.text)
            stamp.subset_fonts()
        page.show_pdf_page(
            rect,
            stamp,
            0,
            rotate=0 if edit.purpose == "watermark" else -edit.rotation,
            keep_proportion=True,
            overlay=True,
        )


class RedactionEdit(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: Literal["redaction"]
    source_document_id: str | None = Field(default=None, alias="sourceDocumentId")
    page: int = Field(ge=1)
    rect: PdfEditRect


class OrganizeExportPlan(BaseModel):
    schema_version: Literal[1, 2] = Field(default=1, alias="schemaVersion")
    export_options: ExportOptions | None = Field(default=None, alias="exportOptions")
    output_name: str | None = Field(default=None, alias="outputName")
    pages: list[OrganizeExportPage]
    edits: list[AddTextEdit] = Field(default_factory=list)
    native_text_edits: list[NativeTextEdit] = Field(
        default_factory=list, alias="nativeTextEdits"
    )
    font_resources: list[FontResourcePayload] = Field(
        default_factory=list, alias="fontResources"
    )
    signatures: list[SignatureEdit] = Field(default_factory=list)
    images: list[ImageEdit] = Field(default_factory=list)
    stamps: list[StampEdit] = Field(default_factory=list, max_length=2000)
    redactions: list[RedactionEdit] = Field(default_factory=list, max_length=2000)
    shapes: list[ShapeEdit] = Field(default_factory=list)
    freehands: list[FreehandEdit] = Field(default_factory=list)
    text_markups: list[TextMarkupEdit] = Field(
        default_factory=list, alias="textMarkups"
    )
    links: list[PdfLinkEdit] = Field(default_factory=list, max_length=5000)
    comments: list[PdfCommentEdit] = Field(default_factory=list)
    form_values: list[PdfFormValue] = Field(default_factory=list, alias="formValues")
    form_locks: list[PdfFormLock] = Field(default_factory=list, alias="formLocks")
    signature_images: list[SignatureImagePayload] = Field(
        default_factory=list,
        alias="signatureImages",
        max_length=128,
    )
    save_to_output_dir: bool = Field(default=False, alias="saveToOutputDir")


class ExportWarning(BaseModel):
    type: Literal["text_overflow"] = "text_overflow"
    edit_id: str = Field(alias="editId")
    page: int = Field(ge=1)
    rendering: Literal["expanded", "partial"]


class RasterizedRedactionWarning(BaseModel):
    type: Literal["redaction_rasterized"] = "redaction_rasterized"
    page: int = Field(ge=1)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
BUNDLED_FONT_DIR = (
    Path(sys._MEIPASS) / "fonts"
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")
    else PROJECT_ROOT / "apps" / "web" / "public" / "fonts"
)
FORBIDDEN_OUTPUT_NAME_CHARACTERS = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')
WINDOWS_RESERVED_OUTPUT_NAME = re.compile(
    r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?$",
    re.IGNORECASE,
)
logger = logging.getLogger(__name__)

app = FastAPI(title="PDF Engine MVP")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "tauri://localhost",
        "http://tauri.localhost",
        "https://tauri.localhost",
    ],
    allow_credentials=False,
    allow_methods=["POST"],
    allow_headers=["*"],
    expose_headers=[
        "Content-Disposition",
        "X-Pdf-Output-Status",
        "X-Pdf-Output-Warning",
        "X-Pdf-Export-Warnings",
        "X-Pdf-Secure-Redaction",
        "X-Pdf-Tagged-Image-Copy",
        "X-Conversion-Format",
        "X-Conversion-Duration-Ms",
        "X-Conversion-Input-Bytes",
        "X-Conversion-Output-Bytes",
        "X-Conversion-Ocr-Used",
        "X-Conversion-Pages",
        "X-Conversion-Warnings",
        "X-Conversion-Text-Layer",
        "X-Conversion-Docx-Mode",
        "X-Conversion-Stage",
    ],
)
app.include_router(image_documents_router)
app.include_router(ocr_router)
app.include_router(password_router)
app.include_router(conversion_router)


@app.exception_handler(OcrError)
async def handle_ocr_error(_: Request, error: OcrError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={"code": error.code, "message": error.message},
    )


@app.exception_handler(ConversionError)
async def handle_conversion_error(
    request: Request,
    error: ConversionError,
) -> JSONResponse:
    logger.warning(
        "Conversion failure path=%s stage=%s code=%s status=%s diagnostic=%s",
        request.url.path,
        error.stage or "unknown",
        error.code,
        error.status_code,
        error.diagnostic or "none",
    )
    content = {"code": error.code, "message": error.message}
    if error.stage is not None:
        content["stage"] = error.stage
    return JSONResponse(
        status_code=error.status_code,
        content=content,
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


def parse_organize_plan(serialized_plan: str) -> OrganizeExportPlan:
    try:
        return OrganizeExportPlan.model_validate_json(serialized_plan)
    except ValidationError as error:
        raise HTTPException(
            status_code=422,
            detail="Le plan d'organisation est invalide.",
        ) from error


def build_output_name(upload_name: str | None, requested_name: str | None) -> str:
    if requested_name is not None:
        if "/" in requested_name or "\\" in requested_name:
            raise HTTPException(
                status_code=422, detail="Le nom de sortie est invalide."
            )
        requested_stem = re.sub(r"(?:\.pdf)+$", "", requested_name, flags=re.IGNORECASE)
        stem = FORBIDDEN_OUTPUT_NAME_CHARACTERS.sub("-", requested_stem)
    else:
        stem = FORBIDDEN_OUTPUT_NAME_CHARACTERS.sub(
            "-", Path(upload_name or "document").stem
        )

    stem = stem.strip().rstrip(". ")
    if not stem:
        raise HTTPException(status_code=422, detail="Le nom de sortie est invalide.")
    if WINDOWS_RESERVED_OUTPUT_NAME.fullmatch(stem):
        stem = f"_{stem}"

    suffix = "" if requested_name is not None else "-modifie"
    return f"{stem}{suffix}.pdf"


def build_content_disposition(output_name: str) -> str:
    encoded_name = quote(output_name, safe="")
    if encoded_name == output_name:
        return f'attachment; filename="{output_name}"'

    ascii_name = (
        re.sub(r"[^A-Za-z0-9._ ()-]", "-", output_name).strip(". ") or "document.pdf"
    )
    return f'attachment; filename="{ascii_name}"; ' f"filename*=UTF-8''{encoded_name}"


def parse_document_ids(serialized_ids: str | None, file_count: int) -> list[str]:
    if serialized_ids is None:
        if file_count == 1:
            return ["active-document"]

        raise HTTPException(
            status_code=422,
            detail="Les identifiants des documents source sont requis.",
        )

    try:
        document_ids = json.loads(serialized_ids)
    except json.JSONDecodeError as error:
        raise HTTPException(
            status_code=422, detail="Les identifiants des documents sont invalides."
        ) from error

    if (
        not isinstance(document_ids, list)
        or len(document_ids) != file_count
        or not all(
            isinstance(document_id, str) and document_id for document_id in document_ids
        )
        or len(set(document_ids)) != len(document_ids)
    ):
        raise HTTPException(
            status_code=422, detail="Les identifiants des documents sont invalides."
        )

    return document_ids


def read_source_pdf(source: bytes) -> PdfReader:
    try:
        reader = PdfReader(io.BytesIO(source), strict=True)
    except (PdfReadError, ValueError) as error:
        raise HTTPException(
            status_code=400, detail="Un fichier fourni n'est pas un PDF valide."
        ) from error

    if reader.is_encrypted:
        raise HTTPException(
            status_code=400, detail="Les PDF protégés ne sont pas pris en charge."
        )

    return reader


FONT_NAMES: dict[tuple[str, bool], str] = {
    ("Helvetica", False): "helv",
    ("Helvetica", True): "hebo",
    ("Times", False): "tiro",
    ("Times", True): "tibo",
    ("Courier", False): "cour",
    ("Courier", True): "cobo",
}

FONT_STYLE_NAMES: dict[tuple[str, bool, str], str] = {
    ("Helvetica", False, "normal"): "helv",
    ("Helvetica", True, "normal"): "hebo",
    ("Helvetica", False, "italic"): "heit",
    ("Helvetica", True, "italic"): "hebi",
    ("Times", False, "normal"): "tiro",
    ("Times", True, "normal"): "tibo",
    ("Times", False, "italic"): "tiit",
    ("Times", True, "italic"): "tibi",
    ("Courier", False, "normal"): "cour",
    ("Courier", True, "normal"): "cobo",
    ("Courier", False, "italic"): "coit",
    ("Courier", True, "italic"): "cobi",
}

BUNDLED_FONT_FILES = {
    f"bundled:{slug}:400:normal": file_name
    for slug, file_name in (
        ("inter", "Inter-Regular.ttf"),
        ("roboto", "Roboto-Regular.ttf"),
        ("open-sans", "OpenSans-Regular.ttf"),
        ("lato", "Lato-Regular.ttf"),
        ("source-sans-3", "SourceSans3-Regular.otf"),
        ("noto-sans", "NotoSans-Regular.ttf"),
        ("montserrat", "Montserrat-Regular.ttf"),
        ("poppins", "Poppins-Regular.ttf"),
        ("ibm-plex-sans", "IBMPlexSans-Regular.ttf"),
        ("ubuntu", "Ubuntu-Regular.ttf"),
        ("noto-serif", "NotoSerif-Regular.ttf"),
        ("liberation-serif", "LiberationSerif-Regular.ttf"),
        ("dejavu-serif", "DejaVuSerif.ttf"),
        ("merriweather", "Merriweather-Regular.ttf"),
        ("playfair-display", "PlayfairDisplay-Regular.ttf"),
        ("ibm-plex-serif", "IBMPlexSerif-Regular.ttf"),
        ("liberation-mono", "LiberationMono-Regular.ttf"),
        ("dejavu-sans-mono", "DejaVuSansMono.ttf"),
        ("fira-mono", "FiraMono-Regular.ttf"),
        ("ibm-plex-mono", "IBMPlexMono-Regular.ttf"),
    )
}


def _resolve_source_document_id(
    source_document_id: str | None,
    readers: dict[str, PdfReader],
) -> str:
    if source_document_id is None and len(readers) == 1:
        return next(iter(readers))

    if source_document_id not in readers:
        raise HTTPException(
            status_code=422,
            detail=f"Le document source {source_document_id!r} est introuvable.",
        )
    return source_document_id


def _parse_hex_color(value: str) -> tuple[float, float, float]:
    return tuple(int(value[index : index + 2], 16) / 255 for index in (1, 3, 5))


def _rgb_hex(value: int) -> str:
    return f"#{value & 0xFFFFFF:06x}"


def _clean_font_name(value: str) -> str:
    return re.sub(r"^[A-Z]{6}\+", "", value)


def _font_lookup_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _clean_font_name(value).lower())


def _native_text_rotation(direction: tuple[float, float] | list[float]) -> int | None:
    angle = round(math.degrees(math.atan2(-direction[1], direction[0]))) % 360
    nearest = min(
        (0, 90, 180, 270),
        key=lambda candidate: abs(((angle - candidate + 180) % 360) - 180),
    )
    return nearest if abs(((angle - nearest + 180) % 360) - 180) <= 1 else None


def _native_text_fingerprint(
    page_index: int,
    block_index: int,
    line_index: int,
    span_index: int,
    text: str,
    bbox: fitz.Rect,
    font_name: str,
    font_size: float,
    rotation: int | None,
) -> str:
    payload = "|".join(
        [
            str(page_index),
            str(block_index),
            str(line_index),
            str(span_index),
            " ".join(text.split()),
            *(f"{value:.3f}" for value in (bbox.x0, bbox.y0, bbox.x1, bbox.y1)),
            font_name,
            f"{font_size:.3f}",
            str(rotation),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _page_font_resources(page: fitz.Page) -> dict[str, tuple[int, str, str]]:
    resources: dict[str, tuple[int, str, str]] = {}
    for font in page.get_fonts(full=True):
        xref, extension, _font_type, base_name, resource_name = font[:5]
        resources[_font_lookup_key(str(base_name))] = (
            int(xref),
            str(resource_name),
            str(extension),
        )
    return resources


def _iter_native_text_spans(page: fitz.Page, page_index: int):
    inverse = ~page.transformation_matrix
    resources = _page_font_resources(page)
    blocks = page.get_text("dict", flags=fitz.TEXTFLAGS_DICT)["blocks"]
    for block_index, block in enumerate(blocks):
        for line_index, line in enumerate(block.get("lines", [])):
            direction = line.get("dir", (1.0, 0.0))
            rotation = _native_text_rotation(direction)
            for span_index, span in enumerate(line.get("spans", [])):
                text = str(span.get("text", ""))
                if not text.strip():
                    continue
                page_bbox = fitz.Rect(span["bbox"])
                source_bbox = page_bbox * inverse
                source_origin = fitz.Point(span["origin"]) * inverse
                font_name = _clean_font_name(str(span.get("font") or ""))
                resource = resources.get(_font_lookup_key(font_name))
                char_flags = int(span.get("char_flags", 0))
                invisible = int(span.get("alpha", 255)) == 0 or not (
                    char_flags & (2**3 | 2**4)
                )
                writing_mode = int(line.get("wmode", 0))
                limitation = None
                limitation_message = None
                if invisible:
                    limitation = "invisible_text"
                    limitation_message = "Couche de texte invisible (OCR) : les pixels du scan ne seraient pas modifiés."
                elif writing_mode != 0:
                    limitation = "unsupported_writing_mode"
                    limitation_message = "Cette écriture verticale n'est pas encore exportable fidèlement."
                elif rotation is None:
                    limitation = "complex_transform"
                    limitation_message = "La transformation de ce texte est trop complexe pour une édition sûre."
                fingerprint = _native_text_fingerprint(
                    page_index,
                    block_index,
                    line_index,
                    span_index,
                    text,
                    page_bbox,
                    font_name,
                    float(span["size"]),
                    rotation,
                )
                yield {
                    "page": page_index + 1,
                    "rect": {
                        "x0": source_bbox.x0,
                        "y0": source_bbox.y0,
                        "x1": source_bbox.x1,
                        "y1": source_bbox.y1,
                    },
                    "sourceId": f"p{page_index}-b{block_index}-l{line_index}-s{span_index}",
                    "sourceText": text,
                    "sourceBBox": {
                        "x0": source_bbox.x0,
                        "y0": source_bbox.y0,
                        "x1": source_bbox.x1,
                        "y1": source_bbox.y1,
                    },
                    "sourceOrigin": {"x": source_origin.x, "y": source_origin.y},
                    "sourceFontName": font_name or None,
                    "sourceFontResourceId": str(resource[0])
                    if resource and resource[0] > 0 and resource[2] != "n/a"
                    else None,
                    "sourceFontSize": float(span["size"]),
                    "sourceColor": _rgb_hex(int(span.get("color", 0))),
                    "sourceRotation": rotation or 0,
                    "sourceFingerprint": fingerprint,
                    "editable": limitation is None,
                    "limitation": limitation,
                    "limitationMessage": limitation_message,
                    "fontWeight": 700
                    if int(span.get("flags", 0)) & fitz.TEXT_FONT_BOLD
                    else 400,
                    "fontStyle": "italic"
                    if int(span.get("flags", 0)) & fitz.TEXT_FONT_ITALIC
                    else "normal",
                }


@app.post("/pdf/native-text")
async def extract_native_text(
    file: Annotated[UploadFile, File(description="PDF source")],
    page_index: Annotated[int, Form(alias="pageIndex", ge=0)],
) -> dict[str, list[dict[str, object]]]:
    source = await file.read()
    if not source:
        raise HTTPException(status_code=400, detail="Le fichier PDF est vide.")
    try:
        with fitz.open(stream=source, filetype="pdf") as document:
            if document.needs_pass:
                raise HTTPException(
                    status_code=400,
                    detail="Les PDF protégés ne sont pas pris en charge.",
                )
            if page_index >= document.page_count:
                raise HTTPException(
                    status_code=422, detail="La page demandée est invalide."
                )
            return {
                "spans": list(_iter_native_text_spans(document[page_index], page_index))
            }
    except HTTPException:
        raise
    except (fitz.FileDataError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=422, detail="Le texte natif du PDF est illisible."
        ) from error


MAX_SIGNATURE_IMAGE_BYTES = 32 * 1024 * 1024  # 128 MiB encoded buffers / 4
MAX_IMAGE_SESSION_BYTES = 192 * 1024 * 1024
MAX_IMAGE_SESSION_RGBA_BYTES = 512 * 1024 * 1024
TEXTBOX_LINE_HEIGHT = 1.2
TEXTBOX_HEIGHT_MARGIN = 0.5


def _decode_signature_image(
    image: SignatureImagePayload, binary: bytes | None = None
) -> bytes:
    expected_prefix = f"data:{image.mime_type};base64,"
    if binary is None and not image.data_url.startswith(expected_prefix):
        raise HTTPException(
            status_code=422,
            detail=f"Les données de l'image de signature {image.id!r} sont invalides.",
        )

    try:
        decoded = (
            binary
            if binary is not None
            else base64.b64decode(
                image.data_url[len(expected_prefix) :],
                validate=True,
            )
        )
    except (binascii.Error, ValueError) as error:
        raise HTTPException(
            status_code=422,
            detail=f"Les données de l'image de signature {image.id!r} sont invalides.",
        ) from error

    if not decoded or len(decoded) > MAX_SIGNATURE_IMAGE_BYTES:
        raise HTTPException(
            status_code=422,
            detail=f"L'image de signature {image.id!r} dépasse la taille autorisée.",
        )
    is_valid_png = image.mime_type == "image/png" and decoded.startswith(
        b"\x89PNG\r\n\x1a\n"
    )
    is_valid_jpeg = (
        image.mime_type == "image/jpeg"
        and decoded.startswith(b"\xff\xd8")
        and decoded.endswith(b"\xff\xd9")
    )
    if not is_valid_png and not is_valid_jpeg:
        raise HTTPException(
            status_code=422,
            detail=f"Le format de l'image de signature {image.id!r} est invalide.",
        )
    try:
        width, height = raster_dimensions(decoded)
        if (
            width <= 0
            or height <= 0
            or width * height > 40_000_000
            or width > 20_000
            or height > 20_000
        ):
            raise ValueError("image dimensions")
        if (width, height) != (image.width, image.height):
            raise ValueError("Image metadata does not match raster dimensions")
    except (RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=422, detail="Dimensions ou contenu de l’image invalides."
        ) from error
    return decoded


def _decode_font_resources(resources: list[FontResourcePayload]) -> dict[str, bytes]:
    decoded: dict[str, bytes] = {}
    for resource in resources:
        if resource.id in decoded:
            raise HTTPException(
                status_code=422, detail=f"La police {resource.id!r} est dupliquée."
            )
        match = re.fullmatch(
            r"data:[a-z0-9.+-]+/[a-z0-9.+-]+;base64,(.+)",
            resource.data_url,
            re.DOTALL | re.IGNORECASE,
        )
        if not match:
            raise HTTPException(
                status_code=422,
                detail=f"Le format de la police {resource.id!r} est invalide.",
            )
        try:
            binary = base64.b64decode(match.group(1), validate=True)
        except (binascii.Error, ValueError) as error:
            raise HTTPException(
                status_code=422, detail=f"La police {resource.id!r} est illisible."
            ) from error
        signature = binary[:4]
        valid = (
            signature == b"OTTO"
            if resource.format == "otf"
            else signature in {b"\x00\x01\x00\x00", b"true", b"typ1"}
        )
        if (
            not valid
            or len(binary) > 20 * 1024 * 1024
            or hashlib.sha256(binary).hexdigest() != resource.sha256
        ):
            raise HTTPException(
                status_code=422,
                detail=f"L'intégrité de la police {resource.id!r} est invalide.",
            )
        if resource.id != f"custom:{resource.sha256}":
            raise HTTPException(
                status_code=422,
                detail=f"L'identifiant de la police {resource.id!r} est invalide.",
            )
        try:
            fitz.Font(fontbuffer=binary)
        except (RuntimeError, ValueError) as error:
            raise HTTPException(
                status_code=422,
                detail=f"La police {resource.id!r} n'est pas exploitable.",
            ) from error
        decoded[resource.id] = binary
    return decoded


def _ensure_font_has_glyphs(font: fitz.Font, text: str, font_ref: str) -> None:
    missing = sorted(
        {
            character
            for character in text
            if not character.isspace() and not font.has_glyph(ord(character))
        }
    )
    if missing:
        preview = "".join(missing[:8])
        raise HTTPException(
            status_code=422,
            detail=f"La police {font_ref!r} ne contient pas les glyphes nécessaires ({preview}). Choisissez un fallback explicite.",
        )


def _resolve_insert_font(
    page: fitz.Page,
    style: AddTextStyle,
    text: str,
    font_resources: dict[str, bytes],
    native_source: NativeTextSource | None = None,
) -> str:
    font_ref = style.font_ref
    if not font_ref:
        font_ref = {
            "Helvetica": "pdf-standard:helvetica:400:normal",
            "Times": "pdf-standard:times:400:normal",
            "Courier": "pdf-standard:courier:400:normal",
        }.get(style.font_family)
    if font_ref and font_ref.startswith("pdf-standard:"):
        family = {"helvetica": "Helvetica", "times": "Times", "courier": "Courier"}.get(
            font_ref.split(":")[1], style.font_family
        )
        fontname = FONT_STYLE_NAMES.get((family, style.bold, style.font_style))
        if not fontname:
            raise HTTPException(
                status_code=422,
                detail=f"La variante de police {font_ref!r} n'est pas disponible.",
            )
        _ensure_font_has_glyphs(fitz.Font(fontname=fontname), text, font_ref)
        return fontname
    if font_ref in BUNDLED_FONT_FILES:
        path = BUNDLED_FONT_DIR / BUNDLED_FONT_FILES[font_ref]
        if not path.is_file():
            raise HTTPException(
                status_code=422,
                detail=f"La police intégrée {font_ref!r} est absente de l'installation.",
            )
        font = fitz.Font(fontfile=str(path))
        _ensure_font_has_glyphs(font, text, font_ref)
        alias = f"BF{hashlib.sha256(font_ref.encode()).hexdigest()[:10]}"
        page.insert_font(fontname=alias, fontfile=str(path))
        return alias
    if font_ref and font_ref.startswith("custom:"):
        binary = font_resources.get(font_ref)
        if binary is None:
            raise HTTPException(
                status_code=422,
                detail=f"La police personnalisée {font_ref!r} n'a pas été jointe à l'export.",
            )
        _ensure_font_has_glyphs(fitz.Font(fontbuffer=binary), text, font_ref)
        alias = f"CF{font_ref.removeprefix('custom:')[:10]}"
        page.insert_font(fontname=alias, fontbuffer=binary)
        return alias
    if font_ref and font_ref.startswith("document:") and native_source:
        try:
            xref = int(native_source.source_font_resource_id or "0")
        except ValueError:
            xref = 0
        extracted = page.parent.extract_font(xref, named=True) if xref > 0 else None
        binary = extracted.get("content") if isinstance(extracted, dict) else None
        if not binary:
            raise HTTPException(
                status_code=422,
                detail="La police source du document ne peut pas être réutilisée. Choisissez une police intégrée.",
            )
        _ensure_font_has_glyphs(fitz.Font(fontbuffer=binary), text, font_ref)
        alias = f"DF{xref}"
        page.insert_font(fontname=alias, fontbuffer=binary)
        return alias
    raise HTTPException(
        status_code=422,
        detail=f"La police {font_ref or style.font_family!r} n'est pas exportable.",
    )


def _textbox_shape(
    page: fitz.Page,
    rect: fitz.Rect,
    edit: AddTextEdit,
    text: str,
    fontname: str,
) -> tuple[fitz.Shape, float]:
    shape = page.new_shape()
    spare_height = shape.insert_textbox(
        rect,
        text,
        fontname=fontname,
        fontsize=edit.style.font_size,
        color=_parse_hex_color(edit.style.color),
        lineheight=TEXTBOX_LINE_HEIGHT,
    )
    return shape, spare_height


def _expand_text_rect_vertically(
    requested_rect: fitz.Rect,
    page_rect: fitz.Rect,
    required_height: float,
) -> fitz.Rect:
    """Keep x/width fixed, grow downward, then use space above if needed."""
    target_height = min(
        max(requested_rect.height, required_height),
        page_rect.height,
    )
    expanded_y0 = max(page_rect.y0, min(requested_rect.y0, page_rect.y1))
    expanded_y1 = min(page_rect.y1, expanded_y0 + target_height)
    missing_height = target_height - (expanded_y1 - expanded_y0)
    if missing_height > 0:
        expanded_y0 = max(page_rect.y0, expanded_y0 - missing_height)
    return fitz.Rect(
        requested_rect.x0,
        expanded_y0,
        requested_rect.x1,
        expanded_y1,
    )


def _largest_fitting_text_prefix(
    page: fitz.Page,
    rect: fitz.Rect,
    edit: AddTextEdit,
    fontname: str,
) -> str:
    """Return the longest prefix PyMuPDF can place without shrinking the font."""
    low = 0
    high = len(edit.text)
    while low < high:
        candidate_length = (low + high + 1) // 2
        _shape, spare_height = _textbox_shape(
            page,
            rect,
            edit,
            edit.text[:candidate_length],
            fontname,
        )
        if spare_height >= 0:
            low = candidate_length
        else:
            high = candidate_length - 1
    return edit.text[:low]


def _insert_text_best_effort(
    page: fitz.Page,
    requested_rect: fitz.Rect,
    edit: AddTextEdit,
    fontname: str,
) -> Literal["exact", "expanded", "partial"]:
    requested_shape, spare_height = _textbox_shape(
        page,
        requested_rect,
        edit,
        edit.text,
        fontname,
    )
    if spare_height >= 0:
        requested_shape.commit(overlay=True)
        return "exact"

    required_height = requested_rect.height - spare_height + TEXTBOX_HEIGHT_MARGIN
    expanded_rect = _expand_text_rect_vertically(
        requested_rect,
        page.rect,
        required_height,
    )
    expanded_shape, expanded_spare_height = _textbox_shape(
        page,
        expanded_rect,
        edit,
        edit.text,
        fontname,
    )
    if expanded_spare_height >= 0:
        expanded_shape.commit(overlay=True)
        return "expanded"

    available_page_rect = fitz.Rect(
        requested_rect.x0,
        page.rect.y0,
        requested_rect.x1,
        page.rect.y1,
    )
    if expanded_rect != available_page_rect:
        page_shape, page_spare_height = _textbox_shape(
            page,
            available_page_rect,
            edit,
            edit.text,
            fontname,
        )
        if page_spare_height >= 0:
            page_shape.commit(overlay=True)
            return "expanded"

    fitting_text = _largest_fitting_text_prefix(
        page, available_page_rect, edit, fontname
    )
    if fitting_text:
        partial_shape, partial_spare_height = _textbox_shape(
            page,
            available_page_rect,
            edit,
            fitting_text,
            fontname,
        )
        if partial_spare_height >= 0:
            partial_shape.commit(overlay=True)
    return "partial"


def apply_visual_edits(
    source: bytes,
    text_edits_by_output_page: dict[int, list[AddTextEdit]],
    signature_edits_by_output_page: dict[int, list[SignatureEdit]],
    signature_images: dict[str, bytes],
    export_warnings: list[ExportWarning | RasterizedRedactionWarning] | None = None,
    shape_edits_by_output_page: dict[int, list[ShapeEdit]] | None = None,
    freehand_edits_by_output_page: dict[int, list[FreehandEdit]] | None = None,
    text_markup_edits_by_output_page: dict[int, list[TextMarkupEdit]] | None = None,
    comment_edits_by_output_page: dict[int, list[PdfCommentEdit]] | None = None,
    native_text_edits_by_output_page: dict[int, list[NativeTextEdit]] | None = None,
    font_resources: dict[str, bytes] | None = None,
    stamp_edits_by_output_page: dict[int, list[StampEdit]] | None = None,
) -> bytes:
    stamp_edits_by_output_page = stamp_edits_by_output_page or {}
    shape_edits_by_output_page = shape_edits_by_output_page or {}
    freehand_edits_by_output_page = freehand_edits_by_output_page or {}
    text_markup_edits_by_output_page = text_markup_edits_by_output_page or {}
    comment_edits_by_output_page = comment_edits_by_output_page or {}
    native_text_edits_by_output_page = native_text_edits_by_output_page or {}
    font_resources = font_resources or {}
    if (
        not stamp_edits_by_output_page
        and not text_edits_by_output_page
        and not signature_edits_by_output_page
        and not shape_edits_by_output_page
        and not freehand_edits_by_output_page
        and not text_markup_edits_by_output_page
        and not comment_edits_by_output_page
        and not native_text_edits_by_output_page
    ):
        return source

    try:
        with fitz.open(stream=source, filetype="pdf") as document:
            output_page_indexes = (
                set(stamp_edits_by_output_page)
                | set(text_edits_by_output_page)
                | set(signature_edits_by_output_page)
                | set(shape_edits_by_output_page)
                | set(freehand_edits_by_output_page)
                | set(text_markup_edits_by_output_page)
                | set(comment_edits_by_output_page)
                | set(native_text_edits_by_output_page)
            )
            for output_page_index in sorted(output_page_indexes):
                page = document[output_page_index]
                native_targets: list[tuple[NativeTextEdit, dict[str, object]]] = []
                for native_edit in native_text_edits_by_output_page.get(
                    output_page_index, []
                ):
                    if not native_edit.source.editable:
                        raise HTTPException(
                            status_code=422,
                            detail=f"Le texte natif {native_edit.id!r} est marqué comme non éditable.",
                        )
                    candidates = [
                        candidate
                        for candidate in _iter_native_text_spans(
                            page, native_edit.page - 1
                        )
                        if candidate["sourceFingerprint"]
                        == native_edit.source.source_fingerprint
                    ]
                    if (
                        len(candidates) != 1
                        or candidates[0]["sourceText"] != native_edit.source.source_text
                    ):
                        raise HTTPException(
                            status_code=409,
                            detail=f"La cible du texte natif {native_edit.id!r} est absente, ambiguë ou a changé.",
                        )
                    candidate = candidates[0]
                    candidate_bbox = candidate["sourceBBox"]
                    assert isinstance(candidate_bbox, dict)
                    supplied = native_edit.source.source_bbox
                    if (
                        max(
                            abs(float(candidate_bbox[key]) - getattr(supplied, key))
                            for key in ("x0", "y0", "x1", "y1")
                        )
                        > 1.0
                    ):
                        raise HTTPException(
                            status_code=409,
                            detail=f"La géométrie du texte natif {native_edit.id!r} a changé.",
                        )
                    target_rect = (
                        fitz.Rect(
                            float(candidate_bbox["x0"]),
                            float(candidate_bbox["y0"]),
                            float(candidate_bbox["x1"]),
                            float(candidate_bbox["y1"]),
                        )
                        * page.transformation_matrix
                    )
                    page.add_redact_annot(target_rect, fill=False, cross_out=False)
                    native_targets.append((native_edit, candidate))
                if native_targets:
                    page.apply_redactions(
                        images=fitz.PDF_REDACT_IMAGE_NONE,
                        graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                        text=fitz.PDF_REDACT_TEXT_REMOVE,
                    )
                    for native_edit, candidate in native_targets:
                        if not native_edit.text:
                            continue
                        runtime_source = native_edit.source.model_copy(
                            update={
                                "source_font_resource_id": candidate.get(
                                    "sourceFontResourceId"
                                )
                            }
                        )
                        fontname = _resolve_insert_font(
                            page,
                            native_edit.style,
                            native_edit.text,
                            font_resources,
                            runtime_source,
                        )
                        candidate_origin = candidate["sourceOrigin"]
                        assert isinstance(candidate_origin, dict)
                        origin = (
                            fitz.Point(
                                float(candidate_origin["x"]),
                                float(candidate_origin["y"]),
                            )
                            * page.transformation_matrix
                        )
                        page.insert_text(
                            origin,
                            native_edit.text,
                            fontname=fontname,
                            fontsize=native_edit.style.font_size,
                            color=_parse_hex_color(native_edit.style.color),
                            rotate=native_edit.source.source_rotation,
                            overlay=True,
                        )
                visual_edits: list[
                    StampEdit
                    | AddTextEdit
                    | SignatureEdit
                    | ShapeEdit
                    | FreehandEdit
                    | TextMarkupEdit
                    | PdfCommentEdit
                ] = [
                    *stamp_edits_by_output_page.get(output_page_index, []),
                    *text_edits_by_output_page.get(output_page_index, []),
                    *signature_edits_by_output_page.get(output_page_index, []),
                    *shape_edits_by_output_page.get(output_page_index, []),
                    *freehand_edits_by_output_page.get(output_page_index, []),
                    *text_markup_edits_by_output_page.get(output_page_index, []),
                    *comment_edits_by_output_page.get(output_page_index, []),
                ]
                for edit in sorted(visual_edits, key=lambda item: item.order):
                    pdf_rect = fitz.Rect(
                        edit.rect.x0,
                        edit.rect.y0,
                        edit.rect.x1,
                        edit.rect.y1,
                    )
                    page_rect = pdf_rect * page.transformation_matrix
                    if isinstance(edit, StampEdit):
                        rotation = page.rotation
                        page.set_rotation(0)
                        page_rect = pdf_rect * page.transformation_matrix
                        _insert_stamp(page, page_rect, edit, signature_images)
                        page.set_rotation(rotation)
                    elif isinstance(edit, AddTextEdit):
                        if not edit.text:
                            continue
                        rotation = page.rotation
                        page.set_rotation(0)
                        page_rect = pdf_rect * page.transformation_matrix
                        fontname = _resolve_insert_font(
                            page, edit.style, edit.text, font_resources
                        )
                        rendering = _insert_text_best_effort(
                            page, page_rect, edit, fontname
                        )
                        page.set_rotation(rotation)
                        if rendering != "exact":
                            warning = ExportWarning(
                                editId=edit.id,
                                page=output_page_index + 1,
                                rendering=rendering,
                            )
                            if export_warnings is not None:
                                export_warnings.append(warning)
                            logger.warning(
                                "Text overflow: edit_id=%s page=%s rendering=%s",
                                edit.id,
                                output_page_index + 1,
                                rendering,
                            )
                    elif isinstance(edit, SignatureEdit):
                        stream = signature_images[edit.image_id]
                        if isinstance(edit, ImageEdit) and edit.crop is not None:
                            source_pixmap = fitz.Pixmap(stream)
                            crop = edit.crop
                            left = min(
                                source_pixmap.width - 1,
                                int(crop.x * source_pixmap.width),
                            )
                            top = min(
                                source_pixmap.height - 1,
                                int(crop.y * source_pixmap.height),
                            )
                            clip = fitz.IRect(
                                left,
                                top,
                                min(
                                    source_pixmap.width,
                                    max(
                                        left + 1,
                                        math.ceil(
                                            (crop.x + crop.width) * source_pixmap.width
                                        ),
                                    ),
                                ),
                                min(
                                    source_pixmap.height,
                                    max(
                                        top + 1,
                                        math.ceil(
                                            (crop.y + crop.height)
                                            * source_pixmap.height
                                        ),
                                    ),
                                ),
                            )
                            cropped = fitz.Pixmap(
                                source_pixmap.colorspace, clip, source_pixmap.alpha
                            )
                            cropped.copy(source_pixmap, clip)
                            stream = cropped.tobytes("png")
                        image_xref = page.insert_image(
                            page_rect,
                            stream=stream,
                            keep_proportion=not isinstance(edit, ImageEdit),
                            overlay=True,
                        )
                        if isinstance(edit, ImageEdit) and stream.startswith(
                            b"\x89PNG"
                        ):
                            make_png_mask_portable(document, image_xref)
                    elif isinstance(edit, TextMarkupEdit):
                        # PDF annotations always paint above page content. Local
                        # markups are vectors in the same ordered stream as edits.
                        color = _parse_hex_color(edit.color)
                        for rect in edit.rects:
                            markup_rect = (
                                fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y1)
                                * page.transformation_matrix
                            )
                            if edit.kind == "highlight":
                                page.draw_rect(
                                    markup_rect,
                                    color=None,
                                    fill=color,
                                    fill_opacity=0.32,
                                    overlay=True,
                                )
                            else:
                                y = (
                                    markup_rect.y1 - 1
                                    if edit.kind == "underline"
                                    else (markup_rect.y0 + markup_rect.y1) / 2
                                )
                                page.draw_line(
                                    (markup_rect.x0, y),
                                    (markup_rect.x1, y),
                                    color=color,
                                    width=2,
                                    overlay=True,
                                )
                    elif isinstance(edit, PdfCommentEdit):
                        if edit.rects:
                            rotation = page.rotation
                            page.set_rotation(0)
                            boxes = [
                                fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y1)
                                * page.transformation_matrix
                                for rect in edit.rects
                            ]
                            annotation = page.add_highlight_annot(boxes)
                            annotation.set_info(
                                title=edit.author or "",
                                content=edit.content,
                                creationDate=edit.created_at,
                                modDate=edit.modified_at,
                            )
                            annotation.update()
                            page.set_rotation(rotation)
                            continue
                        # Ordered vector marker; retain comment metadata without a
                        # second annotation appearance above all page content.
                        page.draw_rect(
                            page_rect,
                            color=None,
                            fill=(0.145, 0.388, 0.922),
                            overlay=True,
                        )
                        w, h = page_rect.width, page_rect.height
                        marker = page.new_shape()
                        marker.draw_polyline(
                            [
                                fitz.Point(page_rect.x0 + x * w, page_rect.y0 + y * h)
                                for x, y in [
                                    (0.15, 0.15),
                                    (0.85, 0.15),
                                    (0.85, 0.65),
                                    (0.4, 0.65),
                                    (0.2, 0.85),
                                    (0.2, 0.15),
                                ]
                            ]
                        )
                        marker.finish(color=(1, 1, 1), fill=(1, 1, 1), closePath=True)
                        marker.commit(overlay=True)
                        annotation = page.add_text_annot(page_rect.tl, edit.content)
                        annotation.set_info(
                            title=edit.author or "",
                            content=edit.content,
                            creationDate=edit.created_at,
                            modDate=edit.modified_at,
                        )
                        annotation.set_flags(
                            fitz.PDF_ANNOT_IS_HIDDEN | fitz.PDF_ANNOT_IS_NO_VIEW
                        )
                        annotation.update()
                    elif isinstance(edit, ShapeEdit):
                        stroke = _parse_hex_color(edit.style.stroke_color)
                        fill = (
                            None
                            if edit.shape_type == "line"
                            or edit.style.fill_color is None
                            else _parse_hex_color(edit.style.fill_color)
                        )
                        if edit.shape_type in {"rectangle", "square"}:
                            page.draw_rect(
                                page_rect,
                                color=stroke,
                                fill=fill,
                                width=edit.style.stroke_width,
                                stroke_opacity=edit.style.opacity,
                                fill_opacity=edit.style.opacity,
                                overlay=True,
                            )
                        elif edit.shape_type in {"ellipse", "circle"}:
                            page.draw_oval(
                                page_rect,
                                color=stroke,
                                fill=fill,
                                width=edit.style.stroke_width,
                                stroke_opacity=edit.style.opacity,
                                fill_opacity=edit.style.opacity,
                                overlay=True,
                            )
                        else:
                            start = (
                                fitz.Point(edit.start.x, edit.start.y)
                                * page.transformation_matrix
                                if edit.start
                                else page_rect.tl
                            )
                            end = (
                                fitz.Point(edit.end.x, edit.end.y)
                                * page.transformation_matrix
                                if edit.end
                                else page_rect.br
                            )
                            line_shape = page.new_shape()
                            line_shape.draw_line(start, end)
                            if edit.line_style == "arrow":
                                length = abs(end - start)
                                if length > 0.001:
                                    size = min(
                                        length * 0.65,
                                        max(6, edit.style.stroke_width * 4),
                                    )
                                    ux, uy = (
                                        (end.x - start.x) / length,
                                        (end.y - start.y) / length,
                                    )
                                    line_shape.draw_polyline(
                                        [
                                            fitz.Point(
                                                end.x - ux * size - uy * size * 0.5,
                                                end.y - uy * size + ux * size * 0.5,
                                            ),
                                            end,
                                            fitz.Point(
                                                end.x - ux * size + uy * size * 0.5,
                                                end.y - uy * size - ux * size * 0.5,
                                            ),
                                        ],
                                    )
                            line_shape.finish(
                                color=stroke,
                                width=edit.style.stroke_width,
                                stroke_opacity=edit.style.opacity,
                                closePath=False,
                            )
                            line_shape.commit(overlay=True)
                    else:
                        points = [
                            fitz.Point(point.x, point.y) * page.transformation_matrix
                            for point in edit.points
                        ]
                        page.draw_polyline(
                            points,
                            color=_parse_hex_color(edit.style.color),
                            width=edit.style.stroke_width,
                            stroke_opacity=edit.style.opacity,
                            overlay=True,
                        )
            return document.tobytes(garbage=4, deflate=True)
    except HTTPException:
        raise
    except (fitz.FileDataError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=422,
            detail="Les modifications visuelles n'ont pas pu être appliquées au PDF.",
        ) from error


@app.post("/pdf/native-text/preview", response_class=Response)
async def preview_native_text(
    file: Annotated[UploadFile, File(description="PDF source")],
    plan: Annotated[str, Form(description="Aperçu de texte natif")],
) -> Response:
    source = await file.read()
    if not source:
        raise HTTPException(status_code=400, detail="Le fichier PDF est vide.")
    try:
        preview = NativeTextPreviewPlan.model_validate_json(plan)
    except ValidationError as error:
        raise HTTPException(
            status_code=422, detail="La demande d'aperçu est invalide."
        ) from error
    if any(edit.page != preview.page_index + 1 for edit in preview.edits):
        raise HTTPException(
            status_code=422,
            detail="Les textes de l'aperçu ne ciblent pas la page demandée.",
        )
    edited = apply_visual_edits(
        source,
        {},
        {},
        {},
        native_text_edits_by_output_page={preview.page_index: preview.edits},
        font_resources=_decode_font_resources(preview.font_resources),
    )
    try:
        with fitz.open(stream=edited, filetype="pdf") as document:
            if preview.page_index >= document.page_count:
                raise HTTPException(
                    status_code=422, detail="La page d'aperçu est invalide."
                )
            page = document[preview.page_index]
            if preview.rotation:
                page.set_rotation((page.rotation + preview.rotation) % 360)
            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            return Response(content=pixmap.tobytes("png"), media_type="image/png")
    except HTTPException:
        raise
    except (fitz.FileDataError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=422, detail="L'aperçu du texte natif n'a pas pu être rendu."
        ) from error


@app.post("/pdf/native-text/font-validation")
async def validate_native_text_font(
    file: Annotated[UploadFile, File(description="PDF source")],
    plan: Annotated[str, Form(description="Validation de police de texte natif")],
) -> dict[str, str]:
    """Run the real redaction/reinsertion path in memory, without saving a PDF."""
    source = await file.read()
    if not source:
        raise HTTPException(status_code=400, detail="Le fichier PDF est vide.")
    try:
        validation = NativeTextFontValidationPlan.model_validate_json(plan)
    except ValidationError as error:
        raise HTTPException(
            status_code=422, detail="La demande de validation de police est invalide."
        ) from error
    _validate_native_text_font_for_export(source, validation)
    return {"status": "ok"}


def _validate_native_text_font_for_export(
    source: bytes, validation: NativeTextFontValidationPlan
) -> None:
    if validation.edit.page != validation.page_index + 1:
        raise HTTPException(
            status_code=422,
            detail="Le texte ne cible pas la page demandée.",
        )
    # apply_visual_edits performs the source fingerprint, glyph and embeddability
    # checks used by export. Its result is deliberately discarded.
    apply_visual_edits(
        source,
        {},
        {},
        {},
        native_text_edits_by_output_page={validation.page_index: [validation.edit]},
        font_resources=_decode_font_resources(validation.font_resources),
    )


def _reader_has_acroform(reader: PdfReader) -> bool:
    return "/AcroForm" in reader.trailer.get("/Root", {})


def _has_original_page_order(
    plan: OrganizeExportPlan, readers: dict[str, PdfReader]
) -> bool:
    if len(readers) != 1:
        return False
    document_id, reader = next(iter(readers.items()))
    return len(plan.pages) == len(reader.pages) and all(
        page.source_document_id in {None, document_id}
        and page.source_page_index == index
        for index, page in enumerate(plan.pages)
    )


def _can_preserve_acroform(
    plan: OrganizeExportPlan, readers: dict[str, PdfReader]
) -> bool:
    """Preserve the existing support boundary for editable AcroForms."""
    return (
        _has_original_page_order(plan, readers)
        and any(_reader_has_acroform(reader) for reader in readers.values())
        and all(page.rotation == 0 for page in plan.pages)
    )


def _pdf_object(value: object) -> object:
    """Dereference pypdf objects without retaining them beyond one export."""
    return value.get_object() if hasattr(value, "get_object") else value


def _validate_acroform_structure(source: bytes) -> None:
    """Reject malformed AcroForm catalogs before the page-scoped MuPDF walk."""
    # Avoid a second PDF parser for ordinary documents; only form-bearing
    # candidates need structural validation before the page-scoped MuPDF walk.
    if b"/AcroForm" not in source:
        return
    try:
        reader = PdfReader(io.BytesIO(source), strict=True)
        root = _pdf_object(reader.trailer.get("/Root"))
        if not isinstance(root, dict):
            raise ValueError("PDF catalog is invalid")
        acroform_reference = root.get("/AcroForm")
        if acroform_reference is None:
            return
        acroform = _pdf_object(acroform_reference)
        if not isinstance(acroform, dict):
            raise ValueError("AcroForm is not a dictionary")
        fields = acroform.get("/Fields")
        if fields is None:
            return
        fields = _pdf_object(fields)
        if not isinstance(fields, list):
            raise ValueError("AcroForm fields are not an array")
        if any(not isinstance(_pdf_object(field), dict) for field in fields):
            raise ValueError("AcroForm field is not a dictionary")
    except (AttributeError, KeyError, PdfReadError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=422,
            detail="Les champs AcroForm du PDF sont illisibles.",
        ) from error


def _inherited_widget_value(widget: object, key: str) -> object | None:
    current = _pdf_object(widget)
    while isinstance(current, dict):
        value = current.get(key)
        if value is not None:
            return _pdf_object(value)
        parent = current.get("/Parent")
        if parent is None:
            return None
        current = _pdf_object(parent)
    return None


def _widget_field_owner(widget: object) -> object:
    """Returns the highest named field dictionary for a widget."""
    current = _pdf_object(widget)
    owner = current
    while isinstance(current, dict):
        if current.get("/T") is not None:
            owner = current
        parent = current.get("/Parent")
        if parent is None:
            break
        current = _pdf_object(parent)
    return owner


def _widget_field_name(widget: object) -> str | None:
    name = _inherited_widget_value(widget, "/T")
    return str(name) if name is not None else None


def _widget_on_values(widget: object) -> set[str]:
    appearance = _inherited_widget_value(widget, "/AP")
    if not isinstance(appearance, dict):
        return set()
    normal = _pdf_object(appearance.get("/N"))
    if not isinstance(normal, dict):
        return set()
    return {str(name).removeprefix("/") for name in normal if str(name) != "/Off"}


def _set_pdf_name(target: object, key: str, value: str) -> None:
    if not isinstance(target, dict):
        raise ValueError("Champ AcroForm invalide.")
    target[NameObject(key)] = NameObject(f"/{value.removeprefix('/')}")


def _button_widgets_for_page(page: object, field_name: str) -> list[object]:
    page_object = _pdf_object(page)
    if not isinstance(page_object, dict):
        return []
    annotations = _pdf_object(page_object.get("/Annots"))
    if not isinstance(annotations, list):
        return []
    widgets: list[object] = []
    for annotation_ref in annotations:
        widget = _pdf_object(annotation_ref)
        if not isinstance(widget, dict) or widget.get("/Subtype") != "/Widget":
            continue
        if _widget_field_name(widget) != field_name:
            continue
        if _inherited_widget_value(widget, "/FT") != "/Btn":
            continue
        widgets.append(widget)
    return widgets


def _apply_button_value(page: object, field_name: str, value: str | list[str]) -> bool:
    """Synchronise /V and every widget /AS using the PDF's actual on values.

    ``PdfWriter.update_page_form_field_values`` is sufficient for text fields,
    but does not reliably update button appearance states for all AcroForms.
    Existing /AP dictionaries already contain the visual appearance, so mapping
    the requested export value to those names keeps the document interactive
    without relying on NeedAppearances.
    """
    if isinstance(value, list):
        raise HTTPException(
            status_code=422, detail=f"La valeur du bouton {field_name!r} est invalide."
        )
    widgets = _button_widgets_for_page(page, field_name)
    if not widgets:
        return False

    requested = value.removeprefix("/")
    available = {state for widget in widgets for state in _widget_on_values(widget)}
    if requested != "Off" and requested not in available:
        raise HTTPException(
            status_code=422,
            detail=f"La valeur d’export {value!r} du bouton {field_name!r} n’existe pas dans ce PDF.",
        )

    owner = _widget_field_owner(widgets[0])
    _set_pdf_name(owner, "/V", requested)
    for widget in widgets:
        visible_state = requested if requested in _widget_on_values(widget) else "Off"
        _set_pdf_name(widget, "/AS", visible_state)
    return True


def _apply_form_values_to_writer(
    writer: PdfWriter, form_values_by_page: dict[int, dict[str, str | list[str]]]
) -> None:
    for page_index, values in form_values_by_page.items():
        if page_index < 0 or page_index >= len(writer.pages):
            raise HTTPException(
                status_code=422,
                detail="La page ciblée par un champ AcroForm est invalide.",
            )
        page = writer.pages[page_index]
        text_and_choice_values: dict[str, str | list[str]] = {}
        for field_name, value in values.items():
            if not _apply_button_value(page, field_name, value):
                text_and_choice_values[field_name] = value
        if not text_and_choice_values:
            continue
        try:
            writer.update_page_form_field_values(
                page, text_and_choice_values, auto_regenerate=True
            )
        except (KeyError, ValueError, TypeError) as error:
            raise HTTPException(
                status_code=422,
                detail="Une valeur de formulaire AcroForm est invalide.",
            ) from error


def _iter_acroform_field_dictionaries(writer: PdfWriter):
    """Yield AcroForm field dictionaries recursively without touching widgets' values.

    A field tree can have terminal widgets, a parent field with widget children,
    or several intermediate dictionaries. Applying ``/Ff`` to the dictionaries
    which define ``/FT`` preserves existing /V and /AS appearance states.
    """
    root = _pdf_object(writer._root_object)
    if not isinstance(root, dict):
        return
    acroform = _pdf_object(root.get("/AcroForm"))
    if not isinstance(acroform, dict):
        return
    fields = _pdf_object(acroform.get("/Fields"))
    if not isinstance(fields, list):
        return
    pending = list(fields)
    seen: set[int] = set()
    while pending:
        field = _pdf_object(pending.pop())
        if not isinstance(field, dict) or id(field) in seen:
            continue
        seen.add(id(field))
        if field.get("/FT") is not None:
            yield field
        children = _pdf_object(field.get("/Kids"))
        if isinstance(children, list):
            pending.extend(children)


def _apply_acroform_read_only_lock(writer: PdfWriter) -> None:
    """Marks every editable field ReadOnly while keeping the AcroForm interactive.

    This deliberately updates only bit 1 of /Ff. It neither flattens widgets
    nor regenerates appearances, so checkbox/radio /V and /AS stay intact.
    """
    for field in _iter_acroform_field_dictionaries(writer):
        try:
            flags = int(field.get("/Ff", 0))
        except (TypeError, ValueError):
            flags = 0
        field[NameObject("/Ff")] = NumberObject(flags | 1)


def _redaction_error(reason: str) -> HTTPException:
    return HTTPException(status_code=422, detail=f"Biffage sécurisé refusé : {reason}")


def _check_redaction_source(source: bytes) -> set[int]:
    """Conservative qualification boundary, checked BEFORE page composition.

    Metadata and content outside the zones are not anonymized. Reject alternate
    representations we cannot safely qualify, including accessible annotation
    metadata, forms/signatures, optional layers and marked-content replacement text.
    """
    try:
        with fitz.open(stream=source, filetype="pdf") as document:
            if document.is_encrypted or document.is_repaired:
                raise _redaction_error("PDF chiffré ou réparé non pris en charge.")
            forbidden = re.compile(
                r"/(?:AcroForm|FT|OCProperties|OC|ActualText|Alt|StructTreeRoot|"
                r"EmbeddedFiles|Filespec|JavaScript|JS|AA|OpenAction|Collection|AF|"
                r"RichMedia|XFA|PieceInfo|IRT|Redact)\b"
            )
            content_streams: set[int] = set()
            supported = {
                fitz.PDF_ANNOT_TEXT,
                fitz.PDF_ANNOT_FREE_TEXT,
                fitz.PDF_ANNOT_HIGHLIGHT,
                fitz.PDF_ANNOT_UNDERLINE,
                fitz.PDF_ANNOT_STRIKE_OUT,
                fitz.PDF_ANNOT_SQUIGGLY,
                fitz.PDF_ANNOT_LINE,
                fitz.PDF_ANNOT_SQUARE,
                fitz.PDF_ANNOT_CIRCLE,
                fitz.PDF_ANNOT_POLYGON,
                fitz.PDF_ANNOT_POLY_LINE,
                fitz.PDF_ANNOT_INK,
            }
            form_pages = set()
            for page in document:
                if page.get_xobjects():
                    form_pages.add(page.number)
                if any(annot.type[0] not in supported for annot in page.annots() or ()):
                    raise _redaction_error("type d’annotation non qualifié.")
                content_streams.update(page.get_contents())
                content_streams.update(item[0] for item in page.get_xobjects())
            for xref in range(1, document.xref_length()):
                if match := forbidden.search(document.xref_object(xref)):
                    marker = match[0]
                    logger.info("redaction_refused rule=object marker=%s xref=%d", marker, xref)
                    if marker in {"/OCProperties", "/OC"}:
                        raise _redaction_error(f"calques PDF détectés ({marker}).")
                    if marker in {"/ActualText", "/Alt", "/StructTreeRoot"}:
                        raise _redaction_error(f"structure de contenu alternatif détectée ({marker}).")
                    raise _redaction_error(
                        "annotations, formulaires/signatures, calques, pièces jointes, "
                        "scripts ou contenu alternatif non qualifiés."
                    )
                if xref in content_streams and document.xref_is_stream(xref):
                    # Marked content may carry extractable alternative strings in streams.
                    if marker := alternative_content_marker(document.xref_stream(xref)):
                        logger.info("redaction_refused rule=stream marker=%s xref=%d", marker, xref)
                        if marker == "unreadable":
                            raise _redaction_error("flux de page non vérifiable.")
                        if marker == "INLINE IMAGE":
                            raise _redaction_error("image intégrée dans un flux de page non qualifié (INLINE IMAGE).")
                        raise _redaction_error(f"contenu marqué ou alternatif détecté dans un flux PDF ({marker}).")
            return form_pages
    except HTTPException:
        raise
    except (RuntimeError, ValueError) as error:
        raise _redaction_error("PDF malformé ou illisible.") from error


def _redaction_rect(page: fitz.Page, edit: RedactionEdit | StampEdit) -> fitz.Rect:
    # Same native bottom-left PDF coordinates as PDF.js convertToPdfPoint.
    # Call with rotation temporarily set to zero (CropBox offsets are retained).
    rect = fitz.Rect(edit.rect.x0, edit.rect.y0, edit.rect.x1, edit.rect.y1)
    rect = rect * page.transformation_matrix
    if rect.is_empty or rect.is_infinite or not page.rect.contains(rect):
        if isinstance(edit, StampEdit):
            raise HTTPException(
                status_code=422,
                detail="Le rectangle du tampon est hors page ou invalide.",
            )
        raise _redaction_error("zone hors page ou géométrie invalide.")
    return rect


TAGGED_IMAGE_UNSUPPORTED_KEYS = re.compile(
    r"/(?:AcroForm|FT|XFA|Sig|ByteRange|OCProperties|OCG|OCMD|OC|"
    r"Alternates|EmbeddedFiles|Filespec|JavaScript|JS|AA|OpenAction|"
    r"Collection|AF|RichMedia|Launch|SubmitForm|ImportData|Rendition|"
    r"PieceInfo|Redact|Type3|CharProcs|Pattern)\b"
)


def _tagged_image_copy_zones(
    document: fitz.Document, source_id: str, plan: OrganizeExportPlan
) -> dict[int, list[fitz.Rect]] | None:
    """Qualify the narrow alternative: a fresh, image-only copy of one tagged PDF."""
    if (
        not plan.redactions
        or set(plan.model_dump(exclude_defaults=True))
        - {"schema_version", "output_name", "pages", "redactions", "save_to_output_dir"}
    ):
        return None
    if document.is_encrypted or document.is_repaired or document.get_sigflags() > 0:
        return None
    catalog = document.pdf_catalog()
    if document.xref_get_key(catalog, "StructTreeRoot")[0] not in {"xref", "dict"}:
        return None
    if document.get_ocgs() or document.get_layers():
        return None
    # A catalog action that only sets the initial page is discarded with the catalog.
    initial_page_action = (
        document.xref_get_key(catalog, "OpenAction/S") == ("name", "/GoTo")
        and document.xref_get_key(catalog, "OpenAction/D")[0]
        in {"array", "name", "string"}
        and document.xref_get_key(catalog, "OpenAction/Next")[0] == "null"
    )
    for xref in range(1, document.xref_length()):
        if any(
            marker != "/OpenAction" or xref != catalog or not initial_page_action
            for marker in TAGGED_IMAGE_UNSUPPORTED_KEYS.findall(
                document.xref_object(xref)
            )
        ):
            return None
        if (
            document.xref_is_stream(xref)
            and document.xref_get_key(xref, "Subtype") == ("name", "/Form")
            and has_optional_content_marker(document.xref_stream(xref))
        ):
            return None
    if len(plan.pages) != document.page_count or any(
        page.source_document_id not in {None, source_id}
        or page.source_page_index != index
        or page.rotation != 0
        for index, page in enumerate(plan.pages)
    ):
        return None

    total_pixels = 0
    for page in document:
        if has_optional_content_marker(page.read_contents()):
            return None
        pixels = math.ceil(page.rect.width * DPI / 72) * math.ceil(
            page.rect.height * DPI / 72
        )
        total_pixels += pixels
        if pixels <= 0 or pixels > MAX_PAGE_PIXELS or total_pixels > MAX_TOTAL_PIXELS:
            return None
    zones: dict[int, list[fitz.Rect]] = {}
    for edit in plan.redactions:
        if edit.source_document_id not in {None, source_id} or edit.page > len(
            document
        ):
            return None
        page = document[edit.page - 1]
        original_rotation = page.rotation
        page.set_rotation(0)
        try:
            zones.setdefault(page.number, []).append(_redaction_rect(page, edit))
        finally:
            page.set_rotation(original_rotation)
    return zones


def _try_tagged_image_copy(
    sources: dict[str, bytes], plan: OrganizeExportPlan, *, generate: bool
) -> bool | bytes:
    if len(sources) != 1:
        return False
    source_id, source = next(iter(sources.items()))
    try:
        with fitz.open(stream=source, filetype="pdf") as document:
            zones = _tagged_image_copy_zones(document, source_id, plan)
            if zones is None:
                return False
            return export_tagged_image_copy(document, zones) if generate else True
    except (HTTPException, RuntimeError, ValueError):
        if generate:
            raise _redaction_error(
                "la copie en images ne peut pas être vérifiée."
            ) from None
        return False


def _apply_secure_redactions(
    source: bytes,
    zones: dict[int, list[RedactionEdit]],
    form_pages: set[int],
    export_warnings: list[ExportWarning | RasterizedRedactionWarning] | None = None,
) -> bytes:
    """Last content mutation: remove text, intersecting vectors and image pixels.

    Shared touched images are refused: another placement could retain the original
    bitmap. Resource cleaning and full garbage collection discard orphan streams.
    No incremental save is used, even when the input has historical revisions.
    """
    if not zones:
        return source
    try:
        with fitz.open(stream=source, filetype="pdf") as document:
            image_uses: dict[int, int] = {}
            replaced_images: set[int] = set()
            verified_zones: dict[int, list[fitz.Rect]] = {}
            raster_pages = related_raster_pages(document, form_pages)
            original_streams = set()
            raster_digests: dict[int, bytes] = {}
            total_pixels = 0
            for index in sorted(raster_pages):
                page = document[index]
                pixels = math.ceil(page.rect.width * DPI / 72) * math.ceil(
                    page.rect.height * DPI / 72
                )
                total_pixels += pixels
                if pixels > MAX_PAGE_PIXELS or total_pixels > MAX_TOTAL_PIXELS:
                    raise _redaction_error(
                        "pages XObject trop volumineuses à reconstruire. Exportez un ensemble de pages plus petit."
                    )
                original_streams.update(
                    stream_digest(document, xref) for xref in page.get_contents()
                )
                original_streams.update(
                    stream_digest(document, item[0]) for item in page.get_xobjects()
                )
                original_streams.update(
                    stream_digest(document, xref)
                    for image_info in page.get_images(full=True)
                    for xref in image_info[:2]
                    if xref
                )
            for page in document:
                for image in page.get_image_info(xrefs=True):
                    xref = image["xref"]
                    if xref:
                        image_uses[xref] = image_uses.get(xref, 0) + 1
            for index, edits in zones.items():
                page = document[index]
                rotation = page.rotation
                page.set_rotation(0)
                rects = [_redaction_rect(page, edit) for edit in edits]
                verified_zones[index] = rects
                resources = document.xref_get_key(page.xref, "Resources")
                if resources[0] == "xref":
                    resource_xref = int(resources[1].split()[0])
                    resources = ("dict", document.xref_object(resource_xref))
                if index not in raster_pages and re.search(
                    r"/(?:Pattern|Shading)\b", resources[1]
                ):
                    raise _redaction_error("motifs ou ombrages sur une page à biffer.")
                # Remove the annotation object and its popup, including any contents
                # or appearance stream associated with a touched annotation.
                for annot in list(page.annots() or ()):
                    if any(annot.rect.intersects(rect) for rect in rects):
                        page.delete_annot(annot)
                for link in page.get_links():
                    if any(link["from"].intersects(rect) for rect in rects):
                        page.delete_link(link)
                if index in raster_pages:
                    page.set_rotation(rotation)
                    continue
                masked_images = {
                    item[0]
                    for item in page.get_images(full=True)
                    if item[1] or document.xref_get_key(item[0], "Mask")[0] != "null"
                }
                for image in page.get_image_info(xrefs=True):
                    if any(fitz.Rect(image["bbox"]).intersects(rect) for rect in rects):
                        if image["xref"] in masked_images:
                            raise _redaction_error(
                                "image avec masque de transparence sous une zone non qualifiée."
                            )
                        if not image["xref"] or image_uses[image["xref"]] > 1:
                            raise _redaction_error(
                                "image partagée ou inline sous une zone ; "
                                "isolez cette image avant de biffer."
                            )
                        replaced_images.add(image["xref"])
                for rect in rects:
                    page.add_redact_annot(rect, fill=(0, 0, 0), cross_out=False)
                if not page.apply_redactions(
                    images=fitz.PDF_REDACT_IMAGE_PIXELS,
                    graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED,
                    text=fitz.PDF_REDACT_TEXT_REMOVE,
                ):
                    raise _redaction_error("les zones n’ont pas été appliquées.")
                page.set_rotation(rotation)
            for index in sorted(raster_pages):
                raster_digests[index] = rasterize_page(
                    document, index, verified_zones.get(index, [])
                )
            for page in document:
                page.clean_contents(sanitize=True)
                if replaced_images.intersection(
                    image[0] for image in page.get_images(full=True)
                ):
                    raise _redaction_error("une image d’origine est encore référencée.")
            page_count = document.page_count
            output = document.tobytes(
                garbage=2, clean=True, deflate=True, incremental=False
            )
        with fitz.open(stream=output, filetype="pdf") as verified:
            if verified.is_repaired or verified.page_count != page_count:
                raise _redaction_error("le PDF réécrit ne peut pas être vérifié.")
            if original_streams:
                for xref in range(1, verified.xref_length()):
                    if (
                        verified.xref_is_stream(xref)
                        and stream_digest(verified, xref) in original_streams
                    ):
                        raise _redaction_error(
                            "un flux XObject ou une ressource d’origine reste accessible."
                        )
            for index in raster_pages:
                page = verified[index]
                images = page.get_images()
                if page.get_xobjects() or len(images) != 1 or page.get_texttrace():
                    raise _redaction_error(
                        f"ressources de la page reconstruite {index + 1} non vérifiables."
                    )
                pixmap = fitz.Pixmap(verified, images[0][0])
                if hashlib.sha256(pixmap.samples_mv).digest() != raster_digests[index]:
                    raise _redaction_error(
                        f"pixels de la page reconstruite {index + 1} non vérifiables."
                    )
            for index, rects in verified_zones.items():
                page = verified[index]
                page.set_rotation(0)
                inverse = ~page.transformation_matrix
                pdf_zones = [rect * inverse for rect in rects]
                for line in text_lines(page):
                    for glyph, bounds in line:
                        center = (fitz.Rect(bounds).tl + fitz.Rect(bounds).br) / 2
                        if glyph.strip() and any(
                            rect.contains(center) for rect in pdf_zones
                        ):
                            raise _redaction_error(
                                f"du texte subsiste dans une zone de la page {index + 1}."
                            )
        if export_warnings is not None:
            export_warnings.extend(
                RasterizedRedactionWarning(page=index + 1)
                for index in sorted(raster_pages)
            )
        return output
    except HTTPException:
        raise
    except (RuntimeError, ValueError) as error:
        raise _redaction_error(
            "le moteur ne peut pas garantir cette opération. Isolez les pages concernées et réessayez."
        ) from error


def export_organized_pdf(
    sources: dict[str, bytes],
    plan: OrganizeExportPlan,
    export_warnings: list[ExportWarning | RasterizedRedactionWarning] | None = None,
    image_binaries: dict[str, bytes] | None = None,
) -> bytes:
    if not plan.pages:
        raise HTTPException(
            status_code=422, detail="Le plan d'organisation ne contient aucune page."
        )

    if plan.stamps:
        for source in sources.values():
            try:
                with fitz.open(stream=source, filetype="pdf") as document:
                    if document.get_sigflags() > 0 or any(
                        re.search(
                            r"/(?:FT\s*/Sig|Type\s*/Sig|ByteRange)\b",
                            document.xref_object(xref),
                        )
                        for xref in range(1, document.xref_length())
                    ):
                        raise HTTPException(
                            status_code=422,
                            detail="Tampons refusés sur un PDF signé ou comportant des champs de signature. La modification invaliderait la signature numérique.",
                        )
            except (RuntimeError, ValueError) as error:
                raise HTTPException(
                    status_code=422, detail="PDF source du tampon illisible."
                ) from error
    source_forms: dict[str, set[int]] = {}
    if plan.redactions:
        source_forms = {
            source_id: _check_redaction_source(source)
            for source_id, source in sources.items()
        }
        if plan.form_values or plan.form_locks:
            raise _redaction_error("formulaires ajoutés non qualifiés.")

    readers = {
        document_id: read_source_pdf(source) for document_id, source in sources.items()
    }

    stamps_by_source_page: dict[tuple[str, int], list[StampEdit]] = {}
    for edit in plan.stamps:
        source_id = _resolve_source_document_id(edit.source_document_id, readers)
        if edit.page > len(readers[source_id].pages):
            raise HTTPException(status_code=422, detail="Page du tampon invalide.")
        with fitz.open(stream=sources[source_id], filetype="pdf") as source_doc:
            source_page = source_doc[edit.page - 1]
            source_page.set_rotation(0)
            _redaction_rect(source_page, edit)
        stamps_by_source_page.setdefault((source_id, edit.page - 1), []).append(edit)
    stamps_by_output_page: dict[int, list[StampEdit]] = {}
    redactions_by_source_page: dict[tuple[str, int], list[RedactionEdit]] = {}
    output_source_pages = {
        (_resolve_source_document_id(page.source_document_id, readers), page.source_page_index)
        for page in plan.pages
    } if plan.redactions else set()
    for edit in plan.redactions:
        source_id = _resolve_source_document_id(edit.source_document_id, readers)
        if edit.page > len(readers[source_id].pages):
            raise _redaction_error("page de biffage invalide.")
        if (source_id, edit.page - 1) not in output_source_pages:
            raise _redaction_error("une zone vise une page absente du PDF de sortie.")
        redactions_by_source_page.setdefault((source_id, edit.page - 1), []).append(
            edit
        )
    redactions_by_output_page: dict[int, list[RedactionEdit]] = {}
    affected_source_forms = {
        (source_id, page_index)
        for (source_id, page_index), redactions in redactions_by_source_page.items()
        if page_index in source_forms[source_id]
        and intersects_form(
            readers[source_id].pages[page_index],
            [
                fitz.Rect(edit.rect.x0, edit.rect.y0, edit.rect.x1, edit.rect.y1)
                for edit in redactions
            ],
        )
    }
    affected_output_forms: set[int] = set()

    writer = PdfWriter()
    preserve_acroform = _can_preserve_acroform(plan, readers)
    preserve_catalog = preserve_acroform or (
        _has_original_page_order(plan, readers)
        and not plan.redactions
        and not any(_reader_has_acroform(reader) for reader in readers.values())
    )
    if preserve_catalog:
        writer.clone_document_from_reader(next(iter(readers.values())))

    form_values_by_source_page: dict[tuple[str, int], dict[str, str | list[str]]] = {}
    for form_value in plan.form_values:
        source_document_id = _resolve_source_document_id(
            form_value.source_document_id, readers
        )
        if form_value.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=f"La page {form_value.page} du champ {form_value.field_name!r} est invalide.",
            )
        form_values_by_source_page.setdefault(
            (source_document_id, form_value.page - 1), {}
        )[form_value.field_name] = form_value.value
    if form_values_by_source_page and not preserve_acroform:
        raise HTTPException(
            status_code=422,
            detail="Les champs AcroForm peuvent être sauvegardés tant que les pages du document ne sont pas réorganisées.",
        )

    form_lock_source_ids = {
        _resolve_source_document_id(form_lock.source_document_id, readers)
        for form_lock in plan.form_locks
        if form_lock.locked
    }
    if form_lock_source_ids and not preserve_acroform:
        raise HTTPException(
            status_code=422,
            detail="Le verrouillage AcroForm est disponible tant que les pages du document ne sont pas réorganisées.",
        )

    edits_by_source_page: dict[tuple[str, int], list[AddTextEdit]] = {}
    for edit in plan.edits:
        source_document_id = _resolve_source_document_id(
            edit.source_document_id,
            readers,
        )
        if edit.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"La page {edit.page} du bloc de texte {edit.id!r} " "est invalide."
                ),
            )
        edits_by_source_page.setdefault(
            (source_document_id, edit.page - 1),
            [],
        ).append(edit)

    native_text_edits_by_source_page: dict[tuple[str, int], list[NativeTextEdit]] = {}
    for edit in plan.native_text_edits:
        source_document_id = _resolve_source_document_id(
            edit.source_document_id, readers
        )
        if edit.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=f"La page {edit.page} du texte natif {edit.id!r} est invalide.",
            )
        native_text_edits_by_source_page.setdefault(
            (source_document_id, edit.page - 1), []
        ).append(edit)

    font_resources = _decode_font_resources(plan.font_resources)

    signature_images: dict[str, bytes] = {}
    for image in plan.signature_images:
        if image.id in signature_images:
            raise HTTPException(
                status_code=422,
                detail=f"L'identifiant d'image de signature {image.id!r} est dupliqué.",
            )
        signature_images[image.id] = _decode_signature_image(
            image, (image_binaries or {}).get(image.id)
        )
    if (
        sum(map(len, signature_images.values())) > MAX_IMAGE_SESSION_BYTES
        or sum(image.width * image.height * 4 for image in plan.signature_images)
        > MAX_IMAGE_SESSION_RGBA_BYTES
    ):
        raise HTTPException(
            status_code=413,
            detail="Le budget d’images du document est dépassé (192 Mio compressés / 512 Mio RGBA).",
        )

    signatures_by_source_page: dict[tuple[str, int], list[SignatureEdit]] = {}
    for signature in [*plan.signatures, *plan.images]:
        source_document_id = _resolve_source_document_id(
            signature.source_document_id,
            readers,
        )
        if signature.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"La page {signature.page} de la signature {signature.id!r} "
                    "est invalide."
                ),
            )
        if signature.image_id not in signature_images:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"L'image {signature.image_id!r} de la signature "
                    f"{signature.id!r} est introuvable."
                ),
            )
        signatures_by_source_page.setdefault(
            (source_document_id, signature.page - 1),
            [],
        ).append(signature)

    shapes_by_source_page: dict[tuple[str, int], list[ShapeEdit]] = {}
    for shape in plan.shapes:
        source_document_id = _resolve_source_document_id(
            shape.source_document_id,
            readers,
        )
        if shape.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=f"La page {shape.page} de la forme {shape.id!r} est invalide.",
            )
        shapes_by_source_page.setdefault(
            (source_document_id, shape.page - 1),
            [],
        ).append(shape)

    freehands_by_source_page: dict[tuple[str, int], list[FreehandEdit]] = {}
    for freehand in plan.freehands:
        source_document_id = _resolve_source_document_id(
            freehand.source_document_id, readers
        )
        if freehand.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=f"La page {freehand.page} du dessin {freehand.id!r} est invalide.",
            )
        freehands_by_source_page.setdefault(
            (source_document_id, freehand.page - 1), []
        ).append(freehand)

    text_markups_by_source_page: dict[tuple[str, int], list[TextMarkupEdit]] = {}
    for markup in plan.text_markups:
        source_document_id = _resolve_source_document_id(
            markup.source_document_id, readers
        )
        if markup.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=f"La page {markup.page} de l'annotation {markup.id!r} est invalide.",
            )
        text_markups_by_source_page.setdefault(
            (source_document_id, markup.page - 1), []
        ).append(markup)

    comments_by_source_page: dict[tuple[str, int], list[PdfCommentEdit]] = {}
    for comment in plan.comments:
        source_document_id = _resolve_source_document_id(
            comment.source_document_id, readers
        )
        if comment.page > len(readers[source_document_id].pages):
            raise HTTPException(
                status_code=422,
                detail=f"La page {comment.page} du commentaire {comment.id!r} est invalide.",
            )
        comments_by_source_page.setdefault(
            (source_document_id, comment.page - 1), []
        ).append(comment)

    edits_by_output_page: dict[int, list[AddTextEdit]] = {}
    signatures_by_output_page: dict[int, list[SignatureEdit]] = {}
    shapes_by_output_page: dict[int, list[ShapeEdit]] = {}
    freehands_by_output_page: dict[int, list[FreehandEdit]] = {}
    text_markups_by_output_page: dict[int, list[TextMarkupEdit]] = {}
    comments_by_output_page: dict[int, list[PdfCommentEdit]] = {}
    native_text_edits_by_output_page: dict[int, list[NativeTextEdit]] = {}
    form_values_by_output_page: dict[int, dict[str, str | list[str]]] = {}

    output_sources: list[tuple[str, int]] = []
    for output_page_index, page_plan in enumerate(plan.pages):
        source_document_id = _resolve_source_document_id(
            page_plan.source_document_id,
            readers,
        )
        reader = readers[source_document_id]
        page_stamps = stamps_by_source_page.get(
            (source_document_id, page_plan.source_page_index), []
        )
        if page_stamps:
            stamps_by_output_page[output_page_index] = page_stamps
        page_redactions = redactions_by_source_page.get(
            (source_document_id, page_plan.source_page_index), []
        )
        if page_redactions:
            redactions_by_output_page[output_page_index] = page_redactions
            if (
                source_document_id,
                page_plan.source_page_index,
            ) in affected_source_forms:
                affected_output_forms.add(output_page_index)

        if page_plan.source_page_index >= len(reader.pages):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"L'index de page {page_plan.source_page_index} est invalide "
                    f"pour le document {source_document_id!r}."
                ),
            )

        output_sources.append((source_document_id, page_plan.source_page_index))
        if not preserve_catalog:
            writer.add_page(reader.pages[page_plan.source_page_index])
        if page_plan.rotation:
            writer.pages[output_page_index].rotate(page_plan.rotation)
        page_edits = edits_by_source_page.get(
            (source_document_id, page_plan.source_page_index),
        )
        if page_edits:
            edits_by_output_page[output_page_index] = page_edits
        page_signatures = signatures_by_source_page.get(
            (source_document_id, page_plan.source_page_index),
        )
        if page_signatures:
            signatures_by_output_page[output_page_index] = page_signatures
        page_shapes = shapes_by_source_page.get(
            (source_document_id, page_plan.source_page_index),
        )
        if page_shapes:
            shapes_by_output_page[output_page_index] = page_shapes
        page_freehands = freehands_by_source_page.get(
            (source_document_id, page_plan.source_page_index)
        )
        if page_freehands:
            freehands_by_output_page[output_page_index] = page_freehands
        page_text_markups = text_markups_by_source_page.get(
            (source_document_id, page_plan.source_page_index)
        )
        if page_text_markups:
            text_markups_by_output_page[output_page_index] = page_text_markups
        page_comments = comments_by_source_page.get(
            (source_document_id, page_plan.source_page_index)
        )
        if page_comments:
            comments_by_output_page[output_page_index] = page_comments
        page_native_text_edits = native_text_edits_by_source_page.get(
            (source_document_id, page_plan.source_page_index)
        )
        if page_native_text_edits:
            native_text_edits_by_output_page[output_page_index] = page_native_text_edits
        page_form_values = form_values_by_source_page.get(
            (source_document_id, page_plan.source_page_index)
        )
        if page_form_values:
            form_values_by_output_page[output_page_index] = page_form_values

    if form_values_by_output_page:
        _apply_form_values_to_writer(writer, form_values_by_output_page)
    if form_lock_source_ids:
        _apply_acroform_read_only_lock(writer)
    apply_pdf_links(writer, readers, output_sources, plan.links, preserve_catalog)
    output = io.BytesIO()
    writer.write(output)
    composed = apply_visual_edits(
        output.getvalue(),
        edits_by_output_page,
        signatures_by_output_page,
        signature_images,
        export_warnings,
        shape_edits_by_output_page=shapes_by_output_page,
        freehand_edits_by_output_page=freehands_by_output_page,
        text_markup_edits_by_output_page=text_markups_by_output_page,
        comment_edits_by_output_page=comments_by_output_page,
        native_text_edits_by_output_page=native_text_edits_by_output_page,
        font_resources=font_resources,
        stamp_edits_by_output_page=stamps_by_output_page,
    )
    composed = _apply_secure_redactions(
        composed, redactions_by_output_page, affected_output_forms, export_warnings
    )
    return finalize_export(composed, plan.export_options)


def get_output_path(output_name: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    candidate = OUTPUT_DIR / output_name
    suffix = 1

    while candidate.exists():
        candidate = OUTPUT_DIR / f"{Path(output_name).stem}-{suffix}.pdf"
        suffix += 1

    return candidate


def _annotation_type_name(annotation: fitz.Annot) -> str:
    name = str(annotation.type[1]).lower().replace(" ", "_")
    return {
        "text": "text",
        "free_text": "free_text",
        "highlight": "highlight",
        "underline": "underline",
        "strike-out": "strikeout",
        "strikeout": "strikeout",
    }.get(name, "other")


def _form_field_type(
    widget: fitz.Widget,
) -> Literal["text", "checkbox", "radio", "combo", "list", "unsupported"]:
    return {
        "Text": "text",
        "CheckBox": "checkbox",
        "RadioButton": "radio",
        "ComboBox": "combo",
        "ListBox": "list",
    }.get(widget.field_type_string, "unsupported")


@app.post("/pdf/forms", response_model=dict[str, list[PdfFormFieldResponse]])
async def extract_pdf_form_fields(
    file: Annotated[UploadFile, File(description="PDF source")],
    page_index: Annotated[int, Form(alias="pageIndex", ge=0)],
) -> dict[str, list[PdfFormFieldResponse]]:
    """Extracts widgets for exactly one page; no document-wide widget cache."""
    source = await file.read()
    if not source:
        raise HTTPException(status_code=400, detail="Le fichier PDF est vide.")
    try:
        _validate_acroform_structure(source)
        with fitz.open(stream=source, filetype="pdf") as document:
            if page_index >= document.page_count:
                raise HTTPException(
                    status_code=422,
                    detail="La page de formulaire demandée est invalide.",
                )
            page = document[page_index]
            inverse = ~page.transformation_matrix
            fields: list[PdfFormFieldResponse] = []
            for widget in page.widgets() or []:
                flags = widget.field_flags
                button_states = (
                    widget.button_states().get("normal", [])
                    if widget.field_type_string in {"CheckBox", "RadioButton"}
                    else []
                )
                button_value = next(
                    (state for state in button_states if state != "Off"), None
                )
                value = widget.field_value or ""
                fields.append(
                    PdfFormFieldResponse(
                        id=f"form-{page_index}-{widget.xref}",
                        pageIndex=page_index,
                        name=widget.field_name or f"widget-{widget.xref}",
                        fieldType=_form_field_type(widget),
                        value=value,
                        rect=PdfEditRect(
                            x0=(widget.rect * inverse).x0,
                            y0=(widget.rect * inverse).y0,
                            x1=(widget.rect * inverse).x1,
                            y1=(widget.rect * inverse).y1,
                        ),
                        readOnly=bool(flags & 1),
                        required=bool(flags & 2),
                        multiline=bool(flags & 4096),
                        editable=bool(flags & 262144),
                        options=list(widget.choice_values or []),
                        buttonValue=button_value,
                    )
                )
            return {"fields": fields}
    except HTTPException:
        raise
    except (fitz.FileDataError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=422, detail="Les champs AcroForm du PDF sont illisibles."
        ) from error


@app.post("/pdf/annotations", response_model=dict[str, list[PdfAnnotationResponse]])
async def extract_pdf_annotations(
    file: Annotated[UploadFile, File(description="PDF source")],
) -> dict[str, list[PdfAnnotationResponse]]:
    source = await file.read()
    if not source:
        raise HTTPException(status_code=400, detail="Le fichier PDF est vide.")
    try:
        with fitz.open(stream=source, filetype="pdf") as document:
            annotations: list[PdfAnnotationResponse] = []
            for page_index, page in enumerate(document):
                page.set_rotation(0)
                annotation = page.first_annot
                inverse = ~page.transformation_matrix
                while annotation:
                    info = annotation.info or {}
                    rect = annotation.rect * inverse
                    vertices = (
                        annotation.vertices
                        if annotation.type[0] == fitz.PDF_ANNOT_HIGHLIGHT
                        else None
                    )
                    rects = None
                    if vertices and len(vertices) % 4 == 0:
                        rects = []
                        for start in range(0, len(vertices), 4):
                            points = [
                                fitz.Point(point) * inverse
                                for point in vertices[start : start + 4]
                            ]
                            xs, ys = zip(*points, strict=True)
                            rects.append(
                                PdfEditRect(
                                    x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys)
                                )
                            )
                    annotations.append(
                        PdfAnnotationResponse(
                            id=f"pdf-annot-{page_index}-{annotation.xref}",
                            pageIndex=page_index,
                            type=_annotation_type_name(annotation),
                            rect=PdfEditRect(
                                x0=rect.x0, y0=rect.y0, x1=rect.x1, y1=rect.y1
                            ),
                            content=str(info.get("content") or ""),
                            rects=rects,
                            appearanceHidden=bool(
                                annotation.flags
                                & (fitz.PDF_ANNOT_IS_HIDDEN | fitz.PDF_ANNOT_IS_NO_VIEW)
                            ),
                            author=(
                                str(info.get("title")) if info.get("title") else None
                            ),
                            createdAt=(
                                str(info.get("creationDate"))
                                if info.get("creationDate")
                                else None
                            ),
                            modifiedAt=(
                                str(info.get("modDate"))
                                if info.get("modDate")
                                else None
                            ),
                        )
                    )
                    annotation = annotation.next
            return {"annotations": annotations}
    except (fitz.FileDataError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=422, detail="Les annotations du PDF sont illisibles."
        ) from error


class RedactionIndexRequest(BaseModel):
    edits: list[AddTextEdit] = Field(default_factory=list, max_length=2000)
    native_text_edits: list[NativeTextEdit] = Field(
        default_factory=list, alias="nativeTextEdits", max_length=2000
    )
    font_resources: list[FontResourcePayload] = Field(
        default_factory=list, alias="fontResources", max_length=32
    )
    edited_only: bool = Field(default=False, alias="editedOnly")


@app.post("/pdf/redaction/index")
async def index_redaction_text(
    file: Annotated[UploadFile, File(description="PDF source")],
    options: Annotated[str, Form()] = "{}",
) -> StreamingResponse:
    try:
        request = RedactionIndexRequest.model_validate_json(options)
    except ValidationError as error:
        raise HTTPException(422, "Paramètres d’indexation invalides.") from error
    source = await file.read(100 * 1024 * 1024 + 1)
    if len(source) > 100 * 1024 * 1024:
        raise HTTPException(413, "L’indexation est limitée aux PDF de 100 Mio.")
    by_page: dict[int, list[AddTextEdit]] = {}
    native_by_page: dict[int, list[NativeTextEdit]] = {}
    for edit in request.edits:
        by_page.setdefault(edit.page - 1, []).append(edit)
    for edit in request.native_text_edits:
        native_by_page.setdefault(edit.page - 1, []).append(edit)

    async def stream():
        languages: str | None = None
        with fitz.open(stream=source, filetype="pdf") as document:
            indexes = (
                sorted(by_page.keys() | native_by_page.keys())
                if request.edited_only
                else range(document.page_count)
            )
            for batch in index_batches(
                indexes, batch_ocr=not request.edited_only and use_batched_ocr()
            ):
                native_by_index = {}
                needs_ocr = {}
                for index in batch:
                    page = document[index]
                    page.set_rotation(0)
                    native = text_lines(page)
                    native_by_index[index] = native
                    if not request.edited_only and (
                        page.get_image_info() or (not native and page.get_drawings())
                    ):
                        needs_ocr[index] = page

                if needs_ocr and languages is None:
                    try:
                        languages = await redaction_languages()
                    except (OcrError, RuntimeError, ValueError):
                        languages = ""

                recognized_batch = {}
                if languages and len(needs_ocr) > 1:
                    try:
                        recognized_batch = await recognize_bundled_pages(
                            list(needs_ocr.values()), languages
                        )
                    except (OcrError, OSError, RuntimeError, TimeoutError, ValueError):
                        # Qualify each page independently if a batch fails.
                        pass

                for index in batch:
                    native = native_by_index[index]
                    ocr = []
                    issue = None
                    if index in needs_ocr:
                        try:
                            if not languages:
                                raise ValueError("OCR indisponible")
                            recognized = recognized_batch.get(index)
                            if recognized is None:
                                recognized = await recognize_page(needs_ocr[index], languages)
                            ocr = without_text_overlap(recognized, native)
                            if not recognized:
                                issue = "aucun texte reconnu dans les zones visuelles"
                            else:
                                issue = "reconnaissance à vérifier"
                        except (OcrError, OSError, RuntimeError, TimeoutError, ValueError):
                            issue = "OCR indisponible ou en échec"
                    yield (
                        json.dumps(
                            {"page": index + 1, "native": native, "ocr": ocr, "issue": issue},
                            separators=(",", ":"),
                        )
                        + "\n"
                    )

    try:
        with fitz.open(stream=source, filetype="pdf") as document:
            if any(
                index >= document.page_count
                for index in by_page.keys() | native_by_page.keys()
            ):
                raise ValueError("Invalid page")
            if (
                document.is_encrypted
                or document.is_repaired
                or document.page_count > 2000
            ):
                raise ValueError("PDF unsupported")
    except (RuntimeError, ValueError) as error:
        raise HTTPException(
            422, "PDF illisible, protégé ou de plus de 2 000 pages."
        ) from error
    if request.edited_only:
        source = apply_visual_edits(
            source,
            by_page,
            {},
            {},
            native_text_edits_by_output_page=native_by_page,
            font_resources=_decode_font_resources(request.font_resources),
        )

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.post("/pdf/redaction/resolve")
async def resolve_redaction_search(
    file: Annotated[UploadFile, File(description="PDF source")],
    selections: Annotated[str, Form()],
) -> dict:
    try:
        request = ResolveMatches.model_validate_json(selections)
    except ValidationError as error:
        raise HTTPException(422, "Sélection d'occurrences invalide.") from error
    source = await file.read()
    _check_redaction_source(source)
    return resolve_matches(source, request)


@app.post("/pdf/export/organize", response_class=Response)
async def export_organize_pdf(
    plan: Annotated[str, Form(description="Plan d'organisation au format JSON")],
    files: Annotated[
        list[UploadFile] | None, File(description="PDF sources à organiser")
    ] = None,
    document_ids: Annotated[str | None, Form(alias="documentIds")] = None,
    file: Annotated[UploadFile | None, File(description="PDF source legacy")] = None,
    image_files: Annotated[list[UploadFile] | None, File(alias="imageFiles")] = None,
    image_ids: Annotated[str | None, Form(alias="imageIds")] = None,
    tagged_image_copy: Annotated[bool, Form(alias="taggedImageCopy")] = False,
) -> Response:
    source_files = files or ([] if file is None else [file])
    if not source_files:
        raise HTTPException(
            status_code=422, detail="Au moins un PDF source est requis."
        )

    for source_file in source_files:
        if source_file.content_type not in {None, "application/pdf"} and not (
            source_file.filename or ""
        ).lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400, detail="Les fichiers source doivent être des PDF."
            )

    organize_plan = parse_organize_plan(plan)
    image_binaries: dict[str, bytes] = {}
    if image_files:
        try:
            ids = json.loads(image_ids or "[]")
            expected = {image.id for image in organize_plan.signature_images}
            if (
                not isinstance(ids, list)
                or len(ids) != len(image_files)
                or len(ids) > 128
                or any(not isinstance(id_, str) for id_ in ids)
                or len(set(ids)) != len(ids)
                or set(ids) != expected
            ):
                raise ValueError("Image IDs do not match assets")
        except (ValueError, TypeError) as error:
            raise HTTPException(
                status_code=422,
                detail="Les ressources image ne correspondent pas au plan.",
            ) from error
        total = 0
        for image_id, upload in zip(ids, image_files, strict=True):
            binary = await upload.read(MAX_SIGNATURE_IMAGE_BYTES + 1)
            total += len(binary)
            if (
                len(binary) > MAX_SIGNATURE_IMAGE_BYTES
                or total > MAX_IMAGE_SESSION_BYTES
            ):
                raise HTTPException(
                    status_code=413,
                    detail="Le budget de lecture des images est dépassé.",
                )
            image_binaries[image_id] = binary
    source_document_ids = parse_document_ids(document_ids, len(source_files))
    sources = {
        document_id: await source_file.read()
        for document_id, source_file in zip(
            source_document_ids, source_files, strict=True
        )
    }

    if any(not source for source in sources.values()):
        raise HTTPException(status_code=400, detail="Un fichier PDF source est vide.")

    output_name = build_output_name(source_files[0].filename, organize_plan.output_name)
    export_warnings: list[ExportWarning | RasterizedRedactionWarning] = []
    if tagged_image_copy:
        copy = _try_tagged_image_copy(sources, organize_plan, generate=True)
        if not isinstance(copy, bytes):
            raise _redaction_error(
                "ce plan ou ce PDF ne permet pas une copie en images."
            )
        result = copy
        export_warnings.extend(
            RasterizedRedactionWarning(page=index + 1)
            for index in range(len(organize_plan.pages))
        )
    else:
        try:
            result = export_organized_pdf(
                sources, organize_plan, export_warnings, image_binaries
            )
        except HTTPException as error:
            if (
                error.status_code == 422
                and isinstance(error.detail, str)
                and error.detail.startswith("Biffage sécurisé refusé")
                and _try_tagged_image_copy(sources, organize_plan, generate=False)
            ):
                error.headers = {
                    **(error.headers or {}),
                    "X-Pdf-Tagged-Image-Copy": "available",
                }
            raise

    output_headers: dict[str, str] = {}
    if organize_plan.redactions:
        # All requested zones refer to composed pages and passed the secure rewrite.
        output_headers["X-Pdf-Secure-Redaction"] = "verified"
        logger.info(
            "redaction_verified zones=%d pages=%d",
            len(organize_plan.redactions),
            len(organize_plan.pages),
        )
    if export_warnings:
        output_headers["X-Pdf-Export-Warnings"] = json.dumps(
            [warning.model_dump(by_alias=True) for warning in export_warnings],
            ensure_ascii=True,
            separators=(",", ":"),
        )
    if organize_plan.save_to_output_dir:
        try:
            output_path = get_output_path(output_name)
            # Write/flush/close first, then create the destination atomically.
            descriptor, temporary_name = tempfile.mkstemp(dir=OUTPUT_DIR, suffix=".tmp")
            temporary_path = Path(temporary_name)
            try:
                with os.fdopen(descriptor, "wb") as temporary:
                    temporary.write(result)
                    temporary.flush()
                    os.fsync(temporary.fileno())
                while True:
                    try:
                        os.link(temporary_path, output_path)
                        break
                    except FileExistsError:
                        output_path = get_output_path(output_name)
            finally:
                temporary_path.unlink(missing_ok=True)
            output_name = output_path.name
            output_headers["X-Pdf-Output-Status"] = "saved"
        except OSError as error:
            logger.warning("pdf_output_write_failed errno=%s", error.errno)
            output_headers["X-Pdf-Output-Status"] = "warning"
            output_headers["X-Pdf-Output-Warning"] = (
                "La copie dans data/output a échoué ; le PDF est tout de même téléchargé."
            )

    return Response(
        content=result,
        media_type="application/pdf",
        headers={
            "Content-Disposition": build_content_disposition(output_name),
            **output_headers,
        },
    )
