//! Passive navigation uses original indirect page identities.
use super::{relations::get, *};
use mupdf::pdf::XrefReferenceStatus::{self, Free, Missing};
use std::collections::BTreeMap;

pub(super) type Targets = BTreeMap<Vec<u8>, i32>;

#[derive(Clone, Copy, Default)]
pub(super) struct NavigationReferences {
    pub javascript: XrefReferenceStatus,
    pub outlines: XrefReferenceStatus,
}

impl NavigationReferences {
    pub fn inspect(doc: &PdfDocument, catalog: &PdfObject) -> Result<Self> {
        let outlines = Self::status(doc, catalog, "Outlines")?;
        let javascript = match catalog.get_dict("Names")? {
            Some(names) => Self::status(doc, &names, "JavaScript")?,
            None => Missing,
        };
        Ok(Self {
            javascript,
            outlines,
        })
    }

    fn status(doc: &PdfDocument, parent: &PdfObject, key: &str) -> Result<XrefReferenceStatus> {
        match parent.get_dict(key)? {
            Some(value) => Ok(doc.xref_reference_status(&value)?),
            None => Ok(Missing),
        }
    }

    pub fn has_free_entries(self) -> bool {
        self.javascript == Free || self.outlines == Free
    }

    pub fn remove_free(self, doc: &PdfDocument) -> Result<()> {
        if !self.has_free_entries() {
            return Ok(());
        }
        let mut catalog = doc.catalog()?;
        if self.javascript == Free {
            // Replace the catalog's dictionary so another reference to the
            // original /Names object retains its own contents.
            let mut names = get(&catalog, "Names")?.copy_dict()?;
            names.dict_delete("JavaScript")?;
            catalog.dict_put("Names", names)?;
        }
        if self.outlines == Free {
            catalog.dict_delete("Outlines")?;
        }
        Ok(())
    }

    pub fn verify_free_removed(self, doc: &PdfDocument) -> Result<()> {
        if !self.has_free_entries() {
            return Ok(());
        }
        let catalog = doc.catalog()?;
        if self.javascript == Free {
            if let Some(names) = catalog.get_dict("Names")? {
                Self::verify_absent(&names, b"JavaScript")?;
            }
        }
        if self.outlines == Free {
            Self::verify_absent(&catalog, b"Outlines")?;
        }
        Ok(())
    }

    fn verify_absent(parent: &PdfObject, key: &[u8]) -> Result<()> {
        if !parent.is_dict()? {
            return Err(Error::Integrity);
        }
        for index in 0..parent.dict_len()? as i32 {
            if parent
                .get_dict_key(index)?
                .ok_or(Error::Integrity)?
                .as_name()?
                == key
            {
                return Err(Error::Integrity);
            }
        }
        Ok(())
    }
}

enum NameEntries {
    Leaf(Vec<(PdfObject, PdfObject, i32)>),
    Branch(Vec<NameNode>),
}

struct NameNode {
    object: PdfObject,
    entries: NameEntries,
}

impl NameNode {
    fn bounds(&self) -> Result<Option<(PdfObject, PdfObject)>> {
        match &self.entries {
            NameEntries::Leaf(pairs) => Ok(match (pairs.first(), pairs.last()) {
                (Some((first, _, _)), Some((last, _, _))) => {
                    Some((first.try_clone()?, last.try_clone()?))
                }
                _ => None,
            }),
            NameEntries::Branch(children) => Ok(match (children.first(), children.last()) {
                (Some(first), Some(last)) => {
                    let (first, _) = first.bounds()?.ok_or(Error::Integrity)?;
                    let (_, last) = last.bounds()?.ok_or(Error::Integrity)?;
                    Some((first, last))
                }
                _ => None,
            }),
        }
    }

    fn retain(&mut self, doc: &PdfDocument, remaining: &BTreeSet<i32>) -> Result<bool> {
        let any = match &mut self.entries {
            NameEntries::Leaf(pairs) => {
                pairs.retain(|(_, _, target)| remaining.contains(target));
                if !pairs.is_empty() {
                    let mut list = doc.new_array_with_capacity((pairs.len() * 2) as i32)?;
                    for (key, value, _) in pairs {
                        list.array_push(key.try_clone()?)?;
                        list.array_push(value.try_clone()?)?;
                    }
                    self.object.dict_put("Names", list)?;
                    true
                } else {
                    false
                }
            }
            NameEntries::Branch(children) => {
                let mut retained = Vec::new();
                for mut child in std::mem::take(children) {
                    if child.retain(doc, remaining)? {
                        retained.push(child);
                    }
                }
                if !retained.is_empty() {
                    let mut kids = doc.new_array_with_capacity(retained.len() as i32)?;
                    for child in &retained {
                        kids.array_push(child.object.try_clone()?)?;
                    }
                    self.object.dict_put("Kids", kids)?;
                }
                *children = retained;
                !children.is_empty()
            }
        };
        if any && has(&self.object, "Limits")? {
            let (first, last) = self.bounds()?.ok_or(Error::Integrity)?;
            let mut limits = doc.new_array_with_capacity(2)?;
            limits.array_push(first)?;
            limits.array_push(last)?;
            self.object.dict_put("Limits", limits)?;
        }
        Ok(any)
    }
}

