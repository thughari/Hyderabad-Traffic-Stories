"""
generate_vehicles_and_props.py
Generates custom multi-part PBR GLB models for Hyderabad vehicles & street environment props
so Godot 4 has real rich assets right away (complementing the Blender bpy authoring scripts in tools/blender/).

Outputs:
  assets/models/vehicles/player_scooter.glb
  assets/models/vehicles/auto_rickshaw.glb
  assets/models/vehicles/rtc_bus.glb
  assets/models/street-props/irani_chai_stall.glb
  assets/models/street-props/biryani_stall.glb
  assets/models/street-props/bangle_cart.glb
  assets/models/street-props/streetlight_old_city.glb
  assets/models/street-props/speed_breaker.glb
  assets/models/street-props/roadside_barrier.glb
  assets/models/street-props/old_city_tree.glb
"""
import math
from pathlib import Path

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

ROOT = Path(__file__).resolve().parents[2]
VEH_DIR = ROOT / "assets" / "models" / "vehicles"
PROP_DIR = ROOT / "assets" / "models" / "street-props"


def _hex(h: str, a: int = 255):
    c = h.lstrip("#")
    return [int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a]


def _mat(h: str, rough: float = 0.65, metal: float = 0.08, emissive=None):
    kw = dict(baseColorFactor=_hex(h), roughnessFactor=float(rough), metallicFactor=float(metal))
    if emissive:
        kw["emissiveFactor"] = [x / 255.0 for x in _hex(emissive)[:3]]
    return PBRMaterial(**kw)


def _part(mesh, mat, tx=0, ty=0, tz=0, rx=0, ry=0, rz=0):
    m = mesh.copy()
    if rx:
        m.apply_transform(trimesh.transformations.rotation_matrix(rx, [1, 0, 0]))
    if ry:
        m.apply_transform(trimesh.transformations.rotation_matrix(ry, [0, 1, 0]))
    if rz:
        m.apply_transform(trimesh.transformations.rotation_matrix(rz, [0, 0, 1]))
    if tx or ty or tz:
        m.apply_translation([tx, ty, tz])
    m.visual = trimesh.visual.TextureVisuals(material=mat)
    return m


def _box(w, h, d, mat, tx=0, ty=0, tz=0, rx=0, ry=0):
    return _part(trimesh.creation.box(extents=[w, h, d]), mat, tx, ty, tz, rx=rx, ry=ry)


def _cyl(r, h, mat, tx=0, ty=0, tz=0, rx=math.pi / 2, rz=0, sec=12):
    return _part(trimesh.creation.cylinder(radius=r, height=h, sections=sec), mat, tx, ty, tz, rx=rx, rz=rz)


def _wheel(r, w, mat, tx, ty, tz):
    return _part(trimesh.creation.cylinder(radius=r, height=w, sections=14), mat, tx, ty, tz, ry=math.pi / 2)


def _sphere(r, mat, tx=0, ty=0, tz=0, sx=1, sy=1, sz=1):
    s = trimesh.creation.icosphere(subdivisions=2, radius=r)
    s.apply_scale([sx, sy, sz])
    return _part(s, mat, tx, ty, tz)


def _export(path: Path, parts: list):
    scene = trimesh.Scene()
    for i, p in enumerate(parts):
        scene.add_geometry(p, node_name=f"{path.stem}_{i}")
    data = scene.export(file_type="glb")
    path.write_bytes(data)
    print(f"[GLB] {path.relative_to(ROOT)} ({len(data)/1024:.1f} KB, {len(parts)} parts)")


