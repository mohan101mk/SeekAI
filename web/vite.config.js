import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The FastAPI backend (uvicorn api:app --port 8000) is proxied under /api,
// so the browser talks to one origin and no CORS setup is needed in dev.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
