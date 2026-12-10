import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, devices } from "@playwright/test";

// Full-stack suite: real FastAPI backend behind the Vite proxy; no API mocks.
const _CONFIG_DIR = dirname(fileURLToPath(import.meta.url));
const _BACKEND_DIR = resolve(_CONFIG_DIR, "../../backend");
const _BACKEND_PORT = Number(process.env.PLAYWRIGHT_BACKEND_PORT ?? "8001");
const _FRONTEND_PORT = Number(process.env.PLAYWRIGHT_FULLSTACK_PORT ?? "4175");
const _FRONTEND_URL = `http://127.0.0.1:${_FRONTEND_PORT}`;
const _TEST_TIMEOUT_MS = 60_000;
const _CI_RETRIES = 2;
const _FRONTEND_STARTUP_TIMEOUT_MS = 120_000;
// Cold provider-SDK imports can exceed three minutes in synced Windows checkouts.
const _BACKEND_STARTUP_TIMEOUT_MS = 300_000;

export default defineConfig({
  testDir: _CONFIG_DIR,
  timeout: _TEST_TIMEOUT_MS,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? _CI_RETRIES : 0,
  workers: 1,
  reporter: [["list"], ["html", { open: "never", outputFolder: "../playwright-report/fullstack" }]],
  outputDir: "../test-results/fullstack",
  use: {
    baseURL: _FRONTEND_URL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: `uv run --directory "${_BACKEND_DIR}" --no-sync uvicorn ekko.composition.app_factory:create_app --factory --app-dir src --host 127.0.0.1 --port ${_BACKEND_PORT}`,
      env: {
        EKKO_ENVIRONMENT: "test",
        EKKO_AUDIO__DISABLED: "true",
        EKKO_SERVER__PORT: String(_BACKEND_PORT),
        EKKO_SERVER__OPEN_BROWSER: "false",
        EKKO_LOG_TO_FILE: "false",
        EKKO_PROMPTS__SOURCE: "filesystem",
      },
      url: `http://127.0.0.1:${_BACKEND_PORT}/health`,
      reuseExistingServer: false,
      timeout: _BACKEND_STARTUP_TIMEOUT_MS,
    },
    {
      command: `bun run vite --host 127.0.0.1 --port ${_FRONTEND_PORT} --strictPort`,
      cwd: resolve(_CONFIG_DIR, ".."),
      env: { EKKO_SERVER__PORT: String(_BACKEND_PORT) },
      url: _FRONTEND_URL,
      reuseExistingServer: false,
      timeout: _FRONTEND_STARTUP_TIMEOUT_MS,
    },
  ],
});
