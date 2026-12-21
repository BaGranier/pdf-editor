import { useRef, useState, type PointerEvent } from "react";
import { createPortal } from "react-dom";
import type { PageViewport } from "pdfjs-dist";
import { ColorPicker } from "../components/ColorPicker";
import {
  caption,
  createMark,
  handwriting,
  pdfPoint,
  position,
  tools,
  type Controls,
  type Edit,
  type Item,
  type Mark,
  type Point,
  type Rect,
  type Tool,
} from "./edits";

export type EditorProps = {
  pageId: string;
  controls?: Controls | null;
  items: Item[];
  busy: boolean;
  selection?: string;
  select: (id: string) => void;
  commit: (items: Item[], selection: string) => void;
  revision: number;
};

function hex(rgb: number[]) {
  return "#" + rgb.map((c) => c.toString(16).padStart(2, "0")).join("");
}
function box(view: PageViewport, rect: Rect) {
  const [x, y] = view.convertToViewportPoint(rect[0], rect[1]);
  const [r, t] = view.convertToViewportPoint(rect[2], rect[3]);
  return { left: Math.min(x, r), top: Math.min(y, t), width: Math.abs(r - x), height: Math.abs(t - y) };
}
function title(edit: Edit) {
  if (edit.type === "field") return edit.name;
  if (edit.type === "replace") return "Texte existant";
  return tools[edit.kind];
}

