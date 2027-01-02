import { textAngle } from "../native/textGeometry";
import { native } from "../native/profile";
import { useLocale } from "../viewer/locale";
import { isEditableKeyboardTarget } from "../commands/appShortcuts";
import { DEFAULT_TILE } from "../editing/watermarkTiling";
import { constrainSquare } from "../editing/objectGeometry";
import type { PageViewport } from "pdfjs-dist";
import type { ReactNode } from "react";
import {
  createPdfRectAtScreenPoint,
  createProportionalPdfRectAtScreenPoint,
  createPdfRectFromScreenPoints,
  fitPdfRectToAspectRatio,
  pdfRectToViewportStyle,
} from "../editing/coordinates";
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import type {
  AddTextEdit,
  EditingTool,
  FreehandStyle,
  PdfEdit,
  PdfRect,
  TextAngle,
  PdfPoint,
  SignatureImage,
  ShapeType,
  LineGeometry,
} from "../editing/types";
import { FreehandEditBlock } from "./FreehandEditLayer";
import { TextMarkupLayer } from "./TextMarkupLayer";
import { CommentEditMarker } from "./CommentEditLayer";
import { SignatureEditBlock } from "./SignatureEditLayer";
import { StampEditBlock } from "./StampEditBlock";
import { ShapeEditBlock } from "./ShapeEditLayer";
import { TextEditBlock } from "./TextEditLayer";

type PdfEditLayerProps = {
  inert?: boolean;
  renderAddedTextPreview?: (edit: AddTextEdit) => ReactNode;
  pageNumber: number;
  viewport: PageViewport;
  edits: PdfEdit[];
  images: Record<string, SignatureImage>;
  selectedEditId: string | null;
  activeTool: EditingTool;
  freehandStyle: FreehandStyle;
  pendingSignatureImage: SignatureImage | null;
  onAddLink?: (rect: PdfRect) => void;
  onAddText: (rect: PdfRect, orientation?: TextAngle) => void;
  onAddStamp?: (rect: PdfRect) => void;
  onAddRedaction: (rect: PdfRect) => void;
  onAddShape: (shapeType: ShapeType, rect: PdfRect, line?: LineGeometry) => void;
  onPlaceSignature: (rect: PdfRect) => void;
  onAddFreehand: (points: PdfPoint[]) => void;
  onStartComment: (point: PdfPoint) => void;
  onSelect: (editId: string) => void;
  onUpdate: (edit: PdfEdit) => void;
  onDelete: (editId: string) => void;
};

