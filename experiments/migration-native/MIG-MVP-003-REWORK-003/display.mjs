import { chromium, firefox } from "../../../apps/web/node_modules/playwright/index.mjs";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";

const [directory, origin = "http://127.0.0.1:5173"] = process.argv.slice(2);
if (!directory) throw Error("Usage: node display.mjs OUTPUT [VITE_URL]");
await mkdir(directory, { recursive: true });

const fixture = "apps/web/e2e/fixtures/";
const corpus = [
  ["vector", fixture + "pdf-render-sharpness.pdf", 1],
  ["scan", fixture + "conversion-scan.pdf", 1],
  ["complex", "experiments/migration-native/MIG-MVP-002/fixtures/complex.pdf", 4],
  ["mixed", fixture + "pdf-landscape-portrait.pdf", 4],
  ["large", fixture + "pdf-multipage-250.pdf", 250],
];
if (process.env.QA_PUBLIC_PDF) {
  corpus.splice(0, corpus.length, ["public", process.env.QA_PUBLIC_PDF, Number(process.env.QA_PUBLIC_PAGES)]);
}
const sources = await Promise.all(corpus.map(async ([name, path, pages]) => ({
  name, path, pages, bytes: Array.from(await readFile(path)),
})));
const zooms = [25, 75, 100, 50, 150, 200];
const ratios = [1, 1.25, 1.5, 2];
const browser = await chromium.launch({ env: process.env });
const system = await browser.newBrowserCDPSession();
async function browserRss() {
  if (process.platform !== "linux") return null;
  const { processInfo } = await system.send("SystemInfo.getProcessInfo");
  const statuses = await Promise.all(processInfo.map(({ id }) =>
    readFile(`/proc/${id}/status`, "utf8").catch(() => "")));
  return Math.round(statuses.reduce((sum, status) =>
    sum + Number(status.match(/^VmRSS:\s+(\d+)/m)?.[1] ?? 0), 0) / 1024);
}

const measures = [];
const shots = [];
const renderer = JSON.parse(await readFile(resolve("apps/web/node_modules/pdfjs-dist/package.json"), "utf8")).version;

