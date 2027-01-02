import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  workers: 1,
  projects: [
    { name: "chromium", use: { browserName: "chromium" } },
    ...(["firefox", "webkit"] as const).map((browserName) => ({
      name: browserName,
      testMatch: "**/navigation.spec.ts",
      use: { browserName },
    })),
  ],
  outputDir: "../.local/browser-results",
  use: {
    baseURL: "http://127.0.0.1:18765",
    viewport: { width: 1280, height: 800 },
    serviceWorkers: "block",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: [
    ...[18765, 18767, 18766].map((port) => ({
      command: `python3 -B -m web.e2e.host ${port} ${port === 18765 ? "workspace" : "demo"}`,
      cwd: "..",
      url: `http://127.0.0.1:${port}`,
      reuseExistingServer: false,
      gracefulShutdown: { signal: "SIGINT" as const, timeout: 3000 },
    })),
    {
      command: "npm run dev",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
    },
  ],
});
