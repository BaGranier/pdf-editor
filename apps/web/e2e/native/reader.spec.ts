import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { join } from "node:path";

// Standalone PDF.js reader: no app, native controls, IPC or custom form logic.
test("ordinary PDF.js filling changes the original radio but cannot change locked copies", async ({ page }) => {
  const root = process.env.PDF_CORE_QA_DIR;
  if (!root) throw Error("Set PDF_CORE_QA_DIR to the Rust witness directory");
  const desktop = process.env.PDF_DESKTOP_QA_DIR;
  const source = "../../experiments/migration-native/MIG-MVP-003/fixtures/radio.pdf";
  await page.route("**/reader.html", route => route.fulfill({ contentType: "text/html", body: "<main></main>" }));
  await page.route("**/reader/*.mjs", route => route.fulfill({
    path: join("node_modules/pdfjs-dist/build", new URL(route.request().url()).pathname.split("/").pop()!),
    contentType: "text/javascript",
  }));
  for (const file of [source, join(root, "locked-radio.pdf"), ...(desktop ? [join(desktop, "radio/copy.pdf")] : [])]) {
    await page.goto("/reader.html");
    await page.evaluate(async bytes => {
      const modulePath = "/reader/pdf.mjs";
      const { getDocument, GlobalWorkerOptions, AnnotationLayer } = await import(modulePath);
      GlobalWorkerOptions.workerSrc = "/reader/pdf.worker.mjs";
      const pdf = await getDocument({ data: new Uint8Array(bytes) }).promise;
      const sheet = await pdf.getPage(1);
      const layer = new AnnotationLayer({ div: document.querySelector("main"), page: sheet,
        viewport: sheet.getViewport({ scale: 1, dontFlip: true }), annotationStorage: pdf.annotationStorage });
      await layer.render({ annotations: await sheet.getAnnotations(), renderForms: true });
    }, Array.from(readFileSync(file)));
    const radios = page.locator('input[type="radio"]');
    await expect(radios).toHaveCount(2);
    if (file === source) {
      await expect(radios.first()).toBeChecked();
      await radios.last().click();
      await expect(radios.last()).toBeChecked();
    } else {
      await expect(radios.first()).toBeDisabled();
      await expect(radios.last()).toBeDisabled();
      await expect(radios.last()).toBeChecked();
      await radios.first().evaluate((radio: HTMLInputElement) => radio.click());
      await expect(radios.last()).toBeChecked();
      await expect(radios.first()).not.toBeChecked();
    }
  }
});
