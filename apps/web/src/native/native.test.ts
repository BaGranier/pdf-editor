import { describe, expect, it, vi } from "vitest";
import { invoke } from "@tauri-apps/api/core";
import { createInitialPagePlan } from "../organize/pagePlan";
import { change, dirty, initial } from "./history";
import { composeInput, connect, message, save } from "./client";

vi.mock("@tauri-apps/api/core", () => ({ invoke: vi.fn() }));
vi.mock("../pdf/documentLoading", () => ({ loadPdfDocument: vi.fn() }));
const pages = createInitialPagePlan("s1", "fixture.pdf", 3).pages;

describe("native single-document history", () => {
  it("keeps navigation clean, moves selection and reconciles only saved content", () => {
    const selected = change(initial(pages), 1);
    expect(dirty(selected)).toBe(false);
    const moved = change(change(selected, "rotate"), "earlier");
    expect(moved.index).toBe(0);
    expect(moved.pages[0]).toMatchObject({sourcePageIndex: 1, rotation: 90});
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
    expect(payload.plan.pages[0]).toEqual({sourceDocumentId: "s1", sourcePageIndex: 0, rotation: 90});
    expect(payload.occurrences[0].rotationDelta).toBe(90);
    expect(payload.plan.saveToOutputDir).toBe(false);
    expect(payload.planRevision).toBe(8);
  });
  it("refuses unknown engines and stale or partial confirmations", async () => {
    vi.mocked(invoke).mockResolvedValueOnce({profile: "legacy"});
    await expect(connect()).rejects.toThrow();
    const status = {profile: "native", ipc: {major: 1, minor: 0}, capabilities: ["compose"]};
    vi.mocked(invoke).mockResolvedValueOnce({...status, engineBuild: "rust-flat-v1"});
    await expect(connect()).rejects.toThrow();
    vi.mocked(invoke).mockResolvedValueOnce({...status, engineBuild: "mupdf-1.27.2-rs-0.8.0"});
    await expect(connect()).resolves.toBe("mupdf-1.27.2-rs-0.8.0");
    vi.mocked(invoke).mockResolvedValueOnce({primary: {state: "committed", intent: {revision: 2}}, secondary: {state: "none"}});
    await expect(save(pages, 3)).rejects.toBe("CommitUnknown");
    expect(message("CommitUnknown")).toContain("incertaine");
    expect(message("Unsupported")).toContain("formulaires");
    expect(message("Cancelled")).toContain("annulée");
  });
});
