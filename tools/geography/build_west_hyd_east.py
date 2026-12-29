"""
build_west_hyd_east.py
Builds the REAL East West-Hyderabad Expansion Pack (`assets/models/west_hyd/`) seamlessly aligned
to our Gachibowli origin (78.3645° E, 17.4395° N):
  - HITEC City (Cyber Towers custom rotunda landmark + HITEC City Flyover)
  - Durgam Cheruvu Lake (real OSM polygon)
  - Custom Iconic Durgam Cheruvu Cable-Stayed Bridge (dual concrete pylons + fanned glowing stay cables!)
  - Inorbit Mall Road, Madhapur 100 Ft Rd, Peddamma Gudi, Jubilee Hills Rd 36 & Check Post
  - Continuous Hyderabad Metro Blue Line viaduct (Raidurg -> HITEC -> Durgam -> Madhapur -> Jubilee Hills!)
  - Major real OSM IT/commercial/high-rise buildings (capped & optimized for GTX 1650!)
"""
import json
import math
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import trimesh

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "assets" / "geographic" / "raw" / "west_hyd_east_osm.json"
OUT = ROOT / "assets" / "models" / "west_hyd"
OUT.mkdir(parents=True, exist_ok=True)

TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True)
OX, OY = TO_UTM.transform(78.3645, 17.4395)

HW_WIDTHS = {
    "motorway": 20.0, "motorway_link": 11.5,
    "trunk": 18.0, "trunk_link": 11.0,
    "primary": 16.5, "primary_link": 10.2,
    "secondary": 14.0, "secondary_link": 9.2,
    "tertiary": 11.0,
}


def w2g(lon: float, lat: float):
    x, y = TO_UTM.transform(lon, lat)
    return (x - OX, -(y - OY))


def iter_polys(geom):
    if geom is None or geom.is_empty:
        return
    if isinstance(geom, Polygon):
        yield geom
    elif hasattr(geom, "geoms"):
        for g in geom.geoms:
            yield from iter_polys(g)


def flat_mesh(geom, y: float, uv_scale: float = 0.08, tol: float = 0.8) -> trimesh.Trimesh:
    vs, fs, uvs, off = [], [], [], 0
    for poly in iter_polys(geom):
        p = poly.simplify(tol, preserve_topology=True).buffer(0)
        for sp in iter_polys(p):
            if sp.area < 4.0:
                continue
            try:
                tc = shapely.constrained_delaunay_triangles(sp)
            except Exception:
                continue
            for tg in tc.geoms:
                if not isinstance(tg, Polygon):
                    continue
                c = list(tg.exterior.coords)
                if len(c) < 4:
                    continue
                p0, p1, p2 = c[0], c[1], c[2]
                if not sp.contains(Point((p0[0] + p1[0] + p2[0]) / 3.0, (p0[1] + p1[1] + p2[1]) / 3.0)):
                    continue
                if (p1[1] - p0[1]) * (p2[0] - p0[0]) - (p1[0] - p0[0]) * (p2[1] - p0[1]) < 0:
                    p1, p2 = p2, p1
                vs.extend([(p0[0], y, p0[1]), (p1[0], y, p1[1]), (p2[0], y, p2[1])])
                uvs.extend([(p0[0] * uv_scale, p0[1] * uv_scale), (p1[0] * uv_scale, p1[1] * uv_scale), (p2[0] * uv_scale, p2[1] * uv_scale)])
                fs.append((off, off + 1, off + 2))
                off += 3
    if not fs:
        return trimesh.Trimesh()
    V = np.asarray(vs, dtype=np.float32)
    N = np.tile(np.array([[0.0, 1.0, 0.0]], dtype=np.float32), (len(V), 1))
    m = trimesh.Trimesh(vertices=V, faces=np.asarray(fs, dtype=np.int32), vertex_normals=N, process=False)
    m.visual = trimesh.visual.TextureVisuals(uv=np.asarray(uvs, dtype=np.float32))
    return m


