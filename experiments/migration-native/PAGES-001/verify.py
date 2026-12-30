"""Check the exports written by the public Core tests with independent readers."""

import argparse
import json
from pathlib import Path
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, NameObject

CORPUS = Path(__file__).resolve().parent.parent / "QA-CORPUS-001"
sys.path.insert(0, str(CORPUS))
from oracle import (  # noqa: E402
    checked_source,
    extract,
    read_json,
    relations,
    render,
    require,
    run_tool,
    visual_equal,
    words,
)

# Occurrence mappings declared independently of the outputs. A suffix x
# denotes a copy and v a blank whose geometry uses the preceding number.
C01 = {
    "delete-one": "1 2 3 5 6 7 8",
    "delete-named": "1 2 3 4 6 7 8",
    "delete-open": "2 3 4 5 6 7 8",
    "delete-multi": "1 2 4 5 7 8",
    "copy-one": "1 2 3 3x 4 5 6 7 8",
    "copy-multi": "1 2 3 4 3x 4x 5 6 7 8",
    "keep-copy-only": "1 2 3x 4 5 6 7 8",
    "copy-before-target": "1 2 3x 3 4 5 6 7 8",
    "insert": "1 2 3 4 4v 5 6 7 8",
    "move": "3 4 1 2 5 6 7 8",
    "remove-copy": "1 2 3 4 5 6 7 8",
}


def check_export(source: Path, output: Path, plan: str, *, navigation=False) -> int:
    result = run_tool("qpdf", "--check", output)
    require(result.returncode == 0, f"{output.name}: QPDF {result.returncode}")
    original = PdfReader(source, strict=True)
    observed = PdfReader(output, strict=True)
    expected = [
        (int(value.rstrip("xv")), value[-1] if value[-1] in "xv" else "")
        for value in plan.split()
    ]
    require(len(observed.pages) == len(expected), f"{output.name}: nombre de pages")
    page_refs = {page.indirect_reference for page in observed.pages}
    require(len(page_refs) == len(expected), f"{output.name}: objets page répétés")
    source_text, output_text = extract(source), extract(output)
    labels = original.page_labels
    expected_labels = []
    annotation_refs = set()

    for index, (source_index, suffix) in enumerate(expected, 1):
        before, after = original.pages[source_index - 1], observed.pages[index - 1]
        for key in ("mediabox", "cropbox", "bleedbox", "trimbox", "artbox", "rotation"):
            require(
                getattr(before, key) == getattr(after, key),
                f"{output.name}: page {index}, {key}",
            )
        actual = render(output, index)
        if suffix == "v":
            require(
                "/Annots" not in after
                and "/Contents" not in after
                and not after["/Resources"]
                and not words(output_text[index - 1])
                and actual.getextrema() == ((255, 255),) * 3,
                f"{output.name}: la page {index} doit être vierge",
            )
            visual_size = render(source, source_index).size
            require(
                actual.size == visual_size,
                f"{output.name}: dimensions de la page vierge",
            )
            expected_labels.append("Vierge 1")
            continue
        expected_labels.append(labels[source_index - 1])
        require(
            before.get_contents().get_data() == after.get_contents().get_data(),
            f"{output.name}: flux de contenu altéré en page {index}",
        )
        require(
            words(source_text[source_index - 1]) == words(output_text[index - 1]),
            f"{output.name}: texte ou positions altérés en page {index}",
        )
        visual_equal(actual, render(source, source_index))
        for annotation_ref in after.get("/Annots", []):
            require(
                annotation_ref not in annotation_refs,
                f"{output.name}: annotation partagée",
            )
            annotation_refs.add(annotation_ref)
            annotation = annotation_ref.get_object()
            if "/P" in annotation:
                require(
                    annotation.raw_get("/P") == after.indirect_reference,
                    f"{output.name}: mauvais propriétaire de l’annotation",
                )
    if navigation:
        check_navigation(
            relations(original, tree_shape=False),
            relations(observed, tree_shape=False),
            expected,
            expected_labels,
        )
    else:
        relationships = relations(observed, tree_shape=False)
        if source.name == "slide-overlays.pdf":
            expected_outlines = (
                [[0, "Deck", ["direct", 1, "/Fit"]]] if expected[0][0] == 1 else []
            )
            require(relationships["outlines"] == expected_outlines, "signet C02")
    return len(expected)