struct NameInspection<'a> {
    ids: &'a BTreeSet<i32>,
    seen: BTreeSet<i32>,
    targets: Targets,
    entries: usize,
    bytes: usize,
}

impl NameInspection<'_> {
    fn node(&mut self, object: PdfObject, depth: usize) -> Result<NameNode> {
        if depth >= MAX_TREE_DEPTH || !object.is_dict()? {
            return Err(Error::Unsupported);
        }
        let id = object.as_indirect()?;
        if (depth > 0 && id <= 0) || (id > 0 && !self.seen.insert(id)) {
            return Err(Error::Unsupported);
        }
        self.entries = self.entries.checked_sub(1).ok_or(Error::Limit)?;
        for entry in object.dict_iter()? {
            if !matches!(
                entry?.0.as_name()?.as_slice(),
                b"Names" | b"Kids" | b"Limits"
            ) {
                return Err(Error::Unsupported);
            }
        }
        let entries = match (object.get_dict("Names")?, object.get_dict("Kids")?) {
            (Some(pairs), None) => NameEntries::Leaf(self.leaf(&pairs)?),
            (None, Some(kids)) if kids.is_array()? && kids.len()? > 0 => {
                if kids.len()? > self.entries {
                    return Err(Error::Limit);
                }
                let children = kids
                    .array_iter()?
                    .map(|child| self.node(child?, depth + 1))
                    .collect::<Result<Vec<_>>>()?;
                NameEntries::Branch(children)
            }
            _ => return Err(Error::Unsupported),
        };
        let node = NameNode { object, entries };
        if let Some(limits) = node.object.get_dict("Limits")? {
            let (first, last) = node.bounds()?.ok_or(Error::Unsupported)?;
            if !limits.is_array()? || limits.len()? != 2 {
                return Err(Error::Unsupported);
            }
            for (index, bound) in [first, last].into_iter().enumerate() {
                let found = limits.get_array(index as i32)?.ok_or(Error::Unsupported)?;
                if !found.is_string()? || found.as_bytes()? != bound.as_bytes()? {
                    return Err(Error::Unsupported);
                }
            }
        } else if depth > 0 {
            return Err(Error::Unsupported);
        }
        Ok(node)
    }

    fn leaf(&mut self, pairs: &PdfObject) -> Result<Vec<(PdfObject, PdfObject, i32)>> {
        let len = pairs.len()?;
        if !pairs.is_array()? || len % 2 != 0 {
            return Err(Error::Unsupported);
        }
        self.entries = self.entries.checked_sub(len).ok_or(Error::Limit)?;
        let mut entries = Vec::new();
        for index in (0..len as i32).step_by(2) {
            let key = pairs.get_array(index)?.ok_or(Error::Unsupported)?;
            if !key.is_string()? {
                return Err(Error::Unsupported);
            }
            let name = key.as_bytes()?;
            self.bytes = self.bytes.checked_sub(name.len()).ok_or(Error::Limit)?;
            if name.is_empty()
                || self
                    .targets
                    .last_key_value()
                    .is_some_and(|(previous, _)| previous >= &name)
            {
                return Err(Error::Unsupported);
            }
            let value = pairs.get_array(index + 1)?.ok_or(Error::Unsupported)?;
            let dest = if value.is_dict()? {
                get(&value, "D")?
            } else {
                value.try_clone()?
            };
            let target = relations::explicit(&dest)?;
            if !self.ids.contains(&target) {
                return Err(Error::Unsupported);
            }
            self.targets.insert(name, target);
            entries.push((key, value, target));
        }
        Ok(entries)
    }
}

pub(super) fn named_targets(
    catalog: &PdfObject,
    ids: &BTreeSet<i32>,
    references: NavigationReferences,
) -> Result<Targets> {
    Ok(read_names(catalog, ids, references)?.0)
}

