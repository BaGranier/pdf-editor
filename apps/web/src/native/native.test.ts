import { describe, expect, it, vi } from "vitest";
import { invoke } from "@tauri-apps/api/core";
import { createInitialPagePlan } from "../organize/pagePlan";
import { change, dirty, initial } from "./history";
import { composeInput, connect, displayed, message, preview, save, type Source } from "./client";
import { canClose, newTab, update } from "./workspace";
import { createMark, pdfPoint, position, tools, type Tool } from "./edits";
import { loadPdfDocument } from "../pdf/documentLoading";

vi.mock("@tauri-apps/api/core", () => ({ invoke: vi.fn() }));
vi.mock("../pdf/documentLoading", () => ({ loadPdfDocument: vi.fn() }));
const pages = createInitialPagePlan("s1", "fixture.pdf", 3).pages;

describe("native single-document history", () => {
  it("keeps navigation clean, moves selection and reconciles only saved content", () => {
    const selected = change(initial(pages), 1);
    expect(dirty(selected)).toBe(false);
    const moved = change(change(selected, "rotate"), "earlier");
    expect(moved.index).toBe(0);
    expect(moved.pages[0]).toMatchObject({ sourcePageIndex: 1, rotation: 90 });
    const saved = change(moved, "saved");
    expect(dirty(saved)).toBe(false);
    const previous = change(saved, "undo");
    expect(previous.index).toBe(1);
    expect(dirty(previous)).toBe(true);
    expect(dirty(change(previous, "redo"))).toBe(false);
    expect(change(previous, "delete").future).toEqual([]);
  });
  it("cannot remove the last page or navigate past it", () => {
    const last = change(change(initial(pages), "delete"), "delete");
    expect(change(last, "delete")).toBe(last);
    expect(change(last, 1)).toBe(last);
    expect(last.pages[0].displayPageNumber).toBe(1);
  });
  it("transmits only deltas and no secondary effect", () => {
    const payload = composeInput(change(initial(pages), "rotate").pages, 8);
    expect(payload.plan.pages[0]).toEqual({ sourceDocumentId: "s1", sourcePageIndex: 0, rotation: 90 });
    expect(payload.occurrences[0].rotationDelta).toBe(90);
    expect(payload.plan.saveToOutputDir).toBe(false);
    expect(payload.planRevision).toBe(8);
  });
  it("refuses unknown engines and stale or partial confirmations", async () => {
    vi.mocked(invoke).mockResolvedValueOnce({ profile: "legacy" });
    await expect(connect()).rejects.toThrow();
    const status = {
      profile: "native",
      ipc: { major: 1, minor: 1 },
      capabilities: ["compose", "forms", "annotations", "native-text"],
    };
    vi.mocked(invoke).mockResolvedValueOnce({ ...status, engineBuild: "rust-flat-v1" });
    await expect(connect()).rejects.toThrow();
    vi.mocked(invoke).mockResolvedValueOnce({ ...status, engineBuild: "mupdf-1.27.2-rs-0.8.0" });
    await expect(connect()).resolves.toBe("mupdf-1.27.2-rs-0.8.0");
    vi.mocked(invoke).mockResolvedValueOnce({
      primary: { state: "committed", intent: { revision: 2 } },
      secondary: { state: "none" },
    });
    await expect(save(pages, 3)).rejects.toBe("CommitUnknown");
    expect(message("CommitUnknown")).toContain("incertaine");
    expect(message("Unsupported")).toContain("cette page");
    expect(message("Cancelled")).toContain("annulée");
  });
});

describe("workspace", () => {
  const tabs = ["a", "b", "c"].map((id) => newTab({ id, name: "same.pdf", pdf: { numPages: 3 } } as Source));
  it("isolates equal names, navigation, zoom and pending export acknowledgements", async () => {
    let all = update(tabs, "a", (t) => ({ ...t, zoom: 1.5, state: change(t.state, "rotate") }));
    const owner = all[0].source.id;
    const pending = Promise.resolve().then(() => {
      all = update(all, owner, (t) => ({ ...t, state: change(t.state, "saved") }));
    });
    all = update(all, "b", (t) => ({ ...t, state: change(change(t.state, 1), "delete") }));
    expect(all.map((t) => dirty(t.state))).toEqual([true, true, false]);
    const ask = vi.fn(() => false);
    expect(canClose(all, ask)).toBe(false);
    expect(ask).toHaveBeenCalledWith(expect.stringContaining("2 document"));
    await pending;
    expect(all.map((t) => dirty(t.state))).toEqual([false, true, false]);
    expect(all.map((t) => t.zoom)).toEqual([1.5, 1, 1]);
    expect(all[1].state.index).toBe(1);
    expect(change(all[0].state, "undo").pages[0].rotation).toBe(0);
    expect(canClose([all[0]], ask)).toBe(true);
    expect(ask).toHaveBeenCalledTimes(1);
    expect(
      update(all.slice(1), owner, () => {
        throw new Error();
      }),
    ).toEqual(all.slice(1));
  });
  it("renders the accepted copy once in output order", () => {
    const moved = change(change(initial(pages), "rotate"), "later");
    expect(displayed(moved.pages[1])).toMatchObject({ sourcePageIndex: 1, rotation: 0, id: pages[0].id });
  });
});
it("moves a range atomically and distinguishes repeated occurrences", () => {
  const range = change(initial(pages), { range: 1 });
  expect(dirty(range)).toBe(false);
  const moved = change(range, "later");
  expect(moved.pages.map((p) => p.sourcePageIndex)).toEqual([2, 0, 1]);
  expect(change(moved, "undo").pages).toEqual(pages);
  const copied = change(change(moved, "duplicate"), "blank");
  expect(new Set(composeInput(copied.pages, 3).occurrences.map((o) => o.occurrenceId)).size).toBe(5);
  expect(change(moved, "delete").pages).toHaveLength(1);
});

