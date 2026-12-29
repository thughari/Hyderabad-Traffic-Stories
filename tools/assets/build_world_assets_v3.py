"""
build_world_assets_v3.py
Procedural AAA-style 3D asset library generator for Gachibowli, Hyderabad (Godot 4 MultiMesh-ready!).
Produces real geometry (flared roots, curved trunks, forked branches, layered foliage cards, sculpted
granite outcrops, street furniture, TSRTC bus shelters, LED streetlights, rooftop AC/water tanks)
in assets/models/world_v3/.
"""
import math
import random
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "models" / "world_v3"
OUT.mkdir(parents=True, exist_ok=True)


def _tube_along(pts, radii, sides=7):
    """Builds a smooth tapering curved cylinder mesh with UV coordinates along a 3D spine."""
    pts = [np.asarray(p, dtype=np.float32) for p in pts]
    verts, faces, uvs = [], [], []
    cum = 0.0
    for i, p in enumerate(pts):
        if i > 0:
            cum += float(np.linalg.norm(p - pts[i - 1]))
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t = t / (np.linalg.norm(t) + 1e-6)
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32) if abs(t[1]) < 0.92 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        u = np.cross(t, up); u /= (np.linalg.norm(u) + 1e-6)
        v = np.cross(t, u)
        r = radii[i]
        for s in range(sides + 1):
            ang = (s / sides) * math.tau
            off = (math.cos(ang) * u + math.sin(ang) * v) * r
            verts.append(p + off)
            uvs.append((s / sides, cum * 0.45))
    stride = sides + 1
    for i in range(len(pts) - 1):
        for s in range(sides):
            a = i * stride + s
            b = a + 1
            c = a + stride + 1
            d = a + stride
            faces.append((a, d, c))
            faces.append((a, c, b))
    return np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.int32), np.asarray(uvs, dtype=np.float32)


def _merge_parts(parts):
    vs, fs, uvs, off = [], [], [], 0
    for v, f, uv in parts:
        vs.append(v); fs.append(f + off); uvs.append(uv); off += len(v)
    m = trimesh.Trimesh(vertices=np.vstack(vs), faces=np.vstack(fs), process=False)
    m.visual = trimesh.visual.TextureVisuals(uv=np.vstack(uvs))
    return m


def _curved_leaf_card(center, yaw, pitch, roll, size):
    """Slightly arched 2x2 grid foliage card so cards catch sunlight naturally from all angles!"""
    hs = size * 0.5
    local = [
        (-hs, -hs, -size * 0.09), (0.0, -hs, 0.0), (hs, -hs, -size * 0.09),
        (-hs, 0.0, 0.02),         (0.0, 0.0, size * 0.14), (hs, 0.0, 0.02),
        (-hs, hs, -size * 0.11),  (0.0, hs, 0.0),  (hs, hs, -size * 0.11),
    ]
    uv = [(0, 1), (0.5, 1), (1, 1), (0, 0.5), (0.5, 0.5), (1, 0.5), (0, 0), (0.5, 0), (1, 0)]
    rot = trimesh.transformations.euler_matrix(pitch, yaw, roll, axes="rxyz")[:3, :3]
    verts = np.asarray([rot @ np.asarray(p) + np.asarray(center) for p in local], dtype=np.float32)
    faces = np.asarray([
        (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4),
        (3, 4, 7), (3, 7, 6), (4, 5, 8), (4, 8, 7),
    ], dtype=np.int32)
    return verts, faces, np.asarray(uv, dtype=np.float32)


