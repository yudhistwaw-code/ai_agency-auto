// Headless Three.js renderer — digerakkan agent.py per scene:
//   node render.mjs --idx 0 --seed 100 --dur 4.2 --out out/frames0 --caption "narasi..." --sceneLabel "SCENE 1/4" --title "..."
// Menghasilkan PNG f0000.png..fN.png (12 fps, 1080x1920) yang kemudian digabung ffmpeg oleh agent.py.
//
// PENTING: halaman disajikan lewat server HTTP lokal (127.0.0.1), BUKAN file://.
// Chromium modern memblokir akses modul ES dari origin 'null' (file://), dan itulah
// penyebab render Three.js gagal total lalu fallback ke foto slideshow.
import puppeteer from "puppeteer";
import fs from "node:fs";
import path from "node:path";
import http from "node:http";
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

// --- server statis lokal khusus folder agent/three (page.html + node_modules) ---
const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json",
  ".css": "text/css",
};
const server = http.createServer((req, res) => {
  try {
    const urlPath = decodeURIComponent(new URL(req.url, "http://127.0.0.1").pathname);
    const rel = urlPath === "/" ? "page.html" : urlPath.replace(/^\/+/, "");
    const filePath = path.normalize(path.join(here, rel));
    if (!filePath.startsWith(here) || !fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
      res.writeHead(404); res.end("not found"); return;
    }
    res.writeHead(200, { "Content-Type": MIME[path.extname(filePath)] || "application/octet-stream" });
    fs.createReadStream(filePath).pipe(res);
  } catch (e) {
    res.writeHead(500); res.end(String(e));
  }
});
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
const pageUrl = `http://127.0.0.1:${port}/page.html`;

let browser = null;
try {
  browser = await puppeteer.launch({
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
  const page = await browser.newPage();
  const pageErrors = [];
  page.on("console", (m) => { if (m.type() === "error") { console.error("[page]", m.text()); pageErrors.push(m.text()); } });
  page.on("pageerror", (e) => { console.error("[pageerror]", String(e)); pageErrors.push(String(e)); });
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  await page.goto(pageUrl, { waitUntil: "networkidle0", timeout: 60000 });

  // Tunggu modul Three.js selesai dimuat & fungsi render tersedia (maks 30 dtk).
  await page.waitForFunction(
    () => typeof window.__setupScene === "function" && typeof window.__renderAt === "function",
    { timeout: 30000 }
  ).catch(async () => {
    const st = await page.evaluate(() => window.__sceneState || null).catch(() => null);
    throw new Error("halaman Three.js tidak siap dalam 30 dtk. state=" + JSON.stringify(st) +
      " errors=" + pageErrors.slice(0, 3).join(" | "));
  });

  const ok = await page.evaluate((i, s) => window.__setupScene(i, s), idx, seed);
  if (!ok) {
    const err = await page.evaluate(() => window.__sceneState.error);
    throw new Error("setup scene gagal: " + err);
  }
  // WebGL benar-benar menghasilkan gambar? Render 1 frame lalu cek ada canvas WebGL.
  const hasWebGL = await page.evaluate(() => {
    window.__renderAt(0);
    const c = document.querySelector("canvas.webgl");
    return !!(c && c.width >= 1080 && c.height >= 1920);
  });
  if (!hasWebGL) throw new Error("canvas WebGL tidak terbuat / tidak dirender");

  await page.evaluate((a) => window.__setText(a.title, a.sceneLabel, a.caption), {
    title: args.title || "", sceneLabel: args.sceneLabel || "", caption: args.caption || "",
  });

  for (let f = 0; f < frames; f++) {
    const t = f / fps;
    await page.evaluate((tt) => window.__renderAt(tt), t);
    const buf = await page.screenshot({ type: "png" });
    fs.writeFileSync(path.join(outDir, `f${String(f).padStart(4, "0")}.png`), buf);
  }
  console.log(JSON.stringify({ ok: true, frames, outDir, via: pageUrl }));
} finally {
  if (browser) await browser.close();
  server.close();
}
