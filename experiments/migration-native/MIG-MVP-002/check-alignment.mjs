// Compile the real generic constructor. cargo check alone does not instantiate
// the const assertion, and a linker error must never count as a rejection.
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { checkArchives, checkLock } from "../../../apps/desktop/mupdf-profile.mjs";

const cwd = fileURLToPath(new URL("../../../apps/desktop/src-tauri/", import.meta.url));
const host = execFileSync("rustc", ["-vV"], { cwd, encoding: "utf8" }).match(/^host: (\S+)/m)?.[1];
const limit = { "x86_64-pc-windows-msvc": 8, "x86_64-unknown-linux-gnu": 16 }[host];
assert.ok(limit, `No alignment oracle for ${host}`);
checkLock();
const build = spawnSync("cargo", ["build", "--locked", "-p", "pdf-core", "--message-format=json-render-diagnostics"],
  { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"], maxBuffer: 8 * 1024 * 1024 });
if (build.error) throw build.error;
assert.equal(build.status, 0, "Cargo failed to build pdf-core");
const messages = build.stdout.trim().split("\n").map(line => JSON.parse(line));
checkArchives(messages);
const wrapper = messages.find(item => item.reason === "compiler-artifact" && item.target.name === "mupdf");
const rlib = wrapper.filenames.find(path => path.endsWith(".rlib"));
assert.ok(rlib, "Missing compiled MuPDF wrapper");

// Cargo may put each dependency in its own artifact directory. Resolve
// only the dependencies reported by this locked build, never a cache glob.
const directories = new Set(messages.filter(item => item.reason === "compiler-artifact")
  .flatMap(item => item.filenames).filter(path => /\.(rlib|so|dll|dylib)$/.test(path)).map(dirname));
const search = [...directories].flatMap(dir => ["-L", "dependency=" + dir]);
const base = fileURLToPath(new URL("../../../data/output/MIG-MVP-002/", import.meta.url));
mkdirSync(base, { recursive: true });
const out = mkdtempSync(join(base, "alignment-"));
try {
  for (const alignment of [8, 16, 32]) {
    const input = `
      use mupdf::{Device, NativeDevice};
      #[repr(align(${alignment}))]
      struct Probe;
      impl NativeDevice for Probe {}
      pub fn probe() { let _ = Device::from_native(Probe); }
    `;
    const result = spawnSync("rustc", ["--edition=2021", "--crate-type=lib", "--emit=obj",
      "--extern", `mupdf=${rlib}`, ...search, "--out-dir", out, "-"],
      { cwd, input, encoding: "utf8" });
    if (result.error) throw result.error;
    if (alignment <= limit) {
      assert.equal(result.status, 0, result.stderr);
    } else {
      assert.equal(result.status, 1, "Expected rustc to reject an over-aligned NativeDevice");
      assert.match(result.stderr, /error\[E0080\]/);
      assert.match(result.stderr, /align_of::<D>\(\) <= align_of::<max_align_t>\(\)/);
    }
    console.log(`PASS NativeDevice align(${alignment}): ${result.status === 0 ? "OK" : "E0080"}`);
  }
} finally {
  rmSync(out, { recursive: true, force: true });
}
