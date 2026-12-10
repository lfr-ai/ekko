import { defineConfig, devices } from "@playwright/test";

const _E2E_DEFAULT_PORT = 4173;
const _E2E_DEFAULT_BASE_URL = `http://127.0.0.1:${_E2E_DEFAULT_PORT}`;
const _E2E_BACKEND_PORT = 8001;
const _E2E_TEST_TIMEOUT_MS = 45_000;
const _E2E_EXPECT_TIMEOUT_MS = 5_000;
const _E2E_ACTION_TIMEOUT_MS = 10_000;
const _E2E_NAVIGATION_TIMEOUT_MS = 45_000;
const _E2E_FRONTEND_STARTUP_TIMEOUT_MS = 120_000;
const _E2E_CI_RETRIES = 2;
const _E2E_LOCAL_WORKERS = 2;
const _E2E_VIEWPORT = { width: 1280, height: 720 };
// Cold provider-SDK imports can exceed three minutes in synced Windows checkouts.
const _E2E_BACKEND_STARTUP_TIMEOUT_MS = 300_000;

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: _E2E_TEST_TIMEOUT_MS,
  expect: { timeout: _E2E_EXPECT_TIMEOUT_MS },
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? _E2E_CI_RETRIES : 0,
  workers: process.env.CI ? 1 : _E2E_LOCAL_WORKERS,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: process.env.FRONTEND_BASE_URL || _E2E_DEFAULT_BASE_URL,
    headless: true,
    viewport: _E2E_VIEWPORT,
    actionTimeout: _E2E_ACTION_TIMEOUT_MS,
    navigationTimeout: _E2E_NAVIGATION_TIMEOUT_MS,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  webServer: [
    {
      command: `uv run --project ../backend uvicorn ekko.composition.app_factory:create_app --factory --app-dir ../backend/src --host 127.0.0.1 --port ${_E2E_BACKEND_PORT}`,
      env: {
        EKKO_ENVIRONMENT: "test",
        EKKO_AUDIO__DISABLED: "true",
        EKKO_SERVER__PORT: String(_E2E_BACKEND_PORT),
        EKKO_LOG_TO_FILE: "false",
      },
      url: `http://127.0.0.1:${_E2E_BACKEND_PORT}/health`,
      reuseExistingServer: false,
      timeout: _E2E_BACKEND_STARTUP_TIMEOUT_MS,
    },
    {
      command: `bun run dev --host 127.0.0.1 --port ${_E2E_DEFAULT_PORT} --strictPort`,
      env: { EKKO_SERVER__PORT: String(_E2E_BACKEND_PORT) },
      url: _E2E_DEFAULT_BASE_URL,
      reuseExistingServer: false,
      timeout: _E2E_FRONTEND_STARTUP_TIMEOUT_MS,
    },
  ],
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
    { name: "mobile-chrome", use: { ...devices["Pixel 5"] } },
  ],
});
