"""
generate_world_pbr_textures.py
Generates crisp, physically believable PBR & alpha-cutout botanical textures for Gachibowli's
natural world, street infrastructure, and lived-in rooftops:
  - Alpha-cutout foliage cards (RGBA): neem_leaf_card, raintree_leaf_card, gulmohar_bloom_card,
    palm_frond_card, grass_tuft_card, shrub_card (multi-tone organic leaflets, twigs, natural holes!)
  - Ground/bark/granite PBR sets (albedo, roughness, normal):
    deccan_soil_grass, tree_bark, deccan_granite, weathered_concrete
  - Hyderabad street prop signage: bus_shelter_board.png (TSRTC Gachibowli route board),
    swachh_bin_green.png, swachh_bin_blue.png, billboard_hyderabad.png
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "textures" / "world_v3"
OUT.mkdir(parents=True, exist_ok=True)


def _bold_font(sz: int):
    for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _height_to_normal(h: np.ndarray, strength: float = 2.6) -> Image.Image:
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(dx * dx + dy * dy + nz * nz + 1e-8)
    rgb = np.stack([(-dx * inv_len) * 0.5 + 0.5, (-dy * inv_len) * 0.5 + 0.5, (nz * inv_len) * 0.5 + 0.5], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB")


def _tile_fbm(size: int, seed: int, octaves: int = 5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for o in range(octaves):
        freq = 2 ** (o + 2)
        grid = rng.random((freq, freq), dtype=np.float32)
        tile = np.asarray(Image.fromarray((grid * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
        acc += tile * amp
        norm += amp
        amp *= 0.5
    return acc / norm


def _draw_leaf(d: ImageDraw.ImageDraw, cx, cy, ang, length, width, col):
    ca, sa = math.cos(ang), math.sin(ang)
    nx, ny = -sa, ca
    pts = []
    for k in range(10):
        t = k / 9.0
        # Organic curved lanceolate leaf silhouette
        w = math.sin(t * math.pi) ** 0.72 * width
        pts.append((cx + ca * length * t + nx * w, cy + sa * length * t + ny * w))
    for k in range(9, -1, -1):
        t = k / 9.0
        w = math.sin(t * math.pi) ** 0.72 * width
        pts.append((cx + ca * length * t - nx * w, cy + sa * length * t - ny * w))
    d.polygon(pts, fill=col)


def make_leaf_card(fn: str, seed: int, base_rgb, hi_rgb, twig_rgb, n_twigs: int = 12, leaf_len: int = 44, blooms: bool = False):
    rng = random.Random(seed)
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Organic branching skeleton hidden beneath lush multi-depth canopy leaves
    cx, cy = S * 0.5, S * 0.55
    anchors = []
    for _ in range(n_twigs * 2):
        ang = rng.uniform(0.0, math.tau)
        dist = rng.uniform(25.0, 175.0)
        ex = cx + math.cos(ang) * dist
        ey = cy + math.sin(ang) * dist * 0.88 - 22.0
        if rng.random() < 0.45:
            d.line([(cx, cy + 40), (ex, ey)], fill=twig_rgb + (240,), width=rng.randint(3, 6))
        anchors.append((ex, ey, ang))

    # Layer 1: Deep shaded interior leaves (creates realistic 3D canopy volume!)
    for (ax, ay, base_ang) in anchors:
        for _ in range(14):
            ox = ax + rng.uniform(-52, 52)
            oy = ay + rng.uniform(-44, 44)
            lang = base_ang + rng.uniform(-1.5, 1.5)
            ll = leaf_len * rng.uniform(0.75, 1.35)
            lw = ll * rng.uniform(0.28, 0.44)
            shade = rng.uniform(0.58, 0.82)
            col = (int(base_rgb[0] * shade), int(base_rgb[1] * shade), int(base_rgb[2] * shade), 255)
            _draw_leaf(d, ox, oy, lang, ll, lw, col)

    # Layer 2: Sun-kissed mid & outer leaves
    for (ax, ay, base_ang) in anchors:
        for _ in range(11):
            ox = ax + rng.uniform(-48, 48)
            oy = ay + rng.uniform(-42, 42)
            lang = base_ang + rng.uniform(-1.6, 1.6)
            ll = leaf_len * rng.uniform(0.68, 1.25)
            lw = ll * rng.uniform(0.26, 0.40)
            mix = rng.uniform(0.15, 0.96)
            col = (
                int(base_rgb[0] * (1 - mix) + hi_rgb[0] * mix),
                int(base_rgb[1] * (1 - mix) + hi_rgb[1] * mix),
                int(base_rgb[2] * (1 - mix) + hi_rgb[2] * mix),
                255,
            )
            _draw_leaf(d, ox, oy, lang, ll, lw, col)

    # Organic 5-petal Gulmohar blossom sprays (never red polka-dots!)
    if blooms:
        for (ax, ay, _) in anchors[::2]:
            for _ in range(rng.randint(3, 6)):
                bx = ax + rng.uniform(-38, 38)
                by = ay + rng.uniform(-38, 38)
                for p in range(5):
                    pa = p * (math.tau / 5.0) + rng.uniform(-0.18, 0.18)
                    fc = (rng.randint(206, 244), rng.randint(52, 86), rng.randint(22, 40), 255)
                    _draw_leaf(d, bx, by, pa, rng.uniform(13, 21), rng.uniform(5.5, 8.5), fc)
                d.ellipse([bx - 3, by - 3, bx + 3, by + 3], fill=(246, 206, 62, 255))

    img.save(OUT / fn)


def make_palm_frond():
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(901)
    # Curved central rachis running bottom-to-top
    pts = [(S * 0.5 + math.sin(t * 1.4) * 14, S - 12 - t * (S - 28)) for t in np.linspace(0, 1, 24)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=(96, 114, 42, 255), width=max(3, 10 - int(i * 0.3)))
    for i in range(2, len(pts)):
        px, py = pts[i]
        t = i / len(pts)
        span = 195 * math.sin(t * math.pi * 0.92 + 0.12)
        for side in (-1, 1):
            ang = (-math.pi * 0.5) + side * (1.12 - t * 0.45) + rng.uniform(-0.08, 0.08)
            ex = px + math.cos(ang) * span
            ey = py + math.sin(ang) * span + t * 18
            col = (rng.randint(44, 78), rng.randint(96, 138), rng.randint(28, 48), 255)
            d.polygon([(px, py - 4), (px + (ex - px) * 0.5, py + (ey - py) * 0.5 + 8), (ex, ey), (px + (ex - px) * 0.5, py + (ey - py) * 0.5 - 6)], fill=col)
    img.save(OUT / "palm_frond_card.png")


def make_grass_tuft():
    rng = random.Random(42)
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(95):
        bx = rng.uniform(36, S - 36)
        by = S - 4
        h = rng.uniform(160, 440)
        lean = rng.uniform(-75, 75)
        w = rng.uniform(5, 13)
        dry = rng.random() < 0.28
        if dry:
            col = (rng.randint(132, 168), rng.randint(126, 148), rng.randint(58, 76), 255)
        else:
            col = (rng.randint(58, 96), rng.randint(102, 146), rng.randint(36, 56), 255)
        tip = (bx + lean, by - h)
        mid = (bx + lean * 0.42, by - h * 0.55)
        d.polygon([(bx - w * 0.5, by), (mid[0] - w * 0.25, mid[1]), tip, (mid[0] + w * 0.25, mid[1]), (bx + w * 0.5, by)], fill=col)
    # Subtle tiny roadside wildflowers
    for _ in range(6):
        fx = rng.uniform(70, S - 70); fy = rng.uniform(90, 290)
        d.ellipse([fx - 7, fy - 7, fx + 7, fy + 7], fill=(248, 224, 108, 255))
    img.save(OUT / "grass_tuft_card.png")


def make_pbr_surfaces():
    # 1. Deccan Plateau soil + dry patchy grass + gravel!
    S = 512
    n1 = _tile_fbm(S, 11, 6)
    n2 = _tile_fbm(S, 23, 5)
    n3 = _tile_fbm(S, 37, 4)
    # Warm red-brown Telangana earth + muted olive grass + pale pebble flecks
    earth = np.array([0.46, 0.36, 0.25], dtype=np.float32)
    dry_g = np.array([0.42, 0.45, 0.24], dtype=np.float32)
    lush_g = np.array([0.24, 0.37, 0.17], dtype=np.float32)
    stone = np.array([0.56, 0.54, 0.49], dtype=np.float32)

    grass_mask = np.clip((n1 - 0.34) * 2.8, 0.0, 1.0)[..., None]
    lush_mask = np.clip((n2 - 0.48) * 3.0, 0.0, 1.0)[..., None]
    pebble_mask = np.clip((n3 - 0.72) * 5.0, 0.0, 1.0)[..., None]
    g_col = dry_g * (1 - lush_mask) + lush_g * lush_mask
    alb = earth * (1 - grass_mask) + g_col * grass_mask
    alb = alb * (1 - pebble_mask * 0.65) + stone * (pebble_mask * 0.65)
    # Fine micro-grit
    rng = np.random.default_rng(7)
    alb += rng.normal(0.0, 0.025, alb.shape).astype(np.float32)
    Image.fromarray(np.clip(alb * 255, 0, 255).astype(np.uint8)).save(OUT / "deccan_ground_albedo.png")
    rough = np.clip(0.84 + (1 - grass_mask[..., 0]) * 0.12 - pebble_mask[..., 0] * 0.12, 0.62, 0.98)
    Image.fromarray((rough * 255).astype(np.uint8)).save(OUT / "deccan_ground_roughness.png")
    _height_to_normal(n1 * 0.5 + n2 * 0.3 + n3 * 0.2, 3.8).save(OUT / "deccan_ground_normal.png")

    # 2. Rough furrowed tropical tree bark
    b1 = _tile_fbm(S, 55, 5)
    y_idx = np.linspace(0, 1, S, endpoint=False)[:, None]
    x_idx = np.linspace(0, 1, S, endpoint=False)[None, :]
    furrow = 0.5 + 0.5 * np.sin((x_idx * 34.0 + b1 * 2.8) * math.tau)
    bh = furrow * 0.65 + b1 * 0.35
    b_alb = np.stack([0.24 + bh * 0.16, 0.18 + bh * 0.12, 0.13 + bh * 0.08], axis=-1)
    Image.fromarray(np.clip(b_alb * 255, 0, 255).astype(np.uint8)).save(OUT / "bark_albedo.png")
    _height_to_normal(bh, 4.5).save(OUT / "bark_normal.png")

    # 3. Sculpted Gachibowli Deccan Granite Boulder PBR (warm speckled pink-grey granite + lichen!)
    g1 = _tile_fbm(S, 77, 6)
    g2 = _tile_fbm(S, 89, 5)
    speck = rng.random((S, S))
    gran = np.stack([0.52 + g1 * 0.18, 0.49 + g1 * 0.16, 0.46 + g1 * 0.15], axis=-1)
    dark_m = (speck < 0.14)[..., None]
    gran = np.where(dark_m, gran * 0.68, gran)
    lichen = np.clip((g2 - 0.68) * 3.8, 0.0, 1.0)[..., None]
    gran = gran * (1 - lichen * 0.35) + np.array([0.46, 0.49, 0.33]) * (lichen * 0.35)
    Image.fromarray(np.clip(gran * 255, 0, 255).astype(np.uint8)).save(OUT / "deccan_granite_albedo.png")
    _height_to_normal(g1 * 0.7 + g2 * 0.3, 4.2).save(OUT / "deccan_granite_normal.png")


def make_street_signage():
    # Authentic TSRTC blue-and-white bus shelter board
    img = Image.new("RGB", (512, 160), (14, 72, 146))
    d = ImageDraw.Draw(img)
    d.rectangle([6, 6, 505, 153], outline=(245, 248, 252), width=5)
    d.rectangle([6, 6, 505, 48], fill=(224, 152, 22))
    d.text((22, 12), "TSRTC  ·  BUS SHELTER", font=_bold_font(26), fill=(18, 24, 34))
    d.text((24, 62), "GACHIBOWLI  →  HITEC CITY", font=_bold_font(28), fill=(255, 255, 255))
    d.text((24, 106), "216 · 217 · 222A · RAIDURG METRO", font=_bold_font(22), fill=(212, 234, 255))
    img.save(OUT / "bus_shelter_board.png")

    # Modern Hyderabad street billboard
    bb = Image.new("RGB", (640, 280), (18, 30, 56))
    bd = ImageDraw.Draw(bb)
    bd.rectangle([0, 0, 640, 18], fill=(245, 158, 11))
    bd.rectangle([0, 262, 640, 280], fill=(14, 165, 233))
    bd.text((38, 42), "HYDERABAD", font=_bold_font(62), fill=(255, 255, 255))
    bd.text((40, 118), "HITEC · GACHIBOWLI · FINANCIAL DIST.", font=_bold_font(26), fill=(56, 189, 248))
    bd.text((40, 178), "IT CORRIDOR · CLEAN & GREEN CITY", font=_bold_font(28), fill=(250, 204, 21))
    bb.save(OUT / "billboard_hyderabad.png")


if __name__ == "__main__":
    make_leaf_card("neem_leaf_card.png", 101, (38, 86, 30), (88, 138, 52), (72, 54, 34), n_twigs=8, leaf_len=36)
    make_leaf_card("raintree_leaf_card.png", 202, (32, 74, 26), (76, 126, 46), (62, 46, 30), n_twigs=9, leaf_len=40)
    make_leaf_card("gulmohar_bloom_card.png", 303, (42, 92, 32), (92, 146, 54), (72, 52, 34), n_twigs=7, leaf_len=30, blooms=True)
    make_leaf_card("shrub_card.png", 404, (40, 82, 28), (104, 140, 56), (78, 60, 38), n_twigs=10, leaf_len=32)
    make_palm_frond()
    make_grass_tuft()
    make_pbr_surfaces()
    make_street_signage()
    print(f"[OK] Generated {len(list(OUT.glob('*.png')))} crisp world PBR & alpha-cutout textures in {OUT}")
