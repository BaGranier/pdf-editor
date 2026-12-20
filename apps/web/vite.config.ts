import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";

import { pdfLinkWorker } from "./pdfLinkWorker";

const fontNoticePath = new URL("../../docs/architecture/NOTICE.md", import.meta.url);
const fontNoticeAsset = "fonts/NOTICE.md";

function pdfJsAssets(): Plugin {
  const assets = new Map<string, URL>();
  for (const folder of ["cmaps", "standard_fonts"]) {
    const directory = new URL(`./node_modules/pdfjs-dist/${folder}/`, import.meta.url);
    for (const entry of readdirSync(directory, { withFileTypes: true })) {
      if (entry.isFile()) assets.set(`pdfjs-assets/${folder}/${entry.name}`, new URL(entry.name, directory));
    }
  }

  return {
    name: "pdfjs-linux-assets",
    configureServer(server) {
      server.middlewares.use((request, response, next) => {
        const path = request.url?.split("?", 1)[0]?.slice(1) ?? "";
        const asset = assets.get(path);
        if (!asset || (request.method !== "GET" && request.method !== "HEAD")) return next();
        response.setHeader("Content-Type", "application/octet-stream");
        response.end(request.method === "HEAD" ? undefined : readFileSync(asset));
      });
    },
    generateBundle() {
      for (const [fileName, asset] of assets) {
        this.emitFile({ type: "asset", fileName, source: readFileSync(asset) });
      }
    },
  };
}

const { version } = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf-8")) as { version: string };

export default defineConfig({
  define: { "import.meta.env.VITE_APP_VERSION": JSON.stringify(version) },
  plugins: [react(), process.env.VITE_NATIVE_MVP === "1" && {
    name: "native-entry",
    transformIndexHtml: { order: "pre", handler: (html: string) => html.replace("/src/main.tsx", "/src/native/main.tsx") },
  }, pdfLinkWorker(), process.env.VITE_LINUX_DESKTOP === "1" && pdfJsAssets(), {
    name: "font-attribution-notice",
    configureServer(server) {
      server.middlewares.use((request, response, next) => {
        if (request.url?.split("?", 1)[0] !== `/${fontNoticeAsset}` ||
            (request.method !== "GET" && request.method !== "HEAD")) return next();
        response.setHeader("Content-Type", "text/markdown; charset=utf-8");
        response.end(request.method === "HEAD" ? undefined : readFileSync(fontNoticePath));
      });
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: fontNoticeAsset, source: readFileSync(fontNoticePath) });
    },
  }, {
    name: "redistributed-module-evidence",
    generateBundle(_options, bundle) {
      const modules = Object.values(bundle).flatMap(output => output.type === "chunk"
        ? Object.entries(output.modules).filter(([, info]) => info.renderedLength > 0).map(([id]) => id)
        : []);
      mkdirSync("build", { recursive: true });
      writeFileSync("build/frontend-modules.json", JSON.stringify({ modules, assets: Object.keys(bundle) }, null, 2));
    },
  }],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    exclude: ["e2e/**", "node_modules/**", "dist/**"],
  },
});
