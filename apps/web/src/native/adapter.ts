import { isNativeBlank } from "../organize/pagePlan";
import { arrowHead } from "../editing/objectGeometry";
import { textLayout } from "./textLayout";
import { editOccurrenceId } from "../editing/state";
import type { PdfEdit, PdfRect, SignatureImage } from "../editing/types";
import type { OrganizedPage } from "../organize/pagePlan";
import type { OpenPdfDocument } from "../pdf/documentLifecycle";
import type { PdfFormField } from "../pdf/forms";
import type { NativeTextSpan } from "../pdf/nativeText";
import { preview, save, type Source } from "./client";
import type { Controls, Edit, Item, Mark, Point, Rect, Tool } from "./edits";
import { unavailable } from "./profile";

export function opened(source: Source): OpenPdfDocument {
  return {
    id: source.id, nativeSource: source, source: { type: "desktop", documentId: source.id },
    file: source.file, fileName: source.name, workingSaveName: null, sessionOnly: true,
    pdfDocument: source.pdf, loadingTask: source.task, pageCount: source.pdf.numPages,
    scrollLeft: 0, scrollTop: 0, zoom: 1, error: null,
  };
}

function rect([x0, y0, x1, y1]: Rect): PdfRect { return { x0, y0, x1, y1 }; }

export function fields(controls: Controls | null | undefined, pageIndex: number): PdfFormField[] {
  return (controls?.fields ?? []).flatMap((f) => {
    const buttons = f.fieldType === "radio" ? f.options : [f.fieldType === "checkbox" ? f.options[1] : null];
    return buttons.map((buttonValue, index) => ({
      ...f, id: JSON.stringify([pageIndex, f.name, index]), pageIndex, buttonValue,
      rect: rect(f.widgets?.[index] ?? f.rect), required: false, multiline: false, editable: !f.readOnly,
    }));
  });
}

export function spans(controls: Controls | null | undefined, page: number): NativeTextSpan[] {
  const span = controls?.span;
  if (!span) return [];
  const box = rect(span.rect);
  const size = (box.y1 - box.y0) / 1.02;
  return [{ page, rect: box, sourceBBox: box, sourceText: span.text, sourceFontName: "Helvetica",
    sourceId: String(page), sourceFingerprint: JSON.stringify([page, span.text, span.rect]),
    sourceFontSize: size, sourceOrigin: { x: box.x0, y: box.y0 + size * 0.22 }, sourceRotation: 0,
    sourceColor: "#000000", fontWeight: 400, fontStyle: "normal", editable: true }];
}