def check_navigation(before, after, plan, expected_labels):
    originals = {
        source_index: position
        for position, (source_index, suffix) in enumerate(plan, 1)
        if not suffix
    }

    def remap(event):
        if not event or event[0] == "uri":
            return event
        i = 1 if event[0] == "direct" else 2
        if new := originals.get(event[i]):
            return [*event[:i], new, *event[i + 1 :]]
        return None

    require(after["labels"] == expected_labels, "libellés")
    require(
        after["named"]
        == {
            name: [originals[target[0]], *target[1:]]
            for name, target in before["named"].items()
            if target[0] in originals
        },
        "destinations nommées",
    )
    require(after["open"] == remap(before["open"]), "action d’ouverture")
    expected_outlines = []
    if 1 in originals or 3 in originals:
        expected_outlines.append([0, "Overview", remap(before["outlines"][0][2])])
    if 3 in originals:
        expected_outlines.append([1, "Calculation", remap(before["outlines"][1][2])])
    if 8 in originals:
        expected_outlines.append([0, "Appendix", remap(before["outlines"][2][2])])
    require(after["outlines"] == expected_outlines, "signets hiérarchisés")
    require(
        after["annotations"]
        == [
            [position, *annotation[1:-1], remap(annotation[-1])]
            for position, (source_index, suffix) in enumerate(plan, 1)
            if suffix != "v"
            for annotation in before["annotations"]
            if annotation[0] == source_index
        ],
        "annotations passives et cibles",
    )


def check_popup(directory: Path) -> None:
    output = directory / "pages-c01-popup-copy.pdf"
    require(run_tool("qpdf", "--check", output).returncode == 0, "structure pop-up")
    observed = PdfReader(output, strict=True)
    require(len(observed.pages) == 2, "nombre de pages du pop-up")
    annotation_refs = set()
    for page, title in zip(
        observed.pages, ("Only the copy", "Synthetic note"), strict=True
    ):
        _, note_ref, popup_ref = page["/Annots"]
        require(
            note_ref not in annotation_refs and popup_ref not in annotation_refs,
            "pop-up partagé",
        )
        annotation_refs.update((note_ref, popup_ref))
        note, popup = note_ref.get_object(), popup_ref.get_object()
        require(note.raw_get("/Popup") == popup_ref, "lien note vers pop-up")
        require(popup.raw_get("/Parent") == note_ref, "lien pop-up vers note")
        require(
            note.raw_get("/P") == popup.raw_get("/P") == page.indirect_reference,
            "page propriétaire du pop-up",
        )
        require(note["/Contents"] == title, "le texte de la note originale a changé")


def check_negative(directory: Path, output: Path) -> None:
    source = CORPUS / "fixtures" / "report-navigation.pdf"
    candidate = directory / "pages-c01-delete-one.pdf"
    writer = PdfWriter(clone_from=candidate)
    direct = writer.pages[0]["/Annots"][0].get_object()
    direct[NameObject("/Dest")] = ArrayObject(
        [
            writer.pages[-1].indirect_reference,
            NameObject("/Fit"),
        ]
    )
    with output.open("xb") as target:
        writer.write(target)
    result = run_tool("qpdf", "--check", output)
    require(
        result.returncode == 0,
        "l’injection doit conserver un PDF structurellement lisible",
    )
    reference = PdfReader(source, strict=True)
    damaged = PdfReader(output, strict=True)
    try:
        labels = reference.page_labels
        kept = [1, 2, 3, 5, 6, 7, 8]
        check_navigation(
            relations(reference, tree_shape=False),
            relations(damaged, tree_shape=False),
            [(i, "") for i in kept],
            [labels[i - 1] for i in kept],
        )
    except Exception as error:
        require(
            str(error) == "annotations passives et cibles",
            f"diagnostic inattendu : {error}",
        )
        return
    require(False, "la cible changée aurait dû être détectée")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--negative", type=Path, help="nom neuf pour l’injection d’une mauvaise cible"
    )
    args = parser.parse_args()
    directory = args.directory
    manifest = read_json(CORPUS / "manifest.json")
    for item in manifest["fixtures"]:
        checked_source(CORPUS / item["path"], item["sha256"])
    fixtures = CORPUS / "fixtures"
    results = {}
    for case, plan in C01.items():
        name = f"pages-c01-{case}.pdf"
        results[name] = check_export(
            fixtures / "report-navigation.pdf", directory / name, plan, navigation=True
        )
    for profile, filename, last in [
        ("c02", "slide-overlays.pdf", " 4"),
        ("c03-raster", "scan-raster-only.pdf", ""),
        ("c03-invisible", "scan-invisible-text.pdf", ""),
        ("c03-hybrid", "scan-hybrid.pdf", ""),
    ]:
        for case, plan in [("delete", "1 3"), ("copy", "1 2 2x 3")]:
            name = f"pages-{profile}-{case}.pdf"
            results[name] = check_export(
                fixtures / filename, directory / name, plan + last
            )
    name = "pages-c02-delete-target.pdf"
    results[name] = check_export(
        fixtures / "slide-overlays.pdf", directory / name, "2 3 4"
    )
    check_popup(directory)
    results["pages-c01-popup-copy.pdf"] = 2
    if args.negative:
        check_negative(directory, args.negative)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
