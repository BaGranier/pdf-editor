//! Single-line, passive AcroForms. A radio group must belong to one page.
//! Never invoke a widget action or overwrite a shared appearance stream.
use super::{
    editing::{appearance, ascii, literal, rect},
    relations::get,
    *,
};

#[derive(Debug, Clone)]
pub struct Field {
    pub name: String,
    pub kind: &'static str,
    pub value: String,
    pub options: Vec<String>,
    pub read_only: bool,
    pub rect: [f32; 4],
    pub widgets: Vec<[f32; 4]>,
}

fn string(obj: &PdfObject) -> Result<String> {
    let v = if obj.is_name()? {
        obj.as_name()?
    } else if obj.is_string()? {
        obj.as_bytes()?
    } else {
        return Err(Error::Unsupported);
    };
    let s = String::from_utf8(v).map_err(|_| Error::Unsupported)?;
    if !ascii(&s) {
        return Err(Error::Unsupported);
    }
    Ok(s)
}
fn integer(obj: &PdfObject, key: &str) -> Result<i32> {
    match obj.get_dict(key)? {
        None => Ok(0),
        Some(v) if v.is_int()? => Ok(v.as_int()?),
        _ => Err(Error::Unsupported),
    }
}
fn button(widget: &PdfObject) -> Result<String> {
    let states = get(&get(widget, "AP")?, "N")?;
    if states.dict_len()? != 2 || !get(&states, "Off")?.is_stream()? {
        return Err(Error::Unsupported);
    }
    for entry in states.dict_iter()? {
        let (key, value) = entry?;
        let name = string(&key)?;
        if name != "Off" && value.is_stream()? && !name.is_empty() {
            return Ok(name);
        }
    }
    Err(Error::Unsupported)
}
fn describe(widget: &PdfObject, field: &PdfObject) -> Result<Field> {
    let name = string(&get(field, "T")?)?;
    if name.is_empty() {
        return Err(Error::Unsupported);
    }
    let flags = integer(field, "Ff")?;
    let r = rect(&get(widget, "Rect")?)?;
    let value = field
        .get_dict("V")?
        .as_ref()
        .map(string)
        .transpose()?
        .unwrap_or_default();
    let mut options = Vec::new();
    let mut widgets = Vec::new();
    let mut locked = flags & 1 != 0 || integer(widget, "F")? & (1 | 2 | 32 | 64 | 128 | 512) != 0;
    for key in ["MK", "AA", "A", "RV", "MaxLen", "TI", "OptScripts"] {
        locked |= has(widget, key)? || has(field, key)?;
    }
    let kind = match get(field, "FT")?.as_name()?.as_slice() {
        b"Tx" if flags & !7 == 0 => "text",
        b"Ch" if flags & !(7 | 131072) == 0 => {
            let opt = get(field, "Opt")?;
            if opt.len()? > 100 {
                return Err(Error::Limit);
            }
            for option in opt.array_iter()? {
                let v = string(&option?)?;
                if options.contains(&v) || v.is_empty() {
                    return Err(Error::Unsupported);
                }
                options.push(v);
            }
            if flags & 131072 != 0 {
                "combo"
            } else {
                "list"
            }
        }
        b"Btn" if flags & !(7 | 16384 | 32768) == 0 => {
            if flags & 32768 != 0 {
                let kids = get(field, "Kids")?;
                if kids.len()? > 100 {
                    return Err(Error::Limit);
                }
                for child in kids.array_iter()? {
                    let child = child?;
                    if integer(&child, "F")? & (1 | 2 | 32 | 64 | 128 | 512) != 0
                        || has(&child, "Ff")?
                    {
                        locked = true
                    }
                    widgets.push(rect(&get(&child, "Rect")?)?);
                    let on = button(&child)?;
                    if string(&get(&child, "AS")?)? != (if on == value { &on } else { "Off" })
                        || options.contains(&on)
                    {
                        return Err(Error::Unsupported);
                    }
                    options.push(on);
                }
                "radio"
            } else {
                if has(field, "Kids")? {
                    return Err(Error::Unsupported);
                }
                options = vec!["Off".into(), button(widget)?];
                "checkbox"
            }
        }
        _ => return Err(Error::Unsupported),
    };
    if kind == "checkbox" && (string(&get(widget, "AS")?)? != value || !options.contains(&value)) {
        return Err(Error::Unsupported);
    }
    if matches!(kind, "text" | "combo" | "list") {
        let ap = get(widget, "AP")?;
        locked |= ap.dict_len()? != 1 || !get(&ap, "N")?.is_stream()? || integer(field, "Q")? != 0;
    }
    if field.as_indirect()? != widget.as_indirect()? && has(widget, "Ff")? {
        locked = true
    }
    Ok(Field {
        name,
        kind,
        value,
        options,
        read_only: locked,
        rect: r,
        widgets,
    })
}

