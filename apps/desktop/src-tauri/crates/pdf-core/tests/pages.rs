use pdf_core::{Access, Document, Error, OrganizationRestriction, PageKind, MAX_BYTES};
use std::path::Path;

fn fixture(name: &str) -> Vec<u8> {
    let repo = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../../..");
    for folder in [
        "experiments/migration-native/QA-CORPUS-001/fixtures",
        "experiments/migration-native/PAGES-001/fixtures",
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
    for name in ["gref-wrong-parent.pdf", "exp-a.pdf"] {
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
fn active_catalog_restrictions_survive_direct_link_qualification() {
    let rotate = [(0, 90, false), (1, 0, false)];
    let move_ = [(1, 0, false), (0, 0, false)];
    let delete = [(1, 0, false)];
    let duplicate = [(0, 0, false), (0, 0, false), (1, 0, false)];
    let insert = [(0, 0, false), (0, 0, true), (1, 0, false)];
    for name in [
        "compat-active-names",
        "compat-active-direct-link",
        "compat-live-script-revision",
    ] {
        let filename = format!("{name}.pdf");
        let bytes = fixture(&filename);
        let doc = Document::open(&bytes).unwrap();
        assert_eq!(doc.access(), Access::Preserve { reorder: false });
        assert!(!doc.can_reorder());
        assert_eq!(
            doc.organization_restriction(),
            Some(OrganizationRestriction::Destinations)
        );
        assert_eq!(doc.can_delete(), [false, false]);
        assert_eq!(doc.duplicable_pages().unwrap(), [false, false]);
        assert!(!doc.can_insert_blank());

        let output = doc.organize(&rotate).unwrap();
        let copy = Document::open(&output).unwrap();
        assert_eq!(copy.rotations(), [90, 0]);
        assert_eq!(copy.access(), Access::Preserve { reorder: false });
        assert_eq!(
            copy.organization_restriction(),
            Some(OrganizationRestriction::Destinations)
        );
        save_evidence(&format!("{name}-rotate.pdf"), &output);

        for plan in [delete.as_slice(), &move_, &duplicate, &insert] {
            assert_eq!(
                Document::open(&bytes).unwrap().organize(plan),
                Err(Error::Unsupported)
            );
        }
    }

    let chained = fixture("compat-chained-direct-link.pdf");
    let doc = Document::open(&chained).unwrap();
    assert_eq!(doc.access(), Access::ReadOnly);
    assert_eq!(
        doc.organization_restriction(),
        Some(OrganizationRestriction::Annotations)
    );
    assert_eq!(doc.organize(&rotate), Err(Error::Unsupported));
}

#[test]
fn qualified_catalog_and_direct_links_support_all_page_operations() {
    use PageKind::{Blank, Copy, Original};
    for name in [
        "compat-direct-link",
        "compat-free-names-direct-link",
        "compat-free-names-with-dests",
        "compat-free-script-revision",
    ] {
        let bytes = fixture(&format!("{name}.pdf"));
        let doc = Document::open(&bytes).unwrap();
        assert_eq!(doc.access(), Access::Organize, "{name}");
        assert_eq!(doc.organization_restriction(), None);
        assert_eq!(doc.can_delete(), [true, true]);
        assert_eq!(doc.duplicable_pages().unwrap(), [true, true]);
        assert!(doc.can_insert_blank());
        assert!(!doc.accepts_imports().unwrap());
        assert_eq!(doc.importable_pages().unwrap(), [false, false]);
        assert_eq!(doc.form_locked(), None);
        for (operation, plan, rotations) in [
            (
                "rotate",
                &[(0, 90, Original), (1, 0, Original)][..],
                &[90, 0][..],
            ),
            ("move", &[(1, 0, Original), (0, 0, Original)], &[0, 0]),
            ("delete", &[(1, 0, Original)], &[0]),
            ("delete-other", &[(0, 0, Original)], &[0]),
            (
                "copy-without-original",
                &[(0, 0, Copy), (1, 0, Original)],
                &[0, 0],
            ),
            (
                "duplicate",
                &[(0, 0, Copy), (0, 0, Original), (1, 0, Original)],
                &[0, 0, 0],
            ),
            (
                "blank",
                &[(0, 0, Original), (0, 0, Blank), (1, 0, Original)],
                &[0, 0, 0],
            ),
        ] {
            let output = Document::open(&bytes)
                .unwrap()
                .edit_occurrences(plan, &vec![vec![]; plan.len()], false)
                .unwrap_or_else(|error| panic!("{name} {operation}: {error:?}"));
            let copy = Document::open(&output).unwrap();
            assert_eq!(copy.access(), Access::Organize);
            assert_eq!(copy.rotations(), rotations);
            save_evidence(&format!("{name}-{operation}.pdf"), &output);
        }
    }
}

#[test]
fn occupied_but_unreadable_or_null_catalog_targets_keep_their_restrictions() {
    use mupdf::pdf::{PdfDocument, XrefReferenceStatus};

    for (name, key, reason) in [
        (
            "compat-unreadable-script",
            "JavaScript",
            OrganizationRestriction::Destinations,
        ),
        (
            "compat-unreadable-outlines",
            "Outlines",
            OrganizationRestriction::Outlines,
        ),
        (
            "compat-live-null-script",
            "JavaScript",
            OrganizationRestriction::Destinations,
        ),
    ] {
        let bytes = fixture(&format!("{name}.pdf"));
        let engine = PdfDocument::from_bytes(&bytes).unwrap();
        let catalog = engine.catalog().unwrap();
        let parent = if key == "Outlines" {
            catalog
        } else {
            catalog.get_dict("Names").unwrap().unwrap()
        };
        let value = parent.get_dict(key).unwrap().unwrap();
        assert!(value.is_indirect().unwrap());
        assert_eq!(
            engine.xref_reference_status(&value).unwrap(),
            XrefReferenceStatus::Occupied
        );
        assert!(value.is_null().unwrap());
        assert_eq!(
            engine.xref_reference_status(&value).unwrap(),
            XrefReferenceStatus::Occupied
        );

        let doc = Document::open(&bytes).unwrap();
        assert_eq!(doc.access(), Access::ReadOnly, "{name}");
        assert_eq!(doc.organization_restriction(), Some(reason));
        assert_eq!(doc.organize(&[(1, 0, false)]), Err(Error::Unsupported));
    }

    let bytes = fixture("compat-invalid-dests.pdf");
    let doc = Document::open(&bytes).unwrap();
    assert_eq!(
        doc.organization_restriction(),
        Some(OrganizationRestriction::Destinations)
    );
    assert_eq!(doc.organize(&[(1, 0, false)]), Err(Error::Unsupported));

    let bytes = fixture("compat-absent-names.pdf");
    let engine = PdfDocument::from_bytes(&bytes).unwrap();
    let outline = engine
        .catalog()
        .unwrap()
        .get_dict("Outlines")
        .unwrap()
        .unwrap();
    assert_eq!(
        engine.xref_reference_status(&outline).unwrap(),
        XrefReferenceStatus::Missing
    );
    assert!(outline.is_null().unwrap());
    let doc = Document::open(&bytes).unwrap();
    assert_eq!(doc.access(), Access::Preserve { reorder: true });
    assert_eq!(doc.organize(&[(1, 0, false)]), Err(Error::Unsupported));
}

#[test]
fn embedded_thumbnails_are_qualified_only_for_intradocument_organization() {
    let bytes = fixture("compat-thumbnail.pdf");
    let doc = Document::open(&bytes).unwrap();
    assert_eq!(doc.access(), Access::Organize);
    assert_eq!(doc.organization_restriction(), None);
    assert_eq!(doc.can_delete(), [true, true]);
    assert_eq!(doc.duplicable_pages().unwrap(), [true, true]);
    assert!(doc.can_insert_blank());
    assert!(!doc.accepts_imports().unwrap());
    assert_eq!(doc.importable_pages().unwrap(), [false, false]);
    for (name, plan, rotations) in [
        ("rotate", &[(0, 90, false), (1, 0, false)][..], &[90, 0][..]),
        ("move", &[(1, 0, false), (0, 0, false)], &[0, 0]),
        ("delete", &[(1, 0, false)], &[0]),
        (
            "duplicate",
            &[(0, 0, false), (0, 0, false), (1, 0, false)],
            &[0, 0, 0],
        ),
        (
            "blank",
            &[(0, 0, false), (0, 0, true), (1, 0, false)],
            &[0, 0, 0],
        ),
    ] {
        let output = Document::open(&bytes).unwrap().organize(plan).unwrap();
        let copy = Document::open(&output).unwrap();
        assert_eq!(copy.access(), Access::Organize);
        assert_eq!(copy.rotations(), rotations);
        save_evidence(&format!("compat-thumbnail-{name}.pdf"), &output);
    }

    let invalid = fixture("compat-nonimage-thumbnail.pdf");
    let doc = Document::open(&invalid).unwrap();
    assert_eq!(doc.access(), Access::Preserve { reorder: true });
    assert_eq!(
        doc.organization_restriction(),
        Some(OrganizationRestriction::PageObjects)
    );
    assert_eq!(doc.organize(&[(1, 0, false)]), Err(Error::Unsupported));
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
fn preserves_forms_and_refuses_to_delete_or_duplicate_widgets() {
    for name in ["gref-a.pdf", "workspace.pdf"] {
        let bytes = fixture(name);
        let doc = Document::open(&bytes).unwrap();
        assert_eq!(doc.access(), Access::Organize);
        assert!(!doc.can_duplicate());
        assert_eq!(&doc.can_delete()[..2], &[true, false]);
        assert_eq!(
            Document::open(&bytes).unwrap().compose(&[(0, 0)]),
            Err(Error::Unsupported)
        );
        assert_eq!(
            Document::open(&bytes).unwrap().organize(&[
                (0, 0, false),
                (1, 0, false),
                (1, 0, false),
            ]),
            Err(Error::Unsupported)
        );
        let one = Document::open(&bytes).unwrap().compose(&[(1, 0)]).unwrap();
        assert_eq!(Document::open(&one).unwrap().rotations().len(), 1);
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

use pdf_core::{Edit, Mark};
fn mark(kind: &str, x: f32, y: f32) -> Edit {
    Edit::Mark(Mark {
        fill: None,
        angle: 0.,
        offset: [0., 0.],
        author: String::new(),
        kind: kind.into(),
        rect: [x, y, x + 56., y + 18.],
        color: [20, 80, 170],
        opacity: 0.65,
        size: if matches!(kind, "text" | "watermark") {
            10.
        } else {
            2.
        },
        text: if matches!(kind, "comment" | "text" | "watermark") {
            "QA (1)".into()
        } else {
            String::new()
        },
        points: if matches!(kind, "ink" | "signature") {
            vec![[0., 0.], [0.2, 0.9], [1., 0.3]]
        } else {
            vec![]
        },
    })
}
fn field(name: &str, value: &str) -> Edit {
    Edit::Field {
        name: name.into(),
        value: value.into(),
    }
}

#[test]
fn edit_then_reorder() {
    let source = fixture("workspace.pdf");
    let doc = Document::open(&source).unwrap();
    let (fields, span) = doc.controls(1).unwrap();
    assert_eq!(fields[0].value, "ALPHA");
    assert_eq!(span.unwrap().text, "GREF A2");
    let edits = vec![
        field("code", "BRAVO"),
        Edit::Replace {
            original: "GREF A2".into(),
            value: "EDIT 2".into(),
        },
        mark("comment", 160., 60.),
        mark("highlight", 36., 130.),
    ];
    let marks = [
        "underline",
        "strikeout",
        "ink",
        "signature",
        "rectangle",
        "ellipse",
        "text",
        "watermark",
        "line",
    ]
    .iter()
    .enumerate()
    .map(|(i, k)| mark(k, 10. + (i % 3) as f32 * 72., 12. + (i / 3) as f32 * 30.))
    .collect();
    let out = doc
        .edit(&[(1, 90, false), (0, 0, false)], &[edits, marks])
        .unwrap();
    save_evidence("edits.pdf", &out);
    assert_eq!(fixture("workspace.pdf"), source);
}

#[test]
fn form_states() {
    for (name, edits) in [
        (
            "pdf-acroform.pdf",
            vec![
                field("person.name", "Ada"),
                field("options.newsletter", "Off"),
                field("person.country", "Suisse"),
                field("person.interests", "OCR"),
            ],
        ),
        ("radio.pdf", vec![field("plan", "B")]),
    ] {
        let doc = Document::open(&fixture(name)).unwrap();
        let out = doc.edit(&[(0, 0, false)], &[edits]).unwrap();
        save_evidence(name, &out);
        let doc = Document::open(&out).unwrap();
        assert_eq!(doc.form_locked(), Some(false));
        let copy = doc
            .edit_with_lock(&[(0, 0, false)], &[vec![]], true)
            .unwrap();
        save_evidence(&format!("locked-{name}"), &copy);
        let reopened = Document::open(&copy).unwrap();
        assert_eq!(reopened.form_locked(), Some(true));
        let (fields, _) = reopened.controls(0).unwrap();
        assert!(!fields.is_empty() && fields.iter().all(|f| f.read_only));
        let change = if name == "radio.pdf" {
            field("plan", "A")
        } else {
            field("person.name", "Other")
        };
        assert_eq!(
            reopened.edit(&[(0, 0, false)], &[vec![change]]),
            Err(Error::Unsupported)
        );
    }
}

#[test]
fn failed_changes_are_atomic() {
    for edit in [
        field("document.reference", "x"),
        field("person.country", "unknown"),
        field("person.notes", "x"),
        field("options.newsletter", "forged"),
        mark("text", -1., 10.),
        mark("unknown", 10., 10.),
    ] {
        let doc = Document::open(&fixture("pdf-acroform.pdf")).unwrap();
        assert!(doc
            .edit(&[(0, 0, false)], &[vec![field("person.name", "Ada"), edit]])
            .is_err());
    }
    for (src, replacement, error) in [
        ("GREF A1", "EXCESSIVE", Error::Overflow),
        ("stale", "OK", Error::InvalidPlan),
        ("GREF A1", "x) Tj", Error::Unsupported),
    ] {
        let doc = Document::open(&fixture("workspace.pdf")).unwrap();
        assert_eq!(
            doc.edit(
                &[(0, 0, false), (1, 0, false)],
                &[
                    vec![Edit::Replace {
                        original: src.into(),
                        value: replacement.into()
                    }],
                    vec![]
                ]
            ),
            Err(error)
        );
    }
    assert!(Document::open(&fixture("pdf-native-text.pdf"))
        .unwrap()
        .controls(0)
        .unwrap()
        .1
        .is_none());
}

#[test]
fn browser_preview_witnesses() {
    // Pre-render the two accepted IPC responses used by the browser test.
    let bytes = fixture("workspace.pdf");
    for (name, edits) in [
        ("ordered.pdf", vec![]),
        (
            "marked.pdf",
            vec![Edit::Mark(Mark {
                fill: None,
                angle: 0.,
                offset: [0., 0.],
                author: String::new(),
                kind: "rectangle".into(),
                rect: [58.5, 73., 178.5, 95.],
                color: [32, 78, 160],
                opacity: 1.,
                size: 2.,
                text: String::new(),
                points: vec![],
            })],
        ),
    ] {
        let copy = Document::open(&bytes)
            .unwrap()
            .edit(
                &[(1, 0, false), (0, 0, false), (2, 0, false)],
                &[edits, vec![], vec![]],
            )
            .unwrap();
        save_evidence(name, &copy);
    }
}

#[test]
fn rejects_active_and_ambiguous_relationships() {
    for (from, to) in [
        ("/F 4 /P 5 0 R", "/F 4 /P 4 0 R"),
        ("/NM (note-A2)", "/AA (note-A2)"),
        ("/Dest [4 0 R", "/Dest [3 0 R"),
        ("/Popup 12 0 R", "/Popup 13 0 R"),
        ("/Fields [9 0 R]", "/Fields [3 0 R]"),
    ] {
        let mut bytes = fixture("workspace.pdf");
        let Some(i) = bytes.windows(from.len()).position(|s| s == from.as_bytes()) else {
            panic!("missing witness: {from}")
        };
        bytes[i..i + from.len()].copy_from_slice(to.as_bytes());
        let doc = Document::open(&bytes).unwrap();
        assert_eq!(doc.access(), Access::ReadOnly, "{from}");
        assert_eq!(doc.compose(&[(1, 90), (0, 0)]), Err(Error::Unsupported));
    }
}

#[test]
fn preserve_does_not_grant_destructive_or_active_operations() {
    let bytes = fixture("pdf-links-layout.pdf");
    let doc = Document::open(&bytes).unwrap();
    assert!(matches!(doc.access(), Access::Preserve { .. }));
    assert!(!doc.can_duplicate() && !doc.can_delete().contains(&true));
    assert_eq!(doc.compose(&[(0, 90)]), Err(Error::Unsupported));
    let mut plan: Vec<_> = (0..8).map(|p| (p, 0, false)).collect();
    plan[0].1 = 90;
    let mut edits = vec![vec![]; 8];
    edits[0].push(mark("comment", 65., 65.));
    let copy = Document::open(&bytes).unwrap().edit(&plan, &edits).unwrap();
    let reopened = Document::open(&copy).unwrap();
    let id = reopened.notes(0).unwrap()[0].id;
    edits[0] = vec![Edit::Note {
        id,
        value: "Révisé".into(),
    }];
    plan[0].1 = 0;
    let second = reopened.edit(&plan, &edits).unwrap();
    let notes = Document::open(&second).unwrap().notes(0).unwrap();
    assert_eq!(notes.len(), 1);
    assert_eq!(notes[0].content, "Révisé");
    edits.swap(0, 1);
    assert!(Document::open(&copy).unwrap().edit(&plan, &edits).is_err());
    for (from, to) in [
        ("/S /URI", "/S /Bad"),
        ("/NeedAppearances false", "/NeedAppearances true "),
    ] {
        let mut bytes = fixture("workspace.pdf");
        let i = bytes
            .windows(from.len())
            .position(|s| s == from.as_bytes())
            .unwrap();
        bytes[i..i + from.len()].copy_from_slice(to.as_bytes());
        let doc = Document::open(&bytes).unwrap();
        assert!(doc.controls(1).unwrap().0.is_empty());
        assert_eq!(doc.form_locked(), None);
        assert_eq!(
            Document::open(&bytes).unwrap().edit_with_lock(
                &[(0, 90, false), (1, 0, false), (2, 0, false)],
                &[vec![], vec![], vec![]],
                true
            ),
            Err(Error::Unsupported)
        );
        if from == "/S /URI" {
            assert!(!doc.can_reorder());
        }
        doc.compose(&[(0, 90), (1, 0), (2, 0)]).unwrap();
    }
}

#[test]
fn repaired_xref_is_for_viewing_only() {
    let mut bytes = fixture("geometry.pdf");
    let offset = bytes.windows(9).rposition(|w| w == b"startxref").unwrap();
    bytes.truncate(offset);
    bytes.extend_from_slice(b"startxref\n0\n%%EOF\n");
    assert!(matches!(Document::open(&bytes), Err(Error::Invalid)));
    let doc = Document::open_for_viewing(&bytes).unwrap();
    assert_eq!(doc.rotations(), [0, 90, 180, 270]);
    assert_eq!(doc.access(), Access::ReadOnly);
    assert_eq!(doc.compose(&[(0, 90)]), Err(Error::Unsupported));
    assert!(Document::open_for_viewing(b"not a PDF").is_err());
}

#[test]
fn courier_fit_and_note_are_distinct_on_rotated_crop() {
    let source = fixture("gref-a.pdf");
    for (width, height) in [(38., 12.5), (37.99, 12.5), (38., 12.49)] {
        let Edit::Mark(mut text) = mark("text", 12., 8.) else {
            unreachable!()
        };
        text.rect = [12., 8., 12. + width, 8. + height];
        let out = Document::open(&source).unwrap().edit(
            &[(1, 90, false), (0, 0, false)],
            &[vec![Edit::Mark(text), mark("comment", 86.25, 73.)], vec![]],
        );
        if width < 38. || height < 12.5 {
            assert_eq!(out, Err(Error::Overflow));
        } else {
            let bytes = out.unwrap();
            let reopened = Document::open(&bytes).unwrap();
            let notes = reopened.notes(0).unwrap();
            assert_eq!(notes.len(), 1);
            assert_eq!(notes[0].rect, [86.25, 73., 142.25, 91.]);
            assert_eq!(reopened.controls(0).unwrap().1.unwrap().text, "GREF A2");
            let replaced = reopened
                .edit(
                    &[(0, 0, false), (1, 0, false)],
                    &[
                        vec![Edit::Replace {
                            original: "GREF A2".into(),
                            value: "EDIT 2".into(),
                        }],
                        vec![],
                    ],
                )
                .unwrap();
            let final_copy = Document::open(&replaced).unwrap();
            assert_eq!(final_copy.controls(0).unwrap().1.unwrap().text, "EDIT 2");
            assert_eq!(final_copy.notes(0).unwrap().len(), 1);
            save_evidence("pages-rework-composed.pdf", &replaced);
        }
    }
}

#[test]
fn cardinal_page_text_on_intrinsically_rotated_crops() {
    let source = fixture("geometry.pdf");
    // All four views finish at 90° but use different intrinsic and edit rotations.
    let plan = [
        (0, 90, false),
        (1, 0, false),
        (2, 270, false),
        (3, 180, false),
    ];
    let edits = [90., 0., 270., 180.].map(|angle| {
        let Edit::Mark(mut text) = mark("text", 20., 30.) else {
            unreachable!()
        };
        text.angle = angle;
        text.text = "QA ANGLE".into();
        text.size = 12.;
        text.opacity = 1.;
        text.color = [220, 0, 180];
        text.rect = if angle == 90. || angle == 270. {
            [50., 30., 70., 110.]
        } else {
            [20., 60., 100., 80.]
        };
        vec![Edit::Mark(text)]
    });
    let out = Document::open(&source)
        .unwrap()
        .edit(&plan, &edits)
        .unwrap();
    assert_eq!(Document::open(&out).unwrap().rotations(), [90; 4]);
    assert_eq!(source, fixture("geometry.pdf"));
    save_evidence("cardinal-text.pdf", &out);

    let Edit::Mark(original) = &edits[0][0] else {
        unreachable!()
    };
    let mut invalid = original.clone();
    invalid.angle = 45.;
    let copy = |text| {
        Document::open(&source)
            .unwrap()
            .edit(&plan[..1], &[vec![Edit::Mark(text)]])
    };
    assert_eq!(copy(invalid), Err(Error::InvalidPlan));
    let mut overflow = original.clone();
    overflow.rect[3] = 60.;
    assert_eq!(copy(overflow), Err(Error::Overflow));
    assert!(copy(original.clone()).is_ok());
}

#[test]
fn duplicated_pages_keep_text_and_comments_local_to_their_occurrence() {
    use mupdf::pdf::PdfDocument;
    use PageKind::{Copy, Original};

    let source = fixture("gref-a.pdf");
    let text = |value: &str| {
        let Edit::Mark(mut text) = mark("text", 24., 44.) else {
            unreachable!()
        };
        text.rect[2] += 60.;
        text.text = value.into();
        Edit::Mark(text)
    };
    let result = Document::open(&source)
        .unwrap()
        .edit_occurrences(
            &[(0, 90, Copy), (1, 0, Original), (0, 0, Original)],
            &[
                vec![text("COPY-ONLY-4201"), mark("comment", 100., 90.)],
                vec![],
                vec![text("ORIGINAL-4201")],
            ],
            false,
        )
        .unwrap();
    let pdf = PdfDocument::from_bytes(&result).unwrap();
    let original = pdf.find_page(2).unwrap();
    assert!(original.get_dict("Annots").unwrap().is_none());
    let copy = pdf.find_page(0).unwrap();
    let annots = copy.get_dict("Annots").unwrap().unwrap();
    assert_eq!(annots.len().unwrap(), 1);
    assert_eq!(
        annots
            .get_array(0)
            .unwrap()
            .unwrap()
            .get_dict("Subtype")
            .unwrap()
            .unwrap()
            .as_name()
            .unwrap(),
        b"Text"
    );
    assert_ne!(copy.as_indirect().unwrap(), original.as_indirect().unwrap());
    assert_eq!(Document::open(&result).unwrap().rotations(), [90, 0, 0]);
    assert_eq!(source, fixture("gref-a.pdf"));
    save_evidence("pages-rework-occurrences.pdf", &result);
}

#[test]
fn remap_labels_but_keep_open_action_and_bookmark_targets() {
    use mupdf::pdf::PdfDocument;
    let mut pdf = PdfDocument::from_bytes(&fixture("geometry.pdf")).unwrap();
    let mut catalog = pdf.catalog().unwrap();
    let pages = catalog
        .get_dict("Pages")
        .unwrap()
        .unwrap()
        .get_dict("Kids")
        .unwrap()
        .unwrap();
    let target = pages.get_array(0).unwrap().unwrap().as_indirect().unwrap();
    let bookmark = pages.get_array(1).unwrap().unwrap().as_indirect().unwrap();
    catalog
        .dict_put(
            "OpenAction",
            pdf.new_object_from_str(&format!("<< /S /GoTo /D [{target} 0 R /Fit] >>"))
                .unwrap(),
        )
        .unwrap();
    let item = pdf
        .new_object_from_str(&format!("<< /Title (Index) /Dest [{bookmark} 0 R /Fit] >>"))
        .unwrap();
    let mut outlines = pdf.new_dict().unwrap();
    outlines
        .dict_put("First", pdf.add_object(&item).unwrap())
        .unwrap();
    catalog.dict_put("Outlines", outlines).unwrap();
    catalog
        .dict_put(
            "PageLabels",
            pdf.new_object_from_str("<< /Nums [0 << /S /r /St 5 >> 2 << /P (Appendix) >>] >>")
                .unwrap(),
        )
        .unwrap();
    let mut bytes = vec![];
    pdf.write_to_with_options(&mut bytes, Default::default())
        .unwrap();
    let doc = Document::open(&bytes).unwrap();
    assert_eq!(doc.can_delete(), [true; 4]);
    let out = doc.compose(&[(1, 90), (0, 0)]).unwrap();
    let copy = PdfDocument::from_bytes(&out).unwrap();
    let nums = copy
        .catalog()
        .unwrap()
        .get_dict("PageLabels")
        .unwrap()
        .unwrap()
        .get_dict("Nums")
        .unwrap()
        .unwrap();
    for (index, n) in [(1, 6), (3, 5)] {
        assert_eq!(
            nums.get_array(index)
                .unwrap()
                .unwrap()
                .get_dict("St")
                .unwrap()
                .unwrap()
                .as_int()
                .unwrap(),
            n
        );
    }
    assert_eq!(Document::open(&out).unwrap().can_delete(), [true; 2]);
    save_evidence("navigation.pdf", &out);
}

#[test]
fn duplicate_unreferenced_sheet_next_to_widgets_and_links() {
    let source = fixture("workspace.pdf");
    let doc = Document::open(&source).unwrap();
    assert_eq!(doc.duplicable_pages().unwrap(), [true, false, true]);
    let bytes = doc
        .organize(&[
            (2, 90, false),
            (1, 180, false),
            (2, 0, false),
            (0, 0, false),
        ])
        .unwrap();
    assert_eq!(
        Document::open(&bytes).unwrap().can_delete(),
        [true, false, true, true]
    );
    save_evidence("repeated.pdf", &bytes);
}

#[test]
fn graft_does_not_merge_forms_or_alias_page_resources() {
    let a = fixture("workspace.pdf");
    let b = fixture("geometry.pdf");
    let mut doc = Document::open(&a).unwrap();
    assert_eq!(
        doc.import(&Document::open(&a).unwrap(), &[0, 1]),
        Err(Error::Unsupported)
    );
    let donor = Document::open(&b).unwrap();
    let ids = doc.import(&donor, &[1, 0, 1]).unwrap();
    let copy = doc
        .compose(&[(ids[0], 90), (1, 0), (ids[1], 270), (0, 90), (ids[2], 0)])
        .unwrap();
    let reopened = Document::open(&copy).unwrap();
    assert_eq!(reopened.rotations(), [180, 0, 270, 90, 90]);
    assert_eq!(reopened.can_delete(), [true, false, true, true, true]);
    save_evidence("merged.pdf", &copy);
}

#[test]
fn appearance_and_semantics_of_advanced_marks() {
    let Edit::Mark(mut arrow) = mark("arrow", 30., 90.) else {
        unreachable!()
    };
    arrow.points = vec![[0., 0.5], [1., 0.5], [0.8, 0.2], [0.8, 0.8]];
    let Edit::Mark(mut ellipse) = mark("ellipse", 30., 50.) else {
        unreachable!()
    };
    ellipse.fill = Some([255, 0, 0]);
    let Edit::Mark(mut text) = mark("text", 30., 20.) else {
        unreachable!()
    };
    text.text = "Été (à)".into();
    let mut mask = ellipse.clone();
    mask.kind = "rectangle".into();
    mask.rect = [10., 120., 100., 140.];
    mask.fill = Some([0; 3]);
    mask.color = [0; 3];
    mask.opacity = 1.;
    let out = Document::open(&fixture("geometry.pdf"))
        .unwrap()
        .edit(
            &[(0, 0, false)],
            &[vec![
                Edit::Mark(arrow),
                Edit::Mark(ellipse),
                Edit::Mark(text),
                Edit::Mark(mask),
            ]],
        )
        .unwrap();
    save_evidence("advanced.pdf", &out);
}

#[test]
fn conversion_keeps_accents_selection_and_rejects_empty_text() {
    let doc = Document::open(&fixture("conversion-simple-text.pdf")).unwrap();
    let text = &[
        b"English digital document - second page.".as_slice(),
        "Conversion locale PDF\nDocument numérique français : été, élève, Noël. <test> &"
            .as_bytes(),
    ];
    for format in ["txt", "html", "docx"] {
        let output = doc.convert(format, &[1, 0], text, 96).unwrap();
        assert_eq!(output.pages, 2);
        save_evidence(&format!("converted.{}", output.extension), &output.bytes);
    }
    for invalid in [vec![0, 0], vec![0, 2], vec![0], vec![]] {
        assert!(doc.convert("txt", &invalid, text, 96).is_err());
    }
    assert!(doc.convert("png", &[1, 0], text, 96).is_err());
    assert!(doc.convert("docx", &[0], &[b""], 96).is_err());
    assert!(Document::open(&fixture("signature-placeholder.pdf"))
        .unwrap()
        .convert("txt", &[0], &[b"test"], 96)
        .is_err());
}

#[test]
fn removes_only_named_destinations_whose_pages_are_removed() {
    use mupdf::pdf::PdfDocument;
    let mut pdf = PdfDocument::from_bytes(&fixture("geometry.pdf")).unwrap();
    let mut catalog = pdf.catalog().unwrap();
    let pages = catalog
        .get_dict("Pages")
        .unwrap()
        .unwrap()
        .get_dict("Kids")
        .unwrap()
        .unwrap();
    let id = pages.get_array(2).unwrap().unwrap().as_indirect().unwrap();
    let names = pdf
        .new_object_from_str(&format!(
            "<< /Dests << /Names [(anchor) << /D [{id} 0 R /Fit] >>] >> >>"
        ))
        .unwrap();
    catalog.dict_put("Names", names).unwrap();
    let item = pdf
        .new_object_from_str("<< /Title (Index) /Dest (anchor) >>")
        .unwrap();
    let mut outlines = pdf.new_dict().unwrap();
    outlines
        .dict_put("First", pdf.add_object(&item).unwrap())
        .unwrap();
    catalog.dict_put("Outlines", outlines).unwrap();
    let mut bytes = vec![];
    pdf.write_to_with_options(&mut bytes, Default::default())
        .unwrap();
    let doc = Document::open(&bytes).unwrap();
    assert_eq!(doc.can_delete(), [true; 4]);
    assert_eq!(doc.importable_pages().unwrap(), [false; 4]);
    let without_target = doc.compose(&[(0, 0), (1, 0)]).unwrap();
    let reduced = PdfDocument::from_bytes(&without_target)
        .unwrap()
        .catalog()
        .unwrap();
    assert!(reduced.get_dict("Names").unwrap().is_none());
    assert!(reduced.get_dict("Outlines").unwrap().is_none());
    let out = Document::open(&bytes)
        .unwrap()
        .compose(&[(2, 90), (1, 0)])
        .unwrap();
    assert_eq!(Document::open(&out).unwrap().can_delete(), [true; 2]);
    save_evidence("named.pdf", &out);
}

#[test]
fn organization_public_corpus() {
    use PageKind::{Blank, Copy, Original};
    let report = "report-navigation.pdf";
    type Plan = [(usize, usize, PageKind)];
    let c01: &[(&str, &Plan)] = &[
        (
            "delete-one",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (2, 0, Original),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "delete-named",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (2, 0, Original),
                (3, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "delete-open",
            &[
                (1, 0, Original),
                (2, 0, Original),
                (3, 0, Original),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "delete-multi",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (3, 0, Original),
                (4, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "copy-one",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (2, 0, Original),
                (2, 0, Copy),
                (3, 0, Original),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "copy-multi",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (2, 0, Original),
                (3, 0, Original),
                (2, 0, Copy),
                (3, 0, Copy),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "keep-copy-only",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (2, 0, Copy),
                (3, 0, Original),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "copy-before-target",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (2, 0, Copy),
                (2, 0, Original),
                (3, 0, Original),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "insert",
            &[
                (0, 0, Original),
                (1, 0, Original),
                (2, 0, Original),
                (3, 0, Original),
                (3, 0, Blank),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
        (
            "move",
            &[
                (2, 0, Original),
                (3, 0, Original),
                (0, 0, Original),
                (1, 0, Original),
                (4, 0, Original),
                (5, 0, Original),
                (6, 0, Original),
                (7, 0, Original),
            ],
        ),
    ];
    let bytes = fixture(report);
    for &(scenario, plan) in c01 {
        let copy = Document::open(&bytes)
            .unwrap()
            .edit_occurrences(plan, &vec![vec![]; plan.len()], false)
            .unwrap();
        save_evidence(&format!("pages-c01-{scenario}.pdf"), &copy);
        if scenario == "copy-one" {
            let removed_copy = Document::open(&copy)
                .unwrap()
                .compose(&[
                    (0, 0),
                    (1, 0),
                    (2, 0),
                    (4, 0),
                    (5, 0),
                    (6, 0),
                    (7, 0),
                    (8, 0),
                ])
                .unwrap();
            save_evidence("pages-c01-remove-copy.pdf", &removed_copy);
        }
    }
    for (profile, fixture_name, count) in [
        ("c02", "slide-overlays.pdf", 4),
        ("c03-raster", "scan-raster-only.pdf", 3),
        ("c03-invisible", "scan-invisible-text.pdf", 3),
        ("c03-hybrid", "scan-hybrid.pdf", 3),
    ] {
        let bytes = fixture(fixture_name);
        let base: Vec<_> = (0..count).map(|p| (p, 0, Original)).collect();
        let mut removed = base.clone();
        removed.remove(1);
        let mut duplicated = base;
        duplicated.insert(2, (1, 0, Copy));
        for (scenario, plan) in [("delete", removed), ("copy", duplicated)] {
            let result = Document::open(&bytes)
                .unwrap()
                .edit_occurrences(&plan, &vec![vec![]; plan.len()], false)
                .unwrap();
            save_evidence(&format!("pages-{profile}-{scenario}.pdf"), &result);
        }
    }

    let slides = fixture("slide-overlays.pdf");
    let without_bookmark = Document::open(&slides)
        .unwrap()
        .compose(&[(1, 0), (2, 0), (3, 0)])
        .unwrap();
    save_evidence("pages-c02-delete-target.pdf", &without_bookmark);

    let anomalous = fixture("slide-missing-outline.pdf");
    let doc = Document::open(&anomalous).unwrap();
    assert_eq!(
        doc.organization_restriction(),
        Some(OrganizationRestriction::Outlines)
    );
    assert!(!doc.can_insert_blank());
    assert_eq!(doc.can_delete(), [false; 4]);
    assert_eq!(doc.duplicable_pages().unwrap(), [false; 4]);
    assert_eq!(
        doc.compose(&[(0, 0), (1, 0), (3, 0)]),
        Err(Error::Unsupported)
    );
    assert_eq!(
        Document::open(&bytes).unwrap().compose(&[]),
        Err(Error::InvalidPlan)
    );
}

#[test]
fn duplicates_popup_and_edits_only_the_copied_annotation() {
    use mupdf::pdf::PdfDocument;
    use PageKind::{Copy, Original};

    let mut pdf = PdfDocument::from_bytes(&fixture("report-navigation.pdf")).unwrap();
    let page = pdf
        .catalog()
        .unwrap()
        .get_dict("Pages")
        .unwrap()
        .unwrap()
        .get_dict("Kids")
        .unwrap()
        .unwrap()
        .get_array(2)
        .unwrap()
        .unwrap();
    let mut annots = page.get_dict("Annots").unwrap().unwrap();
    let mut note = annots.get_array(1).unwrap().unwrap();
    let note_id = note.as_indirect().unwrap();
    let popup = pdf.new_object_from_str(&format!(
        "<< /Type /Annot /Subtype /Popup /Rect [340 350 380 400] /Parent {note_id} 0 R /P {} 0 R >>",
        page.as_indirect().unwrap(),
    )).unwrap();
    let popup = pdf.add_object(&popup).unwrap();
    note.dict_put("Popup", popup.try_clone().unwrap()).unwrap();
    annots.array_push(popup).unwrap();
    let mut source = Vec::new();
    pdf.write_to_with_options(&mut source, Default::default())
        .unwrap();

    let document = Document::open(&source).unwrap();
    let plan = [(2, 90, Copy), (2, 0, Original)];
    let edits = [
        vec![Edit::Note {
            id: note_id,
            value: "Only the copy".into(),
        }],
        vec![],
    ];
    let bytes = document.edit_occurrences(&plan, &edits, false).unwrap();
    let reopened = Document::open(&bytes).unwrap();
    let copy = &reopened.notes(0).unwrap()[0];
    let original = &reopened.notes(1).unwrap()[0];
    assert_eq!(copy.content, "Only the copy");
    assert_eq!(original.content, "Synthetic note");
    assert_ne!(copy.id, original.id);
    assert_eq!(reopened.rotations(), [90, 0]);
    save_evidence("pages-c01-popup-source.pdf", &source);
    save_evidence("pages-c01-popup-copy.pdf", &bytes);
}
