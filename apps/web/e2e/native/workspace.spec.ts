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
                  String(input.changes[0].edit.rect) !== "58.5,73,178.5,95")
              )
                throw "Unsupported";
              return input.changes.length ? marked : ordered;
            }
            if (cmd === "native_compose") {
              if (!saves++) throw "Cancelled";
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
  await page.goto("/");
  const click = (name: string) => page.getByRole("button", { name, exact: true }).click();
  const tabs = page.locator(".document-select");
  const dirty = page.locator(".document-tab__dirty");
  for (let n = 1; n <= 3; n++) {
    await click("Ouvrir");
    await expect(tabs).toHaveCount(n);
  }
  await tabs.nth(0).click();
  await click("Agrandir le zoom");
  await page.locator(".sidebar-page").nth(1).click();
  await click("Déplacer avant");
  await expect(dirty).toHaveCount(1);
  await click("Modifier");
  await page.getByLabel("Outil").selectOption("rectangle");
  await click("Appliquer");
  await expect(page.getByText("Supprimer l’objet")).toBeVisible();
  await click("Annuler");
  await expect(page.getByText("Supprimer l’objet")).toHaveCount(0);
  await click("Rétablir");
  await click("Enregistrer une copie");
  await expect(page.getByRole("status")).toContainText("annulée");
  await expect(dirty).toHaveCount(1);
  page.once("dialog", (d) => d.dismiss());
  await page.locator(".document-close").first().click();
  await expect(tabs).toHaveCount(3);
  await click("Enregistrer une copie");
  await tabs.nth(1).click();
  await expect(page.locator("main")).toHaveAttribute("aria-busy", "true");
  await expect(page.locator(".document-tab.is-active .document-tab__dirty")).toHaveCount(0);
  await expect(dirty).toHaveCount(0);
  await expect(page.getByTitle("Zoom 100 %")).toHaveText("100 %");
  await tabs.first().click();
  await expect(page.getByTitle("Zoom 100 %")).toHaveText("125 %");
  await expect(page.getByRole("status")).toContainText("vérifiée");
  await click("Ouvrir");
  await expect(tabs).toHaveCount(4);
  await expect(page.locator(".status-bar")).toContainText("copy.pdf");
  await expect(page.locator('[data-render="ready"] canvas')).toBeVisible();
});
