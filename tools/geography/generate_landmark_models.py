"""
generate_landmark_models.py
Generates bespoke multi-part PBR GLB models for major Hyderabad Old City landmarks
based on publicly documented architectural proportions (never generic cubes!).

Outputs under assets/models/landmarks/:
  - charminar.glb           (~20m × 20m base, ~56m total height, 4 open arches, 4 minarets, upper mosque)
  - mecca_masjid.glb        (~67m × 54m hall + courtyard + ablution pool + twin minarets, ~23m height)
  - gulzar_houz.glb         (octagonal tiered historic fountain cistern)
  - kaman_arch.glb          (Char Kaman monumental pointed gateway arch, drivable!)
  - pathergatti_arcade.glb  (historic double-story colonnaded bazaar arcade bay)

Note: Uses trimesh + numpy. Exports standard glTF 2.0 binary (.glb) directly consumable by Three.js GLTFLoader.
"""
import math
from pathlib import Path

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "models" / "landmarks"


def _hex(h: str, alpha: int = 255):
    c = h.lstrip("#")
    return np.array([int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha], dtype=np.uint8)


def _mat(hex_col: str, rough: float = 0.78, metal: float = 0.05, alpha: float = 1.0, emissive=None):
    rgba = _hex(hex_col, int(round(alpha * 255)))
    kw = dict(
        baseColorFactor=rgba.tolist(),
        roughnessFactor=float(rough),
        metallicFactor=float(metal),
    )
    if emissive:
        kw["emissiveFactor"] = [x / 255.0 for x in _hex(emissive)[:3]]
    if alpha < 0.99:
        kw["alphaMode"] = "BLEND"
    return PBRMaterial(**kw)


def _part(mesh: trimesh.Trimesh, mat: PBRMaterial, tx=0, ty=0, tz=0, rot_y=0, rot_x=0):
    m = mesh.copy()
    if rot_x:
        m.apply_transform(trimesh.transformations.rotation_matrix(rot_x, [1, 0, 0]))
    if rot_y:
        m.apply_transform(trimesh.transformations.rotation_matrix(rot_y, [0, 1, 0]))
    if tx or ty or tz:
        m.apply_translation([tx, ty, tz])
    # Assign vertex colors fallback + PBR material for crisp glTF compatibility
    col = np.array(mat.baseColorFactor, dtype=np.uint8)
    m.visual = trimesh.visual.TextureVisuals(material=mat)
    _ = col
    return m


def _box(w, h, d, mat, tx=0, ty=0, tz=0, rot_y=0):
    return _part(trimesh.creation.box(extents=[w, h, d]), mat, tx, ty, tz, rot_y=rot_y)


def _cyl(r, h, mat, tx=0, ty=0, tz=0, sections=16):
    # trimesh cylinder runs along Z by default -> rotate to Y-up
    c = trimesh.creation.cylinder(radius=r, height=h, sections=sections)
    return _part(c, mat, tx, ty, tz, rot_x=math.pi / 2)


def _cone(r_bot, r_top, h, mat, tx=0, ty=0, tz=0, sections=12):
    # Build tapered frustum along Y-up
    angles = np.linspace(0, 2 * math.pi, sections, endpoint=False)
    verts = []
    for a in angles:
        verts.append([math.cos(a) * r_bot, -h / 2, math.sin(a) * r_bot])
    for a in angles:
        verts.append([math.cos(a) * r_top, h / 2, math.sin(a) * r_top])
    verts.append([0, -h / 2, 0])
    verts.append([0, h / 2, 0])
    verts = np.array(verts, dtype=np.float64)
    faces = []
    cb = 2 * sections
    ct = 2 * sections + 1
    for i in range(sections):
        j = (i + 1) % sections
        faces.append([i, sections + i, j])
        faces.append([j, sections + i, sections + j])
        faces.append([cb, i, j])
        faces.append([ct, sections + j, sections + i])
    m = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    return _part(m, mat, tx, ty, tz)


