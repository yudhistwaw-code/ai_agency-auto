#!/usr/bin/env python3
"""
AI Agency FULL-AUTO (gratis) — dijalankan GitHub Actions tiap hari.
Membuat SHORTS YouTube vertikal 9:16 (1080x1920).
Alur: cari tren -> skrip pendek -> voiceover -> gambar asli -> render 9:16 -> upload Shorts -> evaluasi.

Env (GitHub Secrets):
  GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, YT_REFRESH_TOKEN
  (opsional) PEXELS_API_KEY    : gambar asli gratis (https://www.pexels.com/api/) — tanpa ini pakai Picsum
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
    parts = []
    total_dur = 0.0
    for i, s in enumerate(scenes):
        img = os.path.join(OUT, f"scene{i}.jpg")
        wav = os.path.join(OUT, f"scene{i}.mp3")
        seg = os.path.join(OUT, f"seg{i}.mp4")
        log(f"[scene {i+1}/{len(scenes)}] gambar asli + voiceover…")
        fetch_image(s.get("image", "artificial intelligence robot"), img, seed=100 + i)
        voiceover(s["narration"], wav, voice)
        total_dur += audio_duration(wav)
        render_scene(img, wav, s["narration"], i, seg)
        parts.append(seg)
    log(f"[durasi] total ±{total_dur:.0f} detik (batas Shorts {SHORT_MAX_SEC})")

    final_mp4 = os.path.join(OUT, "final.mp4")
    concat_scenes(parts, final_mp4)
    thumb = os.path.join(OUT, "thumbnail.jpg")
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