export function PdfEditLayer({
  inert,
  renderAddedTextPreview,
  pageNumber,
  viewport,
  edits,
  images,
  selectedEditId,
  activeTool,
  freehandStyle,
  pendingSignatureImage,
  onAddLink,
  onAddText,
  onAddShape,
  onAddRedaction,
  onAddStamp,
  onPlaceSignature,
  onAddFreehand,
  onStartComment,
  onSelect,
  onUpdate,
  onDelete,
}: PdfEditLayerProps) {
  const { t: localize } = useLocale();
  const [creation, setCreation] = useState<{
    pointerId: number;
    start: { x: number; y: number };
    end: { x: number; y: number };
  } | null>(null);
  const creationRef = useRef<typeof creation>(null);
  const setCreationState = (next: typeof creation) => {
    creationRef.current = next;
    setCreation(next);
  };
  const creationActive =
    activeTool === "link" ||
    activeTool === "visual_mask" ||
    activeTool === "stamp" ||
    activeTool === "redaction" ||
    activeTool === "add_text" ||
    activeTool === "freehand" || activeTool === "comment" ||
    activeTool.startsWith("shape_") ||
    (activeTool === "signature" && pendingSignatureImage !== null);
  const freehandPointsRef = useRef<PdfPoint[] | null>(null);
  const ignoreCompletionClickRef = useRef(false);
  const [freehandPreview, setFreehandPreview] = useState<PdfPoint[]>([]);
  const rawPreviewRect = creation
    ? createPdfRectFromScreenPoints(viewport, creation.start, creation.end)
    : null;

  const constrained = activeTool === "shape_square" || activeTool === "shape_circle";
  const previewRect = rawPreviewRect && constrained ? constrainSquare(rawPreviewRect) : rawPreviewRect;

  useEffect(() => {
    setCreationState(null);
    freehandPointsRef.current = null;
    setFreehandPreview([]);
  }, [activeTool, pageNumber, pendingSignatureImage]);

  useEffect(() => {
    const cancelCreation = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !isEditableKeyboardTarget(event.target)) {
        setCreationState(null);
      }
    };
    window.addEventListener("keydown", cancelCreation);
    return () => window.removeEventListener("keydown", cancelCreation);
  }, []);

  const pointForEvent = (
    event: ReactPointerEvent<HTMLDivElement>,
  ): { x: number; y: number } => {
    const bounds = event.currentTarget.getBoundingClientRect();
    // Position in PDF.js viewport pixels, independent of CSS scaling and canvas DPR.
    return {
      x: (event.clientX - bounds.left) * (bounds.width ? viewport.width / bounds.width : 1),
      y: (event.clientY - bounds.top) * (bounds.height ? viewport.height / bounds.height : 1),
    };
  };

  const finishCreation = (event: ReactPointerEvent<HTMLDivElement>) => {
    if (activeTool === "freehand" && freehandPointsRef.current) {
      const points = freehandPointsRef.current;
      event.currentTarget.releasePointerCapture?.(event.pointerId);
      freehandPointsRef.current = null;
      setFreehandPreview([]);
      if (points.length > 1) {
        ignoreCompletionClickRef.current = true;
        onAddFreehand(points);
      }
      return;
    }
    const currentCreation = creationRef.current;
    if (!currentCreation || currentCreation.pointerId !== event.pointerId) {
      return;
    }
    event.currentTarget.releasePointerCapture?.(event.pointerId);
    const end = pointForEvent(event);
    setCreationState(null);
    if (activeTool === "stamp") {
      ignoreCompletionClickRef.current = true;
      onAddStamp?.(createPdfRectAtScreenPoint(viewport, end, 220, 90));
      return;
    }
    if (
      Math.hypot(end.x - currentCreation.start.x, end.y - currentCreation.start.y) < 6
    ) {
      return;
    }
    const rect = createPdfRectFromScreenPoints(viewport, currentCreation.start, end);

    if (activeTool === "redaction") {
      ignoreCompletionClickRef.current = true;
      if (rect.x1 > rect.x0 && rect.y1 > rect.y0) onAddRedaction(rect);
    } else if (activeTool === "link") {
      ignoreCompletionClickRef.current = true;
      if (rect.x1 > rect.x0 && rect.y1 > rect.y0) onAddLink?.(rect);
    } else if (activeTool === "add_text") {
      ignoreCompletionClickRef.current = true;
      onAddText(rect, native ? textAngle(viewport.rotation) : undefined);
    } else if ((activeTool.startsWith("shape_") || activeTool === "visual_mask")) {
      ignoreCompletionClickRef.current = true;
      const tool = activeTool === "visual_mask" ? "rectangle" : activeTool.replace("shape_", "");
      const isLine = tool === "line" || tool === "arrow";
      const [sx, sy] = viewport.convertToPdfPoint(currentCreation.start.x, currentCreation.start.y);
      const [ex, ey] = viewport.convertToPdfPoint(end.x, end.y);
      onAddShape(isLine ? "line" : tool as ShapeType, constrained ? constrainSquare(rect) : rect,
        isLine ? { lineStyle: tool === "arrow" ? "arrow" : "line", start: { x: sx, y: sy }, end: { x: ex, y: ey } } : undefined);
    } else if (pendingSignatureImage) {
      ignoreCompletionClickRef.current = true;
      onPlaceSignature(
        fitPdfRectToAspectRatio(
          rect,
          pendingSignatureImage.width / pendingSignatureImage.height,
        ),
      );
    }
  };

  return (
    <div
      className={
        creationActive
          ? "pdf-edit-layer pdf-edit-layer--creation-active"
          : "pdf-edit-layer"
      }
      inert={inert}
      aria-label={localize("Couche d'édition de la page {0}", pageNumber)}
      data-active-editing-tool={activeTool}
      onPointerDown={(event) => {
        if (activeTool === "comment" && event.button === 0) {
          event.preventDefault();
          const point = pointForEvent(event);
          const [x, y] = viewport.convertToPdfPoint(point.x, point.y);
          onStartComment({ x, y });
          return;
        }
        if (activeTool === "freehand" && event.button === 0) {
          event.preventDefault();
          event.currentTarget.setPointerCapture?.(event.pointerId);
          const point = pointForEvent(event);
          const [x, y] = viewport.convertToPdfPoint(point.x, point.y);
          freehandPointsRef.current = [{ x, y }];
          setFreehandPreview([{ x, y }]);
          return;
        }
        if (
          !creationActive ||
          event.button !== 0 ||
          event.target instanceof Element &&
          event.target.closest(".pdf-text-edit, .pdf-shape-edit, .pdf-signature-edit")
        ) {
          return;
        }
        event.preventDefault();
        event.currentTarget.setPointerCapture?.(event.pointerId);
        const point = pointForEvent(event);
        setCreationState({ pointerId: event.pointerId, start: point, end: point });
      }}
      onPointerMove={(event) => {
        if (activeTool === "freehand" && freehandPointsRef.current) {
          const point = pointForEvent(event);
          const [x, y] = viewport.convertToPdfPoint(point.x, point.y);
          const points = freehandPointsRef.current;
          const previous = points[points.length - 1];
          if (!previous || Math.hypot(x - previous.x, y - previous.y) >= 1.5) {
            const next = [...points, { x, y }];
            freehandPointsRef.current = next;
            setFreehandPreview(next);
          }
          return;
        }
        if (creationRef.current?.pointerId === event.pointerId) {
          const point = pointForEvent(event);
          setCreationState({ ...creationRef.current, end: point });
        }
      }}
      onPointerUp={finishCreation}
      onPointerCancel={() => setCreationState(null)}
      // React unit tests use a synthetic click without pointer events. Real pointer
      // interaction always follows the drag path above, including the click threshold.
      onClick={(event) => {
        if (ignoreCompletionClickRef.current) {
          ignoreCompletionClickRef.current = false;
          event.stopPropagation();
          return;
        }
        // An edit created or selected inside this layer owns its click. Let empty
        // surface clicks continue to the page so they can deselect as before.
        if (event.target !== event.currentTarget) {
          event.stopPropagation();
          return;
        }
        if (!creationActive || event.target !== event.currentTarget || event.detail !== 0) {
          return;
        }
        const point = pointForEvent(event as unknown as ReactPointerEvent<HTMLDivElement>);
        if (activeTool === "add_text") {
          const scale = Math.hypot(viewport.transform[0], viewport.transform[1]);
          const start = {
            x: Math.max(0, Math.min(point.x, viewport.width - 220 * scale)),
            y: Math.max(0, Math.min(point.y, viewport.height - 72 * scale)),
          };
          onAddText(native ? createPdfRectFromScreenPoints(viewport, start, {
            x: start.x + 220 * scale, y: start.y + 72 * scale,
          }) : createPdfRectAtScreenPoint(viewport, point), native ? textAngle(viewport.rotation) : undefined);
        } else if ((activeTool.startsWith("shape_") || activeTool === "visual_mask")) {
          const tool = activeTool === "visual_mask" ? "rectangle" : activeTool.replace("shape_", "");
          const shapeType = tool === "arrow" ? "line" : tool as ShapeType;
          const rect = createPdfRectAtScreenPoint(viewport, point, 160, shapeType === "line" ? 80 : 120);
          onAddShape(shapeType, constrained ? constrainSquare(rect) : rect, { lineStyle: tool === "arrow" ? "arrow" : "line" });
        } else if (pendingSignatureImage) {
          onPlaceSignature(createProportionalPdfRectAtScreenPoint(viewport, point, pendingSignatureImage.width / pendingSignatureImage.height));
        }
      }}
      onMouseDown={(event) => event.stopPropagation()}
    >
      {previewRect ? (
        <CreationPreview
          rect={previewRect}
          viewport={viewport}
          shapeType={activeTool.startsWith("shape_") ? activeTool.replace("shape_", "") as ShapeType : null}
        />
      ) : null}
      {freehandPreview.length > 1 ? <FreehandPreview points={freehandPreview} viewport={viewport} style={freehandStyle} /> : null}
      {edits.map((edit, order) => {
        if (edit.type === "add_text") {
          return (
            <div key={edit.id} className="pdf-edit-object" style={{ zIndex: order }}>
            {renderAddedTextPreview ? renderAddedTextPreview(edit) : <TextEditBlock
              key={edit.id}
              edit={edit}
              viewport={viewport}
              selected={edit.id === selectedEditId}
              onSelect={() => onSelect(edit.id)}
              onChangeText={(text) => onUpdate({ ...edit, text })}
              onMove={(rect) => onUpdate({ ...edit, rect })}
              onResize={(rect, previousRect) => {
                if (native || !edit.autoSize) {
                  onUpdate({ ...edit, rect });
                  return;
                }
                const previousHeight = previousRect.y1 - previousRect.y0;
                const nextHeight = rect.y1 - rect.y0;
                const fontSize = Math.round(
                  Math.min(native ? 96 : 144, Math.max(6, edit.style.fontSize * (nextHeight / previousHeight))),
                );
                onUpdate({ ...edit, rect, style: { ...edit.style, fontSize } });
              }}
            />}
            </div>
          );
        }

        if (edit.type === "stamp") return <div key={edit.id} className="pdf-edit-object" style={{ zIndex: order }}><StampEditBlock edit={edit} image={edit.imageId ? images[edit.imageId] : undefined} viewport={viewport} selected={edit.id === selectedEditId} onSelect={() => onSelect(edit.id)} onMove={(rect) => {
          if (edit.purpose === "watermark") {
            const dx = rect.x0 - edit.rect.x0, dy = edit.rect.y0 - rect.y0;
            if (edit.watermarkMode === "tiled") {
              const angle = edit.rotation * Math.PI / 180;
              const tile = { ...DEFAULT_TILE, ...edit.tile };
              onUpdate({ ...edit, tile: { ...tile, offsetXPt: Math.max(-720, Math.min(720, tile.offsetXPt + dx * Math.cos(angle) + dy * Math.sin(angle))), offsetYPt: Math.max(-720, Math.min(720, tile.offsetYPt - dx * Math.sin(angle) + dy * Math.cos(angle))) } });
            } else onUpdate({ ...edit, offsetX: Math.max(-0.4, Math.min(0.4, (edit.offsetX ?? 0) + dx / (edit.rect.x1 - edit.rect.x0))), offsetY: Math.max(-0.4, Math.min(0.4, (edit.offsetY ?? 0) + dy / (edit.rect.y1 - edit.rect.y0))) });
          } else onUpdate({ ...edit, rect });
        }} /></div>;

        if (edit.type === "redaction") {
          return <div key={edit.id} className="pdf-edit-object" style={{ zIndex: 10000 + order }}>
            <ShapeEditBlock edit={{ ...edit, type: "shape", shapeType: "rectangle", style: { strokeColor: "#000000", strokeWidth: 0, fillColor: "#000000", opacity: 1 } }}
              label={localize("Biffage page {0}", edit.page)} viewport={viewport} selected={edit.id === selectedEditId}
              onSelect={() => onSelect(edit.id)} onMove={(rect) => onUpdate({ ...edit, rect })} />
          </div>;
        }

        if (edit.type === "shape") {
          return (
            <div key={edit.id} className="pdf-edit-object" style={{ zIndex: order }}>
            <ShapeEditBlock
              key={edit.id}
              edit={edit}
              viewport={viewport}
              selected={edit.id === selectedEditId}
              onSelect={() => onSelect(edit.id)}
              onMove={(rect, line) => onUpdate({ ...edit, rect, ...line })}
            />
            </div>
          );
        }

        if (edit.type === "freehand") {
          return <div key={edit.id} className="pdf-edit-object" style={{ zIndex: order }}><FreehandEditBlock key={edit.id} edit={edit} viewport={viewport} selected={edit.id === selectedEditId} onSelect={() => onSelect(edit.id)} onMove={onUpdate} /></div>;
        }

        if (edit.type === "text_markup") return <div key={edit.id} className="pdf-edit-object" style={{ zIndex: order }}><TextMarkupLayer edit={edit} viewport={viewport} /></div>;

        if (edit.type === "comment") {
          return <div key={edit.id} className="pdf-edit-object" style={{ zIndex: order }}><CommentEditMarker edit={edit} viewport={viewport} selected={edit.id === selectedEditId} onSelect={() => onSelect(edit.id)} /></div>;
        }

        if (edit.type === "native_text" || edit.type === "image_background") return null;

        if (edit.type === "form_field" || edit.type === "form_lock" || edit.type === "link") return null;

        const image = images[edit.imageId];
        return image ? (
          <div key={edit.id} className="pdf-edit-object" style={{ zIndex: order }}>
          <SignatureEditBlock
            key={edit.id}
            edit={edit}
            image={image}
            viewport={viewport}
            selected={edit.id === selectedEditId}
            onSelect={() => onSelect(edit.id)}
            onMove={(rect) => onUpdate({ ...edit, rect })}
            onCrop={edit.type === "image" ? (crop, rect) => onUpdate({ ...edit, crop, rect }) : undefined}
            onDelete={() => onDelete(edit.id)}
          />
          </div>
        ) : null;
      })}
    </div>
  );
}

