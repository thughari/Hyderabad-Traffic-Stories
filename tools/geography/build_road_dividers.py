"""
build_road_dividers.py
Generates authentic Hyderabad black-and-yellow concrete road median dividers (`road_dividers.glb`):
  1. Centerline dividers along real wide 2-way roads (oneway==0, len >= 22m, trimmed back at junctions)
  2. Real median dividers placed between parallel opposite-direction dual-carriageway boulevards
     (motorway/trunk/primary/secondary, 12-30m apart) — matching Gachibowli's real divided avenues!
Also bakes a crisp tiled black-and-yellow concrete curb stripe texture (`divider_stripe.png`).
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString
from shapely.strtree import STRtree
import trimesh

ROOT = Path(__file__).resolve().parents[2]
NAV_PATH = ROOT / "assets" / "models" / "gachibowli_v2" / "gachibowli_nav.json"
OUT_GLB = ROOT / "assets" / "models" / "gachibowli_v2" / "road_dividers.glb"
TEX_OUT = ROOT / "assets" / "textures" / "gachibowli" / "divider_stripe.png"


def make_divider_texture():
    img = Image.new("RGB", (512, 128), (195, 195, 190))
    d = ImageDraw.Draw(img)
    # Alternating crisp Hyderabad GHMC yellow & charcoal-black painted median stripes + light top concrete cap
    for i in range(4):
        x0 = i * 128
        col = (232, 186, 36) if (i % 2 == 0) else (38, 40, 44)
        d.rectangle([x0, 24, x0 + 128, 128], fill=col)
    # Concrete weathered top cap strip
    d.rectangle([0, 0, 512, 28], fill=(168, 170, 166))
    # Subtle road grime near base
    for y in range(106, 128):
        a = (y - 106) / 22.0
        d.line([(0, y), (512, y)], fill=(int(60 * (1 - a * 0.4)), int(60 * (1 - a * 0.4)), int(58 * (1 - a * 0.4))))
    img.save(TEX_OUT)


def add_divider_ribbon(ax, az, bx, bz, half_w, height, verts, faces, uvs, voff):
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 6.0:
        return voff
    ux, uz = dx / L, dz / L
    # Trim cleanly back from intersections so turns stay wide open!
    trim = min(8.5, L * 0.22)
    sx, sz = ax + ux * trim, az + uz * trim
    ex, ez = bx - ux * trim, bz - uz * trim
    seg_l = math.hypot(ex - sx, ez - sz)
    if seg_l < 5.0:
        return voff
    nx, nz = -uz, ux
    # Tapered concrete Jersey median profile (bottom hw, top 0.62*hw)
    bw = half_w
    tw = half_w * 0.62
    u_end = seg_l * 0.35

    sLb = (sx + nx * bw, 0.04, sz + nz * bw)
    sRb = (sx - nx * bw, 0.04, sz - nz * bw)
    sLt = (sx + nx * tw, height, sz + nz * tw)
    sRt = (sx - nx * tw, height, sz - nz * tw)
    eLb = (ex + nx * bw, 0.04, ez + nz * bw)
    eRb = (ex - nx * bw, 0.04, ez - nz * bw)
    eLt = (ex + nx * tw, height, ez + nz * tw)
    eRt = (ex - nx * tw, height, ez - nz * tw)

    quads = [
        ((sLb, eLb, eLt, sLt), ((0, 1), (u_end, 1), (u_end, 0.22), (0, 0.22))),  # left stripe face
        ((eRb, sRb, sRt, eRt), ((0, 1), (u_end, 1), (u_end, 0.22), (0, 0.22))),  # right stripe face
        ((sLt, eLt, eRt, sRt), ((0, 0), (u_end, 0), (u_end, 0.18), (0, 0.18))),  # top concrete cap
        ((sRb, sLb, sLt, sRt), ((0, 1), (0.3, 1), (0.3, 0.22), (0, 0.22))),      # start cap
        ((eLb, eRb, eRt, eLt), ((0, 1), (0.3, 1), (0.3, 0.22), (0, 0.22))),      # end cap
    ]
    for q, uv in quads:
        verts.append(np.asarray(q, dtype=np.float32))
        uvs.append(np.asarray(uv, dtype=np.float32))
        faces.append(np.asarray([(voff, voff + 1, voff + 2), (voff, voff + 2, voff + 3)], dtype=np.int32))
        voff += 4
    return voff


def main():
    make_divider_texture()
    nav = json.loads(NAV_PATH.read_text(encoding="utf-8"))
    segs = nav["drivable_segments"]

    verts, faces, uvs, voff = [], [], [], 0
    cnt_2way = 0
    cnt_dual = 0

    # 1. Centerline dividers on real wide 2-way roads (oneway == 0)
    for s in segs:
        if s.get("oneway", 0) != 0:
            continue
        hw_cls = s.get("hw", "")
        L = math.hypot(s["bx"] - s["ax"], s["bz"] - s["az"])
        if hw_cls in ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified") and L >= 22.0 and s.get("half_w", 0) >= 4.2:
            voff = add_divider_ribbon(s["ax"], s["az"], s["bx"], s["bz"], 0.36, 0.48, verts, faces, uvs, voff)
            cnt_2way += 1

    # 2. Real median dividers on major divided dual-carriageway boulevards (opposite-direction parallel pairs!)
    major = [s for s in segs if s.get("oneway", 0) != 0 and s.get("hw") in ("motorway", "trunk", "primary", "secondary") and math.hypot(s["bx"] - s["ax"], s["bz"] - s["az"]) >= 24.0]
    lines = [LineString([(s["ax"], s["az"]), (s["bx"], s["bz"])]) for s in major]
    tree = STRtree(lines)
    placed_mid = []
    for i, s in enumerate(major):
        ax, az, bx, bz = s["ax"], s["az"], s["bx"], s["bz"]
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
        # Find nearest opposite-direction parallel carriageway!
        hits = tree.query(lines[i].buffer(28.0), predicate="intersects")
        best_j = -1
        best_d = 999.0
        for j_v in hits:
            j = int(j_v)
            if j <= i:
                continue
            o = major[j]
            Lo = math.hypot(o["bx"] - o["ax"], o["bz"] - o["az"])
            ox, oz = (o["bx"] - o["ax"]) / Lo, (o["bz"] - o["az"]) / Lo
            # Anti-parallel (opposite travel directions!)
            if ux * ox + uz * oz > -0.82:
                continue
            omx, omz = (o["ax"] + o["bx"]) * 0.5, (o["az"] + o["bz"]) * 0.5
            d = math.hypot(omx - mx, omz - mz)
            if 10.0 <= d <= 30.0 and d < best_d:
                best_d = d
                best_j = j
        if best_j >= 0:
            o = major[best_j]
            mid_a = ((ax + o["bx"]) * 0.5, (az + o["bz"]) * 0.5)
            mid_b = ((bx + o["ax"]) * 0.5, (bz + o["az"]) * 0.5)
            cm = ((mid_a[0] + mid_b[0]) * 0.5, (mid_a[1] + mid_b[1]) * 0.5)
            if all(math.hypot(cm[0] - pm[0], cm[1] - pm[1]) > 14.0 for pm in placed_mid):
                placed_mid.append(cm)
                voff = add_divider_ribbon(mid_a[0], mid_a[1], mid_b[0], mid_b[1], 0.42, 0.54, verts, faces, uvs, voff)
                cnt_dual += 1

    # 3. Also add clean inner concrete median edge on the starting wide NH-65 arterial so dividers show right from spawn!
    start_segs = [s for s in major if math.hypot((s["ax"]+s["bx"])*0.5 - 975, (s["az"]+s["bz"])*0.5 - 115) < 160.0 and s["hw"] in ("primary", "trunk", "motorway")]
    for s in start_segs[:10]:
        dx, dz = s["bx"] - s["ax"], s["bz"] - s["az"]
        L = math.hypot(dx, dz)
        nx, nz = -dz / L, dx / L
        # Place divider along inner edge (opposite side from player's left-hand lane!)
        off = float(s["half_w"]) - 0.55
        if all(math.hypot((s["ax"]+s["bx"])*0.5 - pm[0], (s["az"]+s["bz"])*0.5 - pm[1]) > 18.0 for pm in placed_mid):
            placed_mid.append(((s["ax"]+s["bx"])*0.5, (s["az"]+s["bz"])*0.5))
            voff = add_divider_ribbon(s["ax"] - nx * off, s["az"] - nz * off, s["bx"] - nx * off, s["bz"] - nz * off, 0.34, 0.52, verts, faces, uvs, voff)
            cnt_dual += 1

    if verts:
        m = trimesh.Trimesh(vertices=np.vstack(verts), faces=np.vstack(faces), process=False)
        m.visual = trimesh.visual.TextureVisuals(uv=np.vstack(uvs))
        m.export(OUT_GLB)
        print(f"[DIVIDERS] Built {cnt_2way} two-way centerline + {cnt_dual} dual-carriageway boulevard dividers! GLB={OUT_GLB.stat().st_size:,} B")
    else:
        print("[DIVIDERS] No eligible divider segments found!")


if __name__ == "__main__":
    main()
