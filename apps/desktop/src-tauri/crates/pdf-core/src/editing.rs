//! Printable annotations with local Form XObjects. No page resource names
//! are injected and no original appearance is reused for a different object.
use super::{relations::get, *};
use mupdf::Buffer;
use std::fmt::Write;

#[derive(Clone, Debug)]
pub enum Edit {
    Mark(Mark),
    Note { id: i32, value: String },
    Field { name: String, value: String },
    Replace { original: String, value: String },
}

#[derive(Clone, Debug)]
pub struct Mark {
    pub kind: String,
    pub author: String,
    pub angle: f32,
    pub offset: [f32; 2],
    pub rect: [f32; 4],
    pub fill: Option<[u8; 3]>,
    pub color: [u8; 3],
    pub opacity: f32,
    pub size: f32,
    pub text: String,
    /// Relative to the lower left of the rectangle, normalized to 0..1.
    pub points: Vec<[f32; 2]>,
}

pub(super) fn rect(obj: &PdfObject) -> Result<[f32; 4]> {
    if !obj.is_array()? || obj.len()? != 4 {
        return Err(Error::Unsupported);
    }
    let mut r = [0.; 4];
    for (out, v) in r.iter_mut().zip(obj.array_iter()?) {
        let v = v?;
        if !v.is_number()? {
            return Err(Error::Unsupported);
        }
        *out = v.as_float()?;
    }
    Ok(r)
}

pub(super) fn bounds(page: &PdfObject) -> Result<[f32; 4]> {
    let mut r = rect(
        &page
            .get_dict_inheritable("MediaBox")?
            .ok_or(Error::Invalid)?,
    )?;
    if let Some(crop) = page.get_dict_inheritable("CropBox")? {
        let c = rect(&crop)?;
        for i in 0..2 {
            r[i] = r[i].max(c[i]);
            r[i + 2] = r[i + 2].min(c[i + 2]);
        }
    }
    Ok(r)
}

pub(super) fn ascii(text: &str) -> bool {
    text.len() <= 256 && text.bytes().all(|b| (32..=126).contains(&b))
}
pub(super) fn literal(text: &str) -> String {
    text.replace('\\', "\\\\")
        .replace('(', "\\(")
        .replace(')', "\\)")
}

// Encode the printable Latin-1 subset of WinAnsi as PDF octal escapes.
// /Contents separately carries the original Unicode string.
fn courier(text: &str) -> Result<String> {
    let mut out = String::new();
    if text.chars().count() > 256 {
        return Err(Error::InvalidPlan);
    }
    for ch in text.chars() {
        match ch {
            '(' | ')' | '\\' => {
                out.push('\\');
                out.push(ch);
            }
            ' '..='~' => out.push(ch),
            '¡'..='ÿ' if ch != '\u{ad}' => write!(out, "\\{:03o}", ch as u32).unwrap(),
            _ => return Err(Error::Unsupported),
        }
    }
    Ok(out)
}

