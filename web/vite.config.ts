import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const SITE = "https://friedemannude.github.io/sunward/";

// The API runs locally via `uv run sunward serve`. Mode `static` needs none: it
// serves and bundles the files of `uv run sunward export`.
export default defineConfig(({ mode }) => ({
  base: mode === "static" ? "./" : "/", // GitHub Pages serves below /sunward/
  publicDir: mode === "static" ? "../out" : false,
  plugins: [react()],
  experimental: {
    // Link previews load their image only from an absolute URL.
    renderBuiltUrl: (file) => (file.startsWith("assets/preview-") ? SITE + file : undefined),
  },
  server: { proxy: { "/v1": "http://127.0.0.1:8000" } },
  worker: { format: "es" },
}));
