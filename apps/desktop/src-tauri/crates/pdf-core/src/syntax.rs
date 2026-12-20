//! Bounded scanner for classic PDF dictionaries. Stream bytes are never tokenized.
//! No repair, escaped names, indirect lengths, object streams or incremental updates.
use super::{Error::*, Result};
use std::collections::BTreeMap;
use std::ops::Range;

pub type Dict<'a> = BTreeMap<&'a [u8], Range<usize>>;

pub struct Scan<'a> {
    pub data: &'a [u8],
    pub pos: usize,
    left: usize,
}

impl<'a> Scan<'a> {
    pub fn new(data: &'a [u8]) -> Self {
        Self {
            data,
            pos: 0,
            left: 65536,
        }
    }
    pub fn space(&mut self) {
        while self.data.get(self.pos).is_some_and(u8::is_ascii_whitespace) {
            self.pos += 1;
        }
    }
    pub fn token(&mut self) -> Result<&'a [u8]> {
        self.left = self.left.checked_sub(1).ok_or(Limit)?;
        self.space();
        let start = self.pos;
        let byte = *self.data.get(start).ok_or(Invalid)?;
        self.pos += 1;
        match byte {
            b'[' | b']' => (),
            b'<' | b'>' if self.data.get(self.pos) == Some(&byte) => self.pos += 1,
            b'<' => loop {
                let b = *self.data.get(self.pos).ok_or(Invalid)?;
                self.pos += 1;
                if b == b'>' {
                    break;
                }
                if !b.is_ascii_hexdigit() && !b.is_ascii_whitespace() {
                    return Err(Invalid);
                }
            },
            b'(' => {
                let mut depth = 1;
                while depth > 0 {
                    match self.data.get(self.pos).ok_or(Invalid)? {
                        b'\\' => self.pos += 1,
                        b'(' => depth += 1,
                        b')' => depth -= 1,
                        _ => (),
                    }
                    self.pos += 1;
                }
            }
            b'%' | b')' | b'>' => return Err(Unsupported),
            _ => {
                while let Some(b) = self.data.get(self.pos) {
                    if b.is_ascii_whitespace() || b"()<>[]{}/%".contains(b) {
                        break;
                    }
                    if !(33..=126).contains(b) || *b == b'#' {
                        return Err(Unsupported);
                    }
                    self.pos += 1;
                }
            }
        }
        let t = &self.data[start..self.pos];
        match t {
            b"/Encrypt" | b"/Sig" | b"/ByteRange" | b"/Perms" | b"/DocMDP" => Err(Protected),
            b"/AcroForm" | b"/Annots" | b"/Widget" | b"/Outlines" | b"/StructTreeRoot"
            | b"/XRefStm" | b"/ObjStm" | b"/Prev" | b"/Linearized" | b"/JavaScript"
            | b"/OpenAction" | b"/AA" => Err(Unsupported),
            _ => Ok(t),
        }
    }
    pub fn expect(&mut self, value: &[u8]) -> Result<()> {
        if self.token()? != value {
            return Err(Invalid);
        }
        Ok(())
    }
    pub fn number(&mut self) -> Result<usize> {
        number(self.token()?)
    }
    pub fn reference(&mut self) -> Result<usize> {
        let id = self.number()?;
        self.expect(b"0")?;
        self.expect(b"R")?;
        Ok(id)
    }
    pub fn dict(&mut self) -> Result<Dict<'a>> {
        self.expect(b"<<")?;
        self.entries(0)
    }
    fn entries(&mut self, depth: usize) -> Result<Dict<'a>> {
        let mut fields = Dict::new();
        loop {
            let key = self.token()?;
            if key == b">>" {
                return Ok(fields);
            }
            if !key.starts_with(b"/") || key.len() > 128 {
                return Err(Invalid);
            }
            self.space();
            let start = self.pos;
            self.value(depth + 1)?;
            if fields.insert(key, start..self.pos).is_some() {
                return Err(Invalid);
            }
        }
    }
    fn value(&mut self, depth: usize) -> Result<()> {
        if depth > 32 {
            return Err(Limit);
        }
        match self.token()? {
            b"<<" => {
                self.entries(depth)?;
            }
            b"[" => loop {
                self.space();
                if self.data.get(self.pos) == Some(&b']') {
                    self.pos += 1;
                    break;
                }
                self.value(depth + 1)?;
            },
            b"true" | b"false" | b"null" => (),
            t if matches!(t.first(), Some(b'/' | b'(' | b'<')) => (),
            t if t.iter().all(|b| b.is_ascii_digit()) => {
                let end = self.pos;
                // Look ahead only for a generation and R. Never consume a following string.
                self.space();
                if self.data.get(self.pos) == Some(&b'0') && self.token()? == b"0" {
                    self.space();
                    if self.data.get(self.pos) == Some(&b'R') {
                        return self.expect(b"R");
                    }
                }
                self.pos = end;
            }
            t if t.iter().all(|b| b.is_ascii_digit() || b"+-.".contains(b)) => (),
            _ => return Err(Invalid),
        }
        Ok(())
    }
}

pub fn number(data: &[u8]) -> Result<usize> {
    std::str::from_utf8(data)
        .ok()
        .and_then(|s| s.parse().ok())
        .ok_or(Invalid)
}
