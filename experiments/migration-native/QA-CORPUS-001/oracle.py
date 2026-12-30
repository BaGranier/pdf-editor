"""Read-only checks on synthetic fixtures and their future exports."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageChops
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from pypdf.generic import ArrayObject, ContentStream, IndirectObject, NullObject

HERE = Path(__file__).resolve().parent
DPI = 144
NAMESPACE = {"x": "http://www.w3.org/1999/xhtml"}
SHOW = {b"Tj", b"TJ", b"'", b'"'}
PAINT = {b"S", b"s", b"f", b"F", b"f*", b"B", b"B*", b"b", b"b*", b"sh"}
DEST_ARGS = {
    "/XYZ": 3,
    "/Fit": 0,
    "/FitH": 1,
    "/FitV": 1,
    "/FitR": 4,
    "/FitB": 0,
    "/FitBH": 1,
    "/FitBV": 1,
}


class CheckError(Exception):
    """The candidate differs from the declared expectation."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CheckError(message)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def checked_source(source: Path, expected_sha: str) -> None:
    require(digest(source) == expected_sha, "source: SHA-256 modifié")


def run_tool(name: str, *args: str | Path) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run([name, *args], capture_output=True, timeout=30, check=False)


def extract(path: Path, *, allow_warnings: bool = False) -> list:
    result = run_tool(
        "pdftotext", "-cropbox", "-bbox-layout", "-enc", "UTF-8", path, "-"
    )
    require(result.returncode == 0, f"texte: Poppler code {result.returncode}")
    require(allow_warnings or not result.stderr, "texte: avertissement Poppler")
    xml = ElementTree.fromstring(result.stdout)
    return xml.findall(".//x:page", NAMESPACE)


def words(page) -> list[tuple[str, tuple[float, ...]]]:
    return [
        (
            unicodedata.normalize("NFC", word.text or ""),
            tuple(float(word.attrib[key]) for key in ("xMin", "yMin", "xMax", "yMax")),
        )
        for word in page.findall(".//x:word", NAMESPACE)
    ]


def inside(box: tuple[float, ...], zone: list[float]) -> bool:
    x0, y0, x1, y1 = box
    left, top, right, bottom = zone
    return left <= x0 <= x1 <= right and top <= y0 <= y1 <= bottom


def render(path: Path, page: int, *, allow_warnings: bool = False) -> Image.Image:
    result = run_tool(
        "pdftoppm",
        "-cropbox",
        "-r",
        str(DPI),
        "-f",
        str(page),
        "-l",
        str(page),
        "-singlefile",
        path,
    )
    require(
        result.returncode == 0 and result.stdout,
        f"rendu: Poppler code {result.returncode}",
    )
    require(allow_warnings or not result.stderr, "rendu: avertissement Poppler")
    with Image.open(io.BytesIO(result.stdout)) as raster:
        return raster.convert("RGB")


def visual_equal(
    candidate: Image.Image, reference: Image.Image, *, tolerance: int = 0, region=None
) -> None:
    require(candidate.size == reference.size, "rendu: dimensions divergentes")
    if region is not None:
        candidate, reference = candidate.crop(region), reference.crop(region)
    extrema = ImageChops.difference(candidate, reference).getextrema()
    require(max(high for _, high in extrema) <= tolerance, "rendu: pixels divergents")


def content(page, reader: PdfReader) -> tuple[set[int], int]:
    modes: set[int] = set()
    vector_count = 0

    def visit(objects, resources, mode: int = 0, ancestors: tuple = ()) -> None:
        nonlocal vector_count
        stack = []
        for args, operation in ContentStream(objects, reader).operations:
            if operation == b"q":
                stack.append(mode)
            elif operation == b"Q":
                require(bool(stack), "structure: état graphique non équilibré")
                mode = stack.pop()
            elif operation == b"Tr":
                mode = int(args[0])
            elif operation in SHOW:
                modes.add(mode)
            elif operation in PAINT:
                vector_count += 1
            elif operation == b"Do":
                ref = resources["/XObject"].raw_get(args[0])
                obj = ref.get_object()
                if obj.get("/Subtype") == "/Form":
                    require(ref not in ancestors, "structure: Form XObject récursif")
                    visit(
                        obj,
                        obj.get("/Resources", resources).get_object(),
                        mode,
                        (*ancestors, ref),
                    )
        require(not stack, "structure: état graphique non équilibré")

    if (objects := page.get_contents()) is not None:
        visit(objects, page["/Resources"])
    return modes, vector_count