fn read_names(
    catalog: &PdfObject,
    ids: &BTreeSet<i32>,
    references: NavigationReferences,
) -> Result<(Targets, Option<NameNode>)> {
    let Some(names) = catalog.get_dict("Names")? else {
        return Ok((Targets::new(), None));
    };
    if !names.is_dict()? {
        return Err(Error::Unsupported);
    }
    let mut tree = None;
    for pair in names.dict_iter()? {
        let (key, value) = pair?;
        match key.as_name()?.as_slice() {
            b"Dests" => tree = Some(value),
            b"JavaScript" if references.javascript == Free => {}
            _ => return Err(Error::Unsupported),
        }
    }
    let Some(tree) = tree else {
        return Ok((Targets::new(), None));
    };
    let mut scan = NameInspection {
        ids,
        seen: BTreeSet::new(),
        targets: Targets::new(),
        entries: MAX_OBJECTS,
        bytes: MAX_BYTES,
    };
    let tree = scan.node(tree, 0)?;
    Ok((scan.targets, Some(tree)))
}

pub(super) fn opening(
    catalog: &PdfObject,
    ids: &BTreeSet<i32>,
    names: &Targets,
) -> Result<Option<i32>> {
    let Some(action) = catalog.get_dict("OpenAction")? else {
        return Ok(None);
    };
    let id = if action.is_array()? {
        relations::explicit(&action)?
    } else {
        relations::action_destination(&action, names, false)?.ok_or(Error::Unsupported)?
    };
    if !ids.contains(&id) {
        return Err(Error::Unsupported);
    }
    Ok(Some(id))
}

struct Outline {
    item: PdfObject,
    children: Vec<Outline>,
    target: Option<i32>,
    expanded: bool,
}

impl Outline {
    fn read_level(
        parent: &PdfObject,
        ids: &BTreeSet<i32>,
        names: &Targets,
        seen: &mut BTreeSet<i32>,
        depth: usize,
    ) -> Result<Vec<Self>> {
        if depth >= MAX_TREE_DEPTH {
            return Err(Error::Limit);
        }
        let mut result = Vec::new();
        let mut current = parent.get_dict("First")?;
        let mut previous = None;
        while let Some(item) = current {
            let id = item.as_indirect()?;
            if !item.is_dict()? || id <= 0 || !seen.insert(id) || seen.len() > MAX_OBJECTS {
                return Err(Error::Unsupported);
            }
            for pair in item.dict_iter()? {
                if !matches!(
                    pair?.0.as_name()?.as_slice(),
                    b"Title"
                        | b"Parent"
                        | b"Prev"
                        | b"Next"
                        | b"First"
                        | b"Last"
                        | b"Count"
                        | b"Dest"
                        | b"A"
                        | b"C"
                        | b"F"
                ) {
                    return Err(Error::Unsupported);
                }
            }
            if !get(&item, "Title")?.is_string()?
                || !valid_edge(&item, "Parent", Some(parent.as_indirect()?))?
                || !valid_edge(&item, "Prev", previous)?
            {
                return Err(Error::Unsupported);
            }
            let target = relations::destination(&item, names)?;
            if target.is_some_and(|id| !ids.contains(&id)) {
                return Err(Error::Unsupported);
            }
            let children = if has(&item, "First")? || has(&item, "Last")? {
                Self::read_level(&item, ids, names, seen, depth + 1)?
            } else {
                Vec::new()
            };
            let expanded = item
                .get_dict("Count")?
                .map(|count| count.as_int())
                .transpose()?
                .unwrap_or_default()
                >= 0;
            current = item.get_dict("Next")?;
            previous = Some(id);
            result.push(Self {
                item,
                children,
                target,
                expanded,
            });
        }
        if !valid_edge(parent, "Last", previous)? {
            return Err(Error::Unsupported);
        }
        Ok(result)
    }

    fn retain(&mut self, remaining: &BTreeSet<i32>, changed: &mut bool) -> Result<bool> {
        let before = self.children.len();
        retain_outlines(&mut self.children, remaining, changed)?;
        let removed = self.target.is_some_and(|id| !remaining.contains(&id));
        if removed {
            *changed = true;
            self.item.dict_delete("Dest")?;
            self.item.dict_delete("A")?;
        }
        let lost_children = before > 0 && self.children.is_empty();
        let has_action = has(&self.item, "Dest")? || has(&self.item, "A")?;
        Ok(!(removed || lost_children) || has_action || !self.children.is_empty())
    }
}

fn valid_edge(object: &PdfObject, key: &str, expected: Option<i32>) -> Result<bool> {
    Ok(match object.get_dict(key)? {
        Some(edge) => edge.is_indirect()? && Some(edge.as_indirect()?) == expected,
        None => true,
    })
}

fn retain_outlines(
    level: &mut Vec<Outline>,
    remaining: &BTreeSet<i32>,
    changed: &mut bool,
) -> Result<()> {
    for mut item in std::mem::take(level) {
        if item.retain(remaining, changed)? {
            level.push(item);
        }
    }
    Ok(())
}

