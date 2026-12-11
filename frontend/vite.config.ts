/// <reference types="vitest/config" />
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Tests format dates; pin the zone so they don't depend on the machine running them.
process.env.TZ = "Asia/Kolkata";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // In dev the API is same-origin through this proxy, so no CORS setup is needed locally.
    proxy: { "/api": "http://localhost:8000" },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    css: false,
    coverage: {
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/test/**", "src/main.tsx", "src/**/*.d.ts"],
    },
  },
});
