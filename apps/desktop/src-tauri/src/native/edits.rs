//! Strict native extension to the v2 occurrence plan. Only the shell maps
//! wire identities to output positions. No file names or PDF syntax in IPC.
use super::{json, Deserialize, Document, Occurrence, Result, Value};
use pdf_core::{Edit, Mark};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(super) struct Change {
    occurrence_id: String,
    edit: Payload,
}

#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "camelCase", deny_unknown_fields)]
enum Payload {
    Note {
        id: i32,
        value: String,
    },
    Field {
        name: String,
        value: String,
    },
    Replace {
        original: String,
        value: String,
    },
    Mark {
        kind: String,
        #[serde(default)]
        angle: f64,
        #[serde(default)]
        offset: [f32; 2],
        #[serde(default)]
        author: String,
        rect: [f32; 4],
        fill: Option<[u8; 3]>,
        color: [u8; 3],
        opacity: f32,
        size: f32,
        text: String,
        points: Vec<[f32; 2]>,
    },
}

pub(super) fn group(occurrences: &[Occurrence], changes: &[Change]) -> Result<Vec<Vec<Edit>>> {
    if changes.len() > 256 {
        return Err("ResourceLimit");
    }
    let mut groups = vec![Vec::new(); occurrences.len()];
    for change in changes {
        let i = occurrences
            .iter()
            .position(|o| o.occurrence_id == change.occurrence_id)
            .ok_or("Conflict")?;
        groups[i].push(match &change.edit {
            Payload::Note { id, value } => Edit::Note {
                id: *id,
                value: value.clone(),
            },
            Payload::Field { name, value } => Edit::Field {
                name: name.clone(),
                value: value.clone(),
            },
            Payload::Replace { original, value } => Edit::Replace {
                original: original.clone(),
                value: value.clone(),
            },
            Payload::Mark {
                kind,
                angle,
                offset,
                author,
                rect,
                fill,
                color,
                opacity,
                size,
                text,
                points,
            } => {
                if kind == "text" && !matches!(*angle, 0. | 90. | 180. | 270.) {
                    return Err("TextOrientation");
                }
                Edit::Mark(Mark {
                    kind: kind.clone(),
                    angle: *angle as f32,
                    offset: *offset,
                    author: author.clone(),
                    rect: *rect,
                    fill: *fill,
                    color: *color,
                    opacity: *opacity,
                    size: *size,
                    text: text.clone(),
                    points: points.clone(),
                })
            }
        });
    }
    Ok(groups)
}

pub(super) fn controls(doc: &Document, index: usize) -> Value {
    let Ok((fields, span)) = doc.controls(index) else {
        return Value::Null;
    };
    let fields = fields
        .into_iter()
        .map(|f| {
            json!({
                "name":f.name,"fieldType":f.kind,"value":f.value,"readOnly":f.read_only,
                "rect":f.rect,"options":f.options,"widgets":f.widgets
            })
        })
        .collect::<Vec<_>>();
    let notes: Vec<_> = doc
        .notes(index)
        .unwrap_or_default()
        .into_iter()
        .map(|n| json!({"id":n.id,"rect":n.rect,"content":n.content,"author":n.author}))
        .collect();
    json!({"notes":notes,"fields":fields,"span":span.map(|s|json!({"text":s.text,"rect":s.rect}))})
}

impl Change {
    pub(super) fn authorize(&self, occurrences: &[Occurrence], controls: &[Value]) -> Result<()> {
        let o = occurrences
            .iter()
            .find(|o| o.occurrence_id == self.occurrence_id)
            .ok_or("Conflict")?;
        let controls = controls.get(o.source_page_index).ok_or("Conflict")?;
        let allowed = match &self.edit {
            Payload::Mark { .. } => true,
            Payload::Note { id, .. } => controls["notes"]
                .as_array()
                .is_some_and(|notes| notes.iter().any(|note| note["id"] == *id)),
            Payload::Field { name, .. } => controls["fields"].as_array().is_some_and(|fields| {
                fields
                    .iter()
                    .any(|f| f["name"].as_str() == Some(name) && f["readOnly"] == false)
            }),
            Payload::Replace { original, .. } => {
                !o.occurrence_id.contains("-blank")
                    && controls["span"]["text"].as_str() == Some(original)
            }
        };
        if !allowed {
            return Err("Unsupported");
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn text_angle_is_cardinal_before_conversion_to_core_units() {
        let occurrence = Occurrence {
            occurrence_id: "p0".into(),
            source_id: "s1".into(),
            source_page_index: 0,
            rotation_delta: 0,
            required_capabilities: vec![],
        };
        let mut wire = json!({"occurrenceId":"p0","edit":{
            "type":"mark","kind":"text","rect":[10,10,90,90],"opacity":1,
            "size":12,"text":"TEXT","points":[],"color":[0,0,0]
        }});
        for angle in [None, Some(0.), Some(90.), Some(180.), Some(270.)] {
            if let Some(angle) = angle {
                wire["edit"]["angle"] = json!(angle);
            }
            let change = serde_json::from_value(wire.clone()).unwrap();
            let grouped = group(std::slice::from_ref(&occurrence), &[change]).unwrap();
            assert!(
                matches!(&grouped[0][0], Edit::Mark(mark) if mark.angle == angle.unwrap_or(0.) as f32)
            );
        }
        for angle in [45., -90., 89.999_999, 360.] {
            wire["edit"]["angle"] = json!(angle);
            let change = serde_json::from_value(wire.clone()).unwrap();
            assert!(matches!(
                group(std::slice::from_ref(&occurrence), &[change]),
                Err("TextOrientation")
            ));
        }
    }
}
