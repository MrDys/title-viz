import { createReadStream, existsSync, statSync } from "node:fs";
import { extname, join, resolve } from "node:path";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const releaseName = process.env.TITLE_VIZ_RELEASE_NAME ?? "latin-catalog-public-05";
const artifactRoot = resolve(__dirname, `../artifacts/release/${releaseName}/browser`);

const contentTypes: Record<string, string> = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
};

export default defineConfig({
  base: "./",
  server: {
    fs: {
      allow: [resolve(__dirname, "..")],
    },
  },
  plugins: [
    react(),
    {
      name: "serve-title-atlas-artifacts",
      configureServer(server) {
        server.middlewares.use("/data", (req, res, next) => {
          const requestPath = (req.url ?? "/").split("?")[0];
          const relativePath = requestPath.replace(/^\/+/, "");
          const filePath = join(artifactRoot, relativePath);

          if (!existsSync(filePath) || statSync(filePath).isDirectory()) {
            next();
            return;
          }

          res.setHeader("Content-Type", contentTypes[extname(filePath)] ?? "application/octet-stream");
          createReadStream(filePath).pipe(res);
        });
      },
    },
  ],
});