def _bulb_dome(r, h, mat, tx=0, ty=0, tz=0, lat=10, lon=18):
    """Authentic Indo-Islamic lotus/onion bulbous dome."""
    verts = []
    # Bottom ring slightly pinched, swells wide at t=0.35, tapers smoothly to point at t=1.0
    for i in range(lat + 1):
        t = i / lat
        if t < 0.35:
            rad = r * (0.82 + 0.24 * math.sin((t / 0.35) * (math.pi / 2)))
        else:
            u = (t - 0.35) / 0.65
            rad = r * 1.06 * math.cos(u * (math.pi / 2)) ** 1.15
        y = t * h
        for j in range(lon):
            a = (j / lon) * 2 * math.pi
            verts.append([math.cos(a) * rad, y, math.sin(a) * rad])
    verts = np.array(verts, dtype=np.float64)
    faces = []
    for i in range(lat):
        for j in range(lon):
            jn = (j + 1) % lon
            a = i * lon + j
            b = i * lon + jn
            c = (i + 1) * lon + j
            d = (i + 1) * lon + jn
            faces.append([a, c, b])
            faces.append([b, c, d])
    # Close base
    m = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    return _part(m, mat, tx, ty, tz)


def _pointed_arch_wall(width, height, thickness, arch_w, arch_h, mat, tx=0, ty=0, tz=0, rot_y=0):
    """Smoothly triangulated masonry wall panel with a curved Indo-Islamic pointed arch cutout (zero stair-stepping!)."""
    hw = width / 2.0
    ahw = arch_w / 2.0
    ht = thickness / 2.0
    spring_y = arch_h * 0.54

    # Sample curved arch top from left (-ahw, spring_y) -> apex (0, arch_h) -> right (+ahw, spring_y)
    segs = 14
    arch_pts = []
    for s in range(segs + 1):
        t = s / segs
        arch_pts.append((-ahw * ((1.0 - t) ** 0.72), spring_y + (arch_h - spring_y) * math.sin(t * math.pi / 2.0)))
    for s in range(1, segs + 1):
        t = s / segs
        arch_pts.append((ahw * (t ** 0.72), arch_h - (arch_h - spring_y) * (1.0 - math.cos(t * math.pi / 2.0))))

    verts = []
    faces = []

    def add_quad(a, b, c, d):
        idx = len(verts)
        verts.extend([a, b, c, d])
        faces.append([idx, idx + 1, idx + 2])
        faces.append([idx, idx + 2, idx + 3])

    # Smooth spandrel quad strip rising from each curved arch point (x, y) to top edge (x, height)
    for i in range(len(arch_pts) - 1):
        x0, y0 = arch_pts[i]
        x1, y1 = arch_pts[i + 1]
        # Front face (+ht)
        add_quad([x0, y0, ht], [x1, y1, ht], [x1, height, ht], [x0, height, ht])
        # Back face (-ht)
        add_quad([x1, y1, -ht], [x0, y0, -ht], [x0, height, -ht], [x1, height, -ht])
        # Smooth curved inner arch soffit underside
        add_quad([x0, y0, -ht], [x1, y1, -ht], [x1, y1, ht], [x0, y0, ht])
        # Top cap edge
        add_quad([x0, height, ht], [x1, height, ht], [x1, height, -ht], [x0, height, -ht])

    spandrel = _part(trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64), faces=np.array(faces, dtype=np.int64), process=True), mat)
    pier_w = max(0.4, (width - arch_w) / 2.0)
    left_pier = _box(pier_w, height, thickness, mat, -hw + pier_w / 2.0, height / 2.0, 0.0)
    right_pier = _box(pier_w, height, thickness, mat, hw - pier_w / 2.0, height / 2.0, 0.0)
    combined = trimesh.util.concatenate([left_pier, right_pier, spandrel])
    if rot_y:
        combined.apply_transform(trimesh.transformations.rotation_matrix(rot_y, [0, 1, 0]))
    if tx or ty or tz:
        combined.apply_translation([tx, ty, tz])
    return combined


def _export_scene(name: str, parts: list[trimesh.Trimesh]) -> None:
    scene = trimesh.Scene()
    for i, p in enumerate(parts):
        scene.add_geometry(p, node_name=f"{name}_part_{i}")
    out = OUT_DIR / f"{name}.glb"
    data = scene.export(file_type="glb")
    out.write_bytes(data)
    kb = len(data) / 1024.0
    print(f"[GLB] Exported {out.name:24s} ({kb:6.1f} KB, {len(parts):3d} parts)")


