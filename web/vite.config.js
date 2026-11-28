import { defineConfig } from "vite";

export default defineConfig({
  server: {
    // allow importing ../config/categories.json, which is shared with the Python side
    fs: { allow: [".."] },
  },
  build: {
    outDir: "dist",
  },
});
