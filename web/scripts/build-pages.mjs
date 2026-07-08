import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const webRoot = resolve(__dirname, "..");
const projectRoot = resolve(webRoot, "..");
const distRoot = resolve(webRoot, "dist");
const releaseName = process.env.TITLE_VIZ_RELEASE_NAME ?? "latin-catalog-public-05";
const artifactBrowserRoot = resolve(projectRoot, `artifacts/release/${releaseName}/browser`);
const distDataRoot = resolve(distRoot, "data");

if (!existsSync(distRoot)) {
  throw new Error("web/dist does not exist. Run the Vite build before staging Pages output.");
}

if (!existsSync(artifactBrowserRoot)) {
  throw new Error(
    `Browser artifacts were not found at artifacts/release/${releaseName}/browser. Run the pipeline release build first.`,
  );
}

rmSync(distDataRoot, { recursive: true, force: true });
mkdirSync(distDataRoot, { recursive: true });
cpSync(artifactBrowserRoot, distDataRoot, { recursive: true });
writeFileSync(resolve(distRoot, ".nojekyll"), "");

console.log(`Staged GitHub Pages data bundle from ${releaseName} in ${distDataRoot}`);
