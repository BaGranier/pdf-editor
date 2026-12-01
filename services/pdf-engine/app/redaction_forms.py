"""Identify source Form placements and replace affected page content safely."""

from __future__ import annotations

import hashlib
import math
import re

import fitz
from pypdf.errors import PdfReadError
from pypdf.generic import (
    ArrayObject,
    ContentStream,
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

from fastapi import HTTPException

from app.export_options import (
    BALANCED_IMAGE_DPI,
    BALANCED_JPEG_QUALITY,
    SMALL_IMAGE_DPI,
    SMALL_JPEG_QUALITY,
    ExportOptions,
    finalize_export,
)

DPI = 200
MAX_PAGE_PIXELS = 24_000_000
MAX_TOTAL_PIXELS = 1_500_000_000
MAX_IMAGE_BYTES = 100 * 1024 * 1024


ALTERNATIVE_OPERATORS = frozenset({b"BDC", b"BMC", b"DP", b"MP"})
ALTERNATIVE_NAMES = frozenset({"/ActualText", "/Alt", "/OC"})
ALTERNATIVE_TOKENS = re.compile(
    rb"/(?:ActualText|Alt|OC)\b|\b(?:BDC|BMC|DP|MP)\b|/[^\s/]*#[0-9a-fA-F]{2}"
)
OPTIONAL_CONTENT_NAMES = frozenset({"/OC", "/OCG", "/OCMD"})
OPTIONAL_CONTENT_TOKENS = re.compile(rb"/(?:OC|OCG|OCMD)\b|/[^\s/]*#[0-9a-fA-F]{2}")
CONTENT_PARSE_ERRORS = (
    ArithmeticError,
    IndexError,
    KeyError,
    PdfReadError,
    RecursionError,
    TypeError,
    ValueError,
)


def _matching_name(value: object, names: frozenset[str]) -> str | None:
    if isinstance(value, NameObject):
        return str(value) if value in names else None
    if isinstance(value, DictionaryObject):
        for key, item in value.items():
            if name := _matching_name(key, names) or _matching_name(item, names):
                return name
    if isinstance(value, (list, ArrayObject)):
        for item in value:
            if name := _matching_name(item, names):
                return name
    return None


def alternative_content_marker(data: bytes) -> str | None:
    """Distinguish PDF operators and names from comments and literal text."""
    if not ALTERNATIVE_TOKENS.search(data):
        return None
    stream = DecodedStreamObject()
    stream.set_data(data)
    try:
        for operands, operator in ContentStream(stream, None).operations:
            if name := _matching_name(operands, ALTERNATIVE_NAMES):
                return name
            if operator in ALTERNATIVE_OPERATORS or operator == b"INLINE IMAGE":
                return operator.decode("ascii")
        return None
    except CONTENT_PARSE_ERRORS:
        return "unreadable"


def has_optional_content_marker(data: bytes) -> bool:
    if not OPTIONAL_CONTENT_TOKENS.search(data):
        return False
    stream = DecodedStreamObject()
    stream.set_data(data)
    try:
        return any(
            _matching_name(operands, OPTIONAL_CONTENT_NAMES)
            for operands, _ in ContentStream(stream, None).operations
        )
    except CONTENT_PARSE_ERRORS:
        return True


def redacted_pixmap(page: fitz.Page, zones: list[fitz.Rect], dpi: int) -> fitz.Pixmap:
    """Render an unrotated page and replace its sensitive pixels."""
    scale = dpi / 72
    pixmap = page.get_pixmap(dpi=dpi, colorspace=fitz.csRGB, alpha=False, annots=True)
    if pixmap.width * pixmap.height > MAX_PAGE_PIXELS:
        raise ValueError("Raster page exceeds budget")
    bounds = fitz.IRect(pixmap.irect)
    for rect in zones:
        # Include partial pixels at each edge. Never preserve original samples under the fill.
        box = fitz.IRect(
            math.floor(rect.x0 * scale),
            math.floor(rect.y0 * scale),
            math.ceil(rect.x1 * scale),
            math.ceil(rect.y1 * scale),
        )
        if not bounds.contains(box):
            raise ValueError("Invalid raster projection")
        # Remove antialiasing at the edge, including one extra pixel where available.
        box = fitz.IRect(box.x0 - 1, box.y0 - 1, box.x1 + 1, box.y1 + 1) & bounds
        if not pixmap.set_rect(box, (0, 0, 0)):
            raise ValueError("Raster mask did not intersect the page")
    return pixmap


def export_flattened_redaction(
    document: fitz.Document,
    zones: dict[int, list[fitz.Rect]],
    options: ExportOptions | None,
) -> bytes:
    """Rebuild from masked RGB pixels. No objects are imported from the source."""
    expected: list[tuple[fitz.Rect, int, tuple[int, int], bytes]] = []
    sizes = [
        math.ceil(page.rect.width * DPI / 72) * math.ceil(page.rect.height * DPI / 72)
        for page in document
    ]
    if (
        any(size <= 0 or size > MAX_PAGE_PIXELS for size in sizes)
        or sum(sizes) > MAX_TOTAL_PIXELS
    ):
        raise HTTPException(
            422, "Le PDF sécurisé aplati dépasse le budget de rendu à 200 DPI."
        )
    dpi, jpeg_quality = {
        "maximum": (DPI, None),
        "balanced": (BALANCED_IMAGE_DPI, BALANCED_JPEG_QUALITY),
        "small": (SMALL_IMAGE_DPI, SMALL_JPEG_QUALITY),
    }[options.quality if options is not None else "maximum"]
    stored_bytes = 0
    with fitz.open() as image_pdf:
        for page in document:
            rotation = page.rotation
            page.set_rotation(0)
            pixels = redacted_pixmap(page, zones.get(page.number, []), dpi)
            target_page = image_pdf.new_page(
                width=page.rect.width, height=page.rect.height
            )
            image_xref = target_page.insert_image(
                target_page.rect, pixmap=pixels, keep_proportion=False
            )
            # The pixels are RGB already. Keep the output graph confined to page
            # instructions and image samples, including after garbage collection.
            image_pdf.update_object(
                image_xref,
                f"<< /Type /XObject /Subtype /Image /ColorSpace /DeviceRGB "
                f"/Width {pixels.width} /Height {pixels.height} /BitsPerComponent 8 >>",
            )
            image_pdf.update_stream(image_xref, pixels.samples, compress=True)
            image_size = int(image_pdf.xref_get_key(image_xref, "Length")[1])
            if jpeg_quality is not None:
                # The encoder receives only the new, opaque, expurgated pixels.
                jpeg = pixels.tobytes("jpeg", jpg_quality=jpeg_quality)
                if len(jpeg) < image_size:
                    image_pdf.update_stream(image_xref, jpeg, compress=False)
                    image_pdf.xref_set_key(image_xref, "Filter", "/DCTDecode")
                    image_size = len(jpeg)
                    pixels = fitz.Pixmap(jpeg)
            stored_bytes += image_size
            if stored_bytes > MAX_IMAGE_BYTES:
                raise HTTPException(
                    422, "Le PDF sécurisé aplati dépasse la taille maximale de 100 Mio."
                )
            target_page.set_rotation(rotation)
            expected.append(
                (
                    target_page.rect,
                    rotation,
                    (pixels.width, pixels.height),
                    hashlib.sha256(pixels.samples_mv).digest(),
                )
            )
        output = image_pdf.tobytes(garbage=2, deflate=True, incremental=False)

    if options is not None:
        # Preserve the encoded images, including when encrypting the copy.
        output = finalize_export(output, options, verified_images=True)
    with fitz.open(stream=output, filetype="pdf") as verified:
        if verified.is_encrypted:
            if options is None or not verified.authenticate(
                options.owner_password.get_secret_value()
                or options.open_password.get_secret_value()
            ):
                raise ValueError("Cannot verify encrypted copy")
        if (
            verified.is_repaired
            or len(verified) != len(expected)
            or verified.xref_get_key(-1, "Prev")[0] != "null"
            or set(verified.xref_get_keys(verified.pdf_catalog())) != {"Type", "Pages"}
            or verified.xref_get_key(-1, "Info")[0] != "null"
        ):
            raise ValueError("Invalid image copy")
        rendered_streams = set()
        for page, (size, rotation, dimensions, digest) in zip(
            verified, expected, strict=True
        ):
            images = page.get_images(full=True)
            contents = page.get_contents()
            if (
                page.rect != size
                or page.rotation != rotation
                or len(contents) != 1
                or len(images) != 1
                or images[0][1]
                or page.get_xobjects()
                or page.get_fonts()
                or page.get_texttrace()
                or page.get_links()
                or page.first_annot
                or page.first_widget
            ):
                raise ValueError("Unexpected resources in image copy")
            image = fitz.Pixmap(verified, images[0][0])
            if (
                image.alpha
                or image.n != 3
                or (image.width, image.height) != dimensions
                or any(
                    verified.xref_get_key(images[0][0], key)[0] != "null"
                    for key in ("Mask", "SMask", "SMaskInData")
                )
                or hashlib.sha256(image.samples_mv).digest() != digest
            ):
                raise ValueError("Image copy does not match verified pixels")
            rendered_streams.update((contents[0], images[0][0]))
        if rendered_streams != {
            xref
            for xref in range(1, verified.xref_length())
            if verified.xref_is_stream(xref)
        }:
            raise ValueError("Unexpected streams in image copy")
    return output
