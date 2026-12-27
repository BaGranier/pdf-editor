//! Stored ZIP subset for fixed OPC parts and numbered PNGs. No reader,
//! user paths, encryption, compression or ZIP64. All lengths fit under MAX_BYTES.
use super::*;

#[derive(Default)]
pub(super) struct Archive {
    bytes: Vec<u8>,
    central: Vec<u8>,
    count: u16,
}

impl Archive {
    pub fn push(&mut self, name: &str, data: &[u8]) -> Result<()> {
        if self.bytes.len() + self.central.len() + data.len() + 2 * name.len() + 98 > MAX_BYTES
            || name.len() > 255
            || self.count as usize >= MAX_PAGES
        {
            return Err(Error::Limit);
        }
        let offset = self.bytes.len() as u32;
        let size = data.len() as u32;
        let crc = crc32fast::hash(data);
        // Version 2.0, flags, STORE, midnight on 1980-01-01.
        let mut fields = vec![20, 0, 0, 0, 0, 0, 0, 0, 33, 0];
        for value in [crc, size, size] {
            fields.extend(value.to_le_bytes());
        }
        fields.extend((name.len() as u16).to_le_bytes());
        fields.extend([0; 2]);
        self.bytes.extend(b"PK\x03\x04");
        self.bytes.extend(&fields);
        self.bytes.extend(name.as_bytes());
        self.bytes.extend(data);
        self.central.extend(b"PK\x01\x02\x14\x00");
        self.central.extend(fields);
        self.central.extend([0; 10]);
        self.central.extend(offset.to_le_bytes());
        self.central.extend(name.as_bytes());
        self.count += 1;
        Ok(())
    }

    pub fn finish(mut self) -> Vec<u8> {
        let start = self.bytes.len() as u32;
        self.bytes.extend(&self.central);
        self.bytes.extend(b"PK\x05\x06\0\0\0\0");
        self.bytes.extend(self.count.to_le_bytes());
        self.bytes.extend(self.count.to_le_bytes());
        self.bytes.extend((self.central.len() as u32).to_le_bytes());
        self.bytes.extend(start.to_le_bytes());
        self.bytes.extend([0; 2]);
        self.bytes
    }
}
