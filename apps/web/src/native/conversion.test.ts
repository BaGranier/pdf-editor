import { describe, expect, it, vi } from "vitest";
import { invoke } from "@tauri-apps/api/core";
import { convertSource, pageSelection } from "./conversion";
import type { PDFDocumentProxy } from "pdfjs-dist";

vi.mock("@tauri-apps/api/core", () => ({ invoke: vi.fn() }));
vi.mock("../pdf/documentLoading", () => ({ loadPdfDocument: vi.fn() }));

describe("native conversion", () => {
  const options = { targetFormat: "docx", languages: "fra", ocrMode: "never", docxMode: "editable",
    pages: "2,1-2", outputFilename: "é.docx", imageDpi: 150, imageQuality: 85 } as const;
  const pdf = { numPages: 2, getPage: async (n: number) => ({
    getTextContent: async () => ({ items: [{ str: "Été " + n, hasEOL: true }] }),
  }) } as unknown as PDFDocumentProxy;
  it("preserves order and removes duplicate page selections", () => {
    expect(pageSelection("2,1-3", 3)).toEqual([1,0,2]);
    for (const spec of ["2-1", "3,4", "0", "1,", "-1", "1-999999999"]) expect(() => pageSelection(spec,3)).toThrow();
  });
  it("cancels before any publication", async () => {
    const controller = new AbortController();
    await expect(convertSource("s1",pdf,options,controller.signal,() => controller.abort())).rejects.toThrow();
    expect(invoke).not.toHaveBeenCalled();
  });
});
