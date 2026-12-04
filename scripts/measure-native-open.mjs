import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { performance } from "node:perf_hooks";

const [format, ...paths] = process.argv.slice(2);
if (!["json", "binary"].includes(format) || !paths.length || !globalThis.gc) {
  throw new Error("Usage: node --expose-gc --experimental-strip-types scripts/measure-native-open.mjs <json|binary> <PDF...>");
}

const root = fileURLToPath(new URL("../", import.meta.url));
const adapter = "apps/web/src/desktop/files.ts";
let scratch;
let moduleUrl = new URL(adapter, pathToFileURL(root));
if (format === "json") {
  const build = join(root, "apps/web/build");
  mkdirSync(build, { recursive: true });
  scratch = mkdtempSync(join(build, "native-open-baseline-"));
  const file = join(scratch, "files.ts");
  writeFileSync(file, execFileSync("git", ["show", `0c9deb6:${adapter}`], { cwd: root }));
  moduleUrl = pathToFileURL(file);
}

function simulatedResponse(input, fileName) {
  const identity = { documentId: "desktop-1", fileName };
  if (format === "json") {
    const json = JSON.stringify({ ...identity, bytes: Array.from(input) });
    return { wireBytes: Buffer.byteLength(json), deliver: () => JSON.parse(json) };
  }
  const metadata = Buffer.from(JSON.stringify({
    files: [{ ...identity, mimeType: "application/pdf", byteLength: input.length }],
    errors: [],
  }));
  const trailer = Buffer.alloc(4);
  trailer.writeUInt32LE(metadata.length);
  const bytes = Buffer.concat([input, metadata, trailer]);
  return {
    wireBytes: bytes.length,
    deliver: () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
  };
}

function median(values) {
  const sorted = values.toSorted((a, b) => a - b);
  return (sorted[4] + sorted[5]) / 2;
}

try {
  const { openDesktopPdf } = await import(moduleUrl);
  for (const path of paths) {
    const input = readFileSync(path);
    const fileName = basename(path);
    const sha256 = createHash("sha256").update(input).digest("hex");
    const { wireBytes, deliver } = simulatedResponse(input, fileName);
    globalThis.window = { __TAURI_INTERNALS__: { invoke: deliver } };
    const durations = [];
    const memory = [];
    for (let iteration = 0; iteration < 12; iteration++) {
      globalThis.gc();
      const before = process.memoryUsage();
      const start = performance.now();
      const { file } = await openDesktopPdf();
      const elapsed = performance.now() - start;
      const after = process.memoryUsage();
      const actual = createHash("sha256").update(Buffer.from(await file.arrayBuffer())).digest("hex");
      if (file.name !== fileName || actual !== sha256) throw new Error(`Divergence: ${fileName}`);
      if (iteration >= 2) {
        durations.push(elapsed);
        memory.push((after.heapUsed - before.heapUsed + after.arrayBuffers - before.arrayBuffers) / 2 ** 20);
      }
    }
    process.stdout.write(JSON.stringify({
      fileName, sourceBytes: input.length, wireBytes, medianMs: median(durations), medianDeltaMiB: median(memory),
    }) + "\n");
  }
} finally {
  if (scratch) rmSync(scratch, { recursive: true, force: true });
}
