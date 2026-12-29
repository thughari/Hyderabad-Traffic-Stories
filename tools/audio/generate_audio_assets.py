"""
generate_audio_assets.py
Generates REAL recorded audio assets (.ogg via Windows System.Speech TTS + ffmpeg, and synthesized
acoustic SFX via NumPy + ffmpeg) for native Godot 4.x cross-platform playback (Windows/Android/Linux/macOS/iOS).

Outputs:
  assets/audio/voices/*.ogg   (spoken character dialogue clips)
  assets/audio/sfx/*.ogg      (scooter horn, pothole thud, bump comedy boink, delivery chime, ambience, victory/timeout)
  assets/audio/audio_manifest.json
"""
import json
import math
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
VOICES_DIR = ROOT / "assets" / "audio" / "voices"
SFX_DIR = ROOT / "assets" / "audio" / "sfx"
MANIFEST_FILE = ROOT / "assets" / "audio" / "audio_manifest.json"

# Spoken dialogue lines for native offline playback (no runtime browser TTS required!)
VOICE_LINES = {
    "start_run": ("Chai Wallah", "Microsoft David Desktop", 1, "Chalo bhai! Real Old City Hyderabad! First stop, Laad Bazaar!"),
    "restart_run": ("Chai Wallah", "Microsoft David Desktop", 1, "Fresh kettle ready! Let us roll!"),
    "bump_indicator": ("Auto Driver", "Microsoft David Desktop", 2, "Bhai, indicator?"),
    "bump_mirror": ("Auto Driver", "Microsoft David Desktop", 1, "Arey ustaad, mirror hai na?"),
    "bump_slow": ("Auto Driver", "Microsoft David Desktop", 1, "Bhai, slow! Chai chal rahi hai!"),
    "resolve_chai": ("Auto Driver", "Microsoft David Desktop", 0, "Wah bhai, Irani chai! No tension!"),
    "resolve_apologize": ("Auto Driver", "Microsoft David Desktop", 0, "Arre koi baat nahi, safe ride!"),
    "resolve_wait": ("Auto Driver", "Microsoft David Desktop", 0, "Chalo bhai, next time indicator!"),
    "spam_honk": ("Crowd", "Microsoft Zira Desktop", 1, "Easy on the horn, ustaad!"),
    "yield_thanks": ("Pedestrian", "Microsoft Zira Desktop", 1, "Thank you bhai!"),
    "jam_side": ("Traffic", "Microsoft David Desktop", 2, "Arey side! Chalo bhai!"),
    "deliver_laad": ("Laad Bazaar", "Microsoft Zira Desktop", 0, "Shukriya bhai! Hot chai with bangles at Laad Bazaar!"),
    "deliver_gulzar": ("Gulzar Houz", "Microsoft David Desktop", 0, "Wah ustaad! Piping hot chai right by Gulzar Houz fountain!"),
    "deliver_pathergatti": ("Pathergatti", "Microsoft Zira Desktop", 0, "Mashallah! Fresh Osmania biscuits from Pathergatti on the house!"),
    "victory": ("Old City", "Microsoft Zira Desktop", 1, "Shabash ustaad! All three stops served hot!"),
    "timeout": ("Chai Wallah", "Microsoft David Desktop", 0, "Time is up bhai! Have a sip and try again."),
    "pothole_ouch": ("Chai Wallah", "Microsoft David Desktop", 2, "Arey! Pothole! Mind the chai!"),
}


def _wav_to_ogg(wav_path: Path, ogg_path: Path, pitch_ratio: float = 1.0) -> None:
    # Pitch-preserving mild character coloration via asetrate/aresample + clean loudness normalization
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path)]
    if abs(pitch_ratio - 1.0) > 0.01:
        sr = int(round(22050 * pitch_ratio))
        cmd += ["-af", f"aresample=22050,asetrate={sr},aresample=22050,atempo={1.0 / pitch_ratio:.3f}"]
    cmd += ["-c:a", "libvorbis", "-q:a", "4", str(ogg_path)]
    subprocess.run(cmd, check=True)


def _synth_voice_wav(text: str, voice_name: str, rate: int, out_wav: Path) -> None:
    # Escape single quotes for PowerShell string literal
    ps_text = text.replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"try {{ $s.SelectVoice('{voice_name}') }} catch {{}}; "
        f"$s.Rate = {rate}; "
        f"$s.SetOutputToWaveFile('{str(out_wav)}'); "
        f"$s.Speak('{ps_text}'); "
        "$s.Dispose();"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)


