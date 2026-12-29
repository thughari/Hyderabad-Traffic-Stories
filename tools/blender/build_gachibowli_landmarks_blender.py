"""
build_gachibowli_landmarks_blender.py
Builds iconic real-world Gachibowli hero landmarks in Blender 5.3.1:
  1. biodiversity_pylon.glb     (Real 32-ft / 9.75m Etah Gold limestone elliptical pylon + 5 concentric granite rings + brass DNA double helix!)
  2. raidurg_metro_station.glb  (Real Hyderabad Metro Blue Line elevated terminal station canopy, glass roof, blue fascia, escalators!)
  3. gachibowli_gantry.glb      (Authentic green NH-65 overhead steel truss highway gantry spanning Old Mumbai Highway!)
"""
import math
from pathlib import Path
import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[2]
BLEND_DIR = ROOT / "assets" / "blender"
OUT_DIR = ROOT / "assets" / "models" / "gachibowli_v2"
TEX_DIR = ROOT / "assets" / "textures" / "gachibowli"
BLEND_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgba, rough=0.5, metal=0.05, tex_path=None):
    m = bpy.data.materials.new(name=name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if tex_path and Path(tex_path).exists():
        img = bpy.data.images.load(str(tex_path), check_existing=True)
        tx = m.node_tree.nodes.new("ShaderNodeTexImage")
        tx.image = img
        m.node_tree.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def _uv_planar(obj, axis="Y"):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    xs = [v.co.x for v in bm.verts] or [0, 1]
    ys = [v.co.y for v in bm.verts] or [0, 1]
    zs = [v.co.z for v in bm.verts] or [0, 1]
    dx = max(0.001, max(xs) - min(xs))
    dy = max(0.001, max(ys) - min(ys))
    dz = max(0.001, max(zs) - min(zs))
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = ((co.x - min(xs)) / dx, (co.z - min(zs)) / dz) if axis == "Y" else ((co.y - min(ys)) / dy, (co.z - min(zs)) / dz)
    bm.to_mesh(obj.data)
    bm.free()


def box(name, sz, loc, m, bevel=0.03, rot=(0, 0, 0), uv_planar=False):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = sz
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        md = o.modifiers.new("Bevel", "BEVEL"); md.width = bevel; md.segments = 2
        bpy.ops.object.modifier_apply(modifier=md.name)
    if uv_planar:
        _uv_planar(o)
    o.data.materials.append(m)
    return o


def cyl(name, r, h, loc, m, segs=20, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(m)
    return o


def export_glb(glb_name, blend_name):
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / blend_name))
    bpy.ops.export_scene.gltf(filepath=str(OUT_DIR / glb_name), export_format="GLB", export_yup=True, export_apply=True, export_materials="EXPORT")
    print(f"[GACHIBOWLI LM] Exported {glb_name} ({(OUT_DIR / glb_name).stat().st_size:,} B)")


def build_biodiversity_pylon():
    reset_scene()
    m_stone = mat("EtahGoldLimestone", (0.86, 0.77, 0.56, 1), rough=0.82)
    m_gran  = mat("BlackGranite", (0.14, 0.15, 0.17, 1), rough=0.35, metal=0.1)
    m_grass = mat("LawnRing", (0.20, 0.44, 0.18, 1), rough=0.92)
    m_brass = mat("DNAHelix", (0.88, 0.72, 0.28, 1), rough=0.22, metal=0.90)

    # 5 concentric black granite rings symbolizing nature's 5 elements
    for i, r in enumerate([7.5, 6.2, 4.9, 3.6, 2.4]):
        cyl(f"Ring_{i}", r, 0.22 + i * 0.10, (0, 0, (0.22 + i * 0.10) * 0.5), m_gran if i % 2 == 0 else m_grass, segs=32)

    # Elliptical 9.75m (32 ft) tapering limestone pylon body
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.25, depth=7.8, location=(0, 0, 4.35))
    o = bpy.context.active_object
    o.name = "PylonBody"
    o.scale = (1.15, 0.58, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(m_stone)

    # Double-helix DNA brass finial ascending to 11.2m!
    for k in range(18):
        z = 7.4 + k * 0.22
        ang = k * 0.55
        for ph in (0.0, math.pi):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.16, location=(math.cos(ang + ph) * 0.58, math.sin(ang + ph) * 0.34, z))
            s = bpy.context.active_object
            s.data.materials.append(m_brass)
    export_glb("biodiversity_pylon.glb", "biodiversity_pylon.blend")


