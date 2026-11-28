import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The dev server proxies /api to the local FastAPI backend, so the browser
// talks to a single origin and no credentials ever leave localhost.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": { target: "http://localhost:8000", changeOrigin: false },
    },
  },
});
