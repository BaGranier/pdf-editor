//! Operations on the original indirect pages. Never graft a page, remove a
//! target, copy a widget, or evaluate an action on this path.
use super::*;
use mupdf::pdf::XrefReferenceStatus::{Free, Missing, Occupied};

#[derive(PartialEq)]
pub(super) enum AnnotationIdentity {
    Indirect(i32),
    DirectLink(DirectLink),
}

#[derive(PartialEq)]
pub(super) struct DirectLink {
    typed: bool,
    rect: [f32; 4],
    border: Option<[f32; 3]>,
    typed_action: bool,
    uri: Vec<u8>,
}

impl DirectLink {
    pub(super) fn read(annotation: &PdfObject) -> Result<Self> {
        let fields = |object: &PdfObject, allowed: &[&[u8]]| -> Result<()> {
            for entry in object.dict_iter()? {
                let (key, value) = entry?;
                if !allowed.contains(&key.as_name()?.as_slice())
                    || value.is_indirect()?
                    || value.is_null()?
                {
                    return Err(Error::Unsupported);
                }
            }
            Ok(())
        };
        fields(annotation, &[b"Type", b"Subtype", b"Rect", b"Border", b"A"])?;
        let typed = optional_type(annotation, b"Annot")?;
        if relations::get(annotation, "Subtype")?.as_name()? != b"Link" {
            return Err(Error::Unsupported);
        }
        let rect = direct_numbers(&relations::get(annotation, "Rect")?)?;
        let border = annotation
            .get_dict("Border")?
            .map(|value| direct_numbers(&value))
            .transpose()?;
        let action = relations::get(annotation, "A")?;
        fields(&action, &[b"Type", b"S", b"URI"])?;
        let typed_action = optional_type(&action, b"Action")?;
        let target = relations::get(&action, "URI")?;
        if relations::get(&action, "S")?.as_name()? != b"URI" || !target.is_string()? {
            return Err(Error::Unsupported);
        }
        let uri = target.as_bytes()?;
        // These are copied as data. The Core neither resolves nor opens them.
        if ![b"https://".as_slice(), b"http://", b"mailto:"]
            .iter()
            .any(|prefix| {
                uri.len() > prefix.len() && uri[..prefix.len()].eq_ignore_ascii_case(prefix)
            })
        {
            return Err(Error::Unsupported);
        }
        Ok(Self {
            typed,
            rect,
            border,
            typed_action,
            uri,
        })
    }
}

fn optional_type(object: &PdfObject, expected: &[u8]) -> Result<bool> {
    if let Some(kind) = object.get_dict("Type")? {
        if kind.as_name()? != expected {
            return Err(Error::Unsupported);
        }
        return Ok(true);
    }
    Ok(false)
}

fn direct_numbers<const N: usize>(object: &PdfObject) -> Result<[f32; N]> {
    if !object.is_array()? || object.len()? != N {
        return Err(Error::Unsupported);
    }
    let mut values = [0.0; N];
    for (out, item) in values.iter_mut().zip(object.array_iter()?) {
        let item = item?;
        if item.is_indirect()? || !item.is_number()? {
            return Err(Error::Unsupported);
        }
        *out = item.as_float()?;
        if !out.is_finite() {
            return Err(Error::Unsupported);
        }
    }
    Ok(values)
}

