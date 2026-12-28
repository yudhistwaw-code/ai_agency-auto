// CUSTOM BLOCKS — AI Agency Studio
// pipeline, ideaStudio, agents, youtubePanel

const STAGES = ["Ide", "Skrip", "Voiceover", "Visual", "Editing", "Siap Upload", "Terpublish"];

const AGENTS = [
  { name: "Agen Riset", icon: "chart", task: "Mencari topik trending & naskah SEO-friendly di niche kamu.", model: "Research GPT", stage: "Ide" },
  { name: "Agen Skrip", icon: "note", task: "Menulis hook 3 detik, alur cerita, dan CTA subscribe.", model: "Script Writer", stage: "Skrip" },
  { name: "Agen Voiceover", icon: "bolt", task: "Mengubah skrip jadi narasi suara natural (TTS premium).", model: "Voice AI · ID", stage: "Voiceover" },
  { name: "Agen Visual", icon: "star", task: "Generate gambar/video scene AI + thumbnail yang clickable.", model: "Image/Video Gen", stage: "Visual" },
  { name: "Agen Editing", icon: "list", task: "Menggabungkan voiceover + visual, subtitle, musik bebas royalti.", model: "Auto Editor", stage: "Editing" },
  { name: "Agen SEO", icon: "check", task: "Judul, deskripsi, tag & hashtag agar mudah ditemukan.", model: "SEO Optimizer", stage: "Siap Upload" },
  { name: "Agen Publisher", icon: "home", task: "Upload ke YouTube via YouTube Data API v3 + jadwalkan tayang.", model: "YouTube API", stage: "Terpublish" },
];

const IDEA_BANK = {
  "Tools AI": [
    "5 Tools AI {topik} yang Baru Rilis dan Gratis Dicoba",
    "Tools AI untuk {topik} Ini Lebih Cepat dari yang Kamu Kira",
    "{topik} Pakai AI: Workflow 10 Menit yang Viral",
  ],
  "AI News": [
    "Update Besar AI: {topik} Berubah Total",
    "Berita AI Hari Ini: {topik} yang Perlu Kamu Tahu",
    "Raksasa AI Baru Saja Mengumumkan {topik}",
  ],
  "Tutorial AI": [
    "Cara Pakai AI untuk {topik} — Langkah demi Langkah",
    "Tutorial {topik} dengan AI dalam 10 Menit",
    "Panduan Pemula: {topik} Pakai AI Tanpa Error",
  ],
  "AI untuk Bisnis": [
    "Cara Bisnis Pakai AI untuk {topik} dan Hemat Biaya",
    "AI untuk {topik}: ROI yang Terbukti di UMKM",
    "Otomatisasi {topik} Pakai AI dalam 1 Hari",
  ],
  "AI Coding": [
    "Ngoding {topik} Pakai AI: Seberapa Cepat?",
    "AI Coding Partner Terbaik untuk {topik}",
    "Dari Prompt ke {topik} Jadi — Demo Live",
  ],
  "Eksperimen AI": [
    "Saya Tes AI untuk {topik} Selama 7 Hari",
    "AI vs Manusia: Siapa Lebih Baik di {topik}?",
    "Eksperimen: {topik} 100% Dibuat AI",
  ],
};

