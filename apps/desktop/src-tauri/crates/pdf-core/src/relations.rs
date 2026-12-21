//! Only admit relations that stay valid by retaining the original indirect
//! objects. Never graft an annotation or repair a missing parent by guessing.
use super::*;
use std::collections::BTreeMap;

#[derive(Default)]
pub(super) struct Relations {
    pub required: BTreeSet<i32>,
    pub annotated: bool,
}

pub(super) fn get(obj: &PdfObject, key: &str) -> Result<PdfObject> {
    obj.get_dict(key)?.ok_or(Error::Unsupported)
}

fn reference(obj: &PdfObject) -> Result<i32> {
    let n = obj.as_indirect()?;
    if n <= 0 {
        return Err(Error::Unsupported);
    }
    Ok(n)
}

fn passive(obj: &PdfObject) -> Result<()> {
    for key in [
        "AA",
        "JS",
        "Next",
        "RichMediaContent",
        "IRT",
        "RichMediaSettings",
        "FS",
        "OC",
        "StructParent",
        "XFA",
        "ByteRange",
        "Lock",
        "SV",
    ] {
        if has(obj, key)? {
            return Err(Error::Unsupported);
        }
    }
    Ok(())
}

fn destination(link: &PdfObject) -> Result<Option<i32>> {
    let dest = if let Some(action) = link.get_dict("A")? {
        passive(&action)?;
        if has(link, "Dest")? {
            return Err(Error::Unsupported);
        }
        match get(&action, "S")?.as_name()?.as_slice() {
            b"URI" => {
                let uri = get(&action, "URI")?.as_bytes()?;
                if uri.starts_with(b"https://") || uri.starts_with(b"http://") {
                    return Ok(None);
                }
                return Err(Error::Unsupported);
            }
            b"GoTo" => get(&action, "D")?,
            _ => return Err(Error::Unsupported),
        }
    } else {
        get(link, "Dest")?
    };
    if !dest.is_array()? {
        return Err(Error::Unsupported);
    }
    let kind = dest.get_array(1)?.ok_or(Error::Unsupported)?.as_name()?;
    let len = match kind.as_slice() {
        b"Fit" | b"FitB" => 2,
        b"XYZ" => 5,
        b"FitH" | b"FitV" | b"FitBH" | b"FitBV" => 3,
        b"FitR" => 6,
        _ => return Err(Error::Unsupported),
    };
    if dest.len()? != len {
        return Err(Error::Unsupported);
    }
    // XYZ permits explicit nulls, reported as None by the safe wrapper.
    for i in 2..len {
        let Some(v) = dest.get_array(i as i32)? else {
            if kind == b"FitR" {
                return Err(Error::Unsupported);
            }
            continue;
        };
        if !v.is_null()? && !v.is_number()? {
            return Err(Error::Unsupported);
        }
    }
    Ok(Some(reference(
        &dest.get_array(0)?.ok_or(Error::Unsupported)?,
    )?))
}

pub(super) fn inspect(catalog: &PdfObject, pages: &[Page]) -> Result<Relations> {
    let mut relations = Relations::default();
    let mut widgets = BTreeMap::new();
    let mut seen = BTreeSet::new();
    for page in pages {
        let Some(annots) = page.object.get_dict("Annots")? else {
            continue;
        };
        if annots.is_null()? {
            continue;
        }
        if annots.len()? > MAX_OBJECTS - seen.len() {
            return Err(Error::Limit);
        }
        let mut local = BTreeSet::new();
        for obj in annots.array_iter()? {
            let id = reference(&obj?)?;
            if !seen.insert(id) {
                return Err(Error::Unsupported);
            }
            local.insert(id);
        }
        for item in annots.array_iter()? {
            let a = item?;
            passive(&a)?;
            relations.annotated = true;
            let subtype = get(&a, "Subtype")?.as_name()?;
            if a.get_dict("P")?
                .as_ref()
                .map(reference)
                .transpose()?
                .is_some_and(|p| p != page.id)
                || (subtype != b"Link" && (has(&a, "A")? || has(&a, "Dest")?))
                || (subtype != b"Widget" && has(&a, "FT")?)
            {
                return Err(Error::Unsupported);
            }
            match subtype.as_slice() {
                b"Link" => {
                    if let Some(target) = destination(&a)? {
                        if !pages.iter().any(|p| p.id == target) {
                            return Err(Error::Unsupported);
                        }
                        relations.required.insert(target);
                    }
                }
                b"Widget" => {
                    let parent = a.get_dict("Parent")?.as_ref().map(reference).transpose()?;
                    widgets.insert(reference(&a)?, (parent, page.id));
                    relations.required.insert(page.id);
                }
                b"Text" | b"Popup" | b"FreeText" | b"Square" | b"Circle" | b"Highlight"
                | b"Underline" | b"StrikeOut" | b"Ink" | b"Stamp" | b"Line" => {
                    let (key, back) = if subtype == b"Popup" {
                        ("Parent", "Popup")
                    } else {
                        ("Popup", "Parent")
                    };
                    if let Some(other) = a.get_dict(key)? {
                        if !local.contains(&reference(&other)?)
                            || reference(&get(&other, back)?)? != reference(&a)?
                        {
                            return Err(Error::Unsupported);
                        }
                    } else if subtype == b"Popup" {
                        return Err(Error::Unsupported);
                    }
                }
                _ => return Err(Error::Unsupported),
            }
        }
    }
    if let Some(form) = catalog.get_dict("AcroForm")? {
        for entry in form.dict_iter()? {
            if !matches!(
                entry?.0.as_name()?.as_slice(),
                b"Fields" | b"DA" | b"DR" | b"NeedAppearances" | b"Q" | b"SigFlags"
            ) {
                return Err(Error::Unsupported);
            }
        }
        if let Some(flag) = form.get_dict("NeedAppearances")? {
            if !flag.is_bool()? || flag.as_bool()? {
                return Err(Error::Unsupported);
            }
        }
        let mut names = BTreeSet::new();
        for field in get(&form, "Fields")?.array_iter()? {
            let field = field?;
            passive(&field)?;
            let id = reference(&field)?;
            let kind = get(&field, "FT")?.as_name()?;
            if !matches!(kind.as_slice(), b"Tx" | b"Btn" | b"Ch")
                || has(&field, "A")?
                || has(&field, "Parent")?
                || !names.insert(get(&field, "T")?.as_bytes()?)
            {
                return Err(Error::Unsupported);
            }
            if let Some(kids) = field.get_dict("Kids")? {
                if kids.len()? == 0
                    || kids.len()? > widgets.len()
                    || (kids.len()? > 1 && kind != b"Btn")
                {
                    return Err(Error::Unsupported);
                }
                let mut owner = None;
                for child in kids.array_iter()? {
                    let child = child?;
                    let (parent, page) = widgets
                        .remove(&reference(&child)?)
                        .ok_or(Error::Unsupported)?;
                    if parent != Some(id)
                        || owner.replace(page).is_some_and(|p| p != page)
                        || has(&child, "FT")?
                        || has(&child, "T")?
                        || has(&child, "Kids")?
                    {
                        return Err(Error::Unsupported);
                    }
                }
            } else if widgets.remove(&id).ok_or(Error::Unsupported)?.0.is_some() {
                return Err(Error::Unsupported);
            }
        }
    }
    if !widgets.is_empty() {
        return Err(Error::Unsupported);
    }
    Ok(relations)
}