describe("native editing", () => {
  it("uses CSS units at any DPR and normalizes rotated drag and ink", () => {
    const view = {
      width: 400,
      height: 600,
      convertToPdfPoint: (x: number, y: number) => [12 + y / 2, 8 + x / 2],
    };
    const point = pdfPoint(view as never, { left: 10, top: 15, width: 200, height: 300 } as DOMRect, 60, 115);
    expect(point).toEqual([112, 58]);
    const ink = position(
      createMark("ink", [0, 0, 240, 180]),
      [
        [40, 60],
        [20, 70],
        [25, 90],
      ],
      false,
    );
    expect(ink.rect).toEqual([19, 59, 41, 91]);
    expect(ink.points[0]).toEqual([1, 0]);
    expect(
      position(
        ink,
        [
          [20, 70],
          [30, 90],
        ],
        true,
      ).rect,
    ).toEqual([29, 79, 51, 111]);
  });
  it.each(Object.keys(tools) as Tool[])("tracks %s by occurrence after reorder and undo", (kind) => {
    const edit = createMark(kind, [0, 0, 240, 180]);
    const item = { id: "mark", pageId: pages[0].id, edit };
    const marked = change(initial(pages), { items: [item] });
    const moved = change(marked, "later");
    expect(composeInput(moved.pages, 2, moved.items).changes[0].occurrenceId).toBe("p0");
    const saved = change(moved, "saved");
    expect(dirty(change(saved, "undo"))).toBe(true);
    expect(dirty(change(change(saved, "undo"), "redo"))).toBe(false);
    expect(change(saved, "delete").items).toHaveLength(0);
    expect(change(saved, "duplicate").items[1].pageId).not.toBe(item.pageId);
  });
  it("does not accept a broken preview or publish the wrong owner", async () => {
    const destroy = vi.fn();
    vi.mocked(invoke).mockClear().mockResolvedValueOnce([1, 2, 3]);
    vi.mocked(loadPdfDocument).mockReturnValueOnce({
      promise: Promise.resolve({ numPages: 2 }),
      destroy,
    } as never);
    await expect(preview({ rotations: [0, 0, 0] } as Source, pages, 1)).rejects.toBe("IntegrityFailed");
    expect(destroy).toHaveBeenCalledOnce();
    expect(invoke).toHaveBeenCalledTimes(1);
    expect(() =>
      composeInput(pages, 1, [
        { id: "field", pageId: "closed", edit: { type: "field", name: "code", value: "QA" } },
      ]),
    ).toThrow();
  });
});

it("binds the whole-form lock to the source even without page one, including cancelled saves", async () => {
  const { publish } = await import("./adapter");
  const source = { id: "s1", rotations: [0, 0, 0], revision: 0, formLocked: false } as Source;
  const lock = { id: "form-lock", type: "form_lock" as const, page: 1, locked: true as const,
    rect: { x0: 0, y0: 0, x1: 1, y1: 1 } };
  vi.mocked(invoke).mockClear().mockResolvedValueOnce([1]).mockResolvedValueOnce(undefined).mockRejectedValueOnce("Cancelled");
  vi.mocked(loadPdfDocument).mockReturnValueOnce({
    promise: Promise.resolve({ numPages: 1, getPage: async () => ({ rotate: 0 }) }), destroy: vi.fn(),
  } as never);
  await expect(publish(source, [pages[2]], [lock], {})).rejects.toBe("Cancelled");
  expect(invoke).toHaveBeenCalledTimes(3);
  const input = JSON.stringify(composeInput([pages[2]], 1, [], true));
  expect(JSON.parse(input).plan.formLocks).toEqual([{ sourceDocumentId: "s1", locked: true }]);
  for (const [, args] of vi.mocked(invoke).mock.calls) expect(args).toMatchObject({ input });
  await expect(publish({ ...source, formLocked: null }, pages, [lock], {})).rejects.toBe("Unsupported");
  expect(invoke).toHaveBeenCalledTimes(3);
});
