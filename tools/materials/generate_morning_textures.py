"""
generate_morning_textures.py
Generates crisp, sun-baked morning Hyderabad Old City PBR facade textures (albedo, normal, roughness),
authentic TSRTC/TGSRTC bus destination LED board, Indian license plate sheet, and updated street signage!
Zero purple/cartoon walls — based on real morning Pathergatti, Laad Bazaar, and Charminar lime-wash palettes.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "textures" / "morning"
OUT.mkdir(parents=True, exist_ok=True)


def _fbm(size: int, octaves: int = 4, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        freq = 2 ** (o + 2)
        g = rng.random((freq, freq), dtype=np.float32)
        p = Image.fromarray((g * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BICUBIC)
        acc += (np.asarray(p, dtype=np.float32) / 255.0) * amp
        norm += amp
        amp *= 0.5
    return acc / norm


def _height_to_normal(h: np.ndarray, strength: float = 3.0) -> Image.Image:
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    dz = np.ones_like(h)
    inv = 1.0 / (np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-8)
    rgb = np.stack([(-dx * inv) * 0.5 + 0.5, (-dy * inv) * 0.5 + 0.5, (dz * inv) * 0.5 + 0.5], axis=-1)
    return Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8), mode="RGB")


def _load_font(size: int, bold: bool = True):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


# Real sun-baked Old Hyderabad morning architectural palettes (wall, trim, shutter, glass, awning, seed)
FACADE_STYLES = {
    "facade_cream_heritage":   ((232, 222, 200), (194, 178, 150), (88, 102, 114),  (44, 62, 82),  (164, 72, 54),  11),
    "facade_ochre_pathergatti":((228, 204, 156), (186, 158, 114), (96, 86, 78),    (42, 56, 70),  (38, 102, 104), 23),
    "facade_mint_oldcity":     ((198, 222, 208), (154, 180, 166), (76, 98, 108),   (40, 58, 76),  (156, 92, 58),  37),
    "facade_peach_laad":       ((234, 206, 192), (192, 160, 146), (80, 96, 112),   (42, 56, 76),  (168, 52, 66),  41),
    "facade_sky_residential":  ((194, 214, 228), (152, 174, 192), (82, 92, 104),   (44, 60, 80),  (58, 86, 132),  53),
    "facade_whitewash_haveli": ((236, 234, 226), (196, 190, 178), (92, 82, 74),    (46, 62, 78),  (132, 106, 72), 67),
    "facade_sandstone_hist":   ((212, 194, 168), (168, 148, 122), (84, 76, 70),    (38, 50, 64),  (124, 66, 52),  79),
    "facade_modern_glass":     ((214, 218, 220), (144, 152, 158), (112, 120, 128), (64, 96, 126), (48, 92, 142),  91),
}


def build_facade(name: str, spec):
    wall_c, trim_c, shutter_c, glass_c, awning_c, seed = spec
    sz = 512
    n_plaster = _fbm(sz, 5, seed)
    n_stain = _fbm(sz, 3, seed + 100)

    alb = np.zeros((sz, sz, 3), dtype=np.float32)
    hgt = np.full((sz, sz), 0.56, dtype=np.float32) + (n_plaster - 0.5) * 0.14
    rgh = np.full((sz, sz), 0.88, dtype=np.float32) + (n_plaster - 0.5) * 0.08

    # Subtle sunlit plaster + monsoon drip weathering near top & bottom
    y_norm = np.linspace(0, 1, sz, dtype=np.float32)[:, None]
    drip = np.clip((np.exp(-y_norm * 8.0) + np.exp(-(1.0 - y_norm) * 6.5)) * n_stain * 0.32, 0.0, 0.25)
    for ch in range(3):
        base = wall_c[ch] / 255.0
        alb[..., ch] = np.clip(base * (0.94 + 0.12 * n_plaster) - drip * 0.22, 0.0, 1.0)

    img = Image.fromarray((alb * 255).astype(np.uint8), mode="RGB")
    drw = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed + 555)

    # 3 floors mapped top->bottom across 512px (0..160 top floor, 160..320 mid floor, 320..512 ground shopfront!)
    floor_tops = [0, 162, 324]
    modern = (name == "facade_modern_glass")

    # Subtle horizontal cornice bands + chajja shadow ledges
    for fy in [8, 158, 168, 320, 330, 502]:
        drw.rectangle([0, fy, sz, fy + 6], fill=trim_c)
        hgt[fy:fy+6, :] = 0.72
        if fy in (158, 320):
            # Dark underside shadow line beneath concrete chajja sunshade
            drw.rectangle([0, fy + 6, sz, fy + 13], fill=tuple(max(0, c - 46) for c in trim_c))
            hgt[fy+6:fy+13, :] = 0.44

    # Upper 2 floors: crisp sunlit recessed windows with dark reflective glass, mullions & wooden shutters/grills
    cols = 4
    cw = sz // cols
    for fi, fy in enumerate(floor_tops[:2]):
        wt = fy + 34
        wb = fy + 130 if not modern else fy + 144
        for ci in range(cols):
            cx = ci * cw + cw // 2
            ww = 64 if not modern else 96
            x0, x1 = cx - ww // 2, cx + ww // 2

            # Outer concrete window frame
            drw.rectangle([x0 - 5, wt - 6, x1 + 5, wb + 5], fill=trim_c)
            hgt[wt-6:wb+5, max(0, x0-5):min(sz, x1+5)] = 0.68

            # Arched top on heritage facades
            if not modern:
                drw.pieslice([x0, wt - 12, x1, wt + 34], 180, 360, fill=glass_c)

            # Dark sky-reflective glass pane (glossy!)
            # Slight per-window morning sky/curtain variation
            gv = int(rng.integers(-10, 22))
            gcol = (
                int(np.clip(glass_c[0] + gv, 24, 150)),
                int(np.clip(glass_c[1] + gv + 6, 32, 168)),
                int(np.clip(glass_c[2] + gv + 12, 42, 190)),
            )
            drw.rectangle([x0, wt, x1, wb], fill=gcol)
            # Subtle sky reflection diagonal streak in window glass
            drw.polygon([(x0 + 6, wt + 8), (x0 + 28, wt + 8), (x0 + 12, wb - 12), (x0 + 4, wb - 12)],
                        fill=tuple(min(255, c + 36) for c in gcol))
            hgt[wt:wb, x0:x1] = 0.30
            rgh[wt:wb, x0:x1] = 0.12

            # Mullion frame & balcony wrought-iron rail
            drw.line([(cx, wt), (cx, wb)], fill=(48, 46, 48), width=3)
            drw.line([(x0, (wt + wb) // 2), (x1, (wt + wb) // 2)], fill=(48, 46, 48), width=2)
            if not modern:
                # Louvered wooden side shutters
                sw = 13
                drw.rectangle([x0 - sw - 2, wt, x0 - 2, wb], fill=shutter_c)
                drw.rectangle([x1 + 2, wt, x1 + sw + 2, wb], fill=shutter_c)
                for sy in range(wt + 6, wb, 8):
                    drw.line([(x0 - sw - 1, sy), (x0 - 3, sy)], fill=tuple(max(0, c - 24) for c in shutter_c), width=1)
                    drw.line([(x1 + 3, sy), (x1 + sw + 1, sy)], fill=tuple(max(0, c - 24) for c in shutter_c), width=1)
                # Subtle metal balcony grille
                if fi == 1:
                    for gx in range(x0 + 4, x1, 9):
                        drw.line([(gx, wb - 24), (gx, wb)], fill=(52, 50, 52), width=2)
                    drw.line([(x0, wb - 24), (x1, wb - 24)], fill=(52, 50, 52), width=3)

            # Concrete sunshade chajja above each window
            drw.rectangle([x0 - 10, wt - 14, x1 + 10, wt - 6], fill=trim_c)
            hgt[max(0, wt-14):wt-6, max(0, x0-10):min(sz, x1+10)] = 0.78

    # Ground floor (324..512): real Hyderabad corrugated metal rolling shutters (varied open/half/closed!)
    for ci in range(cols):
        x0 = ci * cw + 12
        x1 = (ci + 1) * cw - 12
        y0, y1 = 368, 502
        # Awning valance bar across storefront top
        aw_c = awning_c if ci % 2 == 0 else tuple(max(0, c - 22) for c in trim_c)
        drw.rectangle([x0 - 6, 338, x1 + 6, 366], fill=aw_c)
        hgt[338:366, x0-6:x1+6] = 0.76
        # Dark shop interior backing
        drw.rectangle([x0, y0, x1, y1], fill=(38, 34, 34))
        hgt[y0:y1, x0:x1] = 0.25
        # Corrugated metal shutter state (morning: mostly open or half-open!)
        state = int(rng.integers(0, 3))
        if state == 0:  # closed painted shutter
            sc = shutter_c
            drw.rectangle([x0, y0, x1, y1], fill=sc)
            for ry in range(y0 + 4, y1, 6):
                drw.line([(x0, ry), (x1, ry)], fill=tuple(max(0, c - 26) for c in sc), width=2)
                hgt[ry:ry+2, x0:x1] = 0.44
            rgh[y0:y1, x0:x1] = 0.48
        elif state == 1:  # half-open morning shutter
            ymid = y0 + 54
            drw.rectangle([x0, y0, x1, ymid], fill=shutter_c)
            for ry in range(y0 + 4, ymid, 6):
                drw.line([(x0, ry), (x1, ry)], fill=tuple(max(0, c - 26) for c in shutter_c), width=2)
            # Subtle warm shelf display inside
            drw.rectangle([x0 + 6, ymid + 12, x1 - 6, y1 - 6], fill=(64, 52, 46))
            for sx in range(x0 + 12, x1 - 12, 18):
                drw.rectangle([sx, ymid + 22, sx + 10, y1 - 12], fill=(168, 128, 86))
        else:  # fully open bright glass/interior storefront
            drw.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=(74, 62, 54))
            drw.rectangle([x0 + 10, y0 + 18, x1 - 10, y0 + 38], fill=(198, 174, 134))
            drw.rectangle([x0 + 10, y0 + 54, x1 - 10, y1 - 12], fill=(134, 108, 86))
            rgh[y0:y1, x0:x1] = 0.25

    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    img.save(d / "albedo.png")
    _height_to_normal(hgt, strength=4.2).save(d / "normal.png")
    Image.fromarray(np.clip(rgh * 255, 0, 255).astype(np.uint8), mode="L").save(d / "roughness.png")
    print(f"[MORNING PBR] {name}")


def build_vehicle_graphics():
    # 1. TSRTC / TGSRTC Hyderabad city bus LED destination display board
    led = Image.new("RGB", (512, 128), (16, 18, 22))
    drw = ImageDraw.Draw(led)
    drw.rectangle([4, 4, 507, 123], outline=(48, 52, 58), width=4)
    f_big = _load_font(40, True)
    f_sm = _load_font(24, True)
    drw.text((22, 18), "2Z   CHARMINAR", fill=(255, 194, 46), font=f_big)
    drw.text((26, 72), "KOTI - AFZALGUNJ - LAAD BAZAAR", fill=(255, 152, 32), font=f_sm)
    led.save(OUT / "tsrtc_led_board.png")

    # 2. Indian commercial yellow license plate (TS 09 UB 7842 / TGSRTC TS 09 Z 1148)
    for fname, txt, bg, fg in [
        ("plate_auto.png", "TS 09 UB 7842", (245, 200, 34), (18, 20, 24)),
        ("plate_bus.png",  "TS 09 Z 1148",  (245, 200, 34), (18, 20, 24)),
        ("plate_scoot.png","TS 09 CH 4201", (238, 240, 242),(18, 20, 24)),
        ("plate_car.png",  "TS 09 EQ 5590", (238, 240, 242),(18, 20, 24)),
    ]:
        pl = Image.new("RGB", (256, 64), bg)
        pd = ImageDraw.Draw(pl)
        pd.rectangle([2, 2, 253, 61], outline=(24, 24, 28), width=3)
        # IND blue hologram strip on left
        pd.rectangle([4, 4, 28, 59], fill=(24, 68, 168))
        pd.text((7, 36), "IND", fill=(240, 244, 255), font=_load_font(10, True))
        pd.text((40, 14), txt, fill=fg, font=_load_font(28, True))
        pl.save(OUT / fname)
    print("[VEH TEX] Saved TSRTC LED board + 4 TS 09 license plates")


def build_bus_side_livery():
    # Authentic crisp TGSRTC / TSRTC Metro Express morning livery (clean red lower, ivory stripe, green accent)
    img = Image.new("RGB", (512, 256), (188, 38, 34))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 512, 108], fill=(244, 242, 234))     # upper ivory panel
    d.rectangle([0, 108, 512, 126], fill=(28, 122, 68))     # Telangana green accent stripe
    d.rectangle([0, 126, 512, 134], fill=(238, 184, 38))    # fine gold trim
    d.rectangle([0, 230, 512, 256], fill=(56, 56, 60))      # lower dark skirt
    d.text((146, 158), "TSRTC · EXPRESS", fill=(248, 242, 224), font=_load_font(30, True))
    img.save(OUT / "tsrtc_side_livery.png")
    print("[VEH TEX] Saved tsrtc_side_livery.png")


if __name__ == "__main__":
    for name, spec in FACADE_STYLES.items():
        build_facade(name, spec)
    build_vehicle_graphics()
    build_bus_side_livery()
    print("[OK] Morning Old Hyderabad PBR library complete!")