pub(super) fn inspect(
    catalog: &PdfObject,
    pages: &[Page],
    references: navigation::NavigationReferences,
) -> Result<bool> {
    let page_ids: BTreeSet<_> = pages.iter().map(|p| p.id).collect();
    if let Some(form) = catalog.get_dict("AcroForm")? {
        if let Some(fields) = form.get_dict("Fields")? {
            if fields.len()? > MAX_OBJECTS {
                return Err(Error::Limit);
            }
            for field in fields.array_iter()? {
                let field = field?;
                if !field.is_dict()? || (!has(&field, "FT")? && !has(&field, "Kids")?) {
                    return Err(Error::Unsupported);
                }
            }
        }
        if has(&form, "XFA")? {
            return Err(Error::Unsupported);
        }
    }
    // Page labels use numeric indices. Actions can also contain numeric or
    // computed destinations. Preserve the order in these cases.
    let mut reorder = navigation::labels_supported(catalog, pages.len())
        && !has(catalog, "AA")?
        && navigation::opening(catalog, &page_ids, &navigation::Targets::new()).is_ok()
        && !has(catalog, "Threads")?;
    if references.outlines == Occupied && !relations::get(catalog, "Outlines")?.is_dict()? {
        return Err(Error::Unsupported);
    }
    if let Some(names) = catalog.get_dict("Names")? {
        if let Some(script) = names.get_dict("JavaScript")? {
            if !matches!(references.javascript, Free | Missing) {
                if !script.is_dict()? {
                    return Err(Error::Unsupported);
                }
                reorder = false;
            }
        }
    }
    let mut budget = MAX_OBJECTS;
    let mut seen = BTreeSet::new();
    for page in pages {
        reorder &= !has(&page.object, "AA")?;
        let Some(list) = page.object.get_dict("Annots")? else {
            continue;
        };
        if !list.is_array()? {
            return Err(Error::Unsupported);
        }
        budget = budget.checked_sub(list.len()?).ok_or(Error::Limit)?;
        for entry in list.array_iter()? {
            let a = entry?;
            if !a.is_indirect()? {
                // This link belongs to the original page and has no separate
                // object identity or page-dependent targets to rewrite.
                DirectLink::read(&a)?;
                continue;
            }
            if !a.is_dict()?
                || !seen.insert(a.as_indirect()?)
                || a.as_indirect()? <= 0
                || a.get_dict("P")?
                    .is_some_and(|p| p.as_indirect().ok() != Some(page.id))
            {
                return Err(Error::Unsupported);
            }
            if a.get_dict("FT")?
                .is_some_and(|ft| ft.as_name().is_ok_and(|v| v == b"Sig"))
            {
                return Err(Error::Protected);
            }
            if let Some(parent) = a.get_dict("Parent")? {
                if relations::get(&a, "Subtype")?.as_name()? == b"Widget" {
                    let kids = relations::get(&parent, "Kids")?;
                    budget = budget.checked_sub(kids.len()?).ok_or(Error::Limit)?;
                    if !kids
                        .array_iter()?
                        .any(|kid| kid.is_ok_and(|k| k.as_indirect().ok() == a.as_indirect().ok()))
                    {
                        return Err(Error::Unsupported);
                    }
                }
            }
            if let Some(popup) = a.get_dict("Popup")? {
                if relations::get(&popup, "Parent")?.as_indirect()? != a.as_indirect()? {
                    return Err(Error::Unsupported);
                }
            }
            if let Some(dest) = a.get_dict("Dest")? {
                if dest.is_array()?
                    && !page_ids.contains(
                        &dest
                            .get_array(0)?
                            .ok_or(Error::Unsupported)?
                            .as_indirect()?,
                    )
                {
                    return Err(Error::Unsupported);
                }
            }
            if let Some(aa) = a.get_dict("AA")? {
                if !aa.is_dict()? {
                    return Err(Error::Unsupported);
                }
                reorder = false;
            }
            if let Some(action) = a.get_dict("A")? {
                if let Some(dest) = action.get_dict("D")? {
                    if dest.is_array()? {
                        let target = dest.get_array(0)?.ok_or(Error::Unsupported)?;
                        reorder &= page_ids.contains(&target.as_indirect()?);
                    }
                }
                reorder &= !has(&action, "Next")?
                    && action.get_dict("S")?.is_some_and(|s| {
                        s.as_name()
                            .is_ok_and(|k| matches!(k.as_slice(), b"URI" | b"GoTo"))
                    });
            }
        }
    }
    Ok(reorder)
}

pub(super) fn annotation_identities(page: &PdfObject) -> Result<Vec<AnnotationIdentity>> {
    let Some(list) = page.get_dict("Annots")? else {
        return Ok(vec![]);
    };
    if list.len()? > MAX_OBJECTS {
        return Err(Error::Limit);
    }
    list.array_iter()?
        .map(|entry| {
            let entry = entry?;
            if entry.is_indirect()? {
                Ok(AnnotationIdentity::Indirect(entry.as_indirect()?))
            } else {
                Ok(AnnotationIdentity::DirectLink(DirectLink::read(&entry)?))
            }
        })
        .collect()
}
