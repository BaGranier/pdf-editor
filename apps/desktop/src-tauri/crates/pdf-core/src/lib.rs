//! Single-source, flat page trees only. Patch three fields and rebuild classic
//! offsets. All other object bytes (including unused content) stay untouched.
//! Removing a page is NEVER secure erasure.
#![forbid(unsafe_code)]
mod syntax;
use std::{collections::BTreeSet, ops::Range};
use syntax::{number, Dict, Scan};
use Error::*;

pub const MAX_BYTES: usize = 25 * 1024 * 1024;
pub const MAX_PAGES: usize = 500;

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum Error {
    Invalid,
    Protected,
    Unsupported,
    Limit,
    InvalidPlan,
    Integrity,
}
type Result<T> = std::result::Result<T, Error>;

struct Object<'a> {
    raw: &'a [u8],
    fields: Dict<'a>,
    end: usize,
    stream: bool,
}
impl<'a> Object<'a> {
    fn parse(raw: &'a [u8], id: usize) -> Result<Self> {
        let mut s = Scan::new(raw);
        if s.number()? != id {
            return Err(Invalid);
        }
        s.expect(b"0")?;
        s.expect(b"obj")?;
        let fields = s.dict()?;
        let end = s.pos - 2;
        let terminator = s.token()?;
        if terminator == b"stream" {
            let length = number(&raw[fields.get(&b"/Length"[..]).ok_or(Unsupported)?.clone()])?;
            if raw.get(s.pos) == Some(&b'\r') {
                s.pos += 1;
            }
            if raw.get(s.pos) != Some(&b'\n') {
                return Err(Invalid);
            }
            s.pos = (s.pos + 1)
                .checked_add(length)
                .filter(|&p| p <= raw.len())
                .ok_or(Invalid)?;
            s.expect(b"endstream")?;
            s.expect(b"endobj")?;
        } else if terminator != b"endobj" {
            return Err(Invalid);
        }
        s.space();
        if s.pos != raw.len() {
            return Err(Invalid);
        }
        Ok(Self {
            raw,
            fields,
            end,
            stream: terminator == b"stream",
        })
    }
    fn get(&self, key: &[u8]) -> Result<&'a [u8]> {
        Ok(&self.raw[self.fields.get(key).ok_or(Invalid)?.clone()])
    }
    fn reference(&self, key: &[u8]) -> Result<usize> {
        Scan::new(self.get(key)?).reference()
    }
    fn allow(&self, keys: &[&[u8]]) -> Result<()> {
        if self.fields.keys().any(|k| !keys.contains(k)) {
            return Err(Unsupported);
        }
        Ok(())
    }
    fn validate_geometry(&self, parent: &Self) -> Result<()> {
        fn scalar(value: &[u8]) -> Result<f64> {
            let value = std::str::from_utf8(value)
                .map_err(|_| Invalid)?
                .parse::<f64>()
                .map_err(|_| Invalid)?;
            if !value.is_finite() || value.abs() > 100_000.0 {
                return Err(Limit);
            }
            Ok(value)
        }
        let unit = self.get(b"/UserUnit").map_or(Ok(1.0), scalar)?;
        if !(1.0..=10.0).contains(&unit) {
            return Err(Unsupported);
        }
        let inherited = |key: &[u8]| self.get(key).or_else(|_| parent.get(key));
        let media = inherited(b"/MediaBox")?;
        for rect in [media, inherited(b"/CropBox").unwrap_or(media)] {
            let mut s = Scan::new(rect);
            s.expect(b"[")?;
            let mut points = [0.0; 4];
            for v in &mut points {
                *v = scalar(s.token()?)?;
            }
            s.expect(b"]")?;
            for axis in 0..2 {
                let length = (points[axis + 2] - points[axis]) * unit;
                if !(1.0..=14_400.0).contains(&length) {
                    return Err(Limit);
                }
            }
        }
        Ok(())
    }

    fn validate_contents(&self, objects: &[Self]) -> Result<()> {
        let Ok(value) = self.get(b"/Contents") else {
            return Ok(());
        };
        let mut refs = Scan::new(value);
        let array = value.starts_with(b"[");
        if array {
            refs.expect(b"[")?;
        }
        loop {
            refs.space();
            if array && refs.data.get(refs.pos) == Some(&b']') {
                return Ok(());
            }
            let id = refs.reference()?;
            let object = objects.get(id.wrapping_sub(1)).ok_or(Invalid)?;
            if !object.stream {
                return Err(Invalid);
            }
            object.allow(&[b"/Length", b"/Filter", b"/DecodeParms"])?;
            if !array {
                return Ok(());
            }
        }
    }

    fn rotation(&self, inherited: usize) -> Result<usize> {
        if !self.fields.contains_key(&b"/Rotate"[..]) {
            return Ok(inherited);
        }
        match number(self.get(b"/Rotate")?)? {
            n @ (0 | 90 | 180 | 270) => Ok(n),
            _ => Err(Unsupported),
        }
    }
    fn write(&self, out: &mut Vec<u8>, changes: &[(&[u8], String)]) {
        let mut patches: Vec<(Range<usize>, String)> = changes
            .iter()
            .map(|(key, value)| match self.fields.get(key) {
                Some(r) => (r.clone(), value.clone()),
                None => (self.end..self.end, format!(" /Rotate {value} ")),
            })
            .collect();
        patches.sort_by_key(|p| p.0.start);
        let mut pos = 0;
        for (r, value) in patches {
            out.extend_from_slice(&self.raw[pos..r.start]);
            out.extend_from_slice(value.as_bytes());
            pos = r.end;
        }
        out.extend_from_slice(&self.raw[pos..]);
    }
}