fn write_outline_level(
    doc: &PdfDocument,
    parent: &mut PdfObject,
    items: &mut [Outline],
) -> Result<i32> {
    let refs = items
        .iter()
        .map(|item| item.item.try_clone())
        .collect::<std::result::Result<Vec<_>, _>>()?;
    for (key, link) in [("First", refs.first()), ("Last", refs.last())] {
        set_outline_edge(parent, key, link)?;
    }
    let mut visible = 0;
    for (i, node) in items.iter_mut().enumerate() {
        let item = &mut node.item;
        item.dict_put("Parent", parent.try_clone()?)?;
        set_outline_edge(
            item,
            "Prev",
            i.checked_sub(1).and_then(|prev| refs.get(prev)),
        )?;
        set_outline_edge(item, "Next", refs.get(i + 1))?;
        let count = write_outline_level(doc, item, &mut node.children)?;
        if count == 0 {
            item.dict_delete("Count")?;
        } else {
            item.dict_put(
                "Count",
                doc.new_int(if node.expanded { count } else { -count })?,
            )?;
        }
        visible += 1 + if node.expanded { count } else { 0 };
    }
    Ok(visible)
}

fn set_outline_edge(object: &mut PdfObject, key: &str, target: Option<&PdfObject>) -> Result<()> {
    if let Some(target) = target {
        object.dict_put(key, target.try_clone()?)?;
    } else {
        object.dict_delete(key)?;
    }
    Ok(())
}

fn outlines(
    catalog: &PdfObject,
    ids: &BTreeSet<i32>,
    names: &Targets,
) -> Result<Option<(PdfObject, Vec<Outline>)>> {
    let Some(tree) = catalog.get_dict("Outlines")? else {
        return Ok(None);
    };
    if !tree.is_dict()? {
        return Err(Error::Unsupported);
    }
    let mut seen = BTreeSet::new();
    if tree.is_indirect()? {
        seen.insert(tree.as_indirect()?);
    }
    let items = Outline::read_level(&tree, ids, names, &mut seen, 0)?;
    Ok(Some((tree, items)))
}

pub(super) fn inspect_outlines(
    catalog: &PdfObject,
    ids: &BTreeSet<i32>,
    names: &Targets,
    references: NavigationReferences,
) -> Result<()> {
    if references.outlines != Free {
        outlines(catalog, ids, names)?;
    }
    Ok(())
}

pub(super) fn remove_targets(
    doc: &mut PdfDocument,
    pages: &[Page],
    selection: &PdfObject,
    remaining: &BTreeSet<i32>,
) -> Result<()> {
    let mut catalog = doc.catalog()?;
    let ids = pages.iter().map(|page| page.id).collect();
    let (targets, names) = read_names(&catalog, &ids, NavigationReferences::default())?;
    for item in selection.array_iter()? {
        relations::remove_link_targets(&item?, &targets, remaining)?;
    }
    if opening(&catalog, &ids, &targets)?.is_some_and(|id| !remaining.contains(&id)) {
        catalog.dict_delete("OpenAction")?;
    }
    if let Some((mut root, mut items)) = outlines(&catalog, &ids, &targets)? {
        let mut changed = false;
        retain_outlines(&mut items, remaining, &mut changed)?;
        if changed {
            if items.is_empty() {
                catalog.dict_delete("Outlines")?;
            } else {
                // Older passive documents can have a direct outline root with
                // no parent link. Make that root indirect before linking back.
                if !root.is_indirect()? {
                    root = doc.add_object(&root)?;
                    catalog.dict_put("Outlines", root.try_clone()?)?;
                }
                let count = write_outline_level(doc, &mut root, &mut items)?;
                root.dict_put("Count", doc.new_int(count)?)?;
            }
        }
    }
    if let Some(mut names) = names {
        if targets.values().any(|id| !remaining.contains(id)) && !names.retain(doc, remaining)? {
            catalog.dict_delete("Names")?;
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

pub(super) fn remap(
    doc: &PdfDocument,
    count: usize,
    plan: &[(usize, usize, PageKind)],
) -> Result<()> {
    let catalog = doc.catalog()?;
    let entries = ranges(&catalog, count)?;
    if entries.is_empty() {
        return Ok(());
    }
    let mut nums = doc.new_array_with_capacity(2 * plan.len() as i32)?;
    let mut blank_number = 0;
    for (i, &(source, _, kind)) in plan.iter().enumerate() {
        nums.array_push(doc.new_int(i as i32)?)?;
        if kind == PageKind::Blank {
            blank_number += 1;
            let mut label = doc.new_dict()?;
            label.dict_put("P", doc.new_string(&format!("Vierge {blank_number}"))?)?;
            nums.array_push(label)?;
            continue;
        }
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
        nums.array_push(label)?;
    }
    get(&catalog, "PageLabels")?.dict_put("Nums", nums)?;
    Ok(())
}
