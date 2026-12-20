import { copyFileSync, mkdirSync, mkdtempSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const qa = process.argv.includes("--qa");
const config = readFileSync(new URL("./src-tauri/tauri.native.conf.json", import.meta.url), "utf8");
const env = { ...process.env, TAURI_CONFIG: config, VITE_NATIVE_MVP: "1", VITE_LINUX_DESKTOP: "1" };
function run(command, args, folder, options = {}) {
  const result = spawnSync(command, args, {
    cwd: fileURLToPath(new URL(folder, import.meta.url)), env, stdio: "inherit", ...options,
  });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
  return result.stdout;
}

run(process.execPath, [process.env.npm_execpath, "run", "build", "--", "--outDir", "build/native"], "../web/");
const log = run("cargo", ["build", "--locked", "--features", qa ? "native-qa" : "native-mvp",
  "--bin", "pdf-studio-local", "--message-format=json-render-diagnostics"], "./src-tauri/",
  { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"], maxBuffer: 32 * 1024 * 1024 });
const artifact = log.trim().split("\n").map(line => JSON.parse(line))
  .find(item => item.executable && item.target.name === "pdf-studio-local");
if (!artifact) throw new Error("Binaire natif absent.");

const base = fileURLToPath(new URL("./build/", import.meta.url));
mkdirSync(base, { recursive: true });
const folder = mkdtempSync(join(base, qa ? "native-qa-" : "native-mvp-"));
const binary = join(folder, process.platform === "win32" ? "pdf-studio-local.exe" : "pdf-studio-local");
copyFileSync(artifact.executable, binary);
for (const name of ["LICENSE", "docs/architecture/NOTICE.md", "docs/architecture/THIRD_PARTY_NOTICES.md"]) {
  copyFileSync(new URL("../../" + name, import.meta.url), join(folder, name.split("/").pop()));
}
console.log("Prototype local", folder);
if (process.argv.includes("--run")) {
  const runtime = { ...process.env };
  if (qa && process.platform === "linux") runtime.PATH = folder;
  run(binary, [], "./", {env: runtime, timeout: qa ? 60000 : undefined});
}
