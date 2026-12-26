import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { join } from "node:path";

// Browser only. No desktop claim: mock the dialog and IPC, use the actual
// three PDF byte sequences from the fixture and the locked Core tests.
test("three tabs, in-flight switch, edit, history, cancel, save and reopen", async ({ page }) => {
  const dir = process.env.PDF_CORE_QA_DIR;
  if (!dir) throw Error("Run cargo test -p pdf-core with PDF_CORE_QA_DIR first");
  const bytes = (path: string) => Array.from(readFileSync(path));
  await page.addInitScript(
    ({ original, ordered, marked }) => {
      let opens = 0,
        saves = 0;
      Object.assign(window, {
        __TAURI_INTERNALS__: {
          metadata: { currentWindow: { label: "main" } },
          transformCallback: () => 1,
          async invoke(cmd: string, args: { input: string }) {
            if (cmd === "plugin:event|listen") return 1;
            if (cmd === "native_status")
              return {
                profile: "native",
                engineBuild: "mupdf-1.27.2-rs-0.8.0",
                ipc: { major: 1, minor: 1 },
                capabilities: ["compose", "forms", "annotations", "native-text"],
              };
            if (cmd === "native_open") {
              const n = ++opens,
                data = n === 4 ? marked : original;
              const meta = new TextEncoder().encode(
                JSON.stringify({
                  errors: [],
                  files: [
                    {
                      documentId: "s" + n,
                      fileName: n === 4 ? "copy.pdf" : "same.pdf",
                      mimeType: "application/pdf",
                      byteLength: data.length,
                    },
                  ],
                }),
              );
              return [...data, ...meta, ...new Uint8Array(new Uint32Array([meta.length]).buffer)];
            }
            if (cmd === "native_info")
              return {
                rotations: [0, 0, 0],
                controls: [null, null, null],
                canDelete: [false, false, true],
                canDuplicate: false,
                canReorder: true,
                editError: null,
              };
            if (cmd === "native_release" || cmd === "native_accept") return;
            const input = JSON.parse(args.input);
            if (
              input.plan.pages[0].sourceDocumentId !== "s1" ||
              input.occurrences.map((o: { occurrenceId: string }) => o.occurrenceId).join() !== "p1,p0,p2"
            )
              throw "Conflict";
            if (cmd === "native_preview") {
              if (
                input.changes.length &&
                (input.changes[0].occurrenceId !== "p1" ||
                  input.changes[0].edit.kind !== "rectangle" ||
                  input.changes[0].edit.rect.length !== 4)
              )
                throw "Unsupported";
              return input.changes.length ? marked : ordered;
            }
            if (cmd === "native_compose") {
              document.body.dataset.suggestion = input.plan.outputName ?? "copie.pdf";
              if (saves++ < 2) throw "Cancelled";
              await new Promise((resolve) => setTimeout(resolve, 700));
              return {
                secondary: { state: "none" },
                primary: {
                  state: "committed",
                  observedLength: marked.length,
                  observedSha256: "a".repeat(64),
                  intent: {
                    expectedLength: marked.length,
                    expectedSha256: "a".repeat(64),
                    revision: input.planRevision,
                  },
                },
              };
            }
            throw Error(cmd);
          },
        },
      });
    },
    {
      original: bytes("../../experiments/migration-native/MIG-MVP-003/fixtures/workspace.pdf"),
      ordered: bytes(join(dir, "ordered.pdf")),
      marked: bytes(join(dir, "marked.pdf")),
    },
  );
  const network: string[] = [];
  page.on("request", r => {
    if (r.url().includes(":8000") || r.method() === "POST") network.push(r.url());
  });
  await page.goto("/");
  const click = (name: string) => page.locator(`button[aria-label="${name}"]`).click();
  const tabs = page.locator(".document-select");
  const dirty = page.locator(".document-tab__dirty");
  await click("Conversion");
  await expect(page.getByRole("button", { name: "OCR" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "OCR" })).toHaveAccessibleDescription(/version native/);
  await page.keyboard.press("Escape");
  for (let n = 1; n <= 3; n++) {
    await click("Ouvrir un PDF");
    await expect(tabs).toHaveCount(n);
  }
  await tabs.nth(0).click();
  await click("Augmenter le zoom");
  await click("Pages");
  await click("Organiser");
  await expect(page.getByLabel("Supprimer la page 1", {exact: true})).toBeDisabled();
  await click("Sélectionner la page 1");
  await page.getByLabel("Sélectionner la page 2", { exact: true }).click({ modifiers: ["Shift"] });
  await expect(page.locator(".organize-page.is-selected")).toHaveCount(2);
  await expect(dirty).toHaveCount(0);
  await click("Tourner la page 1 vers la droite");
  await expect(page.locator('.organize-page[data-rotation="90"]')).toHaveCount(2);
  await click("Annuler");
  await expect(dirty).toHaveCount(0);
  await click("Sélectionner la page 1");
  await click("Déplacer la page 2 vers la gauche");
  await expect(dirty).toHaveCount(1);
  await click("Annuler");
  await expect(dirty).toHaveCount(0);
  await click("Rétablir");
  await click("Pages");
  await click("Revenir à la lecture");
  await click("Formes et images");
  await click("Rectangle");
  const layer = page.locator(".pdf-edit-layer").first();
  await layer.scrollIntoViewIfNeeded();
  const box = await layer.boundingBox();
  if (!box) throw Error("Page absente");
  await page.mouse.move(box.x+40, box.y+65);
  await page.mouse.down();
  await page.mouse.move(box.x+130, box.y+95);
  await page.mouse.up();
  await expect(page.locator(".pdf-shape-edit")).toHaveCount(1);
  await click("Annuler");
  await expect(page.locator(".pdf-shape-edit")).toHaveCount(0);
  await click("Rétablir");
  await click("Enregistrer");
  await expect(page.locator(".export-read-feedback")).toContainText("annulée");
  await expect(dirty).toHaveCount(1);
  await page.locator(".document-close").first().click();
  await page.getByRole("dialog").getByRole("button",{name:"Annuler"}).click();
  await expect(tabs).toHaveCount(3);
  const openSaveAs = async () => {
    await page.locator(".file-menu > button").click();
    await page.getByRole("menuitem", { name: /Enregistrer sous/ }).click();
  };
  await openSaveAs();
  const dialog = page.getByRole("dialog");
  const name = dialog.getByLabel("Nom du fichier");
  const submit = dialog.getByRole("button", { name: "Enregistrer", exact: true });
  await expect(name).toHaveValue("copie.pdf");
  await name.fill("../Autre.pdf");
  await submit.click();
  await expect(dialog.getByRole("alert")).toContainText("invalide");
  await expect(page.locator("body")).toHaveAttribute("data-suggestion", "copie.pdf");
  await name.fill("Épreuve été.PDF");
  await submit.click();
  await expect(page.locator("body")).toHaveAttribute("data-suggestion", "Épreuve été.PDF");
  await expect(dialog.getByRole("alert")).toContainText("annulée");
  await expect(name).toHaveValue("Épreuve été.PDF");
  await expect(dirty).toHaveCount(1);
  await submit.click();
  await expect(dialog).toHaveCount(0);
  await tabs.nth(1).click();
  await openSaveAs();
  await expect(name).toHaveValue("copie.pdf");
  await dialog.getByRole("button", { name: "Annuler" }).click();
  await expect(page.locator(".document-tab.is-active .document-tab__dirty")).toHaveCount(0);
  await expect(dirty).toHaveCount(0);
  await expect(page.getByTestId("zoom-level")).toHaveText("100%");
  await tabs.first().click();
  await expect(page.getByTestId("zoom-level")).not.toHaveText("100%");
  await click("Ouvrir un PDF");
  await expect(tabs).toHaveCount(4);
  await expect(page.locator(".status-bar")).toContainText("copy.pdf");
  await expect(page.locator('[data-render-state="ready"] canvas').first()).toBeVisible();
  expect(network).toEqual([]);
});
