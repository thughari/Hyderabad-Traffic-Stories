"""
generate_gachibowli_landmarks_trimesh.py
Generates 3 crisp, authentic Gachibowli hero landmarks directly via trimesh (no Blender needed!):
  1. biodiversity_pylon.glb    (32-ft / 9.75m Etah Gold limestone elliptical DNA pylon + 5 granite rings + brass double helix!)
  2. raidurg_metro_station.glb (Hyderabad Metro Blue Line elevated terminal station canopy, glass roof, blue fascia, piers!)
  3. gachibowli_gantry.glb     (Green NH-65 overhead steel truss highway gantry spanning Old Mumbai Highway!)
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image
import trimesh

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "models" / "gachibowli_v2"
TEX_DIR = ROOT / "assets" / "textures" / "gachibowli"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _mat(name, rgba, rough=0.5, metal=0.05):
    return trimesh.visual.material.PBRMaterial(
        name=name, baseColorFactor=list(rgba), roughnessFactor=rough, metallicFactor=metal
    )


def _cyl_y(r, h, pos, mat, segs=24):
    m = trimesh.creation.cylinder(radius=r, height=h, sections=segs)
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
    m.apply_translation(pos)
    m.visual = trimesh.visual.TextureVisuals(material=mat)
    return m


def _box(ext, pos, mat, rot_z=0.0):
    m = trimesh.creation.box(extents=ext)
    if rot_z != 0.0:
        m.apply_transform(trimesh.transformations.rotation_matrix(rot_z, [0, 0, 1]))
    m.apply_translation(pos)
    m.visual = trimesh.visual.TextureVisuals(material=mat)
    return m


def build_biodiversity_pylon():
    sc = trimesh.Scene()
    m_stone = _mat("EtahGold", (219, 196, 143, 255), rough=0.82)
    m_gran  = _mat("BlackGranite", (36, 38, 44, 255), rough=0.35, metal=0.1)
    m_lawn  = _mat("LawnRing", (52, 112, 46, 255), rough=0.92)
    m_brass = _mat("BrassDNA", (226, 184, 72, 255), rough=0.22, metal=0.92)

    for i, r in enumerate([7.5, 6.2, 4.9, 3.6, 2.4]):
        h = 0.22 + i * 0.10
        sc.add_geometry(_cyl_y(r, h, [0, h * 0.5, 0], m_gran if i % 2 == 0 else m_lawn, segs=32))

    # 9.75m (32-ft) elliptical limestone pylon
    body = _cyl_y(1.25, 7.8, [0, 4.35, 0], m_stone, segs=28)
    body.apply_scale([1.15, 1.0, 0.58])
    sc.add_geometry(body)

    # Double-helix DNA brass finial ascending to 11.4m
    for k in range(18):
        y = 7.6 + k * 0.22
        ang = k * 0.55
        for ph in (0.0, math.pi):
            sp = trimesh.creation.icosphere(subdivisions=1, radius=0.18)
            sp.apply_translation([math.cos(ang + ph) * 0.62, y, math.sin(ang + ph) * 0.36])
            sp.visual = trimesh.visual.TextureVisuals(material=m_brass)
            sc.add_geometry(sp)
    sc.export(OUT_DIR / "biodiversity_pylon.glb")
    print("[GACHIBOWLI LM] biodiversity_pylon.glb exported")


def build_raidurg_metro():
    sc = trimesh.Scene()
    m_conc  = _mat("MetroConcrete", (196, 198, 202, 255), rough=0.80)
    m_blue  = _mat("MetroBlue", (20, 92, 184, 255), rough=0.35, metal=0.25)
    m_glass = _mat("MetroGlass", (148, 194, 224, 255), rough=0.12, metal=0.28)
    m_steel = _mat("MetroSteel", (76, 84, 92, 255), rough=0.40, metal=0.80)

    sc.add_geometry(_box([18.5, 1.4, 52.0], [0, 9.2, 0], m_conc))
    sc.add_geometry(_box([0.45, 0.9, 52.4], [-9.3, 10.2, 0], m_blue))
    sc.add_geometry(_box([0.45, 0.9, 52.4], [9.3, 10.2, 0], m_blue))
    sc.add_geometry(_box([9.2, 0.42, 50.0], [-4.6, 15.8, 0], m_steel, rot_z=0.14))
    sc.add_geometry(_box([9.2, 0.42, 50.0], [4.6, 15.8, 0], m_steel, rot_z=-0.14))
    sc.add_geometry(_box([3.8, 0.35, 48.0], [0, 16.5, 0], m_glass))
    for pz in (-18.0, 0.0, 18.0):
        sc.add_geometry(_cyl_y(1.15, 9.0, [-6.2, 4.5, pz], m_conc, segs=14))
        sc.add_geometry(_cyl_y(1.15, 9.0, [6.2, 4.5, pz], m_conc, segs=14))
    sc.add_geometry(_box([3.8, 9.8, 3.8], [-11.2, 4.9, 10.0], m_glass))
    sc.export(OUT_DIR / "raidurg_metro_station.glb")
    print("[GACHIBOWLI LM] raidurg_metro_station.glb exported")


def build_highway_gantry():
    sc = trimesh.Scene()
    m_steel = _mat("GantrySteel", (148, 158, 168, 255), rough=0.45, metal=0.78)
    span = 18.0
    for sx in (-span * 0.5, span * 0.5):
        sc.add_geometry(_cyl_y(0.32, 7.8, [sx, 3.9, 0], m_steel, segs=12))
    sc.add_geometry(_box([span + 0.8, 0.48, 0.55], [0, 7.7, 0], m_steel))
    sc.add_geometry(_box([span + 0.8, 0.48, 0.55], [0, 6.2, 0], m_steel))

    # Crisp flat textured front & back highway gantry signboard quad!
    sign_img_p = TEX_DIR / "gachibowli_gantry_sign.png"
    img = Image.open(sign_img_p).convert("RGB") if sign_img_p.exists() else Image.new("RGB", (512, 128), (18, 108, 62))
    hw, hh = 6.8, 1.65
    cy = 6.95
    vs = np.array([
        [-hw, cy - hh, 0.36], [hw, cy - hh, 0.36], [hw, cy + hh, 0.36], [-hw, cy + hh, 0.36],
        [hw, cy - hh, -0.36], [-hw, cy - hh, -0.36], [-hw, cy + hh, -0.36], [hw, cy + hh, -0.36],
    ], dtype=np.float32)
    fs = np.array([[0,1,2],[0,2,3],[4,5,6],[4,6,7]], dtype=np.int32)
    uv = np.array([[0,0],[1,0],[1,1],[0,1],[0,0],[1,0],[1,1],[0,1]], dtype=np.float32)
    sign_m = trimesh.Trimesh(vertices=vs, faces=fs, process=False)
    sign_m.visual = trimesh.visual.TextureVisuals(
        uv=uv,
        material=trimesh.visual.material.PBRMaterial(name="GantrySign", baseColorTexture=img, roughnessFactor=0.38),
    )
    sc.add_geometry(sign_m)
    sc.export(OUT_DIR / "gachibowli_gantry.glb")
    print("[GACHIBOWLI LM] gachibowli_gantry.glb exported")


if __name__ == "__main__":
    build_biodiversity_pylon()
    build_raidurg_metro()
    build_highway_gantry()
    print("[OK] All 3 Gachibowli hero landmarks ready!")
