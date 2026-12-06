// Export the reel's 3D motion for Blender.
// Usage: node tools/export/run.mjs [--from 0] [--to 1780] [--out blender/motion]
// Writes <out>/scene.json (geometry, materials, textures, objects) and <out>/frames.ndjson (per-frame deltas).
import { mkdirSync, readFileSync, writeFileSync, createWriteStream, readdirSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import puppeteer from "puppeteer-core";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "../..");
const arg = (k, d) => {
  const i = process.argv.indexOf(`--${k}`);
  return i > 0 ? process.argv[i + 1] : d;
};
const FROM = Number(arg("from", 0));
const TO = Number(arg("to", 1780));
const OUT = resolve(ROOT, arg("out", "blender/motion"));

function chromePath() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = join(homedir(), ".cache/hyperframes/chrome/chrome-headless-shell");
  const win = readdirSync(base).filter((d) => d.startsWith("win64") || d.startsWith("linux")).sort().pop();
  const exe = process.platform === "win32" ? "chrome-headless-shell.exe" : "chrome-headless-shell";
  const sub = win.startsWith("win64") ? "chrome-headless-shell-win64" : "chrome-headless-shell-linux64";
  return join(base, win, sub, exe);
}

async function main() {
  mkdirSync(OUT, { recursive: true });
  const browser = await puppeteer.launch({
    executablePath: chromePath(),
    headless: true,
    args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--allow-file-access-from-files"],
  });
  const page = await browser.newPage();
  page.on("pageerror", (e) => console.error("page error:", e.message));
  await page.setViewport({ width: 540, height: 960 });
  await page.goto(pathToFileURL(join(ROOT, "index.html")).href, { waitUntil: "load", timeout: 120000 });
  await page.waitForFunction(() => window.World && window.World.pose, { timeout: 120000 });
  await page.addScriptTag({ content: readFileSync(join(HERE, "capture.js"), "utf8") });

  if (FROM === 0) {
    writeFileSync(join(OUT, "scene.json"), await page.evaluate(() => window.__cap.register()));
  } else {
    await page.evaluate(() => window.__cap.register());
  }
  const out = createWriteStream(join(OUT, FROM === 0 ? "frames.ndjson" : `frames_${FROM}.ndjson`));
  const t0 = Date.now();
  for (let i = FROM; i < TO; i++) {
    out.write((await page.evaluate((k) => window.__cap.frame(k), i)) + "\n");
    if (i % 100 === 0) console.log(`frame ${i}/${TO} · ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  await new Promise((r) => out.end(r));
  await browser.close();
  console.log(`done → ${OUT}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
