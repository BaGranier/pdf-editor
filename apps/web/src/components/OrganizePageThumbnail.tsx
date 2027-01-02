import { useEffect, useRef, useState } from "react";
import type { PDFDocumentProxy, RenderTask, PageViewport } from "pdfjs-dist";
import { PdfEditLayer } from "./PdfEditLayer";
import { textViewportStyle } from "../native/textGeometry";
import { pdfRectToViewportStyle } from "../editing/coordinates";
import type { PdfFormField } from "../pdf/forms";
import type { PdfEdit, SignatureImage } from "../editing/types";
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

const sourceCache = new WeakMap<PDFDocumentProxy, Map<string, HTMLCanvasElement>>();
const noop = () => {};
const MAX_CACHE_PIXELS = 8_000_000;

type OrganizePageThumbnailProps = {
  pdfDocument: PDFDocumentProxy;
  page: OrganizedPage;
  intrinsic?: boolean;
  edits?: PdfEdit[];
  images?: Record<string, SignatureImage>;
  formFields?: PdfFormField[];
};

export function OrganizePageThumbnail({ pdfDocument, page, intrinsic = false, edits = [], images = {}, formFields = [] }: OrganizePageThumbnailProps) {
  const { t: localize } = useLocale();
  const lazyRendering = import.meta.env.VITE_LINUX_DESKTOP === "1" && "IntersectionObserver" in window;
  const thumbnailRef = useRef<HTMLDivElement>(null);
  const [nearViewport, setNearViewport] = useState(false);
  const shouldRender = !lazyRendering || nearViewport;
  const blank = intrinsic && isNativeBlank(page);
  const devicePixelRatio = useDevicePixelRatio(shouldRender);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [viewport, setViewport] = useState<PageViewport | null>(null);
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
      if (canvas) { canvas.width = 0; canvas.height = 0; }
      setRenderState("idle");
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
        const staging = document.createElement("canvas");
        const context = staging.getContext("2d");

        if (!context) {
          throw new Error("Le canvas n'est pas disponible.");
        }

        const { canvasWidth, canvasHeight, transform } = getCanvasRenderDimensions(
          viewport.width, viewport.height, devicePixelRatio,
        );
        staging.width = canvasWidth;
        staging.height = canvasHeight;
        const key = `${page.sourcePageIndex}:${viewport.rotation}:${devicePixelRatio}:${blank}`;
        let cache = sourceCache.get(pdfDocument);
        if (!cache) { cache = new Map(); sourceCache.set(pdfDocument, cache); }
        const cached = cache.get(key);

        if (cached) {
          context.drawImage(cached, 0, 0);
        } else if (blank) {
          context.fillStyle = "#fff";
          context.fillRect(0, 0, canvasWidth, canvasHeight);
        } else {
          renderTask = pdfPage.render({ canvas: staging, canvasContext: context, viewport, transform });
          await renderTask.promise;
        }

        if (!isCancelled) {
          if (!cached) {
            const pixels = staging.width * staging.height;
            if (pixels <= MAX_CACHE_PIXELS) {
              cache.set(key, staging);
              let total = Array.from(cache.values()).reduce((sum, item) => sum + item.width * item.height, 0);
              while (cache.size > 64 || total > MAX_CACHE_PIXELS) {
                const oldest = cache.keys().next().value!;
                const item = cache.get(oldest)!;
                total -= item.width * item.height;
                cache.delete(oldest);
              }
            }
          }
          renderCanvas.width = canvasWidth;
          renderCanvas.height = canvasHeight;
          renderCanvas.style.width = `${viewport.width}px`;
          renderCanvas.style.height = `${viewport.height}px`;
          const visibleContext = renderCanvas.getContext("2d");
          if (!visibleContext) throw new Error("Le canvas visible n’est pas disponible.");
          visibleContext.drawImage(staging, 0, 0);
          setViewport(viewport);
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
      <div className="organize-thumbnail__surface" style={viewport ? { width: `min(${viewport.width}px, 100%, ${viewport.width / viewport.height * 272}px)`, aspectRatio: `${viewport.width} / ${viewport.height}` } : undefined}>
      <canvas
        ref={canvasRef}
        className="organize-thumbnail__canvas"
        width={lazyRendering ? 1 : undefined}
        height={lazyRendering ? 1 : undefined}
      />
      {viewport && edits.length > 0 ? (
        <svg className="organize-thumbnail__overlay" viewBox={`0 0 ${viewport.width} ${viewport.height}`} aria-hidden="true">
          <foreignObject width={viewport.width} height={viewport.height}>
            <div style={{ position: "relative", width: viewport.width, height: viewport.height }}>
              <PdfEditLayer inert pageNumber={page.sourcePageIndex + 1} viewport={viewport}
                edits={edits} images={images}
                renderAddedTextPreview={edit => (
                  <span style={{
                    position: "absolute", transformOrigin: "0 0",
                    ...textViewportStyle(viewport, edit.rect, edit.orientation ?? 0),
                    overflow: "hidden", whiteSpace: "pre-wrap",
                    fontSize: edit.style.fontSize * Math.hypot(viewport.transform[0], viewport.transform[1]),
                    color: edit.style.color, fontFamily: edit.style.fontFamily,
                    fontWeight: edit.style.bold ? "bold" : undefined, fontStyle: edit.style.fontStyle,
                  }}>{edit.text}</span>
                )}
                selectedEditId={null} activeTool="select"
                freehandStyle={{ color: "#000000", strokeWidth: 1, opacity: 1 }} pendingSignatureImage={null}
                onAddText={noop} onAddRedaction={noop} onAddShape={noop} onPlaceSignature={noop}
                onAddFreehand={noop} onStartComment={noop} onSelect={noop} onUpdate={noop} onDelete={noop} />
              {edits.filter(edit => edit.type === "native_text").map(edit => (
                <span key={edit.id} style={{
                  position: "absolute", transformOrigin: "0 0",
                  ...pdfRectToViewportStyle(viewport, edit.rect),
                  background: "white", overflow: "hidden", whiteSpace: "pre-wrap",
                  fontSize: edit.style.fontSize * Math.hypot(viewport.transform[0], viewport.transform[1]), color: edit.style.color, fontFamily: edit.style.fontFamily,
                  fontWeight: edit.style.bold ? "bold" : undefined, fontStyle: edit.style.fontStyle,
                }}>{edit.text}</span>
              ))}
              {formFields.map(field => {
                const edit = edits.find(item => item.type === "form_field" && item.fieldName === field.name);
                if (!edit || edit.type !== "form_field") return null;
                const value = Array.isArray(edit.value) ? edit.value.join(", ") : edit.value;
                const checked = field.fieldType === "radio" ? value === field.buttonValue : value !== "Off" && value !== "";
                return <span key={field.id} style={{
                  position: "absolute", transformOrigin: "0 0", ...pdfRectToViewportStyle(viewport, field.rect),
                  background: "white", overflow: "hidden", color: "black", fontSize: 10 * Math.hypot(viewport.transform[0], viewport.transform[1]), textAlign: "center",
                }}>{field.fieldType === "checkbox" ? (checked ? "✓" : "") : field.fieldType === "radio" ? (checked ? "●" : "") : value}</span>;
              })}
            </div>
          </foreignObject>
        </svg>
      ) : null}
      </div>
    </div>
  );
}
