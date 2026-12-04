import { readFileSync } from "node:fs";
import { expect, test } from "../helpers/qa-test";
import { fixtures, getStoredDocuments, openApp, openPdf } from "../helpers/app";

test("QA-E2E-002 @smoke ouvre et rend un PDF valide", async ({ page, qa }) => {
  await openApp(page);
  expect(await page.evaluate(() => "__TAURI_INTERNALS__" in window)).toBe(false);
  await qa.measure("open-small-pdf", () => openPdf(page, fixtures.fivePages));

  await expect(page.getByText("5 pages", { exact: true }).first()).toBeVisible();
  await expect(page.locator(".pdf-page")).toHaveCount(5);
  await expect(page.locator(".pdf-canvas").first()).toBeVisible();
});

test("ouvre et réactive les PDF issus des réponses binaires Desktop", async ({ page }) => {
  const frame = (files: { id: string; name: string; path: string }[]) => {
    const contents = files.map(({ path }) => readFileSync(path));
    const metadata = Buffer.from(JSON.stringify({
      files: files.map(({ id, name }, index) => ({
        documentId: id, fileName: name, mimeType: "application/pdf", byteLength: contents[index].length,
      })),
      errors: [],
    }));
    const trailer = Buffer.alloc(4);
    trailer.writeUInt32LE(metadata.length);
    return Array.from(Buffer.concat([...contents, metadata, trailer]));
  };
  await page.addInitScript(({ startup, selected, empty }) => {
    let firstPoll = true;
    Object.defineProperty(window, "__TAURI_INTERNALS__", { value: {
      invoke: async (command: string) => {
        if (command === "get_backend_status") return { state: "ready", baseUrl: "http://127.0.0.1:8000", logPath: "", message: null };
        if (command === "get_startup_pdfs") {
          const frame = firstPoll ? startup : empty;
          firstPoll = false;
          return Uint8Array.from(frame).buffer;
        }
        if (command === "open_pdf") return Uint8Array.from(selected).buffer;
      },
    } });
  }, {
    startup: frame([{ id: "desktop-1", name: "démarrage.pdf", path: fixtures.onePage }]),
    selected: frame([{ id: "desktop-2", name: "sélection.pdf", path: fixtures.fivePages }]),
    empty: frame([]),
  });
  await openApp(page);
  const openButton = page.locator("button.toolbar-icon-button[aria-label='Ouvrir un PDF']");
  await expect(page.getByRole("region", { name: "Aperçu PDF démarrage.pdf" })).toBeVisible();
  await openButton.click();
  await expect(page.getByRole("region", { name: "Aperçu PDF sélection.pdf" })).toBeVisible();
  await expect(page.locator(".pdf-canvas").first()).toBeVisible();
  await page.getByRole("button", { name: "démarrage.pdf", exact: true }).click();
  await expect(page.getByRole("region", { name: "Aperçu PDF démarrage.pdf" })).toBeVisible();
  await openButton.click();
  await expect(page.getByRole("region", { name: "Aperçu PDF sélection.pdf" })).toBeVisible();
  await expect(page.locator(".document-tab")).toHaveCount(2);
  expect(await getStoredDocuments(page)).toHaveLength(0);
});

test("QA-E2E-014 @smoke refuse un PDF corrompu puis accepte un PDF valide", async ({
  page,
  qa,
}) => {
  qa.allowError(/InvalidPDF|Invalid PDF|PDF.*corrupt|format error/i);
  await openApp(page);
  await page.locator("input[type='file'][aria-label='Ouvrir un PDF']").setInputFiles(fixtures.corrupted);

  await expect(
    page
      .getByRole("complementary", { name: "Documents ouverts" })
      .getByText("Impossible d'ouvrir pdf-corrupted.pdf."),
  ).toBeVisible();
  await expect(page.locator(".document-tab")).toHaveCount(0);
  expect(await getStoredDocuments(page)).toHaveLength(0);

  await openPdf(page, fixtures.onePage);
});

test("QA-E2E-016 @slow @regression garde huit documents accessibles", async ({
  page,
  qa,
}) => {
  await openApp(page);
  await qa.measure("open-eight-documents", async () => {
    for (let index = 0; index < 8; index += 1) {
      await page.locator("input[type='file'][aria-label='Ouvrir un PDF']").setInputFiles(fixtures.onePage);
      await expect(page.locator(".document-tab")).toHaveCount(index + 1);
    }
  });

  await expect(page.locator(".document-tab")).toHaveCount(8);
  await page.locator(".document-select").first().click();
  await expect(page.locator(".document-select").first()).toHaveAttribute("aria-current", "true");
  await page.locator(".document-close").first().click();
  await expect(page.locator(".document-tab")).toHaveCount(7);
});