pub struct Document<'a> {
    header: &'a [u8],
    objects: Vec<Object<'a>>,
    trailer: &'a [u8],
    tree: usize,
    pages: Vec<(usize, usize)>,
}

impl<'a> Document<'a> {
    pub fn open(bytes: &'a [u8]) -> Result<Self> {
        if bytes.len() > MAX_BYTES {
            return Err(Limit);
        }
        if !bytes.starts_with(b"%PDF-1.")
            || !matches!(bytes.get(7), Some(b'0'..=b'7'))
            || !matches!(bytes.get(8), Some(b'\n' | b'\r'))
        {
            return Err(Invalid);
        }
        let start = bytes
            .windows(9)
            .rposition(|w| w == b"startxref")
            .ok_or(Invalid)?;
        let mut footer = Scan::new(&bytes[start + 9..]);
        let offset = footer.number()?;
        footer.space();
        if footer.data[footer.pos..].trim_ascii() != b"%%EOF" {
            return Err(Invalid);
        }
        let mut x = Scan::new(bytes.get(offset..start).ok_or(Invalid)?);
        if !x.data.starts_with(b"xref") {
            return Err(Unsupported);
        }
        x.expect(b"xref")?;
        x.expect(b"0")?;
        let size = x.number()?;
        if !(4..=10000).contains(&size) {
            return Err(Limit);
        }
        x.expect(b"0000000000")?;
        x.expect(b"65535")?;
        x.expect(b"f")?;
        let mut offsets = Vec::with_capacity(size);
        for _ in 1..size {
            offsets.push(x.number()?);
            x.expect(b"00000")?;
            x.expect(b"n")?;
        }
        offsets.push(offset);
        let trailer = &x.data[x.pos..];
        x.expect(b"trailer")?;
        let fields = x.dict()?;
        x.space();
        if x.pos != x.data.len()
            || fields
                .keys()
                .any(|k| !matches!(*k, b"/Root" | b"/Size" | b"/ID" | b"/Info"))
        {
            return Err(Unsupported);
        }
        let field = |key: &[u8]| fields.get(key).map(|r| &x.data[r.clone()]).ok_or(Invalid);
        if number(field(b"/Size")?)? != size {
            return Err(Invalid);
        }
        let root = Scan::new(field(b"/Root")?).reference()?;
        let header = bytes.get(..offsets[0]).ok_or(Invalid)?;
        if header.len() > 1024
            || header
                .split(|b| *b == b'\n' || *b == b'\r')
                .any(|line| !line.is_empty() && !line.starts_with(b"%"))
        {
            return Err(Unsupported);
        }
        let mut fields_left = 100_000usize;
        let objects = offsets
            .windows(2)
            .enumerate()
            .map(|(i, w)| {
                let obj = Object::parse(bytes.get(w[0]..w[1]).ok_or(Unsupported)?, i + 1)?;
                fields_left = fields_left.checked_sub(obj.fields.len()).ok_or(Limit)?;
                Ok(obj)
            })
            .collect::<Result<Vec<_>>>()?;
        let object = |id: usize| objects.get(id.wrapping_sub(1)).ok_or(Invalid);
        let catalog = object(root)?;
        if catalog.get(b"/Type")? != b"/Catalog" {
            return Err(Invalid);
        }
        catalog.allow(&[b"/Type", b"/Pages", b"/Metadata", b"/Lang", b"/Version"])?;
        let tree = catalog.reference(b"/Pages")?;
        let node = object(tree)?;
        if node.get(b"/Type")? != b"/Pages" {
            return Err(Invalid);
        }
        node.allow(&[
            b"/Type",
            b"/Count",
            b"/Kids",
            b"/Rotate",
            b"/Resources",
            b"/MediaBox",
            b"/CropBox",
        ])?;
        let count = number(node.get(b"/Count")?)?;
        if !(1..=MAX_PAGES).contains(&count) {
            return Err(Limit);
        }
        let mut kids = Scan::new(node.get(b"/Kids")?);
        kids.expect(b"[")?;
        let mut seen = BTreeSet::new();
        let mut pages = Vec::with_capacity(count);
        for _ in 0..count {
            let id = kids.reference()?;
            let page = object(id)?;
            if !seen.insert(id)
                || page.get(b"/Type")? != b"/Page"
                || page.reference(b"/Parent")? != tree
            {
                return Err(Unsupported);
            }
            page.allow(&[
                b"/Type",
                b"/Parent",
                b"/Resources",
                b"/MediaBox",
                b"/CropBox",
                b"/Rotate",
                b"/Contents",
                b"/UserUnit",
                b"/BleedBox",
                b"/TrimBox",
                b"/ArtBox",
                b"/Group",
                b"/Metadata",
            ])?;
            page.validate_geometry(node)?;
            page.validate_contents(&objects)?;
            pages.push((id, page.rotation(node.rotation(0)?)?));
        }
        kids.expect(b"]")?;
        Ok(Self {
            header,
            objects,
            trailer,
            tree,
            pages,
        })
    }
    pub fn rotations(&self) -> Vec<usize> {
        self.pages.iter().map(|p| p.1).collect()
    }

