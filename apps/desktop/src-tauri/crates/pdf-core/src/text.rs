//! Intentionally narrow content-stream grammar. Only an initial isolated Tj
//! in a raw, single stream using an unmodified Standard 14 Helvetica resource.
//! No decompression, replacement by coordinates or global search-and-replace.
use super::{
    editing::{bounds, text_epilogue, text_prologue},
    relations::get,
    *,
};
use mupdf::Buffer;

#[derive(Clone, Debug)]
pub struct Span {
    pub text: String,
    pub rect: [f32; 4],
    start: usize,
}

fn content_stream(contents: &PdfObject) -> Result<PdfObject> {
    if contents.is_array()? {
        // Text insertion preserves the original, isolated source stream.
        // Other multi-stream source layouts stay outside the supported grammar.
        if contents.len()? >= 4 && text_prologue(contents)? && text_epilogue(contents, 2)? {
            return contents.get_array(1)?.ok_or(Error::Unsupported);
        }
        return Err(Error::Unsupported);
    }
    Ok(contents.try_clone()?)
}

fn content(page: &PdfObject) -> Result<Vec<u8>> {
    let stream = content_stream(&get(page, "Contents")?)?;
    if !stream.is_stream()?
        || stream.dict_len()? != 1
        || has(&stream, "Filter")?
        || has(&stream, "F")?
        || get(&stream, "Length")?.as_int()? > 65536
    {
        return Err(Error::Unsupported);
    }
    Ok(stream.read_raw_stream()?)
}

fn width(text: &str) -> Result<u32> {
    // Helvetica AFM widths in thousandths of an em for the admitted alphabet.
    if text.is_empty() || text.len() > 128 {
        return Err(Error::Unsupported);
    }
    text.bytes()
        .map(|b| {
            Ok(match b {
                b'A' | b'B' | b'E' | b'K' | b'P' | b'S' | b'V' | b'X' | b'Y' => 667,
                b'C' | b'D' | b'H' | b'N' | b'R' | b'U' => 722,
                b'F' | b'T' | b'Z' => 611,
                b'G' | b'O' | b'Q' => 778,
                b'I' | b' ' => 278,
                b'J' => 500,
                b'L' | b'0'..=b'9' => 556,
                b'M' => 833,
                b'W' => 944,
                _ => return Err(Error::Unsupported),
            })
        })
        .sum()
}
pub(super) fn span(page: &PdfObject) -> Result<Span> {
    let resources = page
        .get_dict_inheritable("Resources")?
        .ok_or(Error::Unsupported)?;
    let font = get(&get(&resources, "Font")?, "F1")?;
    if get(&font, "Subtype")?.as_name()? != b"Type1"
        || get(&font, "BaseFont")?.as_name()? != b"Helvetica"
        || font.dict_len()? != 3
        || get(&font, "Type")?.as_name()? != b"Font"
    {
        return Err(Error::Unsupported);
    }
    let bytes = content(page)?;
    let first = std::str::from_utf8(bytes.split(|b| *b == b'\n').next().unwrap_or_default())
        .map_err(|_| Error::Unsupported)?;
    let (header, tail) = first.split_once('(').ok_or(Error::Unsupported)?;
    let parts = header.split(' ').collect::<Vec<_>>();
    let ["BT", "/F1", size, "Tf", x, y, "Td", ""] = parts.as_slice() else {
        return Err(Error::Unsupported);
    };
    let number = |v: &str| {
        v.parse::<u16>()
            .map(f32::from)
            .map_err(|_| Error::Unsupported)
    };
    let (x, y, size) = (number(x)?, number(y)?, number(size)?);
    let text = tail.strip_suffix(") Tj ET").ok_or(Error::Unsupported)?;
    let [l, b, r, t] = bounds(page)?;
    let rect = [
        x,
        y - size * 0.22,
        x + width(text)? as f32 * size / 1000.,
        y + size * 0.8,
    ];
    if !(4.0..=96.).contains(&size) || x < l || rect[1] < b || rect[2] > r || rect[3] > t {
        return Err(Error::Unsupported);
    }
    Ok(Span {
        text: text.into(),
        rect,
        start: header.len() + 1,
    })
}
pub(super) fn replace(
    doc: &mut PdfDocument,
    page: &mut PdfObject,
    original: &str,
    value: &str,
) -> Result<()> {
    let target = span(page)?;
    if original != target.text {
        return Err(Error::InvalidPlan);
    }
    if width(value)? > width(original)? {
        return Err(Error::Overflow);
    }
    let mut bytes = content(page)?;
    bytes.splice(target.start..target.start + original.len(), value.bytes());
    let stream = doc.add_stream(&Buffer::from_bytes(&bytes)?, None, false)?;
    let contents = get(page, "Contents")?;
    if contents.is_array()? {
        let mut contents = contents.copy_array()?;
        contents.array_put(1, stream)?;
        page.dict_put("Contents", contents)?;
    } else {
        page.dict_put("Contents", stream)?;
    }
    Ok(())
}