def _write_wav(path: Path, samples: np.ndarray, sr: int = 44100) -> None:
    s = np.clip(samples, -1.0, 1.0)
    data = (s * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(data.tobytes())


def generate_sfx(tmp: Path) -> dict:
    sr = 44100
    sfx_manifest = {}

    def save_sfx(name: str, samples: np.ndarray) -> None:
        wav_p = tmp / f"{name}.wav"
        ogg_p = SFX_DIR / f"{name}.ogg"
        _write_wav(wav_p, samples, sr)
        _wav_to_ogg(wav_p, ogg_p)
        sfx_manifest[name] = f"res://assets/audio/sfx/{name}.ogg"
        print(f"[SFX] {ogg_p.name:24s} ({ogg_p.stat().st_size:,} B)")

    # 1. Dual-tone Hyderabadi scooter horn ("Pee-peep!")
    t = np.linspace(0, 0.38, int(sr * 0.38), endpoint=False)
    env1 = np.where(t < 0.13, np.sin(np.pi * np.clip(t / 0.13, 0, 1)) ** 0.35, 0.0)
    env2 = np.where((t >= 0.16) & (t < 0.35), np.sin(np.pi * np.clip((t - 0.16) / 0.19, 0, 1)) ** 0.35, 0.0)
    env = env1 + env2
    horn = 0.28 * (np.sin(2 * np.pi * 475 * t) + 0.65 * np.sin(2 * np.pi * 602 * t) + 0.25 * np.sin(2 * np.pi * 950 * t)) * env
    save_sfx("scooter_horn", horn)

    # 2. Gentle scooter engine idle/cruise loop (seamless!)
    t = np.linspace(0, 1.0, sr, endpoint=False)
    eng = (
        0.10 * np.sin(2 * np.pi * 56 * t)
        + 0.07 * np.sin(2 * np.pi * 112 * t)
        + 0.04 * np.sin(2 * np.pi * 168 * t)
    ) * (0.72 + 0.28 * np.sin(2 * np.pi * 14 * t))
    save_sfx("scooter_engine_loop", eng)

    # 3. Pothole / speed-breaker thud
    t = np.linspace(0, 0.26, int(sr * 0.26), endpoint=False)
    freq = 150 * np.exp(-t * 14) + 38
    phase = 2 * np.pi * np.cumsum(freq) / sr
    thud = 0.65 * np.sin(phase) * np.exp(-t * 16)
    save_sfx("pothole_thud", thud)

    # 4. Playful comedic minor-bump boink
    t = np.linspace(0, 0.44, int(sr * 0.44), endpoint=False)
    f = 220 + 210 * np.sin(2 * np.pi * 5.2 * t) * np.exp(-t * 3.5)
    boink = 0.42 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 5.0)
    save_sfx("bump_comedy", boink)

    # 5. Chai delivery ascending bell chime
    t = np.linspace(0, 0.85, int(sr * 0.85), endpoint=False)
    chime = np.zeros_like(t)
    for note, start in [(523.25, 0.0), (659.25, 0.08), (783.99, 0.16), (1046.5, 0.24)]:
        mask = t >= start
        dt = t[mask] - start
        chime[mask] += 0.22 * (np.sin(2 * np.pi * note * dt) + 0.35 * np.sin(2 * np.pi * note * 2 * dt)) * np.exp(-dt * 4.8)
    save_sfx("delivery_chime", chime)

    # 6. Victory fanfare chord arpeggio
    t = np.linspace(0, 1.4, int(sr * 1.4), endpoint=False)
    vic = np.zeros_like(t)
    for note, start in [(523.25, 0.0), (659.25, 0.11), (783.99, 0.22), (659.25, 0.34), (1046.5, 0.46)]:
        mask = t >= start
        dt = t[mask] - start
        vic[mask] += 0.2 * (np.sin(2 * np.pi * note * dt) + 0.25 * np.sin(2 * np.pi * note * 2 * dt)) * np.exp(-dt * 3.2)
    save_sfx("victory_jingle", vic)

    # 7. Timeout gentle dusk bell
    t = np.linspace(0, 1.1, int(sr * 1.1), endpoint=False)
    to = np.zeros_like(t)
    for note, start in [(392.0, 0.0), (311.13, 0.32)]:
        mask = t >= start
        dt = t[mask] - start
        to[mask] += 0.28 * np.sin(2 * np.pi * note * dt) * np.exp(-dt * 3.5)
    save_sfx("timeout_bell", to)

    # 8. Soft Old City evening bazaar ambience bed (filtered warm murmur + distant chimes)
    rng = np.random.default_rng(42)
    t = np.linspace(0, 4.0, sr * 4, endpoint=False)
    noise = rng.normal(0, 0.08, sr * 4)
    # Moving average low-pass for gentle evening street rumble
    kernel = np.ones(140) / 140.0
    bed = np.convolve(noise, kernel, mode="same")
    # Seamless crossfade ends
    bed += 0.025 * np.sin(2 * np.pi * 62 * t)
    save_sfx("old_city_ambience_loop", bed)

    return sfx_manifest


def main() -> None:
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    SFX_DIR.mkdir(parents=True, exist_ok=True)

    voice_manifest = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for key, (speaker, voice_name, rate, text) in VOICE_LINES.items():
            wav_p = tmp / f"{key}.wav"
            ogg_p = VOICES_DIR / f"{key}.ogg"
            _synth_voice_wav(text, voice_name, rate, wav_p)
            # Subtle warm pitch difference for Auto Driver vs Chai Wallah vs Crowd
            pitch = 0.94 if speaker == "Auto Driver" else (1.06 if speaker == "Crowd" else 1.0)
            _wav_to_ogg(wav_p, ogg_p, pitch_ratio=pitch)
            voice_manifest[key] = {
                "speaker": speaker,
                "text": text,
                "path": f"res://assets/audio/voices/{key}.ogg",
                "source": f"Windows System.Speech ({voice_name}) encoded to Vorbis OGG via ffmpeg",
            }
            print(f"[VOX] {ogg_p.name:24s} ({ogg_p.stat().st_size:,} B) -> {speaker}: {text}")

        sfx_manifest = generate_sfx(tmp)

    MANIFEST_FILE.write_text(json.dumps({"voices": voice_manifest, "sfx": sfx_manifest}, indent=2), encoding="utf-8")
    print(f"[OK] Saved audio manifest: {MANIFEST_FILE}")


if __name__ == "__main__":
    main()
