#!/usr/bin/env python3
"""
AI Agency FULL-AUTO (gratis) — dijalankan GitHub Actions 3x sehari.
Tema video: kehidupan nyata + fakta menarik dunia (TANPA tema AI/teknologi).
Membuat SHORTS YouTube vertikal 9:16 (1080x1920) dengan KARAKTER THREE.JS ASLI
yang dirender headless (Node + Puppeteer/Chromium) dari agent/three/.
Alur: cari tren -> skrip pendek -> voiceover -> render karakter 3D -> upload Shorts -> evaluasi.
Fallback foto+ken burns hanya dipakai kalau renderer Three.js gagal di environment tsb.

Env (GitHub Secrets):
  GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, YT_REFRESH_TOKEN
  (opsional) PEXELS_API_KEY    : hanya untuk fallback foto. Penerbitan key baru lagi pause.
  (opsional) USE_ANIMATION=0   : matikan animasi 3D Three.js, pakai foto asli (default: ON)
  (opsional) WORKER_URL        : URL situs Worker (untuk log + evaluasi)
  (opsional) DRY_RUN=1         : jalankan tanpa upload (untuk tes)
"""

# === FORMAT SHORTS 9:16 ===
VW, VH = 1080, 1920          # resolusi akhir vertikal
MAX_SCENES = 4               # Shorts ringkas: hook + 2 isi + penutup
SHORT_MAX_SEC = 55           # jaga total < 60 detik agar lolos Shorts
import json, os, random, subprocess, sys, textwrap, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone

DRY_RUN = os.environ.get("DRY_RUN", "") == "1"
WORKER_URL = (os.environ.get("WORKER_URL") or "").rstrip("/")
OUT = "out"
os.makedirs(OUT, exist_ok=True)

# ---------------- logging ke Worker (opsional) ----------------
def log(msg):
    print(msg, flush=True)
    if WORKER_URL:
        try:
            req = urllib.request.Request(
                WORKER_URL + "/api/agent/log",
                data=json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "msg": str(msg)}).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "agent/1.0"},
            )
            urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass

def http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=timeout).read()