def xobjects(
    page,
) -> tuple[list[tuple[int, int, IndirectObject]], list[IndirectObject]]:
    resources = page["/Resources"].get("/XObject")
    images, forms = [], []
    if resources is not None:
        for ref in resources.get_object().values():
            obj = ref.get_object()
            if obj.get("/Subtype") == "/Image":
                images.append((int(obj["/Width"]), int(obj["/Height"]), ref))
            if obj.get("/Subtype") == "/Form":
                forms.append(ref)
    return images, forms


def check_page(
    path: Path, reader: PdfReader, index: int, identity: str, want: dict, extracted
) -> None:
    page = reader.pages[index - 1]
    require(list(page.mediabox) == want["media"], f"géométrie: {identity} MediaBox")
    require(
        list(page.cropbox) == want.get("crop", want["media"]),
        f"géométrie: {identity} CropBox",
    )
    require(
        page.rotation % 360 == want.get("rotation", 0),
        f"géométrie: {identity} rotation",
    )
    require(
        float(page.user_unit) == want.get("unit", 1), f"géométrie: {identity} UserUnit"
    )
    modes, vector_count = content(page, reader)
    poppler_words = words(extracted)
    text_class = want["text_class"]
    if text_class == "scan":
        require(
            not modes and not poppler_words and not page.extract_text().strip(),
            f"couche: {identity} scan attendu sans texte",
        )
    elif text_class == "invisible":
        require(
            modes == {3} and bool(poppler_words), f"couche: {identity} texte invisible"
        )
    elif text_class == "digital":
        require(
            bool(modes) and modes <= {0, 1, 2, 4, 5, 6} and bool(poppler_words),
            f"couche: {identity} texte visible",
        )
    else:
        raise CheckError(f"attente: classe {text_class} inconnue")
    if "identity_text" in want:
        require(
            any(text == want["identity_text"] for text, _ in poppler_words),
            f"organisation: identité {identity} absente à la page {index}",
        )
    if "vector_min" in want:
        require(
            vector_count >= want["vector_min"],
            f"graphisme: {identity} peinture vectorielle",
        )
    for term, zone in want.get("words", {}).items():
        matches = [box for text, box in poppler_words if text == term]
        require(bool(matches), f"texte: {identity} mot {term!r} absent")
        require(
            any(inside(box, zone) for box in matches),
            f"texte: {identity} géométrie de {term!r}",
        )
    if "transcript" in want and text_class == "invisible":
        score = ocr_metrics(
            "\n".join(want["transcript"]), " ".join(t for t, _ in poppler_words)
        )
        require(
            score["character_errors"] == score["word_errors"] == 0,
            f"texte: {identity} transcription synthétique divergente",
        )
    images, forms = xobjects(page)
    if "images" in want:
        require(
            sorted([w, h] for w, h, _ in images) == sorted(want["images"]),
            f"ressources: {identity} inventaire images",
        )
    if "forms" in want:
        require(
            len(forms) == want["forms"],
            f"ressources: {identity} nombre de Form XObjects",
        )
    if want.get("cid"):
        fonts = page["/Resources"]["/Font"].values()
        matches = []
        for obj in fonts:
            font = obj.get_object()
            if font.get("/Subtype") == "/Type0":
                descendant = font["/DescendantFonts"][0].get_object()
                matches.append(
                    font.get("/Encoding") == "/Identity-H"
                    and bool(font["/ToUnicode"].get_data())
                    and descendant.get("/Subtype") == "/CIDFontType2"
                    and bool(descendant["/FontDescriptor"]["/FontFile2"].get_data())
                )
        require(any(matches), f"ressources: {identity} CID incorporé et ToUnicode")
    if "render" in want:
        display = render(path, index)
        width, height = want["render"]
        require(display.size == (width, height), f"rendu: {identity} dimensions")
        for probe in want.get("pixels", []):
            sx, sy = probe["xy"]
            observed = display.getpixel((round(sx * DPI / 72), round(sy * DPI / 72)))
            require(
                max(abs(a - b) for a, b in zip(observed, probe["rgb"], strict=True))
                <= probe.get("tolerance", 2),
                f"rendu: {identity} sonde {sx},{sy} divergente {observed}",
            )


