import { getDocument } from "pdfjs-dist";

export function loadPdfDocument(data: Uint8Array<ArrayBuffer>) {
  if (import.meta.env.VITE_LINUX_DESKTOP !== "1") return getDocument({ data });

  const assets = new URL("pdfjs-assets/", document.baseURI);
  return getDocument({
    data,
    cMapUrl: new URL("cmaps/", assets).href,
    standardFontDataUrl: new URL("standard_fonts/", assets).href,
  });
}
