import { act, cleanup, render, waitFor } from "@testing-library/react";
import type { PDFDocumentProxy } from "pdfjs-dist";
import { afterEach, expect, it, vi } from "vitest";
import { createInitialPagePlan } from "../organize/pagePlan";
import { OrganizePageThumbnail } from "./OrganizePageThumbnail";

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

it("keeps a painted frame or a visible placeholder after a lazy tile leaves the render margin", async () => {
  vi.stubEnv("VITE_LINUX_DESKTOP", "1");
  let visibility: (intersecting: boolean) => void = () => undefined;
  vi.stubGlobal("IntersectionObserver", class {
    constructor(callback: IntersectionObserverCallback) {
      visibility = (isIntersecting) => callback([{ isIntersecting }] as IntersectionObserverEntry[], this as unknown as IntersectionObserver);
    }
    observe() {}
    disconnect() {}
  });
  const paint = vi.fn(() => ({ promise: Promise.resolve(), cancel: vi.fn() }));
  const pdfDocument = { getPage: vi.fn().mockResolvedValue({
    rotate: 0,
    getViewport: () => ({ width: 144, height: 192 }),
    render: paint,
  }) } as unknown as PDFDocumentProxy;
  const [page] = createInitialPagePlan("first", "test.pdf", 1).pages;
  const { container } = render(<OrganizePageThumbnail pdfDocument={pdfDocument} page={page} intrinsic />);

  act(() => visibility(true));
  const canvas = container.querySelector("canvas")!;
  await waitFor(() => {
    expect(paint).toHaveBeenCalledOnce();
    expect(canvas.width).toBe(144);
    expect(container.querySelector(".organize-thumbnail__placeholder")).toBeNull();
  });
  act(() => visibility(false));
  const placeholder = container.querySelector(".organize-thumbnail__placeholder");
  expect(canvas.width > 0 && canvas.height > 0 || placeholder !== null).toBe(true);
});
