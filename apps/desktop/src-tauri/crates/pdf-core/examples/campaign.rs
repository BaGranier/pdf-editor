//! QA only. No path or PDF content in the result. Input on stdin, copy on stdout.
use pdf_core::{Document, Edit, Error, Mark, MAX_BYTES};
use std::io::{self, Read, Write};

fn run() -> Result<(), Error> {
    let mut bytes = Vec::new();
    io::stdin()
        .take(MAX_BYTES as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| Error::Invalid)?;
    let doc = Document::open(&bytes)?;
    let n = doc.rotations().len();
    eprintln!(
        "OPEN {:?} {n} delete={} duplicate={}",
        doc.access(),
        doc.can_delete().iter().filter(|v| **v).count(),
        doc.can_duplicate()
    );
    let mut plan: Vec<_> = (0..n).map(|p| (p, 0, false)).collect();
    let mut edits = vec![vec![]; n];
    let mut args = std::env::args().skip(1);
    match args.next().as_deref() {
        Some("remove") if n > 1 => {
            let i = doc
                .can_delete()
                .iter()
                .rposition(|v| *v)
                .ok_or(Error::Unsupported)?;
            plan.remove(i);
            edits.pop();
        }
        Some("repeat") => {
            let i = doc
                .duplicable_pages()?
                .iter()
                .position(|v| *v)
                .ok_or(Error::Unsupported)?;
            plan.push((i, 90, false));
            edits.push(vec![]);
        }
        Some("rotate") => plan[0].1 = 90,
        Some("move") if n > 1 => plan.swap(0, 1),
        Some("annotate") => {
            let coords: Vec<f32> = args.map(|s| s.parse().unwrap_or(f32::NAN)).collect();
            edits[0].push(Edit::Mark(Mark {
                fill: None,
                angle: 0.,
                offset: [0., 0.],
                author: String::new(),
                kind: "rectangle".into(),
                rect: coords.try_into().map_err(|_| Error::InvalidPlan)?,
                color: [20, 80, 160],
                opacity: 1.,
                size: 2.,
                points: vec![],
                text: String::new(),
            }));
        }
        None => return Ok(()),
        _ => return Err(Error::InvalidPlan),
    }
    let copy = doc.edit(&plan, &edits)?;
    io::stdout().write_all(&copy).map_err(|_| Error::Integrity)
}
fn main() -> Result<(), Error> {
    run()
}
