//! Local page organization over a private MuPDF document.
//! The caller owns publication and the source bytes are never written.
#![forbid(unsafe_code)]

mod archive;
mod convert;
pub use convert::Conversion;
mod editing;
mod forms;
mod graft;
mod notes;
pub use notes::Note;
mod navigation;
mod preserve;
mod relations;
mod text;
pub use editing::{Edit, Mark};
pub use forms::Field;
use mupdf::pdf::{PdfDocument, PdfObject, PdfWriteOptions, Permission};
use std::collections::BTreeSet;
pub use text::Span;

pub const MAX_BYTES: usize = 96 * 1024 * 1024;
pub const MAX_PAGES: usize = 3000;
pub const ENGINE_BUILD: &str = "mupdf-1.27.2-rs-0.8.0";
const MAX_OBJECTS: usize = 150_000;
const MAX_TREE_DEPTH: usize = 32;

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum Error {
    Invalid,
    Protected,
    Unsupported,
    Limit,
    InvalidPlan,
    Integrity,
    Overflow,
}

impl From<mupdf::Error> for Error {
    fn from(_: mupdf::Error) -> Self {
        // Engine diagnostics can contain document data. Expose a stable code.
        Self::Invalid
    }
}

type Result<T> = std::result::Result<T, Error>;

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum Access {
    Organize,
    Preserve { reorder: bool },
    Protected,
    ReadOnly,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum OrganizationRestriction {
    Catalog,
    PageObjects,
    Labels,
    Destinations,
    Outlines,
    Annotations,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PageKind {
    Original,
    Copy,
    Blank,
}

pub struct Document {
    // Drop the individual references before releasing their owning document.
    pages: Vec<Page>,
    root: PdfObject,
    document: PdfDocument,
    access: Access,
    relations: relations::Relations,
    navigation_references: navigation::NavigationReferences,
    organization_restriction: Option<OrganizationRestriction>,
}

struct Page {
    object: PdfObject,
    id: i32,
    rotation: usize,
}

impl Document {
    pub fn open(bytes: &[u8]) -> Result<Self> {
        Self::inspect(bytes, false)
    }

    /// The viewer may display a repaired cross-reference table only after
    /// checking the tree, geometry and streams. Repairs never grant writes.
    pub fn open_for_viewing(bytes: &[u8]) -> Result<Self> {
        Self::inspect(bytes, true)
    }

    fn inspect(bytes: &[u8], viewing: bool) -> Result<Self> {
        if bytes.len() > MAX_BYTES {
            return Err(Error::Limit);
        }
        let document = PdfDocument::from_bytes(bytes)?;
        if document.needs_password()? {
            return Err(Error::Protected);
        }
        if !viewing && !document.can_be_saved_incrementally() {
            // In 1.27.2 this is false for repaired files and after redaction.
            return Err(Error::Invalid);
        }
        if document.xref_len()? > MAX_OBJECTS {
            return Err(Error::Limit);
        }
        let catalog = document.catalog()?;
        // Capture the xref evidence before inspecting any page or navigation
        // target. Resolving a corrupt object can trigger xref repair.
        let navigation_references =
            navigation::NavigationReferences::inspect(&document, &catalog).unwrap_or_default();
        let root = catalog.get_dict("Pages")?.ok_or(Error::Invalid)?;
        let mut pages = Vec::new();
        read_tree(root.try_clone()?, None, 0, &mut BTreeSet::new(), &mut pages)?;
        if pages.is_empty() || document.page_count()? as usize != pages.len() {
            return Err(Error::Invalid);
        }
        let encrypted = has(&document.trailer()?, "Encrypt")?;
        validate_contents(&pages, encrypted, bytes.len())?;
        let mut relations = relations::Relations::default();
        let mut organization_restriction = None;
        // Do not rely on the wrapper's permissive fallback for unknown masks.
        // Encryption, including an empty user password, always blocks writing.
        let rights = Permission::ASSEMBLE
            | Permission::ANNOTATE
            | Permission::MODIFY
            | Permission::FORM
            | Permission::COPY;
        let mut access = if encrypted
            || !document.permissions().contains(rights)
            || has(&catalog, "Perms")?
            || has(&catalog, "AcroForm")? && has_signed_fields(&catalog)?
        {
            Access::Protected
        } else {
            let ids = pages.iter().map(|page| page.id).collect();
            let targets = navigation::named_targets(&catalog, &ids, navigation_references);
            let graph = relations::inspect(
                &catalog,
                &pages,
                targets.as_ref().unwrap_or(&navigation::Targets::new()),
            );
            use OrganizationRestriction::*;
            organization_restriction = if !qualifies_catalog(&catalog)? {
                Some(Catalog)
            } else if !qualifies_pages(&pages)? {
                Some(PageObjects)
            } else if !navigation::labels_supported(&catalog, pages.len()) {
                Some(Labels)
            } else if targets.as_ref().map_or(true, |names| {
                navigation::opening(&catalog, &ids, names).is_err()
            }) {
                Some(Destinations)
            } else if targets.as_ref().map_or(true, |names| {
                navigation::inspect_outlines(&catalog, &ids, names, navigation_references).is_err()
            }) {
                Some(Outlines)
            } else if graph.is_err() {
                Some(Annotations)
            } else {
                None
            };
            if organization_restriction.is_none() {
                relations = graph?;
                relations.qualified_fields = !relations.has_direct_links;
                Access::Organize
            } else {
                match preserve::inspect(&catalog, &pages, navigation_references) {
                    Ok(reorder) => {
                        // Only the original form checker may authorize writes
                        // to fields. Other widgets remain untouched.
                        relations.qualified_fields =
                            graph.is_ok_and(|graph| !graph.has_direct_links);
                        Access::Preserve { reorder }
                    }
                    Err(Error::Protected) => Access::Protected,
                    Err(_) => Access::ReadOnly,
                }
            }
        };
        // MuPDF can repair lazily while resolving objects.
        if !document.can_be_saved_incrementally() {
            if !viewing {
                return Err(Error::Invalid);
            }
            access = Access::ReadOnly;
        }
        Ok(Self {
            pages,
            root,
            document,
            access,
            relations,
            navigation_references,
            organization_restriction,
        })
    }

    pub fn access(&self) -> Access {
        self.access
    }

    pub fn rotations(&self) -> Vec<usize> {
        self.pages.iter().map(|page| page.rotation).collect()
    }

    pub fn organization_restriction(&self) -> Option<OrganizationRestriction> {
        self.organization_restriction
    }

    pub fn can_delete(&self) -> Vec<bool> {
        self.pages
            .iter()
            .map(|p| {
                self.access == Access::Organize && !self.relations.widget_pages.contains(&p.id)
            })
            .collect()
    }
    pub fn can_reorder(&self) -> bool {
        matches!(
            self.access,
            Access::Organize | Access::Preserve { reorder: true }
        )
    }
    pub fn can_duplicate(&self) -> bool {
        self.access == Access::Organize && self.relations.widget_pages.is_empty()
    }
    pub fn duplicable_pages(&self) -> Result<Vec<bool>> {
        Ok(self.can_delete())
    }
    pub fn can_insert_blank(&self) -> bool {
        self.access == Access::Organize
    }
    pub fn compose(self, plan: &[(usize, usize)]) -> Result<Vec<u8>> {
        let mut seen = BTreeSet::new();
        if plan.iter().any(|(i, _)| !seen.insert(*i)) {
            return Err(Error::InvalidPlan);
        }
        self.organize(&plan.iter().map(|&(i, r)| (i, r, false)).collect::<Vec<_>>())
    }
    /// Each occurrence has its own page dictionary. Blank pages inherit the
    /// model page's boxes and rotation but no content or annotations.
    pub fn organize(self, plan: &[(usize, usize, bool)]) -> Result<Vec<u8>> {
        self.edit(plan, &vec![Vec::new(); plan.len().min(MAX_PAGES)])
    }
    pub fn notes(&self, index: usize) -> Result<Vec<Note>> {
        if matches!(self.access, Access::Protected | Access::ReadOnly) {
            return Err(Error::Unsupported);
        }
        notes::list(&self.pages.get(index).ok_or(Error::InvalidPlan)?.object)
    }
    pub fn controls(&self, index: usize) -> Result<(Vec<Field>, Option<Span>)> {
        if matches!(self.access, Access::Protected | Access::ReadOnly) {
            return Err(Error::Unsupported);
        }
        let page = &self.pages.get(index).ok_or(Error::InvalidPlan)?.object;
        let fields = if self.relations.qualified_fields {
            forms::fields(page).unwrap_or_default()
        } else {
            Vec::new()
        };
        Ok((fields, text::span(page).ok()))
    }
    /// Each tuple is a source index, clockwise delta and blank-page flag.
    /// The private transaction is consumed even if one of the edits fails.
    pub fn edit(self, plan: &[(usize, usize, bool)], changes: &[Vec<Edit>]) -> Result<Vec<u8>> {
        self.edit_with_lock(plan, changes, false)
    }

    /// None means no qualified form. Only Some(false) admits a new lock.
    pub fn form_locked(&self) -> Option<bool> {
        if !self.relations.qualified_fields {
            return None;
        }
        Some(
            forms::flags(&self.document)
                .ok()?
                .iter()
                .all(|(_, flags)| flags & 1 != 0),
        )
    }

    pub fn edit_with_lock(
        self,
        plan: &[(usize, usize, bool)],
        changes: &[Vec<Edit>],
        lock_form: bool,
    ) -> Result<Vec<u8>> {
        if plan.len() > MAX_PAGES {
            return Err(Error::InvalidPlan);
        }
        let mut seen = BTreeSet::new();
        let occurrences: Vec<_> = plan
            .iter()
            .map(|&(source, rotation, blank)| {
                let kind = if blank {
                    PageKind::Blank
                } else if seen.insert(source) {
                    PageKind::Original
                } else {
                    PageKind::Copy
                };
                (source, rotation, kind)
            })
            .collect();
        self.edit_occurrences(&occurrences, changes, lock_form)
    }

    /// The caller identifies originals independently of their position. Copies
    /// are new objects even when they precede or outlive the original page.
    pub fn edit_occurrences(
        mut self,
        plan: &[(usize, usize, PageKind)],
        changes: &[Vec<Edit>],
        lock_form: bool,
    ) -> Result<Vec<u8>> {
        if self.access == Access::Protected {
            return Err(Error::Protected);
        }
        if plan.is_empty()
            || plan.len() > MAX_PAGES
            || plan.len() != changes.len()
            || changes.iter().map(Vec::len).sum::<usize>() > 256
        {
            return Err(Error::InvalidPlan);
        }
        match self.access {
            Access::Organize => {}
            Access::Preserve { reorder } => {
                if plan.len() != self.pages.len()
                    || plan.iter().enumerate().any(|(i, &(source, _, kind))| {
                        kind != PageKind::Original || (!reorder && source != i)
                    })
                {
                    return Err(Error::Unsupported);
                }
            }
            Access::Protected => return Err(Error::Protected),
            Access::ReadOnly => return Err(Error::Unsupported),
        }
        if (lock_form && self.form_locked() != Some(false))
            || (!self.relations.qualified_fields
                && changes
                    .iter()
                    .flatten()
                    .any(|edit| matches!(edit, Edit::Field { .. })))
        {
            return Err(Error::Unsupported);
        }
        let mut remaining = BTreeSet::new();
        let mut object_budget = MAX_OBJECTS
            .checked_sub(self.document.xref_len()?)
            .ok_or(Error::Limit)?;
        for &(index, delta, kind) in plan {
            let original = self.pages.get(index).ok_or(Error::InvalidPlan)?;
            if !matches!(delta, 0 | 90 | 180 | 270)
                || (kind == PageKind::Original && !remaining.insert(original.id))
            {
                return Err(Error::InvalidPlan);
            }
            let new_objects = match kind {
                PageKind::Original => 0,
                PageKind::Blank => 1,
                PageKind::Copy => {
                    if self.relations.widget_pages.contains(&original.id) {
                        return Err(Error::Unsupported);
                    }
                    1 + indirect_annotation_count(&original.object)?
                }
            };
            object_budget = object_budget.checked_sub(new_objects).ok_or(Error::Limit)?;
        }
        if !self.relations.widget_pages.is_subset(&remaining) {
            return Err(Error::Unsupported);
        }
        let same_order = plan.len() == self.pages.len()
            && relations::get(&self.root, "Count")?.as_int()? as usize == plan.len()
            && plan
                .iter()
                .enumerate()
                .all(|(i, &(p, _, kind))| i == p && kind == PageKind::Original);
        if self.access == Access::Organize {
            self.navigation_references.remove_free(&self.document)?;
        }
        let mut selection = Vec::new();
        let mut original_annotations = Vec::new();
        let mut changes = changes.to_vec();
        let mut kids = self.document.new_array_with_capacity(plan.len() as i32)?;
        for (&(index, delta, kind), edits) in plan.iter().zip(&mut changes) {
            let original = &self.pages[index];
            let angle = (original.rotation + delta) % 360;
            let mut page = match kind {
                PageKind::Original => original.object.try_clone()?,
                PageKind::Copy => self.document.add_object(&original.object.copy_dict()?)?,
                PageKind::Blank => {
                    let mut blank = self.document.new_dict()?;
                    blank.dict_put("Type", self.document.new_name("Page")?)?;
                    blank.dict_put("Resources", self.document.new_dict()?)?;
                    for key in ["UserUnit", "BleedBox", "TrimBox", "ArtBox"] {
                        if let Some(value) = original.object.get_dict(key)? {
                            blank.dict_put(key, value)?;
                        }
                    }
                    self.document.add_object(&blank)?
                }
            };
            if kind == PageKind::Copy {
                let copies = relations::copy_annotations(&mut self.document, &mut page)?;
                for edit in edits {
                    if let Edit::Note { id, .. } = edit {
                        *id = copies.get(id).ok_or(Error::Unsupported)?.as_indirect()?;
                    }
                }
            }
            original_annotations.push(preserve::annotation_identities(&page)?);
            if !same_order {
                for key in ["Resources", "MediaBox", "CropBox"] {
                    if kind == PageKind::Blank && key == "Resources" {
                        continue;
                    }
                    if let Some(value) = original.object.get_dict_inheritable(key)? {
                        page.dict_put(key, value)?;
                    }
                }
                page.dict_put("Parent", self.root.try_clone()?)?;
            }
            if delta != 0 || !same_order {
                page.dict_put("Rotate", self.document.new_int(angle as i32)?)?;
            }
            selection.push((page.as_indirect()?, angle));
            kids.array_push(page)?;
        }
        if remaining.len() < self.pages.len() {
            navigation::remove_targets(&mut self.document, &self.pages, &kids, &remaining)?;
        }
        if self.document.xref_len()? > MAX_OBJECTS {
            return Err(Error::Limit);
        }
        let mut text_forms = Vec::with_capacity(changes.len());
        for (i, edits) in changes.iter().enumerate() {
            let forms = if edits.is_empty() {
                Vec::new()
            } else {
                let mut page = kids.get_array(i as i32)?.ok_or(Error::Integrity)?;
                editing::apply(&mut self.document, &mut page, edits)?
            };
            text_forms.push(forms);
        }
        if !same_order {
            navigation::remap(&self.document, self.pages.len(), plan)?;
            self.root.dict_put("Kids", kids)?;
            self.root
                .dict_put("Count", self.document.new_int(plan.len() as i32)?)?;
        }

        // Fill first, then set ReadOnly on the original terminal fields.
        let mut locked = Vec::new();
        if lock_form {
            for (mut field, flags) in forms::lock_targets(&self.document)? {
                locked.push((field.as_indirect()?, flags | 1));
                if flags & 1 == 0 {
                    field.dict_put("Ff", self.document.new_int(flags | 1)?)?;
                }
            }
        }
        let mut bytes = Vec::new();
        self.document
            .write_to_with_options(&mut bytes, PdfWriteOptions::default())
            .map_err(|_| Error::Integrity)?;
        if !self.document.can_be_saved_incrementally() {
            return Err(Error::Integrity);
        }
        let output = Self::open(&bytes).map_err(|error| {
            if error == Error::Limit {
                error
            } else {
                Error::Integrity
            }
        })?;
        if self.access == Access::Organize {
            self.navigation_references
                .verify_free_removed(&output.document)
                .map_err(|_| Error::Integrity)?;
        }
        if lock_form
            && (output.form_locked() != Some(true)
                || forms::flags(&output.document).map_err(|_| Error::Integrity)? != locked)
        {
            return Err(Error::Integrity);
        }
        if (!same_order && self.access == Access::Organize && output.access != Access::Organize)
            || matches!(output.access, Access::Protected | Access::ReadOnly)
            || !output
                .pages
                .iter()
                .map(|page| (page.id, page.rotation))
                .eq(selection)
        {
            return Err(Error::Integrity);
        }
        for (((page, edits), before), forms) in output
            .pages
            .iter()
            .zip(changes)
            .zip(original_annotations)
            .zip(text_forms)
        {
            let after =
                preserve::annotation_identities(&page.object).map_err(|_| Error::Integrity)?;
            if !after.starts_with(&before)
                || after.len()
                    != before.len()
                        + edits
                            .iter()
                            .filter(|e| matches!(e, Edit::Mark(mark) if mark.kind != "text"))
                            .count()
            {
                return Err(Error::Integrity);
            }
            editing::verify(&page.object, &edits, &forms)?;
        }
        Ok(bytes)
    }
}

fn indirect_annotation_count(page: &PdfObject) -> Result<usize> {
    let Some(list) = page.get_dict("Annots")? else {
        return Ok(0);
    };
    if list.is_null()? {
        return Ok(0);
    }
    let mut count = 0;
    for annotation in list.array_iter()? {
        count += usize::from(annotation?.is_indirect()?);
    }
    Ok(count)
}

fn has(obj: &PdfObject, key: &str) -> Result<bool> {
    Ok(match obj.get_dict(key)? {
        Some(value) => !value.is_null()?,
        None => false,
    })
}

fn has_signed_fields(catalog: &PdfObject) -> Result<bool> {
    let form = catalog.get_dict("AcroForm")?.ok_or(Error::Invalid)?;
    // SigFlags is advisory. Walk the field tree as well, including inherited FT.
    let flags = form
        .get_dict("SigFlags")?
        .map(|value| value.as_int())
        .transpose()?;
    if flags.unwrap_or_default() & 3 != 0 {
        return Ok(true);
    }
    let Some(fields) = form.get_dict("Fields")? else {
        return Ok(false);
    };
    let mut budget = MAX_OBJECTS;
    signed_fields(&fields, 0, &mut budget)
}

fn signed_fields(fields: &PdfObject, depth: usize, budget: &mut usize) -> Result<bool> {
    if depth >= MAX_TREE_DEPTH {
        return Err(Error::Limit);
    }
    for field in fields.array_iter()? {
        *budget = budget.checked_sub(1).ok_or(Error::Limit)?;
        let field = field?;
        if let Some(kind) = field.get_dict("FT")? {
            if kind.as_name()? == b"Sig" {
                return Ok(true);
            }
        }
        if let Some(children) = field.get_dict("Kids")? {
            if signed_fields(&children, depth + 1, budget)? {
                return Ok(true);
            }
        }
    }
    Ok(false)
}

fn qualifies_catalog(catalog: &PdfObject) -> Result<bool> {
    // Unknown document features can reference a removed page or depend on
    // ordering. Allow reading; only admit copies in the qualified subset.

    for pair in catalog.dict_iter()? {
        let (key, _) = pair?;
        if !matches!(
            key.as_name()?.as_slice(),
            b"Type"
                | b"Pages"
                | b"AcroForm"
                | b"Metadata"
                | b"Lang"
                | b"Version"
                | b"ViewerPreferences"
                | b"PageLayout"
                | b"PageMode"
                | b"OutputIntents"
                | b"Names"
                | b"Outlines"
                | b"OpenAction"
                | b"PageLabels"
        ) {
            return Ok(false);
        }
    }
    Ok(true)
}

fn qualifies_pages(pages: &[Page]) -> Result<bool> {
    for page in pages {
        for pair in page.object.dict_iter()? {
            let (key, value) = pair?;
            match key.as_name()?.as_slice() {
                b"Type" | b"Parent" | b"Resources" | b"MediaBox" | b"CropBox" | b"Rotate"
                | b"Contents" | b"UserUnit" | b"BleedBox" | b"TrimBox" | b"ArtBox" | b"Group"
                | b"Metadata" => {}
                b"Annots" if value.is_null()? || value.is_array()? => {}
                b"Thumb" if embedded_thumbnail(&value)? => {}
                _ => return Ok(false),
            }
        }
    }
    Ok(true)
}

fn embedded_thumbnail(image: &PdfObject) -> Result<bool> {
    if !image.is_indirect()? || !image.is_stream()? {
        return Ok(false);
    }
    // A thumbnail can share its original stream with a duplicate page.
    // Admit only self-contained raster streams with scalar parameters.
    for pair in image.dict_iter()? {
        let (key, value) = pair?;
        if value.is_indirect()?
            || !match key.as_name()?.as_slice() {
                b"Type" => value.is_name()? && value.as_name()? == b"XObject",
                b"Subtype" => value.is_name()? && value.as_name()? == b"Image",
                b"Width" | b"Height" => value.is_int()? && value.as_int()? > 0,
                b"BitsPerComponent" => {
                    value.is_int()? && matches!(value.as_int()?, 1 | 2 | 4 | 8 | 16)
                }
                b"ColorSpace" => {
                    value.is_name()?
                        && matches!(
                            value.as_name()?.as_slice(),
                            b"DeviceGray" | b"DeviceRGB" | b"DeviceCMYK"
                        )
                }
                b"Filter" => {
                    value.is_name()?
                        && matches!(value.as_name()?.as_slice(), b"DCTDecode" | b"FlateDecode")
                }
                b"Length" => value.is_int()? && value.as_int()? >= 0,
                _ => false,
            }
        {
            return Ok(false);
        }
    }
    for key in [
        "Width",
        "Height",
        "BitsPerComponent",
        "ColorSpace",
        "Length",
    ] {
        if !has(image, key)? {
            return Ok(false);
        }
    }
    Ok(true)
}

fn read_tree(
    node: PdfObject,
    parent: Option<i32>,
    depth: usize,
    seen: &mut BTreeSet<i32>,
    pages: &mut Vec<Page>,
) -> Result<()> {
    if depth >= MAX_TREE_DEPTH {
        return Err(Error::Limit);
    }
    let id = node.as_indirect()?;
    if id <= 0 || !seen.insert(id) {
        return Err(Error::Invalid);
    }
    if let Some(parent) = parent {
        let actual = node
            .get_dict("Parent")?
            .ok_or(Error::Invalid)?
            .as_indirect()?;
        if parent != actual {
            return Err(Error::Invalid);
        }
    } else if has(&node, "Parent")? {
        return Err(Error::Invalid);
    }
    let kind = node.get_dict("Type")?.ok_or(Error::Invalid)?.as_name()?;
    match kind.as_slice() {
        b"Page" if parent.is_some() => {
            if pages.len() == MAX_PAGES {
                return Err(Error::Limit);
            }
            let rotation = match node.get_dict_inheritable("Rotate")? {
                Some(angle) if angle.is_int()? && angle.as_int()? % 90 == 0 => {
                    angle.as_int()?.rem_euclid(360) as usize
                }
                None => 0,
                _ => return Err(Error::Invalid),
            };
            validate_geometry(&node)?;
            pages.push(Page {
                object: node,
                id,
                rotation,
            });
        }
        b"Pages" => {
            let count = node.get_dict("Count")?.ok_or(Error::Invalid)?;
            if !count.is_int()? || count.as_int()? <= 0 {
                return Err(Error::Invalid);
            }
            if count.as_int()? as usize > MAX_PAGES {
                return Err(Error::Limit);
            }
            let kids = node.get_dict("Kids")?.ok_or(Error::Invalid)?;
            let start = pages.len();
            for kid in kids.array_iter()? {
                read_tree(kid?, Some(id), depth + 1, seen, pages)?;
            }
            if pages.len() - start != count.as_int()? as usize {
                return Err(Error::Invalid);
            }
        }
        _ => return Err(Error::Invalid),
    }
    Ok(())
}

fn validate_geometry(page: &PdfObject) -> Result<()> {
    let unit = match page.get_dict("UserUnit")? {
        Some(unit) if unit.is_number()? => unit.as_float()?,
        None => 1.0,
        _ => return Err(Error::Invalid),
    };
    if !(1.0..=10.0).contains(&unit) {
        return Err(Error::Limit);
    }
    let media = page
        .get_dict_inheritable("MediaBox")?
        .ok_or(Error::Invalid)?;
    let crop = page.get_dict_inheritable("CropBox")?;
    for rect in std::iter::once(&media).chain(crop.as_ref()) {
        if !rect.is_array()? || rect.len()? != 4 {
            return Err(Error::Invalid);
        }
        let mut xy = [0.0; 4];
        for (coordinate, item) in xy.iter_mut().zip(rect.array_iter()?) {
            let item = item?;
            if !item.is_number()? {
                return Err(Error::Invalid);
            }
            *coordinate = item.as_float()?;
            if !(-100_000.0..=100_000.0).contains(coordinate) {
                return Err(Error::Limit);
            }
        }
        for axis in 0..2 {
            if !(1.0..=14_400.0).contains(&((xy[axis + 2] - xy[axis]) * unit)) {
                return Err(Error::Limit);
            }
        }
    }
    Ok(())
}

fn validate_contents(pages: &[Page], encrypted: bool, mut budget: usize) -> Result<()> {
    let mut seen = BTreeSet::new();
    let mut check_stream = |stream: PdfObject| -> Result<()> {
        if !stream.is_stream()? {
            return Err(Error::Invalid);
        }
        // Raw stream bytes are decrypted by MuPDF. Only unencrypted streams
        // have a comparable on-disk Length. Charge shared streams just once.
        if !encrypted && seen.insert(stream.as_indirect()?) {
            let length = stream.get_dict("Length")?.ok_or(Error::Invalid)?;
            if !length.is_int()? || length.as_int()? < 0 {
                return Err(Error::Invalid);
            }
            let length = length.as_int()? as usize;
            budget = budget.checked_sub(length).ok_or(Error::Limit)?;
            if stream.read_raw_stream()?.len() != length {
                return Err(Error::Invalid);
            }
        }
        Ok(())
    };
    for page in pages {
        let Some(contents) = page.object.get_dict("Contents")? else {
            continue;
        };
        if contents.is_array()? {
            if contents.len()? > MAX_OBJECTS {
                return Err(Error::Limit);
            }
            for item in contents.array_iter()? {
                check_stream(item?)?;
            }
        } else {
            check_stream(contents)?;
        }
    }
    Ok(())
}
