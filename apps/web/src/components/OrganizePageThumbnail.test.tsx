import { act, cleanup, render, waitFor } from "@testing-library/react";
import type { PdfEdit } from "../editing/types";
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

it("discards an old render after rotation and reuses only the matching source bitmap", async () => {
  const pending: Array<() => void> = [];
  const cancel = vi.fn();
  const paint = vi.fn(() => ({ promise: new Promise<void>(resolve => pending.push(resolve)), cancel }));
  const getPage = vi.fn().mockResolvedValue({
    rotate: 0,
    getViewport: ({ rotation }: { rotation: number }) => ({ width: rotation ? 192 : 144, height: rotation ? 144 : 192, rotation }),
    render: paint,
  });
  const pdfDocument = { getPage } as unknown as PDFDocumentProxy;
  const [page] = createInitialPagePlan("race", "test.pdf", 1).pages;
  const { container, rerender, unmount } = render(<OrganizePageThumbnail pdfDocument={pdfDocument} page={page} intrinsic />);
  await waitFor(() => expect(pending).toHaveLength(1));
  rerender(<OrganizePageThumbnail pdfDocument={pdfDocument} page={{ ...page, rotation: 90 }} intrinsic />);
  await waitFor(() => expect(pending).toHaveLength(2));
  await act(async () => pending[1]());
  const canvas = container.querySelector("canvas")!;
  expect(canvas.width).toBe(192);
  await act(async () => pending[0]());
  expect(canvas.width).toBe(192);
  expect(cancel).toHaveBeenCalled();
  unmount();
  const next = render(<OrganizePageThumbnail pdfDocument={pdfDocument} page={{ ...page, rotation: 90 }} intrinsic />);
  await waitFor(() => expect(next.container.querySelector("canvas")!.width).toBe(192));
  expect(paint).toHaveBeenCalledTimes(2);
  const otherDocument = { getPage } as unknown as PDFDocumentProxy;
  next.rerender(<OrganizePageThumbnail pdfDocument={otherDocument} page={{ ...page, rotation: 90 }} intrinsic />);
  await waitFor(() => expect(paint).toHaveBeenCalledTimes(3));
});

it("does not repaint unaffected pages for occurrence edits and separates a blank from its source", async () => {
  const paint = vi.fn(() => ({ promise: Promise.resolve(), cancel: vi.fn() }));
  const getPage = vi.fn().mockResolvedValue({
    rotate: 0,
    getViewport: () => ({ width: 144, height: 192, rotation: 0 }),
    render: paint,
  });
  const pdfDocument = { getPage } as unknown as PDFDocumentProxy;
  const [first, second] = createInitialPagePlan("separate", "test.pdf", 2).pages;
  const view = (edits: PdfEdit[]) => <><OrganizePageThumbnail pdfDocument={pdfDocument} page={first} edits={edits} intrinsic /><OrganizePageThumbnail pdfDocument={pdfDocument} page={second} intrinsic /></>;
  const { rerender } = render(view([]));
  await waitFor(() => expect(paint).toHaveBeenCalledTimes(2));
  rerender(view([{ id: "field", type: "form_field", page: 1, rect: { x0: 0, y0: 0, x1: 10, y1: 10 }, fieldName: "field", value: "new" }]));
  expect(paint).toHaveBeenCalledTimes(2);
  rerender(<OrganizePageThumbnail pdfDocument={pdfDocument} page={{ ...first, id: "separate:page:0-blank-1" }} intrinsic />);
  await waitFor(() => expect(document.querySelector('[aria-label="Miniature de page vierge"] canvas')?.getAttribute("width")).toBe("144"));
  expect(paint).toHaveBeenCalledTimes(2);
});

