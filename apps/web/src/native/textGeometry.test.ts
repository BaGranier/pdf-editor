import { describe, expect, it } from "vitest";
import { rotatedTextRect, textAngle, textAngles, textSize, textViewportStyle } from "./textGeometry";
import { textLayout } from "./textLayout";
import type { PdfViewport } from "../editing/coordinates";
import type { AddTextEdit, PdfRect } from "../editing/types";

// Four real PDF axes in CSS coordinates, for an offset crop and scale 2.
const matrices = [[2, 0, 0, -2, -24, 320], [0, 2, 2, 0, -16, -24],
  [-2, 0, 0, 2, 450, -16], [0, -2, -2, 0, 320, 450]];
const insertionRects: PdfRect[] = [
  { x0: 42, y0: 110, x1: 122, y1: 130 },
  { x0: 42, y0: 38, x1: 62, y1: 118 },
  { x0: 115, y0: 38, x1: 195, y1: 58 },
  { x0: 175, y0: 50, x1: 195, y1: 130 },
];

describe("native text geometry", () => {
  it.each(textAngles)("inserts along the visible axes on a %s° page", angle => {
    const transform = matrices[angle / 90];
    const [a, b, c, d, x, y] = transform;
    const viewport = {
      transform,
      convertToViewportPoint: (u: number, v: number) => [a * u + c * v + x, b * u + d * v + y],
    } as PdfViewport;
    const rect = insertionRects[angle / 90];
    expect(textViewportStyle(viewport, rect, textAngle(angle))).toMatchObject({
      left: 60, top: 60, width: 160, height: 40,
    });
  });

  it("keeps local dimensions, center and overflow across every orientation", () => {
    const edit = {
      rect: insertionRects[0], text: "VISIBLE", style: { fontFamily: "Courier", fontSize: 12 },
    } as AddTextEdit;
    expect(textLayout(edit).error).toBeUndefined(); // payload without orientation
    for (const orientation of textAngles) {
      const rect = rotatedTextRect(edit.rect, 0, orientation);
      expect(textSize(rect, orientation)).toEqual({ width: 80, height: 20 });
      expect([rect.x0 + rect.x1, rect.y0 + rect.y1]).toEqual([164, 240]);
      expect(textLayout({ ...edit, rect, orientation }).error).toBeUndefined();
      expect(textLayout({ ...edit, rect, orientation, text: "W".repeat(12) }).error).toContain("dépasse");
    }
  });
});
