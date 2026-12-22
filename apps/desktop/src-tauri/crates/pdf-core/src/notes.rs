//! Text note contents are separate from their icon appearance. Do not edit
//! FreeText, rich text, locked, hidden or action-bearing annotations this way.
use super::{editing::rect, relations::get, *};
use std::fmt::Write;

pub struct Note {
    pub id: i32,
    pub rect: [f32; 4],
    pub content: String,
    pub author: String,
}

pub(super) fn string(doc: &PdfDocument, value: &str) -> Result<PdfObject> {
    if value.len() > 4096 || value.contains('\0') {
        return Err(Error::InvalidPlan);
    }
    if value.is_ascii() {
        return Ok(doc.new_string(value)?);
    }
    let mut hex = String::from("<FEFF");
    for unit in value.encode_utf16() {
        write!(hex, "{unit:04X}").unwrap();
    }
    hex.push('>');
    Ok(doc.new_object_from_str(&hex)?)
}

fn decode(obj: PdfObject) -> Result<String> {
    if !obj.is_string()? {
        return Err(Error::Unsupported);
    }
    let bytes = obj.as_bytes()?;
    if bytes.len() > 8194 {
        return Err(Error::Limit);
    }
    if let Some(data) = bytes.strip_prefix(&[254, 255]) {
        if data.len() % 2 != 0 {
            return Err(Error::Unsupported);
        }
        let units: Vec<_> = data
            .as_chunks::<2>()
            .0
            .iter()
            .map(|p| u16::from_be_bytes([p[0], p[1]]))
            .collect();
        return String::from_utf16(&units).map_err(|_| Error::Unsupported);
    }
    if !bytes.is_ascii() {
        return Err(Error::Unsupported);
    }
    String::from_utf8(bytes).map_err(|_| Error::Unsupported)
}

fn describe(a: &PdfObject) -> Result<Note> {
    if get(a, "Subtype")?.as_name()? != b"Text"
        || a.as_indirect()? <= 0
        || a.get_dict("F")?.is_some_and(|f| {
            f.as_int()
                .map_or(true, |v| v & (1 | 2 | 32 | 64 | 128 | 512) != 0)
        })
    {
        return Err(Error::Unsupported);
    }
    for key in ["RC", "A", "AA", "IRT", "State", "StateModel"] {
        if has(a, key)? {
            return Err(Error::Unsupported);
        }
    }
    Ok(Note {
        id: a.as_indirect()?,
        rect: rect(&get(a, "Rect")?)?,
        content: decode(get(a, "Contents")?)?,
        author: a
            .get_dict("T")?
            .map(decode)
            .transpose()?
            .unwrap_or_default(),
    })
}

pub(super) fn list(page: &PdfObject) -> Result<Vec<Note>> {
    let Some(list) = page.get_dict("Annots")? else {
        return Ok(vec![]);
    };
    Ok(list
        .array_iter()?
        .filter_map(|a| describe(&a.ok()?).ok())
        .take(64)
        .collect())
}

pub(super) fn update(doc: &PdfDocument, page: &PdfObject, id: i32, value: &str) -> Result<()> {
    if value.trim().is_empty() {
        return Err(Error::InvalidPlan);
    }
    for a in get(page, "Annots")?.array_iter()? {
        let mut a = a?;
        if a.as_indirect()? == id {
            describe(&a)?;
            a.dict_put("Contents", string(doc, value)?)?;
            return Ok(());
        }
    }
    Err(Error::Unsupported)
}