def relations(reader: PdfReader, *, tree_shape: bool) -> dict:
    root = reader.root_object
    pages = {
        page.indirect_reference: index for index, page in enumerate(reader.pages, 1)
    }
    named: dict = {}
    visited: set = set()

    def node(ref) -> tuple[list[str], int]:
        require(
            not isinstance(ref, IndirectObject) or ref not in visited,
            "relations: arbre nommé cyclique ou enfant partagé",
        )
        if isinstance(ref, IndirectObject):
            visited.add(ref)
        obj = ref.get_object()
        raw = obj.get("/Names")
        kids = obj.get("/Kids")
        require(
            (raw is None) != (kids is None), "relations: nœud de destinations invalide"
        )
        depth = 1
        if raw is not None:
            require(len(raw) % 2 == 0, "relations: paires du NameTree incomplètes")
            keys = [str(key) for key in raw[::2]]
            for key, value in zip(keys, raw[1::2], strict=True):
                require(key not in named, "relations: destination nommée en double")
                dest = value.get_object()
                named[key] = dest if isinstance(dest, ArrayObject) else dest["/D"]
        else:
            children = [node(kid) for kid in kids]
            require(bool(children), "relations: branche sans enfant")
            keys = [key for child, _ in children for key in child]
            depth += max(level for _, level in children)
        require(keys == sorted(keys), "relations: ordre du NameTree invalide")
        if "/Limits" in obj:
            require(
                bool(keys) and list(obj["/Limits"]) == [keys[0], keys[-1]],
                "relations: bornes du NameTree invalides",
            )
        return keys, depth

    names = root.get("/Names", {}).get_object() if "/Names" in root else {}
    depth = 0
    if "/Dests" in names:
        _, depth = node(names.raw_get("/Dests"))
    if "/Dests" in root:
        for key, value in root["/Dests"].items():
            value = value.get_object()
            name = str(key).removeprefix("/")
            require(name not in named, "relations: destination nommée en double")
            named[name] = value if isinstance(value, ArrayObject) else value["/D"]

    def resolve(dest) -> list:
        dest = dest.get_object()
        if not isinstance(dest, ArrayObject):
            key = str(dest).removeprefix("/")
            require(key in named, f"relations: destination nommée non résolue {key}")
            return ["named", key, *direct(named[key])]
        return ["direct", *direct(dest)]

    def direct(dest) -> list:
        require(
            isinstance(dest, ArrayObject) and len(dest) >= 2,
            "relations: destination malformée",
        )
        target, kind = dest[:2]
        require(
            isinstance(target, IndirectObject) and target in pages,
            "relations: cible hors arbre des pages",
        )
        require(
            kind in DEST_ARGS and len(dest) == 2 + DEST_ARGS[kind],
            "relations: type de destination ou nombre d’arguments",
        )
        values = [
            None if isinstance(value, NullObject) else float(value)
            for value in dest[2:]
        ]
        return [pages[target], str(kind), *values]

    def action(obj, key: str = "/A"):
        require("/AA" not in obj, "relations: action additionnelle hors profil")
        if "/Dest" in obj:
            require(key not in obj, "relations: destination et action concurrentes")
            return resolve(obj["/Dest"])
        if key not in obj:
            return None
        target = obj[key]
        if isinstance(target, ArrayObject):
            require(key == "/OpenAction", "relations: action malformée")
            return resolve(target)
        require("/Next" not in target, "relations: chaîne d’actions hors profil")
        if target.get("/S") == "/GoTo":
            return resolve(target["/D"])
        if target.get("/S") == "/URI" and key != "/OpenAction":
            return ["uri", str(target["/URI"])]
        raise CheckError("relations: action hors profil passif")

    outlines = []
    outline_seen = set()

    def walk(ref, parent, level: int, last) -> None:
        previous = None
        while ref is not None:
            require(
                isinstance(ref, IndirectObject) and ref not in outline_seen,
                "relations: cycle des signets ou référence non indirecte",
            )
            outline_seen.add(ref)
            item = ref.get_object()
            require(
                item.get("/Parent") == parent and item.get("/Prev") == previous,
                "relations: parenté des signets",
            )
            outlines.append([level, str(item["/Title"]), action(item)])
            if "/First" in item:
                walk(item.get("/First"), ref, level + 1, item.get("/Last"))
            previous = ref
            ref = item.get("/Next")
        require(previous == last, "relations: dernier signet mal référencé")

    if "/Outlines" in root:
        outline_ref = root.raw_get("/Outlines")
        outline = outline_ref.get_object()
        require(not isinstance(outline, NullObject), "relations: /Outlines non résolu")
        walk(outline.get("/First"), outline_ref, 0, outline.get("/Last"))

    annotations = []
    for index, page in enumerate(reader.pages, 1):
        require("/AA" not in page, "relations: action de page hors profil")
        for ref in page.get("/Annots", []):
            obj = ref.get_object()
            if "/P" in obj:
                require(
                    obj.get("/P") == page.indirect_reference,
                    "relations: annotation attachée à la mauvaise page",
                )
            appearance = obj.get("/AP")
            has_normal = appearance is not None and "/N" in appearance.get_object()
            event = action(obj)
            annotations.append(
                [
                    index,
                    str(obj.get("/NM", "")),
                    str(obj["/Subtype"]),
                    [float(value) for value in obj["/Rect"]],
                    str(obj.get("/Contents", "")),
                    bool(has_normal),
                    event,
                ]
            )

    result = {
        "labels": reader.page_labels,
        "named": {key: direct(dest) for key, dest in named.items()},
        "outlines": outlines,
        "open": action(root, "/OpenAction"),
        "annotations": annotations,
    }
    if tree_shape:
        result["tree_depth"] = depth
    return result


