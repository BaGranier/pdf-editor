import { createHash } from "node:crypto";
import { lstatSync, readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join, relative, sep } from "node:path";
import { spawnSync } from "node:child_process";

const wrapper = fileURLToPath(new URL("./src-tauri/vendor/mupdf-0.8.0/", import.meta.url));
const wrapperHash = "70b34e6266f333ded1cb56aaedfb94059dfe49de5ebe8ebcbd31893a43175cf3";
const sysChecksum = "1c20755e9694e43da4ce8ee2e0211d63883cccd68d314ea4d518c031efee7d8e";

// Cargo omits checksums for path patches. Pin the complete source tree,
// including the manifest and licence, independently of the checkout OS.
function checkWrapper() {
  const hash = createHash("sha256");
  const names = readdirSync(wrapper, { recursive: true }).map(name => name.split(sep).join("/")).sort();
  for (const name of names) {
    const path = join(wrapper, name);
    const stat = lstatSync(path);
    if (stat.isDirectory()) continue;
    if (!stat.isFile()) throw new Error("Entrée inattendue dans le patch MuPDF.");
    hash.update(name + "\0").update(readFileSync(path)).update("\0");
  }
  if (hash.digest("hex") !== wrapperHash) throw new Error("Empreinte du patch MuPDF incorrecte.");
}

export function checkLock() {
  const lock = readFileSync(new URL("./src-tauri/Cargo.lock", import.meta.url), "utf8").replaceAll("\r\n", "\n");
  const packages = lock.split("[[package]]\n");
  for (const name of ["mupdf", "mupdf-sys"]) {
    const matches = packages.filter(pkg => pkg.startsWith(`name = "${name}"\n`));
    const origin = name === "mupdf" ? "dependencies = [" :
      `source = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "${sysChecksum}"`;
    if (matches.length !== 1 || !matches[0].startsWith(`name = "${name}"\nversion = "0.8.0"\n${origin}`)) {
      throw new Error(`Provenance MuPDF inattendue pour ${name}.`);
    }
  }
  checkWrapper();
}

// Check the archives that this exact Cargo invocation used before staging
// or running a prototype. Stub functions may remain when features are off.
export function checkArchives(messages) {
  const artifact = messages.find(item => item.reason === "compiler-artifact" && item.target.name === "mupdf");
  if (!artifact || relative(wrapper, artifact.manifest_path) !== "Cargo.toml") {
    throw new Error("Le build Cargo n’a pas utilisé le patch MuPDF vérifié.");
  }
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
