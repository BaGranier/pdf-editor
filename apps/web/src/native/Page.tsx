import { useEffect, useRef, useState } from "react";
import type { PDFDocumentProxy, PageViewport, RenderTask } from "pdfjs-dist";
import type { OrganizedPage } from "../organize/pagePlan";
import { getCanvasRenderDimensions } from "../viewer/rendering";
import { useDevicePixelRatio } from "../viewer/useDevicePixelRatio";

import { Editor, type EditorProps } from "./Editor";

export function Page({
  pdf,
  page,
  zoom,
  editor,
}: {
  editor?: EditorProps;
  pdf: PDFDocumentProxy;
  page: OrganizedPage;
  zoom: number;
}) {
  const layer = useRef<HTMLDivElement>(null);
  const [view, setView] = useState<PageViewport>();
  const ref = useRef<HTMLCanvasElement>(null);
  const ratio = useDevicePixelRatio();
  const [state, setState] = useState("loading");
  useEffect(() => {
    const canvas = ref.current!;
    let disposed = false;
    let render: RenderTask | undefined;
    setState("loading");
    void pdf
      .getPage(page.sourcePageIndex + 1)
      .then(async (source) => {
        if (disposed) return;
        const viewport = source.getViewport({ scale: zoom, rotation: (source.rotate + page.rotation) % 360 });
        const { canvasWidth, canvasHeight, outputScale } = getCanvasRenderDimensions(
          viewport.width,
          viewport.height,
          ratio,
          zoom,
        );
        canvas.width = canvasWidth;
        canvas.height = canvasHeight;
        canvas.style.width = viewport.width + "px";
        canvas.style.height = viewport.height + "px";
        render = source.render({ canvas, viewport, transform: [outputScale, 0, 0, outputScale, 0, 0] });
        await render.promise;
        if (!disposed) {
          setView(viewport);
          setState("ready");
        }
      })
      .catch(() => {
        if (!disposed) setState("error");
      });
    return () => {
      disposed = true;
      render?.cancel();
      canvas.width = 0;
    };
  }, [pdf, page.sourcePageIndex, page.rotation, zoom, ratio]);
  return (
    <div className="native-view">
      <section className="viewer" data-render={state}>
        {state === "error" && <p role="alert">Impossible d’afficher cette page.</p>}
        <div ref={layer} className="native-paper">
          <canvas ref={ref} aria-label={"Page " + page.displayPageNumber} />
        </div>
      </section>
      {editor && view && layer.current && (
        <Editor
          key={editor.pageId + "/" + editor.revision + "/" + editor.selection}
          {...editor}
          busy={editor.busy || state !== "ready"}
          view={view}
          layer={layer.current}
        />
      )}
    </div>
  );
}
