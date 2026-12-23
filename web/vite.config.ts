import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The API runs locally via `uv run sunward serve`. Mode `static` needs none: it
// serves and bundles the files of `uv run sunward export`.
export default defineConfig(({ mode }) => ({
  base: mode === "static" ? "./" : "/", // GitHub Pages serves below /sunward/
  publicDir: mode === "static" ? "../out" : false,
  plugins: [react()],
  server: { proxy: { "/v1": "http://127.0.0.1:8000" } },
  worker: { format: "es" },
}));
