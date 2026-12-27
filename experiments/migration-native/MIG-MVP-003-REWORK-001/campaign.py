"""Offline QA. Only use an explicitly selected folder of authorized test copies."""

import argparse
import hashlib
import io
import json
import logging
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[3]
logging.disable(logging.CRITICAL)


def check(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def run_core(binary: Path, data: bytes, args: list[str]) -> tuple[str, bytes]:
    result = subprocess.run(
        [str(binary), *args], input=data, capture_output=True, timeout=120
    )
    # Never relay engine diagnostics, which can include document data.
    match = re.search(
        rb"^OPEN (Organize|Protected|ReadOnly|Preserve \{ reorder: (?:true|false) \}) ",
        result.stderr,
        re.M,
    )
    if result.returncode:
        reason = re.search(
            rb"^Error: (Invalid|Protected|Limit|Unsupported|InvalidPlan|Integrity)$",
            result.stderr,
            re.M,
        )
        return (reason[1].decode() if reason else "FAILED"), b""
    return (match[1].decode() if match else "FAILED"), result.stdout


def reference(data: bytes, count: int, op: str, rect: list[float]) -> str:
    # Historical QA only. No server, no runtime dependency for the native app.
    sys.path.insert(0, str(ROOT / "services/pdf-engine"))
    from app.main import OrganizeExportPlan, export_organized_pdf

    pages = [{"sourcePageIndex": i, "rotation": 0} for i in range(count)]
    if op == "move":
        pages[0], pages[1] = pages[1], pages[0]
    if op == "rotate":
        pages[0]["rotation"] = 90
    shapes = []
    if op == "annotate":
        shapes.append(
            dict(
                id="qa",
                page=1,
                type="shape",
                shapeType="rectangle",
                rect=dict(zip(("x0", "y0", "x1", "y1"), rect, strict=True)),
                style={"strokeColor": "#1450a0", "strokeWidth": 2},
            )
        )
    plan = OrganizeExportPlan.model_validate({"pages": pages, "shapes": shapes})
    result = export_organized_pdf({"qa": data}, plan)
    return "export" if len(PdfReader(io.BytesIO(result)).pages) == count else "FAIL"


def compare_reference(data: bytes, count: int, op: str, rect: list[float]) -> str:
    # Bound each historical attempt separately. Avoid any diagnostics from
    # external parsers in the anonymized report.
    try:
        job = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "import json,sys; from campaign import reference; "
                "print(reference(sys.stdin.buffer.read(), *json.loads(sys.argv[1])))",
                json.dumps([count, op, rect]),
            ],
            cwd=Path(__file__).resolve().parent,
            input=data,
            capture_output=True,
            timeout=110,
        )
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    if job.returncode:
        return "PdfReadError" if b"PdfReadError:" in job.stderr else "ERROR"
    return "export" if job.stdout.strip() == b"export" else "FAIL"


def relation(obj: object) -> object:
    # Compare direct destinations/actions as well as opaque indirect targets.
    if hasattr(obj, "idnum"):
        return (obj.idnum, obj.generation)
    if isinstance(obj, list):
        return [relation(value) for value in obj]
    if isinstance(obj, dict):
        return {key: relation(value) for key, value in obj.items()}
    return obj


