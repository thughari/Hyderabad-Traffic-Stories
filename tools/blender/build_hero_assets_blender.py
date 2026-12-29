"""
tools/blender/build_hero_assets_blender.py
Builds editable Blender .blend source files AND exports PBR-textured GLB models
(including Charminar LOD0/LOD1/LOD2, Mecca Masjid, Bhagyalaxmi Shrine, and upgraded vehicles).

Run via Blender 5.3.1 headless:
    blender --background --python tools/blender/build_hero_assets_blender.py
"""
import math
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[2]
BLEND_DIR = ROOT / "assets" / "blender"
LM_DIR = ROOT / "assets" / "models" / "landmarks"
VEH_DIR = ROOT / "assets" / "models" / "vehicles"
PBR_DIR = ROOT / "assets" / "textures" / "pbr"

BLEND_DIR.mkdir(parents=True, exist_ok=True)
LM_DIR.mkdir(parents=True, exist_ok=True)
VEH_DIR.mkdir(parents=True, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name: str, rgba, rough=0.78, metal=0.04, pbr_folder: str = "", emit_rgba=None, emit_str: float = 0.0):
    m = bpy.data.materials.new(name=name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return m
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit_rgba is not None and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = emit_rgba
        bsdf.inputs["Emission Strength"].default_value = emit_str

    if pbr_folder:
        folder = PBR_DIR / pbr_folder
        albedo_p = folder / "albedo.png"
        rough_p = folder / "roughness.png"
        norm_p = folder / "normal.png"
        if albedo_p.exists():
            img = bpy.data.images.load(str(albedo_p), check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            # Subtle tint multiply using base color so each architectural role feels cohesive!
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.45
            mix.inputs["B"].default_value = rgba
            nt.links.new(tex.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        if rough_p.exists():
            img = bpy.data.images.load(str(rough_p), check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Roughness"])
        if norm_p.exists():
            img = bpy.data.images.load(str(norm_p), check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 0.85
            nt.links.new(tex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _cube_uv_project(obj, scale=0.14):
    """Lightweight deterministic box UV projection in bmesh (zero edit-mode overhead!)."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(me)
    bm.free()


def add_box(name, size, loc, mat, bevel=0.0, rot=(0, 0, 0), smooth=False):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    _cube_uv_project(obj)
    obj.data.materials.append(mat)
    return obj


def add_cyl(name, r, h, loc, mat, segs=16, rot=(0, 0, 0), smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    _cube_uv_project(obj)
    obj.data.materials.append(mat)
    return obj


def add_cone(name, r1, r2, h, loc, mat, segs=16, smooth=True):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    _cube_uv_project(obj)
    obj.data.materials.append(mat)
    return obj


def add_bulb_dome(name, r, h, loc, mat, lat=10, lon=20):
    """Authentic ribbed Indo-Islamic lotus/onion dome in Blender Z-up."""
    bm = bmesh.new()
    rings = []
    for i in range(lat + 1):
        t = i / lat
        if t < 0.34:
            rad = r * (0.80 + 0.26 * math.sin((t / 0.34) * (math.pi / 2)))
        else:
            u = (t - 0.34) / 0.66
            rad = r * 1.06 * (math.cos(u * (math.pi / 2)) ** 1.15)
        z = loc[2] + t * h
        ring = []
        for j in range(lon):
            a = (j / lon) * math.tau
            ring.append(bm.verts.new((loc[0] + math.cos(a) * rad, loc[1] + math.sin(a) * rad, z)))
        rings.append(ring)
    for i in range(lat):
        for j in range(lon):
            jn = (j + 1) % lon
            bm.faces.new([rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    _cube_uv_project(obj)
    obj.data.materials.append(mat)
    return obj


def add_pointed_arch_wall(name, width, height, thickness, arch_w, arch_h, loc, rot_z, mat, segs=16):
    """Razor-smooth curved Indo-Islamic pointed arch spandrel + piers in Blender Z-up."""
    hw = width / 2.0
    ahw = arch_w / 2.0
    ht = thickness / 2.0
    spring = arch_h * 0.54
    pts = []
    for s in range(segs + 1):
        t = s / segs
        pts.append((-ahw * ((1.0 - t) ** 0.72), spring + (arch_h - spring) * math.sin(t * math.pi / 2.0)))
    for s in range(1, segs + 1):
        t = s / segs
        pts.append((ahw * (t ** 0.72), arch_h - (arch_h - spring) * (1.0 - math.cos(t * math.pi / 2.0))))

    bm = bmesh.new()
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        v = [
            bm.verts.new((x0, -ht, z0)), bm.verts.new((x1, -ht, z1)), bm.verts.new((x1, -ht, height)), bm.verts.new((x0, -ht, height)),
            bm.verts.new((x0, ht, z0)), bm.verts.new((x1, ht, z1)), bm.verts.new((x1, ht, height)), bm.verts.new((x0, ht, height)),
        ]
        bm.faces.new([v[0], v[1], v[2], v[3]])
        bm.faces.new([v[5], v[4], v[7], v[6]])
        bm.faces.new([v[4], v[5], v[1], v[0]])
        bm.faces.new([v[3], v[2], v[6], v[7]])
    # Left & right solid piers
    for sx0, sx1 in [(-hw, -ahw), (ahw, hw)]:
        v = [
            bm.verts.new((sx0, -ht, 0)), bm.verts.new((sx1, -ht, 0)), bm.verts.new((sx1, -ht, height)), bm.verts.new((sx0, -ht, height)),
            bm.verts.new((sx0, ht, 0)), bm.verts.new((sx1, ht, 0)), bm.verts.new((sx1, ht, height)), bm.verts.new((sx0, ht, height)),
        ]
        bm.faces.new([v[0], v[1], v[2], v[3]])
        bm.faces.new([v[5], v[4], v[7], v[6]])
        bm.faces.new([v[0], v[3], v[7], v[4]])
        bm.faces.new([v[1], v[5], v[6], v[2]])
        bm.faces.new([v[3], v[2], v[6], v[7]])

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    obj.rotation_euler = (0, 0, rot_z)
    bpy.context.collection.objects.link(obj)
    _cube_uv_project(obj, scale=0.10)
    obj.data.materials.append(mat)
    return obj


def export_glb(path: Path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_yup=True, export_apply=True)
    print(f"[BLENDER GLB] {path.relative_to(ROOT)} ({path.stat().st_size:,} B)")


def build_charminar():
    reset_scene()
    lime = make_pbr_mat("LimePlaster", (0.86, 0.77, 0.64, 1.0), 0.80, 0.03, "lime_plaster_charminar")
    carved = make_pbr_mat("CarvedStone", (0.72, 0.58, 0.43, 1.0), 0.82, 0.04, "deccan_granite")
    ivory = make_pbr_mat("IvoryDome", (0.93, 0.88, 0.79, 1.0), 0.66, 0.05, "lime_plaster_charminar")
    dark = make_pbr_mat("ArchRecess", (0.18, 0.12, 0.14, 1.0), 0.92)
    gold = make_pbr_mat("GildedFinial", (0.88, 0.68, 0.25, 1.0), 0.28, 0.84)
    warm = make_pbr_mat("LanternGlow", (1.0, 0.78, 0.42, 1.0), 0.35, 0.0, "", (1.0, 0.72, 0.30, 1.0), 2.2)

    # Stepped granite plinth
    add_box("PlinthOuter", (24.0, 24.0, 0.6), (0, 0, 0.3), carved, 0.08)
    add_box("PlinthInner", (21.6, 21.6, 0.5), (0, 0, 0.85), lime, 0.06)

    # Four monumental open pointed arches (smooth curves!)
    for idx, (rz, tx, ty) in enumerate([(0, 0, -9.0), (math.pi, 0, 9.0), (math.pi / 2, 9.0, 0), (-math.pi / 2, -9.0, 0)]):
        add_pointed_arch_wall(f"MainArch_{idx}", 20.0, 22.8, 2.4, 11.2, 19.6, (tx, ty, 1.1), rz, lime, segs=18)
        # Carved projecting chajja eave cornice
        add_box(f"Chajja_{idx}", (21.8, 3.2, 0.85), (tx, ty, 24.0), carved, 0.08, (0, 0, rz))
        # Second-floor arched colonnade arcade gallery!
        add_box(f"Gallery_{idx}", (20.4, 2.2, 5.2), (tx, ty, 27.0), lime, 0.05, (0, 0, rz))
        for ni in range(-2, 3):
            ox = ni * 3.1
            nx = tx + math.cos(rz) * ox
            ny = ty + math.sin(rz) * ox
            add_pointed_arch_wall(f"GallArch_{idx}_{ni}", 2.7, 3.4, 2.45, 1.45, 2.55, (nx, ny, 25.0), rz, carved, segs=8)
            add_box(f"GallBack_{idx}_{ni}", (1.35, 0.35, 2.4), (nx, ny, 26.2), warm if ni % 2 == 0 else dark, 0.0, (0, 0, rz))
        # Upper cornice + carved merlon parapet cresting
        add_box(f"UpperCornice_{idx}", (21.2, 2.8, 0.65), (tx, ty, 29.85), carved, 0.06, (0, 0, rz))
        for mi in range(-4, 5):
            ox = mi * 2.15
            mx = tx + math.cos(rz) * ox
            my = ty + math.sin(rz) * ox
            add_box(f"Merlon_{idx}_{mi}", (1.05, 0.85, 1.45), (mx, my, 30.85), ivory, 0.05, (0, 0, rz))

    # Central terrace vault ceiling + hanging brass lantern
    add_box("Ceiling", (18.4, 18.4, 1.8), (0, 0, 23.0), carved)
    add_box("Terrace", (19.6, 19.6, 0.8), (0, 0, 29.6), ivory)
    add_cyl("HangingLantern", 0.55, 1.15, (0, 0, 16.5), warm, 10)

    # Rooftop mosque pavilion + central bulbous lotus dome
    add_box("RoofMosque", (9.0, 14.2, 3.8), (-2.6, 0, 31.9), lime, 0.06)
    add_bulb_dome("RoofDome", 2.9, 3.6, (-2.6, 0, 33.8), ivory, lat=10, lon=18)
    add_cyl("RoofFinial", 0.14, 1.5, (-2.6, 0, 38.0), gold, 8)

    # Four iconic tapering multi-tier minarets (~56m total height!)
    for idx, (mx, my) in enumerate([(-9.4, -9.4), (9.4, -9.4), (-9.4, 9.4), (9.4, 9.4)]):
        add_cyl(f"MinPlinth_{idx}", 2.7, 3.0, (mx, my, 1.5), carved, 8)
        add_cone(f"MinT1_{idx}", 2.38, 1.98, 22.0, (mx, my, 14.0), lime, 16)
        add_cone(f"Corb1_{idx}", 2.02, 3.02, 1.25, (mx, my, 25.4), carved, 16)
        add_cyl(f"Balc1_{idx}", 3.04, 1.1, (mx, my, 26.55), ivory, 16)
        add_cone(f"MinT2_{idx}", 1.92, 1.65, 10.0, (mx, my, 31.8), lime, 16)
        add_cone(f"Corb2_{idx}", 1.72, 2.6, 1.1, (mx, my, 37.2), carved, 16)
        add_cyl(f"Balc2_{idx}", 2.62, 1.0, (mx, my, 38.2), ivory, 16)
        add_cone(f"MinT3_{idx}", 1.58, 1.38, 7.2, (mx, my, 42.1), lime, 16)
        add_cone(f"Corb3_{idx}", 1.45, 2.28, 0.95, (mx, my, 46.1), carved, 16)
        add_cyl(f"Balc3_{idx}", 2.3, 0.85, (mx, my, 47.0), ivory, 16)
        add_cyl(f"Cupola_{idx}", 1.45, 2.2, (mx, my, 48.5), dark, 12)
        add_cyl(f"CupGlow_{idx}", 1.25, 0.6, (mx, my, 48.4), warm, 10)
        add_bulb_dome(f"MinDome_{idx}", 1.98, 4.4, (mx, my, 49.6), ivory, lat=12, lon=18)
        add_cyl(f"Finial_{idx}", 0.16, 2.2, (mx, my, 54.8), gold, 8)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "charminar.blend"))
    export_glb(LM_DIR / "charminar.glb")


def build_mecca_masjid():
    reset_scene()
    granite = make_pbr_mat("DeccanGranite", (0.68, 0.60, 0.51, 1.0), 0.84, 0.04, "deccan_granite")
    carved = make_pbr_mat("CarvedGranite", (0.76, 0.67, 0.55, 1.0), 0.80, 0.04, "lime_plaster_charminar")
    ivory = make_pbr_mat("IvoryDome", (0.91, 0.86, 0.77, 1.0), 0.68, 0.04)
    dark = make_pbr_mat("ArchDepth", (0.16, 0.12, 0.13, 1.0), 0.95)
    water = make_pbr_mat("HauzWater", (0.16, 0.56, 0.60, 1.0), 0.14, 0.08, "", (0.12, 0.42, 0.46, 1.0), 0.5)
    gold = make_pbr_mat("Gold", (0.86, 0.68, 0.25, 1.0), 0.3, 0.8)

    # Compact courtyard apron (stays clear of neighboring east OSM buildings!)
    add_box("Courtyard", (62.0, 72.0, 0.5), (1.0, 0, 0.25), granite, 0.06)
    add_box("HauzRim", (16.0, 12.0, 0.7), (22.0, 0, 0.65), carved, 0.08)
    add_box("HauzWater", (14.4, 10.4, 0.25), (22.0, 0, 0.92), water)

    # Main prayer hall mass & triple curved pointed arches facing +X toward Charminar!
    add_box("PrayerHall", (28.0, 66.0, 19.0), (-15.0, 0, 9.7), granite, 0.12)
    add_pointed_arch_wall("MainIwan", 28.0, 22.8, 3.6, 13.0, 16.5, (0.5, 0, 0.4), math.pi / 2, carved, segs=16)
    add_pointed_arch_wall("ArchN", 19.0, 22.8, 3.2, 9.8, 13.5, (0.3, 23.5, 0.4), math.pi / 2, carved, segs=14)
    add_pointed_arch_wall("ArchS", 19.0, 22.8, 3.2, 9.8, 13.5, (0.3, -23.5, 0.4), math.pi / 2, carved, segs=14)
    add_box("ParapetLedge", (3.8, 66.0, 0.9), (0.6, 0, 23.2), carved, 0.05)
    add_box("IwanBack", (2.0, 62.0, 16.0), (-2.0, 0, 8.4), dark)

    for my in range(-30, 32, 4):
        add_box(f"Merlon_{my}", (1.1, 1.8, 1.7), (1.4, my, 24.3), ivory, 0.05)

    for idx, my in enumerate((-32.0, 32.0)):
        add_cyl(f"MM_Min_{idx}", 3.1, 24.0, (0.8, my, 12.2), granite, 8)
        add_cone(f"MM_Corb_{idx}", 3.0, 4.1, 1.4, (0.8, my, 24.8), carved, 8)
        add_cyl(f"MM_Balc_{idx}", 3.7, 1.6, (0.8, my, 26.2), ivory, 8)
        add_cyl(f"MM_Top_{idx}", 2.6, 4.4, (0.8, my, 29.0), granite, 8)
        add_bulb_dome(f"MM_Dome_{idx}", 3.2, 5.2, (0.8, my, 31.2), ivory, lat=10, lon=16)
        add_cyl(f"MM_Fin_{idx}", 0.2, 2.0, (0.8, my, 37.2), gold, 8)

    for dy in (-18.0, 0.0, 18.0):
        add_bulb_dome(f"RoofDome_{dy}", 5.0, 4.5, (-15.0, dy, 19.2), ivory, lat=8, lon=14)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "mecca_masjid.blend"))
    export_glb(LM_DIR / "mecca_masjid.glb")


def build_bhagyalaxmi_shrine():
    """Respectful compact traditional shrine for real OSM way/577120414 beside Charminar's SE pier."""
    reset_scene()
    cream = make_pbr_mat("ShrineCream", (0.76, 0.69, 0.58, 1.0), 0.80, 0.03, "lime_plaster_charminar")
    saffron = make_pbr_mat("ShrineSaffron", (0.76, 0.40, 0.16, 1.0), 0.72)
    gold = make_pbr_mat("ShrineGold", (0.90, 0.72, 0.26, 1.0), 0.3, 0.8)
    add_box("Base", (4.4, 4.4, 0.6), (0, 0, 0.3), cream, 0.05)
    add_box("Sanctum", (3.6, 3.6, 2.8), (0, 0, 2.0), cream, 0.05)
    add_box("Canopy", (4.6, 4.6, 0.3), (0, 0, 3.5), saffron, 0.04)
    add_cone("Shikhara1", 1.9, 1.3, 1.1, (0, 0, 4.2), saffron, 4)
    add_cone("Shikhara2", 1.3, 0.6, 1.0, (0, 0, 5.2), cream, 4)
    add_cyl("Kalash", 0.16, 0.9, (0, 0, 6.0), gold, 10)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "bhagyalaxmi_shrine.blend"))
    export_glb(LM_DIR / "bhagyalaxmi_shrine.glb")


def build_upgraded_vehicles():
    # 1. Player Delivery Scooter (smooth beveled bodywork, chrome mirrors, windscreen, suspension, detailed chai crate & rider)
    reset_scene()
    teal = make_pbr_mat("ScooterTeal", (0.11, 0.56, 0.53, 1.0), 0.28, 0.28)
    saffron = make_pbr_mat("ScooterSaffron", (0.96, 0.72, 0.22, 1.0), 0.32, 0.16)
    rubber = make_pbr_mat("Rubber", (0.10, 0.10, 0.12, 1.0), 0.92, 0.04)
    chrome = make_pbr_mat("Chrome", (0.85, 0.87, 0.90, 1.0), 0.18, 0.92)
    wood = make_pbr_mat("CrateWood", (0.64, 0.38, 0.18, 1.0), 0.78)
    brass = make_pbr_mat("KettleBrass", (0.90, 0.71, 0.28, 1.0), 0.24, 0.85)
    jacket = make_pbr_mat("RiderJacket", (0.17, 0.25, 0.36, 1.0), 0.70)
    skin = make_pbr_mat("Skin", (0.84, 0.62, 0.45, 1.0), 0.72)
    helmet = make_pbr_mat("Helmet", (0.96, 0.93, 0.86, 1.0), 0.22, 0.08)
    visor = make_pbr_mat("Visor", (0.12, 0.16, 0.22, 1.0), 0.10, 0.60)
    lamp = make_pbr_mat("Headlamp", (1.0, 0.96, 0.76, 1.0), 0.1, 0.0, "", (1.0, 0.92, 0.65, 1.0), 3.0)
    tail = make_pbr_mat("Taillamp", (0.92, 0.18, 0.16, 1.0), 0.2, 0.0, "", (0.9, 0.14, 0.12, 1.0), 1.8)

    # Wheels with rims (Blender Y = forward!)
    for wy in (-0.82, 0.82):
        add_cyl(f"Tire_{wy}", 0.32, 0.18, (0, wy, 0.32), rubber, 18, (0, math.pi / 2, 0))
        add_cyl(f"Rim_{wy}", 0.19, 0.21, (0, wy, 0.32), chrome, 12, (0, math.pi / 2, 0))
    add_box("Fork", (0.28, 0.14, 0.56), (0, 0.74, 0.62), chrome, 0.02, (-0.18, 0, 0))
    add_box("Floorboard", (0.64, 1.48, 0.16), (0, 0.0, 0.42), teal, 0.05)
    add_box("RearCowling", (0.76, 0.92, 0.62), (0, -0.45, 0.74), teal, 0.14)
    add_box("FrontApron", (0.68, 0.36, 0.82), (0, 0.68, 0.82), saffron, 0.12, (-0.22, 0, 0))
    add_box("Handlebar", (0.98, 0.08, 0.08), (0, 0.56, 1.26), chrome, 0.02)
    add_cyl("MirrorL", 0.09, 0.04, (-0.48, 0.56, 1.44), chrome, 10, (math.pi / 2, 0, 0))
    add_cyl("MirrorR", 0.09, 0.04, (0.48, 0.56, 1.44), chrome, 10, (math.pi / 2, 0, 0))
    add_box("Headlamp", (0.24, 0.12, 0.18), (0, 0.72, 1.18), lamp, 0.04)
    add_box("Taillamp", (0.34, 0.08, 0.14), (0, -0.94, 0.76), tail, 0.02)
    add_box("Seat", (0.48, 0.84, 0.18), (0, -0.18, 1.02), rubber, 0.06)
    # Chai delivery crate + gleaming brass samovar kettle
    add_box("Crate", (0.86, 0.68, 0.56), (0, -0.82, 1.16), wood, 0.04)
    add_cyl("Kettle", 0.24, 0.38, (0, -0.82, 1.56), brass, 14)
    add_bulb_dome("KettleLid", 0.23, 0.16, (0, -0.82, 1.74), brass, lat=6, lon=12)
    # Rider with helmet, visor, saffron scarf
    add_box("RiderTorso", (0.54, 0.36, 0.74), (0, -0.06, 1.42), jacket, 0.1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(0, 0.02, 1.92))
    hd = bpy.context.active_object; hd.data.materials.append(skin)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.27, location=(0, -0.02, 1.99))
    hm = bpy.context.active_object; hm.data.materials.append(helmet)
    add_box("Visor", (0.38, 0.12, 0.14), (0, 0.21, 1.96), visor, 0.03)
    add_box("Scarf", (0.20, 0.72, 0.10), (0.10, -0.44, 1.66), saffron, 0.03, (0.25, 0, 0))
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "player_scooter.blend"))
    export_glb(VEH_DIR / "player_scooter.glb")

    # 2. Classic Indian Auto-Rickshaw (beveled curves, canopy roof, windshield, bumper, 3 wheels)
    reset_scene()
    yellow = make_pbr_mat("AutoYellow", (0.95, 0.76, 0.16, 1.0), 0.35, 0.15)
    green = make_pbr_mat("AutoGreen", (0.09, 0.45, 0.25, 1.0), 0.40, 0.12)
    canvas = make_pbr_mat("AutoCanvas", (0.13, 0.13, 0.15, 1.0), 0.88)
    glass = make_pbr_mat("AutoGlass", (0.65, 0.85, 0.92, 1.0), 0.10, 0.20)
    rubber = make_pbr_mat("AutoRubber", (0.10, 0.10, 0.12, 1.0), 0.92)
    chrome = make_pbr_mat("AutoChrome", (0.85, 0.87, 0.90, 1.0), 0.2, 0.9)
    lamp = make_pbr_mat("AutoLamp", (1.0, 0.95, 0.72, 1.0), 0.1, 0.0, "", (1.0, 0.90, 0.60, 1.0), 2.5)
    tail = make_pbr_mat("AutoTail", (0.92, 0.18, 0.16, 1.0), 0.2, 0.0, "", (0.9, 0.15, 0.12, 1.0), 1.6)

    add_cyl("WheelF", 0.30, 0.18, (0, 1.08, 0.30), rubber, 16, (0, math.pi / 2, 0))
    add_cyl("WheelRL", 0.30, 0.20, (-0.70, -0.84, 0.30), rubber, 16, (0, math.pi / 2, 0))
    add_cyl("WheelRR", 0.30, 0.20, (0.70, -0.84, 0.30), rubber, 16, (0, math.pi / 2, 0))
    add_box("ChassisGreen", (1.50, 2.55, 0.38), (0, -0.04, 0.50), green, 0.08)
    add_box("BodyYellow", (1.46, 2.42, 0.64), (0, -0.08, 0.92), yellow, 0.12)
    add_box("Canopy", (1.42, 1.88, 0.68), (0, -0.26, 1.62), canvas, 0.18)
    add_box("PillarFL", (0.10, 0.10, 0.72), (-0.64, 0.62, 1.32), yellow, 0.02)
    add_box("PillarFR", (0.10, 0.10, 0.72), (0.64, 0.62, 1.32), yellow, 0.02)
    add_box("Windshield", (1.18, 0.08, 0.50), (0, 0.64, 1.38), glass, 0.02, (-0.14, 0, 0))
    add_box("Bumper", (1.40, 0.12, 0.12), (0, 1.24, 0.44), chrome, 0.03)
    add_cyl("Headlamp", 0.15, 0.14, (0, 1.22, 0.76), lamp, 12, (math.pi / 2, 0, 0))
    add_box("TailL", (0.20, 0.08, 0.16), (-0.56, -1.32, 0.72), tail, 0.02)
    add_box("TailR", (0.20, 0.08, 0.16), (0.56, -1.32, 0.72), tail, 0.02)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "auto_rickshaw.blend"))
    export_glb(VEH_DIR / "auto_rickshaw.glb")


def main():
    build_charminar()
    build_mecca_masjid()
    build_bhagyalaxmi_shrine()
    build_upgraded_vehicles()
    print("[OK] All Blender .blend source files & PBR GLB assets built!")


if __name__ == "__main__":
    main()
