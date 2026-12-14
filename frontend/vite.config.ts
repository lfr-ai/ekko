import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react-swc";
import { visualizer } from "rollup-plugin-visualizer";
import { defineConfig, type ProxyOptions } from "vite";

const _BUNDLE_ANALYZE_ENABLED = process.env["ANALYZE_BUNDLE"] === "true";
const _ANALYZER_OUTPUT_PATH = "dist/stats.html";
const _DEV_SERVER_PORT = 3000;
const _DEFAULT_BACKEND_PORT = "8000";
// Server-side only: Playwright points the proxy at its isolated API instance.
const _BACKEND_HTTP_ORIGIN = new URL(
  `http://127.0.0.1:${process.env["EKKO_SERVER__PORT"] ?? _DEFAULT_BACKEND_PORT}`,
).origin;
const _API_PROXY_OPTIONS: ProxyOptions = { target: _BACKEND_HTTP_ORIGIN, changeOrigin: true };
const _API_PROXY = {
  "/prompts": _API_PROXY_OPTIONS,
  "/summarize": _API_PROXY_OPTIONS,
  "/stream": _API_PROXY_OPTIONS,
  "/transcripts": _API_PROXY_OPTIONS,
};

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { "@": `${import.meta.dirname}/src` },
  },
  server: { port: _DEV_SERVER_PORT, strictPort: true, proxy: _API_PROXY },
  preview: { proxy: _API_PROXY },
  build: {
    sourcemap: "hidden",
    rollupOptions: {
      plugins: _BUNDLE_ANALYZE_ENABLED
        ? [visualizer({ filename: _ANALYZER_OUTPUT_PATH, open: true })]
        : [],
    },
  },
});
