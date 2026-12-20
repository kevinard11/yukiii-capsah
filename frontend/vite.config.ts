import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
const target = process.env.API_TARGET || "http://localhost:8011";
export default defineConfig({
  base: "./",
  plugins: [vue()],
  server: {
    host: "0.0.0.0",
    port: 5186,
    strictPort: true,
    proxy: { "/api": { target }, "/ws": { target, ws: true } },
  },
});
