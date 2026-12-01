"""Identify source Form placements and replace affected page content safely."""

from __future__ import annotations

import hashlib
import math
import re
from collections import defaultdict
from collections.abc import Iterable

import fitz
from pypdf import PageObject, Transformation
from pypdf.errors import PdfReadError
from pypdf.generic import (
    ArrayObject,
    ContentStream,
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

DPI = 200
MAX_PAGE_PIXELS = 24_000_000
MAX_TOTAL_PIXELS = 96_000_000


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


def intersects_form(page: PageObject, zones: Iterable[fitz.Rect]) -> bool:
    """Only prove a Form off-zone when its full transformed BBox is off-zone."""
    try:
        resources = page["/Resources"].get_object()
        xobjects = resources.get("/XObject", DictionaryObject()).get_object()
        contents = page.get_contents()
        if contents is None:
            return False
        matrix = Transformation()
        stack: list[Transformation] = []
        for operands, operator in contents.operations:
            if operator == b"q":
                stack.append(matrix)
            elif operator == b"Q":
                matrix = stack.pop()
            elif operator == b"cm":
                matrix = Transformation(tuple(map(float, operands))).transform(matrix)
            elif operator == b"Do":
                xobject = xobjects[operands[0]].get_object()
                if xobject.get("/Subtype") != "/Form":
                    continue
                x0, y0, x1, y1 = map(float, xobject["/BBox"])
                transform = Transformation(
                    tuple(map(float, xobject.get("/Matrix", (1, 0, 0, 1, 0, 0))))
                ).transform(matrix)
                points = [
                    transform.apply_on((x, y)) for x in (x0, x1) for y in (y0, y1)
                ]
                xs, ys = zip(*points, strict=True)
                bound = fitz.Rect(min(xs), min(ys), max(xs), max(ys))
                if not all(math.isfinite(value) for value in bound) or bound.is_empty:
                    return True
                if any(bound.intersects(rect) for rect in zones):
                    return True
    except (KeyError, IndexError, TypeError, ValueError, ArithmeticError, PdfReadError):
        return True
    return False


def related_raster_pages(document: fitz.Document, affected: set[int]) -> set[int]:
    """Close over shared Form and image resources so original streams cannot leak."""
    if not affected:
        return set()
    pages_by_resource: dict[int, set[int]] = defaultdict(set)
    resources_by_page = []
    for page in document:
        resources = {item[0] for item in page.get_xobjects()}
        resources.update(item[0] for item in page.get_images(full=True))
        resources.update(item[1] for item in page.get_images(full=True) if item[1])
        resources_by_page.append(resources)
        for xref in resources:
            pages_by_resource[xref].add(page.number)
    result = affected.copy()
    pending = list(affected)
    visited_resources: set[int] = set()
    while pending:
        for xref in resources_by_page[pending.pop()] - visited_resources:
            visited_resources.add(xref)
            for number in pages_by_resource[xref] - result:
                result.add(number)
                pending.append(number)
    return result


def stream_digest(document: fitz.Document, xref: int) -> bytes:
    return hashlib.sha256(document.xref_stream(xref)).digest()


def redacted_pixmap(page: fitz.Page, zones: list[fitz.Rect]) -> fitz.Pixmap:
    """Render an unrotated page and overwrite the source samples."""
    scale = DPI / 72
    pixmap = page.get_pixmap(dpi=DPI, colorspace=fitz.csRGB, alpha=False, annots=False)
    if pixmap.width * pixmap.height > MAX_PAGE_PIXELS:
        raise ValueError("Raster page exceeds budget")
    for rect in zones:
        # Include partial pixels at each edge. Never preserve original samples under the fill.
        box = fitz.IRect(
            math.floor(rect.x0 * scale),
            math.floor(rect.y0 * scale),
            math.ceil(rect.x1 * scale),
            math.ceil(rect.y1 * scale),
        )
        if not pixmap.set_rect(box, (0, 0, 0)):
            raise ValueError("Raster mask did not intersect the page")
    return pixmap


def rasterize_page(
    document: fitz.Document, number: int, zones: list[fitz.Rect]
) -> bytes:
    """Overwrite the pixels before building entirely new page resources."""
    page = document[number]
    rotation = page.rotation
    page.set_rotation(0)
    pixmap = redacted_pixmap(page, zones)
    xref = page.xref
    document.xref_set_key(xref, "Contents", "null")
    document.xref_set_key(xref, "Resources", "<<>>")
    document.xref_set_key(xref, "Thumb", "null")
    page.insert_image(page.rect, pixmap=pixmap, keep_proportion=False)
    page.set_rotation(rotation)
    return hashlib.sha256(pixmap.samples_mv).digest()


def export_tagged_image_copy(
    document: fitz.Document, zones: dict[int, list[fitz.Rect]]
) -> bytes:
    """Rebuild from masked RGB pixels. No objects are imported from the source."""
    expected: list[tuple[fitz.Rect, int, bytes]] = []
    with fitz.open() as image_pdf:
        for page in document:
            rotation = page.rotation
            page.set_rotation(0)
            pixels = redacted_pixmap(page, zones.get(page.number, []))
            target_page = image_pdf.new_page(
                width=page.rect.width, height=page.rect.height
            )
            image_xref = target_page.insert_image(
                target_page.rect, pixmap=pixels, keep_proportion=False
            )
            # The pixels are RGB already. Keep the output graph confined to page
            # instructions and image samples, including after garbage collection.
            image_pdf.xref_set_key(image_xref, "ColorSpace", "/DeviceRGB")
            target_page.set_rotation(rotation)
            expected.append(
                (target_page.rect, rotation, hashlib.sha256(pixels.samples_mv).digest())
            )
        output = image_pdf.tobytes(garbage=2, deflate=True, incremental=False)

    with fitz.open(stream=output, filetype="pdf") as verified:
        if verified.is_repaired or len(verified) != len(expected):
            raise ValueError("Invalid image copy")
        rendered_streams = set()
        for page, (size, rotation, digest) in zip(verified, expected, strict=True):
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
            if image.n != 3 or hashlib.sha256(image.samples_mv).digest() != digest:
                raise ValueError("Image copy does not match verified pixels")
            rendered_streams.update((contents[0], images[0][0]))
        if rendered_streams != {
            xref
            for xref in range(1, verified.xref_length())
            if verified.xref_is_stream(xref)
        }:
            raise ValueError("Unexpected streams in image copy")
    return output
