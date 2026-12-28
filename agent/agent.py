#!/usr/bin/env python3
"""
AI Agency FULL-AUTO (gratis) — dijalankan GitHub Actions 3x sehari.
Tema video: kehidupan nyata + fakta menarik dunia (TANPA tema AI/teknologi).

Membuat SHORTS YouTube vertikal 9:16 (1080x1920) ANIMASI 2D dengan REMOTION
(agent/video/: karakter SVG 2D + caption karaoke per kata + palet/ekspresi per mood)
dan VOICEOVER natural gratis dari model open-source di Hugging Face:
  chatterbox (grandhigh/Chatterbox-TTS-Indonesian) -> piper (id_ID-news_tts) -> edge-tts -> gTTS -> diam.
Alur: pilih topik -> skrip pendek -> voiceover per mood -> render Remotion 2D -> upload Shorts -> evaluasi.
Fallback foto+ken burns hanya dipakai kalau render Remotion gagal di environment tsb.

Env (GitHub Secrets):
  GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, YT_REFRESH_TOKEN
  (opsional) PEXELS_API_KEY    : hanya untuk fallback foto. Penerbitan key baru lagi pause.
  (opsional) USE_ANIMATION=0   : matikan animasi 2D Remotion, pakai foto asli (default: ON)
  (opsional) TTS_ENGINE=auto|chatterbox|piper|edge : paksa engine voiceover tertentu (default: auto)
  (opsional) WORKER_URL        : URL situs Worker (untuk log + evaluasi)
  (opsional) DRY_RUN=1         : jalankan tanpa upload (untuk tes)
"""

# === FORMAT SHORTS 9:16 ===
VW, VH = 1080, 1920          # resolusi akhir vertikal
MAX_SCENES = 4               # Shorts ringkas: hook + 2 isi + penutup
SHORT_MAX_SEC = 55           # jaga total < 60 detik agar lolos Shorts
import json, math, os, random, shutil, subprocess, sys, textwrap, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone

DRY_RUN = os.environ.get("DRY_RUN", "") == "1"
WORKER_URL = (os.environ.get("WORKER_URL") or "").rstrip("/")
OUT = "out"
os.makedirs(OUT, exist_ok=True)


