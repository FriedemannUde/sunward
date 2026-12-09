import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The API runs locally via `uv run sunward serve`.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/v1": "http://127.0.0.1:8000" } },
  worker: { format: "es" },
});
