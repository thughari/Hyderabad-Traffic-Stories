"""
generate_pbr_textures.py
Generates high-resolution (512–1024px) physically based texture sets (albedo, normal, roughness, ao)
for Blender 5.3.1 and Godot 4.8 under assets/textures/pbr/.

Includes:
  - hyderabad_asphalt       (weathered tarmac, aggregate, tire sheen, hairline cracks)
  - sandstone_pavement      (Old City cobble/slab sidewalk with dusty mortar joints)
  - lime_plaster_charminar  (historic Qutb Shahi lime-plaster stucco with subtle patina)
  - deccan_granite          (Mecca Masjid carved granite block masonry)
  - facade_historic         (warm ochre/cream Old City arched windows, shutters, cornice, roll-down metal shutters)
  - facade_laad_bazaar      (rose/teal/saffron bangle bazaar balconies, ornate shutters, glowing storefronts)
  - facade_residential      (traditional weathered terracotta/mint plaster, grills, balconies, AC vents)
  - facade_modern           (muted concrete/tile Old City commercial frontage with dark glass)
  - bilingual_signs_atlas   (crisp Telugu + Urdu + English Old City shop sign atlas)
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "textures" / "pbr"
SIGNS_DIR = ROOT / "assets" / "textures" / "signs"


def _fbm(size: int, octaves: int = 5, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        freq = 2 ** (o + 2)
        grid = rng.random((freq, freq), dtype=np.float32)
        pil = Image.fromarray((grid * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BICUBIC)
        acc += (np.asarray(pil, dtype=np.float32) / 255.0) * amp
        norm += amp
        amp *= 0.52
    return acc / norm


def _height_to_normal(height: np.ndarray, strength: float = 3.0) -> Image.Image:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    dz = np.ones_like(height)
    length = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-8
    nx = (-dx / length) * 0.5 + 0.5
    ny = (-dy / length) * 0.5 + 0.5
    nz = (dz / length) * 0.5 + 0.5
    rgb = np.stack([nx, ny, nz], axis=-1)
    return Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8), mode="RGB")


def _save_set(name: str, albedo: np.ndarray, height: np.ndarray, rough: np.ndarray, strength: float = 3.2):
    d = OUT_DIR / name
    d.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(albedo * 255, 0, 255).astype(np.uint8), mode="RGB").save(d / "albedo.png")
    _height_to_normal(height, strength).save(d / "normal.png")
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8), mode="L").save(d / "roughness.png")
    ao = np.clip(0.65 + 0.35 * height, 0.0, 1.0)
    Image.fromarray((ao * 255).astype(np.uint8), mode="L").save(d / "ao.png")
    print(f"[PBR] {name:24s} ({albedo.shape[1]}x{albedo.shape[0]} albedo+normal+rough+ao)")


def build_asphalt():
    sz = 512
    n1 = _fbm(sz, 6, 11)
    n2 = _fbm(sz, 4, 23)
    rng = np.random.default_rng(77)
    grit = rng.normal(0.0, 0.06, (sz, sz)).astype(np.float32)

    # Subtle weathered tarmac with dusty shoulder speckles & faint darker tire tracks
    x = np.linspace(0, 1, sz, dtype=np.float32)[None, :]
    tracks = np.exp(-((x - 0.3) / 0.11) ** 2) + np.exp(-((x - 0.7) / 0.11) ** 2)
    h = np.clip(0.45 + 0.30 * n1 + 0.15 * n2 + grit - 0.05 * tracks, 0.0, 1.0)

    base = np.zeros((sz, sz, 3), dtype=np.float32)
    base[..., 0] = 0.21 + 0.09 * n1 + 0.04 * grit - 0.03 * tracks
    base[..., 1] = 0.19 + 0.08 * n1 + 0.03 * grit - 0.03 * tracks
    base[..., 2] = 0.21 + 0.07 * n1 + 0.03 * grit - 0.02 * tracks
    # Warm Old City dust streaks
    dust = np.clip((n2 - 0.62) * 2.2, 0.0, 1.0)[..., None]
    base = base * (1 - 0.35 * dust) + np.array([0.52, 0.41, 0.31]) * (0.35 * dust)
    rough = np.clip(0.86 - 0.18 * tracks + 0.12 * n2, 0.48, 0.98)
    _save_set("hyderabad_asphalt", base, h, rough, strength=4.2)


def build_sandstone_pavement():
    sz = 512
    n = _fbm(sz, 5, 31)
    y, x = np.mgrid[0:sz, 0:sz]
    row = y // 64
    x_off = (x + (row % 2) * 64) % 128
    y_off = y % 64
    mortar = (x_off < 4) | (x_off > 124) | (y_off < 4) | (y_off > 60)

    # Slight per-stone tint variation
    rng = np.random.default_rng(91)
    tile_tint = rng.uniform(0.86, 1.12, (sz // 64 + 1, sz // 128 + 2)).astype(np.float32)
    tx = ((x + (row % 2) * 64) // 128) % (sz // 128 + 2)
    tint = tile_tint[row % tile_tint.shape[0], tx]

    h = np.where(mortar, 0.18, 0.72 + 0.16 * n).astype(np.float32)
    col = np.zeros((sz, sz, 3), dtype=np.float32)
    col[..., 0] = (0.64 + 0.10 * n) * tint
    col[..., 1] = (0.52 + 0.08 * n) * tint
    col[..., 2] = (0.41 + 0.07 * n) * tint
    col[mortar] = [0.32, 0.25, 0.21]
    rough = np.where(mortar, 0.97, 0.78 + 0.14 * n).astype(np.float32)
    _save_set("sandstone_pavement", col, h, rough, strength=5.0)


def build_lime_plaster():
    sz = 512
    n1 = _fbm(sz, 5, 41)
    n2 = _fbm(sz, 4, 59)
    # Subtle trowel swirls & weathered monsoon staining (authentic Charminar Qutb Shahi lime plaster!)
    h = np.clip(0.5 + 0.35 * n1 + 0.15 * n2, 0.0, 1.0)
    col = np.zeros((sz, sz, 3), dtype=np.float32)
    col[..., 0] = 0.80 + 0.09 * n1 - 0.10 * np.clip(n2 - 0.55, 0, 1)
    col[..., 1] = 0.72 + 0.08 * n1 - 0.11 * np.clip(n2 - 0.55, 0, 1)
    col[..., 2] = 0.60 + 0.07 * n1 - 0.10 * np.clip(n2 - 0.55, 0, 1)
    rough = np.clip(0.82 + 0.14 * (1 - n1), 0.68, 0.97)
    _save_set("lime_plaster_charminar", col, h, rough, strength=3.0)


def build_deccan_granite():
    sz = 512
    n1 = _fbm(sz, 6, 71)
    y, x = np.mgrid[0:sz, 0:sz]
    row = y // 48
    xo = (x + (row % 2) * 48) % 96
    yo = y % 48
    joint = (xo < 3) | (xo > 93) | (yo < 3) | (yo > 45)
    h = np.where(joint, 0.2, 0.7 + 0.24 * n1).astype(np.float32)
    col = np.zeros((sz, sz, 3), dtype=np.float32)
    col[..., 0] = 0.50 + 0.14 * n1
    col[..., 1] = 0.44 + 0.12 * n1
    col[..., 2] = 0.38 + 0.10 * n1
    col[joint] = [0.26, 0.22, 0.20]
    rough = np.where(joint, 0.98, 0.82 + 0.12 * n1).astype(np.float32)
    _save_set("deccan_granite", col, h, rough, strength=5.5)


def build_facade(name: str, base_rgb: tuple, trim_rgb: tuple, awning_rgb: tuple, shutter_rgb: tuple, style: str, seed: int):
    sz = 512
    n = _fbm(sz, 5, seed)
    img = Image.new("RGB", (sz, sz))
    dr = ImageDraw.Draw(img)
    h_img = Image.new("L", (sz, sz), 145)
    hdr = ImageDraw.Draw(h_img)
    r_img = Image.new("L", (sz, sz), 218)
    rdr = ImageDraw.Draw(r_img)

    # Base weathered plaster
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    for c in range(3):
        arr[..., c] = np.clip(base_rgb[c] + (n - 0.5) * 0.13, 0.0, 1.0)
    # Subtle rain/monsoon vertical weathering under cornices
    y_grad = np.linspace(0, 1, sz, dtype=np.float32)[:, None]
    stain = np.clip(np.sin(y_grad * np.pi * 6.0) * 0.5 + 0.5, 0.0, 1.0) * (n > 0.58)
    arr -= stain[..., None] * 0.06
    img = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    trim = tuple(int(c * 255) for c in trim_rgb)
    dark_trim = tuple(max(0, int(c * 200)) for c in trim_rgb)
    awn = tuple(int(c * 255) for c in awning_rgb)
    shut = tuple(int(c * 255) for c in shutter_rgb)
    rng = np.random.default_rng(seed + 101)

    # Floor slab cornices (3 stories packed crisply into 512px)
    for cy in (12, 168, 326, 496):
        dr.rectangle([0, cy - 8, sz, cy + 8], fill=trim)
        dr.rectangle([0, cy + 8, sz, cy + 12], fill=dark_trim)
        hdr.rectangle([0, cy - 8, sz, cy + 8], fill=228)
        rdr.rectangle([0, cy - 8, sz, cy + 8], fill=200)

    # Upper 2 floors: recessed arched/wooden-shuttered windows + wrought balcony rail!
    for floor_y in (42, 198):
        for col_i in range(4):
            wx = 20 + col_i * 124
            ww, wh = 76, 98
            lit = rng.random() > 0.36
            # Outer carved stone frame
            dr.rectangle([wx - 8, floor_y - 8, wx + ww + 8, floor_y + wh + 6], fill=trim)
            hdr.rectangle([wx - 8, floor_y - 8, wx + ww + 8, floor_y + wh + 6], fill=215)
            # Window recess
            glass_col = (242, 190, 112) if lit else (42, 34, 48)
            if style in ("historic", "laad"):
                dr.pieslice([wx, floor_y - 4, wx + ww, floor_y + 44], 180, 360, fill=glass_col)
                dr.rectangle([wx, floor_y + 18, wx + ww, floor_y + wh], fill=glass_col)
                hdr.rectangle([wx, floor_y, wx + ww, floor_y + wh], fill=55)
            else:
                dr.rectangle([wx, floor_y, wx + ww, floor_y + wh], fill=glass_col)
                hdr.rectangle([wx, floor_y, wx + ww, floor_y + wh], fill=62)
            # Mullions & low roughness glass
            dr.line([wx + ww // 2, floor_y + 8, wx + ww // 2, floor_y + wh], fill=(48, 34, 34), width=4)
            dr.line([wx, floor_y + wh // 2, wx + ww, floor_y + wh // 2], fill=(48, 34, 34), width=4)
            rdr.rectangle([wx + 3, floor_y + 10, wx + ww - 3, floor_y + wh - 3], fill=58)
            # Side wooden shutters (teal / maroon / wood!)
            for sx in (wx - 16, wx + ww + 2):
                dr.rectangle([sx, floor_y + 14, sx + 14, floor_y + wh], fill=shut, outline=(36, 24, 24))
                hdr.rectangle([sx, floor_y + 14, sx + 14, floor_y + wh], fill=195)
            # Iron grill / balcony ledge on alternate bays
            if style in ("laad", "residential") and (col_i % 2 == 0):
                dr.rectangle([wx - 14, floor_y + wh + 2, wx + ww + 14, floor_y + wh + 14], fill=dark_trim)
                for gx in range(wx - 10, wx + ww + 12, 10):
                    dr.line([gx, floor_y + wh - 22, gx, floor_y + wh + 2], fill=(32, 26, 30), width=2)

    # Ground floor: commercial roll-up corrugated metal shutters + striped awnings + glowing shop bays!
    if style != "residential":
        # Striped canvas awning across frontage
        for ax in range(0, sz, 28):
            dr.rectangle([ax, 336, ax + 28, 368], fill=awn if (ax // 28) % 2 == 0 else (244, 230, 200))
            hdr.rectangle([ax, 336, ax + 28, 368], fill=215)
        for bi in range(3):
            bx = 16 + bi * 166
            bw = 142
            is_open = (bi != 1) or (style == "laad")
            if is_open:
                dr.rectangle([bx, 372, bx + bw, 492], fill=(238, 186, 106), outline=(42, 28, 26), width=5)
                dr.rectangle([bx + 12, 386, bx + bw - 12, 488], fill=(168, 118, 68), outline=(58, 36, 28), width=3)
                hdr.rectangle([bx, 372, bx + bw, 492], fill=50)
                rdr.rectangle([bx, 372, bx + bw, 492], fill=80)
            else:
                # Corrugated metal shop shutter!
                dr.rectangle([bx, 372, bx + bw, 492], fill=(92, 98, 106), outline=(38, 36, 40), width=4)
                for sy in range(378, 490, 8):
                    dr.line([bx + 4, sy, bx + bw - 4, sy], fill=(64, 68, 76), width=2)
                    hdr.line([bx + 4, sy, bx + bw - 4, sy], fill=120, width=2)
                rdr.rectangle([bx, 372, bx + bw, 492], fill=115)
    else:
        for bi in range(3):
            bx = 36 + bi * 162
            dr.rectangle([bx, 368, bx + 84, 492], fill=shut, outline=(36, 24, 24), width=5)
            hdr.rectangle([bx, 368, bx + 84, 492], fill=95)

    albedo = np.asarray(img, dtype=np.float32) / 255.0
    height = np.asarray(h_img, dtype=np.float32) / 255.0
    rough = np.asarray(r_img, dtype=np.float32) / 255.0
    _save_set(name, albedo, height, rough, strength=4.0)


def build_sign_atlas():
    SIGNS_DIR.mkdir(parents=True, exist_ok=True)
    signs = [
        ("ఇరానీ చాయ్ & బేకరీ", "ایرانی چائے · IRANI CHAI", (18, 86, 82), (255, 224, 130)),
        ("గాజుల బజార్", "چوڑی بازار · LAAD BANGLES", (128, 32, 78), (255, 232, 152)),
        ("చార్ బిర్యానీ హౌస్", "بریانی · DUM BIRYANI", (124, 30, 30), (255, 224, 122)),
        ("ఉస్మానియా బేకరీ", "بیکری · OSMANIA BAKERY", (108, 48, 22), (255, 224, 136)),
        ("ముత్యాలు & పట్టు", "موتی · PEARLS & SILK", (30, 56, 108), (255, 228, 148)),
        ("అత్తరు హౌస్", "عطر · ATTAR & OUD", (26, 76, 68), (255, 224, 138)),
        ("హలీమ్ కార్నర్", "حلیم · HALEEM & CHAI", (102, 26, 52), (255, 220, 126)),
        ("పాతబస్తీ కిరాణా", "پرانا شہر · OLD CITY MART", (68, 48, 86), (255, 228, 142)),
    ]
    img = Image.new("RGB", (1024, 1024), (36, 24, 32))
    dr = ImageDraw.Draw(img)
    font_paths = [
        "C:/Windows/Fonts/Nirmala.ttc",
        "C:/Windows/Fonts/NirmalaUI.ttf",
        "C:/Windows/Fonts/seguisb.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    f_big = f_sub = None
    for fp in font_paths:
        if Path(fp).exists():
            try:
                f_big = ImageFont.truetype(fp, 42)
                f_sub = ImageFont.truetype(fp, 28)
                break
            except Exception:
                pass
    if f_big is None:
        f_big = f_sub = ImageFont.load_default()

    cell_w, cell_h = 512, 256
    for i, (t1, t2, bg, fg) in enumerate(signs):
        cx = (i % 2) * cell_w
        cy = (i // 2) * cell_h
        dr.rectangle([cx + 12, cy + 12, cx + cell_w - 12, cy + cell_h - 12], fill=bg, outline=(255, 222, 136), width=8)
        dr.text((cx + cell_w // 2, cy + 92), t1, fill=fg, font=f_big, anchor="mm")
        dr.text((cx + cell_w // 2, cy + 168), t2, fill=(255, 246, 220), font=f_sub, anchor="mm")

    out = SIGNS_DIR / "bilingual_signs_atlas.png"
    img.save(out)
    print(f"[SIGN] Saved Telugu/Urdu/English atlas: {out}")


def main():
    build_asphalt()
    build_sandstone_pavement()
    build_lime_plaster()
    build_deccan_granite()
    build_facade("facade_historic", (0.78, 0.67, 0.54), (0.62, 0.49, 0.36), (0.14, 0.48, 0.46), (0.42, 0.24, 0.16), "historic", 11)
    build_facade("facade_laad_bazaar", (0.76, 0.58, 0.60), (0.64, 0.45, 0.36), (0.72, 0.22, 0.44), (0.16, 0.46, 0.44), "laad", 22)
    build_facade("facade_residential", (0.72, 0.63, 0.55), (0.56, 0.44, 0.35), (0.82, 0.44, 0.22), (0.24, 0.42, 0.52), "residential", 33)
    build_facade("facade_modern", (0.68, 0.69, 0.72), (0.46, 0.48, 0.52), (0.22, 0.36, 0.64), (0.28, 0.32, 0.38), "modern", 44)
    build_sign_atlas()
    print("[OK] Full PBR texture & sign library generated!")


if __name__ == "__main__":
    main()
