import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: ".",
  outputDir: "../../test-results/native",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:5173",
    viewport: { width: 1280, height: 820 },
    deviceScaleFactor: 2,
    screenshot: "only-on-failure",
  },
  webServer: process.env.QA_SKIP_WEBSERVERS === "1" ? undefined : {
    cwd: process.cwd(),
    command: "npm run dev",
    url: "http://127.0.0.1:5173",
    env: { VITE_NATIVE_MVP: "1", VITE_LINUX_DESKTOP: "1" },
    reuseExistingServer: false,
  },
});
