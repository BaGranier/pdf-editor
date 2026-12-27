//! Navigation is page-identity based. Pin every explicit destination, even
//! when the link owner might itself be removed. Never follow external actions.
use super::{relations::get, *};

pub(super) type Targets = std::collections::BTreeMap<Vec<u8>, i32>;

// Only a single, sorted name-tree leaf with no other namespaces. Every
// destination stays pinned, even when no surviving annotation uses its name.
pub(super) fn named_targets(catalog: &PdfObject, pages: &[Page]) -> Result<Targets> {
    let mut targets = Targets::new();
    let Some(names) = catalog.get_dict("Names")? else {
        return Ok(targets);
    };
    for pair in names.dict_iter()? {
        if pair?.0.as_name()? != b"Dests" {
            return Err(Error::Unsupported);
        }
    }
    let tree = get(&names, "Dests")?;
    if has(&tree, "Kids")? {
        return Err(Error::Unsupported);
    }
    let pairs = get(&tree, "Names")?;
    if !pairs.is_array()? || pairs.len()? % 2 != 0 || pairs.len()? > MAX_OBJECTS {
        return Err(Error::Unsupported);
    }
    let ids: BTreeSet<_> = pages.iter().map(|page| page.id).collect();
    let mut budget = MAX_BYTES;
    for i in (0..pairs.len()? as i32).step_by(2) {
        let key = pairs.get_array(i)?.ok_or(Error::Unsupported)?;
        if !key.is_string()? {
            return Err(Error::Unsupported);
        }
        let name = key.as_bytes()?;
        budget = budget.checked_sub(name.len()).ok_or(Error::Limit)?;
        if name.is_empty()
            || targets
                .last_key_value()
                .is_some_and(|(prev, _)| prev >= &name)
        {
            return Err(Error::Unsupported);
        }
        let value = pairs.get_array(i + 1)?.ok_or(Error::Unsupported)?;
        let dest = if value.is_dict()? {
            get(&value, "D")?
        } else {
            value
        };
        let id = relations::explicit(&dest)?;
        if !ids.contains(&id) {
            return Err(Error::Unsupported);
        }
        targets.insert(name, id);
    }
    Ok(targets)
}

fn pin(dest: &PdfObject, ids: &BTreeSet<i32>, required: &mut BTreeSet<i32>) -> Result<()> {
    if !dest.is_array()? {
        return Err(Error::Unsupported);
    }
    let id = dest
        .get_array(0)?
        .ok_or(Error::Unsupported)?
        .as_indirect()?;
    if !ids.contains(&id) {
        return Err(Error::Unsupported);
    }
    required.insert(id);
    Ok(())
}

pub(super) fn opening(
    catalog: &PdfObject,
    ids: &BTreeSet<i32>,
    required: &mut BTreeSet<i32>,
) -> Result<()> {
    if let Some(action) = catalog.get_dict("OpenAction")? {
        if action.is_array()? {
            return pin(&action, ids, required);
        }
        if has(&action, "Next")? || get(&action, "S")?.as_name()? != b"GoTo" {
            return Err(Error::Unsupported);
        }
        pin(&get(&action, "D")?, ids, required)?;
    }
    Ok(())
}

pub(super) fn inspect(
    catalog: &PdfObject,
    pages: &[Page],
    names: &Targets,
    required: &mut BTreeSet<i32>,
) -> Result<()> {
    let ids = pages.iter().map(|p| p.id).collect();
    opening(catalog, &ids, required)?;
    required.extend(names.values().copied());
    let mut budget = MAX_OBJECTS;
    if let Some(tree) = catalog.get_dict("Outlines")? {
        let mut stack = Vec::new();
        if let Some(first) = tree.get_dict("First")? {
            stack.push(first);
        }
        let mut seen = BTreeSet::new();
        while let Some(node) = stack.pop() {
            budget = budget.checked_sub(1).ok_or(Error::Limit)?;
            if !seen.insert(node.as_indirect()?) || !node.is_dict()? {
                return Err(Error::Unsupported);
            }
            if has(&node, "Dest")? || has(&node, "A")? {
                if let Some(id) = relations::destination(&node, names)? {
                    if !ids.contains(&id) {
                        return Err(Error::Unsupported);
                    }
                    required.insert(id);
                }
            }
            for key in ["First", "Next"] {
                if let Some(child) = node.get_dict(key)? {
                    stack.push(child);
                }
            }
        }
    }
    Ok(())
}

// Flat number trees only. Expand ranges into individual entries so labels
// travel with the original pages, including prefix-only and Roman labels.
fn ranges(catalog: &PdfObject, count: usize) -> Result<Vec<(usize, PdfObject)>> {
    let Some(tree) = catalog.get_dict("PageLabels")? else {
        return Ok(vec![]);
    };
    if has(&tree, "Kids")? || has(&tree, "Limits")? {
        return Err(Error::Unsupported);
    }
    let nums = get(&tree, "Nums")?;
    if !nums.is_array()? || nums.len()? == 0 || nums.len()? % 2 != 0 || nums.len()? > count * 2 {
        return Err(Error::Unsupported);
    }
    let mut entries = vec![];
    for i in (0..nums.len()? as i32).step_by(2) {
        let index = nums.get_array(i)?.ok_or(Error::Unsupported)?;
        let n = index.as_int()? as usize;
        let label = nums.get_array(i + 1)?.ok_or(Error::Unsupported)?;
        if !index.is_int()?
            || n >= count
            || !label.is_dict()?
            || entries.last().map_or(n != 0, |(prev, _)| n <= *prev)
            || label.get_dict("St")?.is_some_and(|s| {
                !s.is_int().unwrap_or(false)
                    || !(1..=i32::MAX - count as i32).contains(&s.as_int().unwrap_or(0))
            })
        {
            return Err(Error::Unsupported);
        }
        entries.push((n, label));
    }
    Ok(entries)
}

pub(super) fn labels_supported(catalog: &PdfObject, count: usize) -> bool {
    ranges(catalog, count).is_ok()
}

pub(super) fn remap(doc: &PdfDocument, count: usize, plan: &[(usize, usize, bool)]) -> Result<()> {
    let catalog = doc.catalog()?;
    let entries = ranges(&catalog, count)?;
    if entries.is_empty() {
        return Ok(());
    }
    let mut nums = doc.new_array_with_capacity(2 * plan.len() as i32)?;
    for (i, &(source, _, _)) in plan.iter().enumerate() {
        let (start, template) = &entries[entries.partition_point(|(n, _)| *n <= source) - 1];
        let mut label = template.copy_dict()?;
        if has(template, "S")? {
            let first = template
                .get_dict("St")?
                .map(|s| s.as_int())
                .transpose()?
                .unwrap_or(1);
            label.dict_put("St", doc.new_int(first + (source - start) as i32)?)?;
        }
        nums.array_push(doc.new_int(i as i32)?)?;
        nums.array_push(label)?;
    }
    get(&catalog, "PageLabels")?.dict_put("Nums", nums)?;
    Ok(())
}
