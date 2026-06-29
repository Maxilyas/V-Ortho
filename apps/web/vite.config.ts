import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

// Le front (dev :5173) proxifie l'API et le WebSocket vers le moteur local (:8008).
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      injectRegister: "auto",
      manifest: {
        name: "V-Ortho",
        short_name: "V-Ortho",
        description: "Prise de notes et suivi patients pour orthophonistes — 100% local.",
        theme_color: "#0f1115",
        background_color: "#0f1115",
        display: "standalone",
      },
    }),
  ],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://127.0.0.1:8008", changeOrigin: true },
      "/ws": { target: "ws://127.0.0.1:8008", ws: true },
    },
  },
});
