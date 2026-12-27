#!/usr/bin/env python3
"""
AI Agency FULL-AUTO (gratis) — dijalankan GitHub Actions tiap hari.
Alur: cari tren -> skrip -> voiceover -> visual 3D-> render -> upload YouTube -> evaluasi.

Env (GitHub Secrets):
  GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, YT_REFRESH_TOKEN
  (opsional) WORKER_URL        : URL situs Worker (untuk log + evaluasi)
  (opsional) DRY_RUN=1         : jalankan tanpa upload (untuk tes)
"""
import json, os, random, subprocess, sys, textwrap, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone

DRY_RUN = os.environ.get("DRY_RUN", "") == "1"
WORKER_URL = (os.environ.get("WORKER_URL") or "").rstrip("/")
OUT = "out"
os.makedirs(OUT, exist_ok=True)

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

AI_TREND_TERMS = [
    "AI tools", "ChatGPT tips", "AI gratis", "tools AI terbaru", "AI video generator",
    "AI image generator", "prompt AI", "AI untuk bisnis", "AI coding assistant",
    "DeepSeek", "Gemini AI", "Claude AI", "AI agent", "automation AI",
]

def scout_trends():
    candidates = []
    for region in ("US", "ID"):
        try:
            xml = http_get(f"https://www.youtube.com/feeds/videos.xml?id=trending&category=28&region={region}")
            root = ET.fromstring(xml)
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("a:entry", ns):
                title = entry.findtext("a:title", default="", namespaces=ns).strip()
                if any(k.lower() in title.lower() for k in ("ai", "gpt", "chatbot", "llm", "machine learning", "neural")):
                    candidates.append(title)
        except Exception as e:
            log(f"[scout] RSS {region} gagal: {e}")
    pool = candidates + [f"5 tools AI {t} yang wajib dicoba" for t in AI_TREND_TERMS]
    random.shuffle(pool)
    return pool[0] if pool else "tools AI gratis terbaru"

def write_script(topic):
    prompt = (
        f"Tulis skrip video YouTube bahasa Indonesia tentang '{topic}'. "
        "Bagi jadi 5 scene. Balas HANYA JSON valid: "
        '{"title":"...","scenes":[{"narration":"...","image":"..."}]}. '
        "narration = 1-2 kalimat narasi. image = prompt gambar bahasa Inggris."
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
    return {
        "title": topic,
        "scenes": [
            {"narration": f"Halo semua! Hari ini kita bahas {topic}. Simak sampai selesai ya.", "image": "modern AI studio"},
            {"narration": "Pertama, mari kita lihat kenapa topik ini sedang ramai dibicarakan.", "image": "technology trends graph"},
            {"narration": "Berikut langkah praktisnya, satu per satu, supaya kamu bisa langsung coba.", "image": "step by step tutorial"},
            {"narration": "Dan ini hasilnya kalau dilakukan dengan benar — hemat waktu dan efisien.", "image": "successful result screen"},
            {"narration": f"Itu tadi rangkuman {topic}. Kalau bermanfaat, subscribe ya!", "image": "youtube outro"},
        ],
    }

def _silent_mp3(text, voice_file):
    dur = max(3.0, len(text.split()) / 2.2)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{dur:.1f}", "-c:a", "libmp3lame", voice_file],
                   check=True, capture_output=True, timeout=120)

def voiceover(text, voice_file, voice="id-ID-ArdiNeural"):
    last_err = ""
    for attempt in range(2):
        try:
            subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, "--text", text,
                            "--write-media", voice_file], check=True, capture_output=True, timeout=180)
            return
        except Exception as e:
            last_err = str(e)[:200]
    log(f"[voiceover] Edge-TTS gagal ({last_err}) -> coba gTTS")
    try:
        from gtts import gTTS
        gTTS(text=text, lang="id").save(voice_file)
        return
    except Exception as e:
        log(f"[voiceover] gTTS gagal ({str(e)[:200]}) -> audio diam")
    _silent_mp3(text, voice_file)

def audio_duration(path):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return max(2.5, float(r.stdout.strip()))
    except Exception:
        return 5.0

def fetch_image(prompt, out_path, seed):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
           + f"?width=1280&height=720&seed={seed}&nologo=true")
    data = http_get(url, timeout=120)
    with open(out_path, "wb") as f:
        f.write(data)

def wrap_text(text, width=42):
    return "\n".join(textwrap.wrap(text, width=width))

