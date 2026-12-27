import { invoke } from "@tauri-apps/api/core";
import type { PDFDocumentProxy, PDFPageProxy } from "pdfjs-dist";
import type { ConversionOptions } from "../conversion/conversion";
import { readTextItems, isTextItem } from "../pdf/search";
import { message } from "./client";

export function pageSelection(spec: string, count: number) {
  const invalid = () => new Error("Plage de pages invalide. Exemple accepté 1-3,5.");
  const selected = new Set<number>();
  if (spec.length > 4096) throw invalid();
  for (const raw of (/^(all)?$/i.test(spec.trim()) ? `1-${count}` : spec).split(",")) {
    const range = /^(\d+)(?:\s*-\s*(\d+))?$/.exec(raw.trim());
    if (!range) throw invalid();
    const first = Number(range[1]), last = Number(range[2] ?? range[1]);
    if (first < 1 || last < first || last > count) throw invalid();
    for (let i = first; i <= last; i++) selected.add(i - 1);
  }
  return [...selected];
}

async function encode(page: PDFPageProxy, options: ConversionOptions, signal: AbortSignal) {
  const { targetFormat, imageDpi, imageQuality } = options;
  if (targetFormat !== "png" && targetFormat !== "jpeg") {
    const text = (await readTextItems(page)).filter(isTextItem)
      .map(item => item.str + (item.hasEOL ? "\n" : "")).join("").trim();
    if (!text) throw new Error(`Page ${page.pageNumber} sans texte exploitable. OCR requis, conversion annulée.`);
    return new TextEncoder().encode(text);
  }
  const viewport = page.getViewport({ scale: imageDpi / 72 });
  const w = Math.ceil(viewport.width), h = Math.ceil(viewport.height);
  if (w > 8192 || h > 8192 || w * h > 16777216) throw new Error("Résolution trop élevée pour cette page.");
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const task = page.render({ canvas, viewport, background: "white" });
  const cancel = () => task.cancel();
  signal.addEventListener("abort", cancel);
  try {
    await task.promise;
    const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, "image/" + targetFormat, imageQuality / 100));
    if (!blob || blob.type !== "image/" + targetFormat) throw new Error("Encodage de l’image indisponible.");
    return new Uint8Array(await blob.arrayBuffer());
  } finally {
    signal.removeEventListener("abort", cancel);
    canvas.width = canvas.height = 0;
  }
}

export async function convertSource(id: string, pdf: PDFDocumentProxy, options: ConversionOptions,
  signal: AbortSignal, progress: (label: string) => void) {
  const visual = options.targetFormat === "docx" && options.docxMode === "visual";
  if (options.ocrMode !== "never")
    throw new Error("Option de conversion indisponible.");
  const indices = pageSelection(options.pages, pdf.numPages);
  const parts: Uint8Array<ArrayBuffer>[] = [];
  let length = 0;
  for (const index of indices) {
    signal.throwIfAborted();
    progress(`Conversion · ${parts.length + 1} / ${indices.length}`);
    const page = await pdf.getPage(index + 1);
    signal.throwIfAborted();
    const part = await encode(page, visual ? { ...options, targetFormat: "png", imageDpi: 150 } : options, signal);
    length += part.byteLength;
    if (length > 96 * 1024 * 1024) throw new Error(message("ResourceLimit"));
    parts.push(part);
  }
  const meta = new TextEncoder().encode(JSON.stringify({
    id, format: visual ? "visual" : options.targetFormat, name: options.outputFilename, indices,
    sizes: parts.map(p => p.byteLength), dpi: visual ? 150 : options.imageDpi,
  }));
  const prefix = new DataView(new ArrayBuffer(4));
  prefix.setUint32(0, meta.length, true);
  const frame = await new Blob([prefix, meta, ...parts]).arrayBuffer();
  signal.throwIfAborted();
  progress("");
  try {
    const count = await invoke<number>("native_convert", new Uint8Array(frame));
    if (count !== indices.length) throw "CommitUnknown";
    return count;
  } catch (error) {
    if (error === "Cancelled") return null;
    throw new Error(error === "InvalidFileName" ? "Nom ou extension de conversion invalide." : message(error));
  }
}