def strip_emoji(text):
    """Buang emoji/simbol dari teks overlay: font Linux headless tidak punya glyph emoji (jadi kotak)."""
    out = []
    for ch in str(text):
        o = ord(ch)
        if o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0xFE0F, 0x200D):
            continue
        out.append(ch)
    return "".join(out).strip()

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
    "jam 02.13 token listrik bunyi 'ting' — anak kos bangun dalam gelap, saldo tinggal Rp17 ribu, akhirnya beli token Rp10 ribu dan sisanya buat pulsa darurat",
    "tanggal 28 di kos: beras tinggal segenggam, mi instan sisa dua bungkus, tapi di telepon ibu tetap jawab 'aman kok, Bu' sambil nahan lapar",
    "ojol kehujanan demi orderan terakhir jam 11 malam: jaket basah kuyup, HP baterai 4%, di rumah anaknya tertidur menunggu di teras pakai selimut",
    "anak rantau jam 1 pagi: baru saja menangis rindu rumah, lima menit kemudian video call ibu dan ketawa seolah tidak terjadi apa-apa",
    "ibu masak untuk lima orang sejak subuh, semua makan, bagian beliau terakhir — dan yang tersisa cuma tulang ayam, tetap bilang 'enak kok'",
    "gaji masuk tanggal 1: makan enak, traktir teman; tanggal 15 mulai hitung bensin; tanggal 28 saldo cuma cukup isi token dan doa",
    "ayah pensiun bangun jam 05.00 setiap hari, duduk di teras dengan koran lama, pura-pura sibuk supaya tidak terasa sepi sejak berhenti kerja",
    "mahasiswa skripsi revisi ke-7 jam 12 malam: komentar dosen cuma 'tambah referensi', laptop 9%, mata perih, tapi tetap buka jurnal lagi",
    "karyawan lembur sampai jam 23.00: parkiran tinggal motornya sendiri dan satu lampu, di jalan sepi cuma kepikiran besok meeting jam 8 lagi",
    "anak pertama jadi tulang punggung: adik minta uang sekolah, ibu minta obat, dirinya bilang 'tenang, aku sanggup' padahal dompetnya tipis",
    "motor mogok di lampu merah jam pulang kerja: didorong sendirian di belakang antrean mobil, malu iya, tapi tetap dorong sampai pinggir jalan",
    "kasur kos bocor saat hujan deras tengah malam: bantal basah, pagi harinya tetap dipakai tidur siang karena itu satu-satunya kasur yang dimiliki",
    "suami bilang 'sudah makan di luar' padahal belum makan sama sekali — uang pas-pasan itu dijaganya supaya kontrakan tidak kurang bulan ini",
    "nenek penjual sayur keliling jalan kaki sejak jam 05.00 dengan lutut sakit: berhenti jalan berarti tidak ada beras malam ini",
    "pelamar kerja pertama kali ditanya 'bisa kerja di bawah tekanan?' — dalam hati belum terbiasa, di mulut jawabnya mantap: 'bisa, Pak'",
    "token berbunyi, HP lowbat, hujan di luar, dan besok ujian jam 8: tiga-tiganya datang bersamaan, tapi tetap belajar pakai lampu teras kos tetangga",
    "bapak tukang parkir pukul 22.00 masih menunggu satu mobil terakhir: bukan karena uangnya besar, tapi besok beras di rumah harus ada",
    "cewek baru putus: minta ditemani ke warung kopi bukan buat minum, cuma supaya naik motor pulangnya tidak terasa sepi banget",
    "suami-istri muda ribut cuma gara-gara satu hal: siapa yang terakhir cuci piring — padahal dua-duanya capek, dan ujungnya ketawa bareng",
    "grup WhatsApp SMA sepi sebulan penuh, lalu meledak 200 pesan dalam semalam hanya karena satu orang kirim foto lama zaman sekolah",
    "ayah gaptek belajar video call diam-diam selama seminggu hanya supaya nanti tidak malu-maluin saat mau lihat wajah cucunya",
    "penjual kopi langganan hafal pesanan 40 pelanggan tetap, tapi tidak pernah ada yang bertanya: 'Bapak sendiri mau minum apa?'",
    "gurita punya tiga jantung, darah biru, dan dua pertiga otaknya justru berada di lengan-lengannya yang delapan itu",
    "wombat adalah satu-satunya hewan yang kotorannya berbentuk kubus sempurna — dan kubus itu dipakai menandai wilayahnya",
    "pisang secara botani termasuk berry, sedangkan stroberi justru bukan berry — definisi buah ternyata tidak sesederhana di pasar",
    "di Islandia hampir tidak ada nyamuk, karena suhu dingin ekstrem membuat siklus hidup nyamuk tidak pernah selesai",
    "Danau Kelimutu di Flores berubah warna dari hijau ke merah muda dari tahun ke tahun — penyebabnya alga dan aktivitas vulkanik di dasarnya",
    "udang ronggeng memukul mangsanya secepat peluru hingga air di sekitar pukulannya mendidih sesaat, meski ukurannya cuma sejempol kaki",
    "pasir Pantai Pink di Labuan Bajo berwarna pink bukan karena dicat, tapi campuran koral merah yang hancur halus selama ribuan tahun",
    "ayam bisa bermimpi saat tidur seperti manusia, dan mereka mampu mengingat lebih dari 100 wajah manusia dan hewan",
    "Madagaskar adalah negara besar tanpa satu pun lampu lalu lintas — arus di persimpangan besarnya diatur polisi dan kesepakatan antarwarga",
    "satu pohon trembesi dewasa bisa menaungi area hingga 1.000 meter persegi, cukup untuk meneduhkan ratusan orang sekaligus",
    "bumi berputar sedikit lebih lambat dari jutaan tahun lalu: satu hari di zaman dinosaurus hanya sekitar 23 jam",
    "mata manusia bisa membedakan sekitar 10 juta warna, tapi otaknya sering lupa menaruh kunci di tempat yang sama",
    "tulang manusia lebih kuat dari beton dalam ukuran yang sama — tulang seukuran kotak korek api sanggup menahan beban hingga 9 ton",
]

def scout_trends():
    """Selalu dari bank topik terkurasi (spesifik & manusiawi).
    Trending RSS sengaja TIDAK dipakai: judul trending terlalu generik dan bikin video hambar."""
    return random.choice(HUMAN_TOPICS)

