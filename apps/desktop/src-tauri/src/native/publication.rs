use super::{json, read_pdf, Result, Value};
use sha2::{Digest, Sha256};
use std::{io::Write, path::Path};

pub(super) fn publish(path: &Path, bytes: &[u8], revision: u64, sequence: u64) -> Result<Value> {
    publish_with(path, bytes, revision, sequence, |tmp, bytes| {
        tmp.write_all(bytes)
    })
}

fn checked_parent<'a>(path: &'a Path, extension: &str) -> Result<&'a Path> {
    if !path.is_absolute()
        || !path
            .extension()
            .is_some_and(|s| s.eq_ignore_ascii_case(extension))
    {
        return Err("Io");
    }
    let parent = path.parent().ok_or("Io")?;
    // Reject ambiguous components and symlinked ancestors. Do not compare
    // canonical string prefixes (Windows adds a verbatim prefix).
    for dir in parent.ancestors() {
        let meta = dir.symlink_metadata().map_err(|_| "Io")?;
        if !meta.is_dir() {
            return Err("Conflict");
        }
    }
    if path
        .components()
        .any(|c| matches!(c, std::path::Component::ParentDir))
    {
        return Err("Io");
    }
    // A named NTFS stream changes an existing file even when the stream is new.
    #[cfg(windows)]
    if path.components().any(|part| {
        matches!(part, std::path::Component::Normal(name) if name.to_string_lossy().contains(':'))
    }) {
        return Err("Io");
    }
    Ok(parent)
}

pub(super) fn publish_with(
    path: &Path,
    bytes: &[u8],
    revision: u64,
    sequence: u64,
    write: impl FnOnce(&mut tempfile::NamedTempFile, &[u8]) -> std::io::Result<()>,
) -> Result<Value> {
    publish_typed(path, bytes, revision, sequence, "pdf", write)
}

pub(super) fn publish_typed(
    path: &Path,
    bytes: &[u8],
    revision: u64,
    sequence: u64,
    extension: &str,
    write: impl FnOnce(&mut tempfile::NamedTempFile, &[u8]) -> std::io::Result<()>,
) -> Result<Value> {
    let parent = checked_parent(path, extension)?;
    if path.symlink_metadata().is_ok() {
        return Err("Conflict");
    }
    let mut tmp = tempfile::NamedTempFile::new_in(parent).map_err(|_| "Io")?;
    write(&mut tmp, bytes)
        .and_then(|_| tmp.as_file().sync_all())
        .map_err(|_| "Io")?;
    if read_pdf(tmp.path())? != bytes {
        return Err("IntegrityFailed");
    }
    let expected = format!("{:x}", Sha256::digest(bytes));
    // No overwrite, even if a link or another writer wins the dialog-to-commit race.
    checked_parent(path, extension)?;
    tmp.persist_noclobber(path).map_err(|e| {
        if e.error.kind() == std::io::ErrorKind::AlreadyExists {
            "Conflict"
        } else {
            "Io"
        }
    })?;
    #[cfg(unix)]
    std::fs::File::open(parent)
        .and_then(|p| p.sync_all())
        .map_err(|_| "CommitUnknown")?;
    let actual = read_pdf(path).map_err(|_| "CommitUnknown")?;
    if actual != bytes {
        return Err("CommitUnknown");
    }
    Ok(
        json!({"secondary":{"state":"none"},"primary":{"state":"committed",
        "intent":{"commitId":format!("commit-{sequence}"),"destinationId":format!("copy-{sequence}"),
        "revision":revision,"expectedSha256":expected,"expectedLength":bytes.len()},
        "observedLength":actual.len(),"observedSha256":format!("{:x}",Sha256::digest(&actual))}}),
    )
}
