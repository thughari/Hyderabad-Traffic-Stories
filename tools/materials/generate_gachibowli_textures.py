"""
generate_gachibowli_textures.py
Generates crisp, realistic PBR texture sets specifically for Gachibowli, Hyderabad:
  - 4 reflective curtain-wall glass IT tower facades (DLF / Mindspace / Financial District)
  - 2 contemporary apartment tower facades (Telecom Nagar / Indira Nagar / Gachibowli high-rises)
  - 1 institutional red-terracotta/cream campus facade (IIIT-Hyderabad / ISB style)
  - 1 bustling ground-floor IT street retail facade (DLF Eat Street / cafes / shops)
  - Precast concrete flyover box-girder texture + Hyderabad Metro pier texture
  - Authentic Gachibowli highway gantry & landmark direction signboards
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "textures" / "gachibowli"
OUT.mkdir(parents=True, exist_ok=True)


def _fbm(size: int, octaves: int = 4, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        f = 2 ** (o + 2)
        g = rng.random((f, f), dtype=np.float32)
        p = Image.fromarray((g * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BICUBIC)
        acc += (np.asarray(p, dtype=np.float32) / 255.0) * amp
        norm += amp
        amp *= 0.5
    return acc / norm


def _load_font(size: int, bold: bool = True):
    for c in [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def _save_pbr(name: str, img: Image.Image, rough: np.ndarray, metal: np.ndarray | None = None):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    img.save(d / "albedo.png")
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8), mode="L").save(d / "roughness.png")
    if metal is not None:
        Image.fromarray(np.clip(metal * 255, 0, 255).astype(np.uint8), mode="L").save(d / "metallic.png")
    print(f"[GACHIBOWLI PBR] {name}")


def build_curtain_wall(name: str, glass_rgb, mullion_rgb, spandrel_rgb, seed: int):
    sz = 512
    rng = np.random.default_rng(seed)
    n = _fbm(sz, 3, seed)
    img = Image.new("RGB", (sz, sz), glass_rgb)
    drw = ImageDraw.Draw(img)
    rgh = np.full((sz, sz), 0.10, dtype=np.float32)
    met = np.full((sz, sz), 0.65, dtype=np.float32)

    floors = 4
    cols = 8
    fh = sz // floors
    cw = sz // cols

    for fi in range(floors):
        y0 = fi * fh
        # Solid aluminum spandrel band hiding concrete floor slab
        sp_h = 34
        drw.rectangle([0, y0, sz, y0 + sp_h], fill=spandrel_rgb)
        rgh[y0:y0 + sp_h, :] = 0.42
        met[y0:y0 + sp_h, :] = 0.35

        # Individual curtain-wall glass panes with realistic sky-reflection & office interior variation
        for ci in range(cols):
            x0 = ci * cw + 3
            x1 = (ci + 1) * cw - 3
            gy0, gy1 = y0 + sp_h + 3, (fi + 1) * fh - 3
            tone = int(rng.integers(-18, 28))
            col = tuple(int(np.clip(glass_rgb[k] + tone + (8 if k == 2 else 0), 18, 235)) for k in range(3))
            drw.rectangle([x0, gy0, x1, gy1], fill=col)

            # Subtle interior blinds / diagonal sky sheen
            if rng.random() > 0.55:
                drw.rectangle([x0 + 4, gy0 + 4, x1 - 4, gy0 + 26], fill=tuple(min(255, c + 28) for c in col))
            if rng.random() > 0.35:
                drw.polygon(
                    [(x0 + 3, gy0 + 3), (x0 + cw // 2, gy0 + 3), (x0 + 14, gy1 - 6), (x0 + 3, gy1 - 6)],
                    fill=tuple(min(255, c + 34) for c in col),
                )

            # Vertical & horizontal aluminum mullions
            drw.rectangle([ci * cw, y0, ci * cw + 3, (fi + 1) * fh], fill=mullion_rgb)
            rgh[y0:(fi + 1) * fh, ci * cw:ci * cw + 3] = 0.38
            met[y0:(fi + 1) * fh, ci * cw:ci * cw + 3] = 0.78

        drw.rectangle([0, y0 + sp_h, sz, y0 + sp_h + 3], fill=mullion_rgb)

    arr = np.asarray(img, dtype=np.float32) * (0.95 + 0.08 * n[..., None])
    _save_pbr(name, Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), rgh, met)


def build_modern_apartment(name: str, wall_rgb, accent_rgb, rail_rgb, seed: int):
    sz = 512
    n = _fbm(sz, 4, seed)
    rng = np.random.default_rng(seed + 19)
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    for k in range(3):
        arr[..., k] = (wall_rgb[k] / 255.0) * (0.94 + 0.08 * n)
    img = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    drw = ImageDraw.Draw(img)
    rgh = np.full((sz, sz), 0.86, dtype=np.float32)

    floors = 4
    cols = 4
    fh = sz // floors
    cw = sz // cols
    for fi in range(floors):
        y0 = fi * fh
        # Clean horizontal floor slab band
        drw.rectangle([0, y0, sz, y0 + 12], fill=accent_rgb)
        for ci in range(cols):
            x0 = ci * cw + 12
            x1 = (ci + 1) * cw - 12
            # Deep shaded balcony recess + glass sliding doors
            drw.rectangle([x0, y0 + 18, x1, y0 + fh - 14], fill=(42, 52, 66))
            rgh[y0 + 18:y0 + fh - 14, x0:x1] = 0.16
            # Subtle sky sheen on sliding glass
            drw.rectangle([x0 + 8, y0 + 22, x0 + 44, y0 + fh - 38], fill=(82, 114, 146))
            # Contemporary balcony glass/metal parapet rail
            ry = y0 + fh - 44
            drw.rectangle([x0 - 4, ry, x1 + 4, ry + 32], fill=rail_rgb)
            drw.line([(x0 - 4, ry), (x1 + 4, ry)], fill=(224, 228, 232), width=3)
            # AC outdoor unit box on alternate balconies
            if rng.random() > 0.65:
                drw.rectangle([x1 - 24, ry - 18, x1 - 4, ry - 2], fill=(214, 214, 210))
                drw.ellipse([x1 - 21, ry - 16, x1 - 9, ry - 4], fill=(70, 74, 78))
    _save_pbr(name, img, rgh)


def build_iiit_campus():
    sz = 512
    n = _fbm(sz, 4, 101)
    # Warm red-terracotta brick & cream concrete modernist campus architecture (IIIT-H / ISB character!)
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    base = (198, 118, 86)
    for k in range(3):
        arr[..., k] = (base[k] / 255.0) * (0.92 + 0.14 * n)
    img = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    drw = ImageDraw.Draw(img)
    rgh = np.full((sz, sz), 0.88, dtype=np.float32)
    for fi in range(3):
        y0 = fi * 170
        drw.rectangle([0, y0, sz, y0 + 20], fill=(230, 224, 208))
        for ci in range(4):
            x0, x1 = ci * 128 + 18, ci * 128 + 110
            drw.rectangle([x0 - 4, y0 + 34, x1 + 4, y0 + 148], fill=(224, 218, 202))
            drw.rectangle([x0, y0 + 40, x1, y0 + 142], fill=(46, 62, 78))
            drw.line([((x0 + x1) // 2, y0 + 40), ((x0 + x1) // 2, y0 + 142)], fill=(192, 188, 178), width=4)
            rgh[y0 + 40:y0 + 142, x0:x1] = 0.18
    _save_pbr("campus_iiit_brick", img, rgh)


def build_retail_strip():
    sz = 512
    img = Image.new("RGB", (sz, sz), (214, 216, 220))
    drw = ImageDraw.Draw(img)
    rgh = np.full((sz, sz), 0.72, dtype=np.float32)
    # Upper 2 floors: sleek corporate retail offices
    for fi in range(2):
        y0 = fi * 155
        drw.rectangle([0, y0 + 135, sz, y0 + 155], fill=(154, 160, 168))
        for ci in range(4):
            x0, x1 = ci * 128 + 12, ci * 128 + 116
            drw.rectangle([x0, y0 + 24, x1, y0 + 128], fill=(46, 76, 108))
            drw.polygon([(x0 + 6, y0 + 28), (x0 + 48, y0 + 28), (x0 + 22, y0 + 120), (x0 + 6, y0 + 120)], fill=(94, 134, 172))
            rgh[y0 + 24:y0 + 128, x0:x1] = 0.12
    # Ground floor: vibrant Gachibowli DLF food street / cafes / glass storefronts
    signs = [((182, 42, 42), "CHAI & CAFE"), ((24, 96, 164), "TECH MART"), ((32, 122, 72), "TIFFINS"), ((212, 134, 24), "BAKERY")]
    f = _load_font(15, True)
    for ci, (sc, txt) in enumerate(signs):
        x0, x1 = ci * 128 + 8, ci * 128 + 120
        drw.rectangle([x0, 326, x1, 366], fill=sc)
        drw.text((x0 + 10, 338), txt, fill=(252, 250, 244), font=f)
        drw.rectangle([x0 + 4, 372, x1 - 4, 502], fill=(48, 52, 58))
        drw.rectangle([x0 + 12, 384, x1 - 12, 456], fill=(226, 206, 168))
        rgh[372:502, x0 + 4:x1 - 4] = 0.18
    _save_pbr("retail_dlf_street", img, rgh)


def build_flyover_concrete():
    sz = 512
    n = _fbm(sz, 5, 303)
    rng = np.random.default_rng(707)
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    arr[..., 0] = 0.68 + 0.12 * n
    arr[..., 1] = 0.68 + 0.11 * n
    arr[..., 2] = 0.66 + 0.10 * n
    # Precast concrete expansion seams + subtle rain weathering streaks
    for sx in (0, 256):
        arr[:, sx:sx + 3, :] *= 0.72
    for sy in range(0, sz, 64):
        arr[sy:sy + 2, :, :] *= 0.88
    noise = rng.normal(0.0, 0.025, (sz, sz, 1))
    arr = np.clip(arr + noise, 0.2, 0.92)
    rgh = np.clip(0.84 + 0.12 * n, 0.65, 0.98)
    _save_pbr("flyover_concrete", Image.fromarray((arr * 255).astype(np.uint8)), rgh)


def build_highway_gantry_signs():
    # Authentic green Indian NH-65 / Gachibowli overhead gantry direction board!
    g = Image.new("RGB", (1024, 256), (18, 108, 62))
    d = ImageDraw.Draw(g)
    d.rectangle([8, 8, 1015, 247], outline=(244, 246, 242), width=8)
    f_big = _load_font(44, True)
    f_sm = _load_font(28, True)
    d.text((44, 34), "GACHIBOWLI JN  ·  DLF CYBER CITY", fill=(252, 252, 250), font=f_big)
    d.line([(40, 104), (984, 104)], fill=(244, 246, 242), width=4)
    d.text((48, 128), "↑  IIIT HYDERABAD · LINGAMPALLY", fill=(250, 224, 88), font=f_sm)
    d.text((48, 178), "→  BIODIVERSITY PARK · RAIDURG METRO", fill=(242, 248, 244), font=f_sm)
    d.text((690, 178), "←  ORR / ISB RD", fill=(242, 248, 244), font=f_sm)
    g.save(OUT / "gachibowli_gantry_sign.png")
    print("[SIGN] Saved gachibowli_gantry_sign.png")


if __name__ == "__main__":
    build_curtain_wall("glass_it_blue",   (58, 108, 158), (186, 194, 202), (42, 74, 108),  11)
    build_curtain_wall("glass_it_teal",   (44, 114, 118), (184, 190, 194), (32, 76, 82),   23)
    build_curtain_wall("glass_it_silver", (84, 96, 110),  (204, 208, 212), (56, 62, 70),   37)
    build_curtain_wall("glass_it_bronze", (124, 108, 86), (176, 166, 152), (82, 70, 56),   53)
    build_modern_apartment("apt_ivory_modern", (232, 228, 218), (192, 186, 176), (138, 164, 186), 67)
    build_modern_apartment("apt_slate_modern", (206, 212, 218), (92, 104, 118),  (148, 172, 192), 83)
    build_iiit_campus()
    build_retail_strip()
    build_flyover_concrete()
    build_highway_gantry_signs()
    print("[OK] Gachibowli modern PBR texture suite complete!")