# ---------------- 2) SCRIPT ----------------
SCENE_MOODS = ["terkejut", "sedih", "hangat", "lucu"]

def _normalize_scenes(data, topic):
    """Pastikan tiap scene punya mood valid untuk voiceover ekspresif."""
    scenes = data.get("scenes") or []
    for i, sc in enumerate(scenes):
        if isinstance(sc, dict):
            m = str(sc.get("mood", "")).strip().lower()
            if m not in ("terkejut", "sedih", "hangat", "lucu", "semangat", "netral"):
                m = SCENE_MOODS[i % len(SCENE_MOODS)] if i == 0 else SCENE_MOODS[i % len(SCENE_MOODS)]
                # scene 1 selalu terkejut (hook), sisanya bergilir sesuai alur
                sc["mood"] = m
            sc.setdefault("narration", "")
            sc.setdefault("image", "daily life people")
    data["scenes"] = scenes
    return data

def write_script(topic):
    prompt = (
        f"Tulis skrip SHORTS vertikal bahasa Indonesia dari bahan cerita/fakta ini: '{topic}'. "
        f"Tepat {MAX_SCENES} scene. Tiap narration 16-22 kata, total durasi suara sekitar 30-45 detik. "
        "ATURAN KUALITAS (penting): "
        "1) Setiap scene WAJIB berisi detail konkret dari bahan di atas: jam/angka/uang/benda/dialog — jangan mengganti detail itu dengan kalimat generik seperti 'tetap kuat', 'tidak sendirian', 'hidup memang begitu'. DILARANG kalimat generik semacam itu. "
        "2) Alur cerita: scene 1 = hook momen paling spesifik & mengejutkan dari bahan (sebut angkanya/jam-nya); scene 2 = situasi memburuk / detail yang bikin terasa capek-lucu-sedih; scene 3 = momen manusiawi kecil (kalimat yang diucapkan seseorang, atau hal kecil yang dilakukan diam-diam); scene 4 = penutup yang mengembalikan detail di scene 1 (callback) dengan punchline hangat/lucu. "
        "3) Tiap narration = 1-2 kalimat pendek, sudut pandang orang pertama ('aku') atau penonton ikut merasakan ('kamu'), boleh ada dialog singkat dalam tanda kutip. "
        "4) Tiap scene wajib punya field mood: salah satu dari terkejut/sedih/hangat/lucu/semangat. Scene 1 mood=terkejut. "
        "5) DILARANG menyebut AI/teknologi/aplikasi/tools sama sekali. "
        "Balas HANYA JSON valid: "
        '{"title":"...","scenes":[{"narration":"...","mood":"...","image":"..."}]}. '
        "title = judul spesifik tentang momen/fakta ini, sebut detail angkanya (cth: 'Jam 02.13 Token Listrik Bunyi'), boleh emoji. "
        "image = kata kunci foto bahasa Inggris 2-4 kata yang menggambarkan scene itu."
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
                return _normalize_scenes(data, topic)
        except Exception as e:
            log(f"[script] percobaan gagal: {e}")
    # Cadangan templated: pakai clause konkret dari topik, BUKAN slogan generik.
    parts = [p.strip() for p in topic.replace(" — ", ", ").replace(": ", ", ").split(",") if p.strip()]
    def clause(i, fallback):
        return (parts[i] if i < len(parts) else fallback).rstrip(".!")
    short = topic.strip().rstrip(".")
    return _normalize_scenes({
        "title": (parts[0][:60] if parts else short[:60]) + " #shorts",
        "scenes": [
            {"narration": f"Jam itu juga momennya: {clause(0, short)}.", "mood": "terkejut", "image": "person surprised moment"},
            {"narration": f"Lalu makin terasa — {clause(1, 'semuanya datang bersamaan, tidak pakai permisi')}.", "mood": "sedih", "image": "tired person night"},
            {"narration": f"Sampai akhirnya ingat: {clause(2, 'ada satu hal kecil yang bikin tetap jalan')}.", "mood": "hangat", "image": "warm small moment home"},
            {"narration": f"Dan besoknya? {clause(min(3, len(parts)-1), 'cerita yang sama terulang lagi dengan cara lucu')}.", "mood": "lucu", "image": "person smiling tired"},
        ],
    }, topic)

# ---------------- 3) VOICEOVER (lokal natural -> edge-tts -> gTTS -> diam) ----------------
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
TTS_LOCAL = os.path.join(AGENT_DIR, "tts_local.py")
VIDEO_DIR = os.path.join(AGENT_DIR, "video")
TTS_ENGINE = (os.environ.get("TTS_ENGINE") or "auto").strip().lower()
_TTS_ORDER_BASE = ["chatterbox", "piper", "edge"]
_DISABLED_TTS = set()  # engine yang gagal di run ini -> tidak dicoba lagi sampai run selesai
_TTS_TIMEOUT = {"chatterbox": 900, "piper": 240}


def _silent_mp3(text, voice_file):
    dur = max(3.0, len(text.split()) / 2.2)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{dur:.1f}", "-c:a", "libmp3lame", voice_file],
                   check=True, capture_output=True, timeout=120)


