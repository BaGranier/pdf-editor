import { describe, expect, it } from "vitest";
import { getCanvasRenderDimensions } from "./rendering";

describe("getCanvasRenderDimensions", () => {
  it("keeps CSS dimensions separate from a high-DPR canvas backing store", () => {
    expect(getCanvasRenderDimensions(1000, 1400, 2)).toEqual({
      cssWidth: 1000,
      cssHeight: 1400,
      canvasWidth: 2000,
      canvasHeight: 2800,
      outputScale: 2,
      transform: [2, 0, 0, 2, 0, 0],
    });
  });

  it("uses at least one device pixel per CSS pixel", () => {
    expect(getCanvasRenderDimensions(400, 600, 0)).toMatchObject({
      canvasWidth: 400,
      canvasHeight: 600,
      outputScale: 1,
    });
  });

  it.each([0.5, 0.67, 1, 1.5, 2])("matches physical pixels at zoom %s without changing CSS geometry", (zoom) => {
    const width = 601 * zoom, height = 793 * zoom;
    for (const dpr of [1, 1.25, 1.5, 2]) {
      const result = getCanvasRenderDimensions(width, height, dpr);
      expect(result.cssWidth).toBe(width);
      expect(result.cssHeight).toBe(height);
      expect(result.outputScale).toBe(dpr);
      expect(Math.abs(result.canvasWidth - width * dpr)).toBeLessThan(1);
      expect(Math.abs(result.canvasHeight - height * dpr)).toBeLessThan(1);
      expect(result.transform[0] * width).toBeCloseTo(result.canvasWidth);
      expect(result.transform[3] * height).toBeCloseTo(result.canvasHeight);
    }
  });

  it("caps huge pages and high DPR without allocating unbounded bitmaps", () => {
    const result = getCanvasRenderDimensions(10000, 20000, 3);
    expect(result.canvasWidth * result.canvasHeight).toBeLessThanOrEqual(16 * 1024 * 1024);
    expect(Math.max(result.canvasWidth, result.canvasHeight)).toBeLessThanOrEqual(8192);
  });
});

describe("canvas backing store limits", () => {
  it("keeps the page geometry when a panorama exceeds the browser canvas axis", () => {
    expect(getCanvasRenderDimensions(15_000, 90, 5)).toEqual({
      cssWidth: 15_000,
      cssHeight: 90,
      canvasWidth: 8192,
      canvasHeight: 49,
      outputScale: 8192 / 15_000,
      transform: [8192 / 15_000, 0, 0, 49 / 90, 0, 0],
    });
  });

  it("caps canvas area independently of its longest axis", () => {
    expect(getCanvasRenderDimensions(3000, 3000, 2)).toEqual({
      cssWidth: 3000,
      cssHeight: 3000,
      canvasWidth: 4096,
      canvasHeight: 4096,
      outputScale: 4096 / 3000,
      transform: [4096 / 3000, 0, 0, 4096 / 3000, 0, 0],
    });
  });
});

// Some accessibility and WebView zoom configurations report DPR below one.
it("honors a positive fractional device scale below one", () => {
  expect(getCanvasRenderDimensions(800, 600, 0.8)).toMatchObject({
    canvasWidth: 640, canvasHeight: 480,
  });
});
