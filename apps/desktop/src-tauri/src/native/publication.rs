use super::{json, read_pdf, Result, Value};
use sha2::{Digest, Sha256};
use std::{io::Write, path::Path};

pub(super) fn publish(path: &Path, bytes: &[u8], revision: u64, sequence: u64) -> Result<Value> {
    if !path.is_absolute()
        || !path
            .extension()
            .is_some_and(|s| s.eq_ignore_ascii_case("pdf"))
    {
        return Err("Io");
    }
    let parent = path.parent().ok_or("Io")?;
    if path.symlink_metadata().is_ok() {
        return Err("Conflict");
    }
    let mut tmp = tempfile::NamedTempFile::new_in(parent).map_err(|_| "Io")?;
    tmp.write_all(bytes)
        .and_then(|_| tmp.as_file().sync_all())
        .map_err(|_| "Io")?;
    if read_pdf(tmp.path())? != bytes {
        return Err("IntegrityFailed");
    }
    let expected = format!("{:x}", Sha256::digest(bytes));
    // No overwrite, even if a link or another writer wins the dialog-to-commit race.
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
