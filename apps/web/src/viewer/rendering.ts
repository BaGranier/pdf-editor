export type CanvasRenderDimensions = {
  cssWidth: number;
  cssHeight: number;
  canvasWidth: number;
  canvasHeight: number;
  outputScale: number;
  transform: [number, number, number, number, number, number];
};

// Bound each backing store, including the staging canvas, independently of zoom.
const MAX_CANVAS_AXIS = 8192;
const MAX_CANVAS_PIXELS = 16 * 1024 * 1024;

export function getCanvasRenderDimensions(
  cssWidth: number,
  cssHeight: number,
  devicePixelRatio: number,
): CanvasRenderDimensions {
  const normalizedWidth = Math.max(1, cssWidth);
  const normalizedHeight = Math.max(1, cssHeight);
  const outputScale = Math.min(
    devicePixelRatio > 0 && Number.isFinite(devicePixelRatio) ? devicePixelRatio : 1,
    MAX_CANVAS_AXIS / Math.max(normalizedWidth, normalizedHeight),
    Math.sqrt(MAX_CANVAS_PIXELS / (normalizedWidth * normalizedHeight)),
  );

  const canvasWidth = Math.max(1, Math.floor(normalizedWidth * outputScale));
  const canvasHeight = Math.max(1, Math.floor(normalizedHeight * outputScale));
  return {
    cssWidth: normalizedWidth,
    cssHeight: normalizedHeight,
    canvasWidth,
    canvasHeight,
    // Cancel integer-pixel quantization when the bitmap is displayed at
    // CSS size. Text and annotations continue to use the original viewport.
    transform: [canvasWidth / normalizedWidth, 0, 0, canvasHeight / normalizedHeight, 0, 0],
    outputScale,
  };
}
