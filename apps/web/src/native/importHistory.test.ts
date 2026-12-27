import { expect, it } from "vitest";
import { pdfEditsReducer, type PdfEditsByDocument } from "../editing/state";
import { createInitialPagePlan } from "../organize/pagePlan";
import { dependsOn } from "./importHistory";

it("prevents cyclic imports through earlier and redoable multi-source plans", () => {
  let histories: PdfEditsByDocument = {};
  for (const [owner, donor] of [["a", "b"], ["b", "c"]]) {
    const plan = createInitialPagePlan(owner, owner, 1);
    plan.pages.push(...createInitialPagePlan(donor, donor, 1).pages);
    histories = pdfEditsReducer(histories, { type: "organize", documentId: owner, plan });
  }
  histories = pdfEditsReducer(histories, { type: "undo", documentId: "a" });
  histories = pdfEditsReducer(histories, {
    type: "organize", documentId: "b", plan: createInitialPagePlan("b", "b", 1),
  });
  expect(dependsOn(histories, "a", "c")).toBe(true);
  expect(dependsOn(histories, "c", "a")).toBe(false);
  expect(dependsOn(histories, "a", "d")).toBe(false);
});
