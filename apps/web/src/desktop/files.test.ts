import { afterEach, describe, expect, it, vi } from "vitest";
import {
  getDesktopStartupPdfs,
  findDesktopDocument,
  openDesktopPdf,
  saveDesktopPdf,
  saveDesktopPdfAs,
  MVP_DESKTOP_SAVE_MAX_BYTES,
} from "./files";

const { invokeMock } = vi.hoisted(() => ({ invokeMock: vi.fn() }));

vi.mock("@tauri-apps/api/core", () => ({ invoke: invokeMock }));

function openFrame(files: {
  documentId: string; fileName: string; mimeType: string; bytes: number[];
}[] = [], errors: string[] = []) {
  const contents = files.flatMap((file) => file.bytes);
  const metadata = new TextEncoder().encode(JSON.stringify({
    files: files.map(({ bytes, ...file }) => ({ ...file, byteLength: bytes.length })),
    errors,
  }));
  const frame = new Uint8Array(contents.length + metadata.length + 4);
  frame.set(contents);
  frame.set(metadata, contents.length);
  new DataView(frame.buffer).setUint32(contents.length + metadata.length, metadata.length, true);
  return frame.buffer;
}

describe("desktop file bridge", () => {
  afterEach(() => invokeMock.mockReset());

  it("opens the PDF chosen by the bounded native command", async () => {
    invokeMock.mockResolvedValue(openFrame([{
      documentId: "desktop-pdf-1",
      fileName: "source été.PDF",
      mimeType: "application/pdf",
      bytes: [37, 80, 68, 70, 0, 255],
    }]));

    const result = await openDesktopPdf();
    expect(result).toMatchObject({
      documentId: "desktop-pdf-1",
      file: expect.objectContaining({ name: "source été.PDF", type: "application/pdf" }),
    });
    expect(Array.from(new Uint8Array(await result!.file.arrayBuffer()))).toEqual([37, 80, 68, 70, 0, 255]);
    expect(invokeMock).toHaveBeenCalledWith("open_pdf");
  });

  it("keeps cancellation distinct from a failed open", async () => {
    invokeMock.mockResolvedValueOnce(openFrame()).mockRejectedValueOnce("Le fichier PDF est vide.");
    await expect(openDesktopPdf("en")).resolves.toBeNull();
    expect(invokeMock).toHaveBeenCalledWith("open_pdf", { locale: "en" });
    await expect(openDesktopPdf()).rejects.toThrow("Le fichier PDF est vide.");
  });

  it("sends a current desktop destination directly to Rust", async () => {
    invokeMock.mockResolvedValue({ documentId: "desktop-pdf-1", fileName: "source.pdf" });
    await saveDesktopPdf("desktop-pdf-1", new Blob(["%PDF"]));

    expect(invokeMock).toHaveBeenCalledWith("save_pdf", expect.any(Uint8Array), {
      headers: { "x-document-id": "desktop-pdf-1" },
    });
  });

  it("uses Save As for a new destination and preserves cancellation", async () => {
    invokeMock.mockResolvedValue(null);
    await expect(saveDesktopPdfAs("copy.pdf", new Blob(["%PDF"]))).resolves.toBeNull();
    expect(invokeMock).toHaveBeenCalledWith("save_pdf_as", expect.any(Uint8Array), {
      headers: { "x-pdf-name": "copy.pdf" },
    });
  });

  it.each(["save", "save_as"])("preserves native string error details for %s", async (operation) => {
    invokeMock.mockRejectedValue("Le répertoire de destination n’est pas disponible.");
    const save = operation === "save"
      ? saveDesktopPdf("desktop-pdf-1", new Blob(["%PDF"]))
      : saveDesktopPdfAs("copy.pdf", new Blob(["%PDF"]));
    await expect(save).rejects.toThrow("Le répertoire de destination n’est pas disponible.");
  });

  it("asks Rust to preserve every registered source and verify a redacted copy from disk", async () => {
    invokeMock.mockResolvedValue(null);
    await saveDesktopPdfAs("copy.pdf", new Blob(["%PDF"]), true, "fr", true);
    expect(invokeMock).toHaveBeenCalledWith("save_pdf_as", expect.any(Uint8Array), {
      headers: {
        "x-pdf-name": "copy.pdf",
        "x-preserve-open-sources": "true",
        "x-verify-written-copy": "true",
      },
    });
  });

  it("materializes every PDF supplied at application startup", async () => {
    invokeMock.mockResolvedValue(openFrame([
      { documentId: "desktop-pdf-2", fileName: "launch.pdf", mimeType: "application/pdf", bytes: [37] },
      { documentId: "desktop-pdf-3", fileName: "été.webp", mimeType: "image/webp", bytes: [0, 255] },
    ]));
    const files = await getDesktopStartupPdfs();

    expect(files.map(({ file }) => [file.name, file.type])).toEqual([
      ["launch.pdf", "application/pdf"], ["été.webp", "image/webp"],
    ]);
    expect(Array.from(new Uint8Array(await files[1].file.arrayBuffer()))).toEqual([0, 255]);
    expect(invokeMock).toHaveBeenCalledWith("get_startup_pdfs");
  });

  it("isolates invalid incoming paths from valid PDFs", async () => {
    const report = vi.fn();
    const payload = openFrame([{ documentId: "id", fileName: "valid.pdf", mimeType: "application/pdf", bytes: [37] }], ["missing PDF"]);
    invokeMock.mockResolvedValue(Array.from(new Uint8Array(payload)));
    expect(await getDesktopStartupPdfs(report)).toHaveLength(1);
    expect(report).toHaveBeenCalledWith("missing PDF");
  });

  it("rejects a truncated frame, invalid UTF-8 and unclaimed payload bytes", async () => {
    const empty = openFrame();
    const invalidUtf8 = openFrame();
    new Uint8Array(invalidUtf8)[0] = 255;
    const unclaimed = new Uint8Array(empty.byteLength + 1);
    unclaimed.set(new Uint8Array(empty), 1);
    for (const payload of [empty.slice(0, -1), invalidUtf8, unclaimed.buffer]) {
      invokeMock.mockResolvedValue(payload);
      await expect(getDesktopStartupPdfs()).rejects.toThrow("Réponse d’ouverture Desktop invalide.");
    }
  });

  it("activates the same native identity without matching unrelated names", () => {
    const document = { source: { type: "desktop" as const, documentId: "native-1" } };
    expect(findDesktopDocument([document], "native-1")).toBe(document);
    expect(findDesktopDocument([document], "native-2")).toBeUndefined();
  });

  it("rejects an oversized Preview save before reading or invoking native IPC", async () => {
    const content = new Blob([new Uint8Array(MVP_DESKTOP_SAVE_MAX_BYTES + 1)]);
    const read = vi.spyOn(content, "arrayBuffer");
    await expect(saveDesktopPdfAs("large.pdf", content)).rejects.toThrow("25 Mio");
    await expect(saveDesktopPdf("desktop-1", content)).rejects.toThrow("25 Mio");
    expect(read).not.toHaveBeenCalled();
    expect(invokeMock).not.toHaveBeenCalled();
  });

  it("can forward exactly the Preview limit to the native destination", async () => {
    invokeMock.mockResolvedValue(null);
    const blob = new Blob([new Uint8Array(MVP_DESKTOP_SAVE_MAX_BYTES)]);
    await expect(saveDesktopPdfAs("boundary.pdf", blob)).resolves.toBeNull();
    const bytes = invokeMock.mock.calls[0]?.[1] as Uint8Array;
    expect(bytes.byteLength).toBe(MVP_DESKTOP_SAVE_MAX_BYTES);
  });

  it("transports Unicode names as metadata while keeping PDF bytes binary", async () => {
    invokeMock.mockResolvedValue(null);
    await saveDesktopPdfAs("été.pdf", new Blob(["%PDF-1.7"]));
    expect(invokeMock).toHaveBeenCalledWith("save_pdf_as", expect.any(Uint8Array), {
      headers: { "x-pdf-name": "%C3%A9t%C3%A9.pdf" },
    });
  });
});