# ---------------- 1) SCOUT: kehidupan nyata + fakta menarik dunia ----------------
# Prinsip: TIDAK ADA kata AI/teknologi di tema sama sekali. Isinya murni
# momen hidup manusia yang relatable (akhir bulan, ibu, kos, ojol, gaji,
# macet, hujan, orang tua, anak rantau) dicampur fakta menarik dunia nyata.
# Hook boleh pakai angka (uang/waktu/jarak) karena hidup nyata memang angka,
# tapi angka itu harus angka kehidupan manusia (tanggal 28, jam 2 pagi, selisih 5 ribu).
HUMAN_TOPICS = [
    "anak kos di tanggal 28: beras tinggal segenggam, mie instan sisa dua, tapi tetap pura-pura baik-baik saja di depan ibu di telepon",
    "ojol narik hujan-hujanan demi orderan terakhir, pulang-pulang celananya basah dan anaknya sudah tidur nungguin di teras",
    "anak rantau nelpon ibu cuma mau bilang baik-baik saja, padahal semalam habis nangis diam-diam di kos karena rindu rumah",
    "ibu pagi-pagi sudah masak untuk lima orang, tapi makannya terakhir — dan itu sudah biasa dari dulu",
    "gaji tanggal 1 berasa orang kaya, tanggal 15 mulai diam, tanggal 28 sisa saldo cuma cukup buat beli bensin dan doa",
    "ayah pensiun tiap pagi tetap bangun jam lima, duduk di teras, pura-pura sibuk padahal cuma kangen masa kerjanya",
    "mahasiswa skripsi revisi ketujuh malam ini: dosen bilang tambahkan referensi, laptop bilang baterai low, mata bilang sudah menyerah",
    "karyawan lembur sampai jam sebelas malam, di parkiran cuma ada motornya dan satu-satunya lampu yang belum mati",
    "token listrik bunyi jam dua pagi, anak kos langsung bangun, isi ulang pakai sisa uang jajan minggu ini",
    "bapak ojol dapat orderan jauh pas hujan, di-cancel berkali-kali, tapi tetap senyum bilang rezeki tidak boleh ditolak",
    "cewek habis putus minta temannya temani ke warung kopi, bukan buat minum, cuma biar malamnya tidak sepi",
    "ibu-ibu antri sembako sebelum subuh, tawar-menawar karena selisih lima ribu bisa buat beli tempe tambahan",
    "anak pertama yang jadi tulang punggung keluarga: adik butuh, ibu butuh, dirinya terakhir — dan dia tetap bilang sanggup",
    "kasur kos bocor pas hujan deras, pagi paginya bantalnya lembap tapi tetap dipakai tidur siang karena itu satu-satunya kasur",
    "motor mogok di tengah jalan macet, didorong sendirian sambil nahan malu dan nahan harapan ada yang berhenti",
    "pelamar kerja pertama kali: CV sudah bagus, tapi yang ditanya malah 'bisa kerja di bawah tekanan?' — padahal dia belum biasa",
    "penjual warung kopi langganan yang hafal pesanan semua orang, tapi tidak pernah ada yang tanya dia mau pesan apa",
    "pasangan muda baru nikah: gaji dua-duanya digabung tetap habis di kontrakan, tapi berdebatnya soal hal kecil yang lucu",
    "nenek penjual sayur keliling yang tetap jalan pagi-pagi meski lututnya sakit, karena berhenti berarti berhenti makan",
    "anak sekolah jalan kaki jauh ke sekolah tanpa mengeluh, sepatunya bolong tapi semangatnya tidak",
    "suami yang pura-pura sudah makan di luar, padahal rela malam ini kelaparan demi uang kontrakan tidak kurang",
    "karyawan yang resign bukan karena gaji kecil, tapi karena tidak pernah sempat makan siang bareng anaknya",
    "teman SMA yang grup WhatsApp-nya sepi sebulan penuh, lalu tiba-tiba ramai hanya karena satu orang ulang tahun",
    "ayah gaptek yang diam-diam belajar video call berkali-kali cuma supaya bisa lihat wajah cucunya tanpa malu-maluin",
    # --- fakta menarik dunia nyata (bukan soal teknologi) ---
    "gurita punya tiga jantung dan darahnya berwarna biru — dan dua pertiga otaknya bukan di kepala, tapi di lengan-lengannya",
    "madagascar tidak punya satu pun lampu lalu lintas di seluruh negaranya — semua jalan raya diatur manusia dan kebiasaan",
    "wombat pup-nya berbentuk kubus sempurna — satu-satunya hewan di dunia yang kotorannya kotak, bukan bulet",
    "ada danau di Indonesia yang warnanya bisa berubah-ubah: kadang hijau toska, kadang merah muda, tergantung musim dan alga di dalamnya",
    "banana sebenarnya berry, tapi stroberi bukan berry — dunia buah-buahan ternyata berbohong selama ini",
    "di Islandia, hampir tidak ada nyamuk — dinginnya yang ekstrem membuat nyamuk tidak bisa berkembang biak di sana",
    "pohon trembesi di satu tempat bisa menaungi area seluas lapangan bola, dan usianya bisa lebih tua dari desa di sekitarnya",
    "udang ronggeng (mantis shrimp) bisa memukul secepat peluru — pukulyang cuma 50 milidetik itu sampai bikin air mendidih sesaat di sekitarnya",
    "ada 1 pulau di Indonesia yang punya pasir warna pink karena campuran koral merah yang hancur halus selama ribuan tahun",
    "ayam bisa bermimpi saat tidur, sama seperti manusia — dan mereka juga bisa cemburu, takut, dan mengingat wajah manusia",
    "bumi berputar lebih lambat sekarang dibanding jutaan tahun lalu — satu hari di zaman dinosaurus cuma 23 jam lebih dikit",
]

