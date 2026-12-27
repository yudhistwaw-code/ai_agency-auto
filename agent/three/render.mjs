// Headless Three.js renderer — digerakkan agent.py per scene:
//   node render.mjs --idx 0 --seed 100 --dur 4.2 --out out/frames0 --caption "narasi..." --sceneLabel "SCENE 1/4" --title "..."
// Menghasilkan PNG f0000.png..fN.png (12 fps, 1080x1920) yang kemudian digabung ffmpeg oleh agent.py.
import puppeteer from "puppeteer";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const args = {};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  if (argv[i].startsWith("--")) args[argv[i].slice(2)] = argv[i + 1];
}
const idx = parseInt(args.idx ?? "0", 10);
const seed = parseInt(args.seed ?? "100", 10);
const dur = parseFloat(args.dur ?? "3");
const outDir = args.out || path.join(here, "..", "out", `frames${idx}`);
const fps = 12;
const frames = Math.max(12, Math.round(dur * fps));

fs.mkdirSync(outDir, { recursive: true });

const browser = await puppeteer.launch({
  headless: true,
  // Di GitHub Actions (ubuntu-latest) pakai Chrome penuh. Di environment tanpa
  // library GUI lengkap, kadang hanya chrome-headless-shell yang bisa jalan.
  executablePath: process.env.PUPPETEER_EXECUTABLE_PATH || undefined,
  args: [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--use-gl=swiftshader",
    "--enable-unsafe-swiftshader",
    "--disable-gpu-sandbox",
  ],
});
try {
  const page = await browser.newPage();
  page.on("console", (m) => { if (m.type() === "error") console.error("[page]", m.text()); });
  page.on("pageerror", (e) => console.error("[pageerror]", String(e)));
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  const pageUrl = "file://" + path.join(here, "page.html");
  await page.goto(pageUrl, { waitUntil: "networkidle0", timeout: 60000 });

  const ok = await page.evaluate((i, s) => window.__setupScene(i, s), idx, seed);
  if (!ok) {
    const err = await page.evaluate(() => window.__sceneState.error);
    throw new Error("setup scene gagal: " + err);
  }
  await page.evaluate((a) => window.__setText(a.title, a.sceneLabel, a.caption), {
    title: args.title || "", sceneLabel: args.sceneLabel || "", caption: args.caption || "",
  });

  // Satu frame percobaan dulu untuk memastikan WebGL benar-benar jalan.
  await page.evaluate(() => window.__renderAt(0));

  for (let f = 0; f < frames; f++) {
    const t = f / fps;
    await page.evaluate((tt) => window.__renderAt(tt), t);
    const buf = await page.screenshot({ type: "png" });
    fs.writeFileSync(path.join(outDir, `f${String(f).padStart(4, "0")}.png`), buf);
  }
  console.log(JSON.stringify({ ok: true, frames, outDir }));
} finally {
  await browser.close();
}