def build_charminar():
    """Real documented proportions: ~20m × 20m square plan, ~20m high grand arches, ~56m minaret tip height."""
    cream = _mat("#ead8b8", rough=0.78)
    sand = _mat("#d8bc93", rough=0.82)
    carved = _mat("#bd9467", rough=0.76)
    ivory = _mat("#f7eedc", rough=0.68)
    gold = _mat("#e0b145", rough=0.32, metal=0.78)
    recess = _mat("#3c262b", rough=0.92)
    warm = _mat("#f8c468", rough=0.45, emissive="#d88f28")

    parts = []
    # Stepped lime-granite plinth base (23m × 23m footprint slightly raised)
    parts.append(_box(23.6, 0.7, 23.6, carved, 0, 0.35, 0))
    parts.append(_box(21.4, 0.5, 21.4, sand, 0, 0.95, 0))

    # Four grand open pointed arches framing N, S, E, W (real open vaulted passage!)
    y_base = 1.2
    arch_wall_h = 22.8
    offset = 9.0
    for rot_y, tx, tz in [
        (0, 0, offset),
        (math.pi, 0, -offset),
        (math.pi / 2, offset, 0),
        (-math.pi / 2, -offset, 0),
    ]:
        parts.append(_pointed_arch_wall(20.0, arch_wall_h, 2.2, 11.0, 19.6, cream, tx, y_base, tz, rot_y))
        # Flanking pilasters & projecting cornice moldings
        parts.append(_box(21.0, 0.9, 2.7, carved, tx, y_base + arch_wall_h + 0.3, tz, rot_y))
        # Upper colonnade gallery level (second storey arches!)
        parts.append(_box(20.2, 5.2, 2.0, sand, tx, y_base + arch_wall_h + 3.4, tz, rot_y))
        # 5 decorative recessed pointed niches across upper facade
        for ni in range(-2, 3):
            ox = ni * 3.1
            nx = tx + math.cos(rot_y) * ox
            nz = tz - math.sin(rot_y) * ox
            parts.append(_box(1.6, 2.8, 2.15, recess, nx, y_base + arch_wall_h + 3.2, nz, rot_y))
            parts.append(_box(1.0, 1.8, 2.22, warm, nx, y_base + arch_wall_h + 2.9, nz, rot_y))
        # Merlon parapet cresting above upper arcade
        for mi in range(-4, 5):
            ox = mi * 2.15
            mx = tx + math.cos(rot_y) * ox
            mz = tz - math.sin(rot_y) * ox
            parts.append(_box(1.05, 1.5, 0.9, ivory, mx, y_base + arch_wall_h + 6.7, mz, rot_y))

    # Central vaulted ceiling & terrace slab (leaving bottom open!)
    parts.append(_box(18.6, 1.8, 18.6, sand, 0, y_base + arch_wall_h - 0.6, 0))
    parts.append(_box(19.6, 0.8, 19.6, ivory, 0, y_base + arch_wall_h + 5.8, 0))
    # Subtle warm interior lantern glow hanging inside the central crossing
    parts.append(_cyl(0.6, 1.2, warm, 0, 16.5, 0, sections=10))

    # Historic rooftop upper-floor mosque pavilion (west side of terrace)
    ro_y = y_base + arch_wall_h + 6.2
    parts.append(_box(9.2, 3.6, 14.5, cream, -2.5, ro_y + 1.8, 0))
    parts.append(_box(9.7, 0.6, 15.0, carved, -2.5, ro_y + 3.8, 0))
    parts.append(_bulb_dome(2.9, 3.2, ivory, -2.5, ro_y + 4.1, 0, lat=8, lon=14))
    parts.append(_cyl(0.14, 1.4, gold, -2.5, ro_y + 7.9, 0, sections=8))

    # Four iconic towering corner MINARETS rising to ~56m!
    m_off = 9.4
    for mx, mz in [(-m_off, -m_off), (m_off, -m_off), (-m_off, m_off), (m_off, m_off)]:
        # Lower octagonal plinth drum
        parts.append(_cyl(2.65, 3.0, carved, mx, 1.5, mz, sections=8))
        # Main tall tapering shaft (tiers 1-3)
        parts.append(_cone(2.35, 1.98, 22.0, cream, mx, 14.0, mz, sections=12))
        # Balcony gallery 1 (25m)
        parts.append(_cone(2.05, 2.95, 1.2, carved, mx, 25.4, mz, sections=12))
        parts.append(_cyl(2.98, 1.1, ivory, mx, 26.5, mz, sections=12))
        # Shaft tier 2
        parts.append(_cone(1.92, 1.65, 10.0, cream, mx, 31.8, mz, sections=12))
        # Balcony gallery 2 (37m)
        parts.append(_cone(1.75, 2.55, 1.1, carved, mx, 37.2, mz, sections=12))
        parts.append(_cyl(2.58, 1.0, ivory, mx, 38.2, mz, sections=12))
        # Shaft tier 3
        parts.append(_cone(1.58, 1.38, 7.2, sand, mx, 42.1, mz, sections=12))
        # Top gallery balcony (46m)
        parts.append(_cone(1.45, 2.22, 0.95, carved, mx, 46.1, mz, sections=12))
        parts.append(_cyl(2.24, 0.85, ivory, mx, 47.0, mz, sections=12))
        # Open top lantern cupola drum
        parts.append(_cyl(1.48, 2.3, recess, mx, 48.5, mz, sections=10))
        parts.append(_cyl(1.45, 0.4, warm, mx, 48.5, mz, sections=10))
        # Signature bulbous lotus dome (~50m to 54.5m)
        parts.append(_bulb_dome(1.95, 4.4, ivory, mx, 49.6, mz, lat=10, lon=16))
        # Golden kalash finial reaching ~56m!
        parts.append(_cyl(0.18, 2.1, gold, mx, 54.8, mz, sections=8))
        parts.append(_part(trimesh.creation.icosphere(subdivisions=2, radius=0.38), gold, mx, 55.6, mz))

    _export_scene("charminar", parts)


