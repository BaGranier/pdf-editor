//! Conversion of immutable sources only. No actions, OCR, remote references
//! or reconstruction of tables/fonts from positioned glyphs.
use super::{archive::Archive, *};
use mupdf::Image;
use std::fmt::Write;

pub struct Conversion {
    pub bytes: Vec<u8>,
    pub extension: &'static str,
    pub pages: usize,
}

fn escape(text: &str) -> String {
    text.chars()
        .filter(|&c| {
            matches!(c, '\n' | '\r' | '\t') || c >= ' ' && c != '\u{fffe}' && c != '\u{ffff}'
        })
        .collect::<String>()
        .replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
}

const REL_NS: &str = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";

fn visual_page(
    body: &mut String,
    number: usize,
    width: f32,
    height: f32,
    last: bool,
) -> Result<()> {
    // Word supports page sizes up to 22 inches. Reserve 1 pt for the baseline.
    let w = (width * 20.).round() as u32;
    let h = (height * 20.).round() as u32;
    if !(720..=31680).contains(&w) || !(720..=31680).contains(&h) {
        return Err(Error::Unsupported);
    }
    let cx = w * 635;
    let cy = (h - 20) * 635;
    let section = format!(
        r#"<w:sectPr><w:pgSz w:w="{w}" w:h="{h}"/><w:pgMar w:top="0" w:right="0" w:bottom="0" w:left="0" w:header="0" w:footer="0" w:gutter="0"/></w:sectPr>"#
    );
    let end = if last { "" } else { &section };
    write!(body, r#"<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="{h}" w:lineRule="exact"/>{end}</w:pPr>
<w:r><w:drawing><wp:inline><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{number}" name="Page {number}"/>
<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
<pic:pic><pic:nvPicPr><pic:cNvPr id="{number}" name="Page {number}"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip r:embed="rId{number}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>
</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"#).unwrap();
    if last {
        body.push_str(&section);
    }
    Ok(())
}

fn docx(mut zip: Archive, body: &str, images: usize) -> Result<Vec<u8>> {
    if images > 0 {
        let mut rels = String::from(
            r#"<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">"#,
        );
        for n in 1..=images {
            write!(
                rels,
                r#"<Relationship Id="rId{n}" Type="{REL_NS}/image" Target="media/page{n}.png"/>"#
            )
            .unwrap();
        }
        rels.push_str("</Relationships>");
        zip.push("word/_rels/document.xml.rels", rels.as_bytes())?;
    }
    zip.push("[Content_Types].xml", br#"<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="png" ContentType="image/png"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>"#)?;
    zip.push("_rels/.rels", br#"<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>"#)?;
    zip.push("word/document.xml", format!(r#"<w:document xmlns:r="{REL_NS}" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>"#).as_bytes())?;
    Ok(zip.finish())
}

impl Document {
    pub fn convert(
        &self,
        format: &str,
        indices: &[usize],
        payloads: &[&[u8]],
        dpi: u16,
    ) -> Result<Conversion> {
        if matches!(self.access, Access::Protected | Access::ReadOnly) {
            return Err(Error::Protected);
        }
        if indices.is_empty()
            || indices.len() > self.pages.len()
            || indices.len() != payloads.len()
            || indices.iter().any(|&i| i >= self.pages.len())
            || indices.iter().collect::<BTreeSet<_>>().len() != indices.len()
        {
            return Err(Error::InvalidPlan);
        }
        if payloads.iter().map(|p| p.len()).sum::<usize>() > MAX_BYTES {
            return Err(Error::Limit);
        }
        let pages = indices.len();
        let extension = match format {
            "txt" => "txt",
            "html" => "html",
            "docx" => "docx",
            "visual" if dpi == 150 => "docx",
            "png" | "jpeg" if matches!(dpi, 96 | 150 | 300) => {
                if pages == 1 {
                    if format == "png" {
                        "png"
                    } else {
                        "jpg"
                    }
                } else {
                    "zip"
                }
            }
            _ => return Err(Error::Unsupported),
        };
        let mut body = String::new();
        let mut zip = Archive::default();
        if format == "html" {
            body.push_str("<!doctype html><html lang=\"fr\"><meta charset=\"utf-8\"><title>Conversion PDF</title><body>");
        }
        for (i, (&index, &data)) in indices.iter().zip(payloads).enumerate() {
            if matches!(format, "png" | "jpeg" | "visual") {
                let png = format != "jpeg";
                if (png
                    && (!data.starts_with(b"\x89PNG\r\n\x1a\n")
                        || !data.ends_with(b"IEND\xaeB`\x82")))
                    || (!png
                        && (!data.starts_with(b"\xff\xd8\xff") || !data.ends_with(b"\xff\xd9")))
                {
                    return Err(Error::InvalidPlan);
                }
                let image = Image::from_bytes(data)?;
                let width = image.width();
                let height = image.height();
                let bounds = self.document.load_page(index as i32)?.bounds()?;
                let scale = dpi as f32 / 72.;
                if !(1..=8192).contains(&width)
                    || !(1..=8192).contains(&height)
                    || width * height > 16777216
                    || (width as f32 - bounds.width() * scale).abs() > 1.01
                    || (height as f32 - bounds.height() * scale).abs() > 1.01
                {
                    return Err(Error::InvalidPlan);
                }
                image.to_pixmap()?;
                if !self.document.can_be_saved_incrementally() {
                    return Err(Error::Integrity);
                }
                if format == "visual" {
                    let n = i + 1;
                    visual_page(&mut body, n, bounds.width(), bounds.height(), n == pages)?;
                    zip.push(&format!("word/media/page{n}.png"), data)?;
                    continue;
                }
                if pages == 1 {
                    return Ok(Conversion {
                        bytes: data.to_vec(),
                        extension,
                        pages,
                    });
                }
                let suffix = if png { "png" } else { "jpg" };
                zip.push(&format!("page-{:04}.{suffix}", index + 1), data)?;
                continue;
            }
            let text = std::str::from_utf8(data).map_err(|_| Error::InvalidPlan)?;
            let text = text.trim();
            if text.is_empty() {
                return Err(Error::Unsupported);
            }
            if text.len() > MAX_BYTES / 6 {
                return Err(Error::Limit);
            }
            let n = i + 1;
            match format {
                "txt" => {
                    if i > 0 {
                        body.push('\n');
                    }
                    writeln!(body, "--- Page {n} ---\n\n{text}").unwrap();
                }
                "html" => writeln!(
                    body,
                    "<section data-page=\"{n}\"><h2>Page {n}</h2><pre>{}</pre></section>",
                    escape(text)
                )
                .unwrap(),
                "docx" => {
                    if i > 0 {
                        body.push_str(r#"<w:p><w:r><w:br w:type="page"/></w:r></w:p>"#);
                    }
                    for line in text.lines() {
                        if body.len() + line.len() * 6 + 128 > MAX_BYTES {
                            return Err(Error::Limit);
                        }
                        writeln!(
                            body,
                            r#"<w:p><w:r><w:t xml:space="preserve">{}</w:t></w:r></w:p>"#,
                            escape(line)
                        )
                        .unwrap();
                    }
                }
                _ => return Err(Error::Unsupported),
            }
            if body.len() + 32 > MAX_BYTES {
                return Err(Error::Limit);
            }
        }
        if !self.document.can_be_saved_incrementally() {
            return Err(Error::Integrity);
        }
        let bytes = match format {
            "png" | "jpeg" => zip.finish(),
            "docx" => docx(zip, &body, 0)?,
            "visual" => docx(zip, &body, pages)?,
            "html" => {
                body.push_str("</body></html>");
                body.into_bytes()
            }
            _ => body.into_bytes(),
        };
        Ok(Conversion {
            bytes,
            extension,
            pages,
        })
    }
}