# Mood -> parameter Edge-TTS (fallback). Hook lebih cepat & tinggi, sedih lebih lambat & rendah.
VOICE_MOODS = {
    "terkejut": {"rate": "+14%", "pitch": "+5Hz", "volume": "+8%"},
    "sedih":    {"rate": "-10%", "pitch": "-3Hz", "volume": "-4%"},
    "hangat":   {"rate": "-3%",  "pitch": "-1Hz", "volume": "+0%"},
    "lucu":     {"rate": "+10%", "pitch": "+3Hz", "volume": "+6%"},
    "semangat": {"rate": "+8%",  "pitch": "+2Hz", "volume": "+6%"},
    "netral":   {"rate": "+0%",  "pitch": "+0Hz", "volume": "+0%"},
}


def _local_tts(engine, text, wav_path, mood):
    """Jalankan tts_local.py sebagai SUBPROSES terisolasi (timeout per engine)."""
    r = subprocess.run([sys.executable, TTS_LOCAL, "--engine", engine, "--text", text,
                        "--out", wav_path, "--mood", mood],
                       capture_output=True, text=True, timeout=_TTS_TIMEOUT.get(engine, 300))
    if r.returncode != 0:
        tail = "\n".join(((r.stderr or "") + "\n" + (r.stdout or "")).strip().splitlines()[-6:])
        raise RuntimeError(tail or f"exit code {r.returncode}")
    if not os.path.exists(wav_path) or os.path.getsize(wav_path) < 2000:
        raise RuntimeError("file WAV tidak dibuat / kosong")
    return wav_path


def _edge_tts(text, voice_file, voice, mood):
    p = VOICE_MOODS.get(mood, VOICE_MOODS["netral"])
    attempts = [["--rate", p["rate"], "--pitch", p["pitch"], "--volume", p["volume"]], []]
    for extra in attempts:
        for _ in range(2):
            try:
                subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, "--text", text,
                                *extra, "--write-media", voice_file],
                               check=True, capture_output=True, timeout=180)
                if os.path.exists(voice_file) and os.path.getsize(voice_file) > 2000:
                    return True
            except Exception as e:
                log(f"[voiceover] edge-tts gagal: {str(e)[:160]}")
    return False


def voiceover(text, out_base, voice="id-ID-ArdiNeural", mood="netral"):
    """Pilih suara terbaik yang tersedia; SELALU mengembalikan path file audio (.wav/.mp3).

    Urutan (auto): chatterbox (natural, bahasa Indonesia) -> piper (ringan) -> edge-tts -> gTTS -> diam.
    Engine yang gagal dinonaktifkan untuk sisa run supaya scene berikutnya tidak menunggu lama.
    """
    text = (text or "").strip()
    mood = str(mood or "netral").strip().lower()
    if mood not in VOICE_MOODS:
        mood = "netral"
    if TTS_ENGINE == "auto" or TTS_ENGINE not in _TTS_ORDER_BASE:
        order = list(_TTS_ORDER_BASE)
    else:
        order = [TTS_ENGINE] + [e for e in _TTS_ORDER_BASE if e != TTS_ENGINE]

    for eng in order:
        if eng in _DISABLED_TTS:
            continue
        if eng in ("chatterbox", "piper"):
            wav = f"{out_base}.wav"
            try:
                _local_tts(eng, text, wav, mood)
                log(f"[voiceover] pakai {eng} (mood={mood})")
                return wav
            except Exception as e:
                _DISABLED_TTS.add(eng)
                log(f"[voiceover] {eng} gagal -> dinonaktifkan sisa run ({str(e)[:260]})")
        elif eng == "edge":
            mp3 = f"{out_base}.mp3"
            if _edge_tts(text, mp3, voice, mood):
                log(f"[voiceover] pakai edge-tts (mood={mood})")
                return mp3
            _DISABLED_TTS.add("edge")
            log("[voiceover] edge-tts gagal -> lanjut gTTS")

    mp3 = f"{out_base}.mp3"
    try:
        from gtts import gTTS
        gTTS(text=text, lang="id").save(mp3)
        if os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
            log("[voiceover] pakai gTTS")
            return mp3
    except Exception as e:
        log(f"[voiceover] gTTS gagal: {str(e)[:160]}")
    log("[voiceover] semua engine gagal -> audio diam")
    _silent_mp3(text, mp3)
    return mp3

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

