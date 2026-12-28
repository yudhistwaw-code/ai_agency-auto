#!/usr/bin/env python3
"""
TTS lokal (gratis, offline setelah model diunduh) untuk voiceover Shorts bahasa Inggris.

Dijalankan sebagai SUBPROSES oleh agent.py supaya crash / OOM / timeout satu engine
tidak pernah mematikan seluruh run:

    python3 agent/tts_local.py --engine chatterbox --text "..." --out out/audio/scene0.wav --mood terkejut
    python3 agent/tts_local.py --engine piper      --text "..." --out out/audio/scene0.wav --mood lucu

Engine:
  chatterbox : ResembleAI/chatterbox (Apache-2.0), model dasar bahasa Inggris
               -> suara paling natural & ekspresif; punya parameter `exaggeration` (emosi).
  piper      : Piper TTS (OHF-Voice/piper1-gpl) voice en_US-lessac-high
               -> sangat ringan & cepat, kualitas jelas, kurang ekspresif.

Catatan: nama mood (terkejut/sedih/hangat/lucu/semangat/netral) tetap dipakai
sebagai kunci internal supaya cocok dengan tema/karakter Remotion.

Sukses = exit 0 dan file WAV tertulis. Gagal = exit != 0 + pesan error di stderr.
"""
import argparse
import os
import sys
import wave

# Mood -> seberapa berlebihan ekspresi suara (0 = datar, 1 = sangat ekspresif).
CHATTERBOX_EXAGGERATION = {
    "terkejut": 0.90,
    "sedih": 0.40,
    "hangat": 0.50,
    "lucu": 0.80,
    "semangat": 0.85,
    "netral": 0.50,
}
CHATTERBOX_CFG = {
    "terkejut": 0.45,
    "sedih": 0.55,
    "hangat": 0.50,
    "lucu": 0.45,
    "semangat": 0.45,
    "netral": 0.50,
}

# Mood -> panjang/kecepatan bicara Piper (length_scale: >1 lebih lambat).
PIPER_LENGTH = {
    "terkejut": 0.92,
    "sedih": 1.14,
    "hangat": 1.05,
    "lucu": 0.96,
    "semangat": 0.97,
    "netral": 1.00,
}

# Chatterbox: pakai model dasar ResembleAI/chatterbox (bahasa Inggris) apa adanya —
# tidak ada checkpoint fine-tune yang perlu diunduh/dipasang.
PIPER_REPO = "rhasspy/piper-voices"
PIPER_ONNX = "en/en_US/lessac/high/en_US-lessac-high.onnx"
PIPER_CFG = PIPER_ONNX + ".json"


def clean_text(text):
    """Rapikan teks untuk TTS: buang emoji & normalisasi tanda kutip/tanda pisah."""
    text = str(text or "")
    text = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    text = text.replace("—", "-").replace("–", "-").replace("…", "...")
    out = []
    for ch in text:
        o = ord(ch)
        if o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0xFE0F, 0x200D):
            continue
        out.append(ch)
    return " ".join("".join(out).split()).strip()


def _save_wav(wav_tensor, sr, out_path):
    """Simpan tensor [1, N] atau [N] ke WAV. Coba torchaudio lalu soundfile."""
    import numpy as np

    arr = wav_tensor
    try:
        if hasattr(arr, "detach"):
            arr = arr.detach().cpu().numpy()
        arr = np.asarray(arr, dtype="float32").reshape(-1)
    except Exception:
        pass

    last_err = None
    try:
        import torchaudio

        t = wav_tensor.detach().cpu()
        if t.dim() == 1:
            t = t.unsqueeze(0)
        torchaudio.save(out_path, t, int(sr))
        return
    except Exception as e:  # pragma: no cover - tergantung isi environment
        last_err = e
    try:
        import soundfile as sf

        sf.write(out_path, arr, int(sr))
        return
    except Exception as e:
        last_err = e
    raise RuntimeError(f"gagal menyimpan WAV: {last_err}")


def synth_chatterbox(text, out_path, mood):
    import torch

    threads = int(os.environ.get("TTS_THREADS", "0") or "0")
    if threads <= 0:
        threads = max(1, min(8, os.cpu_count() or 4))
    try:
        torch.set_num_threads(threads)
    except Exception:
        pass

    from chatterbox.tts import ChatterboxTTS

    # Model dasar ResembleAI/chatterbox bahasa Inggris (diunduh sekali, lalu di-cache huggingface_hub).
    model = ChatterboxTTS.from_pretrained(device="cpu")

    exag = CHATTERBOX_EXAGGERATION.get(mood, 0.5)
    cfg = CHATTERBOX_CFG.get(mood, 0.5)
    wav = model.generate(text, exaggeration=exag, cfg_weight=cfg, temperature=0.8)
    _save_wav(wav, getattr(model, "sr", 24000), out_path)


def synth_piper(text, out_path, mood):
    try:
        from piper_tts import PiperVoice, SynthesisConfig
    except Exception:
        from piper import PiperVoice, SynthesisConfig  # nama lama (< 1.9.0)

    from huggingface_hub import hf_hub_download

    onnx_path = hf_hub_download(repo_id=PIPER_REPO, filename=PIPER_ONNX)
    hf_hub_download(repo_id=PIPER_REPO, filename=PIPER_CFG)  # .onnx.json diunduh di sebelah onnx

    voice = PiperVoice.load(onnx_path)
    cfg = SynthesisConfig(
        volume=1.0,
        length_scale=PIPER_LENGTH.get(mood, 1.0),
        noise_scale=0.75,
        noise_w_scale=0.9,
        normalize_audio=True,
        sentence_silence=0.25,
    )
    with wave.open(out_path, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file, syn_config=cfg)


def main():
    ap = argparse.ArgumentParser(description="TTS lokal Inggris (chatterbox / piper)")
    ap.add_argument("--engine", required=True, choices=["chatterbox", "piper"])
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mood", default="netral")
    args = ap.parse_args()

    text = clean_text(args.text)
    if not text:
        print("teks kosong", file=sys.stderr)
        return 2
    mood = str(args.mood or "netral").strip().lower()

    out_dir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    if os.path.exists(args.out):
        os.remove(args.out)

    if args.engine == "chatterbox":
        synth_chatterbox(text, args.out, mood)
    else:
        synth_piper(text, args.out, mood)

    if not os.path.exists(args.out) or os.path.getsize(args.out) < 2000:
        print(f"engine {args.engine} tidak menghasilkan audio yang valid", file=sys.stderr)
        return 3
    print(f"OK {args.engine} {os.path.getsize(args.out)} bytes")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        import traceback

        traceback.print_exc()
        print(f"[tts_local] GAGAL: {e}", file=sys.stderr)
        sys.exit(1)
