#!/usr/bin/env python3
"""
AI Agency FULL-AUTO (gratis) — dijalankan GitHub Actions tiap hari.
Membuat SHORTS YouTube vertikal 9:16 (1080x1920).
Alur: cari tren -> skrip pendek -> voiceover -> gambar asli -> render 9:16 -> upload Shorts -> evaluasi.

Env (GitHub Secrets):
  GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, YT_REFRESH_TOKEN
  (opsional) PEXELS_API_KEY    : hanya untuk fallback foto. Penerbitan key baru lagi pause.
  (opsional) USE_ANIMATION=0   : matikan animasi 3D, pakai foto asli (default: animasi ON)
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

# ---------------- 1) SCOUT: cari topik lucu kehidupan nyata ----------------
# Prinsip: BUKAN daftar "tools AI terbaik", tapi SITUASI NYATA yang relate + lucu,
# orangnya spesifik (ibu kos, anak SD, ojol, karyawan WFH, netizen jam 2 pagi...).
AI_LIFE_TOPICS = [
    "anak kos jam 11 malam baru ingat besok ada ujian, minta ChatGPT jadi guru les kilat",
    "karyawan WFH minta AI bikinin balasan WA bos yang sopan padahal lagi mager",
    "pacar ngambek, minta AI tuliskan chat minta maaf yang manis dan tidak kaku",
    "ibu-ibu pakai AI buat ubah stok kulkas jadi resep masakan yang enak",
    "bapak ojol pakai AI buat cari alasan sopan nolak orderan yang jauh",
    "mahasiswa minta AI rangkum PDF 100 halaman jadi 5 poin sebelum masuk kelas",
    "netizen jam 2 pagi curhat ke AI soal mantan, dijawabnya malah bikin makin baper",
    "anak SD minta AI bikin PR matematika tapi tetap kelihatan tulisan sendiri",
    "pemula minta AI buatkan caption Instagram biar kelihatan healing padahal di kosan",
    "karyawan minta AI koreksi chat typo ke dosen sebelum dikirim, jantung deg-degan",
    "cowok minta AI kasih opening chat ke gebetan yang tidak cringe",
    "emak-emak tawar-menawar di marketplace dibantu AI, penjual sampai kewalahan",
    "guru pakai AI bikin soal ulangan yang seru, muridnya malah ketagihan",
    "anak kos hemat: AI disuruh atur uang 50 ribu buat seminggu, menunya mie terus",
    "suami minta AI bikinkan puisi buat istri, hasilnya terlalu indah sampai curiga",
    "penjual online minta AI balas komentar julid dengan jawaban kalem dan lucu",
    "orang introvert latihan ngobrol sama AI dulu sebelum ketemu orang baru",
    "ayah gaptek minta AI jelaskan WiFi kenapa lemot padahal baru dibayar",
    "pelajar minta AI jadi lawan debat latihan pidato, kalah mental duluan",
    "netizen minta AI cek apakah mimpinya semalam punya arti penting",
]

def scout_trends():
    """Prioritas: topik kehidupan nyata yang lucu. Trending RSS hanya dipakai kalau temanya nyambung."""
    candidates = []
    for region in ("US", "ID"):
        try:
            xml = http_get(f"https://www.youtube.com/feeds/videos.xml?id=trending&category=28&region={region}")
            root = ET.fromstring(xml)
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("a:entry", ns):
                title = entry.findtext("a:title", default="", namespaces=ns).strip()
                low = title.lower()
                # Lewati judul generik ala "5 tools AI ..." — itu yang bikin topik terasa hambar.
                if "tools ai" in low or "ai tools" in low:
                    continue
                if any(k in low for k in ("ai", "gpt", "chatbot", "llm", "machine learning", "neural")):
                    candidates.append(title)
        except Exception as e:
            log(f"[scout] RSS {region} gagal: {e}")
    # 1 dari 5 kesempatan pakai trending (kalau ada), sisanya topik kehidupan nyata.
    if candidates and random.random() < 0.2:
        return random.choice(candidates)
    return random.choice(AI_LIFE_TOPICS)

# ---------------- 2) SCRIPT ----------------
def write_script(topic):
    prompt = (
        f"Buat skrip SHORTS YouTube vertikal bahasa Indonesia tentang situasi lucu ini: '{topic}'. "
        f"Tepat {MAX_SCENES} scene, tiap narration MAKSIMAL 12 kata (total < 60 detik). "
        "Gaya: ceritanya relate kehidupan sehari-hari, ada hook di scene 1, twist/punchline lucu di akhir. "
        "JANGAN memakai pola judul '5 tools AI ...' atau daftar tool. "
        "Balas HANYA JSON valid: "
        '{"title":"...","scenes":[{"narration":"...","image":"..."}]}. '
        "title = judul lucu & relate (boleh pakai emoji), BUKAN daftar tools. "
        "narration = 1 kalimat pendek per scene. "
        "image = kata kunci pencarian foto bahasa Inggris yang menggambarkan situasinya (2-4 kata, cth: 'student studying night')."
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
    # Cadangan templated (versi Shorts: situasi lucu, bukan daftar tools)
    short_topic = topic.strip().rstrip(".")
    return {
        "title": "POV: " + short_topic[:70],
        "scenes": [
            {"narration": f"POV: {short_topic}!", "image": "surprised person smartphone"},
            {"narration": "Lalu dia minta bantuan AI. Jawabannya... di luar dugaan.", "image": "person laughing phone"},
            {"narration": "AI-nya jawab cepat, kreatif, dan agak ngaco dikit.", "image": "typing laptop night"},
            {"narration": "Follow buat kisah AI kehidupan nyata berikutnya!", "image": "smartphone social media"},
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

# ---------------- 4b) ANIMASI 3D ala Three.js (Python + Pillow, tanpa browser) ----------------
# Kubus wireframe berputar (proyeksi perspektif asli), orb mengorbit, grid lantai bergerak,
# dan partikel melayang. Tidak butuh internet sama sekali -> tidak bisa gagal karena API.
import math as _math
import random as _random

PALETTES = [
    {"bg1": (10, 8, 32), "bg2": (24, 10, 48), "cube": (0, 240, 255), "accent": (255, 0, 200), "grid": (120, 40, 180)},
    {"bg1": (4, 18, 24), "bg2": (8, 36, 44), "cube": (0, 255, 170), "accent": (255, 210, 0), "grid": (20, 120, 110)},
    {"bg1": (26, 8, 20), "bg2": (44, 12, 30), "cube": (255, 170, 0), "accent": (0, 200, 255), "grid": (150, 40, 90)},
    {"bg1": (8, 10, 30), "bg2": (12, 24, 60), "cube": (170, 120, 255), "accent": (0, 255, 200), "grid": (70, 60, 190)},
]


def _rot(p, ax, ay, az):
    x, y, z = p
    cx, sx = _math.cos(ax), _math.sin(ax)
    y, z = y * cx - z * sx, y * sx + z * cx
    cy, sy = _math.cos(ay), _math.sin(ay)
    x, z = x * cy + z * sy, -x * sy + z * cy
    cz, sz = _math.cos(az), _math.sin(az)
    x, y = x * cz - y * sz, x * sz + y * cz
    return (x, y, z)


def _project(p, cx, cy, dist, fov):
    x, y, z = p
    s = fov / (dist - z)
    return (cx + x * s, cy + y * s)


def _lerp(a, b, k):
    return a + (b - a) * k


def _mix(c1, c2, k):
    return tuple(int(_lerp(c1[i], c2[i], k)) for i in range(3))


def _shade(col, f):
    return tuple(max(0, min(255, int(c * f))) for c in col)


def _poly(dr, pts, fill=None, outline=None, width=3):
    if fill:
        dr.polygon(pts, fill=fill)
    if outline:
        dr.line(pts + [pts[0]], fill=outline, width=width)


def _box3d(dr, cx, cy, cz, sx, sy, sz, ax, ay, az, col, fov=1400.0, dist=2600.0, outline=None):
    """Kotak 3D diproyeksikan relatif ke titik tengahnya sendiri (cx, cy) — BUKAN ke pusat layar.
    Bug lama: proyeksi selalu ke pusat frame sehingga isi kotak melompat jauh dari posisi aslinya."""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    raw = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
           (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    faces = [(4, 5, 6, 7), (0, 1, 2, 3), (0, 4, 5, 1), (2, 6, 7, 3), (0, 3, 7, 4), (1, 2, 6, 5)]
    light = [1.0, 0.55, 0.78, 0.85, 0.62, 0.9]
    pts3 = []
    for (x, y, z) in raw:
        rx, ry, rz = _rot((x, y, z), ax, ay, az)
        pts3.append((cx + rx, cy + ry, cz + rz))
    proj = [_project(p, cx, cy, dist, fov) for p in pts3]
    # urutkan wajah dari jauh ke dekat (painter)
    def depth(f):
        return sum(pts3[i][2] for i in f) / 4.0
    for fi, f in enumerate(sorted(faces, key=depth)):
        shade = light[faces.index(f)]
        _poly(dr, [proj[i] for i in f], fill=_shade(col, shade), outline=outline)
    return proj, pts3


def _limb(dr, p1, p2, width, col):
    dr.line([p1, p2], fill=col, width=width)
    r = width // 2
    dr.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=col)
    dr.ellipse([p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r], fill=col)


def draw_sphere(dr, cx, cy, r, col, outline=None):
    """Bola 3D dengan shading radial + highlight (gaya render PNG 3D, bukan lingkaran flat)."""
    steps = 24
    for i in range(steps, 0, -1):
        f = i / steps
        rr = int(r * f)
        shade = 1.06 - 0.5 * f
        dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=_shade(col, shade))
    hx, hy = cx - r * 0.36, cy - r * 0.4
    hr = max(5, int(r * 0.2))
    dr.ellipse([hx - hr, hy - int(hr * 0.7), hx + hr, hy + int(hr * 0.7)], fill=(255, 255, 255))
    if outline:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=outline, width=4)


def draw_character(dr, t, idx, pal, expr="happy"):
    """Karakter gaya render PNG 3D: kepala bola membulat + wajah, badan membulat dengan shading,
    lengan & kaki bersendi. Gerakan tergantung scene:
      scene 1 = melambai + terkejut, scene 2 = jalan/berlari di tempat,
      scene 3 = menunjuk layar/HP, scene 4 = berjoget merayakan.
    Mengembalikan posisi tangan untuk menempel prop (HP/laptop/router)."""
    cx0, gy = VW // 2, int(VH * 0.86)  # ground
    bob = abs(_math.sin(t * 6)) * 26 if idx == 1 else _math.sin(t * 3 + idx) * 12
    sway = _math.sin(t * 2.2 + idx * 1.3) * 0.06
    hip_y = gy - 330 + bob * 0.4
    chest_y = hip_y - 300
    head_cy = chest_y - 210
    # --- kaki (ditekun) ---
    skin = (255, 196, 140)
    pants = (44, 62, 120)
    shoe = (230, 60, 90)
    for sgn, phase in ((-1, 0.0), (1, _math.pi)):
        hip = (cx0 + sgn * 105, hip_y)
        if idx == 1:  # jalan di tempat
            knee = (hip[0] + sgn * 30, hip_y + 150 + _math.sin(t * 7 + phase) * 36)
            foot = (knee[0] + sgn * 55, gy - 8 + (22 if _math.sin(t * 7 + phase) < 0 else 0))
        elif idx == 3:  # joget: kaki dibuka-tutup
            step = _math.sin(t * 8) * 60
            knee = (hip[0] + sgn * (70 + step * 0.4), hip_y + 165)
            foot = (knee[0] + sgn * 60, gy - 6)
        else:
            knee = (hip[0] + sgn * 22, hip_y + 165)
            foot = (knee[0] + sgn * 30, gy - 6)
        _limb(dr, hip, knee, 52, pants)
        _limb(dr, knee, foot, 44, pants)
        # sepatu membulat
        dr.rounded_rectangle([foot[0] - 38, foot[1] - 18, foot[0] + 74, foot[1] + 22], radius=18, fill=shoe)
        dr.ellipse([foot[0] - 30, foot[1] - 24, foot[0] + 30, foot[1] + 8], fill=_shade(shoe, 1.15))
    # --- badan membulat (tumpukan elips bershading, gaya PNG 3D) ---
    shirt = [(0, 200, 255), (255, 170, 0), (140, 220, 90), (255, 90, 180)][idx % 4]
    bx, by = cx0, (hip_y + chest_y) // 2
    for i in range(7):
        k = i / 6.0
        wdt = _math.sin(_math.pi * (0.1 + 0.8 * k)) * 168
        yy = by - 168 + i * 56
        dr.ellipse([bx - wdt, yy - 58, bx + wdt, yy + 58],
                   fill=_shade(shirt, 0.8 + 0.3 * _math.sin(_math.pi * k)))
    dr.ellipse([bx - 168, by - 176, bx + 168, by + 176], outline=(20, 20, 40), width=5)
    dr.arc([bx - 78, chest_y - 8, bx + 78, chest_y + 92], start=20, end=160, fill=_shade(shirt, 0.55), width=6)
    # --- lengan bersendi ---
    # Tangan kanan tergantung scene; tangan kiri pegang prop / ikut gerakan
    sh_y = chest_y + 30
    hands = {}
    for side, sgn in (("L", -1), ("R", 1)):
        sh = (cx0 + sgn * 165, sh_y)
        if side == "R":
            if idx == 0:  # melambai
                el = (sh[0] + 150, sh_y - 120)
                ha = (el[0] + 30 + _math.sin(t * 9) * 55, el[1] - 160)
            elif idx == 1:  # jalan: tangan mengayun
                sw = _math.sin(t * 7) * 80
                el = (sh[0] + sgn * 55, sh_y + 150)
                ha = (el[0] + sw * 0.6, el[1] + 130)
            elif idx == 2:  # menunjuk ke depan/HP
                el = (sh[0] + 120, sh_y + 70)
                ha = (el[0] + 170, el[1] - 40 + _math.sin(t * 5) * 10)
            else:  # joget: kedua tangan ke atas
                el = (sh[0] + 130, sh_y - 110)
                ha = (el[0] + 40, el[1] - 150 + _math.sin(t * 8) * 28)
        else:
            if idx == 3:
                el = (sh[0] - 130, sh_y - 100)
                ha = (el[0] - 30, el[1] - 150 + _math.sin(t * 8 + 1) * 28)
            elif idx == 2:  # pegang HP di depan dada
                el = (sh[0] - 60, sh_y + 160)
                ha = (cx0 - 60, chest_y + 120)
            else:
                el = (sh[0] - 60, sh_y + 150)
                ha = (el[0] - 20, el[1] + 140 + _math.sin(t * 3) * 14)
        _limb(dr, sh, el, 46, shirt)
        _limb(dr, el, ha, 40, skin)
        # tangan membulat (bola kecil bershading)
        draw_sphere(dr, ha[0], ha[1], 33, skin, outline=(120, 70, 30))
        hands[side] = ha
    # --- kepala bola 3D + wajah ---
    tilt = _math.sin(t * 1.7 + idx) * 0.09 + (0.22 if idx == 0 else 0.0)
    nod = _math.sin(t * 2.6) * 0.05
    draw_sphere(dr, cx0, head_cy, 172, skin, outline=(120, 70, 30))
    # wajah di sisi depan (proyeksi wajah: pakai koordinat wajah relatif kepala)
    hx, hy = cx0, head_cy
    eye_y = hy - 20
    # mata
    if expr == "wow":
        for ex in (-62, 62):
            dr.ellipse([hx + ex - 22, eye_y - 26, hx + ex + 22, eye_y + 26], fill=(255, 255, 255), outline=(30, 30, 30), width=4)
            dr.ellipse([hx + ex - 9, eye_y - 9, hx + ex + 9, eye_y + 9], fill=(30, 30, 30))
    elif expr == "dizzy":
        for ex in (-62, 62):
            dr.line([hx + ex - 18, eye_y - 18, hx + ex + 18, eye_y + 18], fill=(30, 30, 30), width=7)
            dr.line([hx + ex - 18, eye_y + 18, hx + ex + 18, eye_y - 18], fill=(30, 30, 30), width=7)
    else:  # happy: mata senyum melengkung
        for ex in (-62, 62):
            dr.arc([hx + ex - 26, eye_y - 20, hx + ex + 26, eye_y + 30], start=180, end=360, fill=(30, 30, 30), width=8)
    # alis
    brow_dy = -52 + (10 if expr == "dizzy" else 0)
    for ex in (-62, 62):
        dr.line([hx + ex - 30, eye_y + brow_dy, hx + ex + 30, eye_y + brow_dy - (8 if expr == "wow" else 0)], fill=(60, 35, 15), width=8)
    # hidung
    dr.polygon([(hx - 10, eye_y + 34), (hx + 14, eye_y + 40), (hx - 4, eye_y + 58)], fill=_shade(skin, 0.82))
    # pipi
    for ex in (-108, 108):
        dr.ellipse([hx + ex - 20, eye_y + 30, hx + ex + 20, eye_y + 58], fill=(255, 140, 140))
    # mulut
    my = eye_y + 72
    if expr == "wow":
        dr.ellipse([hx - 26, my - 16, hx + 26, my + 30], fill=(120, 30, 30), outline=(60, 15, 15), width=3)
    elif expr == "dizzy":
        dr.arc([hx - 34, my - 8, hx + 34, my + 26], start=20, end=160, fill=(30, 30, 30), width=7)
    else:
        dr.arc([hx - 44, my - 26, hx + 44, my + 26], start=15, end=165, fill=(30, 30, 30), width=9)
    # rambut: topi membulat mengikuti bentuk kepala bola
    dr.pieslice([hx - 176, hy - 184, hx + 176, hy + 168], start=180, end=360, fill=(52, 32, 18))
    dr.ellipse([hx - 176, hy - 184, hx + 176, hy - 40], fill=(64, 40, 22))
    dr.rounded_rectangle([hx - 176, hy - 70, hx - 118, hy + 30], radius=24, fill=(52, 32, 18))
    dr.rounded_rectangle([hx + 118, hy - 70, hx + 176, hy + 30], radius=24, fill=(52, 32, 18))
    # leher
    dr.rectangle([hx - 42, hy + 140, hx + 42, hy + 190], fill=_shade(skin, 0.88))
    # bayangan di tanah
    dr.ellipse([cx0 - 230, gy - 6, cx0 + 230, gy + 44], fill=(0, 0, 0))
    return hands


def draw_prop(dr, kind, x, y, t):
    """Props 3D sederhana: HP (scene 3), laptop (scene 2), router WiFi (scene 1/4)."""
    if kind == "phone":
        dr.rounded_rectangle([x - 85, y - 140, x + 85, y + 140], radius=26, fill=(20, 20, 28), outline=(200, 200, 220), width=4)
        dr.rounded_rectangle([x - 66, y - 112, x + 66, y + 96], radius=14, fill=(140, 230, 255))
        dr.text((x - 44, y - 60), "AI", fill=(20, 40, 80))
        for i in range(3):
            yy = y - 20 + i * 34
            dr.rounded_rectangle([x - 50, yy, x + 50 - (i * 18), yy + 16], radius=8, fill=(40, 120, 200))
    elif kind == "laptop":
        _box3d(dr, x, y, 0, 340, 230, 26, -0.35, 0.0, 0.0, (70, 80, 100), outline=(30, 30, 40))
        _box3d(dr, x, y + 150, 60, 360, 24, 240, 0.12, 0.0, 0.0, (50, 56, 74), outline=(30, 30, 40))
    elif kind == "router":
        _box3d(dr, x, y, 0, 320, 90, 200, 0.3, -0.4, 0, (36, 44, 64), outline=(16, 18, 30))
        for i, dx in enumerate((-90, 0, 90)):
            spread = 46 + i * 22 + (10 if i == 1 else 0)
            for k in range(3):
                r = 26 + k * 30 + (_math.sin(t * 4 + k) * 4)
                dr.arc([x + dx - r, y - 190 - r, x + dx + r, y - 190 + r], start=200, end=340,
                       fill=(0, 230, 255) if k % 2 == 0 else (255, 0, 200), width=6)
        for dx in (-120, -40, 40, 120):
            dr.ellipse([x + dx - 10, y - 30, x + dx + 10, y - 10], fill=(0, 255, 170))


EXPRS = ["wow", "happy", "happy", "dizzy"]


def render_animation(audio, narration, idx, out_path, seed=100):
    """Render scene video VERTIKAL berisi KARAKTER 3D bergerak + caption, durasi = audio."""
    from PIL import Image, ImageDraw, ImageFont
    dur = audio_duration(audio)
    frames = max(12, int(dur * 12))  # 12 fps cukup untuk 3D ringan & hemat waktu
    pal = PALETTES[(idx + seed) % len(PALETTES)]
    rng = _random.Random(seed + idx * 77)
    particles = [(rng.uniform(0, VW), rng.uniform(0, VH), rng.uniform(0.6, 2.6), rng.uniform(0.2, 1.2))
                 for _ in range(70)]
    pass  # kubus abstrak lama diganti karakter 3D (draw_character)
    # Caption font
    font = None
    for fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, 58)
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()
    caption_lines = textwrap.wrap(narration, width=24)

    tmp_video = os.path.join(OUT, f"anim{idx}.mp4")
    tmp_dir = os.path.join(OUT, f"frames{idx}")
    os.makedirs(tmp_dir, exist_ok=True)

    for fi in range(frames):
        t = fi / 12.0
        # Gradasi background vertikal
        img = Image.new("RGB", (VW, VH), pal["bg1"])
        dr = ImageDraw.Draw(img)
        for yy in range(0, VH, 16):
            k = yy / VH
            col = tuple(int(pal["bg1"][c] + (pal["bg2"][c] - pal["bg1"][c]) * k) for c in range(3))
            dr.rectangle([0, yy, VW, yy + 16], fill=col)
        # Grid lantai bergerak (efek synthwave): garis horizontal mendekat
        horizon = int(VH * 0.66)
        for gi in range(14):
            prog = ((gi / 14.0) + (t * 0.35) % (1 / 14.0)) % 1.0
            yy = horizon + int((VH - horizon) * (prog ** 1.8))
            dr.line([0, yy, VW, yy], fill=pal["grid"], width=2)
        for gx in range(-6, 7):
            x_far = VW // 2 + gx * 90
            x_near = VW // 2 + gx * 260
            dr.line([x_far, horizon, x_near, VH], fill=pal["grid"], width=2)
        # Partikel melayang naik
        for (px, py, pr, ps) in particles:
            yy = (py - t * 40 * ps) % VH
            dr.ellipse([px - pr, yy - pr, px + pr, yy + pr], fill=(180, 200, 255))
        # ===== KARAKTER 3D BERGERAK (pengganti kubus abstrak) =====
        hands = draw_character(dr, t, idx, pal, expr=EXPRS[idx % 4])
        # Props di tangan sesuai cerita scene (biar nyambung sama narasi)
        if idx == 0:
            draw_prop(dr, "router", VW // 2, int(VH * 0.32), t)
        elif idx == 1:
            lx, ly = hands["R"]
            draw_prop(dr, "laptop", int(lx) + 120, int(ly) + 60, t)
        elif idx == 2:
            hx2, hy2 = hands["L"]
            draw_prop(dr, "phone", int(hx2) - 40, int(hy2) - 60, t)
        else:
            # scene penutup: bintang-bintang perayaan
            for bi in range(5):
                bx = 160 + bi * 190 + _math.sin(t * 3 + bi) * 18
                byy = 240 + (bi % 2) * 130 + _math.cos(t * 2.4 + bi) * 16
                dr.ellipse([bx - 15, byy - 15, bx + 15, byy + 15], fill=pal["accent"])
                dr.ellipse([bx - 6, byy - 6, bx + 6, byy + 6], fill=(255, 255, 255))
        # Caption bawah (di atas kotak gelap)
        if caption_lines:
            lh = 76
            box_h = lh * len(caption_lines) + 36
            by = VH - box_h - 210
            dr.rounded_rectangle([50, by, VW - 50, by + box_h], radius=28, fill=(0, 0, 0))
            ty = by + 18
            for line in caption_lines:
                bbox = dr.textbbox((0, 0), line, font=font)
                tw = bbox[2] - bbox[0]
                dr.text(((VW - tw) // 2, ty), line, fill=(255, 255, 255), font=font)
                ty += lh
        img.save(os.path.join(tmp_dir, f"f{fi:04d}.png"))
        if fi == 6:
            img.save(os.path.join(tmp_dir, "preview.jpg"))

    # Gabung frame + audio -> segmen mp4
    run_ffmpeg(["ffmpeg", "-y", "-framerate", "12", "-i", os.path.join(tmp_dir, "f%04d.png"),
                "-i", audio, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", tmp_video], f"animasi 3D scene {idx+1}")
    # Salin ke output akhir (biar pemanggil tidak beda jalur)
    import shutil
    shutil.copyfile(tmp_video, out_path)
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
            "tags": ["Shorts", "AI", "tools AI", "artificial intelligence", "tutorial AI", "AI gratis"],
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
        log(f"[scene {i+1}/{len(scenes)}] {'animasi 3D' if use_animation else 'gambar asli'} + voiceover…")
        voiceover(s["narration"], wav, voice)
        total_dur += audio_duration(wav)
        rendered = False
        if use_animation:
            try:
                render_animation(wav, s["narration"], i, seg, seed=100 + i)
                log(f"[animasi] scene {i+1} selesai (3D ala Three.js)")
                rendered = True
            except Exception as e:
                log(f"[animasi] gagal ({str(e)[:160]}) -> fallback gambar + ken burns")
        if not rendered:
            fetch_image(s.get("image", "artificial intelligence robot"), img, seed=100 + i)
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

    desc = (f"{title}\n\nShorts otomatis dari AI Agency — tips AI tiap hari.\n\n#Shorts #AI #ArtificialIntelligence #ToolsAI\n"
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
