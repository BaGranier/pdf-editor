//! Operations on the original indirect pages. Never graft a page, remove a
//! target, copy a widget, or evaluate an action on this path.
use super::*;

pub(super) fn inspect(catalog: &PdfObject, pages: &[Page]) -> Result<bool> {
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
    if let Some(names) = catalog.get_dict("Names")? {
        reorder &= !has(&names, "JavaScript")?;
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

pub(super) fn annotation_ids(page: &PdfObject) -> Result<Vec<i32>> {
    let Some(list) = page.get_dict("Annots")? else {
        return Ok(vec![]);
    };
    if list.len()? > MAX_OBJECTS {
        return Err(Error::Limit);
    }
    list.array_iter()?
        .map(|entry| Ok(entry?.as_indirect()?))
        .collect()
}
