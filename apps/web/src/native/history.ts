import { moveOrganizedPageByIndex, renumberOrganizedPages, rotatePage, type OrganizedPage } from "../organize/pagePlan";

type Snapshot = { pages: OrganizedPage[]; index: number };
export type History = Snapshot & { past: Snapshot[]; future: Snapshot[]; saved: string; revision: number };
export type Action = "undo" | "redo" | "rotate" | "delete" | "earlier" | "later" | "saved" | number;

function signature(pages: OrganizedPage[]) {
  return pages.map(p => p.sourcePageIndex + "/" + p.rotation).join(",");
}
export function initial(pages: OrganizedPage[]): History {
  return {pages, index: 0, past: [], future: [], saved: signature(pages), revision: 0};
}
export function dirty(state: History) {
  return signature(state.pages) !== state.saved;
}
export function change(state: History, action: Action): History {
  const {pages, index, past, future} = state;
  const snapshot = {pages, index};
  const revision = state.revision + 1;
  if (typeof action === "number") return pages[action] ? {...state, index: action} : state;
  if (action === "saved") return {...state, saved: signature(pages)};
  if (action === "undo") return past.length ? {...state, ...past[past.length - 1], revision,
    past: past.slice(0, -1), future: [snapshot, ...future]} : state;
  if (action === "redo") return future.length ? {...state, ...future[0], revision,
    past: [...past, snapshot], future: future.slice(1)} : state;
  if (!pages.length || (action === "delete" && pages.length === 1)) return state;
  const next = {...state, revision, past: [...past.slice(-99), snapshot], future: []};
  if (action === "rotate") return {...next, pages: pages.map((p, i) => i === index ? {...p, rotation: rotatePage(p.rotation, 90)} : p)};
  if (action === "delete") return {...next, index: Math.min(index, pages.length - 2),
    pages: renumberOrganizedPages(pages.filter((_, i) => i !== index))};
  const to = index + (action === "earlier" ? -1 : 1);
  return pages[to] ? {...next, index: to, pages: moveOrganizedPageByIndex(pages, index, to)} : state;
}
