import { spawn } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, realpathSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const desktop = fileURLToPath(new URL(".", import.meta.url));
const root = realpathSync(join(desktop, "../.."));
const output = join(root, "data/output/MIG-MVP-004");
mkdirSync(output, { recursive: true });
if (realpathSync(output) !== output) throw new Error("Dossier de preuves redirigé.");
const log = join(mkdtempSync(join(output, "smoke-")), "result.log");

function report(message) {
  console.log(message);
  appendFileSync(log, message + "\n");
}

async function build(qa) {
  const title = qa ? "WebView de test" : "Application native";
  report(title);
  const child = spawn(process.execPath, ["native.mjs", ...(qa ? ["--qa", "--run"] : [])],
    { cwd: desktop, stdio: ["ignore", "pipe", "pipe"] });
  for (const stream of [child.stdout, child.stderr]) {
    stream.setEncoding("utf8");
    stream.on("data", text => {
      process.stdout.write(text);
      appendFileSync(log, text);
    });
  }
  const code = await new Promise((resolve, reject) => {
    child.once("error", reject);
    child.once("close", resolve);
  });
  // native.mjs checks the executable, MuPDF archives and exact QA completion marker.
  if (code !== 0) throw new Error(`${title} interrompue (code ${code}). Voir le premier diagnostic du journal.`);
  report(`PASS — ${title}`);
}

report(`Smoke natif — ${process.platform} ${process.arch} — Node ${process.version} — ${new Date().toISOString()}`);
try {
  if (!existsSync(join(desktop, "../web/node_modules/vite/package.json"))) {
    throw new Error("Dépendances web absentes. Exécuter npm ci dans apps/web puis relancer.");
  }
  if (process.platform === "linux" && !process.env.DISPLAY && !process.env.WAYLAND_DISPLAY) {
    throw new Error("Affichage graphique absent. Vérifier la session graphique ou WSLg.");
  }
  await build(false);
  await build(true);
  report("PASS — build normal et parcours natif step=15");
} catch (error) {
  report(`FAIL — ${error.message}`);
  process.exitCode = 1;
} finally {
  console.log("Preuve", log);
}
