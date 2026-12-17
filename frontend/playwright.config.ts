import { defineConfig, devices } from "@playwright/test";

// Mocked browser suite: Vite only, every API call is answered by tests/browser/fixtures.ts.
const _DEFAULT_FRONTEND_PORT = 4173;
const _FRONTEND_PORT = Number(process.env["PLAYWRIGHT_FRONTEND_PORT"] ?? _DEFAULT_FRONTEND_PORT);
const _IS_CI = Boolean(process.env["CI"]);
const _BASE_URL = `http://127.0.0.1:${_FRONTEND_PORT}`;
const _TEST_TIMEOUT_MS = 45_000;
const _EXPECT_TIMEOUT_MS = 5_000;
const _ACTION_TIMEOUT_MS = 10_000;
const _FRONTEND_STARTUP_TIMEOUT_MS = 120_000;
const _CI_RETRIES = 2;
const _LOCAL_WORKERS = 2;
const _VIEWPORT = { width: 1280, height: 720 };

export default defineConfig({
  testDir: "./tests/browser",
  timeout: _TEST_TIMEOUT_MS,
  expect: { timeout: _EXPECT_TIMEOUT_MS },
  fullyParallel: true,
  forbidOnly: _IS_CI,
  retries: _IS_CI ? _CI_RETRIES : 0,
  workers: _IS_CI ? 1 : _LOCAL_WORKERS,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: _BASE_URL,
    headless: true,
    viewport: _VIEWPORT,
    actionTimeout: _ACTION_TIMEOUT_MS,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  webServer: {
    command: `bun run vite --mode browser --host 127.0.0.1 --port ${_FRONTEND_PORT} --strictPort`,
    url: _BASE_URL,
    reuseExistingServer: !_IS_CI,
    timeout: _FRONTEND_STARTUP_TIMEOUT_MS,
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
    { name: "mobile-chrome", use: { ...devices["Pixel 5"] } },
  ],
});