def shared_resources(reader: PdfReader, expected: dict) -> None:
    records = [xobjects(page) for page in reader.pages]
    if "image" in expected:
        dimensions = tuple(expected["image"])
        refs = [
            [ref for w, h, ref in images if (w, h) == dimensions]
            for images, _ in records
        ]
        require(
            all(len(items) == 1 for items in refs)
            and len({items[0] for items in refs}) == 1,
            "ressources: arrière-plan ou image partagée perdu",
        )
    if expected.get("form"):
        form_refs = [forms for _, forms in records]
        require(
            all(len(items) == 1 for items in form_refs)
            and len({items[0] for items in form_refs}) == 1,
            "ressources: Form XObject partagé perdu",
        )


def negative_outline(
    path: Path, qpdf_code: int, profile: dict, order: list[str]
) -> dict:
    require(qpdf_code in profile["qpdf_codes"], f"structure: QPDF code {qpdf_code}")
    reader = PdfReader(path, strict=True)
    require(len(reader.pages) == len(order), "organisation: nombre de pages du négatif")
    root = reader.root_object
    require("/Outlines" in root, "structure négative: absence de la référence annoncée")
    ref = root.raw_get("/Outlines")
    require(
        isinstance(ref, IndirectObject), "structure négative: /Outlines non indirect"
    )
    try:
        broken = isinstance(ref.get_object(), NullObject)
    except PdfReadError:
        broken = True
    require(broken, "structure négative: /Outlines se résout")
    tolerant = PdfReader(path, strict=False)
    require(
        len(tolerant.pages) == len(order),
        "structure négative: pypdf tolérant perd des pages",
    )
    text = extract(path, allow_warnings=True)
    require(len(text) == len(order), "structure négative: Poppler perd des pages")
    require(
        all(
            any(word == identity for word, _ in words(page))
            for identity, page in zip(order, text, strict=True)
        ),
        "structure négative: identités Poppler",
    )
    return {"structure": "NÉGATIF_DÉTECTÉ", "qpdf_code": qpdf_code, "pages": len(order)}


