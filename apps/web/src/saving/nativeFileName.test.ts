import { expect, it } from "vitest";
import { validateNativePdfName } from "./fileName";

it.each(["", "  ", "../x", "NUL.txt", "a\\b", "c:x", "lpt²", "CONOUT$", "x.", "x ", "x\u0085", "\uD800"])(
  "rejects the portable-invalid basename %j without rewriting it", value => {
    expect(validateNativePdfName(value).fileName).toBeNull();
  },
);

it("preserves Unicode, spaces and an existing extension", () => {
  expect(validateNativePdfName("Épreuve été 資料").fileName).toBe("Épreuve été 資料.pdf");
  expect(validateNativePdfName("Épreuve.PDF").fileName).toBe("Épreuve.PDF");
  expect(validateNativePdfName("Épreuve.PDF.pdf").fileName).toBe("Épreuve.PDF");
});