export const blocks = {
  // ---------- FULL AUTO PANEL: status agent harian (GitHub Actions -> Worker KV) ----------
  autoPanel(options, api) {
    const { el, card } = api;
    const wrap = el("div.auto-wrap");
    wrap.appendChild(el("p.hint", {}, "Memuat status agent…"));

    async function refresh() {
      let data = { logs: [], lastRun: null, runs: 0, videos: [] };
      try { data = await (await fetch("/api/agent/log")).json(); } catch {}
      wrap.innerHTML = "";
      const last = data.lastRun ? new Date(data.lastRun).toLocaleString("id-ID") : "belum pernah jalan";
      const vids = Array.isArray(data.videos) ? data.videos : [];
      wrap.append(
        el("div.auto-stats", {},
          el("div.auto-stat", {}, el("strong", {}, String(data.runs || 0)), el("small", {}, "run agent")),
          el("div.auto-stat", {}, el("strong", {}, String(vids.length)), el("small", {}, "Shorts terupload (tercatat)")),
          el("div.auto-stat", {}, el("strong", {}, last), el("small", {}, "run terakhir"))),
        el("p.hint", {}, "Agent berjalan sendiri tiap hari 09:00 WIB via GitHub Actions (gratis): cari tren → skrip Shorts → voiceover → gambar asli → render vertikal 9:16 → upload YouTube Shorts → evaluasi. Tanpa perlu membuka halaman ini."));

      if (vids.length) {
        const vlist = el("div.auto-videos");
        vlist.appendChild(el("p.hint", {}, "Shorts terakhir yang terupload:"));
        vids.forEach((v) => {
          const when = v.ts ? new Date(v.ts).toLocaleString("id-ID") : "";
          vlist.appendChild(el("p.auto-log", {},
            el("span.auto-log-time", {}, when), " ",
            el("a", { href: v.url, target: "_blank", rel: "noopener" }, v.url)));
        });
        wrap.append(vlist);
      }

      if (data.logs?.length) {
        const list = el("div.auto-logs");
        [...data.logs].reverse().slice(0, 12).forEach((l) => {
          const time = l.ts ? new Date(l.ts).toLocaleTimeString("id-ID") : "";
          list.appendChild(el("p.auto-log", {}, el("span.auto-log-time", {}, time), " " + l.msg));
        });
        wrap.append(list);
      } else {
        wrap.appendChild(el("p.hint", {}, "Belum ada log. Setelah workflow pertama jalan, log akan muncul di sini."));
      }
    }
    refresh();
    return card(options.title ?? "Full Auto — Agent Harian", wrap);
  },

  // ---------- AI STUDIO: kerjakan ide user (skrip + scene 3D Three.js + render video) ----------
  aiStudio(options, api) {
    const { el, card } = api;
    const wrap = el("div.studio-wrap");

    const ideaInput = el("input.input", { type: "text", placeholder: "Ide videomu — cth: 5 tools AI gratis untuk mahasiswa" });
    const catSel = el("select.input", {},
      ...Object.keys(IDEA_BANK).map((n) => el("option", { value: n }, n)));
    const goBtn = el("button.btn-primary", {}, "Kerjakan Ide Ini");
    const voiceSel = el("select.input", {},
      el("option", { value: "id-ID-ArdiNeural" }, "Suara: Ardi (pria)"),
      el("option", { value: "id-ID-GadisNeural" }, "Suara: Gadis (wanita)"));
    const testBtn = el("button.btn-ghost", {}, "🧪 Tes Animasi 3D Karakter");
    const ideaRow = el("div.idea-form", {}, ideaInput, catSel, voiceSel, goBtn, testBtn);
    ideaRow.style.alignItems = "center";
    const statusLine = el("p.hint", {}, "");
    const preview = el("div.studio-preview");

    // ---- Tes cepat: 1 karakter 3D bergerak loop tanpa perlu skrip/voiceover ----
    let testCtx = null, testRaf = null;
    testBtn.onclick = async () => {
      try {
        preview.innerHTML = "";
        if (testRaf) cancelAnimationFrame(testRaf);
        statusLine.textContent = "Memuat karakter 3D…";
        const sample = { narration: "Ayah gaptek minta AI jelaskan WiFi kenapa lemot padahal baru dibayar!" };
        testCtx = await makeSceneCanvas(sample, 0, 1);
        testCtx.canvas.style.cssText = "width:min(320px,80vw);aspect-ratio:9/16;border-radius:14px;display:block;margin:.6rem auto";
        const cap = el("p.hint", {}, "Karakter melambai + pegang router. Klik tombol lagi untuk ganti scene (jalan → menunjuk HP → joget).");
        preview.append(testCtx.canvas, cap);
        let si = 0;
        const kinds = KINDS;
        const tick = () => { renderFrame(testCtx, performance.now() / 1000); testRaf = requestAnimationFrame(tick); };
        tick();
        statusLine.textContent = "Tes animasi jalan — karakter sedang bergerak 🎉";
        testBtn.onclick = async () => {
          si = (si + 1) % 4;
          testCtx.kind = kinds[si];
          const names = { wave: "melambai + router", walk: "jalan + laptop", point: "menunjuk HP", dance: "joget merayakan" };
          cap.textContent = `Scene: ${names[kinds[si]]}. Klik lagi untuk scene berikutnya.`;
        };
      } catch (e) {
        statusLine.textContent = `Tes animasi gagal: ${e.message}`;
      }
    };

    // ===== KARAKTER 3D THREE.JS (modul bersama dengan renderer headless) =====
    // Dashboard memakai file yang SAMA dengan yang dirender GitHub Actions:
    // public/vendor/character.js (rounded-box + kapsul, ekspresi per scene).
    const CHAR_COLORS = [
      { bg: 0x1e3a8a, shirt: 0x38bdf8, pants: 0x334155, skin: 0xffc98a, hair: 0x3a2412, expr: "wow", prop: "router" },
      { bg: 0x0f766e, shirt: 0xfacc15, pants: 0x7c2d12, skin: 0xffc98a, hair: 0x1f2937, expr: "happy", prop: "laptop" },
      { bg: 0xbe185d, shirt: 0x4ade80, pants: 0x1e3a8a, skin: 0xe8b07d, expr: "happy", prop: "phone" },
      { bg: 0x6d28d9, shirt: 0xfb7185, pants: 0x111827, skin: 0xffc98a, hair: 0x7c2d12, expr: "dance", prop: "stars" },
    ];
    const KINDS = ["wave", "walk", "point", "dance"];
    let CHAR_MOD = null;
    async function loadCharacter() {
      if (!CHAR_MOD) CHAR_MOD = await import("/vendor/character.js");
      return CHAR_MOD;
    }

    // ---- Three.js: satu adegan 3D per scene (karakter bergerak + teks narasi, vertikal 9:16) ----
    async function makeSceneCanvas(scene, i, total) {
      const THREE = await import("/vendor/three.module.js");
      const CHAR = await loadCharacter();
      const W = 540, H = 960;
      const canvas = document.createElement("canvas");
      canvas.width = W; canvas.height = H;
      const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
      renderer.setSize(W, H);
      const scene3d = new THREE.Scene();
      scene3d.background = new THREE.Color([0x1e3a8a, 0x6d28d9, 0x0f766e, 0xb45309, 0xbe185d][i % 5]);

      const camera = new THREE.PerspectiveCamera(48, W / H, 0.1, 100);
      camera.position.set(0, 0.55, 4.6);

      scene3d.add(new THREE.AmbientLight(0xffffff, 0.7));
      const key = new THREE.DirectionalLight(0xffffff, 1.6);
      key.position.set(3, 5, 4);
      scene3d.add(key);

      // ===== KARAKTER 3D BERGERAK (pengganti objek abstrak) =====
      const palette = CHAR_COLORS[i % CHAR_COLORS.length];
      scene3d.background = new THREE.Color(palette.bg);
      const ch = CHAR.makeCharacter(THREE, palette);
      ch.root.position.set(0, -0.55, 0);
      scene3d.add(ch.root);
      // lantai panggung
      const floor = new THREE.Mesh(new THREE.PlaneGeometry(9, 6),
        new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.9 }));
      floor.rotation.x = -Math.PI / 2; floor.position.y = -0.56; scene3d.add(floor);
      const mesh = ch.root; // kompatibel dengan renderFrame lama

      // Bintang/partikel latar
      const pts = [];
      for (let k = 0; k < 280; k++) pts.push((Math.random() - 0.5) * 14, (Math.random() - 0.5) * 20, -3 - Math.random() * 5);
      const pg = new THREE.BufferGeometry();
      pg.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
      scene3d.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xffffff, size: 0.06 })));

      // Panel teks narasi di BAWAH karakter (canvas texture, vertikal)
      const tc = document.createElement("canvas");
      tc.width = 1024; tc.height = 400;
      const g = tc.getContext("2d");
      g.fillStyle = "rgba(10,10,18,0.82)";
      g.beginPath(); g.roundRect(8, 8, 1008, 384, 36); g.fill();
      const words = String(scene.narration).split(" ");
      let line = "", y = 110;
      g.fillStyle = "#facc15";
      g.font = "700 36px system-ui, sans-serif";
      g.fillText(`SCENE ${i + 1}/${total}`, 56, 76);
      g.fillStyle = "#ffffff";
      g.font = "600 48px system-ui, sans-serif";
      for (const w of words) {
        if (g.measureText(line + w).width > 900) { g.fillText(line, 56, y); line = ""; y += 64; }
        line += w + " ";
      }
      if (line) g.fillText(line, 56, y);
      const tex = new THREE.CanvasTexture(tc);
      const panel = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 1.33),
        new THREE.MeshBasicMaterial({ map: tex, transparent: true }));
      panel.position.set(0, -2.05, 0.6);
      scene3d.add(panel);

      return { renderer, scene3d, camera, mesh, panel, canvas, ch, animate: CHAR.animateCharacter, kind: KINDS[i % KINDS.length], palette };
    }

    function renderFrame(ctx, t) {
      (ctx.animate || CHAR_MOD.animateCharacter)(ctx.ch, t, ctx.kind);
      ctx.camera.position.set(Math.sin(t * 0.4) * 0.35, 0.55, 4.6);
      ctx.camera.lookAt(0, 0.35, 0);
      ctx.renderer.render(ctx.scene3d, ctx.camera);
    }

    function drawFrame(ctx) { renderFrame(ctx, performance.now() / 1000); }

    // TTS gratis via Edge-TTS endpoint publik (gratis, tanpa key).
    async function tts(text) {
      const r = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, voice: voiceSel.value }),
      });
      if (!r.ok) throw new Error("TTS gagal (" + r.status + ")");
      const blob = await r.blob();
      return URL.createObjectURL(blob);
    }

    goBtn.onclick = async () => {
      const idea = ideaInput.value.trim();
      if (!idea) { api.toast("Isi ide videonya dulu ya."); return; }
      goBtn.disabled = true;
      statusLine.textContent = "Agen Skrip menulis naskah…";
      preview.innerHTML = "";

      // 1) Script via Pollinations (gratis, tanpa API key)
      let data;
      try {
        const prompt = `Tulis skrip video YouTube bahasa Indonesia tentang "${idea}" kategori ${catSel.value}. Bagi jadi 5 scene. Balas HANYA JSON valid bentuk ini: {"title":"...","scenes":[{"narration":"...","image":"..."}]}. narration = teks narasi scene itu (1-2 kalimat). image = prompt gambar bahasa Inggris untuk scene itu.`;
        const r = await fetch("https://text.pollinations.ai/" + encodeURIComponent(prompt) + "?model=openai");
        const txt = await r.text();
        const m = txt.match(/\{[\s\S]*\}/);
        data = JSON.parse(m ? m[0] : txt);
        if (!data.scenes?.length) throw new Error("format skrip tidak valid");
      } catch (e) {
        // Cadangan: buat skrip templated dari ide supaya alur 3D tetap bisa jalan.
        data = {
          title: idea,
          scenes: [
            { narration: `Halo semua! Hari ini kita bahas ${idea}. Simak sampai selesai ya.`, image: "modern AI studio" },
            { narration: `Pertama, mari kita lihat kenapa topik ini penting dan apa yang berubah akhir-akhir ini.`, image: "technology evolution" },
            { narration: `Berikut langkah praktisnya, satu per satu, supaya kamu bisa langsung coba di rumah.`, image: "step by step tutorial" },
            { narration: `Dan ini hasilnya kalau dilakukan dengan benar — hemat waktu dan jauh lebih efisien.`, image: "successful result" },
            { narration: `Itu tadi rangkuman ${idea}. Kalau bermanfaat, subscribe dan sampai jumpa di video berikutnya!`, image: "youtube video outro" },
          ],
        };
        statusLine.textContent = "Layanan skrip sibuk — memakai skrip cadangan dari idemu.";
      }

      // 2) Per scene: adegan 3D (Three.js) + voiceover
      const rec = api.add("video", {
        title: data.title || idea,
        niche: catSel.value, status: "Visual", progress: 45,
        scheduled: api.day(1),
        notes: `Diproduksi AI Studio (3D) dari ide: "${idea}"\n\n` +
          data.scenes.map((s, i) => `Scene ${i + 1}: ${s.narration}`).join("\n\n"),
      });
      statusLine.textContent = "Agen 3D membangun scene…";
      const grid = el("div.scene-grid");
      const contexts = [];
      const audioUrls = [];
      for (let i = 0; i < data.scenes.length; i++) {
        const s = data.scenes[i];
        const cardEl = el("div.scene-card");
        let ctx3d = null;
        try {
          ctx3d = await makeSceneCanvas(s, i, data.scenes.length);
          cardEl.appendChild(ctx3d.canvas);
          contexts.push(ctx3d);
          const tick = () => { drawFrame(ctx3d); ctx3d.raf = requestAnimationFrame(tick); };
          tick();
        } catch (e) {
          cardEl.appendChild(el("p.scene-text", {}, "(Scene 3D gagal dimuat di perangkat ini)"));
        }
        cardEl.appendChild(el("p.scene-text", {}, s.narration));
        const playBtn = el("button.btn-ghost", { disabled: true }, "Voiceover…");
        cardEl.appendChild(playBtn);
        grid.appendChild(cardEl);
        statusLine.textContent = `Scene ${i + 1}/${data.scenes.length} dibuat…`;
        try {
          const url = await tts(s.narration);
          audioUrls.push(url);
          playBtn.disabled = false;
          playBtn.textContent = "▶ Putar Voiceover";
          const audio = new Audio(url);
          playBtn.onclick = () => { audio.currentTime = 0; audio.play(); };
        } catch {
          audioUrls.push(null);
          playBtn.disabled = false;
          playBtn.textContent = "▶ Voiceover (suara HP)";
          playBtn.onclick = () => {
            const u = new SpeechSynthesisUtterance(s.narration);
            u.lang = "id-ID";
            speechSynthesis.speak(u);
          };
        }
      }

      // ---- Render: rekam semua scene 3D jadi SATU file video (.webm) ----
      const renderBtn = el("button.btn-primary", {}, "🎬 Render Video 3D Sekarang");
      const renderOut = el("div.render-out");
      renderBtn.onclick = async () => {
        try {
          renderBtn.disabled = true;
          renderOut.innerHTML = "";
          statusLine.textContent = "Merender video 3D… jangan tutup halaman ini ya.";
          // Satu canvas gabungan untuk direkam (stream diambil dari sini). Vertikal 9:16, sama seperti scene.
          const W = 540, H = 960;
          const outCanvas = document.createElement("canvas");
          outCanvas.width = W; outCanvas.height = H;
          const g2 = outCanvas.getContext("2d");
          outCanvas.style.cssText = "width:100%;max-width:640px;border-radius:12px;margin-top:.8rem";
          renderOut.appendChild(outCanvas);
          const stream = outCanvas.captureStream(30);
          // Gabungkan suara voiceover ke stream video yang direkam.
          let audioCtx = null, audioDest = null;
          const sceneAudios = [];
          try {
            audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            audioDest = audioCtx.createMediaStreamDestination();
            audioDest.stream.getAudioTracks().forEach((t) => stream.addTrack(t));
            audioUrls.forEach((u) => {
              if (!u) { sceneAudios.push(null); return; }
              const a = new Audio(u);
              const src = audioCtx.createMediaElementSource(a);
              src.connect(audioDest);
              sceneAudios.push(a);
            });
          } catch { audioCtx = null; }
          const mime = ["video/webm;codecs=vp9", "video/webm", ""].find((m) => m === "" || MediaRecorder.isTypeSupported(m));
          const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
          const chunks = [];
          rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
          const done = new Promise((res) => { rec.onstop = res; });
          rec.start(200);
          const t0 = performance.now();
          const DUR = 4000; // 4 detik per scene
          let lastIdx = -1;
          const loop = () => {
            const el2 = performance.now() - t0;
            const idx = Math.min(contexts.length - 1, Math.floor(el2 / DUR));
            drawFrame(contexts[idx]);
            g2.drawImage(contexts[idx].canvas, 0, 0, W, H);
            if (idx !== lastIdx) {
              lastIdx = idx;
              if (audioCtx) sceneAudios.forEach((a) => { if (a) { a.pause(); } });
              const a = sceneAudios[idx];
              if (a) { a.currentTime = 0; a.play().catch(() => {}); }
              if (!audioCtx && audioUrls[idx]) new Audio(audioUrls[idx]).play().catch(() => {});
            }
            statusLine.textContent = `Merender… scene ${idx + 1}/${contexts.length}`;
            if (el2 < DUR * contexts.length) requestAnimationFrame(loop);
          };
          loop();
          await new Promise((r) => setTimeout(r, DUR * contexts.length));
          if (audioCtx) sceneAudios.forEach((a) => { if (a) a.pause(); });
          rec.stop();
          await done;
          const blob = new Blob(chunks, { type: "video/webm" });
          const url = URL.createObjectURL(blob);
          const fname = (data.title || "video-ai").toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 60) + ".webm";
          renderOut.append(
            el("video.scene-video", { src: url, controls: true, playsInline: true }),
            el("div.row-actions", {},
              el("a.btn-primary", { href: url, download: fname }, "⬇ Download Video (.webm)"),
              el("span.hint", {}, "Upload file ini langsung dari tab YouTube.")));
          api.update("video", rec2Id, { status: "Siap Upload", progress: 95 });
          statusLine.textContent = "Render selesai! 🎉";
          api.toast("🎬 Video 3D selesai dirender!");
        } catch (e) {
          statusLine.textContent = `Render gagal: ${e.message}`;
        } finally { renderBtn.disabled = false; }
      };

      preview.append(grid, el("div.row-actions", {}, renderBtn), renderOut);
      const rec2Id = rec.id;
      api.update("video", rec2Id, { status: "Editing", progress: 70 });
      statusLine.textContent = `Selesai. "${data.title || idea}" ada di tab Produksi. Klik Render untuk membuat file videonya.`;
      api.toast("🎬 AI Studio selesai! Scene 3D siap dirender.");
      goBtn.disabled = false;
    };

    wrap.append(ideaRow, statusLine, preview);
    return card(options.title ?? "AI Studio", wrap);
  },

  // One-time cleanup: remove the original sample videos from pre-existing browser storage.
  cleanupSamples(options, api) {
    const SAMPLE_TITLES = new Set([
      "5 Tools AI Gratis yang Mengubah Cara Kerja Kantoran di 2026",
      "GPT Baru vs Claude vs Gemini: Mana yang Paling Pintar?",
      "AI Akan Menggantikan 5 Pekerjaan Ini di 2027",
      "Bangun Website Pakai AI dalam 10 Menit (Tanpa Coding)",
      "Sejarah AI dalam 8 Menit: Dari Mesin Logika ke ChatGPT",
      "5 Fakta Mengerikan Tentang Laut Dalam yang Jarang Diketahui",
      "Kisah Rumah Kosong di Ujung Desa — Cerita Horor Berbasis Fakta",
      "Cara Bangun Pagi Tanpa Alarm, Kata Psikolog",
      "Sejarah Singkat Internet dalam 6 Menit",
    ]);
    const flag = "aiagency-samples-cleaned";
    if (!localStorage.getItem(flag)) {
      api.records("video", {}).forEach((v) => {
        if (SAMPLE_TITLES.has(v.title)) api.remove("video", v.id);
      });
      localStorage.setItem(flag, "1");
    }
    return api.el("p", { style: "display:none" }, "");
  },

  // ---------- PIPELINE ----------
  pipeline(options, api) {
    const { el, card, records } = api;
    const vids = records("video");
    const wrap = el("div");
    const board = el("div.pipeline-board");

    STAGES.forEach((stage, i) => {
      const items = vids.filter((v) => v.status === stage);
      const col = el("div.pipeline-col");
      col.appendChild(el("div.pipeline-head", {},
        el("span.pipeline-step", {}, String(i + 1)),
        el("strong", {}, stage),
        el("span.pipeline-count", {}, String(items.length))));
      if (!items.length) col.appendChild(el("p.pipeline-empty", {}, "— kosong —"));
      items.slice(0, 3).forEach((v) => {
        const pct = Math.min(100, Math.max(0, Number(v.progress) || 0));
        col.appendChild(el("div.pipeline-card", {},
          el("p.pipeline-title", {}, v.title),
          el("div.pipeline-bar", {}, el("div.pipeline-fill", { style: `width:${pct}%` })),
          el("small.pipeline-meta", {}, `${pct}% · ${v.niche || ""}`)));
      });
      board.appendChild(col);
      if (i < STAGES.length - 1) board.appendChild(el("div.pipeline-arrow", {}, "›"));
    });

    wrap.appendChild(board);

    // Run next agent
    const btn = el("button.btn-primary", {
      onclick: () => {
        const active = vids.filter((v) => v.status !== "Terpublish")
          .sort((a, b) => (a.progress || 0) - (b.progress || 0))[0];
        if (!active) { api.toast("Semua video sudah terpublish. Generate ide baru dulu!"); return; }
        const idx = STAGES.indexOf(active.status);
        const next = STAGES[Math.min(STAGES.length - 1, idx + 1)];
        const nextPct = next === "Terpublish" ? 100 : Math.min(100, (Number(active.progress) || 0) + 25);
        api.update("video", active.id, { status: next, progress: nextPct });
        api.toast(`✅ ${next === "Terpublish" ? "Agen Publisher: video LIVE di YouTube!" : `Video maju ke tahap: ${next}`}`);
      },
    }, "⚡ Jalankan Agen Berikutnya");
    const hint = el("p.hint", {}, "Video dengan progres terendah akan maju satu tahap oleh agen berikutnya.");
    wrap.appendChild(el("div.row-actions", {}, btn, hint));
    return card(options.title ?? "Pipeline Produksi", wrap);
  },

  // ---------- IDEA STUDIO ----------
  ideaStudio(options, api) {
    const { el, card } = api;
    const wrap = el("div");

    const nicheSel = el("select.input", {},
      ...Object.keys(IDEA_BANK).map((n) => el("option", { value: n }, n)));
    nicheSel.value = "Tools AI";
    const topicInput = el("input.input", { type: "text", placeholder: "Topik: lubang hitam, kopi, saham, legenda urban…" });
    const out = el("div");

    function renderIdeas() {
      out.innerHTML = "";
      const topic = topicInput.value.trim() || "topik viral minggu ini";
      const templates = IDEA_BANK[nicheSel.value] || IDEA_BANK.Lainnya;
      templates.forEach((t) => {
        const title = t.replace("{topik}", topic);
        const btn = el("button.btn-ghost", {
          onclick: () => {
            api.add("video", {
              title, niche: nicheSel.value, status: "Ide", progress: 5,
              scheduled: api.day(1),
              notes: `Dibuat Idea Studio (Agen Riset). Topik: ${topic}. Langkah berikut: Agen Skrip menulis hook + struktur.`,
            });
            api.toast("🎬 Ide masuk pipeline! Cek tab Produksi.");
          },
        }, "+ Jadikan Video");
        out.appendChild(el("div.idea-row", {}, el("p.idea-title", {}, title), btn));
      });
    }
    nicheSel.onchange = renderIdeas;
    topicInput.oninput = renderIdeas;
    renderIdeas();

    wrap.append(
      el("p.hint", {}, "Pilih kategori, isi topik — muncul 3 judul siap produksi."),
      el("div.idea-form", {}, nicheSel, topicInput),
      out);
    return card(options.title ?? "Idea Studio", wrap);
  },

  // ---------- AGENTS TEAM ----------
  agents(options, api) {
    const { el, card } = api;
    const vids = api.records("video");
    const grid = el("div.agents-grid");
    AGENTS.forEach((a, i) => {
      const count = vids.filter((v) => v.status === a.stage).length;
      grid.appendChild(el("div.agent-card", {},
        el("div.agent-top", {},
          el("span.agent-num", {}, String(i + 1)),
          el("strong.agent-name", {}, a.name),
          el("span.agent-count", {}, count ? `${count} video` : "idle")),
        el("p.agent-task", {}, a.task),
        el("small.agent-model", {}, `Model: ${a.model} · Tahap: ${a.stage}`)));
      if (i < AGENTS.length - 1) grid.appendChild(el("div.agent-arrow", {}, "→"));
    });
    return card(options.title ?? "Tim AI Agency", grid,
      el("p.hint", {}, "Setiap video mengalir dari agen ke agen berikutnya sampai terupload ke YouTube."));
  },

  // ---------- YOUTUBE PANEL (terhubung ke backend Worker: /api/yt/*) ----------
  youtubePanel(options, api) {
    const { el, card } = api;
    const wrap = el("div.panel-body");
    let state = { configured: false, connected: false, channel: null };

    async function refresh() {
      try {
        const r = await fetch("/api/yt/status");
        state = await r.json();
      } catch { state = { configured: false, connected: false, channel: null, preview: true }; }
      render();
    }

    function render() {
      wrap.innerHTML = "";
      const q = new URLSearchParams(location.hash.split("?")[1] || "");
      if (q.get("yt") === "connected") api.toast("🎉 Google terhubung! Agen Publisher siap upload.");
      if (q.get("yt") === "error") api.toast("⚠️ Login Google gagal — coba lagi / cek OAuth consent screen.");

      if (!state.configured) {
        wrap.append(
          el("p.yt-warn", {}, "Koneksi Google belum diatur."),
          el("p.hint", {}, "Hubungi admin untuk memasang GOOGLE_CLIENT_ID & GOOGLE_CLIENT_SECRET di Project Secrets, lalu Publish ulang."));
        return;
      }

      if (!state.connected) {
        wrap.append(
          el("p.hint", {}, "Klik tombol di bawah, login pakai akun Google pemilik channel, lalu klik Allow. Token disimpan aman di server (KV), bukan di browser."),
          el("a.btn-primary", { href: "/api/yt/auth" }, "🔐 Hubungkan Google (OAuth)"));
        return;
      }

      // Connected: show channel + upload form
      const chName = state.channel?.title || "Channel kamu";
      wrap.append(
        el("p.yt-ok", {}, `Terhubung: ${chName}`),
        el("p.hint", {}, "Pilih file video, isi judul, lalu upload."));

      const titleInput = el("input.input", { type: "text", placeholder: "Judul video (maks. 100 karakter)" });
      const descInput = el("textarea.input", { rows: "3", placeholder: "Deskripsi + hashtag #AI ..." });
      const tagsInput = el("input.input", { type: "text", placeholder: "Tag, pisah koma: ai, tools ai, tutorial" });
      const privSel = el("select.input", {},
        el("option", { value: "private" }, "Privat (default — aman)"),
        el("option", { value: "unlisted" }, "Unlisted"),
        el("option", { value: "public" }, "Publik"));
      const fileInput = el("input.input", { type: "file", accept: "video/*,.mp4,.mov,.webm" });
      const statusLine = el("p.hint", {}, "");
      const btn = el("button.btn-primary", {
        onclick: async () => {
          const file = fileInput.files?.[0];
          if (!file) { api.toast("Pilih file video dulu ya."); return; }
          if (!titleInput.value.trim()) { api.toast("Isi judul video dulu."); return; }
          if (file.size > 90 * 1024 * 1024) { api.toast("⚠️ File >90MB: untuk file besar gunakan pipeline server-side (videoUrl)."); return; }
          btn.disabled = true; btn.textContent = "Mengupload…";
          statusLine.textContent = `Mengupload ${file.name} (${(file.size / 1048576).toFixed(1)} MB)…`;
          const buf = new Uint8Array(await file.arrayBuffer());
          let bin = "";
          for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode(...buf.subarray(i, i + 0x8000));
          try {
            const r = await fetch("/api/yt/upload", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                title: titleInput.value.trim(),
                description: descInput.value,
                tags: tagsInput.value.split(",").map((s) => s.trim()).filter(Boolean),
                privacyStatus: privSel.value,
                contentType: file.type || "video/mp4",
                contentLength: file.size,
                videoBase64: btoa(bin),
              }),
            });
            const data = await r.json().catch(() => ({}));
            if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
            api.add("video", {
              title: titleInput.value.trim(), niche: "Tools AI", status: "Terpublish",
              progress: 100, scheduled: api.day(0), youtubeUrl: data.url,
              notes: `Diupload Agen Publisher via YouTube Data API. Video ID: ${data.videoId}`,
            });
            statusLine.innerHTML = "";
            statusLine.append(el("span.yt-ok", {}, `🎉 Live: `), el("a", { href: data.url, target: "_blank" }, data.url));
            api.toast("🎉 Video terupload ke YouTube!");
          } catch (e) {
            statusLine.textContent = `❌ ${e.message}`;
          } finally { btn.disabled = false; btn.textContent = "🚀 Upload ke YouTube"; }
        },
      }, "🚀 Upload ke YouTube");

      // Tombol salin refresh token untuk GitHub Actions (agent harian)
      const tokenBox = el("textarea.input", { rows: "2", readonly: true, placeholder: "Refresh token untuk GitHub akan muncul di sini…" });
      const tokenBtn = el("button.btn-ghost", {
        onclick: async () => {
          tokenBtn.textContent = "Memuat…";
          try {
            const r = await fetch("/api/yt/refresh-token");
            const d = await r.json().catch(() => ({}));
            if (!r.ok || !d.refreshToken) throw new Error(d.error || "Belum terhubung — login dulu ya.");
            tokenBox.value = d.refreshToken;
            tokenBox.select();
            try { await navigator.clipboard.writeText(d.refreshToken); api.toast("Refresh token tersalin! Tempel ke GitHub Secret YT_REFRESH_TOKEN."); }
            catch { api.toast("Token ditampilkan di kotak — salin manual ya."); }
          } catch (e) { api.toast(`Gagal: ${e.message}`); }
          tokenBtn.textContent = "Salin Refresh Token (untuk GitHub)";
        },
      }, "Salin Refresh Token (untuk GitHub)");

      wrap.append(
        el("div.yt-form", {}, titleInput, descInput, tagsInput, privSel, fileInput),
        el("div.row-actions", {}, btn,
          el("button.btn-ghost", {
            onclick: async () => { await fetch("/api/yt/disconnect", { method: "POST" }); api.toast("Koneksi diputus."); refresh(); },
          }, "Putuskan Koneksi")),
        statusLine,
        el("div.yt-token", {},
          el("p.hint", {}, "Untuk agent harian di GitHub: klik tombol ini, lalu tempel hasilnya ke GitHub Secret bernama YT_REFRESH_TOKEN. Jangan bagikan ke siapa pun."),
          tokenBox, tokenBtn));
    }

    refresh();
    return card(options.title ?? "Koneksi YouTube", wrap);
  },
};