def scout_trends():
    """Prioritas: momen manusia yang relatable. Trending hanya kalau temanya kehidupan nyata."""
    candidates = []
    for region in ("US", "ID"):
        try:
            xml = http_get(f"https://www.youtube.com/feeds/videos.xml?id=trending&category=28&region={region}")
            root = ET.fromstring(xml)
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("a:entry", ns):
                title = entry.findtext("a:title", default="", namespaces=ns).strip()
                low = title.lower()
                # Lewati daftar tools/tech generik — yang bikin topik terasa hambar.
                if any(k in low for k in ("tools ai", "ai tools", "top 10", "best ai")):
                    continue
                # Ambil yang terasa manusiawi: keluarga, kerja, uang, sekolah, jalan, hujan, dll.
                if any(k in low for k in ("mom", "dad", "family", "ibu", "ayah", "kerja", "gaji", "kos", "uang", "hujan", "sekolah", "anak", "istri", "suami", "pacar", "teman", "hidup", "life", "money", "rent", "work", "school", "home")):
                    candidates.append(title)
        except Exception as e:
            log(f"[scout] RSS {region} gagal: {e}")
    # 1 dari 5 kesempatan pakai trending manusiawi (kalau ada), sisanya momen hidup dari bank topik.
    if candidates and random.random() < 0.2:
        return random.choice(candidates)
    return random.choice(HUMAN_TOPICS)

# ---------------- 2) SCRIPT ----------------
def write_script(topic):
    prompt = (
        f"Buat skrip SHORTS YouTube vertikal bahasa Indonesia tentang MOMEN HIDUP MANUSIA yang relatable ini: '{topic}'. "
        f"Tepat {MAX_SCENES} scene, tiap narration MAKSIMAL 12 kata (total < 60 detik). "
        "Gaya: ceritakan MANUSIANYA dulu — perasaannya, perjuangannya, humor kecilnya. "
        "Scene 1 = hook yang bikin orang langsung merasa 'ih, itu gue banget'. "
        "Scene tengah = momennya makin terasa (capeknya, lucunya, harunya). "
        "Scene terakhir = penutup hangat atau punchline kecil yang bikin senyum/narik napas. "
        "DILARANG menyebut AI, teknologi, aplikasi, atau tools sama sekali — topiknya murni kehidupan manusia / fakta dunia nyata. "
        "JANGAN memakai pola judul daftar tool atau penjelasan teknologi. "
        "Balas HANYA JSON valid: "
        '{"title":"...","scenes":[{"narration":"...","image":"..."}]}. '
        "title = judul tentang hidup manusia / fakta menarik (boleh pakai emoji), sama sekali tidak ada kata AI/teknologi. "
        "narration = 1 kalimat pendek per scene, sudut orang pertama atau POV. "
        "image = kata kunci pencarian foto bahasa Inggris yang menggambarkan situasinya (2-4 kata, cth: 'tired student night')."
    )
    urls = [
        "https://text.pollinations.ai/" + urllib.parse.quote(prompt) + "?model=openai",
        "https://text.pollinations.ai/" + urllib.parse.quote(prompt),
    ]
    for url in urls:
        try:
            txt = http_get(url, timeout=90).decode("utf-8", "ignore")
            start, end = txt.find("{"), txt.rfind("}")
            data = json.loads(txt[start : end + 1])
            if data.get("scenes"):
                return data
        except Exception as e:
            log(f"[script] percobaan gagal: {e}")
    # Cadangan templated (versi Shorts: momen manusia / fakta dunia nyata)
    short_topic = topic.strip().rstrip(".")
    return {
        "title": "POV: " + short_topic[:70],
        "scenes": [
            {"narration": f"POV: {short_topic}!", "image": "tired person night city"},
            {"narration": "Capeknya nyata, tapi tetap dijalani—karena hidup memang begitu.", "image": "person walking alone evening"},
            {"narration": "Di tengah capek itu, ada satu hal kecil yang bikin tetap kuat.", "image": "warm family moment home"},
            {"narration": "Kalau ini juga ceritamu, kamu tidak sendirian.", "image": "friends smiling together"},
        ],
    }

