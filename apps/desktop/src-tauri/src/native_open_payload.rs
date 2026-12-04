use serde::Serialize;

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct FileMetadata {
    document_id: String,
    file_name: String,
    mime_type: &'static str,
    byte_length: usize,
}

#[derive(Default, Serialize)]
pub(crate) struct OpenPayload {
    files: Vec<FileMetadata>,
    pub(crate) errors: Vec<String>,
    #[serde(skip)]
    bytes: Vec<u8>,
}

impl OpenPayload {
    pub(crate) fn push_file(&mut self, document_id: String, file_name: String, mut bytes: Vec<u8>) {
        self.files.push(FileMetadata {
            document_id,
            mime_type: mime_type(&file_name),
            file_name,
            byte_length: bytes.len(),
        });
        if self.bytes.is_empty() {
            self.bytes = bytes;
        } else {
            self.bytes.append(&mut bytes);
        }
    }

    // Files in order, then UTF-8 metadata JSON, then the metadata length (u32 LE).
    pub(crate) fn encode(self) -> Result<Vec<u8>, String> {
        let metadata = serde_json::to_vec(&self)
            .map_err(|error| format!("Impossible de préparer les fichiers Desktop : {error}"))?;
        let metadata_length = u32::try_from(metadata.len())
            .map_err(|_| "Métadonnées des fichiers Desktop trop volumineuses.".to_owned())?;
        let mut bytes = self.bytes;
        bytes
            .try_reserve_exact(metadata.len() + 4)
            .map_err(|error| format!("Impossible de préparer les fichiers Desktop : {error}"))?;
        bytes.extend_from_slice(&metadata);
        bytes.extend_from_slice(&metadata_length.to_le_bytes());
        Ok(bytes)
    }
}

fn mime_type(file_name: &str) -> &'static str {
    match file_name.rsplit_once('.') {
        Some((_, ext)) if ext.eq_ignore_ascii_case("png") => "image/png",
        Some((_, ext)) if ext.eq_ignore_ascii_case("jpg") || ext.eq_ignore_ascii_case("jpeg") => {
            "image/jpeg"
        }
        Some((_, ext)) if ext.eq_ignore_ascii_case("webp") => "image/webp",
        _ => "application/pdf",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn encodes_a_batch_without_modifying_bytes_or_unicode_metadata() {
        let mut payload = OpenPayload::default();
        payload.push_file("id-1".into(), "été.PDF".into(), b"%PDF-\0\xff".to_vec());
        payload.push_file("id-2".into(), ".JpEg".into(), vec![255, 216]);
        payload.errors.push("Fichier égaré.".into());
        let frame = payload.encode().unwrap();
        let trailer = frame.len() - 4;
        let length = u32::from_le_bytes(frame[trailer..].try_into().unwrap()) as usize;
        assert_eq!(&frame[..trailer - length], b"%PDF-\0\xff\xff\xd8");
        let metadata: serde_json::Value =
            serde_json::from_slice(&frame[trailer - length..trailer]).unwrap();
        assert_eq!(
            metadata,
            serde_json::json!({
                "files": [
                    {"documentId": "id-1", "fileName": "été.PDF", "mimeType": "application/pdf", "byteLength": 7},
                    {"documentId": "id-2", "fileName": ".JpEg", "mimeType": "image/jpeg", "byteLength": 2}
                ],
                "errors": ["Fichier égaré."]
            })
        );
    }

    #[test]
    fn encodes_an_empty_queue_and_recognizes_supported_image_suffixes() {
        let frame = OpenPayload::default().encode().unwrap();
        assert_eq!(&frame[..frame.len() - 4], br#"{"files":[],"errors":[]}"#);
        assert_eq!(mime_type("été.JPG"), "image/jpeg");
        assert_eq!(mime_type("été.PnG"), "image/png");
        assert_eq!(mime_type("été.WeBP"), "image/webp");
        assert_eq!(mime_type("été.jpg.PDF"), "application/pdf");
    }
}
