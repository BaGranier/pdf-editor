import type { PageViewport } from "pdfjs-dist";
import type { PdfFormFieldResponse } from "./contract";

export const tools = {
  comment: "Commentaire",
  text: "Texte",
  rectangle: "Rectangle",
  ellipse: "Ellipse",
  line: "Ligne",
  arrow: "Flèche",
  highlight: "Surligner",
  underline: "Souligner",
  strikeout: "Barrer",
  ink: "Dessin libre",
  signature: "Signature visuelle",
  watermark: "Filigrane",
};
export type Tool = keyof typeof tools;
export type Rect = [number, number, number, number];
export type Point = [number, number];
export type Field = Pick<PdfFormFieldResponse, "name" | "fieldType" | "readOnly"> & {
  rect: Rect;
  value: string;
  options: string[];
  widgets?: Rect[];
};
export type Controls = { notes?: { id: number; rect: Rect; content: string; author: string }[]; fields: Field[]; span: { text: string; rect: Rect } | null };
export type Mark = {
  type: "mark";
  author?: string;
  angle?: number;
  offset?: Point;
  kind: Tool;
  rect: Rect;
  text: string;
  color: [number, number, number];
  fill?: [number, number, number];
  opacity: number;
  size: number;
  points: Point[];
};
export type Edit =
  | Mark
  | { type: "note"; id: number; value: string }
  | { type: "field"; name: string; value: string }
  | { type: "replace"; original: string; value: string };
export type Item = { id: string; pageId: string; edit: Edit };

export const handwriting = (kind: Tool) => kind === "signature" || kind === "ink";
export const caption = (kind: Tool) => ["comment", "text", "watermark"].includes(kind);

export function createMark(kind: Tool, view: number[]): Mark {
  const [x, y, r, t] = view;
  const w = Math.min(kind === "comment" ? 22 : 120, (r - x) * 0.8);
  const h = Math.min(22, (t - y) * 0.8);
  const left = (x + r - w) / 2,
    bottom = (y + t - h) / 2;
  return {
    type: "mark",
    kind,
    rect: [left, bottom, left + w, bottom + h],
    points: [],
    size: caption(kind) ? 12 : 2,
    opacity: kind === "highlight" || kind === "watermark" ? 0.35 : 1,
    color: kind === "highlight" || kind === "comment" ? [245, 182, 24] : [32, 78, 160],
    text: kind === "watermark" ? "COPIE" : "",
  };
}

export function pdfPoint(view: PageViewport, box: DOMRect, x: number, y: number): Point {
  // Pointer events are CSS pixels. DPR applies only to the canvas backing store.
  const [u, v] = view.convertToPdfPoint(
    ((x - box.left) * view.width) / box.width,
    ((y - box.top) * view.height) / box.height,
  );
  return [u, v];
}

export function position(mark: Mark, path: Point[], move: boolean): Mark {
  const [x, y, r, t] = mark.rect;
  const [u, v] = path[0],
    [a, b] = path[path.length - 1];
  if (move) return { ...mark, rect: [x + a - u, y + b - v, r + a - u, t + b - v] };
  if (handwriting(mark.kind)) {
    const xs = path.map((p) => p[0]),
      ys = path.map((p) => p[1]);
    const l = Math.min(...xs),
      bottom = Math.min(...ys);
    const w = Math.max(1, Math.max(...xs) - l),
      h = Math.max(1, Math.max(...ys) - bottom);
    const d = mark.size / 2;
    return {
      ...mark,
      rect: [l - d, bottom - d, l + w + d, bottom + h + d],
      points: path.map(([px, py]) => [(px - l) / w, (py - bottom) / h]),
    };
  }
  if (Math.abs(u - a) < 2 || Math.abs(v - b) < 2) return { ...mark, rect: [u, v - (t - y), u + r - x, v] };
  return { ...mark, rect: [Math.min(u, a), Math.min(v, b), Math.max(u, a), Math.max(v, b)] };
}