# ---------------- 4b) ANIMASI 2D Remotion (1080x1920, 30fps) ----------------
# Seluruh video (semua scene + voiceover per scene + caption karaoke + karakter 2D)
# dirender SEKALI JALAN oleh proyek Remotion di agent/video/. Murni DOM/SVG —
# tanpa WebGL/GPU — jadi tidak ada lagi masalah "0 frame" seperti renderer 3D.
# Kalau Node/Remotion gagal, main() otomatis jatuh ke fallback foto + ken burns.
VIDEO_PUBLIC = os.path.join(VIDEO_DIR, "public")
REMOTION_CLI = os.path.join(VIDEO_DIR, "node_modules", "@remotion", "cli", "remotion-cli.js")


def render_remotion(title, metas, out_path, fps=30):
    """metas: [{'text','mood','audio','frames','label'}] -> render Shorts lengkap ke out_path."""
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node tidak ditemukan di PATH (Remotion butuh Node 18+)")
    if not os.path.exists(REMOTION_CLI):
        raise RuntimeError(f"Remotion belum terpasang: {REMOTION_CLI} tidak ada (jalankan npm ci di agent/video)")

    audio_pub = os.path.join(VIDEO_PUBLIC, "audio")
    if os.path.isdir(audio_pub):
        shutil.rmtree(audio_pub, ignore_errors=True)
    os.makedirs(audio_pub, exist_ok=True)

    scenes_props = []
    for i, m in enumerate(metas):
        src = m["audio"]
        ext = os.path.splitext(src)[1].lower() or ".wav"
        name = f"scene{i}{ext}"
        shutil.copyfile(src, os.path.join(audio_pub, name))
        scenes_props.append({
            "text": m["text"],
            "mood": m["mood"],
            "audio": f"audio/{name}",
            "frames": int(m["frames"]),
            "label": m["label"],
        })

    props_path = os.path.join(OUT, "props.json")
    with open(props_path, "w", encoding="utf-8") as f:
        json.dump({"title": title, "fps": fps, "seed": random.randint(1, 99999), "scenes": scenes_props},
                  f, ensure_ascii=False)

    out_abs = os.path.abspath(out_path)
    if os.path.exists(out_abs):
        os.remove(out_abs)
    total_frames = sum(int(m["frames"]) for m in metas)
    cmd = [node, REMOTION_CLI, "render", "src/index.ts", "Short", out_abs,
           f"--props={os.path.abspath(props_path)}",
           "--codec=h264", "--audio-codec=aac", "--crf=20", "--pixel-format=yuv420p",
           "--concurrency=2", "--log=warn"]
    log(f"[remotion] render {len(scenes_props)} scene, {total_frames} frame @ {fps}fps (~{total_frames / fps:.0f} dtk)…")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, cwd=VIDEO_DIR)
    if r.returncode != 0:
        tail = "\n".join(((r.stderr or "") + "\n" + (r.stdout or "")).strip().splitlines()[-25:])
        raise RuntimeError(f"remotion render gagal (exit {r.returncode}):\n{tail}")
    if not os.path.exists(out_abs) or os.path.getsize(out_abs) < 50_000:
        raise RuntimeError("remotion selesai tapi file video tidak ada / terlalu kecil")
    return out_abs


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
    # Crop 9% bawah dulu (di situlah watermark sumber foto berada), lalu terang/saturasi
    # dinaikkan supaya foto tidak tampil gelap mentah seperti slideshow murahan.
    vf = (
        f"crop=iw:ih*0.91:0:0,"
        f"scale={VW*2}:{VH*2}:force_original_aspect_ratio=increase,crop={VW*2}:{VH*2},"
        f"zoompan=z='min(zoom+0.0015,1.3)':d={int(dur*30)}:s={VW}x{VH}:fps=30,"
        f"eq=brightness=0.07:saturation=1.18:contrast=1.06,{drawtext}"
    )
    run_ffmpeg(["ffmpeg", "-y", "-loop", "1", "-i", img, "-i", audio,
                "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-shortest", out_path],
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
    t = strip_emoji(title).replace("'", "’").replace(":", "：").replace("%", " persen ").replace("\\", "")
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
    log(f"[env] ffmpeg: {ffmpeg_version()} | drawtext={'OK' if drawtext_ok() else 'TIDAK ADA'} | TTS_ENGINE={TTS_ENGINE} | python {sys.version.split()[0]}")
    topic = scout_trends()
    log(f"[scout] topik terpilih: {topic}")
    data = write_script(topic)
    title = data.get("title") or topic
    log(f"[script] judul: {title} ({len(data['scenes'])} scene)")

    scenes = data["scenes"][:MAX_SCENES]
    voice = random.choice(["id-ID-ArdiNeural", "id-ID-GadisNeural"])
    use_animation = os.environ.get("USE_ANIMATION", "1") != "0"  # default: animasi 2D Remotion
    fps = 30
    audio_dir = os.path.join(OUT, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    metas = []
    total_dur = 0.0
    for i, s in enumerate(scenes):
        mood = str(s.get("mood", "netral")).strip().lower()
        log(f"[scene {i+1}/{len(scenes)}] voiceover (mood={mood})…")
        apath = voiceover(s["narration"], os.path.join(audio_dir, f"scene{i}"), voice, mood=mood)
        dur = audio_duration(apath)
        total_dur += dur
        # +0.35 dtk ekor supaya kalimat terakhir tidak terpotong; minimal 1.5 dtk per scene.
        frames = max(45, int(math.ceil((dur + 0.35) * fps)))
        metas.append({"text": s["narration"], "mood": mood, "audio": apath, "frames": frames,
                      "label": f"BAGIAN {i+1}/{len(scenes)}"})
    log(f"[durasi] total ±{total_dur:.0f} detik (batas Shorts {SHORT_MAX_SEC})")
    if total_dur > SHORT_MAX_SEC:
        log(f"[durasi] PERINGATAN: total {total_dur:.1f} dtk melebihi {SHORT_MAX_SEC} dtk (Short tetap <60 dtk)")

    final_mp4 = os.path.join(OUT, "final.mp4")
    rendered = False
    if use_animation:
        try:
            render_remotion(strip_emoji(title), metas, final_mp4, fps=fps)
            log("[animasi] selesai (2D Remotion asli: karakter per mood + caption karaoke)")
            rendered = True
        except Exception as e:
            log(f"[animasi] gagal ({str(e)[:500]}) -> fallback gambar + ken burns")
    if not rendered:
        parts = []
        for i, (s, m) in enumerate(zip(scenes, metas)):
            img = os.path.join(OUT, f"scene{i}.jpg")
            seg = os.path.join(OUT, f"seg{i}.mp4")
            fetch_image(s.get("image", "daily life people"), img, seed=100 + i)
            render_scene(img, m["audio"], s["narration"], i, seg)
            parts.append(seg)
        concat_scenes(parts, final_mp4)
        log("[render] fallback foto + ken burns selesai")

    thumb = os.path.join(OUT, "thumbnail.jpg")
    raw_thumb = os.path.join(OUT, "raw_thumb.jpg")
    try:
        run_ffmpeg(["ffmpeg", "-y", "-ss", "1.2", "-i", final_mp4, "-frames:v", "1", "-q:v", "2", raw_thumb],
                   "ambil frame thumbnail")
        make_thumbnail(raw_thumb, title, thumb)
    except Exception as e:
        log(f"[thumbnail] gagal bikin dari frame ({str(e)[:160]}) -> pakai raw frame apa adanya")
        if os.path.exists(raw_thumb):
            shutil.copyfile(raw_thumb, thumb)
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
