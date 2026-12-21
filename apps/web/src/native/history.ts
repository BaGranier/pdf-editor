import type { Item } from "./edits";
import { renumberOrganizedPages, rotatePage, type OrganizedPage } from "../organize/pagePlan";

type Snapshot = { items: Item[]; pages: OrganizedPage[]; index: number; anchor: number };
export type History = Snapshot & { past: Snapshot[]; future: Snapshot[]; saved: string; revision: number };
export type Action =
  | "undo"
  | "redo"
  | "rotate"
  | "delete"
  | "earlier"
  | "later"
  | "saved"
  | "duplicate"
  | "blank"
  | { items: Item[] }
  | { range: number }
  | number;

function signature(pages: OrganizedPage[], items: Item[]) {
  return pages.map((p) => p.id + "/" + p.rotation).join(",") + JSON.stringify(items);
}
export function initial(pages: OrganizedPage[]): History {
  return {
    items: [],
    pages,
    index: 0,
    anchor: 0,
    past: [],
    future: [],
    saved: signature(pages, []),
    revision: 0,
  };
}
export function dirty(state: History) {
  return signature(state.pages, state.items) !== state.saved;
}
export function change(state: History, action: Action): History {
  const { pages, index, past, future } = state;
  const snapshot = { items: state.items, pages, index, anchor: state.anchor };
  const revision = state.revision + 1;
  if (typeof action === "number") return pages[action] ? { ...state, index: action, anchor: action } : state;
  if (typeof action === "object" && "range" in action)
    return pages[action.range] ? { ...state, index: action.range } : state;
  if (action === "saved") return { ...state, saved: signature(pages, state.items) };
  if (action === "undo")
    return past.length
      ? {
          ...state,
          ...past[past.length - 1],
          revision,
          past: past.slice(0, -1),
          future: [snapshot, ...future],
        }
      : state;
  if (action === "redo")
    return future.length
      ? { ...state, ...future[0], revision, past: [...past, snapshot], future: future.slice(1) }
      : state;
  if (!pages.length || (action === "delete" && pages.length === 1)) return state;
  const next = { ...state, revision, past: [...past.slice(-99), snapshot], future: [] };
  if (typeof action === "object") return { ...next, items: action.items };
  const first = Math.min(index, state.anchor);
  const last = Math.max(index, state.anchor);
  if (action === "rotate")
    return {
      ...next,
      pages: pages.map((p, i) =>
        i >= first && i <= last ? { ...p, rotation: rotatePage(p.rotation, 90) } : p,
      ),
    };
  if (action === "delete") {
    const rest = pages.filter((_, i) => i < first || i > last);
    const selected = Math.min(first, rest.length - 1);
    return rest.length
      ? {
          ...next,
          index: selected,
          anchor: selected,
          items: state.items.filter((item) => rest.some((p) => p.id === item.pageId)),
          pages: renumberOrganizedPages(rest),
        }
      : state;
  }
  const reordered = pages.slice();
  if (action === "duplicate" || action === "blank") {
    if (pages.length >= 500) return state;
    const page = pages[index];
    const kind = action === "blank" || page.id.includes("-blank") ? "blank" : "copy";
    const id = page.sourceDocumentId + ":page:" + page.sourcePageIndex + "-" + kind + revision;
    reordered.splice(index + 1, 0, { ...page, id });
    const items =
      action === "blank"
        ? state.items
        : [
            ...state.items,
            ...state.items
              .filter((item) => item.pageId === page.id)
              .map((item) => ({ ...item, pageId: id })),
          ];
    return { ...next, items, index: index + 1, anchor: index + 1, pages: renumberOrganizedPages(reordered) };
  }
  const step = action === "earlier" ? -1 : 1;
  if (!pages[first + step] || !pages[last + step]) return state;
  const group = reordered.splice(first, last - first + 1);
  reordered.splice(first + step, 0, ...group);
  return {
    ...next,
    index: index + step,
    anchor: state.anchor + step,
    pages: renumberOrganizedPages(reordered),
  };
}
