import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

// Real workspace and PDF.js. Capture the outgoing plan before the desktop
// transaction. GREF A2 has an offset 213 × 152 crop at (12, 8).
for (const dpr of [1, 2]) {
  test.describe(`Rotated crop at DPR ${dpr}`, () => {
    test.use({ deviceScaleFactor: dpr });
    test("maps CSS pointer positions to PDF points across zoom and resize", async ({ page }) => {
      test.setTimeout(90_000);
      const file = readFileSync("../../experiments/migration-native/MIG-003/fixtures/gref-a.pdf");
      await page.addInitScript((data) => {
        Object.assign(window, { __TAURI_INTERNALS__: {
          metadata: { currentWindow: { label: "main" } },
          transformCallback: () => 1,
          async invoke(cmd: string, args: { input: string }) {
            if (cmd === "plugin:event|listen") return 1;
            if (cmd === "native_status") return { profile: "native", engineBuild: "mupdf-1.27.2-rs-0.8.0",
              ipc: { major: 1, minor: 1 }, capabilities: ["compose", "forms", "annotations", "native-text"] };
            if (cmd === "native_open") {
              const meta = new TextEncoder().encode(JSON.stringify({ errors: [], files: [{
                documentId: "s1", fileName: "crop.pdf", mimeType: "application/pdf", byteLength: data.length,
              }] }));
              return [...data, ...meta, ...new Uint8Array(new Uint32Array([meta.length]).buffer)];
            }
            if (cmd === "native_info") return { rotations: [0, 0], controls: [null, null],
              canDelete: [false, false], canDuplicate: false, canReorder: true, editError: null };
            if (cmd === "native_preview") {
              document.body.dataset.plan = args.input;
              throw "Cancelled";
            }
            throw Error(cmd);
          },
        } });
      }, Array.from(file));
      await page.goto("/");
      const click = (name: string) => page.locator(`button[aria-label="${name}"]`).click();
      await click("Ouvrir un PDF");
      await expect(page.locator(".document-select")).toHaveCount(1);
      await click("Pages");
      await click("Organiser");
      await click("Tourner la page 2 vers la droite");
      await click("Déplacer la page 2 vers la gauche");
      await click("Pages");
      await click("Revenir à la lecture");
      const layer = page.locator(".pdf-edit-layer").first();
      let previous = 100;
      const expected = [];
      for (const zoom of [50, 100, 150]) {
        await page.setViewportSize({ width: 1080 + zoom, height: 770 + zoom });
        for (let i = 0; i < Math.abs(zoom - previous) / 10; i++)
          await click(zoom > previous ? "Augmenter le zoom" : "Réduire le zoom");
        previous = zoom;
        await expect(page.getByTestId("zoom-level")).toHaveText(zoom + "%");
        await expect(layer).toHaveCSS("width", (152 * zoom / 100) + "px");
        await click("Annotations");
        await click("Commentaire");
        await layer.scrollIntoViewIfNeeded();
        const box = await layer.boundingBox();
        if (!box) throw Error("Page absente");
        const x = Math.floor(box.x + box.width * 0.4);
        const y = Math.floor(box.y + box.height * zoom / 250);
        await page.mouse.click(x, y);
        const left = 12 + (y - box.y) * 213 / box.height;
        const bottom = 8 + (x - box.x) * 152 / box.width;
        expected.push([left, bottom, left + 18, bottom + 18]);
        await page.locator(".comment-dialog textarea").fill("Note " + zoom);
        await page.locator(".comment-dialog").getByRole("button", { name: "Ajouter" }).click();
      }
      await click("Enregistrer");
      await expect(page.locator("body")).toHaveAttribute("data-plan", /changes/);
      const { changes } = JSON.parse((await page.locator("body").getAttribute("data-plan"))!);
      expect(changes).toHaveLength(3);
      expected.forEach((rect, i) => {
        expect(changes[i]).toMatchObject({ occurrenceId: "p1", edit: { kind: "comment" } });
        rect.forEach((value, j) => expect(changes[i].edit.rect[j]).toBeCloseTo(value, 6));
      });
    });
  });
}
