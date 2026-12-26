import { pdfRectToViewportStyle, resizeFreeformPdfRectByScreenDelta, type PdfViewport, type ResizeHandle } from "../editing/coordinates";
import type { PdfRect, TextAngle } from "../editing/types";

// Object angles are counterclockwise in unrotated PDF space. /Rotate is
// clockwise in the viewer. Rect is the axis-aligned PDF footprint.
export const textAngles = [0, 90, 180, 270] as const;

export function textAngle(angle: number): TextAngle {
  return ((angle % 360 + 360) % 360) as TextAngle;
}

export function textSize(rect: PdfRect, angle: TextAngle = 0) {
  const width = rect.x1 - rect.x0;
  const height = rect.y1 - rect.y0;
  return angle % 180 ? { width: height, height: width } : { width, height };
}

export function rotatedTextRect(rect: PdfRect, from: TextAngle, to: TextAngle): PdfRect {
  if (from % 180 === to % 180) return rect;
  const cx = (rect.x0 + rect.x1) / 2;
  const cy = (rect.y0 + rect.y1) / 2;
  const halfWidth = (rect.y1 - rect.y0) / 2;
  const halfHeight = (rect.x1 - rect.x0) / 2;
  return { x0: cx - halfWidth, y0: cy - halfHeight, x1: cx + halfWidth, y1: cy + halfHeight };
}

const corners = ["nw", "sw", "se", "ne"] as const;

export function textViewportStyle(view: PdfViewport, rect: PdfRect, angle: TextAngle) {
  const style = pdfRectToViewportStyle(view, rect);
  if (!angle) return style;
  const corner = corners[angle / 90];
  const [left, top] = view.convertToViewportPoint(
    corner.endsWith("w") ? rect.x0 : rect.x1, corner.startsWith("n") ? rect.y1 : rect.y0,
  );
  return {
    left, top,
    width: angle % 180 ? style.height : style.width,
    height: angle % 180 ? style.width : style.height,
    transform: `${style.transform} rotate(${-angle}deg)`,
  };
}

export function resizeTextRect(
  view: PdfViewport, rect: PdfRect, delta: { x: number; y: number },
  handle: ResizeHandle, minimum: { width: number; height: number }, angle: TextAngle,
) {
  const corner = corners[(corners.indexOf(handle) + angle / 90) % 4];
  return resizeFreeformPdfRectByScreenDelta(
    view, rect, delta, corner,
    angle % 180 ? minimum.height : minimum.width,
    angle % 180 ? minimum.width : minimum.height,
  );
}