def build_vehicles():
    VEH_DIR.mkdir(parents=True, exist_ok=True)
    rubber = _mat("#1c1a20", 0.92, 0.05)
    chrome = _mat("#d8dce0", 0.25, 0.85)
    glass = _mat("#a8e0f0", 0.12, 0.25, emissive="#1c3540")
    lamp = _mat("#fff6be", 0.2, 0.0, emissive="#f4d060")
    tail = _mat("#d93b32", 0.3, 0.0, emissive="#901e18")

    # 1. Player Scooter (teal & saffron + rear brass chai kettle crate + rider!)
    teal = _mat("#1f9188", 0.35, 0.2)
    saffron = _mat("#ffbe42", 0.42, 0.1)
    wood = _mat("#b96d32", 0.78, 0.02)
    brass = _mat("#e5b548", 0.28, 0.82)
    helmet = _mat("#fff5dc", 0.32, 0.08)
    jacket = _mat("#2b3e56", 0.72, 0.05)
    skin = _mat("#dc9f72", 0.72, 0.02)

    parts = [
        _wheel(0.32, 0.18, rubber, 0, 0.32, 0.82),
        _wheel(0.32, 0.18, rubber, 0, 0.32, -0.78),
        _box(0.68, 0.18, 1.55, teal, 0, 0.42, 0.0),
        _box(0.76, 0.62, 0.88, teal, 0, 0.72, -0.42),
        _box(0.68, 0.78, 0.38, saffron, 0, 0.84, 0.68, rx=-0.16),
        _box(0.95, 0.08, 0.12, chrome, 0, 1.24, 0.62),
        _sphere(0.14, lamp, 0, 1.12, 0.86),
        _box(0.32, 0.12, 0.08, tail, 0, 0.72, -0.88),
        # Seat
        _box(0.46, 0.18, 0.82, rubber, 0, 0.98, -0.18),
        # Rear chai delivery crate & steaming brass kettle
        _box(0.84, 0.56, 0.68, wood, 0, 1.08, -0.84),
        _cyl(0.24, 0.36, brass, 0, 1.48, -0.84),
        _sphere(0.22, brass, 0, 1.66, -0.84, 1.0, 0.5, 1.0),
        # Stylized rider
        _box(0.56, 0.72, 0.38, jacket, 0, 1.38, -0.05),
        _sphere(0.21, skin, 0, 1.9, 0.0),
        _sphere(0.26, helmet, 0, 1.98, -0.02, 1.0, 0.92, 1.05),
        # Saffron fluttering scarf
        _box(0.22, 0.12, 0.72, saffron, 0.08, 1.66, -0.42, rx=0.22),
    ]
    _export(VEH_DIR / "player_scooter.glb", parts)

    # 2. Classic Yellow-Green Hyderabad Auto-Rickshaw
    yellow = _mat("#f7c52a", 0.42, 0.12)
    green = _mat("#1b7a46", 0.48, 0.1)
    canvas = _mat("#222128", 0.86, 0.02)
    parts = [
        _wheel(0.3, 0.18, rubber, 0, 0.3, 1.08),
        _wheel(0.3, 0.2, rubber, -0.68, 0.3, -0.85),
        _wheel(0.3, 0.2, rubber, 0.68, 0.3, -0.85),
        _box(1.48, 0.36, 2.55, green, 0, 0.48, -0.05),
        _box(1.44, 0.62, 2.45, yellow, 0, 0.92, -0.08),
        _box(1.36, 0.76, 1.72, canvas, 0, 1.56, -0.32),
        _box(1.16, 0.46, 0.08, glass, 0, 1.36, 0.66, rx=-0.18),
        _box(0.24, 0.9, 0.12, yellow, -0.64, 1.32, 0.64),
        _box(0.24, 0.9, 0.12, yellow, 0.64, 1.32, 0.64),
        _sphere(0.16, lamp, 0, 0.72, 1.24),
        _box(0.22, 0.16, 0.08, tail, -0.56, 0.72, -1.32),
        _box(0.22, 0.16, 0.08, tail, 0.56, 0.72, -1.32),
    ]
    _export(VEH_DIR / "auto_rickshaw.glb", parts)

    # 3. Classic RTC City Bus (red & cream)
    red = _mat("#cf4134", 0.52, 0.1)
    cream = _mat("#f3e3bd", 0.55, 0.06)
    parts = [
        _wheel(0.5, 0.3, rubber, -1.16, 0.5, 2.2),
        _wheel(0.5, 0.3, rubber, 1.16, 0.5, 2.2),
        _wheel(0.5, 0.3, rubber, -1.16, 0.5, -2.1),
        _wheel(0.5, 0.3, rubber, 1.16, 0.5, -2.1),
        _box(2.42, 1.35, 7.6, red, 0, 1.18, 0),
        _box(2.44, 1.05, 7.62, cream, 0, 2.34, 0),
        _box(2.38, 0.25, 7.45, red, 0, 2.95, 0),
        _box(2.12, 0.85, 0.1, glass, 0, 2.15, 3.82),
        _box(0.1, 0.75, 6.2, glass, -1.22, 2.18, 0),
        _box(0.1, 0.75, 6.2, glass, 1.22, 2.18, 0),
        _sphere(0.18, lamp, -0.82, 0.9, 3.82),
        _sphere(0.18, lamp, 0.82, 0.9, 3.82),
        _box(0.32, 0.18, 0.1, tail, -0.86, 0.9, -3.82),
        _box(0.32, 0.18, 0.1, tail, 0.86, 0.9, -3.82),
    ]
    _export(VEH_DIR / "rtc_bus.glb", parts)


