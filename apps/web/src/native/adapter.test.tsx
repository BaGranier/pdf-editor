import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SidebarNavigation } from "../components/SidebarNavigation";
import { pdfEditsReducer } from "../editing/state";
import type { PdfCommentEdit } from "../editing/types";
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

it("includes arrow wings in the export footprint and keeps the fill separate", () => {
  const shape = { id: "s", type: "shape" as const, page: 1, shapeType: "rectangle" as const, rect,
    style: { strokeColor: "#123456", fillColor: "#ff0000", strokeWidth: 2, opacity: 1 } };
  const [box, arrow] = itemsFor(plan.pages, [shape, { ...shape, id: "a", shapeType: "line",
    lineStyle: "arrow", start: { x: 12, y: 34 }, end: { x: 30, y: 34 } }], {});
  expect(box.edit).toMatchObject({fill: [255, 0, 0]});
  expect(arrow.edit).toMatchObject({kind: "arrow", rect: [11, 29, 31, 39]});
});
