import { afterEach, expect, it, vi } from "vitest";
import { getDocument } from "pdfjs-dist";
import { loadPdfDocument } from "./documentLoading";

vi.mock("pdfjs-dist", () => ({ getDocument: vi.fn() }));

afterEach(() => {
  vi.unstubAllEnvs();
  vi.mocked(getDocument).mockClear();
});

it("loads the same PDF.js options on the default Windows/web build", () => {
  vi.stubEnv("VITE_LINUX_DESKTOP", undefined);
  const data = new Uint8Array(0);
  loadPdfDocument(data);
  expect(getDocument).toHaveBeenCalledWith({ data });
});

it("resolves Linux assets relative to the installed frontend", () => {
  vi.stubEnv("VITE_LINUX_DESKTOP", "1");
  const root = new URL("pdfjs-assets/", document.baseURI);
  loadPdfDocument(new Uint8Array(0));
  expect(getDocument).toHaveBeenCalledWith(expect.objectContaining({
    cMapUrl: new URL("cmaps/", root).href,
    standardFontDataUrl: new URL("standard_fonts/", root).href,
  }));
});