def build_props():
    PROP_DIR.mkdir(parents=True, exist_ok=True)
    wood = _mat("#7c4d2d", 0.84)
    brass = _mat("#e0a63b", 0.32, 0.78)
    teal = _mat("#1b736f", 0.65)
    maroon = _mat("#8f243b", 0.68)
    magenta = _mat("#c8427a", 0.65)
    cream = _mat("#fff2d4", 0.7)
    iron = _mat("#2d2a34", 0.5, 0.7)
    amber = _mat("#ffd97a", 0.2, 0.0, emissive="#f0b030")
    yellow = _mat("#f2c12e", 0.7)
    black = _mat("#242026", 0.85)
    bark = _mat("#63412b", 0.92)
    leaf1 = _mat("#2f6e4e", 0.82)
    leaf2 = _mat("#4a9464", 0.82)

    # 1. Irani Chai Stall
    parts = [
        _box(3.8, 1.05, 1.6, teal, 0, 0.525, 0),
        _box(4.0, 0.12, 1.75, cream, 0, 1.1, 0),
        _cyl(0.36, 0.72, brass, -1.0, 1.5, 0),
        _sphere(0.32, brass, -1.0, 1.88, 0, 1.0, 0.5, 1.0),
        _cyl(0.18, 0.42, cream, 0.3, 1.35, 0.1), # biscuit jar
        _cyl(0.18, 0.42, cream, 0.8, 1.35, 0.1),
        # Awning posts & canopy
        _cyl(0.08, 2.8, iron, -1.75, 1.4, -0.65),
        _cyl(0.08, 2.8, iron, 1.75, 1.4, -0.65),
        _cyl(0.08, 2.6, iron, -1.75, 1.3, 0.65),
        _cyl(0.08, 2.6, iron, 1.75, 1.3, 0.65),
        _box(4.3, 0.14, 2.6, teal, 0, 2.82, 0.15, rx=0.12),
        _sphere(0.18, amber, 0, 2.55, 0.85),
        # Wooden customer bench
        _box(2.8, 0.48, 0.55, wood, 0, 0.24, 1.6),
    ]
    _export(PROP_DIR / "irani_chai_stall.glb", parts)

    # 2. Biryani Restaurant / Handi Stall
    parts = [
        _box(3.6, 1.05, 1.6, maroon, 0, 0.525, 0),
        _box(3.8, 0.14, 1.75, cream, 0, 1.1, 0),
        # Giant copper dum biryani handi pot!
        _sphere(0.68, brass, 0, 1.62, 0, 1.0, 0.72, 1.0),
        _cyl(0.55, 0.16, cream, 0, 2.08, 0),
        _box(4.1, 0.16, 2.5, maroon, 0, 2.78, 0.15, rx=0.1),
        _sphere(0.18, amber, -1.2, 2.5, 0.85),
        _sphere(0.18, amber, 1.2, 2.5, 0.85),
    ]
    _export(PROP_DIR / "biryani_stall.glb", parts)

    # 3. Laad Bazaar Bangle Handcart
    parts = [
        _wheel(0.38, 0.1, wood, -1.0, 0.38, 0.62),
        _wheel(0.38, 0.1, wood, 1.0, 0.38, 0.62),
        _wheel(0.38, 0.1, wood, -1.0, 0.38, -0.62),
        _wheel(0.38, 0.1, wood, 1.0, 0.38, -0.62),
        _box(2.4, 0.26, 1.3, wood, 0, 0.72, 0),
        _box(2.1, 0.45, 1.0, magenta, 0, 1.05, 0),
        _cyl(0.14, 1.8, yellow, 0, 1.55, 0, rx=0, rz=math.pi / 2),
        _box(2.6, 0.12, 1.7, magenta, 0, 2.25, 0, rx=0.06),
    ]
    _export(PROP_DIR / "bangle_cart.glb", parts)

    # 4. Heritage Old City Streetlight
    parts = [
        _cyl(0.22, 0.6, iron, 0, 0.3, 0),
        _cyl(0.09, 5.4, iron, 0, 3.0, 0),
        _box(0.95, 0.12, 0.12, iron, 0.42, 5.65, 0),
        _sphere(0.26, amber, 0.82, 5.48, 0),
    ]
    _export(PROP_DIR / "streetlight_old_city.glb", parts)

    # 5. Speed Breaker (striped yellow/black rumble strip)
    parts = []
    for i in range(-3, 4):
        parts.append(_box(0.9, 0.18, 1.35, yellow if i % 2 == 0 else black, i * 0.9, 0.06, 0))
    _export(PROP_DIR / "speed_breaker.glb", parts)

    # 6. Roadside Traffic Barrier
    parts = [
        _box(0.2, 0.9, 0.45, iron, -1.0, 0.45, 0),
        _box(0.2, 0.9, 0.45, iron, 1.0, 0.45, 0),
        _box(2.4, 0.28, 0.14, yellow, 0, 0.82, 0),
        _box(2.4, 0.22, 0.14, black, 0, 0.48, 0),
    ]
    _export(PROP_DIR / "roadside_barrier.glb", parts)

    # 7. Old City Shade Tree
    parts = [
        _cyl(0.32, 3.4, bark, 0, 1.7, 0),
        _sphere(2.1, leaf1, 0, 4.1, 0, 1.05, 0.85, 1.05),
        _sphere(1.4, leaf2, 0.95, 4.65, -0.5, 1.0, 0.85, 1.0),
        _sphere(1.2, leaf2, -0.85, 4.4, 0.6, 1.0, 0.82, 1.0),
    ]
    _export(PROP_DIR / "old_city_tree.glb", parts)


if __name__ == "__main__":
    build_vehicles()
    build_props()