export const css = `
  .btn-primary { background: var(--accent); color: var(--on-accent); border: none; border-radius: 10px; padding: .6rem 1.1rem; font-weight: 600; cursor: pointer; }
  .btn-ghost { background: transparent; color: var(--accent); border: 1px solid var(--line); border-radius: 10px; padding: .5rem .9rem; font-weight: 600; cursor: pointer; white-space: nowrap; }
  .input { width: 100%; padding: .6rem .75rem; border-radius: 10px; border: 1px solid var(--line); background: var(--card); color: var(--ink); font: inherit; box-sizing: border-box; }
  .hint { color: var(--muted); font-size: .85rem; margin: .5rem 0; }
  .row-actions { display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; margin-top: .8rem; }
  .row-actions .hint { margin: 0; flex: 1; min-width: 220px; }

  .pipeline-board { display: flex; gap: .4rem; align-items: stretch; overflow-x: auto; padding-bottom: .4rem; }
  .pipeline-col { flex: 1 0 150px; background: color-mix(in srgb, var(--ink) 4%, transparent); border: 1px solid var(--line); border-radius: 12px; padding: .6rem; }
  .pipeline-head { display: flex; align-items: center; gap: .4rem; margin-bottom: .5rem; font-size: .85rem; }
  .pipeline-step { background: var(--accent); color: var(--on-accent); border-radius: 50%; width: 1.4rem; height: 1.4rem; display: grid; place-items: center; font-size: .75rem; font-weight: 800; flex-shrink: 0; }
  .pipeline-count { margin-left: auto; color: var(--muted); font-size: .8rem; }
  .pipeline-empty { color: var(--muted); font-size: .8rem; }
  .pipeline-card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: .5rem; margin-bottom: .45rem; }
  .pipeline-title { font-size: .8rem; font-weight: 600; margin: 0 0 .4rem; line-height: 1.3; }
  .pipeline-bar { height: .4rem; background: color-mix(in srgb, var(--ink) 10%, transparent); border-radius: 99px; overflow: hidden; }
  .pipeline-fill { height: 100%; background: var(--accent); transition: width .4s; }
  .pipeline-meta { color: var(--muted); font-size: .7rem; }
  .pipeline-arrow { align-self: center; font-size: 1.3rem; color: var(--accent); font-weight: 800; flex-shrink: 0; }

  .idea-form { display: flex; gap: .6rem; flex-wrap: wrap; margin-bottom: .8rem; }
  .idea-form .input { flex: 1 1 220px; width: auto; }
  .idea-row { display: flex; gap: .8rem; align-items: center; justify-content: space-between; border-top: 1px solid var(--line); padding: .6rem 0; }
  .idea-title { margin: 0; font-weight: 600; }

  .agents-grid { display: flex; flex-wrap: wrap; gap: .5rem; align-items: stretch; }
  .agent-card { flex: 1 1 170px; border: 1px solid var(--line); border-radius: 12px; padding: .8rem; background: color-mix(in srgb, var(--ink) 4%, transparent); }
  .agent-top { display: flex; align-items: center; gap: .45rem; flex-wrap: wrap; }
  .agent-num { background: var(--accent); color: var(--on-accent); border-radius: 50%; width: 1.5rem; height: 1.5rem; display: grid; place-items: center; font-size: .8rem; font-weight: 800; }
  .agent-count { margin-left: auto; font-size: .75rem; color: var(--muted); }
  .agent-task { font-size: .88rem; margin: .5rem 0; }
  .agent-model { color: var(--muted); font-size: .75rem; }
  .agent-arrow { align-self: center; color: var(--accent); font-weight: 800; }

  .scene-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: .8rem; margin-top: .8rem; }
  .scene-card { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; background: var(--card); }
  .scene-card canvas { width: 100%; aspect-ratio: 9/16; display: block; }
  .scene-text { font-size: .85rem; padding: .6rem .7rem; margin: 0; }
  .scene-card .btn-ghost { margin: 0 .7rem .7rem; }
  .scene-video { width: 100%; max-width: 640px; border-radius: 12px; margin-top: .8rem; display: block; }
  .render-out a.btn-primary { text-decoration: none; }

  .auto-stats { display: flex; gap: .8rem; flex-wrap: wrap; margin-bottom: .6rem; }
  .auto-stat { border: 1px solid var(--line); border-radius: 12px; padding: .7rem 1rem; display: grid; gap: .15rem; }
  .auto-stat strong { font-size: 1.05rem; }
  .auto-stat small { color: var(--muted); }
  .auto-logs { border-top: 1px solid var(--line); margin-top: .6rem; padding-top: .4rem; }
  .auto-log { font-size: .82rem; margin: .25rem 0; font-family: ui-monospace, monospace; }
  .auto-log-time { color: var(--muted); }

  .yt-ok { font-weight: 700; }
  .yt-warn { font-weight: 700; }
  .yt-form { display: grid; gap: .6rem; margin-top: .6rem; }
  .yt-token { margin-top: 1rem; border-top: 1px solid var(--line); padding-top: .8rem; display: grid; gap: .5rem; }
  a.btn-primary { display: inline-block; text-decoration: none; margin-top: .4rem; }
`;
