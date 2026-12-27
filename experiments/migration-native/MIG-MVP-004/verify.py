"""Independent checks for the synthetic exports written by the Rust tests."""

from pathlib import Path
import subprocess
import sys

from pypdf import PdfReader


def check(path: Path) -> PdfReader:
    subprocess.run(["qpdf", "--check", path], check=True, timeout=30)
    subprocess.run(
        ["pdftoppm", "-scale-to", "300", path],
        check=True,
        stdout=subprocess.DEVNULL,
        timeout=30,
    )
    return PdfReader(path, strict=True)


def verify(folder: Path) -> None:
    graphics = check(folder / "advanced.pdf")
    page = graphics.pages[0]
    arrow, ellipse, text, mask = [ref.get_object() for ref in page["/Annots"]]
    assert arrow["/LE"] == ["/None", "/OpenArrow"] and len(arrow["/L"]) == 4
    assert arrow["/AP"]["/N"].get_data().count(b" m") == 3
    assert ellipse["/IC"] == [1, 0, 0] and b" c B" in ellipse["/AP"]["/N"].get_data()
    assert text["/Contents"] == "Été (à)" and b"\\311t\\351" in text["/AP"]["/N"].get_data()
    assert mask["/IC"] == [0, 0, 0] and b" re B" in mask["/AP"]["/N"].get_data()
    assert "GEOMETRY" in page.extract_text()
    named = check(folder / "named.pdf")
    assert named.get_destination_page_number(named.named_destinations["anchor"]) == 0
    assert named.root_object["/Outlines"]["/First"]["/Dest"] == "anchor"
    assert [page.rotation for page in named.pages] == [270, 90]
    navigation = check(folder / "navigation.pdf")
    assert navigation.page_labels == ["vi", "v"]
    root = navigation.root_object
    assert (
        root["/Outlines"]["/First"]["/Dest"][0]
        == navigation.pages[0].indirect_reference
    )
    assert root["/OpenAction"]["/D"][0] == navigation.pages[1].indirect_reference
    for name, angles, dest in [
        ("merged", [180, 0, 270, 90, 90], 3),
        ("repeated", [90, 180, 0, 0], 3),
    ]:
        pdf = check(folder / f"{name}.pdf")
        assert [p.rotation for p in pdf.pages] == angles
        assert len({p.indirect_reference.idnum for p in pdf.pages}) == len(angles)
        assert list(pdf.get_fields()) == ["code"]
        page = pdf.pages[1]
        assert "GREF A2" in page.extract_text()
        assert "GREF A1" in pdf.pages[dest].extract_text()
        annotations = [a.get_object() for a in page["/Annots"]]
        assert annotations[0]["/Popup"] == annotations[1]
        assert annotations[1]["/Parent"] == annotations[0]
        assert any(
            a.get("/Dest", [None])[0] == pdf.pages[dest].indirect_reference
            for a in annotations
        )
        assert all(
            a.raw_get("/P") == page.indirect_reference for a in annotations if "/P" in a
        )
        if name == "merged":
            for i in [0, 2, 4]:
                assert "GEOMETRY 4 OCCURRENCES" in pdf.pages[i].extract_text()
                assert list(pdf.pages[i].cropbox) == [-12, -5, 184, 149]
                assert pdf.pages[i]["/UserUnit"] == 2


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
