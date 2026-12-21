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

import { canClose, newTab, update } from "./workspace";
import { displayed, type Source } from "./client";

describe("workspace", () => {
  const tabs = ["a","b","c"].map(id => newTab({id, name: "same.pdf", pdf: {numPages: 3}} as Source));
  it("isolates equal names, navigation, zoom and pending export acknowledgements", async () => {
    let all = update(tabs, "a", t => ({...t, zoom: 1.5, state: change(t.state, "rotate")}));
    const owner = all[0].source.id;
    const pending = Promise.resolve().then(() => {
      all = update(all, owner, t => ({...t, state: change(t.state, "saved")}));
    });
    all = update(all, "b", t => ({...t, state: change(change(t.state, 1), "delete")}));
    expect(all.map(t => dirty(t.state))).toEqual([true,true,false]);
    const ask = vi.fn(() => false);
    expect(canClose(all, ask)).toBe(false);
    expect(ask).toHaveBeenCalledWith(expect.stringContaining("2 document"));
    await pending;
    expect(all.map(t => dirty(t.state))).toEqual([false,true,false]);
    expect(all.map(t => t.zoom)).toEqual([1.5,1,1]);
    expect(all[1].state.index).toBe(1);
    expect(change(all[0].state,"undo").pages[0].rotation).toBe(0);
    expect(canClose([all[0]], ask)).toBe(true);
    expect(ask).toHaveBeenCalledTimes(1);
    expect(update(all.slice(1),owner,()=>{throw new Error();})).toEqual(all.slice(1));
  });
  it("renders the accepted copy once in output order", () => {
    const moved = change(change(initial(pages),"rotate"),"later");
    expect(displayed(moved.pages[1])).toMatchObject({sourcePageIndex:1, rotation:0, id:pages[0].id});
  });
});
it("moves a range atomically and distinguishes repeated occurrences", () => {
  const range = change(initial(pages), {range:1});
  expect(dirty(range)).toBe(false);
  const moved = change(range,"later");
  expect(moved.pages.map(p => p.sourcePageIndex)).toEqual([2,0,1]);
  expect(change(moved,"undo").pages).toEqual(pages);
  const copied = change(change(moved,"duplicate"),"blank");
  expect(new Set(composeInput(copied.pages,3).occurrences.map(o=>o.occurrenceId)).size).toBe(5);
  expect(change(moved,"delete").pages).toHaveLength(1);
});
