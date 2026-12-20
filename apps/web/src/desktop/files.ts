import type { Locale } from "../viewer/locale";
import { invoke } from "@tauri-apps/api/core";

export type DocumentSource =
  | { type: "web" }
  | { type: "desktop"; documentId: string };

type NativeOpenFile = {
  documentId: string;
  fileName: string;
  mimeType: string;
  byteLength: number;
};

type NativeOpenPayload = ArrayBuffer | number[];

export type DesktopPdfFile = {
  documentId: string;
  file: File;
};

export type DesktopPdfSave = {
  documentId: string;
  fileName: string;
};

// Raw IPC qualified at 27,011,971 bytes on Windows; round down to whole MiB.
export const MVP_DESKTOP_SAVE_MAX_BYTES = 25 * 1024 * 1024;
export const MVP_DESKTOP_SAVE_LIMIT_MESSAGE = "Ce document dépasse la taille validée pour la version Preview (25 Mio). Le fichier source n’a pas été modifié. Cette limitation sera levée dans une prochaine version.";
export class PreviewSaveLimitError extends Error {
  constructor() { super(MVP_DESKTOP_SAVE_LIMIT_MESSAGE); this.name = "PreviewSaveLimitError"; }
}

function validateSaveSize(content: Blob) {
  markSavePhase("blob", content.size);
  if (content.size > MVP_DESKTOP_SAVE_MAX_BYTES) {
    markSavePhase("limited", content.size);
    throw new PreviewSaveLimitError();
  }
}

function markSavePhase(phase: string, bytes: number) {
  const name = `pdf-save-${phase}`;
  performance.clearMarks?.(name);
  performance.mark?.(name, { detail: { bytes } });
}

function desktopFileError(error: unknown): Error {
  return error instanceof Error
    ? error
    : new Error(typeof error === "string" ? error : "L’opération fichier Desktop a échoué.");
}

export function decodeNativeOpen(payload: NativeOpenPayload) {
  const invalid = () => new Error("Réponse d’ouverture Desktop invalide.");
  // Tauri may deliver raw bytes as a number array over its fallback transport.
  const bytes = Array.isArray(payload) ? Uint8Array.from(payload) : new Uint8Array(payload);
  const trailer = bytes.byteLength - 4;
  if (trailer < 0) throw invalid();
  const metadataStart = trailer - new DataView(bytes.buffer).getUint32(trailer, true);
  if (metadataStart < 0) throw invalid();
  let metadata: { files?: NativeOpenFile[]; errors?: string[] } | null;
  try {
    metadata = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes.subarray(metadataStart, trailer)));
  } catch {
    throw invalid();
  }
  if (!Array.isArray(metadata?.files) || !Array.isArray(metadata.errors) ||
      !metadata.errors.every((error) => typeof error === "string")) throw invalid();
  let offset = 0;
  const files = metadata.files.map((entry) => {
    if (!entry || typeof entry.documentId !== "string" || typeof entry.fileName !== "string" ||
        typeof entry.mimeType !== "string" || !Number.isSafeInteger(entry.byteLength) ||
        entry.byteLength <= 0 || entry.byteLength > metadataStart - offset) throw invalid();
    const end = offset + entry.byteLength;
    const file = new File([bytes.subarray(offset, end)], entry.fileName, { type: entry.mimeType });
    offset = end;
    return { documentId: entry.documentId, file };
  });
  if (offset !== metadataStart) throw invalid();
  return { files, errors: metadata.errors };
}

/**
 * The path itself never crosses the IPC boundary. Rust owns it after a user
 * selects a file and this module only holds its opaque document identifier.
 */
export async function openDesktopPdf(locale: Locale = "fr"): Promise<DesktopPdfFile | null> {
  const payload = await (locale === "en"
    ? invoke<NativeOpenPayload>("open_pdf", { locale })
    : invoke<NativeOpenPayload>("open_pdf")).catch((error: unknown) => { throw desktopFileError(error); });
  const { files } = decodeNativeOpen(payload);
  return files[0] ?? null;
}

/** Drain the native queue. Each failed path is isolated from the other files. */
export async function getDesktopStartupPdfs(onError?: (message: string) => void): Promise<DesktopPdfFile[]> {
  const payload = await invoke<NativeOpenPayload>("get_startup_pdfs");
  const { files, errors } = decodeNativeOpen(payload);
  errors.forEach((message) => onError?.(message));
  return files;
}

export function findDesktopDocument<T extends { source: DocumentSource }>(documents: T[], documentId: string): T | undefined {
  return documents.find((document) => document.source.type === "desktop" && document.source.documentId === documentId);
}

export async function saveDesktopPdf(
  documentId: string,
  content: Blob,
): Promise<DesktopPdfSave> {
  validateSaveSize(content);
  const bytes = new Uint8Array(await content.arrayBuffer());
  markSavePhase("invoke", bytes.byteLength);
  return invoke<DesktopPdfSave>("save_pdf", bytes, {
    headers: { "x-document-id": documentId },
  }).catch((error: unknown) => { throw desktopFileError(error); });
}

export async function saveDesktopPdfAs(
  suggestedName: string,
  content: Blob,
  preserveOpenSources = false,
  locale: Locale = "fr",
  verifyWrittenCopy = false,
): Promise<DesktopPdfSave | null> {
  validateSaveSize(content);
  const bytes = new Uint8Array(await content.arrayBuffer());
  markSavePhase("invoke", bytes.byteLength);
  return invoke<DesktopPdfSave | null>("save_pdf_as", bytes, {
    headers: {
      "x-pdf-name": encodeURIComponent(suggestedName),
      ...(locale === "en" ? { "x-ui-locale": locale } : {}),
      ...(preserveOpenSources ? { "x-preserve-open-sources": "true" } : {}),
      ...(verifyWrittenCopy ? { "x-verify-written-copy": "true" } : {}),
    },
  }).catch((error: unknown) => { throw desktopFileError(error); });
}