def verify_profile(path: Path, profile: dict, definitions: dict) -> dict:
    order = profile["order"]
    qpdf = run_tool("qpdf", "--check", path)
    if profile.get("status") == "missing-outline":
        return negative_outline(path, qpdf.returncode, profile, order)
    require(qpdf.returncode == 0, f"structure: QPDF code {qpdf.returncode}")
    reader = PdfReader(path, strict=True)
    require(len(reader.pages) == len(order), "organisation: nombre de pages inattendu")
    extracted = extract(path)
    require(len(extracted) == len(order), "organisation: Poppler compte différent")
    # Identity and count precede relation checks. Geometry and selected content follow each occurrence.
    for index, identity in enumerate(order, 1):
        page_want = definitions[identity] | profile.get("page_overrides", {}).get(
            str(index), {}
        )
        check_page(path, reader, index, identity, page_want, extracted[index - 1])
    relation_want = profile["relations"]
    actual = relations(reader, tree_shape="tree_depth" in relation_want)
    for name in ("labels", "named", "outlines", "open", "annotations", "tree_depth"):
        if name in relation_want:
            require(actual[name] == relation_want[name], f"relations: {name} divergent")
    shared_resources(reader, profile.get("shared", {}))
    return {"structure": "SAIN", "qpdf_code": qpdf.returncode, "pages": len(order)}


def verify(
    path: Path, profile: dict, definitions: dict, visual_reference: Path | None = None
) -> dict:
    result = verify_profile(path, profile, definitions)
    if visual_reference is None:
        return result | {"visual": "PROFIL_SEUL"}

    require(not path.samefile(visual_reference), "rendu: référence distincte requise")
    reference_count = len(PdfReader(visual_reference, strict=True).pages)
    reference_pages = profile.get("visual_reference_pages")
    if reference_pages is None:
        require(
            reference_count == result["pages"], "rendu: nombre de pages de la référence"
        )
        reference_pages = range(1, reference_count + 1)
    require(
        len(reference_pages) == result["pages"]
        and all(
            type(index) is int and 1 <= index <= reference_count
            for index in reference_pages
        ),
        "rendu: correspondance des occurrences de référence invalide",
    )
    allow_warnings = profile.get("status") == "missing-outline"
    for candidate_page, reference_page in enumerate(reference_pages, 1):
        visual_equal(
            render(path, candidate_page, allow_warnings=allow_warnings),
            render(visual_reference, reference_page),
        )
    return result | {"visual": "RÉFÉRENCE_IDENTIQUE"}


def normalized(text: str) -> str:
    return " ".join(
        re.sub(r"[‐‑–—]", "-", unicodedata.normalize("NFC", text)).casefold().split()
    )


def distance(reference, observed) -> int:
    previous = list(range(len(observed) + 1))
    for row, left in enumerate(reference, 1):
        current = [row]
        for col, right in enumerate(observed, 1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[col] + 1,
                    previous[col - 1] + (left != right),
                )
            )
        previous = current
    return previous[-1]


def ocr_metrics(reference: str, observed: str) -> dict:
    reference = normalized(reference)
    observed = normalized(observed)
    chars = distance(reference, observed)
    tokens = distance(reference.split(), observed.split())
    require(bool(reference), "OCR: référence vide")
    return {
        "character_errors": chars,
        "word_errors": tokens,
        "cer": chars / len(reference),
        "wer": tokens / len(reference.split()),
    }