function FreehandPreview({ points, viewport, style }: { points: PdfPoint[]; viewport: PageViewport; style: FreehandStyle }) {
  const path = points.map((point, index) => { const [x, y] = viewport.convertToViewportPoint(point.x, point.y); return `${index ? "L" : "M"}${x} ${y}`; }).join(" ");
  const scale = Math.hypot(viewport.transform[0], viewport.transform[1]);
  return <svg className="pdf-freehand-preview" viewBox={`0 0 ${viewport.width} ${viewport.height}`} aria-hidden="true"><path d={path} fill="none" stroke={style.color} strokeOpacity={style.opacity ?? 1} strokeWidth={Math.max(1, style.strokeWidth * scale)} strokeLinecap="round" strokeLinejoin="round" /></svg>;
}

function CreationPreview({
  rect,
  viewport,
  shapeType,
}: {
  rect: PdfRect;
  viewport: PageViewport;
  shapeType: ShapeType | null;
}) {
  const style = pdfRectToViewportStyle(viewport, rect);
  return (
    <div
      className={`pdf-edit-creation-preview${shapeType ? ` pdf-edit-creation-preview--${shapeType}` : ""}`}
      aria-hidden="true"
      style={style}
    >
      {shapeType === "line" ? <span /> : null}
    </div>
  );
}
