//! Binary IPC: LE u32 JSON size, UTF-8 metadata, then one payload per page.
//! PDF.js provides glyphs or canvas encodings using its local font assets.
//! The WebView never provides a path, archive member name or executable markup.
use super::*;
use std::io::Write;
use tauri::ipc::{InvokeBody, Request};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Metadata {
    id: String,
    format: String,
    name: String,
    indices: Vec<usize>,
    sizes: Vec<usize>,
    dpi: u16,
}

fn split(frame: &[u8]) -> Result<(Metadata, Vec<&[u8]>)> {
    let (size, rest) = frame.split_at_checked(4).ok_or("ProtocolError")?;
    let size = u32::from_le_bytes(size.try_into().map_err(|_| "ProtocolError")?) as usize;
    if size > 1024 * 1024 || frame.len() > MAX_BYTES {
        return Err("ResourceLimit");
    }
    let (json, mut data) = rest.split_at_checked(size).ok_or("ProtocolError")?;
    let meta: Metadata = serde_json::from_slice(json).map_err(|_| "ProtocolError")?;
    if meta.sizes.len() > MAX_PAGES || meta.sizes.len() != meta.indices.len() {
        return Err("ProtocolError");
    }
    let mut pages = Vec::new();
    for &len in &meta.sizes {
        let (page, tail) = data.split_at_checked(len).ok_or("ProtocolError")?;
        pages.push(page);
        data = tail;
    }
    if !data.is_empty() {
        return Err("ProtocolError");
    }
    Ok((meta, pages))
}

fn valid_name(name: &str, extension: &str) -> bool {
    name.len() <= 255
        && name.rsplit_once('.').is_some_and(|(stem, suffix)| {
            suffix.eq_ignore_ascii_case(extension) && valid_pdf_suggestion(&format!("{stem}.pdf"))
        })
}

#[tauri::command]
pub(super) async fn native_convert(
    window: WebviewWindow,
    state: State<'_, Store>,
    request: Request<'_>,
) -> Result<usize> {
    caller(&window)?;
    let InvokeBody::Raw(frame) = request.body() else {
        return Err("ProtocolError");
    };
    if frame.len() > MAX_BYTES {
        return Err("ResourceLimit");
    }
    let frame = frame.clone();
    let store = state.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let (meta, pages) = split(&frame)?;
        let mut session = store.try_lock().map_err(|_| "Conflict")?;
        if session.uncertain {
            return Err("CommitUnknown");
        }
        let source = session.sources.get(&meta.id).ok_or("Conflict")?;
        if let Some(error) = source.info.edit_error {
            return Err(error);
        }
        let output = Document::open(&source.bytes)
            .and_then(|doc| doc.convert(&meta.format, &meta.indices, &pages, meta.dpi))
            .map_err(code)?;
        let ext = output.extension;
        if !valid_name(&meta.name, ext) {
            return Err("InvalidFileName");
        }
        #[cfg(feature = "native-qa")]
        let dest = qa::converted(&meta.format, ext).ok_or("Io")?;
        #[cfg(not(feature = "native-qa"))]
        let dest = crate::file_dialog::pick(
            &window,
            "Enregistrer la conversion",
            ext,
            &[ext],
            Some(&meta.name),
            ("Annuler", "Enregistrer"),
        )?
        .ok_or("Cancelled")?;
        if !dest
            .file_name()
            .and_then(|n| n.to_str())
            .is_some_and(|n| valid_name(n, ext))
        {
            return Err("InvalidFileName");
        }
        session.next += 1;
        session.uncertain = true;
        let result =
            publication::publish_typed(&dest, &output.bytes, 0, session.next, ext, |tmp, bytes| {
                tmp.write_all(bytes)
            });
        session.uncertain = matches!(result, Err("CommitUnknown"));
        result.map(|_| output.pages)
    })
    .await
    .map_err(|_| "CommitUnknown")?
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reject_bad_frames_paths_and_overwrites() {
        assert!(split(&[1, 2, 3]).is_err());
        assert!(split(&u32::MAX.to_le_bytes()).is_err());
        for name in ["x.pdf", "a/b.txt", "CON.txt", "abc:foo.txt", "../a.txt"] {
            assert!(!valid_name(name, "txt"));
        }
        assert!(valid_name("Été.TXT", "txt"));
        let dir = tempfile::tempdir().unwrap();
        let write = |name: &str| {
            publication::publish_typed(&dir.path().join(name), b"test", 0, 1, "txt", |tmp, data| {
                tmp.write_all(data)
            })
        };
        assert_eq!(write("source.pdf"), Err("Io"));
        write("source.txt").unwrap();
        assert_eq!(write("source.txt"), Err("Conflict"));
    }
}
