import { describe, expect, it, vi } from "vitest";
import { searchPdfDocument, searchPdfPage } from "./search";

const pageWithText = (items: Array<{ str: string; transform?: number[]; width?: number; height?: number }>) => ({
  getTextContent: vi.fn().mockResolvedValue({
    items: items.map((item) => ({
      transform: [1, 0, 0, 12, 20, 60],
      width: 120,
      height: 12,
      ...item,
    })),
  }),
});

describe("PDF text search", () => {
  it("returns compact page-text offsets without retaining page geometry", async () => {
    const hits = await searchPdfPage(pageWithText([{ str: "Paris Montparnasse Montparnasse" }]), 3, "montparnasse");

    expect(hits).toHaveLength(2);
    expect(hits[0]).toMatchObject({ pageNumber: 3, start: 6, end: 18 });
    expect(hits[0].context).toContain("Montparnasse");
  });

  it("reads PDF.js text chunks without requiring a stream async iterator", async () => {
    const getTextContent = vi.fn().mockRejectedValue(new Error("Stream iterator unavailable"));
    const page = {
      getTextContent,
      streamTextContent: () => new ReadableStream({
        start(controller) {
          controller.enqueue({ items: [{ str: "Montant", hasEOL: true }] });
          controller.enqueue({ items: [{ str: "total" }] });
          controller.close();
        },
      }),
    };

    expect(await searchPdfPage(page, 1, "Montant total")).toHaveLength(1);
    expect(getTextContent).not.toHaveBeenCalled();
  });

  it("scans sequentially, reports partial results and is case-insensitive Unicode", async () => {
    const first = pageWithText([{ str: "Été à Paris" }]);
    const second = pageWithText([{ str: "PARIS le soir" }]);
    const progress = vi.fn();
    const document = {
      numPages: 2,
      getPage: vi.fn().mockImplementation((number: number) => Promise.resolve(number === 1 ? first : second)),
    };

    const hits = await searchPdfDocument(document, "paris", { onProgress: progress });

    expect(hits.map((hit) => hit.pageNumber)).toEqual([1, 2]);
    expect(progress).toHaveBeenLastCalledWith(expect.objectContaining({ pagesScanned: 2, totalPages: 2, hits }));
    expect(document.getPage).toHaveBeenCalledTimes(2);
  });

  it("stops before scanning additional pages when cancelled", async () => {
    const controller = new AbortController();
    const first = pageWithText([{ str: "première" }]);
    const document = {
      numPages: 3,
      getPage: vi.fn().mockImplementation(async (number: number) => {
        if (number === 1) controller.abort();
        return first;
      }),
    };

    await expect(searchPdfDocument(document, "première", { signal: controller.signal })).rejects.toMatchObject({ name: "AbortError" });
    expect(document.getPage).toHaveBeenCalledTimes(1);
  });
});

it("supports whole words, case sensitivity, expressions and page scope in the common matcher", async () => {
  const page = pageWithText([{ str: "Jean Jeanne JEAN Été" }]);
  expect(await searchPdfPage(page, 1, "Jean", undefined, { wholeWord: true })).toHaveLength(2);
  expect(await searchPdfPage(page, 1, "Jean", undefined, { wholeWord: true, caseSensitive: true })).toHaveLength(1);
  expect(await searchPdfPage(page, 1, "ete")).toHaveLength(0);
  const multiline = { getTextContent: async () => ({ items: [{ str: "Secret", hasEOL: true }, { str: "été" }] }) };
  expect(await searchPdfPage(multiline, 2, "Secret été")).toMatchObject([{ start: 0, end: 9, pageNumber: 2 }]);
  const getPage = vi.fn(async () => page);
  expect(await searchPdfDocument({ numPages: 3, getPage }, "Jean", { pageNumber: 2 })).toHaveLength(3);
  expect(getPage).toHaveBeenCalledExactlyOnceWith(2);
});

it("keeps original DOM offsets when NFC or lowercase normalization changes length", async () => {
  const hits = await searchPdfPage(pageWithText([{ str: "E\u0301té Jean" }]), 1, "Jean");
  expect(hits).toMatchObject([{ start: 5, end: 9 }]);
});