def build_mecca_masjid():
    """Real documented proportions: ~67m wide × 54m deep hall, ~23m high facade, expansive courtyard & hauz pool."""
    granite = _mat("#bfa88f", rough=0.86)
    dark_g = _mat("#8f765f", rough=0.84)
    carved = _mat("#d9c2a0", rough=0.76)
    ivory = _mat("#f3ead6", rough=0.72)
    recess = _mat("#352726", rough=0.92)
    water = _mat("#2d949e", rough=0.18, metal=0.1, alpha=0.88, emissive="#124249")
    gold = _mat("#d9ad42", rough=0.35, metal=0.72)

    parts = []
    # Wide granite courtyard terrace (front faces East +X toward Charminar plaza)
    parts.append(_box(82.0, 0.55, 74.0, dark_g, 8.0, 0.275, 0))
    # Rectangular ablution hauz pool in front of prayer hall
    parts.append(_box(22.0, 0.9, 14.0, carved, 28.0, 0.65, 0))
    parts.append(_box(20.0, 0.4, 12.0, water, 28.0, 1.0, 0))

    # Main prayer hall mass (depth 42m along X, width 67m along Z, height 18.5m)
    parts.append(_box(32.0, 18.5, 67.0, granite, -14.0, 9.6, 0))
    # Grand projecting eastern triple-arch facade facing +X!
    parts.append(_pointed_arch_wall(67.0, 22.8, 3.6, 13.5, 16.5, carved, 2.5, 0.5, 0, rot_y=math.pi / 2))
    # Two flanking recessed side arch shadows
    for sz in (-20.0, 20.0):
        parts.append(_box(3.8, 12.0, 10.5, recess, 2.9, 6.5, sz))
    # Central dark iwan depth
    parts.append(_box(4.2, 15.5, 12.8, recess, 2.2, 8.2, 0))

    # Roof cornice & merlon parapet cresting across the 67m frontage
    parts.append(_box(36.0, 1.1, 68.5, dark_g, -13.0, 19.3, 0))
    for mz in range(-32, 34, 4):
        parts.append(_box(1.1, 1.8, 1.8, ivory, 3.8, 24.0, mz))

    # Twin iconic front octagonal granite minarets rising above the facade
    for mz in (-32.5, 32.5):
        parts.append(_cyl(3.2, 24.0, granite, 3.0, 12.5, mz, sections=8))
        parts.append(_cone(3.1, 4.1, 1.4, dark_g, 3.0, 24.8, mz, sections=8))
        parts.append(_cyl(3.6, 1.6, carved, 3.0, 26.2, mz, sections=8))
        parts.append(_cyl(2.6, 4.5, dark_g, 3.0, 29.0, mz, sections=8))
        parts.append(_bulb_dome(3.2, 5.2, ivory, 3.0, 31.2, mz, lat=10, lon=14))
        parts.append(_cyl(0.22, 2.0, gold, 3.0, 37.2, mz, sections=8))

    # Low sculpted rooftop domes across prayer hall
    for dz in (-18.0, 0.0, 18.0):
        parts.append(_bulb_dome(5.2, 4.6, ivory, -14.0, 19.8, dz, lat=8, lon=14))

    _export_scene("mecca_masjid", parts)