def verify_corpus(expectations: dict, manifest: dict, directory: Path) -> dict:
    results = {}
    for entry in manifest["fixtures"]:
        path = directory / Path(entry["path"]).name
        checked_source(path, entry["sha256"])
        require(path.stat().st_size == entry["bytes"], f"manifeste: taille {path.name}")
        profile = expectations["profiles"][entry["id"]]
        require(
            profile["order"] == entry["page_identities"],
            f"manifeste: ordre déclaré {path.name}",
        )
        results[entry["id"]] = verify_profile(path, profile, expectations["pages"])
        require(
            results[entry["id"]]["pages"] == entry["pages"],
            f"manifeste: nombre de pages {path.name}",
        )
        checked_source(path, entry["sha256"])
    ids = {
        entry["id"]: directory / Path(entry["path"]).name
        for entry in manifest["fixtures"]
    }
    for pair in expectations["visual_pairs"]:
        left, right = pair["left"], pair["right"]
        for left_page, right_page in pair["pages"]:
            visual_equal(
                render(ids[left], left_page),
                render(
                    ids[right],
                    right_page,
                    allow_warnings=pair.get("allow_warnings", False),
                ),
            )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expectations", type=Path, default=HERE / "expectations.json")
    commands = parser.add_subparsers(dest="command", required=True)
    suite = commands.add_parser(
        "suite", help="check the public manifests and all visual pairs"
    )
    suite.add_argument("--directory", type=Path, default=HERE / "fixtures")
    check = commands.add_parser("check", help="check an explicitly declared candidate")
    check.add_argument("profile")
    check.add_argument("pdf", type=Path, nargs="?")
    check.add_argument("--source", type=Path)
    check.add_argument("--source-sha256")
    visual = check.add_mutually_exclusive_group()
    visual.add_argument(
        "--visual-reference",
        type=Path,
        help="compare all candidate pages to a reference PDF",
    )
    visual.add_argument(
        "--profile-only",
        action="store_true",
        help="check the declared profile without full visual comparison",
    )
    ocr = commands.add_parser(
        "ocr", help="measure OCR text against a declared transcript"
    )
    ocr.add_argument("identity")
    ocr.add_argument("transcript", type=Path)
    args = parser.parse_args()
    if args.command == "check":
        if bool(args.source) != bool(args.source_sha256):
            check.error("--source and --source-sha256 must be used together")
        if (
            args.pdf is not None
            and args.visual_reference is None
            and not args.profile_only
        ):
            check.error(
                "a candidate PDF requires --visual-reference or an explicit --profile-only"
            )
    try:
        expectation = read_json(args.expectations)
        if args.command == "ocr":
            reference = expectation["pages"][args.identity]["transcript"]
            results = ocr_metrics(
                "\n".join(reference), args.transcript.read_text(encoding="utf-8")
            )
        else:
            manifest = read_json(HERE / "manifest.json")
            if args.command == "suite":
                results = verify_corpus(expectation, manifest, args.directory)
            else:
                if args.pdf is None:
                    by_id = {
                        entry["id"]: entry["path"] for entry in manifest["fixtures"]
                    }
                    args.pdf = HERE / by_id[args.profile]
                if args.source:
                    checked_source(args.source, args.source_sha256)
                try:
                    results = verify(
                        args.pdf,
                        expectation["profiles"][args.profile],
                        expectation["pages"],
                        args.visual_reference,
                    )
                finally:
                    if args.source:
                        checked_source(args.source, args.source_sha256)
        print(json.dumps(results, ensure_ascii=False, indent=2))
    except (
        CheckError,
        OSError,
        PdfReadError,
        ValueError,
        KeyError,
        subprocess.TimeoutExpired,
    ) as exc:
        print(f"FAIL — {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
