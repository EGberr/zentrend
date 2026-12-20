import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: { port: 5177, strictPort: true, proxy: { "/api": process.env.ZENTREND_API ?? "http://127.0.0.1:8477" } },
  build: { target: "es2022", chunkSizeWarningLimit: 700 },
});
