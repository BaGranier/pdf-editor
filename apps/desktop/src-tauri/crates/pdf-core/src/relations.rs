//! Qualification and copying of passive annotations and widget ownership.
use super::*;
use std::collections::BTreeMap;

#[derive(Default)]
pub(super) struct Relations {
    pub widget_pages: BTreeSet<i32>,
    pub qualified_fields: bool,
    pub has_direct_links: bool,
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
    for entry in obj.dict_iter()? {
        let (key, _) = entry?;
        if !matches!(
            key.as_name()?.as_slice(),
            b"Type"
                | b"Subtype"
                | b"Rect"
                | b"P"
                | b"F"
                | b"AP"
                | b"AS"
                | b"BS"
                | b"NM"
                | b"M"
                | b"Contents"
                | b"T"
                | b"Subj"
                | b"CreationDate"
                | b"Open"
                | b"Popup"
                | b"Parent"
                | b"CA"
                | b"C"
                | b"IC"
                | b"Border"
                | b"QuadPoints"
                | b"LE"
                | b"L"
                | b"InkList"
                | b"Name"
                | b"Dest"
                | b"A"
                | b"H"
                | b"FT"
                | b"Ff"
                | b"Kids"
                | b"V"
                | b"DV"
                | b"DA"
                | b"Opt"
                | b"I"
                | b"Q"
                | b"TU"
                | b"TM"
                | b"MaxLen"
                | b"TI"
                | b"MK"
        ) {
            return Err(Error::Unsupported);
        }
    }
    Ok(())
}

pub(super) fn destination(link: &PdfObject, names: &navigation::Targets) -> Result<Option<i32>> {
    if let Some(action) = link.get_dict("A")? {
        if has(link, "Dest")? {
            return Err(Error::Unsupported);
        }
        return action_destination(&action, names, true);
    }
    link.get_dict("Dest")?
        .map(|dest| resolve_destination(&dest, names))
        .transpose()
}

pub(super) fn action_destination(
    action: &PdfObject,
    names: &navigation::Targets,
    allow_uri: bool,
) -> Result<Option<i32>> {
    for entry in action.dict_iter()? {
        if !matches!(
            entry?.0.as_name()?.as_slice(),
            b"Type" | b"S" | b"URI" | b"D"
        ) {
            return Err(Error::Unsupported);
        }
    }
    match get(action, "S")?.as_name()?.as_slice() {
        b"URI" if allow_uri && !has(action, "D")? => {
            let value = get(action, "URI")?;
            if !value.is_string()? {
                return Err(Error::Unsupported);
            }
            let uri = value.as_bytes()?;
            if uri.starts_with(b"https://") || uri.starts_with(b"http://") {
                return Ok(None);
            }
            Err(Error::Unsupported)
        }
        b"GoTo" if !has(action, "URI")? => resolve_destination(&get(action, "D")?, names).map(Some),
        _ => Err(Error::Unsupported),
    }
}

fn resolve_destination(dest: &PdfObject, names: &navigation::Targets) -> Result<i32> {
    if dest.is_string()? {
        return names
            .get(&dest.as_bytes()?)
            .copied()
            .ok_or(Error::Unsupported);
    }
    explicit(dest)
}

pub(super) fn explicit(dest: &PdfObject) -> Result<i32> {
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
    reference(&dest.get_array(0)?.ok_or(Error::Unsupported)?)
}

