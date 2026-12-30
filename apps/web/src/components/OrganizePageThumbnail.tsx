import { useEffect, useRef, useState } from "react";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import { isNativeBlank, type OrganizedPage } from "../organize/pagePlan";
import { useLocale } from "../viewer/locale";
import { useDevicePixelRatio } from "../viewer/useDevicePixelRatio";
import { getCanvasRenderDimensions } from "../viewer/rendering";

type RenderState = "idle" | "loading" | "ready" | "error";

export function clearCanvas(canvas: HTMLCanvasElement | null) {
  if (!canvas) {
    return;
  }

  const context = canvas.getContext("2d");
  context?.clearRect(0, 0, canvas.width, canvas.height);
  canvas.width = 0;
  canvas.height = 0;
  canvas.removeAttribute("style");
}

type OrganizePageThumbnailProps = {
  pdfDocument: PDFDocumentProxy;
  page: OrganizedPage;
  intrinsic?: boolean;
};

export function OrganizePageThumbnail({ pdfDocument, page, intrinsic = false }: OrganizePageThumbnailProps) {
  const { t: localize } = useLocale();
  const lazyRendering = import.meta.env.VITE_LINUX_DESKTOP === "1" && "IntersectionObserver" in window;
  const thumbnailRef = useRef<HTMLDivElement>(null);
  const [nearViewport, setNearViewport] = useState(false);
  const shouldRender = !lazyRendering || nearViewport;
  const blank = intrinsic && isNativeBlank(page);
  const devicePixelRatio = useDevicePixelRatio(shouldRender);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [renderState, setRenderState] = useState<RenderState>("idle");

  useEffect(() => {
    const thumbnail = thumbnailRef.current;
    if (!lazyRendering || !thumbnail) return;
    const observer = new IntersectionObserver(
      ([entry]) => setNearViewport(entry.isIntersecting),
      { rootMargin: "240px 0px" },
    );
    observer.observe(thumbnail);
    return () => observer.disconnect();
  }, [lazyRendering]);

  useEffect(() => {
    let isCancelled = false;
    let renderTask: RenderTask | null = null;
    const canvas = canvasRef.current;

    if (!shouldRender || !canvas) {
      return;
    }

    async function renderThumbnail() {
      setRenderState("loading");

      try {
        const pdfPage = await pdfDocument.getPage(page.sourcePageIndex + 1);
        const renderCanvas = canvasRef.current;

        if (isCancelled || !renderCanvas) {
          return;
        }

        const viewport = pdfPage.getViewport({ scale: 0.24, rotation: (page.rotation + (intrinsic ? pdfPage.rotate : 0)) % 360 });
        const context = renderCanvas.getContext("2d");

        if (!context) {
          throw new Error("Le canvas n'est pas disponible.");
        }

        const { canvasWidth, canvasHeight, transform } = getCanvasRenderDimensions(
          viewport.width, viewport.height, devicePixelRatio,
        );
        renderCanvas.width = canvasWidth;
        renderCanvas.height = canvasHeight;
        renderCanvas.style.width = `${viewport.width}px`;
        renderCanvas.style.height = `${viewport.height}px`;
        if (lazyRendering) renderCanvas.style.aspectRatio = `${viewport.width} / ${viewport.height}`;

        if (blank) {
          context.fillStyle = "#fff";
          context.fillRect(0, 0, canvasWidth, canvasHeight);
        } else {
          renderTask = pdfPage.render({ canvas: renderCanvas, canvasContext: context, viewport, transform });
          await renderTask.promise;
        }

        if (!isCancelled) {
          setRenderState("ready");
        }
      } catch (error) {
        if (!isCancelled && (error as Error).name !== "RenderingCancelledException") {
          setRenderState("error");
        }
      }
    }

    void renderThumbnail();

    return () => {
      isCancelled = true;
      renderTask?.cancel();
      if (lazyRendering) {
        // Release the backing store without moving the sidebar row.
        canvas.width = 0;
        canvas.height = 0;
      } else {
        clearCanvas(canvas);
      }
    };
  }, [blank, intrinsic, devicePixelRatio, page.rotation, page.sourcePageIndex, pdfDocument, lazyRendering, shouldRender]);

  return (
    <div ref={thumbnailRef} className="organize-thumbnail" aria-label={blank ? localize("Miniature de page vierge") : localize("Miniature de la page source {0}", page.sourcePageIndex + 1)}>
      {renderState !== "ready" && renderState !== "error" ? (
        <span className="organize-thumbnail__placeholder" aria-hidden="true">
          {renderState === "loading" ? localize("Chargement…") : ""}
        </span>
      ) : null}
      {renderState === "error" ? <span className="organize-thumbnail__error">{localize("Aperçu indisponible")}</span> : null}
      <canvas
        ref={canvasRef}
        className="organize-thumbnail__canvas"
        width={lazyRendering ? 1 : undefined}
        height={lazyRendering ? 1 : undefined}
      />
    </div>
  );
}