    /// Zero-based source index and clockwise delta, in output order.
    pub fn compose(&self, plan: &[(usize, usize)]) -> Result<Vec<u8>> {
        if plan.is_empty() || plan.len() > self.pages.len() {
            return Err(InvalidPlan);
        }
        let mut selected = Vec::new();
        let mut seen = BTreeSet::new();
        let mut kids = String::from("[");
        for &(index, delta) in plan {
            let &(id, base) = self.pages.get(index).ok_or(InvalidPlan)?;
            if !matches!(delta, 0 | 90 | 180 | 270) || !seen.insert(id) {
                return Err(InvalidPlan);
            }
            selected.push((id, (base + delta) % 360));
            kids.push_str(&format!(" {id} 0 R"));
        }
        kids.push_str(" ]");
        let mut out = self.header.to_vec();
        let mut table = format!("xref\n0 {}\n0000000000 65535 f \n", self.objects.len() + 1);
        for (i, obj) in self.objects.iter().enumerate() {
            table.push_str(&format!("{:010} 00000 n \n", out.len()));
            let id = i + 1;
            if id == self.tree {
                obj.write(
                    &mut out,
                    &[
                        (b"/Kids", kids.clone()),
                        (b"/Count", selected.len().to_string()),
                    ],
                );
            } else if let Some((_, angle)) = selected.iter().find(|p| p.0 == id) {
                obj.write(&mut out, &[(b"/Rotate", angle.to_string())]);
            } else {
                out.extend_from_slice(obj.raw);
            }
        }
        let offset = out.len();
        out.extend_from_slice(table.as_bytes());
        out.extend_from_slice(self.trailer.trim_ascii_start());
        out.extend_from_slice(format!("startxref\n{offset}\n%%EOF\n").as_bytes());
        if Document::open(&out)?.pages != selected {
            return Err(Integrity);
        }
        Ok(out)
    }
}