try {
  for (const dpr of ratios) {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: dpr });
    const page = await context.newPage();
    await page.addInitScript(files => {
      let next = 0;
      const opened = new Map();
      Object.assign(window, { __TAURI_INTERNALS__: {
        metadata: { currentWindow: { label: "main" } },
        transformCallback: () => 1,
        async invoke(command, args) {
          if (command === "plugin:event|listen") return 1;
          if (command === "native_status") return { profile: "native", engineBuild: "mupdf-1.27.2-rs-0.8.0", ipc: { major: 1, minor: 1 }, capabilities: ["compose", "forms", "annotations", "native-text"] };
          if (command === "native_open") {
            const file = files[next++];
            const documentId = "s" + next;
            opened.set(documentId, file);
            const meta = new TextEncoder().encode(JSON.stringify({ errors: [], files: [{
              documentId, fileName: file.name + ".pdf", mimeType: "application/pdf", byteLength: file.bytes.length,
            }] }));
            return [...file.bytes, ...meta, ...new Uint8Array(new Uint32Array([meta.length]).buffer)];
          }
          if (command === "native_info") {
            const file = opened.get(args.id);
            return { rotations: Array(file.pages).fill(0), controls: Array(file.pages).fill(null), canDelete: Array(file.pages).fill(false), canReorder: true, editError: null };
          }
          throw Error(command);
        },
      } });
    }, sources);
    await page.goto(origin);
    const click = label => page.locator(`button[aria-label="${label}"]`).first().click();
    const canvas = page.locator('.pdf-page[data-page-buffer="front"] .pdf-canvas').first();
    async function read(zoom, extra = {}) {
      const sample = await canvas.evaluate((el, details) => {
        const size = element => {
          const box = element?.getBoundingClientRect();
          return box ? [box.width, box.height] : null;
        };
        return {
          ...details, sampling: getComputedStyle(el).imageRendering, filter: getComputedStyle(el).filter,
          cssTransform: getComputedStyle(el).transform, fonts: document.fonts.status, dpr: devicePixelRatio, renderZoom: Number(el.dataset.renderZoom),
          css: size(el), surface: size(el.parentElement),
          text: size(el.parentElement.querySelector(".textLayer")),
          overlay: size(el.parentElement.querySelector(".pdf-edit-layer")),
          backing: [el.width, el.height], outputScale: Number(el.dataset.renderPixelRatio),
          transform: el.dataset.renderTransform?.split(",").map(Number) ??
            [Number(el.dataset.renderPixelRatio), 0, 0, Number(el.dataset.renderPixelRatio), 0, 0],
          visibleMiB: [...document.querySelectorAll("canvas")].reduce((n, c) => n + c.width * c.height * 4, 0) / 2 ** 20,
          tabs: document.querySelectorAll(".document-tab").length,
        };
      }, { zoom, ...extra });
      return { ...sample, browserRssMiB: await browserRss() };
    }
    const snapshot = async (name, zoom, pdfSize, ratio = dpr, cdp) => {
      const viewport = page.viewportSize();
      const bounds = await canvas.boundingBox();
      const clipped = [Math.min(bounds.width - 4, viewport.width - bounds.x - 4, 620), Math.min(bounds.height - 4, viewport.height - bounds.y - 4, 760)];
      if (bounds.x < 0 || bounds.y < 0 || clipped.some(n => n < 8)) return;
      const clip = { x: Math.ceil(bounds.x), y: Math.ceil(bounds.y), width: Math.floor(clipped[0]), height: Math.floor(clipped[1]) };
      const path = `${name}-${zoom}-${ratio}.png`;
      if (cdp) {
        const { data } = await cdp.send("Page.captureScreenshot", { format: "png", clip: { ...clip, scale: 1 } });
        await writeFile(resolve(directory, path), Buffer.from(data, "base64"));
      } else {
        await page.screenshot({ path: resolve(directory, path), clip, scale: "device" });
      }
      shots.push({ path, name, zoom, dpr: ratio, pdfSize, origin: [bounds.x, bounds.y], clip });
    };
    for (const [name] of corpus) {
      await click("Ouvrir un PDF");
      await page.locator(`.document-select[title="${name}.pdf"]`).waitFor();
      let previous = 100;
      const levels = ["vector", "public"].includes(name) ? zooms : [100, 200];
      for (const zoom of levels) {
        const started = performance.now();
        const control = zoom > previous ? "Augmenter le zoom" : "Réduire le zoom";
        const steps = Math.round(Math.abs(zoom - previous) / 10);
        if (previous === 75 && zoom === 100) await page.keyboard.press("Control+0");
        else if (steps) await page.getByRole("button", { name: control, exact: true }).evaluate((button, count) => {
          for (let step = 0; step < count; step++) button.click();
        }, steps);
        const lastInput = performance.now();
        await page.waitForFunction(value => {
          const current = document.querySelector('.pdf-page[data-page-buffer="front"][data-page-number="1"] .pdf-canvas');
          return current?.closest(".pdf-page")?.dataset.renderState === "ready"
            && Math.abs(Number(current.dataset.renderZoom) - value) < 0.001;
        }, zoom / 100);
        const info = await read(zoom, { name, burstMs: Math.round(performance.now() - started), settleMs: Math.round(performance.now() - lastInput) });
        measures.push(info);
        await snapshot(name, zoom, info.css.map(value => value / (zoom / 100)));
        if (process.env.QA_COMPARE_SAMPLING && zoom <= 100) {
          const css = await page.addStyleTag({ content: ".pdf-canvas { image-rendering: auto !important }" });
          await snapshot(name + "-auto", zoom, info.css.map(value => value / (zoom / 100)));
          await css.evaluate(node => node.remove());
        }
        previous = zoom;
      }
      if (name === "vector" && dpr === 1) {
        const cdp = await context.newCDPSession(page);
        await cdp.send("Emulation.setDeviceMetricsOverride", {
          width: 1440, height: 1000, deviceScaleFactor: 2, mobile: false,
        });
        await page.waitForFunction(() => devicePixelRatio === 2);
        const changed = performance.now();
        const refreshed = await page.waitForFunction(() => {
          const el = document.querySelector(".pdf-canvas");
          return el && Number(el.dataset.renderPixelRatio) === 2;
        }, null, { timeout: 1250 }).then(() => true, () => false);
        measures.push(await read(200, { name, event: "live DPR 1 to 2", refreshed, settleMs: Math.round(performance.now() - changed) }));
        await snapshot("vector-live-dpr", 200, [600, 800], 2, cdp);
        await cdp.send("Emulation.clearDeviceMetricsOverride");
      }
      if (name === "mixed") {
        const mode = page.getByLabel("Mode d'affichage");
        await mode.selectOption("single-page");
        await click("Page suivante");
        await page.locator('.pdf-page[data-page-number="2"][data-page-buffer="front"][data-render-state="ready"]').waitFor();
        const portraitToLandscape = await read(null, { name: "landscape", event: "fit after navigation" });
        measures.push(portraitToLandscape);
        await snapshot("landscape-fit", "page-2", portraitToLandscape.css);
        await page.setViewportSize({ width: 1180, height: 760 });
        await page.waitForFunction(previousSize => {
          const el = document.querySelector('.pdf-page[data-page-number="2"] canvas.pdf-canvas');
          return el?.closest(".pdf-page")?.dataset.renderState === "ready" && el.width !== previousSize;
        }, portraitToLandscape.backing[0]);
        measures.push(await read(null, { name: "landscape", event: "fit after resize" }));
        await mode.selectOption("presentation");
        await page.waitForFunction(previousSize => {
          const article = document.querySelector('.viewer--presentation .pdf-page[data-page-buffer="front"]');
          const el = article?.querySelector("canvas.pdf-canvas");
          const surfaceWidth = el?.parentElement.getBoundingClientRect().width;
          return el && article.dataset.renderState === "ready" && surfaceWidth > previousSize + 1
            && Math.abs(720 * Number(el.dataset.renderZoom) - surfaceWidth) < 0.1;
        }, 590.4);
        measures.push(await read(null, { name: "landscape", event: "presentation after final fit" }));
        await page.keyboard.press("Escape");
        await mode.selectOption("continuous");
        await page.setViewportSize({ width: 1440, height: 1000 });
      }
    }
    await context.close();
  }
} finally {
  await browser.close();
  await writeFile(resolve(directory, "measurements.json"), JSON.stringify({
    chromium: browser.version(), renderer, platform: process.platform, measures, shots,
  }, null, 2) + "\n");
}

try {
  const comparator = await firefox.launch({ env: process.env, firefoxUserPrefs: { "pdfjs.disabled": false } });
  try {
    const page = await comparator.newPage();
    await page.goto(origin + "/e2e/fixtures/pdf-render-sharpness.pdf");
    await page.locator(".pdfViewer .page canvas").first().waitFor({ timeout: 5000 });
    console.log("Firefox lecteur intégré disponible", comparator.version());
  } finally { await comparator.close(); }
} catch (error) {
  console.log("Firefox lecteur intégré indisponible dans cette session:", String(error));
}