def run_ffmpeg(cmd, label):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        tail = "\n".join((r.stderr or "").splitlines()[-25:])
        raise RuntimeError(f"ffmpeg gagal di {label}:\n{tail}")

def render_scene(img, audio, narration, idx, out_path):
    dur = audio_duration(audio)
    safe = narration.replace("'", "’").replace(":", "：")
    drawtext = (
        f"drawtext=text='{safe}':fontcolor=white:fontsize=34:line_spacing=8:"
        f"box=1:boxcolor=black@0.55:boxborderw=14:x=(w-text_w)/2:y=h-140"
    )
    vf = (
        f"scale=1600:900:force_original_aspect_ratio=increase,crop=1600:900,"
        f"zoompan=z='min(zoom+0.0012,1.25)':d={int(dur*30)}:s=1280x720:fps=30,{drawtext}"
    )
    run_ffmpeg(["ffmpeg", "-y", "-loop", "1", "-i", img, "-i", audio,
                "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a",
                "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", out_path],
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
    t = title.replace("'", "’").replace(":", "：").replace("%", " persen ").replace("\\", "")[:60]
    vf = (f"scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
          f"drawtext=text='{t}':fontcolor=yellow:fontsize=72:"
          f"box=1:boxcolor=black@0.6:boxborderw=18:x=(w-text_w)/2:y=(h-text_h)/2")
    try:
        run_ffmpeg(["ffmpeg", "-y", "-i", img, "-vf", vf, "-frames:v", "1", out_path], "thumbnail")
    except Exception as e:
        log(f"[thumbnail] versi teks gagal ({str(e)[:150]}) -> thumbnail tanpa teks")
        run_ffmpeg(["ffmpeg", "-y", "-i", img, "-vf",
                    "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
                    "-frames:v", "1", out_path], "thumbnail-polosan")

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
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:4800],
            "tags": ["AI", "tools AI", "artificial intelligence", "tutorial AI", "AI gratis"],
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

def evaluate():
    if not WORKER_URL:
        return
    try:
        req = urllib.request.Request(WORKER_URL + "/api/agent/evaluate", method="POST",
                                       data=b"{}", headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=30).read()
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

def main():
    log("=== AI Agency run dimulai ===")
    log(f"[env] ffmpeg: {ffmpeg_version()} | drawtext={'OK' if drawtext_ok() else 'TIDAK ADA'} | python {sys.version.split()[0]}")
    topic = scout_trends()
    log(f"[scout] topik terpilih: {topic}")
    data = write_script(topic)
    title = data.get("title") or topic
    log(f"[script] judul: {title} ({len(data['scenes'])} scene)")

    voice = random.choice(["id-ID-ArdiNeural", "id-ID-GadisNeural"])
    parts = []
    for i, s in enumerate(data["scenes"]):
        img = os.path.join(OUT, f"scene{i}.jpg")
        wav = os.path.join(OUT, f"scene{i}.mp3")
        seg = os.path.join(OUT, f"seg{i}.mp4")
        log(f"[scene {i+1}] gambar + voiceover…")
        try:
            fetch_image(s.get("image", "AI technology"), img, seed=100 + i)
        except Exception as e:
            log(f"[scene {i+1}] gambar gagal ({e}) -> gambar cadangan")
            subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                            "color=c=0x1e3a8a:s=1280x720:d=1", "-frames:v", "1", img],
                           check=True, capture_output=True, timeout=60)
        voiceover(s["narration"], wav, voice)
        render_scene(img, wav, s["narration"], i, seg)
        parts.append(seg)

    final_mp4 = os.path.join(OUT, "final.mp4")
    concat_scenes(parts, final_mp4)
    thumb = os.path.join(OUT, "thumbnail.jpg")
    make_thumbnail(os.path.join(OUT, "scene0.jpg"), title, thumb)
    log("[render] final.mp4 + thumbnail selesai")

    if DRY_RUN:
        log("[dry-run] selesai tanpa upload.")
        return

    desc = (f"{title}\n\nVideo otomatis dari AI Agency.\n\n#AI #ArtificialIntelligence #ToolsAI\n"
            f"Dibuat otomatis pada {datetime.now(timezone.utc).date()}")
    video_id = upload_youtube(final_mp4, thumb, title, desc)
    url = f"https://youtu.be/{video_id}"
    log(f"[upload] LIVE: {url}")
    evaluate()
    log("=== AI Agency run selesai ===")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        log("[FATAL] " + traceback.format_exc()[-2900:])
        raise
