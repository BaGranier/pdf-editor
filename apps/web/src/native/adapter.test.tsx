import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SidebarNavigation } from "../components/SidebarNavigation";
import { pdfEditsReducer } from "../editing/state";
import type { AddTextEdit, PdfCommentEdit } from "../editing/types";
import { createInitialPagePlan } from "../organize/pagePlan";
import { fields, itemsFor } from "./adapter";
import { composeInput, type Source } from "./client";
import { toolReason, unavailable } from "./profile";

vi.mock("../pdf/documentLoading", () => ({ loadPdfDocument: vi.fn() }));

const plan = createInitialPagePlan("s", "test.pdf", 2);
const rect = { x0: 12, y0: 34, x1: 30, y1: 52 };
const note: PdfCommentEdit = {
  id: "n", type: "comment", source: "pdf", page: 2, rect, commentType: "text",
  nativeNote: { id: 32, original: "Initial" }, content: "Initial",
};

describe("shared desktop workspace", () => {
  it("keeps historical tools in their groups with separate reasons for protected and unported edits", () => {
    const source = { editError: "PermissionDenied", controls: [] } as unknown as Source;
    const onSelect = vi.fn();
    render(<SidebarNavigation activeTool="select" organizing={false} disabled={false}
      processingDisabled={false} imageDisabled={false} onSelect={onSelect} reason={tool => toolReason(tool, source)} />);
    const rail = within(screen.getByRole("navigation", { name: "Outils d'édition" }));
    fireEvent.click(rail.getByRole("button", { name: "Texte" }));
    const group = within(screen.getByRole("region", { name: "Outils Texte" }));
    const add = group.getByRole("button", { name: "Ajouter du texte" });
    expect(add).toBeDisabled();
    expect(add).toHaveAccessibleDescription(/protégé/);
    expect(group.getByRole("button", { name: "Lien" })).toHaveAccessibleDescription(unavailable);
    fireEvent.click(add);
    expect(onSelect).not.toHaveBeenCalled();
    fireEvent.click(rail.getByRole("button", { name: "Pages" }));
    expect(screen.getByRole("button", { name: "Afficher les miniatures" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Organiser" })).toBeDisabled();
  });

  it("maps a changed imported note to its original object across reorder and rotation", () => {
    const pages = [{ ...plan.pages[1], rotation: 90 as const }, plan.pages[0]];
    expect(itemsFor(pages, [note], {})).toEqual([]);
    const items = itemsFor(pages, [{ ...note, content: "Révisé" }], {});
    expect(composeInput(pages, 2, items).changes).toEqual([
      { occurrenceId: "p1", edit: { type: "note", id: 32, value: "Révisé" } },
    ]);
    const local = { ...note, nativeNote: undefined, source: "local" as const };
    expect(itemsFor(pages, [local], {})[0].edit).toMatchObject({ rect: [12, 34, 30, 52] });
    expect(itemsFor([pages[1]], [local], {})).toEqual([]);
  });

  it("keeps radio options attached to their widget rectangles", () => {
    const buttons = fields({ span: null, fields: [{
      name: "group", fieldType: "radio", value: "A", options: ["A", "B"], readOnly: false,
      rect: [0, 0, 20, 20], widgets: [[0, 0, 20, 20], [12, 34, 30, 52]],
    }] }, 1);
    expect(buttons[1]).toMatchObject({ buttonValue: "B", pageIndex: 1, rect });
    expect(buttons[0].id).not.toBe(buttons[1].id);
  });

  it("restores plans and edits together and keeps each document's saved revision", () => {
    const other = pdfEditsReducer({}, { type: "add", documentId: "t", edit: note });
    const moved = pdfEditsReducer(other, { type: "organize", documentId: "s", plan });
    const added = pdfEditsReducer(moved, { type: "add", documentId: "s", edit: note });
    const saved = pdfEditsReducer(added, { type: "mark_saved", documentId: "s" });
    const back = pdfEditsReducer(saved, { type: "undo", documentId: "s" });
    expect(back.s).toMatchObject({ plan, edits: [], isDirty: true });
    expect(pdfEditsReducer(back, { type: "undo", documentId: "s" }).s.plan).toBeUndefined();
    const redo = pdfEditsReducer(back, { type: "redo", documentId: "s" });
    expect(redo.s).toMatchObject({ plan, edits: [note], isDirty: false });
    expect(redo.t).toBe(other.t);
  });
});

describe("native Courier layout in PDF points", () => {
  const block = {
    type: "add_text" as const, id: "txt", page: 2, text: "QA (1)",
    rect: { x0: 12, y0: 8, x1: 50, y1: 20.5 },
    style: { fontFamily: "Courier", fontSize: 10, color: "#112233", bold: false },
  };
  it("exports a distinct one-line text object at the exact fit boundary alongside a note", () => {
    const local = { ...note, nativeNote: undefined, source: "local" as const };
    const items = itemsFor(plan.pages, [block, local], {});
    expect(items.map(i => i.edit)).toMatchObject([
      { kind: "text", size: 10, rect: [12, 8, 50, 20.5], text: "QA (1)" },
      { kind: "comment", text: "Initial" },
    ]);
    const long = { ...block, text: "x".repeat(256), rect: { ...block.rect, x1: 1600 } };
    expect(itemsFor(plan.pages, [long], {})).toHaveLength(1);
    expect(() => itemsFor(plan.pages, [{ ...long, text: long.text + "x" }], {})).toThrow(/256/);
  });
  it("rejects wrapping, unsupported glyphs, fonts and insufficient room before IPC", () => {
    for (const patch of [
      { rect: { ...block.rect, x1: 49.99 } }, { rect: { ...block.rect, y1: 20.49 } },
      { style: { ...block.style, fontSize: 11 } }, { text: "QA (1) " },
    ]) expect(() => itemsFor(plan.pages, [{ ...block, ...patch }], {})).toThrow(/dépasse/);
    expect(itemsFor(plan.pages, [{ ...block, text: "Été" }], {})[0].edit).toMatchObject({ text: "Été" });
    for (const text of ["漢", "a\nb", "€", "\u00ad"])
      expect(() => itemsFor(plan.pages, [{ ...block, text }], {})).toThrow(/ASCII/);
    expect(() => itemsFor(plan.pages, [{ ...block, style: { ...block.style, bold: true } }], {})).toThrow(/Courier/);
  });
});

it("keeps the owner and its edits separate when an imported page moves first", () => {
  const imported = { ...plan.pages[1], sourceDocumentId: "donor", id: "donor:page:1-import7", importRotation: 90 };
  const pages = [imported, ...plan.pages];
  const items = itemsFor(pages, [{ ...note, content: "Corrigé" }], {});
  expect(items.map(i => i.pageId)).toEqual(["s:page:1"]);
  expect(composeInput(pages, 3, items)).toMatchObject({
    ownerId: "s", changes: [{ occurrenceId: "p1" }],
  });
  expect(composeInput(pages, 3).occurrences.map(o => o.occurrenceId)).toEqual(["p1-import7", "p0", "p1"]);
});

it("copies prior edits atomically and exports later edit changes by occurrence after rotation and history", () => {
  const [original, other] = plan.pages;
  const copy = { ...original, id: "s:page:0-copy1", displayPageNumber: 2 };
  const add = (id: string, text: string, occurrenceId: string): AddTextEdit => ({
    id, text, occurrenceId, type: "add_text", page: 1,
    rect: { x0: 14, y0: 20, x1: 180, y1: 55 },
    style: { fontFamily: "Courier", fontSize: 10, color: "#112233", bold: false },
  });
  const text = add("before", "SHARED INITIAL", original.id);
  let state = pdfEditsReducer({}, { type: "add", documentId: "s", edit: text });
  state = pdfEditsReducer(state, { type: "mark_saved", documentId: "s" });
  state = pdfEditsReducer(state, {
    type: "organize", documentId: "s",
    plan: { ...plan, pages: [original, copy, { ...other, displayPageNumber: 3 }] },
    copies: [{ from: original.id, to: copy.id }],
  });
  const copied = state.s.edits.find(edit => edit.occurrenceId === copy.id)! as AddTextEdit;
  expect(copied.id).not.toBe(text.id);
  expect(copied.text).toBe(text.text);
  state = pdfEditsReducer(state, { type: "undo", documentId: "s" });
  expect(state.s).toMatchObject({ isDirty: false, edits: [text] });
  state = pdfEditsReducer(state, { type: "redo", documentId: "s" });
  expect(state.s.edits).toHaveLength(2);
  state = pdfEditsReducer(state, {
    type: "organize", documentId: "s", plan: { ...plan, pages: [
      { ...copy, rotation: 90, displayPageNumber: 1 }, { ...original, displayPageNumber: 2 }, { ...other, displayPageNumber: 3 },
    ] },
  });
  state = pdfEditsReducer(state, { type: "replace", documentId: "s", edit: { ...copied, text: "COPY ONLY" } });
  state = pdfEditsReducer(state, { type: "replace", documentId: "s", edit: { ...text, text: "ORIGINAL ONLY" } });
  const dirtyState = state;
  expect(state.s.isDirty).toBe(true);
  state = pdfEditsReducer(state, { type: "undo", documentId: "s" });
  expect(state.s.edits).toContain(text);
  state = pdfEditsReducer(state, { type: "redo", documentId: "s" });
  const pages = state.s.plan!.pages;
  const request = composeInput(pages, 1, itemsFor(pages, state.s.edits, {}));
  expect(request.occurrences.map(({ occurrenceId, rotationDelta }) => [occurrenceId, rotationDelta])).toEqual([
    ["p0-copy1", 90], ["p0", 0], ["p1", 0],
  ]);
  expect(request.changes).toMatchObject([
    { occurrenceId: "p0-copy1", edit: { text: "COPY ONLY" } },
    { occurrenceId: "p0", edit: { text: "ORIGINAL ONLY" } },
  ]);
  expect(state.s.edits).toBe(dirtyState.s.edits);
});

it("includes arrow wings in the export footprint and keeps the fill separate", () => {
  const shape = { id: "s", type: "shape" as const, page: 1, shapeType: "rectangle" as const, rect,
    style: { strokeColor: "#123456", fillColor: "#ff0000", strokeWidth: 2, opacity: 1 } };
  const [box, arrow] = itemsFor(plan.pages, [shape, { ...shape, id: "a", shapeType: "line",
    lineStyle: "arrow", start: { x: 12, y: 34 }, end: { x: 30, y: 34 } }], {});
  expect(box.edit).toMatchObject({fill: [255, 0, 0]});
  expect(arrow.edit).toMatchObject({kind: "arrow", rect: [11, 29, 31, 39]});
});
