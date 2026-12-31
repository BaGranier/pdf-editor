//! Import detached page dictionaries. One MuPDF graft map per donor preserves
//! shared resources without treating object numbers as global identifiers.
use super::*;

impl Document {
    pub fn accepts_imports(&self) -> Result<bool> {
        if self.access != Access::Organize
            || self.relations.has_direct_links
            || self.navigation_references.has_free_entries()
            || has(&self.document.catalog()?, "PageLabels")?
        {
            return Ok(false);
        }
        // Thumbnail sharing is qualified only within the original document.
        for page in &self.pages {
            if has(&page.object, "Thumb")? {
                return Ok(false);
            }
        }
        Ok(true)
    }

    pub fn importable_pages(&self) -> Result<Vec<bool>> {
        let catalog = self.document.catalog()?;
        let local = self.accepts_imports()?
            && !has(&catalog, "Names")?
            && !has(&catalog, "Outlines")?
            && !has(&catalog, "OpenAction")?;
        self.pages
            .iter()
            .map(|p| Ok(local && !has(&p.object, "Annots")?))
            .collect()
    }

    /// The caller passes original donor indices, receiving indices usable
    /// only inside this private transaction. Never graft the source /Parent.
    pub fn import(&mut self, donor: &Document, indices: &[usize]) -> Result<Vec<usize>> {
        if !self.accepts_imports()? || indices.is_empty() {
            return Err(Error::Unsupported);
        }
        if indices.len() > MAX_PAGES - self.pages.len() {
            return Err(Error::Limit);
        }
        let allowed = donor.importable_pages()?;
        if indices.iter().any(|&i| allowed.get(i) != Some(&true)) {
            return Err(Error::Unsupported);
        }
        let mut map = self.document.new_graft_map()?;
        let mut imported = vec![];
        for &i in indices {
            let source = &donor.pages[i];
            let mut detached = source.object.copy_dict()?;
            detached.dict_delete("Parent")?;
            for key in ["Resources", "MediaBox", "CropBox"] {
                if let Some(value) = source.object.get_dict_inheritable(key)? {
                    detached.dict_put(key, value)?;
                }
            }
            let mut copy = map.graft_object(&detached)?;
            copy.dict_put("Parent", self.root.try_clone()?)?;
            let object = self.document.add_object(&copy)?;
            if self.document.xref_len()? > MAX_OBJECTS {
                return Err(Error::Limit);
            }
            imported.push(self.pages.len());
            self.pages.push(Page {
                id: object.as_indirect()?,
                object,
                rotation: source.rotation,
            });
        }
        Ok(imported)
    }
}
