import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdtempSync, mkdirSync, rmSync, appendFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const desktop = dirname(fileURLToPath(import.meta.url));

test("native:start vérifie le wrapper complet avant tout lancement", () => {
  // The fixture is isolated inside the workspace and contains only public sources.
  const fixture = mkdtempSync(join(desktop, ".mupdf-test-"));
  try {
    for (const name of ["native.mjs", "mupdf-profile.mjs", "package.json"]) {
      cpSync(join(desktop, name), join(fixture, name));
    }
    mkdirSync(join(fixture, "src-tauri"));
    cpSync(join(desktop, "src-tauri", "Cargo.lock"), join(fixture, "src-tauri", "Cargo.lock"));
    cpSync(join(desktop, "src-tauri", "tauri.native.conf.json"), join(fixture, "src-tauri", "tauri.native.conf.json"));
    cpSync(join(desktop, "src-tauri", "vendor"), join(fixture, "src-tauri", "vendor"), { recursive: true });
    const run = () => spawnSync("npm", ["run", "native:start"], { cwd: fixture, encoding: "utf8", shell: process.platform === "win32" });
    const valid = run();
    assert.notEqual(valid.status, 0);
    assert.match(valid.stderr, /Exécutez npm run native:build/);
    assert.doesNotMatch(valid.stderr, /Empreinte du patch MuPDF incorrecte/);

    const build = join(fixture, "build", "native-mvp-abcdef");
    mkdirSync(build, { recursive: true });
    writeFileSync(join(build, process.platform === "win32" ? "pdf-studio-local.exe" : "pdf-studio-local"), "not an executable");
    appendFileSync(join(fixture, "src-tauri", "vendor", "mupdf-0.8.0", "src", "pdf", "document.rs"), "\n// tampered\n");
    const invalid = run();
    assert.notEqual(invalid.status, 0);
    assert.match(invalid.stderr, /Empreinte du patch MuPDF incorrecte/);
    assert.doesNotMatch(invalid.stdout, /Démarrage/);
  } finally {
    rmSync(fixture, { recursive: true, force: true });
  }
});
