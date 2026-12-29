"""
generate_meme_voices.py
Generates expressive, natural, comedic Hyderabadi street-meme dialogue voices using
Microsoft neural Indian-accented TTS via `edge-tts`:
  - en-IN-PrabhatNeural, en-IN-NeerjaExpressiveNeural, en-IN-NeerjaNeural
  - hi-IN-MadhurNeural, hi-IN-SwaraNeural
  - te-IN-MohanNeural (authentic Hyderabad Telugu flavor!)
Adds gentle street-broadcast EQ/compression + loudness normalization via ffmpeg and saves
clean Vorbis .ogg files for native Godot 4.8 cross-platform playback.
"""
import asyncio
import json
import subprocess
import tempfile
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[2]
VOICES_DIR = ROOT / "assets" / "audio" / "voices"
MANIFEST_FILE = ROOT / "assets" / "audio" / "audio_manifest.json"

# Punchy, hilarious Hyderabadi street-meme slang (playful, nonviolent, zero hate/slurs!)
MEME_LINES = {
    "start_run": (
        "Chai Wallah", "en-IN-PrabhatNeural", "+6%", "+2Hz",
        "Chalo bawa! Laad Bazaar mein garam garam chai wait kar rahi hai. Full send, no drama!"
    ),
    "restart_run": (
        "Chai Wallah", "en-IN-PrabhatNeural", "+8%", "+3Hz",
        "Arey phir se chalo yaar! Naya kettle, naya josh! Hold my Irani chai!"
    ),
    "bump_indicator": (
        "Auto Driver", "hi-IN-MadhurNeural", "+8%", "+3Hz",
        "Oye bhai, indicator kahan hai?! Shadi mein gift kar diya kya? Dekh ke chala na!"
    ),
    "bump_mirror": (
        "Auto Driver", "te-IN-MohanNeural", "+8%", "+2Hz",
        "Arey ustaad! Side mirror selfie ki konnava enti? Chusi nadupu bhai!"
    ),
    "bump_slow": (
        "Auto Driver", "en-IN-PrabhatNeural", "+8%", "+2Hz",
        "Arey bro, chill! Formula One nahi hai, Charminar hai! Chai gira dega kya?!"
    ),
    "resolve_chai": (
        "Auto Driver", "hi-IN-MadhurNeural", "+4%", "+1Hz",
        "Waah bhai waah! Ekdum kadak Irani chai! Saara gussa gayab, full friendship, no tension!"
    ),
    "resolve_apologize": (
        "Auto Driver", "en-IN-PrabhatNeural", "+2%", "+1Hz",
        "Arre koi baat nahi bawa! Dil se sorry bol diya, ab safe drive karo jaao!"
    ),
    "resolve_wait": (
        "Auto Driver", "hi-IN-MadhurNeural", "-4%", "-2Hz",
        "Haan haan, khade raho aaram se. Next time indicator daalna bhai, samjhe?"
    ),
    "spam_honk": (
        "Crowd", "hi-IN-SwaraNeural", "+10%", "+5Hz",
        "Arey oye DJ! Horn baja baja ke kaan phaad diye yaar! Udte hue jaoge kya?"
    ),
    "yield_thanks": (
        "Pedestrian", "en-IN-NeerjaExpressiveNeural", "+4%", "+2Hz",
        "Arre wah bhai, thank you! Rare specimen in Old City traffic!"
    ),
    "jam_side": (
        "Traffic", "hi-IN-MadhurNeural", "+12%", "+4Hz",
        "Arey mama side de! Subah se khada hoon, biryani thandi ho jayegi!"
    ),
    "deliver_laad": (
        "Laad Bazaar", "en-IN-NeerjaExpressiveNeural", "+6%", "+2Hz",
        "Shukriya bhai! Ekdum kadak chai at Laad Bazaar! Tum toh legend nikle yaar!"
    ),
    "deliver_gulzar": (
        "Gulzar Houz", "en-IN-PrabhatNeural", "+5%", "+2Hz",
        "Kya baat hai ustaad! Gulzar Houz ke saamne garam chai, peak Hyderabad vibes!"
    ),
    "deliver_pathergatti": (
        "Pathergatti", "hi-IN-SwaraNeural", "+5%", "+2Hz",
        "Mashallah! Ekdum solid delivery! Osmania biscuit pakka free hai aaj!"
    ),
    "victory": (
        "Old City", "en-IN-NeerjaExpressiveNeural", "+7%", "+3Hz",
        "Shabash bawa! Full swag delivery complete! Charminar ka real boss!"
    ),
    "timeout": (
        "Chai Wallah", "en-IN-PrabhatNeural", "-2%", "-2Hz",
        "Arey yaar, chai thandi ho gayi! Koi nahi, ek ghoont maaro aur phir try karo!"
    ),
    "pothole_ouch": (
        "Chai Wallah", "te-IN-MohanNeural", "+10%", "+4Hz",
        "Ayyo baap re! Idi pothole ah, leka swimming pool ah?! Back poyindi bhai!"
    ),
}


async def synth_one(key, speaker, voice, rate, pitch, text, tmp: Path):
    mp3_p = tmp / f"{key}.mp3"
    ogg_p = VOICES_DIR / f"{key}.ogg"

    attempts = [
        (voice, rate, pitch),
        (voice, "+0%", "+0Hz"),
        ("en-IN-PrabhatNeural" if "Neerja" not in voice and "Swara" not in voice else "en-IN-NeerjaNeural", "+0%", "+0Hz"),
    ]
    last_err = None
    for idx, (v, r, p) in enumerate(attempts):
        try:
            if idx > 0:
                await asyncio.sleep(1.2 * idx)
            comm = edge_tts.Communicate(text=text, voice=v, rate=r, pitch=p)
            await comm.save(str(mp3_p))
            if mp3_p.exists() and mp3_p.stat().st_size > 1500:
                voice = v
                break
        except Exception as exc:
            last_err = exc
            print(f"  [retry {idx+1}] {key} ({v}) failed: {exc}")
    else:
        raise RuntimeError(f"All attempts failed for {key}: {last_err}")

    # Broadcast-punchy street-comedy EQ + light compression + loudnorm -> Vorbis OGG
    af = (
        "highpass=f=110,"
        "equalizer=f=3200:width_type=q:width=1.2:g=3.0,"
        "acompressor=threshold=-16dB:ratio=3:attack=5:release=60,"
        "loudnorm=I=-15:TP=-1.5:LRA=8"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3_p),
            "-af", af, "-c:a", "libvorbis", "-q:a", "5", str(ogg_p),
        ],
        check=True,
    )
    sz = ogg_p.stat().st_size
    print(f"[MEME VOX] {ogg_p.name:24s} ({sz:>6,} B) | {speaker} ({voice}): {text}")
    return {
        "speaker": speaker,
        "text": text,
        "path": f"res://assets/audio/voices/{key}.ogg",
        "source": f"Neural TTS ({voice}) via edge-tts, ffmpeg-processed Vorbis OGG",
    }


async def main():
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    existing = {}
    if MANIFEST_FILE.exists():
        existing = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))

    voices_out = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for key, (speaker, voice, rate, pitch, text) in MEME_LINES.items():
            voices_out[key] = await synth_one(key, speaker, voice, rate, pitch, text, tmp)
            await asyncio.sleep(0.35)

    existing["voices"] = voices_out
    MANIFEST_FILE.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] Generated {len(voices_out)} expressive Hyderabadi meme voice clips!")


if __name__ == "__main__":
    asyncio.run(main())
