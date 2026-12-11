import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const _COVERAGE_THRESHOLD_PERCENT = 60;

export default defineConfig({
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  test: {
    globals: true,
    environment: "happy-dom",
    clearMocks: true,
    restoreMocks: true,
    unstubEnvs: true,
    unstubGlobals: true,
    // Synced Windows checkouts suffer from concurrent worker startup contention.
    ...(process.platform === "win32" ? { pool: "threads", maxWorkers: 1 } : {}),
    setupFiles: ["./tests/setup.ts"],
    include: ["tests/unit/**/*.{test,spec}.{ts,tsx}"],
    coverage: {
      provider: "v8",
      reporter: ["text", "html", "json", "lcov"],
      include: ["src/**/*.{ts,tsx}"],
      exclude: [
        "src/**/*.d.ts",
        "src/presentation/components/ui/**",
        "src/app.ts",
        "src/bootstrap.tsx",
      ],
      thresholds: {
        statements: _COVERAGE_THRESHOLD_PERCENT,
        branches: _COVERAGE_THRESHOLD_PERCENT,
        functions: _COVERAGE_THRESHOLD_PERCENT,
        lines: _COVERAGE_THRESHOLD_PERCENT,
      },
    },
  },
});
