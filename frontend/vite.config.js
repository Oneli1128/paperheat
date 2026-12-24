import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// The proxy keeps the browser on one origin, so the API needs no CORS setup.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": process.env.API_URL || "http://127.0.0.1:8000" } },
});
