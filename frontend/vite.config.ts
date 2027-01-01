import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {output: {manualChunks: {map: ["leaflet"], react: ["react", "react-dom"]}}},
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/study": "http://127.0.0.1:8000",
      "/compare": "http://127.0.0.1:8000",
      "/trips": "http://127.0.0.1:8000",
      "/conditions": "http://127.0.0.1:8000",
      "/healthz": "http://127.0.0.1:8000",
      "/route": "http://127.0.0.1:8000",
    },
  },
});
