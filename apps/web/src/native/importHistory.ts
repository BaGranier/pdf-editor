import type { PdfEditsByDocument } from "../editing/state";

// A source must survive every plan that can still be restored by Undo or Redo.
// Reject the edge that would prevent all participants from closing their tabs.
export function dependsOn(histories: PdfEditsByDocument, owner: string, target: string): boolean {
  const pending = [owner];
  const visited = new Set<string>();
  while (pending.length) {
    const id = pending.pop()!;
    if (id === target) return true;
    if (visited.has(id)) continue;
    visited.add(id);
    const history = histories[id];
    if (!history) continue;
    const donors = new Set<string>();
    for (const snapshot of [history, ...history.past, ...history.future]) {
      for (const page of snapshot.plan?.pages ?? []) {
        if (!visited.has(page.sourceDocumentId)) donors.add(page.sourceDocumentId);
      }
    }
    pending.push(...donors);
  }
  return false;
}