it("shows edited checkbox and radio values on their matching widgets", async () => {
  const pdfDocument = { getPage: vi.fn().mockResolvedValue({
    rotate: 0,
    getViewport: () => ({ width: 144, height: 192, rotation: 0, transform: [0.24, 0, 0, -0.24, 0, 192], viewBox: [0, 0, 600, 800], convertToViewportPoint: (x: number, y: number) => [x * 0.24, 192 - y * 0.24] }),
    render: () => ({ promise: Promise.resolve(), cancel: vi.fn() }),
  }) } as unknown as PDFDocumentProxy;
  const [page] = createInitialPagePlan("forms", "test.pdf", 1).pages;
  const rect = { x0: 10, y0: 10, x1: 30, y1: 30 };
  const common = { pageIndex: 0, rect, value: "Off", readOnly: false, required: false, multiline: false, editable: true, options: [] };
  const fields = [
    { ...common, id: "check", name: "check", fieldType: "checkbox" as const, buttonValue: "Yes" },
    { ...common, id: "radio-a", name: "radio", fieldType: "radio" as const, buttonValue: "A" },
    { ...common, id: "radio-b", name: "radio", fieldType: "radio" as const, buttonValue: "B" },
  ];
  const edits: PdfEdit[] = [
    { id: "check-edit", type: "form_field", page: 1, rect, fieldName: "check", value: "Yes" },
    { id: "radio-edit", type: "form_field", page: 1, rect, fieldName: "radio", value: "B" },
  ];
  const { container } = render(<OrganizePageThumbnail pdfDocument={pdfDocument} page={page} intrinsic edits={edits} formFields={fields} />);
  await waitFor(() => expect(container.textContent).toContain("✓"));
  expect(container.textContent).toContain("●");
  expect(container.textContent).not.toContain("Yes");
  expect(container.textContent).not.toContain("Off");
  expect(container.querySelectorAll(".organize-thumbnail__overlay span")).toHaveLength(3);
});

it("keeps overlapping added text and shapes in edit order without repainting the source", async () => {
  const paint = vi.fn(() => ({ promise: Promise.resolve(), cancel: vi.fn() }));
  const pdfDocument = { getPage: vi.fn().mockResolvedValue({
    rotate: 0,
    getViewport: () => ({ width: 144, height: 192, rotation: 0, transform: [0.24, 0, 0, -0.24, 0, 192], viewBox: [0, 0, 600, 800], convertToViewportPoint: (x: number, y: number) => [x * 0.24, 192 - y * 0.24] }),
    render: paint,
  }) } as unknown as PDFDocumentProxy;
  const [page] = createInitialPagePlan("layers", "test.pdf", 1).pages;
  const rect = { x0: 10, y0: 10, x1: 110, y1: 60 };
  const text: PdfEdit = { id: "text", type: "add_text", page: 1, rect, text: "overlap", style: { fontFamily: "Helvetica", fontSize: 12, color: "#000000", bold: false } };
  const shape: PdfEdit = { id: "shape", type: "shape", page: 1, rect, shapeType: "rectangle", style: { strokeColor: "#000000", strokeWidth: 1, fillColor: "#ff0000" } };
  const view = (edits: PdfEdit[]) => <OrganizePageThumbnail pdfDocument={pdfDocument} page={page} intrinsic edits={edits} />;
  const { container, rerender } = render(view([text, shape]));
  await waitFor(() => expect(container.querySelectorAll(".pdf-edit-object")).toHaveLength(2));
  const assertOrder = (textFirst: boolean) => {
    const objects = [...container.querySelectorAll<HTMLElement>(".pdf-edit-object")];
    expect(objects.map(object => object.style.zIndex)).toEqual(["0", "1"]);
    expect(objects[0].textContent?.includes("overlap")).toBe(textFirst);
    expect(objects[1].textContent?.includes("overlap")).toBe(!textFirst);
    expect(objects[textFirst ? 1 : 0].querySelector(".pdf-shape-edit")).not.toBeNull();
  };
  assertOrder(true);
  rerender(view([shape, text]));
  assertOrder(false);
  expect(paint).toHaveBeenCalledOnce();
});