function rgb(value: string): Mark["color"] {
  if (!/^#[a-f\d]{6}$/i.test(value)) throw new Error("Couleur RVB incorrecte.");
  const n = parseInt(value.slice(1), 16);
  return [n >> 16, (n >> 8) & 255, n & 255];
}

function mark(kind: Tool, { x0, y0, x1, y1 }: PdfRect, color: string, size: number, opacity = 1): Mark {
  return { type: "mark", kind, rect: [x0, y0, x1, y1], color: rgb(color), size, opacity, text: "", points: [] };
}

function convert(edit: PdfEdit, images: Record<string, SignatureImage>): Edit[] {
  const { rect: box } = edit;
  switch (edit.type) {
    case "form_field":
      if (typeof edit.value !== "string") throw new Error(unavailable);
      return [{ type: "field", name: edit.fieldName, value: edit.value }];
    case "native_text":
      if (!/^[A-Z0-9 ]+$/.test(edit.text)) throw new Error("Remplacement · Utilisez des majuscules latines, chiffres ou espaces.");
      return [{ type: "replace", original: edit.source.sourceText, value: edit.text }];
    case "comment":
      if (edit.source === "pdf") {
        if (!edit.nativeNote || edit.nativeNote.original === edit.content) return [];
        return [{ type: "note", id: edit.nativeNote.id, value: edit.content }];
      }
      return [{ ...mark("comment", edit.rects?.length ? {
        ...box, x0: Math.max(box.x0, box.x1 - 18), y0: Math.max(box.y0, box.y1 - 18),
      } : box, "#f5b618", 2), text: edit.content, author: edit.author }];
    case "add_text": {
      const { error } = textLayout(edit);
      if (error) throw new Error(error);
      return [{ ...mark("text", box, edit.style.color, edit.style.fontSize), text: edit.text, ...(edit.orientation && { angle: edit.orientation }) }];
    }
    case "text_markup":
      return edit.rects.map(r => mark(edit.kind, r, edit.color, 1, edit.kind === "highlight" ? 0.35 : 1));
    case "signature": {
      const strokes = images[edit.imageId]?.strokes;
      if (!strokes?.length) throw new Error(unavailable);
      return strokes.map(points => ({ ...mark("signature", box, "#111111", 7 * (box.y1 - box.y0) / 300), points }));
    }
    case "freehand":
    case "shape": {
      const ink = edit.type === "freehand";
      const kind = ink ? "ink" : edit.shapeType === "circle" ? "ellipse" : edit.shapeType === "square" ? "rectangle" : edit.shapeType;
      const m = mark(kind, box, ink ? edit.style.color : edit.style.strokeColor, edit.style.strokeWidth, edit.style.opacity);
      if (!ink && edit.shapeType !== "line" && edit.style.fillColor) m.fill = rgb(edit.style.fillColor);
      const points = ink ? edit.points : edit.start && edit.end ? [edit.start, edit.end] : [];
      if (!ink && edit.shapeType === "line" && edit.lineStyle === "arrow") {
        const start = edit.start ?? { x: box.x0, y: box.y1 };
        const end = edit.end ?? { x: box.x1, y: box.y0 };
        const [left, , right] = arrowHead(start, end, m.size);
        m.kind = "arrow";
        points.splice(0, points.length, start, end, left, right);
      }
      if (points.length) {
        const d = m.size / 2;
        const x = Math.min(...points.map(p => p.x)), y = Math.min(...points.map(p => p.y));
        const w = Math.max(0.01, Math.max(...points.map(p => p.x)) - x);
        const h = Math.max(0.01, Math.max(...points.map(p => p.y)) - y);
        m.rect = [x - d, y - d, x + w + d, y + h + d];
        m.points = points.map(p => [(p.x - x) / w, (p.y - y) / h] as Point);
      }
      return [m];
    }
    case "stamp": {
      if (edit.purpose !== "watermark" || edit.watermarkMode === "tiled" || !edit.text)
        throw new Error(unavailable);
      if (/[^ -~¡-¬®-ÿ]/.test(edit.text)) throw new Error("Filigrane · Utilisez une ligne de caractères ASCII ou Latin-1 imprimables.");
      const width = box.x1 - box.x0, height = box.y1 - box.y0;
      const size = edit.fontSizeMode === "manual" ? edit.fontSize :
        Math.min(96, (edit.watermarkScale ?? 0.9) * width / (0.6 * edit.text.length + 1), height / 2);
      return [{ ...mark("watermark", box, edit.textColor ?? edit.color, size, edit.textOpacity ?? edit.opacity),
        text: edit.text, angle: -edit.rotation, offset: [edit.offsetX ?? 0, -(edit.offsetY ?? 0)] }];
    }
    default: throw new Error(unavailable);
  }
}

// The shared viewer expresses edits in unrotated PDF points. Rotation is a
// separate page delta. Never apply the viewport transform a second time.
export function itemsFor(pages: OrganizedPage[], edits: PdfEdit[], images: Record<string, SignatureImage>): Item[] {
  const ownerId = pages.find(page => page.importRotation === undefined)?.sourceDocumentId;
  if (!ownerId) return [];
  const byPage = new Map<string, PdfEdit[]>();
  for (const edit of edits) {
    const id = editOccurrenceId(edit, ownerId);
    const group = byPage.get(id) ?? [];
    group.push(edit);
    byPage.set(id, group);
  }
  return pages.filter(page => page.importRotation === undefined && !isNativeBlank(page)).flatMap(page => (byPage.get(page.id) ?? [])
    .flatMap(e => convert(e, images).map(edit => ({ id: e.id, pageId: page.id, edit }))));
}

export async function publish(source: Source, pages: OrganizedPage[], edits: PdfEdit[], images: Record<string, SignatureImage>, outputName?: string) {
  if (source.editError) throw source.editError;
  // form_lock is a document edit. Its placeholder page may have been removed.
  const lockForm = edits.some(edit => edit.type === "form_lock");
  if (lockForm && (source.formLocked !== false || !pages.length)) throw "Unsupported";
  const items = itemsFor(pages, edits.filter(edit => edit.type !== "form_lock"), images);
  const revision = source.revision + 1;
  const checked = await preview(source, pages, revision, items, lockForm, outputName);
  source.revision = revision;
  await checked.task.destroy();
  await save(pages, revision, items, lockForm, outputName);
}