def build_gulzar_houz():
    """Historic octagonal tiered cistern fountain in the center of Char Kaman."""
    stone = _mat("#d8bf9b", rough=0.8)
    rim = _mat("#b9946b", rough=0.76)
    ivory = _mat("#f3e8d2", rough=0.68)
    water = _mat("#30a7b2", rough=0.16, metal=0.08, alpha=0.88, emissive="#155761")
    gold = _mat("#e0b248", rough=0.35, metal=0.7)

    parts = []
    # Stepped octagonal granite plaza base
    parts.append(_cyl(9.2, 0.4, rim, 0, 0.2, 0, sections=8))
    parts.append(_cyl(7.2, 0.55, stone, 0, 0.65, 0, sections=8))
    # Outer cistern rim wall + shimmering water pool
    parts.append(_cyl(6.4, 1.15, rim, 0, 1.35, 0, sections=8))
    parts.append(_cyl(5.8, 0.35, water, 0, 1.82, 0, sections=8))
    # Tiered carved fountain pedestal
    parts.append(_cyl(1.85, 2.4, stone, 0, 2.8, 0, sections=8))
    parts.append(_cone(2.8, 3.3, 0.65, ivory, 0, 4.1, 0, sections=12))
    parts.append(_cyl(1.15, 2.0, rim, 0, 5.2, 0, sections=8))
    parts.append(_cone(1.6, 2.2, 0.55, ivory, 0, 6.25, 0, sections=12))
    parts.append(_bulb_dome(0.75, 1.4, gold, 0, 6.6, 0, lat=8, lon=12))
    parts.append(_cyl(0.14, 1.2, gold, 0, 8.2, 0, sections=8))
    _export_scene("gulzar_houz", parts)


def build_kaman_arch():
    """Char Kaman monumental pointed gateway arch (vehicles ride right underneath!)."""
    cream = _mat("#e6d1ae", rough=0.78)
    carved = _mat("#b98f61", rough=0.8)
    ivory = _mat("#f7eedc", rough=0.7)
    parts = []
    parts.append(_pointed_arch_wall(20.0, 18.0, 4.4, 12.2, 13.8, cream, 0, 0, 0, 0))
    parts.append(_box(21.4, 1.1, 5.1, carved, 0, 18.4, 0))
    for mx in range(-9, 10, 3):
        parts.append(_box(1.1, 1.5, 1.3, ivory, mx, 19.6, 0))
    _export_scene("kaman_arch", parts)


def build_pathergatti_arcade():
    """Historic double-story arched bazaar colonnade bay for Pathergatti & old market streets."""
    cream = _mat("#ebd8b7", rough=0.8)
    trim = _mat("#b88c5f", rough=0.78)
    recess = _mat("#3c2a2c", rough=0.92)
    parts = []
    # Ground open arcade bay
    parts.append(_pointed_arch_wall(8.0, 5.2, 1.1, 4.8, 4.1, cream, 0, 0, 0, 0))
    # Projecting chajja eave + upper cornice
    parts.append(_box(8.2, 0.45, 2.2, trim, 0, 5.35, 0.55))
    # Second floor gallery facade with twin arched windows
    parts.append(_box(8.0, 4.4, 1.0, cream, 0, 7.6, -0.05))
    for wx in (-1.9, 1.9):
        parts.append(_box(2.0, 2.6, 1.12, recess, wx, 7.5, -0.05))
    parts.append(_box(8.2, 0.65, 1.4, trim, 0, 10.0, 0))
    _export_scene("pathergatti_arcade", parts)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_charminar()
    build_mecca_masjid()
    build_gulzar_houz()
    build_kaman_arch()
    build_pathergatti_arcade()
    print(f"[OK] All custom GLB landmark models saved in {OUT_DIR}")


if __name__ == "__main__":
    main()