pub(super) fn appearance(
    doc: &mut PdfDocument,
    w: f32,
    h: f32,
    opacity: f32,
    paint: &str,
) -> Result<PdfObject> {
    let dict=doc.new_object_from_str(&format!("<< /Type /XObject /Subtype /Form /BBox [0 0 {w:.4} {h:.4}]
        /Resources << /ExtGState << /GS << /CA {opacity:.4} /ca {opacity:.4} >> >>
        /Font << /F0 << /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >> >> >> >>"))?;
    let buffer = Buffer::from_bytes(format!("q /GS gs\n{paint}\nQ\n").as_bytes())?;
    let mut ap = doc.new_dict()?;
    ap.dict_put("N", doc.add_stream(&buffer, Some(&dict), false)?)?;
    Ok(ap)
}

fn add_mark(doc: &mut PdfDocument, page: &mut PdfObject, mark: &Mark) -> Result<()> {
    let [x, y, right, top] = mark.rect;
    let [left, bottom, max_x, max_y] = bounds(page)?;
    let (w, h) = (right - x, top - y);
    let s = mark.size;
    if !mark.rect.iter().all(|v| v.is_finite())
        || x < left
        || y < bottom
        || right > max_x
        || top > max_y
        || w < 1.
        || h < 1.
        || !(0.0..=1.).contains(&mark.opacity)
        || !(0.5..=96.).contains(&s)
        || (mark.fill.is_some() && !matches!(mark.kind.as_str(), "rectangle" | "ellipse"))
        || (mark.kind != "text" && !(-180.0..=180.0).contains(&mark.angle))
        || mark.offset.iter().any(|v| !(-0.4..=0.4).contains(v))
        || mark.points.len() > 2048
    {
        return Err(Error::InvalidPlan);
    }
    let kind = mark.kind.as_str();
    let text = matches!(kind, "text" | "watermark" | "comment");
    let ink = matches!(kind, "ink" | "signature");
    if text == mark.text.trim().is_empty()
        || (!matches!(kind, "line" | "arrow") && ink == mark.points.is_empty())
        || (kind == "arrow" && mark.points.len() != 4)
        || (kind == "line" && !matches!(mark.points.len(), 0 | 2))
        || (!text && s > w.min(h))
    {
        return Err(Error::InvalidPlan);
    }
    let [r, g, b] = mark.color.map(|c| c as f32 / 255.);
    let rgb = format!("{r:.5} {g:.5} {b:.5}");
    let mut annot = doc.new_object_from_str(&format!(
        "<< /Type /Annot /F 4 /Rect [{x:.4} {y:.4} {right:.4} {top:.4}] /C [{rgb}] /CA {:.4} >>",
        mark.opacity
    ))?;
    let mut paint = format!("{rgb} rg {rgb} RG {s:.4} w 1 J 1 j\n");
    let op = if let Some(fill) = mark.fill {
        let [red, green, blue] = fill.map(|v| v as f32 / 255.);
        let ic = format!("{red:.5} {green:.5} {blue:.5}");
        annot.dict_put("IC", doc.new_object_from_str(&format!("[{ic}]"))?)?;
        writeln!(paint, "{ic} rg").unwrap();
        "B"
    } else {
        "S"
    };
    let d = s / 2.;
    let subtype = match kind {
        "comment" => {
            paint.push_str(&format!(
                "0 0 {w} {h} re f 1 g 2 {} {} 2 re f",
                h * 0.55,
                w - 4.
            ));
            "Text"
        }
        "text" | "watermark" => {
            // The appearance BBox is the PDF footprint. Map text-local PDF
            // axes into it before painting, using exact quarter-turn matrices.
            let (width, height) = if kind == "text" {
                match mark.angle {
                    0. => (w, h),
                    90. => {
                        writeln!(paint, "0 1 -1 0 {w:.4} 0 cm").unwrap();
                        (h, w)
                    }
                    180. => {
                        writeln!(paint, "-1 0 0 -1 {w:.4} {h:.4} cm").unwrap();
                        (w, h)
                    }
                    270. => {
                        writeln!(paint, "0 -1 1 0 0 {h:.4} cm").unwrap();
                        (h, w)
                    }
                    _ => return Err(Error::InvalidPlan),
                }
            } else {
                (w, h)
            };
            if s < 4.
                || s * 0.6 * mark.text.chars().count() as f32 + 2. > width
                || s * 1.25 > height
            {
                return Err(Error::Overflow);
            }
            if kind == "watermark" {
                let (sin, cos) = mark.angle.to_radians().sin_cos();
                let x = w * (0.5 + mark.offset[0]);
                let y = h * (0.5 + mark.offset[1]);
                writeln!(
                    paint,
                    "{cos:.6} {sin:.6} {:.6} {cos:.6} {x:.4} {y:.4} cm",
                    -sin
                )
                .unwrap();
                writeln!(
                    paint,
                    "BT /F0 {s:.4} Tf {:.4} {:.4} Td ({}) Tj ET",
                    -s * 0.3 * mark.text.chars().count() as f32,
                    -s * 0.35,
                    courier(&mark.text)?
                )
                .unwrap();
            } else {
                paint.push_str(&format!(
                    "BT /F0 {s:.4} Tf 1 {:.4} Td ({}) Tj ET",
                    height - s,
                    courier(&mark.text)?
                ));
            }
            annot.dict_put("DA", doc.new_string(&format!("/F0 {s:.4} Tf {rgb} rg"))?)?;
            if kind == "text" {
                "FreeText"
            } else {
                "Stamp"
            }
        }
        "rectangle" => {
            paint.push_str(&format!("{d} {d} {} {} re {op}", w - s, h - s));
            "Square"
        }
        "ellipse" => {
            let (a, b) = (w / 2., h / 2.);
            let (u, v) = ((a - d) * 0.5522848, (b - d) * 0.5522848);
            let (e, f) = (w - d, h - d);
            paint.push_str(&format!("{a} {d} m {} {d} {e} {} {e} {b} c {e} {} {} {f} {a} {f} c {} {f} {d} {} {d} {b} c {d} {} {} {d} {a} {d} c {op}",a+u,b-v,b+v,a+u,a-u,b+v,b-v,a-u));
            "Circle"
        }
        "highlight" | "underline" | "strikeout" => {
            annot.dict_put(
                "QuadPoints",
                doc.new_object_from_str(&format!("[{x} {top} {right} {top} {x} {y} {right} {y}]"))?,
            )?;
            if kind == "highlight" {
                paint.push_str(&format!("0 0 {w} {h} re f"));
                "Highlight"
            } else {
                let t = if kind == "underline" { d } else { h / 2. };
                paint.push_str(&format!("0 {t} m {w} {t} l S"));
                if kind == "underline" {
                    "Underline"
                } else {
                    "StrikeOut"
                }
            }
        }
        "ink" | "signature" | "line" | "arrow" => {
            let line = [[0., 0.], [1., 1.]];
            let points = if mark.points.is_empty() {
                &line[..]
            } else {
                mark.points.as_slice()
            };
            if points.len() < 2 {
                return Err(Error::InvalidPlan);
            }
            let mut coords = doc.new_array()?;
            for (i, &[px, py]) in points.iter().enumerate() {
                if !(0.0..=1.).contains(&px) || !(0.0..=1.).contains(&py) {
                    return Err(Error::InvalidPlan);
                }
                let (u, v) = (d + px * (w - s), d + py * (h - s));
                if kind == "arrow" && i >= 2 {
                    let [ex, ey] = points[1];
                    writeln!(
                        paint,
                        "{u:.4} {v:.4} m {:.4} {:.4} l",
                        d + ex * (w - s),
                        d + ey * (h - s)
                    )
                    .unwrap();
                    continue;
                }
                coords.array_push(doc.new_real(x + u)?)?;
                coords.array_push(doc.new_real(y + v)?)?;
                writeln!(paint, "{u:.4} {v:.4} {}", if i == 0 { "m" } else { "l" }).unwrap();
            }
            paint.push('S');
            if ink {
                let mut list = doc.new_array()?;
                list.array_push(coords)?;
                annot.dict_put("InkList", list)?;
                "Ink"
            } else {
                if kind == "arrow" {
                    annot.dict_put("LE", doc.new_object_from_str("[/None /OpenArrow]")?)?;
                }
                annot.dict_put("L", coords)?;
                "Line"
            }
        }
        _ => return Err(Error::Unsupported),
    };
    if !text {
        annot.dict_put(
            "BS",
            doc.new_object_from_str(&format!("<< /W {s:.4} /S /S >>"))?,
        )?;
    }
    annot.dict_put("Subtype", doc.new_name(subtype)?)?;
    annot.dict_put("P", page.try_clone()?)?;
    annot.dict_put("Subj", doc.new_string(kind)?)?;
    if text {
        annot.dict_put("Contents", notes::string(doc, &mark.text)?)?;
        if !mark.author.is_empty() {
            annot.dict_put("T", notes::string(doc, &mark.author)?)?;
        }
    }
    annot.dict_put("AP", appearance(doc, w, h, mark.opacity, &paint)?)?;
    let mut annots = match page.get_dict("Annots")? {
        Some(a) if a.is_array()? => a.copy_array()?,
        Some(a) if !a.is_null()? => return Err(Error::Unsupported),
        _ => doc.new_array()?,
    };
    annots.array_push(doc.add_object(&annot)?)?;
    page.dict_put("Annots", annots)?;
    Ok(())
}

pub(super) fn apply(doc: &mut PdfDocument, page: &mut PdfObject, edits: &[Edit]) -> Result<()> {
    let mut names = BTreeSet::new();
    let mut replaced = false;
    let mut updated = BTreeSet::new();
    for edit in edits {
        match edit {
            Edit::Note { id, value } if updated.insert(*id) => {
                notes::update(doc, page, *id, value)?
            }
            Edit::Mark(m) => add_mark(doc, page, m)?,
            Edit::Field { name, value } if names.insert(name) => {
                super::forms::set(doc, page, name, value)?
            }
            Edit::Replace { original, value } if !replaced => {
                super::text::replace(doc, page, original, value)?;
                replaced = true;
            }
            _ => return Err(Error::InvalidPlan),
        }
    }
    Ok(())
}

pub(super) fn verify(page: &PdfObject, edits: &[Edit]) -> Result<()> {
    let mut count = 0;
    for edit in edits.iter().rev() {
        match edit {
            Edit::Note { id, value } => {
                if !notes::list(page)?
                    .iter()
                    .any(|n| n.id == *id && n.content == *value)
                {
                    return Err(Error::Integrity);
                }
            }
            Edit::Mark(m) => {
                count += 1;
                let list = get(page, "Annots")?;
                let i = list.len()?.checked_sub(count).ok_or(Error::Integrity)?;
                let a = list.get_array(i as i32)?.ok_or(Error::Integrity)?;
                if get(&a, "Subj")?.as_bytes()? != m.kind.as_bytes()
                    || !get(&get(&a, "AP")?, "N")?.is_stream()?
                    || rect(&get(&a, "Rect")?)?
                        .iter()
                        .zip(m.rect)
                        .any(|(a, b)| (a - b).abs() > 0.02)
                {
                    return Err(Error::Integrity);
                }
            }
            Edit::Field { name, value } => {
                if !super::forms::fields(page)?
                    .iter()
                    .any(|f| f.name == *name && f.value == *value)
                {
                    return Err(Error::Integrity);
                }
            }
            Edit::Replace { value, .. } => {
                if super::text::span(page)?.text != *value {
                    return Err(Error::Integrity);
                }
            }
        }
    }
    Ok(())
}
