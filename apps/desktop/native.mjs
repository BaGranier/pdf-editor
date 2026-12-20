import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const qa = process.argv.includes("--qa");
const config = readFileSync(new URL("./src-tauri/tauri.native.conf.json", import.meta.url), "utf8");
const env = { ...process.env, TAURI_CONFIG: config, VITE_NATIVE_MVP: "1", VITE_LINUX_DESKTOP: "1" };
function run(command, args, folder) {
  const result = spawnSync(command, args, {
    cwd: fileURLToPath(new URL(folder, import.meta.url)), env, stdio: "inherit",
  });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}
run(process.execPath, [process.env.npm_execpath, "run", "build", "--", "--outDir", "build/native"], "../web/");
run("cargo", [process.argv.includes("--run") ? "run" : "build", "--locked", "--features",
  qa ? "native-qa" : "native-mvp", "--bin", "pdf-studio-local"], "./src-tauri/");
