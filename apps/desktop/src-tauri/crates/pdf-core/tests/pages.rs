use pdf_core::{Document, Error};
use std::path::Path;
fn fixture(name: &str) -> Vec<u8> {
    let repo = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../../..");
    std::fs::read(
        repo.join("experiments/migration-native/MIG-003/fixtures")
            .join(name),
    )
    .or_else(|_| std::fs::read(repo.join("apps/web/e2e/fixtures").join(name)))
    .unwrap()
}
#[test]
fn crop_inheritance_and_delta_once() {
    let bytes = fixture("geometry.pdf");
    let doc = Document::open(&bytes).unwrap();
    assert_eq!(doc.rotations(), [0, 90, 180, 270]);
    let output = doc.compose(&[(3, 90), (1, 180), (0, 90)]).unwrap();
    assert_eq!(Document::open(&output).unwrap().rotations(), [0, 270, 90]);
    assert_eq!(bytes, fixture("geometry.pdf"));
}
#[test]
fn reject_ambiguous_plans() {
    let bytes = fixture("pdf-small-5-pages.pdf");
    let doc = Document::open(&bytes).unwrap();
    for plan in [vec![], vec![(0, 0), (0, 90)], vec![(0, 91)], vec![(5, 0)]] {
        assert_eq!(doc.compose(&plan), Err(Error::InvalidPlan));
    }
}
#[test]
fn refuse_unqualified_inputs() {
    for name in [
        "gref-a.pdf",
        "signature-placeholder.pdf",
        "password-protected.pdf",
        "pdf-acroform.pdf",
        "pdf-links-layout.pdf",
        "gref-truncated.pdf",
        "pdf-corrupted.pdf",
        "exp-a.pdf",
    ] {
        assert!(Document::open(&fixture(name)).is_err(), "{name}");
    }
}
#[test]
fn real_exports() {
    for name in [
        "pdf-small-1-page.pdf",
        "pdf-small-5-pages.pdf",
        "conversion-simple-text.pdf",
        "geometry.pdf",
    ] {
        let bytes = fixture(name);
        let doc = Document::open(&bytes).unwrap();
        let count = doc.rotations().len();
        let plan = if count == 1 {
            vec![(0, 90)]
        } else {
            vec![(count - 1, 90), (0, 0)]
        };
        let output = doc.compose(&plan).unwrap();
        assert_eq!(
            Document::open(&output).unwrap().rotations().len(),
            plan.len()
        );
        if let Some(dir) = std::env::var_os("PDF_CORE_QA_DIR") {
            use std::io::Write;
            std::fs::File::create_new(Path::new(&dir).join(name))
                .unwrap()
                .write_all(&output)
                .unwrap();
        }
    }
}
