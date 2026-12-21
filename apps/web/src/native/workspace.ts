import { createInitialPagePlan } from "../organize/pagePlan";
import type { Source } from "./client";
import { initial, dirty, type History } from "./history";

export type Tab = {
  editing?: boolean;
  selection?: string;
  source: Source;
  state: History;
  zoom: number;
  notice: string;
};
export function newTab(source: Source): Tab {
  return {
    source,
    state: initial(createInitialPagePlan(source.id, source.name, source.pdf.numPages).pages),
    zoom: 1,
    notice: "",
  };
}

export function update(tabs: Tab[], id: string, patch: (tab: Tab) => Tab) {
  return tabs.map((tab) => (tab.source.id === id ? patch(tab) : tab));
}

export function canClose(tabs: Tab[], ask: (prompt: string) => boolean) {
  const count = tabs.filter((t) => dirty(t.state)).length;
  return !count || ask(`Fermer sans exporter les modifications de ${count} document(s) ?`);
}