fn visit(
    page: &PdfObject,
    mut cb: impl FnMut(Field, PdfObject, PdfObject) -> Result<()>,
) -> Result<()> {
    let Some(list) = page.get_dict("Annots")? else {
        return Ok(());
    };
    let mut seen = BTreeSet::new();
    for a in list.array_iter()? {
        let widget = a?;
        if get(&widget, "Subtype")?.as_name()? != b"Widget" {
            continue;
        }
        let field = match widget.get_dict("Parent")? {
            Some(p) => p,
            None => widget.try_clone()?,
        };
        if !seen.insert(field.as_indirect()?) {
            continue;
        }
        if let Ok(info) = describe(&widget, &field) {
            cb(info, widget, field)?;
        }
    }
    Ok(())
}

pub(super) fn fields(page: &PdfObject) -> Result<Vec<Field>> {
    let mut out = Vec::new();
    visit(page, |f, _, _| {
        if out.len() >= 64 {
            return Err(Error::Limit);
        }
        out.push(f);
        Ok(())
    })?;
    Ok(out)
}

pub(super) fn set(doc: &mut PdfDocument, page: &PdfObject, name: &str, value: &str) -> Result<()> {
    let mut found = false;
    visit(page, |info, mut widget, mut field| {
        if info.name != name {
            return Ok(());
        }
        if found
            || info.read_only
            || !ascii(value)
            || (value.trim().is_empty() && integer(&field, "Ff")? & 2 != 0)
            || (info.kind != "text" && !info.options.iter().any(|o| o == value))
        {
            return Err(Error::Unsupported);
        }
        found = true;
        match info.kind {
            "radio" | "checkbox" => {
                if info.kind == "radio" {
                    for child in get(&field, "Kids")?.array_iter()? {
                        let mut child = child?;
                        let state = if button(&child)? == value {
                            value
                        } else {
                            "Off"
                        };
                        child.dict_put("AS", doc.new_name(state)?)?;
                    }
                } else {
                    widget.dict_put("AS", doc.new_name(value)?)?;
                }
                field.dict_put("V", doc.new_name(value)?)?;
            }
            _ => {
                let [x, y, r, t] = info.rect;
                let (w, h) = (r - x, t - y);
                if !(10.0..=14400.).contains(&w) || !(10.0..=14400.).contains(&h) {
                    return Err(Error::Unsupported);
                }
                let size = 12f32.min(h * 0.65);
                let mut paint = String::new();
                let mut line = |v: &str, top: f32, selected: bool| -> Result<()> {
                    if size * 0.6 * v.len() as f32 + 6. > w || top - size * 1.25 < 0. {
                        return Err(Error::Overflow);
                    }
                    if selected {
                        paint += &format!(
                            "0.8 0.9 1 rg 0 {} {w} {} re f ",
                            top - size * 1.25,
                            size * 1.25
                        );
                    }
                    paint += &format!(
                        "0 g BT /F0 {size} Tf 3 {} Td ({}) Tj ET\n",
                        top - size,
                        literal(v)
                    );
                    Ok(())
                };
                if info.kind == "list" {
                    for (i, v) in info.options.iter().enumerate() {
                        line(v, h - i as f32 * size * 1.25, v == value)?;
                    }
                } else {
                    line(value, (h + size * 1.25) / 2., false)?;
                }
                if let Some(i) = info.options.iter().position(|v| v == value) {
                    field.dict_put("I", doc.new_object_from_str(&format!("[{i}]"))?)?;
                }
                field.dict_put("V", doc.new_string(value)?)?;
                widget.dict_put("AP", appearance(doc, w, h, 1., &paint)?)?;
            }
        }
        Ok(())
    })?;
    if !found {
        return Err(Error::Unsupported);
    }
    Ok(())
}

// Called only after relations::inspect qualified the full passive graph.
// A field is either a merged widget or the sole owner of its widget kids.
// Refuse shadowed flags rather than guessing which reader wins.
pub(super) fn lock_targets(doc: &PdfDocument) -> Result<Vec<(PdfObject, i32)>> {
    let list = get(&get(&doc.catalog()?, "AcroForm")?, "Fields")?;
    if list.len()? == 0 || list.len()? > 256 {
        return Err(Error::Unsupported);
    }
    let mut targets = Vec::new();
    for field in list.array_iter()? {
        let field = field?;
        let flags = integer(&field, "Ff")?;
        let allowed = match get(&field, "FT")?.as_name()?.as_slice() {
            b"Tx" => 7 | 4096, // passive multiline can be locked without editing it
            b"Btn" => 7 | 16384 | 32768,
            b"Ch" => 7 | 131072,
            _ => return Err(Error::Unsupported),
        };
        if flags & !allowed != 0 {
            return Err(Error::Unsupported);
        }
        if let Some(kids) = field.get_dict("Kids")? {
            for kid in kids.array_iter()? {
                let kid = kid?;
                if has(&kid, "Ff")? || has(&kid, "V")? {
                    return Err(Error::Unsupported);
                }
            }
        }
        targets.push((field, flags));
    }
    Ok(targets)
}

pub(super) fn flags(doc: &PdfDocument) -> Result<Vec<(i32, i32)>> {
    lock_targets(doc)?
        .into_iter()
        .map(|(field, flags)| Ok((field.as_indirect()?, flags)))
        .collect()
}
