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
      const blocked = page.getByLabel("Supprimer la page 1", { exact: true });
      await expect(blocked).toBeDisabled();
      await expect(blocked).toHaveAccessibleDescription(/destinations/);
      await blocked.evaluate((button: HTMLButtonElement) => button.click());
      await expect(page.locator(".organize-page")).toHaveCount(2);
      await expect(page.locator(".document-tab__dirty")).toHaveCount(0);
      await expect(page.getByLabel("Annuler", { exact: true })).toBeDisabled();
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
        const marker = page.locator(".pdf-comment-marker--local").last();
        await expect(marker).toHaveCSS("width", (18 * zoom / 100) + "px");
        const bounds = await marker.boundingBox();
        if (!bounds) throw Error("Commentaire absent");
        expect(bounds.x).toBeCloseTo(x, 1);
        expect(bounds.y).toBeCloseTo(y, 1);
      }
      await click("Texte");
      await click("Ajouter du texte");
      const box = await layer.boundingBox();
      if (!box) throw Error("Page absente");
      const x = Math.floor(box.x + 118), y = Math.floor(box.y + 52);
      // Start horizontal around the same center, then rotate via the inspector.
      // The exact PDF rectangle and all three comment rectangles remain the prior oracles.
      await page.mouse.move(x - 64.5, y + 64.5);
      await page.mouse.down();
      await page.mouse.move(x + 100.5, y + 100.5);
      await page.mouse.up();
      const block = page.locator(".pdf-text-edit");
      const input = block.locator("textarea");
      await expect(page.getByLabel("Propriétés du texte ajouté")).toBeVisible();
      const orientation = page.getByLabel("Orientation du texte");
      await expect(orientation).toHaveValue("0");
      await expect(block).toHaveCSS("transform", "matrix(1, 0, 0, 1, 0, 0)");
      await orientation.selectOption("180");
      await expect(block).toHaveCSS("transform", "matrix(-1, 0, 0, -1, 0, 0)");
      await orientation.selectOption("270");
      await expect(block).toHaveCSS("transform", "matrix(0, -1, 1, 0, 0, 0)");
      await orientation.selectOption("90");
      await expect(block).toHaveCSS("transform", "matrix(0, 1, -1, 0, 0, 0)");
      await click("Annuler");
      await expect(orientation).toHaveValue("270");
      await click("Rétablir");
      await expect(orientation).toHaveValue("90");
      await input.fill("é");
      await expect(page.getByRole("tooltip")).toHaveCount(0);
      await input.fill("漢");
      await expect(page.getByRole("tooltip")).toContainText("ASCII");
      await input.fill("ABCDEFGHIJKLMNOPQRSTUVWXYZ");
      await expect(page.getByRole("tooltip")).toContainText("dépasse");
      await input.fill("Courier");
      await input.blur();
      await expect(block.locator("svg text")).toHaveText("Courier");
      await expect(block).toHaveCSS("width", "165px");
      await expect(block).toHaveCSS("height", "36px");
      const drag = async (target: string, dx: number, dy: number) => {
        const handle = await block.locator(target).boundingBox();
        if (!handle) throw Error("Poignée absente");
        const a = handle.x + handle.width / 2, b = handle.y + handle.height / 2;
        await page.mouse.move(a, b);
        await page.mouse.down();
        await page.mouse.move(a + dx, b + dy);
        await page.mouse.up();
      };
      await drag(".pdf-text-edit__drag-handle", 6, 9);
      const moved = await block.boundingBox();
      expect(moved?.x).toBeCloseTo(x + 6, 1);
      expect(moved?.y).toBeCloseTo(y + 9, 1);
      await drag('[data-resize-handle="se"]', 0, 15);
      await expect(block).toHaveCSS("width", "180px");
      await click("Annuler");
      await expect(block).toHaveCSS("width", "165px");
      await click("Rétablir");
      await expect(block).toHaveCSS("width", "180px");
      for (let i = 0; i < 10; i++) await click("Réduire le zoom");
      await expect(block).toHaveCSS("width", "60px");
      await expect(block).toHaveCSS("height", "12px");
      await expect(block).toHaveAttribute("data-text-overflow", "false");
      await click("Enregistrer");
      await expect(page.locator("body")).toHaveAttribute("data-plan", /changes/);
      const { changes } = JSON.parse((await page.locator("body").getAttribute("data-plan"))!);
      expect(changes).toHaveLength(4);
      expect(changes[3]).toMatchObject({ occurrenceId: "p1", edit: { kind: "text", text: "Courier", size: 12 } });
      const u = 12 + (y + 9 - box.y) / 1.5, v = 8 + (x + 6 - box.x) / 1.5;
      [u, v, u + 120, v + 24].forEach((value, i) => expect(changes[3].edit.rect[i]).toBeCloseTo(value, 6));
      expected.forEach((rect, i) => {
        expect(changes[i]).toMatchObject({ occurrenceId: "p1", edit: { kind: "comment" } });
        rect.forEach((value, j) => expect(changes[i].edit.rect[j]).toBeCloseTo(value, 6));
      });
    });
  });
}