export function Editor({
  pageId,
  controls,
  items,
  busy,
  selection,
  select,
  commit,
  revision,
  view,
  layer,
}: EditorProps & {
  view: PageViewport;
  layer: HTMLDivElement;
}) {
  const local = items.filter((item) => item.pageId === pageId);
  const selected = local.find((item) => item.id === selection);
  const field = controls?.fields.find((f) => "field:" + f.name === selection);
  const span = selection === "replace" ? controls?.span : null;
  const [draft, setDraft] = useState<Edit>(
    () =>
      selected?.edit ??
      (field
        ? { type: "field", name: field.name, value: field.value }
        : span
          ? { type: "replace", original: span.text, value: span.text }
          : createMark("comment", view.viewBox)),
  );
  const mark = draft.type === "mark" ? draft : null;
  const rect = mark?.rect ?? field?.rect ?? span?.rect;
  const gesture = useRef<{ path: Point[]; mark: Mark; move: boolean; pointer: number } | null>(null);
  const [trace, setTrace] = useState<Point[]>([]);
  function point(e: PointerEvent<HTMLDivElement>) {
    return pdfPoint(view, e.currentTarget.getBoundingClientRect(), e.clientX, e.clientY);
  }
  function down(e: PointerEvent<HTMLDivElement>) {
    if (busy || e.button !== 0 || !e.isPrimary) return;
    const [x, y] = point(e);
    const inside = ([l, b, r, t]: Rect) => l <= x && x <= r && b <= y && y <= t;
    const hit = local
      .slice()
      .reverse()
      .find((i) => i.edit.type === "mark" && inside(i.edit.rect));
    if (hit && hit !== selected && !e.shiftKey) {
      select(hit.id);
      return;
    }
    const widget = controls?.fields.find((f) => inside(f.rect));
    if (!e.shiftKey && widget) {
      select("field:" + widget.name);
      return;
    }
    if (!e.shiftKey && controls?.span && inside(controls.span.rect)) {
      select("replace");
      return;
    }
    if (!mark) return;
    gesture.current = { path: [[x, y]], mark, move: !!selected && inside(mark.rect), pointer: e.pointerId };
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function drag(e: PointerEvent<HTMLDivElement>, end = false) {
    const g = gesture.current;
    if (!g || g.pointer !== e.pointerId) return;
    if (g.path.length < 2048) g.path.push(point(e));
    const next = position(g.mark, g.path, g.move);
    setDraft(next);
    if (handwriting(next.kind) && !g.move) setTrace(end ? [] : g.path.slice());
    if (end) gesture.current = null;
  }
  function modify(patch: Partial<Mark>) {
    if (mark) setDraft({ ...mark, ...patch });
  }
  function apply() {
    const id = selected?.id ?? (draft.type === "mark" ? "mark-" + (revision + 1) : selection!);
    const item = { id, pageId, edit: draft };
    const reset =
      (draft.type === "field" && field?.value === draft.value) ||
      (draft.type === "replace" && draft.original === draft.value);
    const next = selected
      ? items.flatMap((t) => (t === selected ? (reset ? [] : [item]) : [t]))
      : [...items, item];
    if ((!reset || selected) && JSON.stringify(next) !== JSON.stringify(items)) commit(next, id);
  }
  return (
    <>
      {createPortal(
        <div
          className="native-hit"
          onPointerDown={down}
          onPointerMove={drag}
          onPointerUp={(e) => drag(e, true)}
          onPointerCancel={() => {
            gesture.current = null;
            setTrace([]);
          }}
        >
          {rect && <div className="native-outline" style={box(view, rect)} />}
          {trace.length > 0 && (
            <svg width="100%" height="100%">
              <polyline
                fill="none"
                stroke="currentColor"
                points={trace.map(([x, y]) => view.convertToViewportPoint(x, y).join(",")).join(" ")}
              />
            </svg>
          )}
        </div>,
        layer,
      )}
      <aside className="native-inspector" aria-label="Propriétés">
        <fieldset disabled={busy}>
          <legend>Modifier la page</legend>
          <label>
            Objet
            <select
              aria-label="Objet"
              value={selected || field || span ? selection : ""}
              onChange={(e) => select(e.target.value)}
            >
              <option value="">Nouvel objet</option>
              {local
                .filter((i) => i.edit.type === "mark")
                .map((i, n) => (
                  <option value={i.id} key={i.id}>
                    {n + 1} · {title(i.edit)}
                  </option>
                ))}
              {controls?.fields.map((f) => (
                <option key={f.name} value={"field:" + f.name}>
                  Champ · {f.name}
                  {f.readOnly ? " (verrouillé)" : ""}
                </option>
              ))}
              {controls?.span && <option value="replace">Texte · {controls.span.text}</option>}
            </select>
          </label>
          {mark && (
            <>
              <label>
                Outil
                <select
                  aria-label="Outil"
                  value={mark.kind}
                  disabled={!!selected}
                  onChange={(e) => setDraft(createMark(e.target.value as Tool, view.viewBox))}
                >
                  {Object.entries(tools).map(([k, v]) => (
                    <option value={k} key={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              {caption(mark.kind) && (
                <label>
                  Contenu
                  <input
                    maxLength={256}
                    value={mark.text}
                    onChange={(e) => modify({ text: e.target.value })}
                  />
                </label>
              )}
              <div className="native-style">
                <ColorPicker
                  label="Couleur"
                  value={hex(mark.color)}
                  onChange={(c) =>
                    modify({ color: [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)) as Mark["color"] })
                  }
                />
                <label>
                  Opacité
                  <input
                    type="range"
                    min="0.05"
                    max="1"
                    step="0.05"
                    value={mark.opacity}
                    onChange={(e) => modify({ opacity: +e.target.value })}
                  />
                </label>
              </div>
              {mark.kind !== "comment" && (
                <label>
                  {caption(mark.kind) ? "Corps (pt)" : "Trait (pt)"}
                  <input
                    type="number"
                    step=".5"
                    min=".5"
                    max="96"
                    value={mark.size}
                    onChange={(e) => modify({ size: +e.target.value })}
                  />
                </label>
              )}
              <div className="native-coordinates">
                {["X", "Y", "Largeur", "Hauteur"].map((label, i) => {
                  const [x, y, r, t] = mark.rect;
                  return (
                    <label key={label}>
                      {label}
                      <input
                        type="number"
                        step="any"
                        value={Number([x, y, r - x, t - y][i].toFixed(2))}
                        onChange={(e) => {
                          const v = +e.target.value;
                          const rect: Rect =
                            i === 0
                              ? [v, y, v + r - x, t]
                              : i === 1
                                ? [x, v, r, v + t - y]
                                : i === 2
                                  ? [x, y, x + v, t]
                                  : [x, y, r, y + v];
                          modify({ rect });
                        }}
                      />
                    </label>
                  );
                })}
              </div>
              <small>
                {handwriting(mark.kind) ? "Tracez sur la page." : "Cliquez ou délimitez une zone."} Maj pour
                superposer. Faites glisser la sélection pour la déplacer.
              </small>
              {mark.kind === "signature" && <small>Tracé visuel uniquement, sans certificat.</small>}
              {caption(mark.kind) && (
                <small>Une ligne ASCII{mark.kind === "comment" ? "" : " · Courier"}.</small>
              )}
            </>
          )}
          {draft.type !== "mark" && (
            <label>
              {draft.type === "field" ? draft.name : "Remplacement"}
              {field?.options.length ? (
                <select
                  disabled={field.readOnly}
                  value={draft.value}
                  onChange={(e) => setDraft({ ...draft, value: e.target.value })}
                >
                  {!field.options.includes(draft.value) && (
                    <option disabled value={draft.value}>
                      {draft.value}
                    </option>
                  )}
                  {field.options.map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              ) : (
                <input
                  disabled={field?.readOnly}
                  maxLength={256}
                  value={draft.value}
                  onChange={(e) => setDraft({ ...draft, value: e.target.value })}
                />
              )}
            </label>
          )}
          {draft.type === "replace" && (
            <small>Helvetica · A–Z, chiffres et espaces. Largeur maximale du texte source.</small>
          )}
          {draft.type === "field" && <small>Valeur simple ASCII. Apparence texte en Courier.</small>}
          <button
            disabled={
              field?.readOnly ||
              (!!mark &&
                ((caption(mark.kind) && !mark.text.trim()) ||
                  (handwriting(mark.kind) && mark.points.length < 2)))
            }
            onClick={apply}
          >
            Appliquer
          </button>
          {selected && (
            <button
              onClick={() =>
                commit(
                  items.filter((i) => i !== selected),
                  "",
                )
              }
            >
              {mark ? "Supprimer l’objet" : "Restaurer la valeur"}
            </button>
          )}
          <small>
            Seules les modifications appliquées sont exportées. Le cadre pointillé indique la zone de travail.
          </small>
          {!controls?.fields.length && <small>Aucun champ simple disponible sur cette page.</small>}
          {!controls?.span && (
            <small>Texte source non modifiable sur cette page (police ou flux non qualifié).</small>
          )}
        </fieldset>
      </aside>
    </>
  );
}
