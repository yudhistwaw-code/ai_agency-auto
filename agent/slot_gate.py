#!/usr/bin/env python3
"""
Gerbang slot upload — dipanggil job "cek-slot" di workflow SEBELUM install berat.

Tujuan: bikin jadwal upload tahan-banting. Workflow dipicu cron tiap 20 menit di
jendela upload. Script ini memutuskan satu hal:
  boleh bikin video sekarang, atau lewati karena slot ini SUDAH terupload.

Slot harian = golden time penonton Amerika & Eropa (WIB = UTC+7), masing-masing
punya jendela susulan 4 jam:
  20:00 WIB (13:00 UTC) -> slot 20, jendela 20:00–23:59 WIB  (pagi di US, sore di Eropa)
  01:00 WIB (18:00 UTC) -> slot 01, jendela 01:00–04:59 WIB  (makan siang di US, malam di Eropa)
  05:00 WIB (22:00 UTC) -> slot 05, jendela 05:00–08:59 WIB  (sepulang kerja di US, malam larut di Eropa)
Kalau satu slot ter-drop GitHub, cron berikutnya di jendela yang sama menyusul.
Di luar jendela itu -> lewati.

Anti-dobel: sebelum bikin video, script mengecek daftar upload terbaru channel
YouTube (playlist "uploads" milik channel OAuth). Kalau sudah ada video yang
dipublikasikan sejak awal slot berjalan -> slot sudah selesai -> lewati.
Sumber kebenarannya YouTube itu sendiri, jadi tidak butuh file state / KV.

Output untuk GitHub Actions (GITHUB_OUTPUT):
  should_run=true|false
  slot=<YYYY-MM-DD-HH atau kosong>

Env:
  GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, YT_REFRESH_TOKEN : kredensial OAuth (readonly)
  FORCE=true          : paksa jalan (dipakai tombol Run workflow + centang "force")
  DRY_RUN=1           : tidak upload -> cek dobel dilewati; hanya jalan saat manual
  GITHUB_EVENT_NAME   : diisi otomatis oleh Actions (schedule / workflow_dispatch)
  GATE_NOW            : opsional, ISO datetime untuk uji manual (default: sekarang)
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7))
SLOT_HOURS = (1, 5, 20)   # golden time WIB: 01:00, 05:00, 20:00 (= 18:00, 22:00, 13:00 UTC)
WINDOW_MINUTES = 240      # 4 jam: jendela susulan tiap slot


def set_output(key, value):
    print(f"[gate] {key}={value}", flush=True)
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


def current_slot(now_utc):
    """Slot mana yang sedang berjalan pada waktu `now_utc`? None = di luar jendela."""
    wib = now_utc.astimezone(WIB)
    for h in SLOT_HOURS:
        start = wib.replace(hour=h, minute=0, second=0, microsecond=0)
        end = start + timedelta(minutes=WINDOW_MINUTES)
        if start <= wib < end:
            return {
                "id": f"{start:%Y-%m-%d}-{h:02d}",
                "start_utc": start.astimezone(timezone.utc),
                "end_utc": end.astimezone(timezone.utc),
            }
    return None


def _http_json(url, data=None, headers=None, method=None, timeout=30):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def get_access_token():
    cid = (os.environ.get("GOOGLE_CLIENT_ID") or "").strip()
    cs = (os.environ.get("GOOGLE_CLIENT_SECRET") or "").strip()
    rt = (os.environ.get("YT_REFRESH_TOKEN") or "").strip()
    if not (cid and cs and rt):
        raise RuntimeError("GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET / YT_REFRESH_TOKEN belum lengkap")
    body = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "refresh_token": rt,
        "client_id": cid,
        "client_secret": cs,
    }).encode()
    d = _http_json("https://oauth2.googleapis.com/token", data=body,
                   headers={"Content-Type": "application/x-www-form-urlencoded"})
    tok = d.get("access_token")
    if not tok:
        raise RuntimeError("token Google tidak didapat: " + str(d)[:160])
    return tok


def recent_uploads(token, max_results=10):
    """Ambil upload terbaru channel (scope youtube.readonly) -> [{id, published(UTC)}]."""
    h = {"Authorization": f"Bearer {token}"}
    ch = _http_json(
        "https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true",
        headers=h,
    )
    items = ch.get("items") or []
    if not items:
        raise RuntimeError("channel tidak ditemukan untuk token ini")
    uploads = (items[0].get("contentDetails") or {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads:
        raise RuntimeError("playlist uploads tidak ditemukan")
    pl = _http_json(
        "https://www.googleapis.com/youtube/v3/playlistItems"
        f"?part=snippet,contentDetails&maxResults={int(max_results)}&playlistId={urllib.parse.quote(uploads)}",
        headers=h,
    )
    out = []
    for it in pl.get("items") or []:
        cd = it.get("contentDetails") or {}
        sn = it.get("snippet") or {}
        pub = cd.get("videoPublishedAt") or sn.get("publishedAt")
        if not pub:
            continue
        try:
            when = datetime.fromisoformat(str(pub).replace("Z", "+00:00")).astimezone(timezone.utc)
        except Exception:
            continue
        out.append({"id": str(cd.get("videoId") or ""), "published": when})
    return out


def main():
    now = datetime.now(timezone.utc)
    raw_now = (os.environ.get("GATE_NOW") or "").strip()
    if raw_now:
        now = datetime.fromisoformat(raw_now.replace("Z", "+00:00")).astimezone(timezone.utc)

    wib = now.astimezone(WIB)
    event = (os.environ.get("GITHUB_EVENT_NAME") or "").strip()
    force = (os.environ.get("FORCE") or "").strip().lower() in ("1", "true", "yes", "on")
    dry = (os.environ.get("DRY_RUN") or "").strip() == "1"
    slot = current_slot(now)

    print(f"[gate] sekarang {wib:%Y-%m-%d %H:%M} WIB | event={event or '-'} | slot={slot['id'] if slot else '-'}", flush=True)

    # 1) Paksa jalan (manual + centang force, atau DRY_RUN saat manual)
    if event == "workflow_dispatch" and force:
        print("[gate] mode PAKSA (force) -> lanjut tanpa cek slot", flush=True)
        set_output("slot", slot["id"] if slot else f"{wib:%Y-%m-%d}-manual")
        set_output("should_run", "true")
        return 0
    if dry:
        if event == "workflow_dispatch":
            print("[gate] DRY_RUN manual -> lanjut tanpa upload", flush=True)
            set_output("slot", slot["id"] if slot else f"{wib:%Y-%m-%d}-dryrun")
            set_output("should_run", "true")
        else:
            print("[gate] DRY_RUN aktif -> run terjadwal dilewati (tes hanya lewat Run workflow)", flush=True)
            set_output("slot", "")
            set_output("should_run", "false")
        return 0

    # 2) Di luar jendela upload -> lewati
    if slot is None:
        print("[gate] di luar jendela upload (20:00-24:00 / 01:00-05:00 / 05:00-09:00 WIB) -> lewati", flush=True)
        set_output("slot", "")
        set_output("should_run", "false")
        return 0

    set_output("slot", slot["id"])

    # 3) Cek YouTube: sudah ada upload sejak awal slot ini?
    try:
        uploads = recent_uploads(get_access_token())
    except Exception as e:
        # Tidak bisa memastikan -> lanjut (lebih baik telat/berisiko dobel daripada tidak upload sama sekali).
        print(f"[gate] gagal cek YouTube ({str(e)[:200]}) -> lanjut bikin video", flush=True)
        set_output("should_run", "true")
        return 0

    done = [v for v in uploads if v["published"] >= slot["start_utc"]]
    if done:
        v = max(done, key=lambda x: x["published"])
        print(
            f"[gate] slot {slot['id']} SUDAH terupload jam {v['published'].astimezone(WIB):%H:%M} WIB "
            f"(https://youtu.be/{v['id']}) -> lewati, tidak upload dobel",
            flush=True,
        )
        set_output("should_run", "false")
        return 0

    print(f"[gate] slot {slot['id']} belum ada upload -> lanjut bikin video", flush=True)
    set_output("should_run", "true")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"[gate] error tak terduga: {e} -> lanjut bikin video", flush=True)
        set_output("should_run", "true")
        sys.exit(0)