def build_branching_tree(fn: str, seed: int, height: float, crown_spread: float, trunk_r: float, n_limbs: int, card_size: float, cards_per_limb: int):
    rng = random.Random(seed)
    bark_parts, leaf_parts = [], []

    # 1. Flared surface root buttresses gripping the earth!
    for r_i in range(4):
        ra = r_i * (math.tau / 4.0) + rng.uniform(-0.3, 0.3)
        r_pts = [
            (math.cos(ra) * trunk_r * 0.35, 0.72, math.sin(ra) * trunk_r * 0.35),
            (math.cos(ra) * trunk_r * 1.45, 0.24, math.sin(ra) * trunk_r * 1.45),
            (math.cos(ra) * trunk_r * 2.55, -0.10, math.sin(ra) * trunk_r * 2.55),
        ]
        bark_parts.append(_tube_along(r_pts, [trunk_r * 0.55, trunk_r * 0.34, trunk_r * 0.14], sides=5))

    # 2. Organic gently curving main trunk
    lean_x = rng.uniform(-0.28, 0.28)
    lean_z = rng.uniform(-0.28, 0.28)
    fork_h = height * rng.uniform(0.36, 0.48)
    trunk_pts = [
        (0.0, -0.12, 0.0),
        (lean_x * 0.25, fork_h * 0.25, lean_z * 0.25),
        (lean_x * 0.65, fork_h * 0.62, lean_z * 0.65),
        (lean_x, fork_h, lean_z),
    ]
    bark_parts.append(_tube_along(trunk_pts, [trunk_r * 1.45, trunk_r * 1.0, trunk_r * 0.84, trunk_r * 0.70], sides=8))
    top = np.asarray(trunk_pts[-1])

    # 3. Primary forked limbs + secondary branches + lush layered foliage cards
    for l_i in range(n_limbs):
        ang = (l_i / n_limbs) * math.tau + rng.uniform(-0.26, 0.26)
        reach = crown_spread * rng.uniform(0.75, 1.08)
        end_y = height * rng.uniform(0.72, 0.94)
        mid = top + np.array([math.cos(ang) * reach * 0.52, (end_y - fork_h) * 0.58, math.sin(ang) * reach * 0.52])
        end = top + np.array([math.cos(ang) * reach, end_y - fork_h, math.sin(ang) * reach])
        bark_parts.append(_tube_along([top, mid, end], [trunk_r * 0.52, trunk_r * 0.30, trunk_r * 0.12], sides=6))

        # 2 secondary forked twigs per primary limb
        for s_i in (-1, 1):
            sa = ang + s_i * rng.uniform(0.42, 0.82)
            sr = crown_spread * rng.uniform(0.32, 0.52)
            twig_end = mid + np.array([math.cos(sa) * sr, rng.uniform(1.0, 2.5), math.sin(sa) * sr])
            bark_parts.append(_tube_along([mid, twig_end], [trunk_r * 0.22, trunk_r * 0.08], sides=5))
            # Foliage cards clustered organically around twig tip
            for _ in range(max(2, cards_per_limb // 2)):
                off = np.array([rng.uniform(-1.3, 1.3), rng.uniform(-0.55, 1.25), rng.uniform(-1.3, 1.3)])
                leaf_parts.append(_curved_leaf_card(twig_end + off, rng.uniform(0, math.tau), rng.uniform(-0.75, 0.75), rng.uniform(-0.6, 0.6), card_size * rng.uniform(0.78, 1.22)))

        # Foliage cards around primary limb end
        for _ in range(cards_per_limb):
            off = np.array([rng.uniform(-1.4, 1.4), rng.uniform(-0.6, 1.4), rng.uniform(-1.4, 1.4)])
            leaf_parts.append(_curved_leaf_card(end + off, rng.uniform(0, math.tau), rng.uniform(-0.78, 0.78), rng.uniform(-0.6, 0.6), card_size * rng.uniform(0.84, 1.25)))

    # Crown apex filler cards
    apex = np.array([lean_x, height * 0.90, lean_z])
    for _ in range(8):
        off = np.array([rng.uniform(-crown_spread * 0.38, crown_spread * 0.38), rng.uniform(-0.8, 1.2), rng.uniform(-crown_spread * 0.38, crown_spread * 0.38)])
        leaf_parts.append(_curved_leaf_card(apex + off, rng.uniform(0, math.tau), rng.uniform(-0.9, 0.9), rng.uniform(-0.5, 0.5), card_size * rng.uniform(0.95, 1.32)))

    sc = trimesh.Scene()
    sc.add_geometry(_merge_parts(bark_parts), node_name="bark")
    sc.add_geometry(_merge_parts(leaf_parts), node_name="foliage")
    sc.export(OUT / fn)
    print(f"[ASSET] {fn:24s} bark_tris={sum(len(p[1]) for p in bark_parts):4d} leaf_tris={sum(len(p[1]) for p in leaf_parts):4d}")


def build_royal_palm(fn: str = "tree_palm.glb"):
    rng = random.Random(303)
    h = 11.2
    pts = [(math.sin(t * 1.4) * 0.55, t * h - 0.12, math.cos(t * 1.2) * 0.25) for t in np.linspace(0, 1, 9)]
    rads = [0.46 - t * 0.20 + (0.04 if i % 2 == 0 else 0.0) for i, t in enumerate(np.linspace(0, 1, 9))]
    bark = _merge_parts([_tube_along(pts, rads, sides=8)])

    top = np.asarray(pts[-1])
    fronds = []
    for i in range(12):
        yaw = (i / 12.0) * math.tau + rng.uniform(-0.14, 0.14)
        droop = 0.25 if i % 2 == 0 else 0.58
        flen = rng.uniform(3.4, 4.4)
        fw = 1.45
        vs, fs, uv = [], [], []
        for s in range(6):
            t = s / 5.0
            dist = t * flen
            y_off = math.sin(t * math.pi * 0.72) * 1.0 - (t ** 1.8) * (1.2 + droop * 1.6)
            w_loc = fw * 0.5 * (0.35 + 0.65 * math.sin(t * math.pi * 0.85))
            pL = np.array([-w_loc, y_off, dist])
            pR = np.array([w_loc, y_off, dist])
            rot = trimesh.transformations.rotation_matrix(yaw, [0, 1, 0])[:3, :3]
            vs.append(rot @ pL + top); uv.append((0.0, 1.0 - t))
            vs.append(rot @ pR + top); uv.append((1.0, 1.0 - t))
        for s in range(5):
            a = s * 2
            fs.append((a, a + 1, a + 3)); fs.append((a, a + 3, a + 2))
        fronds.append((np.asarray(vs, dtype=np.float32), np.asarray(fs, dtype=np.int32), np.asarray(uv, dtype=np.float32)))

    sc = trimesh.Scene()
    sc.add_geometry(bark, node_name="bark")
    sc.add_geometry(_merge_parts(fronds), node_name="foliage")
    sc.export(OUT / fn)
    print(f"[ASSET] {fn:24s} frond_cards=12")


def build_shrub_and_grass():
    rng = random.Random(505)
    # Multi-card lush rounded shrub
    sh_parts = []
    for i in range(9):
        a = (i / 9.0) * math.tau + rng.uniform(-0.2, 0.2)
        off = (math.cos(a) * rng.uniform(0.1, 0.45), rng.uniform(0.45, 0.88), math.sin(a) * rng.uniform(0.1, 0.45))
        sh_parts.append(_curved_leaf_card(off, a + rng.uniform(-0.5, 0.5), rng.uniform(-0.55, 0.45), rng.uniform(-0.3, 0.3), rng.uniform(1.05, 1.45)))
    _merge_parts(sh_parts).export(OUT / "shrub_bush.glb")

    # 3-way crossed curved grass tuft card (classic crisp AAA ground grass!)
    g_parts = []
    for i in range(3):
        yaw = i * (math.pi / 3.0)
        rot = trimesh.transformations.rotation_matrix(yaw, [0, 1, 0])[:3, :3]
        hs = 0.58; hh = 0.65
        pts = [(-hs, 0, 0), (hs, 0, 0), (hs, hh, 0.08), (-hs, hh, 0.08)]
        vs = np.asarray([rot @ np.asarray(p) for p in pts], dtype=np.float32)
        fs = np.asarray([(0, 1, 2), (0, 2, 3)], dtype=np.int32)
        uv = np.asarray([(0, 1), (1, 1), (1, 0), (0, 0)], dtype=np.float32)
        g_parts.append((vs, fs, uv))
    _merge_parts(g_parts).export(OUT / "grass_clump.glb")
    print("[ASSET] shrub_bush.glb & grass_clump.glb ready!")


def build_deccan_boulder():
    """Sculpted rounded Gachibowli Deccan granite outcrop (stacked organic noise-displaced rock!)."""
    rng = np.random.default_rng(77)
    parts = []
    for (ox, oy, oz, sx, sy, sz, seed_p) in [
        (0.0, 1.05, 0.0, 2.8, 1.65, 2.3, 1),
        (1.65, 0.65, 0.85, 1.75, 1.15, 1.55, 2),
        (-1.45, 0.50, -0.75, 1.55, 0.95, 1.40, 3),
    ]:
        sp = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
        v = sp.vertices.copy()
        # Smooth organic rock ridges using trigonometric octaves
        p = v * 2.1 + seed_p * 1.7
        disp = 1.0 + 0.14 * np.sin(p[:, 0] * 1.9 + p[:, 1]) + 0.11 * np.cos(p[:, 2] * 2.3 - p[:, 0]) + 0.06 * np.sin(p[:, 1] * 4.1 + p[:, 2] * 3.0)
        v *= disp[:, None]
        v[:, 0] *= sx; v[:, 1] *= sy; v[:, 2] *= sz
        # Slightly flatten underside so boulder sits solidly into earth!
        v[:, 1] = np.maximum(v[:, 1], -0.45) + oy
        v[:, 0] += ox; v[:, 2] += oz
        sp.vertices = v
        uv = np.column_stack([(v[:, 0] + v[:, 2]) * 0.18, v[:, 1] * 0.25]).astype(np.float32)
        parts.append((v.astype(np.float32), sp.faces.astype(np.int32), uv))
    _merge_parts(parts).export(OUT / "boulder_granite.glb")
    print("[ASSET] boulder_granite.glb ready!")


def build_street_props():
    # 1. Galvanized LED Streetlight Pole (tall curved arm + luminaire head + glow lens)
    pole_pts = [(0, -0.1, 0), (0, 6.2, 0), (0.35, 7.1, 0), (1.35, 7.55, 0), (2.25, 7.62, 0)]
    pole_r = [0.16, 0.10, 0.09, 0.07, 0.06]
    pv, pf, puv = _tube_along(pole_pts, pole_r, sides=8)
    head = trimesh.creation.box(extents=[0.78, 0.16, 0.36])
    head.apply_translation([2.55, 7.58, 0.0])
    sc_l = trimesh.Scene()
    sc_l.add_geometry(_merge_parts([(pv, pf, puv), (head.vertices.astype(np.float32), head.faces.astype(np.int32), np.zeros((len(head.vertices), 2), dtype=np.float32))]), node_name="pole")
    lamp = trimesh.creation.box(extents=[0.62, 0.06, 0.26])
    lamp.apply_translation([2.55, 7.49, 0.0])
    sc_l.add_geometry(lamp, node_name="lamp")
    sc_l.export(OUT / "street_light.glb")

    # 2. Authentic TSRTC Bus Shelter (curved roof + steel pillars + bench + route board!)
    parts_metal = []
    for x in (-2.4, 2.4):
        for z in (-0.9, 0.85):
            col = trimesh.creation.cylinder(radius=0.07, height=2.75, sections=8)
            col.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
            col.apply_translation([x, 1.38, z])
            parts_metal.append(col)
    roof = trimesh.creation.box(extents=[5.6, 0.14, 2.35])
    roof.apply_translation([0.0, 2.82, 0.0])
    parts_metal.append(roof)
    back = trimesh.creation.box(extents=[4.9, 1.75, 0.08])
    back.apply_translation([0.0, 1.25, -0.88])
    parts_metal.append(back)
    bench = trimesh.creation.box(extents=[3.6, 0.12, 0.52])
    bench.apply_translation([0.0, 0.52, -0.45])
    parts_metal.append(bench)
    sc_b = trimesh.Scene()
    sc_b.add_geometry(trimesh.util.concatenate(parts_metal), node_name="frame")
    board = trimesh.creation.box(extents=[3.2, 0.88, 0.12])
    board.apply_translation([0.0, 3.30, 0.82])
    sc_b.add_geometry(board, node_name="board")
    sc_b.export(OUT / "bus_shelter.glb")

    # 3. Rooftop Equipment Pack (AC chiller bank + black Sintex water tank + elevator penthouse!)
    ac = trimesh.creation.box(extents=[2.8, 1.45, 1.6])
    ac.apply_translation([0.0, 0.72, 0.0])
    tank = trimesh.creation.cylinder(radius=0.78, height=1.65, sections=12)
    tank.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
    tank.apply_translation([2.4, 0.82, 0.2])
    pent = trimesh.creation.box(extents=[3.4, 2.6, 3.2])
    pent.apply_translation([-2.8, 1.3, 0.0])
    sc_r = trimesh.Scene()
    sc_r.add_geometry(ac, node_name="ac_unit")
    sc_r.add_geometry(tank, node_name="water_tank")
    sc_r.add_geometry(pent, node_name="penthouse")
    sc_r.export(OUT / "rooftop_pack.glb")

    # 4. Concrete Roadside Bench
    seat = trimesh.creation.box(extents=[1.85, 0.12, 0.56]); seat.apply_translation([0, 0.48, 0])
    b_back = trimesh.creation.box(extents=[1.85, 0.42, 0.10]); b_back.apply_translation([0, 0.74, -0.22])
    leg1 = trimesh.creation.box(extents=[0.18, 0.48, 0.50]); leg1.apply_translation([-0.72, 0.24, 0])
    leg2 = trimesh.creation.box(extents=[0.18, 0.48, 0.50]); leg2.apply_translation([0.72, 0.24, 0])
    trimesh.util.concatenate([seat, b_back, leg1, leg2]).export(OUT / "bench_concrete.glb")

    # 5. Twin Swachh Hyderabad Dustbins (Green wet + Blue dry!)
    gb = trimesh.creation.cylinder(radius=0.22, height=0.78, sections=10); gb.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0])); gb.apply_translation([-0.32, 0.39, 0])
    bb = trimesh.creation.cylinder(radius=0.22, height=0.78, sections=10); bb.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0])); bb.apply_translation([0.32, 0.39, 0])
    sc_d = trimesh.Scene(); sc_d.add_geometry(gb, node_name="bin_green"); sc_d.add_geometry(bb, node_name="bin_blue")
    sc_d.export(OUT / "swachh_bins.glb")

    # 6. Utility Electrical Transformer Box + Steel Bollards
    ub = trimesh.creation.box(extents=[1.35, 1.65, 0.95]); ub.apply_translation([0, 0.82, 0])
    ub.export(OUT / "utility_box.glb")

    print("[ASSET] Street lights, TSRTC bus shelter, rooftop pack, benches, Swachh bins, utility box ready!")


if __name__ == "__main__":
    build_branching_tree("tree_neem.glb", 11, height=9.2, crown_spread=3.9, trunk_r=0.38, n_limbs=5, card_size=3.2, cards_per_limb=4)
    build_branching_tree("tree_raintree.glb", 22, height=11.4, crown_spread=6.0, trunk_r=0.52, n_limbs=6, card_size=3.8, cards_per_limb=5)
    build_branching_tree("tree_gulmohar.glb", 33, height=8.6, crown_spread=4.7, trunk_r=0.34, n_limbs=5, card_size=3.1, cards_per_limb=4)
    build_royal_palm()
    build_shrub_and_grass()
    build_deccan_boulder()
    build_street_props()
    print("[OK] Complete Gachibowli world_v3 asset library built!")
