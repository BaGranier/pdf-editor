import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

test("wheel burst anchors the page, stays local and settles at the new DPR", async ({ page, context }) => {
  const data = [...readFileSync("e2e/fixtures/pdf-render-sharpness.pdf")];
  await page.addInitScript(bytes => {
    let count = 0;
    Object.assign(window, { __TAURI_INTERNALS__: {
      metadata: { currentWindow: { label: "main" } },
      transformCallback: () => 1,
      async invoke(command: string) {
        if (command === "plugin:event|listen") return 1;
        if (command === "native_status") return { profile: "native", engineBuild: "mupdf-1.27.2-rs-0.8.0",
          ipc: { major: 1, minor: 1 }, capabilities: ["compose", "forms", "annotations", "native-text"] };
        if (command === "native_open") {
          const id = ++count;
          const meta = new TextEncoder().encode(JSON.stringify({ errors: [], files: [{
            documentId: "s" + id, fileName: id + ".pdf", mimeType: "application/pdf", byteLength: bytes.length,
          }] }));
          return [...bytes, ...meta, ...new Uint8Array(new Uint32Array([meta.length]).buffer)];
        }
        if (command === "native_info") return { rotations: [0], controls: [null], canDelete: [false], canReorder: true, editError: null };
        throw Error(command);
      },
    } });
  }, data);
  await page.goto("/");
  const click = (name: string) => page.locator(`button[aria-label="${name}"]`).click();
  await click("Ouvrir un PDF");
  const viewer = page.getByTestId("pdf-viewer");
  const surface = viewer.locator(".page-surface").first();
  const canvas = surface.locator("canvas.pdf-canvas");
  const mode = page.getByLabel("Mode d'affichage");
  const zoom = page.getByTestId("zoom-level");
  await expect(canvas).toHaveAttribute("data-render-zoom", "1");
  for (const _ of [1, 2, 3, 4, 5]) await click("Augmenter le zoom");
  await expect(zoom).toHaveText("150%");

  await viewer.evaluate(el => { el.scrollTop = 90; el.scrollLeft = 100; });
  const point = await viewer.evaluate(el => {
    const rect = el.getBoundingClientRect();
    return { x: Math.round(rect.left + rect.width * 0.63), y: Math.round(rect.top + rect.height * 0.53) };
  });
  const fraction = () => surface.evaluate((el, cursor) => {
    const rect = el.getBoundingClientRect();
    return [(cursor.x - rect.left) / rect.width, (cursor.y - rect.top) / rect.height];
  }, point);
  const before = await fraction();
  await viewer.evaluate(el => el.addEventListener("wheel", event => {
    if (!(event instanceof WheelEvent)) return;
    el.dataset.receivedDelta = String(event.deltaY);
    el.dataset.receivedMode = String(event.deltaMode);
  }, { capture: true, once: true }));
  await page.mouse.move(point.x, point.y);
  await page.keyboard.down("Control");
  await page.mouse.wheel(0, -70);
  await page.keyboard.up("Control");
  await expect(viewer).toHaveAttribute("data-received-mode", "0");
  const delta = Number(await viewer.getAttribute("data-received-delta"));
  expect(delta).toBeLessThan(0);
  const firstZoom = Math.round(150 * Math.exp(-delta * 0.002));
  await expect(zoom).toHaveText(firstZoom + "%");
  const after = await fraction();
  expect(Math.abs(after[0] - before[0])).toBeLessThan(0.003);
  expect(Math.abs(after[1] - before[1])).toBeLessThan(0.003);
  await expect.poll(async () => Number(await canvas.getAttribute("data-render-zoom"))).toBeCloseTo(firstZoom / 100, 6);
  // Start a separate gesture, independent of sub-percent residual from the first.
  await page.waitForTimeout(200);
  await surface.evaluate((el, cursor) => {
    // All samples within one frame. Their sum corresponds to one 100px wheel delta.
    for (let i = 0; i < 10; i++) el.dispatchEvent(new WheelEvent("wheel", {
      clientX: cursor.x, clientY: cursor.y, bubbles: true, cancelable: true, ctrlKey: true, deltaY: -10,
    }));
  }, point);
  const secondZoom = Math.round(firstZoom * Math.exp(0.2));
  await expect(zoom).toHaveText(secondZoom + "%");
  await expect.poll(async () => Number(await canvas.getAttribute("data-render-zoom"))).toBeCloseTo(secondZoom / 100, 6);
  const scroll = await viewer.evaluate(el => el.scrollTop);
  await page.mouse.wheel(0, 100);
  await expect.poll(() => viewer.evaluate(el => el.scrollTop)).toBeGreaterThan(scroll);
  await expect(zoom).toHaveText(secondZoom + "%");
  expect(await page.evaluate(() => visualViewport?.scale)).toBe(1);

  const dimensions = () => canvas.evaluate((el: HTMLCanvasElement) => ({
    width: el.width, height: el.height, dpr: devicePixelRatio,
    css: el.getBoundingClientRect().width, surface: el.parentElement!.getBoundingClientRect().width,
    overlay: el.parentElement!.querySelector(".pdf-edit-layer")?.getBoundingClientRect().width,
  }));
  const cdp = await context.newCDPSession(page);
  await cdp.send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 820, deviceScaleFactor: 1.25, mobile: false });
  await expect.poll(async () => (await dimensions()).width).toBe(Math.floor(600 * secondZoom / 100 * 1.25));
  const size = await dimensions();
  expect(size.height).toBe(Math.floor(800 * secondZoom / 100 * 1.25));
  expect(size).toMatchObject({ dpr: 1.25, css: size.surface, overlay: size.surface });
  await cdp.send("Emulation.clearDeviceMetricsOverride");

  await mode.selectOption("single-page");
  await expect(viewer).toHaveClass(/viewer--single-page/);
  await expect.poll(async () => Number.parseInt((await zoom.textContent()) ?? "", 10)).toBeLessThan(200);
  const fitted = await zoom.textContent();
  await viewer.evaluate(el => {
    const textarea = document.createElement("textarea");
    el.append(textarea);
    textarea.focus();
    textarea.dispatchEvent(new WheelEvent("wheel", { bubbles: true, cancelable: true, ctrlKey: true, deltaY: -80 }));
    textarea.remove();
  });
  await expect(zoom).toHaveText(fitted!);
  await surface.evaluate(el => {
    for (let i = 0; i < 10; i++) el.dispatchEvent(new WheelEvent("wheel", { bubbles: true, cancelable: true, ctrlKey: true, deltaY: -180 }));
  });
  await expect(zoom).toHaveText("400%");
  await expect(page.locator(".document-tab__dirty")).toHaveCount(0);

  await mode.selectOption("continuous");
  await click("Ouvrir un PDF");
  await expect(page.locator(".document-select")).toHaveCount(2);
  await expect(zoom).toHaveText("100%");
  await page.locator(".document-select").first().click();
  await expect(zoom).toHaveText("400%");
  await expect(viewer.locator('[data-render-state="ready"] canvas.pdf-canvas')).toBeVisible();

  await surface.evaluate(el => {
    for (let i = 0; i < 10; i++) el.dispatchEvent(new WheelEvent("wheel", {
      bubbles: true, cancelable: true, ctrlKey: true, deltaY: 180,
    }));
  });
  await expect(zoom).toHaveText("25%");
  await expect(canvas).toHaveAttribute("data-render-zoom", "0.25");
  await expect(canvas).toHaveCSS("image-rendering", "pixelated");
  await expect(page.locator(".document-tab__dirty")).toHaveCount(0);
});
