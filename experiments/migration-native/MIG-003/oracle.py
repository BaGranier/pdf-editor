"""Read-only PDF corpus observations. No application import or PDF evaluation."""

from __future__ import annotations

import hashlib
import json
import struct
import subprocess
from pathlib import Path

from pypdf import PdfReader
from pypdf.generic import (
    ArrayObject,
    ContentStream,
    IndirectObject,
    NullObject,
    StreamObject,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text())


def qpdf(path: Path, *options: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["qpdf", *options, str(path)], capture_output=True, timeout=30, check=False
    )


def pdf(path: Path) -> PdfReader:
    result = qpdf(path, "--check")
    assert result.returncode == 0, f"{path.name}: qpdf --check exit {result.returncode}"
    return PdfReader(path, strict=True)


def render(path: Path, page: int, output: Path, dpi: int = 144) -> bytes:
    result = subprocess.run(
        [
            "pdftoppm",
            "-r",
            str(dpi),
            "-cropbox",
            "-f",
            str(page),
            "-l",
            str(page),
            "-singlefile",
            str(path),
            str(output),
        ],
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0 and not result.stderr, f"Poppler: {path.name}"
    return output.with_suffix(".ppm").read_bytes()


def ppm(data: bytes) -> tuple[int, int, bytes]:
    magic, dims, max_color, data = data.split(b"\n", 3)
    assert magic == b"P6" and max_color == b"255"
    width, height = (int(value) for value in dims.split())
    assert len(data) == width * height * 3
    return width, height, data


def encrypted(path: Path, password: str, *, owner: bool) -> dict:
    result = qpdf(path, f"--password={password}", "--check")
    assert result.returncode == 0, f"{path.name}: authorized check"
    result = qpdf(path, f"--password={password}", "--json", "--json-key=encrypt")
    assert result.returncode == 0
    data = json.loads(result.stdout)["encrypt"]
    assert data["encrypted"] and data["ownerpasswordmatched"] is owner
    assert data["userpasswordmatched"] is not owner
    params = data["parameters"]
    assert (params["method"], params["bits"], params["R"], params["V"]) == (
        "AESv3",
        256,
        6,
        5,
    )
    # Exclude recovered passwords, file IDs, and key data from all observations.
    return {"permissions": params["P"], "capabilities": data["capabilities"]}


def geometry(page) -> dict:
    return {
        "media": [float(x) for x in page.mediabox],
        "crop": [float(x) for x in page.cropbox],
        "rotation": page.rotation,
        "unit": float(page.user_unit),
    }


def image_records(page) -> list:
    """Follow Form XObjects for the synthetic OCR and conversion cases."""
    result = []

    def visit(resources, ancestors=frozenset()):
        for ref in resources["/XObject"].values() if "/XObject" in resources else ():
            obj = ref.get_object()
            if obj.get("/Subtype") == "/Image":
                result.append([obj["/Width"], obj["/Height"], sha(obj.get_data())])
            elif obj.get("/Subtype") == "/Form":
                assert ref.idnum not in ancestors
                visit(obj.get("/Resources", {}).get_object(), ancestors | {ref.idnum})

    visit(page["/Resources"])
    return result


def page_records(reader: PdfReader) -> list[dict]:
    return [
        {
            **geometry(page),
            "text": page.extract_text().strip(),
            "images": image_records(page),
            "annotations": [
                str(ref.get_object()["/Subtype"]) for ref in page.get("/Annots", [])
            ],
        }
        for page in reader.pages
    ]


def inspect_geometry(record: dict, expected: dict) -> None:
    assert record["media"] == expected["media"]
    assert record["crop"] == expected.get("crop", expected["media"])
    assert record["rotation"] == expected.get("rotation", 0)
    assert record["unit"] == expected.get("unit", 1)
    if "text" in expected:
        assert all(text in record["text"] for text in expected["text"])
        if not expected["text"]:
            assert not record["text"]
    if "images" in expected:
        assert len(record["images"]) == expected["images"]


def ref_id(ref: IndirectObject) -> tuple[int, int]:
    return ref.idnum, ref.generation


def destination(target, reader: PdfReader) -> list:
    if isinstance(target, str):
        dest = reader.named_destinations[target]
        return [reader.get_destination_page_number(dest) + 1, str(dest.typ)]
    assert isinstance(target, ArrayObject)
    pages = [ref_id(p.indirect_reference) for p in reader.pages]
    return [
        pages.index(ref_id(target[0])) + 1,
        str(target[1]),
        *[None if isinstance(x, NullObject) else x for x in target[2:]],
    ]


def widget(annotation, reader: PdfReader, ref: IndirectObject) -> dict:
    fields = reader.root_object["/AcroForm"]["/Fields"]
    present = annotation.raw_get("/Parent") if "/Parent" in annotation else ref
    assert ref_id(present) in [
        ref_id(f) for f in fields
    ], "widget parent outside AcroForm"
    field = present.get_object()
    if present != ref:
        assert ref in field["/Kids"], "widget missing from /Kids"
    appearance = annotation["/AP"]["/N"]
    return {
        "name": str(field["/T"]),
        "type": str(field["/FT"]),
        "value": str(field["/V"]),
        "flags": field.get("/Ff", 0),
        "rect": list(annotation["/Rect"]),
        "annotation_flags": annotation.get("/F", 0),
        "appearance": "form"
        if isinstance(appearance, StreamObject)
        else sorted(appearance),
        "state": str(annotation["/AS"]) if "/AS" in annotation else None,
        "choices": [str(choice) for choice in field.get("/Opt", [])],
        "inherited": present != ref and "/V" not in annotation,
    }


def gref(reader: PdfReader, expected: dict) -> None:
    pages = page_records(reader)
    assert len(pages) == len(expected["pages"])
    for record, page_expected in zip(pages, expected["pages"], strict=True):
        inspect_geometry(record, page_expected)
    number = expected["annotated_page"]
    page = reader.pages[number - 1]
    refs = page["/Annots"]
    annotations = [ref.get_object() for ref in refs]
    assert [str(a["/Subtype"]) for a in annotations] == expected[
        "annots"
    ], "annotation inventory"
    for annotation in annotations:
        if "/P" in annotation:
            assert ref_id(annotation.raw_get("/P")) == ref_id(page.indirect_reference)
    note, popup, link, field, self_link = annotations
    assert [
        note["/NM"],
        note["/T"],
        note["/Contents"],
        note["/F"],
        list(note["/Rect"]),
    ] == expected["note"]
    assert ref_id(note.raw_get("/Popup")) == ref_id(refs[1])
    assert ref_id(popup.raw_get("/Parent")) == ref_id(refs[0])
    assert popup["/F"] == 2 and not popup["/Open"].value
    assert list(popup["/Rect"]) == [142, 82, 206, 110]
    assert (
        widget(field, reader, refs[3]) == expected["widget"]
    ), "field value/appearance"
    assert expected["widget"]["value"].encode() in field["/AP"]["/N"].get_data()
    assert list(link["/QuadPoints"]) == [48, 130, 147, 130, 48, 115, 147, 115]
    assert list(link["/Rect"]) == [48, 115, 147, 130] and link["/F"] == 0
    assert destination(link["/Dest"], reader) == expected["target"], "link target"
    assert destination(self_link["/Dest"], reader) == [number, "/Fit"]
    group = page["/Group"]
    assert (group["/S"], group["/CS"], group["/I"].value, group["/K"].value) == (
        "/Transparency",
        "/DeviceRGB",
        True,
        False,
    )
    assert page["/Resources"]["/ExtGState"]["/Half"]["/ca"] == 0.5
    assert pages[number - 1]["images"][0][2] == expected["pixels_sha256"]
    if expected["shares_with"]:
        first = reader.pages[expected["shares_with"] - 1]
        assert ref_id(first["/Resources"]["/XObject"].raw_get("/Im")) == ref_id(
            page["/Resources"]["/XObject"].raw_get("/Im")
        )


def legacy_gref(reader: PdfReader, expected: dict) -> None:
    page = reader.pages[0]
    annotations = page["/Annots"]
    if "widgets" in expected:
        assert [x.get_object()["/Subtype"] for x in annotations] == ["/Widget"] * 6
        assert reader.root_object["/AcroForm"]["/Fields"] == annotations
        assert [
            widget(ref.get_object(), reader, ref) for ref in annotations
        ] == expected["widgets"]
        return
    assert [x.get_object()["/Subtype"] for x in annotations] == ["/Link"] * 6
    for ref, item in zip(annotations, expected["links"], strict=True):
        annotation = ref.get_object()
        assert list(annotation["/Rect"]) == item["rect"]
        assert ref_id(annotation.raw_get("/P")) == ref_id(page.indirect_reference)
        action = annotation["/A"]
        assert action["/S"] == item["kind"]
        observed = (
            destination(action["/D"], reader)
            if item["kind"] == "/GoTo"
            else action[item["key"]]
        )
        assert observed == item["target"]
    assert [str(key) for key in reader.named_destinations] == ["section-quatre"]
    root, children = reader.outline
    assert root.title == "Chapitre synthétique"
    assert reader.get_destination_page_number(root) == 1
    assert children[0].title == "Sous-section synthétique"
    assert reader.get_destination_page_number(children[0]) == 3


def image_file(path: Path) -> dict:
    raw = path.read_bytes()
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        assert raw[12:16] == b"IHDR"
        width, height = struct.unpack_from(">II", raw, 16)
        return {
            "dimensions": [width, height],
            "orientation": None,
            "color_type": raw[25],
        }
    assert raw.startswith(b"\xff\xd8")
    index = 2
    orientation = None
    while index < len(raw):
        marker, size = struct.unpack_from(">HH", raw, index)
        part = raw[index + 4 : index + 2 + size]
        if marker == 0xFFE1 and part.startswith(b"Exif\x00\x00II"):
            assert part[16:18] == b"\x12\x01"
            orientation = struct.unpack_from("<H", part, 24)[0]
        if marker in (0xFFC0, 0xFFC1, 0xFFC2):
            height, width = struct.unpack_from(">HH", part, 1)
            return {"dimensions": [width, height], "orientation": orientation}
        index += 2 + size
    raise AssertionError("JPEG missing SOF")


def signature(reader: PdfReader, raw: bytes) -> None:
    field = reader.root_object["/AcroForm"]["/Fields"][0].get_object()
    assert field["/FT"] == "/Sig"
    value = field["/V"]
    initial, start, end, suffix = value["/ByteRange"]
    assert initial == 0 and 0 < start < end and end + suffix == len(raw)
    assert raw[start:end] == b"<" + b"00" * 64 + b">"
    assert value["/Contents"].original_bytes == bytes(64)


def exp_source(reader: PdfReader, raw: bytes, variant: str) -> None:
    root = reader.root_object
    page = reader.pages[0]
    content = page.get_contents().get_data()
    for channel in ("GLYPH", "OCR", "ALT"):
        assert f"EXP {channel} {variant}".encode() in content
    assert b"3 Tr" in content and b"BI /W 1" in content and b"/ActualText" in content
    images = page["/Resources"]["/XObject"]
    assert (
        images["/Image"].get_data()
        == bytes.fromhex("f01020" if variant == "A" else "10f020") * 4
    )
    assert f"EXP FORM {variant}".encode() in images["/Form"].get_data()
    assert (
        str(root["/OCProperties"]["/OCGs"][0].get_object()["/Name"])
        == f"EXP OCG {variant}"
    )
    assert root["/OCProperties"]["/D"]["/OFF"] == root["/OCProperties"]["/OCGs"]
    assert reader.attachments["qa.txt"] == [f"EXP ATTACH {variant}".encode()]
    fields = root["/AcroForm"]["/Fields"]
    assert fields[0].get_object()["/V"] == f"EXP FIELD {variant}"
    assert (
        f"EXP XFA {variant}".encode()
        in root["/AcroForm"]["/XFA"][1].get_object().get_data()
    )
    assert page["/Annots"][0].get_object()["/Contents"] == f"EXP ANNOT {variant}"
    assert reader.metadata.title == f"EXP META {variant}"
    assert b"/Prev" in raw and raw.count(b"%%EOF") == 2
    assert f"EXP OLD {variant}".encode() in raw


def exp_clean(reader: PdfReader, raw: bytes, path: Path) -> None:
    result = qpdf(path, "--json", "--json-key=qpdf")
    assert result.returncode == 0
    _, structure = json.loads(result.stdout)["qpdf"]
    assert set(structure) == {
        "trailer",
        "obj:1 0 R",
        "obj:2 0 R",
        "obj:3 0 R",
        "obj:4 0 R",
        "obj:5 0 R",
    }, "extra objects, including unreachable streams"
    assert raw.count(b"%%EOF") == 1 and b"/Prev" not in raw
    assert structure["trailer"]["value"] == {"/Root": "1 0 R", "/Size": 6}
    assert structure["obj:1 0 R"]["value"] == {"/Type": "/Catalog", "/Pages": "2 0 R"}
    assert structure["obj:2 0 R"]["value"] == {
        "/Type": "/Pages",
        "/Count": 1,
        "/Kids": ["3 0 R"],
    }
    assert structure["obj:3 0 R"]["value"] == {
        "/Type": "/Page",
        "/Parent": "2 0 R",
        "/MediaBox": [0, 0, 172, 232],
        "/Resources": {"/XObject": {"/Im": "5 0 R"}},
        "/Contents": "4 0 R",
    }
    assert set(structure["obj:4 0 R"]["stream"]["dict"]) == {"/Length"}
    assert len(reader.pages) == 1
    page = reader.pages[0]
    resources = page["/Resources"]
    im = resources["/XObject"]["/Im"]
    assert set(im) == {
        "/Type",
        "/Subtype",
        "/ColorSpace",
        "/BitsPerComponent",
        "/Width",
        "/Height",
        "/Filter",
    }
    assert (
        im["/Width"],
        im["/Height"],
        im["/BitsPerComponent"],
        im["/ColorSpace"],
    ) == (
        4,
        2,
        8,
        "/DeviceRGB",
    )
    assert im.get_data() == bytes.fromhex("c02020 000000 000000 2020c0") * 2
    operators = ContentStream(page["/Contents"], reader).operations
    assert operators == [
        ([], b"q"),
        ([172, 0, 0, 232, 0, 0], b"cm"),
        (["/Im"], b"Do"),
        ([], b"Q"),
    ]
    assert "EXP" not in page.extract_text()