def verify(before: PdfReader, data: bytes, op: str) -> str:
    after = PdfReader(io.BytesIO(data))
    check(before.root_object.keys() == after.root_object.keys(), "catalog")
    order = list(range(len(before.pages)))
    if op == "move":
        order[0], order[1] = order[1], order[0]
    if op == "remove":
        retained = {page.indirect_reference.idnum for page in after.pages}
        order = [
            i for i in order if before.pages[i].indirect_reference.idnum in retained
        ]
        check(len(order) + 1 == len(before.pages), "single removal")
    if op == "repeat":
        copy = after.pages[-1]
        check(
            copy.indirect_reference.idnum
            not in {p.indirect_reference.idnum for p in before.pages},
            "fresh id",
        )
        check(
            any(
                p.get_contents() is not None
                and copy.get_contents() is not None
                and p.get_contents().get_data() == copy.get_contents().get_data()
                and list(p.cropbox) == list(copy.cropbox)
                and (copy.rotation - p.rotation) % 360 == 90
                for p in before.pages
            ),
            "duplicate",
        )
    if "/PageLabels" in before.root_object:
        labels = before.page_labels
        check([labels[i] for i in order] == after.page_labels[: len(order)], "labels")
    for reader in (before, after):
        for dest in reader.named_destinations.values():
            check(reader.get_destination_page_number(dest) is not None, "destination")
    for i, page in zip(
        order, after.pages[:-1] if op == "repeat" else after.pages, strict=True
    ):
        old = before.pages[i]
        check(old.indirect_reference.idnum == page.indirect_reference.idnum, "page")
        delta = 90 if i == 0 and op == "rotate" else 0
        check((old.rotation + delta - page.rotation) % 360 == 0, "angle")
        check(
            list(old.cropbox) == list(page.cropbox)
            and list(old.mediabox) == list(page.mediabox),
            "boxes",
        )
        a, b = old.get_contents(), page.get_contents()
        check((a is None and b is None) or a.get_data() == b.get_data(), "streams")
        source = old.get("/Annots", [])
        target = page.get("/Annots", [])
        if hasattr(source, "get_object"):
            source = source.get_object()
        if hasattr(target, "get_object"):
            target = target.get_object()
        added = i == 0 and op == "annotate"
        check(len(target) == len(source) + int(added), "annotation-count")
        for j, annot in enumerate(source):
            check(annot.idnum == target[j].idnum, "annotation-id")
            left, right = annot.get_object(), target[j].get_object()
            for key in ("/Subtype", "/Contents", "/V", "/AS", "/URI"):
                # IndirectObject equality includes the PdfReader instance.
                # Require both the original object identity and its value.
                check(relation(left.get(key)) == relation(right.get(key)), "annotation")
                if key in left:
                    check(
                        relation(left[key]) == relation(right[key]), "annotation-value"
                    )
            for key in ("/Dest", "/P", "/Parent", "/AP", "/A", "/AA", "/Ff", "/Kids"):
                check(
                    relation(left.get(key)) == relation(right.get(key)),
                    "target",
                )
        if added:
            check(target[-1].get_object()["/Subtype"] == "/Square", "mark")
    for key in ("/Outlines", "/Names", "/PageLabels", "/StructTreeRoot", "/AcroForm"):
        check(
            getattr(before.root_object.get(key), "idnum", None)
            == getattr(after.root_object.get(key), "idnum", None),
            "root",
        )
    if "/AcroForm" in before.root_object:

        def fields(reader):
            result = {}
            todo = list(reader.root_object["/AcroForm"].get("/Fields", []))
            while todo:
                field = todo.pop()
                obj = field.get_object()
                key = relation(field)
                check(isinstance(key, tuple) and key not in result, "field-tree")
                result[key] = (
                    relation(obj),
                    relation(obj["/V"]) if "/V" in obj else None,
                )
                if "/Kids" in obj:
                    todo.extend(obj["/Kids"])
            return result

        check(fields(before) == fields(after), "form-tree")
    # Render a complete page with Poppler, even for image-only sources.
    with tempfile.TemporaryDirectory(dir=ROOT / "data/output") as temp:
        dest = Path(temp) / "copy.pdf"
        dest.write_bytes(data)
        subprocess.run(
            ["qpdf", "--check", str(dest)], capture_output=True, check=True, timeout=120
        )
        render = subprocess.run(
            ["pdftoppm", "-scale-to", "480", "-singlefile", str(dest)],
            capture_output=True,
            check=True,
            timeout=30,
        )
        check(render.stdout.startswith(b"P6"), "render")
    return "verified"


def campaign(path: Path, args: argparse.Namespace) -> dict:
    data = path.read_bytes()
    digest = hashlib.sha256(data).digest()
    status, _ = run_core(args.core, data, [])
    result = {"bytes": len(data), "core": status}
    if args.before:
        result["before"] = run_core(args.before, data, [])[0]
    if status in ("Protected", "Invalid", "Limit", "FAILED"):
        result["unchanged"] = hashlib.sha256(path.read_bytes()).digest() == digest
        return result
    before = PdfReader(io.BytesIO(data))
    count = len(before.pages)
    result["pages"] = count
    result["catalog"] = [
        k[1:]
        for k in (
            "/Outlines",
            "/PageLabels",
            "/Names",
            "/AcroForm",
            "/Perms",
            "/StructTreeRoot",
            "/OpenAction",
        )
        if k in before.root_object
    ]
    result["annotations"] = sum(
        len(p["/Annots"]) for p in before.pages if "/Annots" in p
    )
    box = before.pages[0].cropbox
    x, y = float(box.left) + 10, float(box.bottom) + 10
    rect = [x, y, x + 30, y + 20]
    operations = ["rotate", "move", "annotate"]
    if args.organize:
        operations.extend(["remove", "repeat"])
    for op in operations:
        if op == "move" and count < 2:
            continue
        if (
            args.reference
            and op not in ("remove", "repeat")
            and status
            not in (
                "Protected",
                "ReadOnly",
                "Invalid",
                "Limit",
                "FAILED",
            )
        ):
            try:
                result["ref_" + op] = compare_reference(data, count, op, rect)
            except Exception as exc:
                result["ref_" + op] = type(exc).__name__
        flags = [op] + (list(map(str, rect)) if op == "annotate" else [])
        code, copy = run_core(args.core, data, flags)
        try:
            result[op] = verify(before, copy, op) if copy else code
        except Exception as exc:
            result[op] = (
                "FAIL_"
                + type(exc).__name__
                + "_"
                + str(exc.__traceback__.tb_next.tb_lineno)
            )
    result["unchanged"] = hashlib.sha256(path.read_bytes()).digest() == digest
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--reference", action="store_true")
    parser.add_argument("--organize", action="store_true")
    args = parser.parse_args()
    folder = args.folder.resolve(strict=True)
    if not any(
        folder != ROOT / p and folder.is_relative_to(ROOT / p)
        for p in ("data/input", ".cache")
    ):
        parser.error("Use a selected local QA directory under data/input or .cache")
    (ROOT / "data/output").mkdir(parents=True, exist_ok=True)
    failed = False
    for i, path in enumerate(sorted(folder.iterdir()), 1):
        if path.is_symlink() or not path.is_file() or path.suffix.lower() != ".pdf":
            continue
        try:
            if path.stat().st_size > 96 * 1024**2:
                result = {"core": "Limit"}
            else:
                result = campaign(path, args)
        except Exception as exc:
            result = {"error": type(exc).__name__}
        print(json.dumps({"id": i, **result}), flush=True)
        failed |= (
            "error" in result
            or result.get("unchanged") is False
            or "FAIL" in str(result)
        )
    sys.exit(int(failed))


if __name__ == "__main__":
    main()