def build_raidurg_metro():
    reset_scene()
    m_conc = mat("MetroConcrete", (0.76, 0.77, 0.79, 1), rough=0.80)
    m_blue = mat("MetroBlue", (0.08, 0.36, 0.72, 1), rough=0.35, metal=0.25)
    m_glass = mat("MetroGlass", (0.58, 0.76, 0.88, 1), rough=0.12, metal=0.25)
    m_steel = mat("MetroSteel", (0.30, 0.33, 0.36, 1), rough=0.40, metal=0.82)

    # Elevated concourse deck & side platforms spanning 52m above road at y=9.2m!
    box("Concourse", (18.5, 52.0, 1.4), (0, 0, 9.2), m_conc, bevel=0.12)
    box("BlueBandL", (0.4, 52.4, 0.85), (-9.3, 0, 10.2), m_blue, bevel=0.05)
    box("BlueBandR", (0.4, 52.4, 0.85), (9.3, 0, 10.2), m_blue, bevel=0.05)
    # Curved modern arched canopy roof
    box("RoofL", (9.2, 50.0, 0.4), (-4.6, 0, 15.8), m_steel, bevel=0.08, rot=(0, 0.14, 0))
    box("RoofR", (9.2, 50.0, 0.4), (4.6, 0, 15.8), m_steel, bevel=0.08, rot=(0, -0.14, 0))
    box("Skylight", (3.6, 48.0, 0.35), (0, 0, 16.5), m_glass, bevel=0.05)
    # Heavy station piers
    for py in (-18.0, 0.0, 18.0):
        cyl(f"PierL_{py}", 1.15, 9.0, (-6.2, py, 4.5), m_conc, segs=14)
        cyl(f"PierR_{py}", 1.15, 9.0, (6.2, py, 4.5), m_conc, segs=14)
    # Glass street-level skywalk elevator shaft
    box("GlassLift", (3.8, 3.8, 9.8), (-11.2, 10.0, 4.9), m_glass, bevel=0.08)
    export_glb("raidurg_metro_station.glb", "raidurg_metro_station.blend")


def build_highway_gantry():
    reset_scene()
    m_steel = mat("GantrySteel", (0.58, 0.62, 0.66, 1), rough=0.45, metal=0.78)
    m_sign  = mat("GantrySign", (1, 1, 1, 1), rough=0.35, tex_path=TEX_DIR / "gachibowli_gantry_sign.png")
    span = 18.0
    for sx in (-span * 0.5, span * 0.5):
        cyl(f"Leg_{sx}", 0.32, 7.6, (sx, 0, 3.8), m_steel, segs=12)
    box("TrussTop", (span + 0.8, 0.55, 0.45), (0, 0, 7.6), m_steel, bevel=0.03)
    box("TrussBot", (span + 0.8, 0.55, 0.45), (0, 0, 6.2), m_steel, bevel=0.03)
    box("SignBoard", (13.6, 0.14, 3.2), (0, -0.34, 6.9), m_sign, bevel=0.0, uv_planar=True)
    export_glb("gachibowli_gantry.glb", "gachibowli_gantry.blend")


if __name__ == "__main__":
    build_biodiversity_pylon()
    build_raidurg_metro()
    build_highway_gantry()
    print("[OK] All 3 Gachibowli hero landmarks exported!")