pub(super) fn inspect(
    catalog: &PdfObject,
    pages: &[Page],
    names: &navigation::Targets,
) -> Result<Relations> {
    let page_ids: BTreeSet<_> = pages.iter().map(|p| p.id).collect();
    let mut relations = Relations::default();
    let mut widgets = BTreeMap::new();
    let mut seen = BTreeSet::new();
    let mut budget = MAX_OBJECTS;
    for page in pages {
        let Some(annots) = page.object.get_dict("Annots")? else {
            continue;
        };
        if annots.is_null()? {
            continue;
        }
        budget = budget.checked_sub(annots.len()?).ok_or(Error::Limit)?;
        let mut local = BTreeSet::new();
        for obj in annots.array_iter()? {
            let obj = obj?;
            if !obj.is_indirect()? {
                preserve::DirectLink::read(&obj)?;
                relations.has_direct_links = true;
                continue;
            }
            let id = reference(&obj)?;
            if !seen.insert(id) {
                return Err(Error::Unsupported);
            }
            local.insert(id);
        }
        for item in annots.array_iter()? {
            let a = item?;
            if !a.is_indirect()? {
                continue;
            }
            passive(&a)?;
            let subtype = get(&a, "Subtype")?.as_name()?;
            if (subtype != b"Widget" && subtype != b"Popup" && has(&a, "Parent")?)
                || has(&a, "Kids")?
                || !get(&a, "Rect")?.is_array()?
                || get(&a, "Rect")?.len()? != 4
            {
                return Err(Error::Unsupported);
            }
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
                    if has(&a, "Popup")? {
                        return Err(Error::Unsupported);
                    }
                    if let Some(target) = destination(&a, names)? {
                        if !page_ids.contains(&target) {
                            return Err(Error::Unsupported);
                        }
                    }
                }
                b"Widget" => {
                    if has(&a, "Popup")? {
                        return Err(Error::Unsupported);
                    }
                    let parent = a.get_dict("Parent")?.as_ref().map(reference).transpose()?;
                    widgets.insert(reference(&a)?, (parent, page.id));
                    relations.widget_pages.insert(page.id);
                }
                b"Text" | b"Popup" | b"FreeText" | b"Square" | b"Circle" | b"Highlight"
                | b"Underline" | b"StrikeOut" | b"Ink" | b"Stamp" | b"Line" => {
                    let (key, back) = if subtype == b"Popup" {
                        ("Parent", "Popup")
                    } else {
                        ("Popup", "Parent")
                    };
                    if let Some(other) = a.get_dict(key)? {
                        if (get(&other, "Subtype")?.as_name()? == b"Popup") != (subtype != b"Popup")
                            || !local.contains(&reference(&other)?)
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
            let name = get(&field, "T")?;
            if !name.is_string()?
                || !matches!(kind.as_slice(), b"Tx" | b"Btn" | b"Ch")
                || has(&field, "A")?
                || has(&field, "Parent")?
                || !names.insert(name.as_bytes()?)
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

/// Copy direct links by value. Give other annotations fresh indirect objects
/// before patching the supported annotation-to-annotation edges.
pub(super) fn copy_annotations(
    doc: &mut PdfDocument,
    page: &mut PdfObject,
) -> Result<BTreeMap<i32, PdfObject>> {
    let Some(list) = page.get_dict("Annots")? else {
        return Ok(BTreeMap::new());
    };
    let mut copies = BTreeMap::new();
    let mut annots = doc.new_array_with_capacity(list.len()? as i32)?;
    for item in list.array_iter()? {
        let item = item?;
        let mut detached = item.copy_dict()?;
        if !item.is_indirect()? {
            detached.dict_put("A", get(&item, "A")?.copy_dict()?)?;
            for key in ["Rect", "Border"] {
                if let Some(numbers) = item.get_dict(key)? {
                    detached.dict_put(key, numbers.copy_array()?)?;
                }
            }
            annots.array_push(detached)?;
            continue;
        }
        detached.dict_put("P", page.try_clone()?)?;
        let copy = doc.add_object(&detached)?;
        annots.array_push(copy.try_clone()?)?;
        copies.insert(reference(&item)?, copy);
    }
    for item in list.array_iter()? {
        let item = item?;
        if !item.is_indirect()? {
            continue;
        }
        let mut copied = copies
            .get(&reference(&item)?)
            .ok_or(Error::Integrity)?
            .try_clone()?;
        for key in ["Parent", "Popup"] {
            if let Some(other) = item.get_dict(key)? {
                let other = copies.get(&reference(&other)?).ok_or(Error::Integrity)?;
                copied.dict_put(key, other.try_clone()?)?;
            }
        }
    }
    page.dict_put("Annots", annots)?;
    Ok(copies)
}

pub(super) fn remove_link_targets(
    page: &PdfObject,
    names: &navigation::Targets,
    remaining: &BTreeSet<i32>,
) -> Result<()> {
    let Some(list) = page.get_dict("Annots")? else {
        return Ok(());
    };
    for item in list.array_iter()? {
        let mut item = item?;
        // Direct links have already qualified as URI-only.
        if item.is_indirect()?
            && get(&item, "Subtype")?.as_name()? == b"Link"
            && destination(&item, names)?.is_some_and(|target| !remaining.contains(&target))
        {
            // Retain appearance and geometry while removing the navigation.
            item.dict_delete("Dest")?;
            item.dict_delete("A")?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn copying_a_direct_link_detaches_each_mutable_container() {
        let bytes = include_bytes!(
            "../../../../../../experiments/migration-native/PAGES-001/fixtures/compat-direct-link.pdf"
        );
        let mut document = PdfDocument::from_bytes(bytes).unwrap();
        let original = document.find_page(0).unwrap();
        let original_annotations = preserve::annotation_identities(&original).unwrap();
        let mut copied_page = document.add_object(&original.copy_dict().unwrap()).unwrap();
        assert!(copy_annotations(&mut document, &mut copied_page)
            .unwrap()
            .is_empty());
        let mut annots = get(&copied_page, "Annots").unwrap();
        let link = annots.get_array(0).unwrap().unwrap();
        get(&link, "A")
            .unwrap()
            .dict_put(
                "URI",
                document.new_string("https://example.invalid").unwrap(),
            )
            .unwrap();
        for key in ["Rect", "Border"] {
            get(&link, key)
                .unwrap()
                .array_put(0, document.new_int(1).unwrap())
                .unwrap();
        }
        annots.array_push(link).unwrap();
        let after = preserve::annotation_identities(&original).unwrap();
        assert!(after == original_annotations);
    }
}