# ---------------- 3) VOICEOVER (Edge-TTS -> gTTS -> diam, tidak pernah gagal total) ----------------
def _silent_mp3(text, voice_file):
    dur = max(3.0, len(text.split()) / 2.2)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono",
                    "-t", f"{dur:.1f}", "-c:a", "libmp3lame", voice_file],
                   check=True, capture_output=True, timeout=120)

def voiceover(text, voice_file, voice="id-ID-ArdiNeural"):
    last_err = ""
    # 1) Edge-TTS (suara natural)
    for attempt in range(2):
        try:
            subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, "--text", text,
                            "--write-media", voice_file], check=True, capture_output=True, timeout=180)
            return
        except Exception as e:
            last_err = str(e)[:200]
    log(f"[voiceover] Edge-TTS gagal ({last_err}) -> coba gTTS")
    # 2) gTTS (Google Translate TTS, gratis tanpa key)
    try:
        from gtts import gTTS
        gTTS(text=text, lang="id").save(voice_file)
        return
    except Exception as e:
        log(f"[voiceover] gTTS gagal ({str(e)[:200]}) -> audio diam")
    # 3) Diam (durasi mengikuti panjang narasi) — video tetap jadi, tidak berhenti
    _silent_mp3(text, voice_file)

def audio_duration(path):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return max(2.5, float(r.stdout.strip()))
    except Exception:
        return 5.0

# ---------------- 4) VISUAL: gambar asli vertikal ----------------
# Urutan: Pexels (kalau PEXELS_API_KEY diisi) -> Pollinations -> Openverse (tanpa key, relevan) -> Picsum (acak) -> warna solid.
def _save(url, out_path, timeout=60, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with open(out_path, "wb") as f:
        f.write(urllib.request.urlopen(req, timeout=timeout).read())

def _fetch_pexels(query, out_path, seed):
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        raise RuntimeError("PEXELS_API_KEY kosong")
    api = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode(
        {"query": query, "orientation": "portrait", "per_page": 8, "size": "large"})
    req = urllib.request.Request(api, headers={"Authorization": key, "User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore"))
    photos = data.get("photos") or []
    if not photos:
        raise RuntimeError("Pexels kosong")
    pick = photos[seed % len(photos)]
    src = pick.get("src") or {}
    url = src.get("portrait") or src.get("large2x") or src.get("large")
    if not url:
        raise RuntimeError("Pexels src kosong")
    _save(url, out_path, timeout=90)
    return "pexels"

def _fetch_pollinations(prompt, out_path, seed):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt + ", vertical portrait photo, 9:16")
           + f"?width=720&height=1280&seed={seed}&nologo=true")
    _save(url, out_path, timeout=120)
    return "pollinations"

def _fetch_openverse(query, out_path, seed):
    """Openverse (WordPress/CC images): gratis TANPA API key, hasil pencarian sesuai kata kunci.
    Dipakai kalau PEXELS_API_KEY belum diisi dan Pollinations gagal — tetap relevan sama topik."""
    api = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({
        "q": query, "page_size": 10, "filter_dead": "false", "license_type": "all",
    })
    req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0 AI-Agency/1.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "ignore"))
    results = data.get("results") or []
    if not results:
        raise RuntimeError("Openverse kosong")
    # Utamakan gambar yang cukup besar (minimal 400px), urutkan sesuai seed.
    results = [r for r in results if r.get("url") and (r.get("height") or 0) >= 400] or results
    pick = results[seed % len(results)]
    _save(pick["url"], out_path, timeout=90)
    return "openverse"

def _fetch_picsum(out_path, seed):
    # Foto asli gratis tanpa API key (Unsplash source). Selalu tersedia, tapi acak/tidak sesuai topik.
    _save(f"https://picsum.photos/seed/aiagency{seed}/1080/1920", out_path, timeout=60)
    return "picsum"

