"""Generate minimal navigation and thumbnail cases from synthetic objects."""
from pathlib import Path
import zlib


FIXTURES = Path(__file__).with_name("fixtures")
URI = b"<< /Type /Action /S /URI /URI (mailto:qa@example.invalid) >>"
NAMES = b" /Names << /JavaScript << /Names [(synthetic) 9 0 R] >> >>"
FREE_NAMES = b" /Names << /JavaScript 9 0 R >> /Outlines 10 0 R"
SCRIPT = b"<< /S /JavaScript /JS (void 0;) >>"
RICH_CATALOG = (
    b" /Names 11 0 R /Outlines 10 0 R /Lang (en-GB)"
    b" /OpenAction [3 0 R /Fit]"
    b" /PageLabels << /Nums [0 << /P (QA-) /S /D /St 9 >>] >>"
)
RICH_NAMES = (
    b"<< /JavaScript 9 0 R /Dests"
    b" << /Names [(Alpha) [3 0 R /Fit] (Beta) [4 0 R /Fit]] >> >>"
)


def stream(dictionary, contents):
    return (
        b"<< " + dictionary + f" /Length {len(contents)} >>\n".encode()
        + b"stream\n" + contents + b"\nendstream"
    )


def pdf(*, names=None, inline_link=False, chained=False, thumbnail=None, navigation=None):
    catalog = b"<< /Type /Catalog /Pages 2 0 R" + (names or b"") + b" >>"
    first_page = b"<< /Type /Page /Parent 2 0 R /Contents 5 0 R"
    if inline_link:
        action = URI[:-2] + b"/Next 9 0 R >>" if chained else URI
        first_page += (
            b" /Annots [<< /Type /Annot /Subtype /Link /Rect [10 10 70 30]"
            b" /Border [0 0 0] /A " + action + b" >>]"
        )
    if thumbnail is not None:
        first_page += b" /Thumb " + thumbnail
    objects = [
        catalog,
        b"<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] "
        b"/MediaBox [0 0 96 64] /Resources << /Font << /F 7 0 R >> >> >>",
        first_page + b" >>",
        b"<< /Type /Page /Parent 2 0 R /Contents 6 0 R >>",
        stream(b"", b"BT /F 12 Tf 12 16 Td (Alpha) Tj ET"),
        stream(b"", b"BT /F 12 Tf 12 16 Td (Beta) Tj ET"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        stream(
            b"/Width 2 /Height 1 /BitsPerComponent 8 /ColorSpace /DeviceRGB "
            b"/Filter /FlateDecode",
            zlib.compress(bytes([255, 0, 0, 0, 0, 255])),
        ),
    ]
    if navigation is None:
        navigation = (None, None) if names == FREE_NAMES else (SCRIPT,)
    objects.extend(navigation)
    contents = b"%PDF-1.4\n%\xff\xff\xff\xff\n"
    offsets = []
    for index, obj in enumerate(objects, 1):
        if obj is None:
            offsets.append(None)
            continue
        offsets.append(len(contents))
        contents += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    cross_reference = len(contents)
    free = [i for i, offset in enumerate(offsets, 1) if offset is None]
    contents += f"xref\n0 {len(objects) + 1}\n{next(iter(free), 0):010d} 65535 f \n".encode()
    next_free = dict(zip(free, free[1:] + [0]))
    for i, offset in enumerate(offsets, 1):
        if offset is None:
            contents += f"{next_free[i]:010d} 00001 f \n".encode()
        else:
            contents += f"{offset:010d} 00000 n \n".encode()
    return contents + (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{cross_reference}\n%%EOF\n"
    ).encode()


def revise_script(contents, script):
    prev_xref = int(contents.rsplit(b"startxref\n", 1)[1].splitlines()[0])
    if script is None:
        first_free = 9
        entry = b"0000000010 00001 f \n"
    else:
        first_free = 10
        entry = f"{len(contents):010d} 00000 n \n".encode()
        contents += b"9 0 obj\n" + script + b"\nendobj\n"
    xref = len(contents)
    return (
        contents + f"xref\n0 1\n{first_free:010d} 65535 f \n9 1\n".encode() + entry
        + f"trailer\n<< /Size 11 /Root 1 0 R /Prev {prev_xref} >>\n".encode()
        + f"startxref\n{xref}\n%%EOF\n".encode()
    )


def cases():
    free = pdf(names=FREE_NAMES, inline_link=True)
    active_revision = revise_script(free, b"<< /Names [(sample) " + SCRIPT + b"] >>")
    return {
        "compat-active-names": pdf(names=NAMES),
        "compat-direct-link": pdf(inline_link=True),
        "compat-active-direct-link": pdf(names=NAMES, inline_link=True),
        "compat-free-names-direct-link": free,
        "compat-free-names-with-dests": pdf(
            names=RICH_CATALOG, inline_link=True, navigation=(None, None, RICH_NAMES),
        ),
        "compat-live-null-script": revise_script(free, b"null"),
        "compat-invalid-dests": pdf(
            names=b" /Names << /JavaScript 9 0 R /Dests 12 0 R >> /Outlines 10 0 R",
            inline_link=True, navigation=(None, None),
        ),
        "compat-live-script-revision": active_revision,
        "compat-free-script-revision": revise_script(active_revision, None),
        "compat-absent-names": pdf(
            names=b" /Names << /JavaScript 12 0 R >> /Outlines 13 0 R", inline_link=True,
        ),
        "compat-unreadable-script": pdf(
            names=FREE_NAMES, inline_link=True, navigation=(b"unreadable-token", None),
        ),
        "compat-unreadable-outlines": pdf(
            names=FREE_NAMES, inline_link=True, navigation=(None, b"unreadable-token"),
        ),
        "compat-chained-direct-link": pdf(inline_link=True, chained=True),
        "compat-thumbnail": pdf(thumbnail=b"8 0 R"),
        "compat-nonimage-thumbnail": pdf(thumbnail=b"4 0 R"),
    }


def main():
    FIXTURES.mkdir(exist_ok=True)
    for name, contents in cases().items():
        (FIXTURES / f"{name}.pdf").write_bytes(contents)


if __name__ == "__main__":
    main()