def add_ribbon(pts, half_w, y_elev, thick, bar_h, deck_v, deck_f, deck_off, conc_v, conc_f, conc_off, add_piers=True, pier_step=44.0):
    acc = 0.0
    next_p = 28.0
    total = sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][1]-pts[i][1]) for i in range(len(pts)-1))
    for k in range(len(pts) - 1):
        ax, az = pts[k]; bx, bz = pts[k + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.8:
            continue
        nx, nz = -dz / L, dx / L
        # Smooth ground ramps at start & end of elevated bridge spans
        t0, t1 = acc / max(1.0, total), (acc + L) / max(1.0, total)
        ya = 0.08 + (y_elev - 0.08) * min(1.0, min(t0, 1.0 - t0) / 0.08)
        yb = 0.08 + (y_elev - 0.08) * min(1.0, min(t1, 1.0 - t1) / 0.08)
        deck_v.append(np.asarray([(ax+nx*half_w, ya, az+nz*half_w), (ax-nx*half_w, ya, az-nz*half_w),
                                  (bx-nx*half_w, yb, bz-nz*half_w), (bx+nx*half_w, yb, bz+nz*half_w)], dtype=np.float32))
        deck_f.append(np.asarray([(deck_off, deck_off+1, deck_off+2), (deck_off, deck_off+2, deck_off+3)], dtype=np.int32))
        deck_off += 4
        for s_dir in (1.0, -1.0):
            s = s_dir * (half_w + 0.3)
            conc_v.append(np.asarray([(ax+nx*s, ya-thick, az+nz*s), (bx+nx*s, yb-thick, bz+nz*s),
                                      (bx+nx*s, yb+bar_h, bz+nz*s), (ax+nx*s, ya+bar_h, az+nz*s)], dtype=np.float32))
            conc_f.append(np.asarray([(conc_off, conc_off+1, conc_off+2), (conc_off, conc_off+2, conc_off+3)], dtype=np.int32))
            conc_off += 4
        conc_v.append(np.asarray([(ax+nx*half_w, ya-thick, az+nz*half_w), (ax-nx*half_w, ya-thick, az-nz*half_w),
                                  (bx-nx*half_w, yb-thick, bz-nz*half_w), (bx+nx*half_w, yb-thick, bz+nz*half_w)], dtype=np.float32))
        conc_f.append(np.asarray([(conc_off, conc_off+1, conc_off+2), (conc_off, conc_off+2, conc_off+3)], dtype=np.int32))
        conc_off += 4
        if add_piers:
            while acc + L >= next_p and next_p < total - 24.0:
                fr = (next_p - acc) / L
                px, pz = ax + dx * fr, az + dz * fr
                py = ya + (yb - ya) * fr
                if py > 3.6:
                    pier = trimesh.creation.cylinder(radius=1.1, height=py - thick, sections=10)
                    pier.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
                    pier.apply_translation([px, (py - thick) * 0.5, pz])
                    conc_v.append(pier.vertices.astype(np.float32))
                    conc_f.append(pier.faces.astype(np.int32) + conc_off)
                    conc_off += len(pier.vertices)
                next_p += pier_step
        acc += L
    return deck_off, conc_off


def build_cable_stayed_bridge(center_xz, bridge_yaw: float):
    """Builds Hyderabad's iconic Durgam Cheruvu Cable-Stayed Bridge (dual pylons + fanned lit stay cables!)"""
    cx, cz = center_xz
    pylon_parts = []
    cable_parts = []
    lamp_parts = []

    pylon_h = 46.0
    deck_y = 9.6
    half_span = 116.0
    # Dual curved A-frame concrete towers on both sides of the central lake span!
    for s_side in (-1.0, 1.0):
        px = s_side * 12.2
        leg1 = trimesh.creation.box(extents=[2.4, pylon_h, 3.8])
        leg1.apply_transform(trimesh.transformations.rotation_matrix(-0.08 * s_side, [0, 0, 1]))
        leg1.apply_translation([px * 0.85, pylon_h * 0.5, 0.0])
        pylon_parts.append(leg1)
    # Crossbeams uniting the iconic blue-lit pylon arch!
    for cy in (19.0, 34.0, 44.5):
        cb = trimesh.creation.box(extents=[21.5 if cy < 25 else (19.5 if cy < 38 else 16.5), 2.6, 3.2])
        cb.apply_translation([0.0, cy, 0.0])
        pylon_parts.append(cb)

    # Fanned white/blue-lit stay cables sweeping cleanly down to both carriageways!
    for s_side in (-1.0, 1.0):
        for ci in range(13):
            frac = ci / 12.0
            anchor_y = 24.0 + frac * 19.5
            for end_dir in (-1.0, 1.0):
                z_deck = end_dir * (22.0 + frac * half_span)
                p0 = np.array([s_side * 9.8, anchor_y, 0.0])
                p1 = np.array([s_side * 10.6, deck_y + 0.5, z_deck])
                vec = p1 - p0
                L = float(np.linalg.norm(vec))
                cab = trimesh.creation.cylinder(radius=0.14, height=L, sections=5)
                rot = trimesh.geometry.align_vectors([0, 0, 1], vec / L)
                cab.apply_transform(rot)
                cab.apply_translation((p0 + p1) * 0.5)
                cable_parts.append(cab)

    # Warm amber bridge deck streetlamps along the entire main span!
    for z_l in np.linspace(-half_span - 20.0, half_span + 20.0, 15):
        for s_side in (-1.0, 1.0):
            gl = trimesh.creation.icosphere(subdivisions=1, radius=0.45)
            gl.apply_translation([s_side * 10.8, deck_y + 6.8, float(z_l)])
            lamp_parts.append(gl)

    # Also build twin pylon cap solid span matching main bridge!
    sc = trimesh.Scene()
    T = trimesh.transformations.compose_matrix(translate=[cx, 0.0, cz], angles=[0.0, bridge_yaw, 0.0])
    py = trimesh.util.concatenate(pylon_parts); py.apply_transform(T)
    cb_all = trimesh.util.concatenate(cable_parts); cb_all.apply_transform(T)
    lp_all = trimesh.util.concatenate(lamp_parts); lp_all.apply_transform(T)
    sc.add_geometry(py, node_name="pylons")
    sc.add_geometry(cb_all, node_name="cables")
    sc.add_geometry(lp_all, node_name="lamps")
    sc.export(OUT / "cable_bridge_pylons.glb")
    print(f"[LANDMARK] Built iconic Durgam Cheruvu Cable-Stayed Bridge @ ({cx:.1f}, {cz:.1f}), yaw={math.degrees(bridge_yaw):.1f}°!")


def build_cyber_towers(center_xz):
    """Iconic 4-quadrant circular glass Cyber Towers rotunda landmark @ exact OSM coords!"""
    cx, cz = center_xz
    glass_parts = []
    white_parts = []
    # 4 curved quadrant office wings arranged around a central hollow rotunda
    for q in range(4):
        ang = q * (math.pi * 0.5) + 0.35
        wing = trimesh.creation.box(extents=[24.0, 38.0, 13.5])
        wing.apply_translation([math.cos(ang) * 21.0, 19.0, math.sin(ang) * 21.0])
        wing.apply_transform(trimesh.transformations.rotation_matrix(-ang, [0, 1, 0]))
        glass_parts.append(wing)
    # Signature circular crown ring + central blue rotunda core + spire!
    core = trimesh.creation.cylinder(radius=16.5, height=44.0, sections=20)
    core.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
    core.apply_translation([0.0, 22.0, 0.0])
    glass_parts.append(core)
    ring1 = trimesh.creation.cylinder(radius=30.0, height=3.2, sections=24)
    ring1.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
    ring1.apply_translation([0.0, 39.5, 0.0])
    white_parts.append(ring1)
    ring2 = trimesh.creation.cylinder(radius=22.0, height=2.6, sections=24)
    ring2.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
    ring2.apply_translation([0.0, 45.0, 0.0])
    white_parts.append(ring2)
    spire = trimesh.creation.cylinder(radius=0.8, height=18.0, sections=8)
    spire.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
    spire.apply_translation([0.0, 54.0, 0.0])
    white_parts.append(spire)

    sc = trimesh.Scene()
    g = trimesh.util.concatenate(glass_parts); g.apply_translation([cx, 0.0, cz])
    w = trimesh.util.concatenate(white_parts); w.apply_translation([cx, 0.0, cz])
    sc.add_geometry(g, node_name="cyber_glass")
    sc.add_geometry(w, node_name="cyber_crown")
    sc.export(OUT / "cyber_towers.glb")
    print(f"[LANDMARK] Built iconic Cyber Towers rotunda @ ({cx:.1f}, {cz:.1f})!")


def main():
    osm = json.loads(RAW.read_text(encoding="utf-8"))
    els = osm["elements"]
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in els if e["type"] == "node"}

    road_polys = []
    water_polys = []
    deck_v, deck_f, deck_off = [], [], 0
    conc_v, conc_f, conc_off = [], [], 0
    metro_dv, metro_df, metro_doff = [], [], 0
    metro_cv, metro_cf, metro_coff = [], [], 0
    bldg_cands = []
    cable_pts = None

    landmarks_out = [
        {"key": "cable_bridge", "name": "Durgam Cheruvu Cable Bridge", "x": 3040.0, "z": 860.0, "h": 46.0, "cat": "landmark"},
        {"key": "cyber_towers", "name": "Cyber Towers", "x": 1679.6, "z": -1214.5, "h": 54.0, "cat": "it"},
        {"key": "hitec_metro", "name": "HITEC City Metro", "x": 1995.3, "z": -1025.3, "h": 14.0, "cat": "civic"},
        {"key": "durgam_metro", "name": "Durgam Cheruvu Metro", "x": 2457.4, "z": -347.9, "h": 14.0, "cat": "civic"},
        {"key": "madhapur_metro", "name": "Madhapur Metro", "x": 3814.9, "z": 299.9, "h": 14.0, "cat": "civic"},
        {"key": "peddamma_gudi", "name": "Peddamma Gudi", "x": 4649.6, "z": 1043.6, "h": 14.0, "cat": "civic"},
        {"key": "jubilee_checkpost", "name": "Jubilee Hills Check Post", "x": 5213.7, "z": 1323.0, "h": 14.0, "cat": "civic"},
        {"key": "shilparamam", "name": "Shilparamam", "x": 1614.0, "z": -1466.0, "h": 16.0, "cat": "retail"},
    ]

    for e in els:
        if e["type"] != "way":
            continue
        t = e.get("tags", {})
        nds = e.get("nodes", [])
        pts = [w2g(*nodes[n]) for n in nds if n in nodes]
        if len(pts) < 2:
            continue

        # Water bodies (Durgam Cheruvu Lake!)
        if t.get("natural") == "water" and len(pts) >= 4 and pts[0] == pts[-1]:
            p = Polygon(pts).buffer(0)
            if not p.is_empty and p.area > 120.0:
                water_polys.append(p)
            continue

        # Metro Blue Line viaduct!
        if t.get("railway") in ("subway", "light_rail", "rail"):
            metro_doff, metro_coff = add_ribbon(pts, 4.4, 9.5, 1.3, 1.1, metro_dv, metro_df, metro_doff, metro_cv, metro_cf, metro_coff, True, 48.0)
            continue

        # Real arterial roads & bridges (skip overlap inside already-built Gachibowli core!)
        hw = t.get("highway")
        if hw and hw in HW_WIDTHS:
            ls = LineString(pts)
            is_br = (t.get("bridge") in ("yes", "viaduct")) or ("durgam cheruvu bridge" in str(t.get("name", "")).lower() and ls.length > 400.0)
            if is_br and ls.length > 35.0:
                y_br = 9.6 if "durgam" in str(t.get("name", "")).lower() else 6.8
                deck_off, conc_off = add_ribbon(pts, HW_WIDTHS[hw] * 0.5, y_br, 1.2, 0.95, deck_v, deck_f, deck_off, conc_v, conc_f, conc_off, True, 44.0)
                if "durgam cheruvu bridge" in str(t.get("name", "")).lower() and ls.length > 1000.0 and cable_pts is None:
                    cable_pts = pts
            elif ls.centroid.x > 1300.0 or ls.centroid.y < -1100.0 or ls.centroid.y > 1100.0:
                road_polys.append(ls.buffer(HW_WIDTHS[hw] * 0.5, cap_style=1, join_style=1, quad_segs=3))
            continue

        # Major real East-corridor buildings (outside existing Gachibowli core!)
        if "building" in t and len(pts) >= 4 and pts[0] == pts[-1]:
            p = Polygon(pts).buffer(0)
            if p.is_empty or p.area < 180.0:
                continue
            if math.hypot(p.centroid.x, p.centroid.y) < 1520.0:
                continue  # keep Gachibowli core untouched!
            lvl = t.get("building:levels")
            h_tag = t.get("height")
            try:
                if h_tag: h = float(str(h_tag).split()[0])
                elif lvl: h = float(str(lvl).split()[0]) * 3.8
                else: h = 28.0 if p.area > 1200 else (18.0 if p.area > 500 else 12.0)
            except ValueError:
                h = 20.0
            h = max(6.0, min(115.0, h))
            bldg_cands.append((p, h, str(t.get("name", ""))))

    # Export seamless East roads, Metro viaduct, bridges, Durgam Cheruvu Lake!
    if road_polys:
        ru = unary_union(road_polys).buffer(0)
        flat_mesh(ru, y=0.06, uv_scale=0.10, tol=0.9).export(OUT / "east_roads.glb")
        print(f"[EAST] Exported {len(road_polys)} arterial roads -> east_roads.glb")
    if water_polys:
        wu = unary_union(water_polys).buffer(0)
        flat_mesh(wu, y=0.10, uv_scale=0.04, tol=1.2).export(OUT / "east_lakes.glb")
        print(f"[EAST] Exported {len(water_polys)} water bodies (Durgam Cheruvu Lake!) -> east_lakes.glb")
    if deck_v or conc_v:
        sc = trimesh.Scene()
        if deck_v: sc.add_geometry(trimesh.Trimesh(vertices=np.vstack(deck_v), faces=np.vstack(deck_f), process=False), node_name="deck")
        if conc_v: sc.add_geometry(trimesh.Trimesh(vertices=np.vstack(conc_v), faces=np.vstack(conc_f), process=False), node_name="concrete")
        sc.export(OUT / "east_bridges.glb")
        print(f"[EAST] Exported east_bridges.glb (Durgam Cheruvu Bridge + HITEC City Flyover!)")
    if metro_dv or metro_cv:
        sc = trimesh.Scene()
        if metro_cv: sc.add_geometry(trimesh.Trimesh(vertices=np.vstack(metro_cv), faces=np.vstack(metro_cf), process=False), node_name="metro_concrete")
        if metro_dv: sc.add_geometry(trimesh.Trimesh(vertices=np.vstack(metro_dv), faces=np.vstack(metro_df), process=False), node_name="metro_deck")
        sc.export(OUT / "east_metro.glb")
        print(f"[EAST] Exported continuous Metro Blue Line viaduct -> east_metro.glb")

    # Build Custom Iconic Durgam Cheruvu Cable-Stayed Bridge EXACTLY centered over the real lake!
    if cable_pts is not None and len(cable_pts) >= 2 and water_polys:
        bridge_ls = LineString(cable_pts)
        biggest_lake = max(water_polys, key=lambda p: p.area)
        over_water = bridge_ls.intersection(biggest_lake)
        if not over_water.is_empty and over_water.length > 40.0:
            # Find closest bridge segment to the over-water span midpoint
            mid_pt = over_water.interpolate(0.5, normalized=True)
            best_i = min(range(len(cable_pts) - 1), key=lambda i: Point(cable_pts[i]).distance(mid_pt))
            pa = cable_pts[best_i]; pb = cable_pts[best_i + 1]
            yaw = math.atan2(pb[0] - pa[0], pb[1] - pa[1])
            pylon_pos = (mid_pt.x, mid_pt.y)
        else:
            best_idx = max(1, min(len(cable_pts) - 2, int(len(cable_pts) * 0.22)))
            pa = cable_pts[best_idx - 1]; pb = cable_pts[best_idx + 1]
            yaw = math.atan2(pb[0] - pa[0], pb[1] - pa[1])
            pylon_pos = (cable_pts[best_idx][0], cable_pts[best_idx][1])
        build_cable_stayed_bridge(pylon_pos, yaw)
        landmarks_out[0]["x"] = round(pylon_pos[0], 1)
        landmarks_out[0]["z"] = round(pylon_pos[1], 1)
    else:
        build_cable_stayed_bridge((2915.0, 965.0), 1.32)

    # Build Custom Iconic Cyber Towers Rotunda @ exact OSM coords!
    build_cyber_towers((1679.6, -1214.5))

    # Build top 2,400 largest/tallest real HITEC / Madhapur / Jubilee Hills buildings (clean 2-bucket IT glass vs modern!)
    bldg_cands.sort(key=lambda x: -(x[0].area * 0.5 + x[1] * 80.0))
    bldg_cands = bldg_cands[:2400]
    glass_v, glass_f, glass_uv, glass_off = [], [], [], 0
    apt_v, apt_f, apt_uv, apt_off = [], [], [], 0
    roof_v, roof_f, roof_off = [], [], 0
    for idx, (p, h, bname) in enumerate(bldg_cands):
        sp = p.simplify(1.2, preserve_topology=True)
        if not isinstance(sp, Polygon) or sp.area < 120.0:
            continue
        is_glass = (sp.area >= 950.0 or h >= 28.0)
        ring = list(sp.exterior.coords)
        for k in range(len(ring) - 1):
            ax, az = ring[k]; bx, bz = ring[k + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 1.2:
                continue
            q = np.asarray([(ax, 0, az), (bx, 0, bz), (bx, h, bz), (ax, h, az)], dtype=np.float32)
            uv = np.asarray([(0, 0), (L * 0.08, 0), (L * 0.08, h * 0.09), (0, h * 0.09)], dtype=np.float32)
            if is_glass:
                glass_v.append(q); glass_uv.append(uv)
                glass_f.append(np.asarray([(glass_off, glass_off+1, glass_off+2), (glass_off, glass_off+2, glass_off+3)], dtype=np.int32))
                glass_off += 4
            else:
                apt_v.append(q); apt_uv.append(uv)
                apt_f.append(np.asarray([(apt_off, apt_off+1, apt_off+2), (apt_off, apt_off+2, apt_off+3)], dtype=np.int32))
                apt_off += 4
        # Flat roof cap
        rm = flat_mesh(sp, y=h, uv_scale=0.05, tol=1.5)
        if len(rm.faces):
            roof_v.append(rm.vertices.astype(np.float32))
            roof_f.append(rm.faces.astype(np.int32) + roof_off)
            roof_off += len(rm.vertices)

    sc_b = trimesh.Scene()
    if glass_v:
        gm = trimesh.Trimesh(vertices=np.vstack(glass_v), faces=np.vstack(glass_f), process=False)
        gm.visual = trimesh.visual.TextureVisuals(uv=np.vstack(glass_uv))
        sc_b.add_geometry(gm, node_name="east_glass")
    if apt_v:
        am = trimesh.Trimesh(vertices=np.vstack(apt_v), faces=np.vstack(apt_f), process=False)
        am.visual = trimesh.visual.TextureVisuals(uv=np.vstack(apt_uv))
        sc_b.add_geometry(am, node_name="east_apt")
    if roof_v:
        sc_b.add_geometry(trimesh.Trimesh(vertices=np.vstack(roof_v), faces=np.vstack(roof_f), process=False), node_name="east_roof")
    sc_b.export(OUT / "east_buildings.glb")
    print(f"[EAST] Exported {len(bldg_cands)} real HITEC/Madhapur/Jubilee Hills buildings -> east_buildings.glb")

    (OUT / "east_landmarks.json").write_text(json.dumps(landmarks_out, indent=2), encoding="utf-8")
    print(f"[OK] Full West Hyderabad East Expansion complete! Saved -> {OUT}")


if __name__ == "__main__":
    main()
