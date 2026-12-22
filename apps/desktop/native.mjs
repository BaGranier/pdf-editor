import { lstatSync, readdirSync, copyFileSync, mkdirSync, mkdtempSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { checkArchives, checkLock } from "./mupdf-profile.mjs";

checkLock();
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

const base = fileURLToPath(new URL("./build/", import.meta.url));
const executable = process.platform === "win32" ? "pdf-studio-local.exe" : "pdf-studio-local";
if (process.argv.includes("--start")) {
  const builds = (lstatSync(base, { throwIfNoEntry: false })?.isDirectory() ? readdirSync(base, { withFileTypes: true }) : [])
    .filter(entry => entry.isDirectory() && /^native-mvp-[a-zA-Z0-9]{6}$/.test(entry.name))
    .map(entry => join(base, entry.name, executable))
    .map(path => ({ path, stat: lstatSync(path, { throwIfNoEntry: false }) }))
    .filter(item => item.stat?.isFile())
    .sort((a, b) => b.stat.mtimeMs - a.stat.mtimeMs);
  if (!builds.length) throw new Error("Exécutez npm run native:build avant le premier démarrage.");
  console.log("Démarrage", builds[0].path);
  run(builds[0].path, [], "./", { env: process.env });
  process.exit(0);
}

run(process.execPath, [process.env.npm_execpath, "run", "build", "--", "--outDir", "build/native"], "../web/");
const log = run("cargo", ["build", "--locked", "--features", qa ? "native-qa" : "native-mvp",
  "--bin", "pdf-studio-local", "--message-format=json-render-diagnostics"], "./src-tauri/",
  { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"], maxBuffer: 32 * 1024 * 1024 });
const messages = log.trim().split("\n").map(line => JSON.parse(line));
for (const item of messages) {
  if (item.message?.rendered) process.stderr.write(item.message.rendered);
}
const artifact = messages.find(item => item.executable && item.target.name === "pdf-studio-local");
if (!artifact) throw new Error("Binaire natif absent.");
checkArchives(messages);


mkdirSync(base, { recursive: true });
const folder = mkdtempSync(join(base, qa ? "native-qa-" : "native-mvp-"));
const binary = join(folder, executable);
copyFileSync(artifact.executable, binary);
for (const name of ["LICENSE", "docs/architecture/NOTICE.md", "docs/architecture/THIRD_PARTY_NOTICES.md",
  "experiments/migration-native/MIG-MVP-002/PROFIL_MUPDF.md",
  "experiments/migration-native/MIG-MVP-002/rust-gnu.tsv"]) {
  copyFileSync(new URL("../../" + name, import.meta.url), join(folder, name.split("/").pop()));
}
console.log("Prototype local", folder);
if (process.argv.includes("--run")) {
  const runtime = { ...process.env };
  if (qa && process.platform === "linux") runtime.PATH = folder;
  if (qa) {
    const result = spawnSync(binary, [], {env: runtime, timeout: 60000, encoding: "utf8"});
    if (result.error) throw result.error;
    process.stderr.write(result.stderr);
    if (result.status !== 0 || !/^native-qa PASS step=15 output=.+$/m.test(result.stderr)) {
      throw new Error("Parcours WebView incomplet.");
    }
  } else {
    run(binary, [], "./", {env: runtime});
  }
}