def _fetch_solid(out_path, color="0x1e3a8a"):
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                    f"color=c={color}:s={VW}x{VH}:d=1", "-frames:v", "1", out_path],
                   check=True, capture_output=True, timeout=60)
    return "solid"

# ---------------- 4b) ANIMASI 3D Three.js ASLI (headless Chromium via Node) ----------------
# Frame dirender Three.js sungguhan oleh agent/three/render.mjs (karakter yang sama
# persis dengan preview dashboard), lalu digabung ffmpeg. Tidak ada Pillow lagi.
# Kalau Node/renderer tidak tersedia, main() otomatis jatuh ke foto + ken burns.
import shutil as _shutil

THREE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "three")

def render_animation(audio, narration, idx, out_path, seed=100, title="", total_scenes=4):
    """Render satu scene vertikal 1080x1920 berisi karakter Three.js + caption narasi."""
    dur = audio_duration(audio)
    frames_dir = os.path.join(OUT, f"frames{idx}")
    os.makedirs(frames_dir, exist_ok=True)
    for old in os.listdir(frames_dir):
        if old.startswith("f") and old.endswith(".png"):
            os.remove(os.path.join(frames_dir, old))
    node = _shutil.which("node")
    if not node:
        raise RuntimeError("node tidak ditemukan di PATH (renderer Three.js butuh Node)")
    render_js = os.path.join(THREE_DIR, "render.mjs")
    if not os.path.exists(render_js):
        raise RuntimeError(f"renderer tidak ditemukan: {render_js}")
    cmd = [node, render_js,
           "--idx", str(idx), "--seed", str(seed), "--dur", f"{dur:.2f}",
           "--out", frames_dir,
           "--caption", narration,
           "--sceneLabel", f"SCENE {idx + 1}/{total_scenes}",
           "--title", title]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1500,
                       cwd=os.path.dirname(THREE_DIR))
    if r.returncode != 0:
        tail = "\n".join(((r.stderr or "") + (r.stdout or "")).splitlines()[-20:])
        raise RuntimeError(f"renderer Three.js gagal (scene {idx+1}):\n{tail}")
    frames = sorted(f for f in os.listdir(frames_dir) if f.startswith("f") and f.endswith(".png"))
    if len(frames) < 6:
        raise RuntimeError(f"renderer Three.js hanya menghasilkan {len(frames)} frame")
    tmp_video = os.path.join(OUT, f"anim{idx}.mp4")
    run_ffmpeg(["ffmpeg", "-y", "-framerate", "12", "-i", os.path.join(frames_dir, "f%04d.png"),
                "-i", audio, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", tmp_video], f"animasi 3D scene {idx+1}")
    _shutil.copyfile(tmp_video, out_path)
    return out_path


def fetch_image(prompt, out_path, seed):
    """Coba sumber gambar asli satu per satu; terakhir warna solid. Tidak pernah gagal total."""
    errors = []
    for name, fn in (("pexels", lambda: _fetch_pexels(prompt, out_path, seed)),
                     ("pollinations", lambda: _fetch_pollinations(prompt, out_path, seed)),
                     ("openverse", lambda: _fetch_openverse(prompt, out_path, seed)),
                     ("picsum", lambda: _fetch_picsum(out_path, seed))):
        try:
            src = fn()
            log(f"[gambar] scene pakai {src}: {prompt!r}")
            return src
        except Exception as e:
            errors.append(f"{name}: {str(e)[:80]}")
    log("[gambar] semua sumber asli gagal (" + " | ".join(errors) + ") -> warna solid")
    return _fetch_solid(out_path)

# ---------------- 5) RENDER ffmpeg (ken burns + teks narasi) ----------------
def wrap_text(text, width=42):
    return "\n".join(textwrap.wrap(text, width=width))

def run_ffmpeg(cmd, label):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        tail = "\n".join((r.stderr or "").splitlines()[-25:])
        raise RuntimeError(f"ffmpeg gagal di {label}:\n{tail}")

def clean_caption(text):
    """Narasi -> teks aman drawtext, sudah di-wrap per baris pendek."""
    t = (text.replace("'", "’").replace(":", "：").replace("%", " persen ")
             .replace("\\", "").replace("\n", " "))
    return "\n".join(textwrap.wrap(t, width=26)) + "\n"

def render_scene(img, audio, narration, idx, out_path):
    dur = audio_duration(audio)
    txtfile = os.path.join(OUT, f"cap{idx}.txt")
    with open(txtfile, "w", encoding="utf-8") as f:
        f.write(clean_caption(narration))
    # Caption di tengah-bawah (aman dari UI Shorts), font agak besar karena vertikal.
    drawtext = (
        f"drawtext=textfile='{txtfile}':fontcolor=white:fontsize=54:line_spacing=12:"
        f"box=1:boxcolor=black@0.55:boxborderw=22:x=(w-text_w)/2:y=h-520"
    )
    vf = (
        f"scale={VW*2}:{VH*2}:force_original_aspect_ratio=increase,crop={VW*2}:{VH*2},"
        f"zoompan=z='min(zoom+0.0015,1.3)':d={int(dur*30)}:s={VW}x{VH}:fps=30,{drawtext}"
    )
    run_ffmpeg(["ffmpeg", "-y", "-loop", "1", "-i", img, "-i", audio,
                "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", out_path],
               f"render scene {idx+1}")

def concat_scenes(parts, final_mp4):
    listfile = os.path.join(OUT, "concat.txt")
    with open(listfile, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    run_ffmpeg(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile,
                "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", final_mp4],
               "penggabungan scene")

def make_thumbnail(img, title, out_path):
    # Shorts: thumbnail vertikal dari frame pertama (cukup 1080x1920 apa adanya + judul).
    tf = os.path.join(OUT, "thumb_title.txt")
    t = title.replace("'", "’").replace(":", "：").replace("%", " persen ").replace("\\", "")
    with open(tf, "w", encoding="utf-8") as f:
        f.write("\n".join(textwrap.wrap(t, width=20)) + "\n")
    vf = (f"scale={VW}:{VH}:force_original_aspect_ratio=increase,crop={VW}:{VH},"
          f"drawtext=textfile='{tf}':fontcolor=yellow:fontsize=90:line_spacing=14:"
          f"box=1:boxcolor=black@0.6:boxborderw=24:x=(w-text_w)/2:y=180")
    try:
        run_ffmpeg(["ffmpeg", "-y", "-i", img, "-vf", vf, "-frames:v", "1", out_path], "thumbnail")
    except Exception as e:
        log(f"[thumbnail] versi teks gagal ({str(e)[:150]}) -> thumbnail tanpa teks")
        run_ffmpeg(["ffmpeg", "-y", "-i", img, "-vf",
                    f"scale={VW}:{VH}:force_original_aspect_ratio=increase,crop={VW}:{VH}",
                    "-frames:v", "1", out_path], "thumbnail-polosan")

# ---------------- 6) UPLOAD YouTube ----------------
def upload_youtube(mp4, thumb, title, description):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
    )
    yt = build("youtube", "v3", credentials=creds)
    # Shorts dikenali YouTube dari video vertikal <= 60 detik + #Shorts di judul/deskripsi.
    short_title = ("#Shorts " + title)[:100]
    body = {
        "snippet": {
            "title": short_title,
            "description": description[:4800],
            "tags": ["Shorts", "fakta menarik", "kehidupan nyata", "cerita hidup", "relatable", "fakta unik"],
            "categoryId": "28",
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(mp4, mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            log(f"[upload] {int(status.progress() * 100)}%")
    video_id = resp["id"]
    try:
        yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(thumb)).execute()
    except Exception as e:
        log(f"[thumbnail] gagal set: {e}")
    return video_id

# ---------------- 7) EVALUASI: baca statistik, simpan preferensi ----------------
def evaluate(video_id=""):
    if not WORKER_URL:
        return
    try:
        payload = json.dumps({"videoId": video_id}).encode()
        req = urllib.request.Request(WORKER_URL + "/api/agent/evaluate", method="POST", data=payload,
                                       headers={"Content-Type": "application/json", "User-Agent": "agent/1.0"})
        urllib.request.urlopen(req, timeout=30).read()
        log("[evaluasi] tercatat di dashboard")
    except Exception as e:
        log(f"[evaluasi] gagal: {e}")

def ffmpeg_version():
    try:
        r = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=30)
        return (r.stdout or "").splitlines()[0] if r.stdout else "unknown"
    except Exception as e:
        return f"ffmpeg error: {e}"

def drawtext_ok():
    r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, timeout=30)
    return "drawtext" in (r.stdout or "")

# ---------------- MAIN ----------------
def main():
    log("=== AI Agency run dimulai ===")
    log(f"[env] ffmpeg: {ffmpeg_version()} | drawtext={'OK' if drawtext_ok() else 'TIDAK ADA'} | python {sys.version.split()[0]}")
    topic = scout_trends()
    log(f"[scout] topik terpilih: {topic}")
    data = write_script(topic)
    title = data.get("title") or topic
    log(f"[script] judul: {title} ({len(data['scenes'])} scene)")

    scenes = data["scenes"][:MAX_SCENES]
    voice = random.choice(["id-ID-ArdiNeural", "id-ID-GadisNeural"])
    use_animation = os.environ.get("USE_ANIMATION", "1") != "0"  # default: animasi 3D
    parts = []
    total_dur = 0.0
    for i, s in enumerate(scenes):
        img = os.path.join(OUT, f"scene{i}.jpg")
        wav = os.path.join(OUT, f"scene{i}.mp3")
        seg = os.path.join(OUT, f"seg{i}.mp4")
        log(f"[scene {i+1}/{len(scenes)}] {'animasi 3D Three.js' if use_animation else 'gambar asli'} + voiceover…")
        voiceover(s["narration"], wav, voice)
        total_dur += audio_duration(wav)
        rendered = False
        if use_animation:
            try:
                render_animation(wav, s["narration"], i, seg, seed=100 + i, title=title, total_scenes=len(scenes))
                log(f"[animasi] scene {i+1} selesai (Three.js asli, headless Chromium)")
                rendered = True
            except Exception as e:
                log(f"[animasi] gagal ({str(e)[:200]}) -> fallback gambar + ken burns")
        if not rendered:
            fetch_image(s.get("image", "daily life people"), img, seed=100 + i)
            render_scene(img, wav, s["narration"], i, seg)
        parts.append(seg)
    log(f"[durasi] total ±{total_dur:.0f} detik (batas Shorts {SHORT_MAX_SEC})")

    final_mp4 = os.path.join(OUT, "final.mp4")
    concat_scenes(parts, final_mp4)
    thumb = os.path.join(OUT, "thumbnail.jpg")
    if use_animation and os.path.exists(os.path.join(OUT, "frames0", "f0000.png")):
        make_thumbnail(os.path.join(OUT, "frames0", "f0000.png"), title, thumb)
    else:
        make_thumbnail(os.path.join(OUT, "scene0.jpg"), title, thumb)
    log("[render] Shorts 9:16 final.mp4 + thumbnail selesai")

    if DRY_RUN:
        log("[dry-run] selesai tanpa upload.")
        return

    desc = (f"{title}\n\nShorts tentang kehidupan nyata dan fakta menarik dunia — cerita sehari-hari yang relate.\n\n#Shorts #FaktaMenarik #KehidupanNyata #CeritaHidup\n"
            f"Dibuat otomatis pada {datetime.now(timezone.utc).date()}")
    video_id = upload_youtube(final_mp4, thumb, title, desc)
    url = f"https://youtu.be/{video_id}"
    log(f"[upload] LIVE Shorts: {url}")
    evaluate(video_id)
    log("=== AI Agency run selesai ===")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        log("[FATAL] " + traceback.format_exc()[-2900:])
        raise
