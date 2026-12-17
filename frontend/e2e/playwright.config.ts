import { resolve } from "node:path";
import { defineConfig, devices } from "@playwright/test";

// Full-stack suite: real FastAPI backend behind the Vite proxy; no API mocks.
const _CONFIG_DIR = import.meta.dirname;
const _BACKEND_DIR = resolve(_CONFIG_DIR, "../../backend");
const _DEFAULT_BACKEND_PORT = 8001;
const _DEFAULT_FRONTEND_PORT = 4175;
const _DEFAULT_RECORDING_BACKEND_PORT = 8002;
const _DEFAULT_RECORDING_FRONTEND_PORT = 4176;
const _BACKEND_PORT = Number(process.env["PLAYWRIGHT_BACKEND_PORT"] ?? _DEFAULT_BACKEND_PORT);
const _FRONTEND_PORT = Number(process.env["PLAYWRIGHT_FULLSTACK_PORT"] ?? _DEFAULT_FRONTEND_PORT);
const _RECORDING_BACKEND_PORT = Number(
  process.env["PLAYWRIGHT_RECORDING_BACKEND_PORT"] ?? _DEFAULT_RECORDING_BACKEND_PORT,
);
const _RECORDING_FRONTEND_PORT = Number(
  process.env["PLAYWRIGHT_RECORDING_FRONTEND_PORT"] ?? _DEFAULT_RECORDING_FRONTEND_PORT,
);
const _IS_CI = Boolean(process.env["CI"]);
const _BACKEND_URL = `http://127.0.0.1:${_BACKEND_PORT}`;
const _FRONTEND_URL = `http://127.0.0.1:${_FRONTEND_PORT}`;
const _RECORDING_BACKEND_URL = `http://127.0.0.1:${_RECORDING_BACKEND_PORT}`;
const _RECORDING_FRONTEND_URL = `http://127.0.0.1:${_RECORDING_FRONTEND_PORT}`;
const _TEST_TIMEOUT_MS = 60_000;
const _CI_RETRIES = 2;
const _FRONTEND_STARTUP_TIMEOUT_MS = 120_000;
// Cold provider-SDK imports can exceed three minutes in synced Windows checkouts.
const _BACKEND_STARTUP_TIMEOUT_MS = 300_000;

export default defineConfig({
  testDir: _CONFIG_DIR,
  // Specs read the backend origin from here instead of duplicating its port.
  metadata: { backendUrl: _BACKEND_URL },
  timeout: _TEST_TIMEOUT_MS,
  fullyParallel: false,
  forbidOnly: _IS_CI,
  retries: _IS_CI ? _CI_RETRIES : 0,
  workers: 1,
  reporter: [["list"], ["html", { open: "never", outputFolder: "../playwright-report/fullstack" }]],
  outputDir: "../test-results/fullstack",
  use: {
    baseURL: _FRONTEND_URL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium",
      testMatch: "fullstack.spec.ts",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "recording",
      testMatch: "recording.spec.ts",
      use: { ...devices["Desktop Chrome"], baseURL: _RECORDING_FRONTEND_URL },
    },
  ],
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
      url: `${_BACKEND_URL}/health`,
      reuseExistingServer: false,
      timeout: _BACKEND_STARTUP_TIMEOUT_MS,
    },
    {
      // Vite scopes process locks by mode, not by the ports of these two proxies.
      command: `bun run vite --mode e2e --host 127.0.0.1 --port ${_FRONTEND_PORT} --strictPort`,
      cwd: resolve(_CONFIG_DIR, ".."),
      env: { EKKO_SERVER__PORT: String(_BACKEND_PORT) },
      url: _FRONTEND_URL,
      reuseExistingServer: false,
      timeout: _FRONTEND_STARTUP_TIMEOUT_MS,
    },
    {
      // Real routes, lifecycle, SSE, PII policy, and prompt service; only
      // hardware and paid provider boundaries are replaced by test fakes.
      command: `uv run --directory "${_BACKEND_DIR}" --no-sync uvicorn recording_app:create_app --factory --app-dir "${resolve(_BACKEND_DIR, "tests", "fixtures")}" --host 127.0.0.1 --port ${_RECORDING_BACKEND_PORT}`,
      env: {
        PYTHONPATH: resolve(_BACKEND_DIR, "src"),
        EKKO_ENVIRONMENT: "test",
        EKKO_AUDIO__DISABLED: "true",
        EKKO_SERVER__PORT: String(_RECORDING_BACKEND_PORT),
        EKKO_SERVER__OPEN_BROWSER: "false",
        EKKO_LOG_TO_FILE: "false",
        EKKO_PROMPTS__SOURCE: "filesystem",
      },
      url: `${_RECORDING_BACKEND_URL}/health`,
      reuseExistingServer: false,
      timeout: _BACKEND_STARTUP_TIMEOUT_MS,
    },
    {
      command: `bun run vite --mode recording --host 127.0.0.1 --port ${_RECORDING_FRONTEND_PORT} --strictPort`,
      cwd: resolve(_CONFIG_DIR, ".."),
      env: { EKKO_SERVER__PORT: String(_RECORDING_BACKEND_PORT) },
      url: _RECORDING_FRONTEND_URL,
      reuseExistingServer: false,
      timeout: _FRONTEND_STARTUP_TIMEOUT_MS,
    },
  ],
});
