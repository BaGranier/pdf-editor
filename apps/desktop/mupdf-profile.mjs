import { readFileSync } from "node:fs";
import { join } from "node:path";
import { spawnSync } from "node:child_process";

const pinned = new Map([
  ["mupdf", "185fb74927a40c569b7152c01c73f4c0206059b8b3d37c7eb007cc3f63453b64"],
  ["mupdf-sys", "1c20755e9694e43da4ce8ee2e0211d63883cccd68d314ea4d518c031efee7d8e"],
]);

export function checkLock() {
  const lock = readFileSync(new URL("./src-tauri/Cargo.lock", import.meta.url), "utf8").replaceAll("\r\n", "\n");
  for (const [name, hash] of pinned) {
    const expected = `name = "${name}"\nversion = "0.8.0"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "${hash}"`;
    if (!lock.includes(expected)) throw new Error(`Provenance MuPDF inattendue pour ${name}.`);
  }
}

// Check the archives that this exact Cargo invocation used before staging
// or running a prototype. Stub functions may remain when features are off.
export function checkArchives(messages) {
  const sys = messages.find(item => item.reason === "build-script-executed" &&
    item.package_id.endsWith("#mupdf-sys@0.8.0"));
  if (!sys) throw new Error("Artefacts mupdf-sys introuvables dans le résultat Cargo.");
  const windows = process.platform === "win32";
  const directory = windows ? join(sys.out_dir, "build", "platform", "win32", "x64", "Release") :
    join(sys.out_dir, "build");
  const archives = windows ? ["libmupdf.lib", "libthirdparty.lib"] : ["libmupdf.a", "libmupdf-third.a"];
  const inspect = (tool, args) => {
    const result = spawnSync(tool, args, {encoding: "utf8", maxBuffer: 64 * 1024 * 1024});
    if (result.error) throw result.error;
    if (result.status !== 0) throw new Error(`Échec de l’inspection MuPDF par ${tool}.`);
    return result.stdout;
  };
  const inventories = archives.map(name => {
    const archive = join(directory, name);
    return windows
      ? inspect("dumpbin", ["/nologo", "/archivemembers", archive]) +
        inspect("dumpbin", ["/nologo", "/linkermember:1", archive])
      : inspect("ar", ["t", archive]) +
        inspect("nm", [process.platform === "darwin" ? "-U" : "--defined-only", archive]);
  });
  const inventory = inventories.join("\n");
  const excludedCode = /TessBaseAPI|BrotliDecoder|gumbo_parse|hb_shape|extract_(alloc_create|begin|document_new)|js_newstate|barcode_create|pixCreateNoInit/i;
  const excludedResources = /resources_(fonts|hyphen|icc)_|\.(cff|otf|ttf|ttc|zip)\.(o|obj)\b/i;
  if (!/\b_?pdf_write_document\b/.test(inventories[0]) ||
      excludedCode.test(inventory) || excludedResources.test(inventory)) {
    throw new Error("Les archives ne correspondent pas au profil MuPDF minimal.");
  }
  console.log("Profil MuPDF local vérifié", directory);
}
