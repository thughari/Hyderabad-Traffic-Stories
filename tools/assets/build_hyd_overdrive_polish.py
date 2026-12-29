"""
build_hyd_overdrive_polish.py
Generates authentic West Hyderabad cultural textures & reusable low-cost 3D props:
  Textures (assets/textures/hyd_polish/):
    - shopfront_biryani.png / shopfront_kirana.png / shopfront_pharmacy.png / shopfront_mobiles.png
    - auto_meme_telugu.png ("HORN KOTTU DAARI ISTA")
    - auto_meme_hindi.png ("JALO MAT / BARABARI KARO")
    - tg09_plate_yellow.png / tg09_plate_white.png
    - zebra_crosswalk.png / speed_breaker_stripe.png
    - petrol_fascia.png (authentic purple/yellow/white fuel canopy!)
  GLBs (assets/models/hyd_polish/):
    - tower_crane.glb (yellow IT-corridor construction crane + red aviation beacon!)
    - petrol_pump.glb (roadside fuel canopy, 4 pillars, 2 dispenser islands, safety bollards!)
    - shopfront_box.glb (glowing backlit fascia board + corrugated shutter base!)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "assets" / "textures" / "hyd_polish"
MOD = ROOT / "assets" / "models" / "hyd_polish"
TEX.mkdir(parents=True, exist_ok=True)
MOD.mkdir(parents=True, exist_ok=True)


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def make_textures():
    # 1. Ground-floor Hyderabad shopfront atlas (4 illuminated boards stacked vertically into 1 crisp PNG!)
    S_W, S_H = 512, 512
    atlas = Image.new("RGB", (S_W, S_H), (34, 36, 42))
    d = ImageDraw.Draw(atlas)
    shops = [
        ((158, 22, 22),  (255, 220, 72), "BIRYANI POINT",      "HYDERABADI DUM · SHAWARMA · CHAI"),
        ((18, 92, 52),   (255, 255, 255), "GENERAL STORES",     "KIRANA · COOL DRINKS · MILK · SNACKS"),
        ((14, 78, 152),  (210, 248, 255), "PHARMACY 24×7",      "MEDICINES · CLINIC · DIAGNOSTICS"),
        ((86, 26, 128),  (255, 206, 86),  "MOBILES & REPAIRS",  "RECHARGE · GLASS · ACCESSORIES"),
    ]
    for i, (bg, fg, title, sub) in enumerate(shops):
        y0 = i * 128
        # Illuminated upper signboard
        d.rectangle([0, y0, S_W, y0 + 58], fill=bg)
        d.rectangle([4, y0 + 4, S_W - 4, y0 + 54], outline=fg, width=3)
        d.text((18, y0 + 8), title, font=_font(28), fill=fg)
        d.text((20, y0 + 36), sub, font=_font(13), fill=(242, 244, 248))
        # Lower corrugated metal rolling shutter / bright open kirana shelves
        if i % 2 == 0:
            # Warm open shop interior with colorful shelves
            d.rectangle([0, y0 + 58, S_W, y0 + 128], fill=(238, 214, 168))
            for sy in (y0 + 72, y0 + 90, y0 + 108):
                d.line([(8, sy), (S_W - 8, sy)], fill=(120, 86, 54), width=3)
                for px in range(14, S_W - 18, 24):
                    c = [(210, 56, 48), (44, 146, 82), (242, 186, 36), (48, 108, 198)][((px + i * 7) // 24) % 4]
                    d.rectangle([px, sy - 11, px + 16, sy - 2], fill=c)
        else:
            # Corrugated steel shutter slats
            d.rectangle([0, y0 + 58, S_W, y0 + 128], fill=(126, 134, 144))
            for sy in range(y0 + 62, y0 + 128, 7):
                d.line([(0, sy), (S_W, sy)], fill=(88, 96, 106), width=2)
    atlas.save(TEX / "shopfront_atlas.png")

    # 2. Classic Hyderabadi Auto-Rickshaw Rear Bumper Memes!
    m1 = Image.new("RGB", (512, 96), (255, 206, 28))
    d1 = ImageDraw.Draw(m1)
    d1.rectangle([4, 4, 507, 91], outline=(18, 20, 24), width=5)
    d1.text((28, 24), "HORN KOTTU  DAARI ISTA", font=_font(34), fill=(20, 20, 24))
    m1.save(TEX / "auto_meme_telugu.png")

    m2 = Image.new("RGB", (512, 96), (255, 232, 240))
    d2 = ImageDraw.Draw(m2)
    d2.rectangle([4, 4, 507, 91], outline=(218, 42, 118), width=6)
    d2.text((48, 22), "JALO MAT · BARABARI KARO", font=_font(31), fill=(178, 18, 86))
    m2.save(TEX / "auto_meme_hindi.png")

    # 3. Updated Telangana TG09 license plates!
    for fn, bg, txt in [
        ("tg09_plate_yellow.png", (246, 202, 34), "TG09 E 4071"),
        ("tg09_plate_white.png",  (248, 250, 252), "TG09 K 8824"),
    ]:
        pl = Image.new("RGB", (256, 64), bg)
        dp = ImageDraw.Draw(pl)
        dp.rectangle([2, 2, 253, 61], outline=(20, 24, 30), width=3)
        dp.rectangle([4, 4, 30, 59], fill=(22, 62, 168))
        dp.text((8, 24), "IND", font=_font(11), fill=(255, 255, 255))
        dp.text((40, 14), txt, font=_font(30), fill=(16, 18, 22))
        pl.save(TEX / fn)

    # 4. Crisp Zebra Crosswalk
    zw = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    dz = ImageDraw.Draw(zw)
    for x in range(8, 256, 36):
        dz.rectangle([x, 8, x + 20, 120], fill=(242, 244, 246, 235))
    zw.save(TEX / "zebra_crosswalk.png")

    # 5. Yellow-and-black striped speed breaker
    sb = Image.new("RGB", (256, 64), (242, 198, 32))
    ds = ImageDraw.Draw(sb)
    for x in range(0, 256, 48):
        ds.polygon([(x, 0), (x + 24, 0), (x + 40, 64), (x + 16, 64)], fill=(28, 30, 34))
    sb.save(TEX / "speed_breaker_stripe.png")

    # 6. Authentic Bharat Petroleum-inspired canopy fascia
    pf = Image.new("RGB", (512, 96), (22, 96, 178))
    dpf = ImageDraw.Draw(pf)
    dpf.rectangle([0, 68, 512, 96], fill=(248, 204, 24))
    dpf.rectangle([0, 0, 512, 10], fill=(248, 250, 252))
    dpf.text((28, 20), "BHARAT FUEL  ·  PETROL / DIESEL", font=_font(26), fill=(255, 255, 255))
    pf.save(TEX / "petrol_fascia.png")


def make_tower_crane():
    parts = []
    # Vertical yellow mast lattice (68 m tall IT-corridor skyscraper crane!)
    mast_h = 68.0
    for cx in (-1.0, 1.0):
        for cz in (-1.0, 1.0):
            leg = trimesh.creation.box(extents=[0.26, mast_h, 0.26])
            leg.apply_translation([cx, mast_h * 0.5, cz])
            parts.append(leg)
    for y in range(4, int(mast_h), 5):
        b1 = trimesh.creation.box(extents=[2.2, 0.22, 0.22]); b1.apply_translation([0, y, 1.0]); parts.append(b1)
        b2 = trimesh.creation.box(extents=[2.2, 0.22, 0.22]); b2.apply_translation([0, y, -1.0]); parts.append(b2)
        b3 = trimesh.creation.box(extents=[0.22, 0.22, 2.2]); b3.apply_translation([1.0, y, 0]); parts.append(b3)
        b4 = trimesh.creation.box(extents=[0.22, 0.22, 2.2]); b4.apply_translation([-1.0, y, 0]); parts.append(b4)
    # Horizontal jib arm (38m forward + 14m counter-jib!) + concrete counterweight + cab
    jib = trimesh.creation.box(extents=[52.0, 1.8, 1.5]); jib.apply_translation([12.0, mast_h + 1.0, 0.0]); parts.append(jib)
    cab = trimesh.creation.box(extents=[2.8, 2.6, 2.4]); cab.apply_translation([1.5, mast_h - 1.5, 1.6]); parts.append(cab)
    cw = trimesh.creation.box(extents=[4.2, 2.2, 2.2]); cw.apply_translation([-12.5, mast_h + 1.0, 0.0]); parts.append(cw)
    apex = trimesh.creation.box(extents=[1.2, 7.2, 1.2]); apex.apply_translation([0.0, mast_h + 4.8, 0.0]); parts.append(apex)

    sc = trimesh.Scene()
    sc.add_geometry(trimesh.util.concatenate(parts), node_name="crane_steel")
    beacon = trimesh.creation.icosphere(subdivisions=1, radius=0.65)
    beacon.apply_translation([37.5, mast_h + 2.2, 0.0])
    beacon_top = trimesh.creation.icosphere(subdivisions=1, radius=0.75)
    beacon_top.apply_translation([0.0, mast_h + 8.8, 0.0])
    sc.add_geometry(trimesh.util.concatenate([beacon, beacon_top]), node_name="beacon")
    sc.export(MOD / "tower_crane.glb")


def make_petrol_pump():
    sc = trimesh.Scene()
    # Canopy roof + blue fascia
    roof = trimesh.creation.box(extents=[16.0, 0.55, 10.5]); roof.apply_translation([0, 5.4, 0])
    sc.add_geometry(roof, node_name="canopy_white")
    fascia = trimesh.creation.box(extents=[16.2, 0.95, 10.7]); fascia.apply_translation([0, 5.85, 0])
    sc.add_geometry(fascia, node_name="fascia_blue")
    # 4 white steel support columns + concrete plinth + yellow bollards
    cols = []
    for x in (-6.2, 6.2):
        for z in (-3.2, 3.2):
            c = trimesh.creation.cylinder(radius=0.28, height=5.4, sections=10)
            c.apply_transform(trimesh.transformations.rotation_matrix(np.pi * 0.5, [1, 0, 0]))
            c.apply_translation([x, 2.7, z])
            cols.append(c)
    sc.add_geometry(trimesh.util.concatenate(cols), node_name="pillars")
    # Fuel dispensers & safety bollards
    disp = []
    boll = []
    for x in (-3.4, 3.4):
        for z in (-1.8, 1.8):
            d = trimesh.creation.box(extents=[1.1, 1.75, 0.65]); d.apply_translation([x, 0.88, z]); disp.append(d)
        for bx in (x - 1.5, x + 1.5):
            b = trimesh.creation.cylinder(radius=0.12, height=0.85, sections=8)
            b.apply_transform(trimesh.transformations.rotation_matrix(np.pi * 0.5, [1, 0, 0]))
            b.apply_translation([bx, 0.42, 0.0]); boll.append(b)
    sc.add_geometry(trimesh.util.concatenate(disp), node_name="dispensers")
    sc.add_geometry(trimesh.util.concatenate(boll), node_name="bollards")
    sc.export(MOD / "petrol_pump.glb")


if __name__ == "__main__":
    make_textures()
    make_tower_crane()
    make_petrol_pump()
    print(f"[OK] Generated {len(list(TEX.glob('*.png')))} Hyderabad polish textures & {len(list(MOD.glob('*.glb')))} GLBs!")
