use pdf_core::{Access, Document, Error, MAX_BYTES};
use std::path::Path;

fn fixture(name: &str) -> Vec<u8> {
    let repo = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../../..");
    for folder in [
        "experiments/migration-native/MIG-MVP-003/fixtures",
        "experiments/migration-native/MIG-MVP-002/fixtures",
        "experiments/migration-native/MIG-003/fixtures",
        "apps/web/e2e/fixtures",
    ] {
        if let Ok(bytes) = std::fs::read(repo.join(folder).join(name)) {
            return bytes;
        }
    }
    panic!("missing QA fixture {name}");
}

#[test]
fn crop_inheritance_and_delta_once() {
    let bytes = fixture("geometry.pdf");
    let doc = Document::open(&bytes).unwrap();
    assert_eq!(doc.rotations(), [0, 90, 180, 270]);
    let output = doc.compose(&[(1, 90), (0, 0), (3, 0)]).unwrap();
    assert_eq!(Document::open(&output).unwrap().rotations(), [180, 0, 270]);
    save_evidence("geometry.pdf", &output);
    let wrapped = Document::open(&bytes)
        .unwrap()
        .compose(&[(3, 90), (1, 180), (0, 90)])
        .unwrap();
    assert_eq!(Document::open(&wrapped).unwrap().rotations(), [0, 270, 90]);
    assert_eq!(bytes, fixture("geometry.pdf"));
}

#[test]
fn reject_ambiguous_plans() {
    let bytes = fixture("pdf-small-5-pages.pdf");
    for plan in [vec![], vec![(0, 0), (0, 90)], vec![(0, 91)], vec![(5, 0)]] {
        assert_eq!(
            Document::open(&bytes).unwrap().compose(&plan),
            Err(Error::InvalidPlan)
        );
    }
}

#[test]
fn read_only_is_enforced_by_core() {
    for name in ["gref-wrong-parent.pdf", "exp-a.pdf", "pdf-links-layout.pdf"] {
        let doc = Document::open(&fixture(name)).unwrap();
        assert_eq!(doc.access(), Access::ReadOnly, "{name}");
        assert_eq!(doc.compose(&[(0, 90)]), Err(Error::Unsupported));
    }
    let signed = Document::open(&fixture("signature-placeholder.pdf")).unwrap();
    assert_eq!(signed.access(), Access::Protected);
    assert_eq!(signed.compose(&[(0, 90)]), Err(Error::Protected));
    assert!(matches!(
        Document::open(&fixture("password-protected.pdf")),
        Err(Error::Protected)
    ));
}

#[test]
fn repeated_open_failure_and_export_on_separate_threads() {
    // Exercise initialization and teardown of the thread-local contexts.
    // Each job owns its document, including the failing attempt.
    for _ in 0..4 {
        std::thread::spawn(|| {
            let bytes = fixture("complex.pdf");
            for _ in 0..8 {
                assert!(Document::open(&bytes[..32]).is_err());
                let copy = Document::open(&bytes).unwrap().compose(&[(1, 90)]).unwrap();
                assert_eq!(Document::open(&copy).unwrap().rotations(), [90]);
            }
        })
        .join()
        .unwrap();
    }
}

#[test]
fn real_exports() {
    for name in ["pages.pdf", "complex.pdf"] {
        let bytes = fixture(name);
        let doc = Document::open(&bytes).unwrap();
        assert_eq!(doc.rotations(), [0, 0, 0, 0]);
        let output = doc.compose(&[(3, 0), (0, 0), (1, 90)]).unwrap();
        assert_eq!(Document::open(&output).unwrap().rotations(), [0, 0, 90]);
        save_evidence(name, &output);
        assert_eq!(bytes, fixture(name));
    }
    for name in [
        "pdf-small-1-page.pdf",
        "pdf-small-5-pages.pdf",
        "conversion-simple-text.pdf",
    ] {
        let doc = Document::open(&fixture(name)).unwrap();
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
    }
}

#[test]
fn rejects_broken_pdf_trees_and_limits() {
    for name in ["gref-truncated.pdf", "pdf-corrupted.pdf"] {
        assert!(Document::open(&fixture(name)).is_err(), "{name}");
    }
    assert!(matches!(
        Document::open(&vec![0; MAX_BYTES + 1]),
        Err(Error::Limit)
    ));
    for (from, to) in [
        ("/Parent 2 0 R", "/Parent 3 0 R"),
        ("/Contents 8 0 R", "/Contents 9 0 R"),
        ("/Contents 8 0 R", "/Contents 3 0 R"),
        ("/Length 74", "/Length 70"),
        ("/UserUnit 2", "/UserUnit 0"),
        ("220 165", "-40 165"),
        ("/Rotate 90", "/Rotate 91"),
        ("/Count 4", "/Count 3"),
    ] {
        let mut bytes = fixture("geometry.pdf");
        let pos = bytes
            .windows(from.len())
            .position(|w| w == from.as_bytes())
            .unwrap();
        bytes[pos..pos + from.len()].copy_from_slice(to.as_bytes());
        assert!(Document::open(&bytes).is_err(), "{from}");
    }
}

fn save_evidence(name: &str, output: &[u8]) {
    if let Some(dir) = std::env::var_os("PDF_CORE_QA_DIR") {
        use std::io::Write;
        std::fs::File::create_new(Path::new(&dir).join(name))
            .unwrap()
            .write_all(output)
            .unwrap();
    }
}

#[test]
fn preserves_relations_and_refuses_orphans() {
    for name in ["gref-a.pdf", "workspace.pdf"] {
        let bytes = fixture(name);
        let doc = Document::open(&bytes).unwrap();
        assert_eq!(doc.access(), Access::Organize);
        assert!(!doc.can_duplicate());
        assert_eq!(&doc.can_delete()[..2], &[false, false]);
        for plan in [vec![(0, 0)], vec![(1, 0)]] {
            assert_eq!(
                Document::open(&bytes).unwrap().compose(&plan),
                Err(Error::Unsupported)
            );
        }
        assert_eq!(
            Document::open(&bytes).unwrap().organize(&[
                (0, 0, false),
                (0, 0, false),
                (1, 0, false)
            ]),
            Err(Error::Unsupported)
        );
        let out = doc.compose(&[(1, 90), (0, 0)]).unwrap();
        save_evidence(name, &out);
    }
    let bytes = fixture("pdf-acroform.pdf");
    Document::open(&bytes).unwrap().compose(&[(0, 90)]).unwrap();
}

#[test]
fn independent_copies_and_blank() {
    let out = Document::open(&fixture("geometry.pdf"))
        .unwrap()
        .organize(&[(1, 90, false), (1, 0, true), (1, 180, false)])
        .unwrap();
    assert_eq!(Document::open(&out).unwrap().rotations(), [180, 90, 270]);
    save_evidence("copies.pdf", &out);
}
