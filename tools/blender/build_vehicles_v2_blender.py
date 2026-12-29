"""
build_vehicles_v2_blender.py
Rebuilds ALL vehicles in Blender 5.3.1 to realistic multi-part, smooth-shaded, PBR-textured standards!
Saves editable `.blend` files under `assets/blender/` AND exports GLBs under `assets/models/vehicles/`.

CRITICAL COORDINATE RULE:
In Blender (`export_yup=True`), Blender `-Y` becomes glTF/Godot **`+Z` FORWARD**!
Every vehicle here is authored with its HEADLAMPS/FRONT facing **`-Y` in Blender** so ALL 4 GLBs
natively face **`+Z` FORWARD in Godot** with ZERO rotation hacks!

Vehicles generated:
  1. player_scooter.glb  (Honda Activa / Chetak style + detailed helmeted rider + brass Irani chai samovar crate!)
  2. auto_rickshaw.glb   (Authentic Hyderabad Bajaj RE yellow-green CNG auto, curved canvas canopy, driver, mirrors, TS 09 plate!)
  3. rtc_bus.glb         (Authentic Hyderabad TSRTC/TGSRTC red-ivory-green express bus, LED board, tinted windows, dual rear wheels!)
  4. maruti_car.glb      (Silver/white compact Indian hatchback sedan for rich realistic Old City traffic!)
"""
import math
from pathlib import Path
import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[2]
BLEND_DIR = ROOT / "assets" / "blender"
VEH_DIR = ROOT / "assets" / "models" / "vehicles"
TEX_DIR = ROOT / "assets" / "textures" / "morning"

BLEND_DIR.mkdir(parents=True, exist_ok=True)
VEH_DIR.mkdir(parents=True, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def pbr_mat(name, rgba, rough=0.45, metal=0.1, clearcoat=0.0, emit=None, emit_str=0.0, tex_path=None):
    m = bpy.data.materials.new(name=name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs and clearcoat > 0:
        bsdf.inputs["Coat Weight"].default_value = clearcoat
    if emit is not None and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = emit
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if tex_path and Path(tex_path).exists():
        img = bpy.data.images.load(str(tex_path), check_existing=True)
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = img
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def _smooth_and_uv(obj, planar_axis="Y"):
    for p in obj.data.polygons:
        p.use_smooth = True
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
            if planar_axis == "X":
                u = (co.y - min(ys)) / dy
                v = (co.z - min(zs)) / dz
            else:
                u = (co.x - min(xs)) / dx
                v = (co.z - min(zs)) / dz
            lp[uv].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()


def add_box(name, size, loc, mat, bevel=0.04, rot=(0, 0, 0), smooth=True, planar_axis="Y"):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth:
        _smooth_and_uv(o, planar_axis)
    o.data.materials.append(mat)
    return o


def add_cyl(name, r, h, loc, mat, segs=20, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    _smooth_and_uv(o)
    o.data.materials.append(mat)
    return o


def add_sphere(name, r, loc, mat, scale=(1, 1, 1), segs=18):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=12, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    _smooth_and_uv(o)
    o.data.materials.append(mat)
    return o


def add_wheel(name, radius, width, loc, m_rubber, m_rim, m_chrome):
    # Wheel rolls along Blender Y axis -> cylinder axis along X (rot_y = pi/2)
    rot = (0, math.pi * 0.5, 0)
    add_cyl(f"{name}_Tire", radius, width, loc, m_rubber, segs=24, rot=rot, bevel=radius * 0.14)
    add_cyl(f"{name}_Rim", radius * 0.60, width + 0.015, loc, m_rim, segs=18, rot=rot)
    add_cyl(f"{name}_Hub", radius * 0.22, width + 0.032, loc, m_chrome, segs=12, rot=rot)


def export_vehicle(filename: str, blend_name: str):
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / blend_name))
    bpy.ops.export_scene.gltf(
        filepath=str(VEH_DIR / filename),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[BLENDER VEH v2] Exported {filename} ({(VEH_DIR / filename).stat().st_size:,} B)")


def build_player_scooter():
    """Honda Activa / classic scooter facing -Y in Blender (= +Z forward in Godot!)"""
    reset_scene()
    m_body   = pbr_mat("ScooterTeal", (0.12, 0.52, 0.56, 1), rough=0.22, metal=0.35, clearcoat=0.85)
    m_accent = pbr_mat("ScooterCream", (0.94, 0.90, 0.80, 1), rough=0.26, metal=0.05, clearcoat=0.6)
    m_dark   = pbr_mat("DarkTrim", (0.12, 0.13, 0.15, 1), rough=0.72, metal=0.1)
    m_rubber = pbr_mat("Rubber", (0.06, 0.06, 0.07, 1), rough=0.88, metal=0.0)
    m_rim    = pbr_mat("AlloyRim", (0.72, 0.74, 0.78, 1), rough=0.28, metal=0.85)
    m_chrome = pbr_mat("Chrome", (0.92, 0.93, 0.95, 1), rough=0.12, metal=0.98)
    m_seat   = pbr_mat("LeatherSeat", (0.14, 0.11, 0.10, 1), rough=0.68)
    m_glass  = pbr_mat("DarkVisor", (0.05, 0.08, 0.12, 1), rough=0.08, metal=0.1, clearcoat=1.0)
    m_head   = pbr_mat("Headlamp", (1.0, 0.95, 0.80, 1), rough=0.15, emit=(1.0, 0.92, 0.72, 1), emit_str=2.2)
    m_amb    = pbr_mat("Amber", (0.98, 0.58, 0.08, 1), rough=0.25, emit=(1.0, 0.55, 0.08, 1), emit_str=1.0)
    m_tail   = pbr_mat("TailRed", (0.85, 0.10, 0.08, 1), rough=0.2, emit=(0.95, 0.12, 0.08, 1), emit_str=1.5)
    m_crate  = pbr_mat("WoodCrate", (0.58, 0.39, 0.22, 1), rough=0.85)
    m_brass  = pbr_mat("BrassSamovar", (0.88, 0.68, 0.22, 1), rough=0.20, metal=0.92)
    m_shirt  = pbr_mat("RiderShirt", (0.18, 0.36, 0.62, 1), rough=0.78)
    m_jeans  = pbr_mat("RiderJeans", (0.14, 0.20, 0.30, 1), rough=0.85)
    m_helmet = pbr_mat("RiderHelmet", (0.92, 0.34, 0.18, 1), rough=0.20, clearcoat=0.9)
    m_plate  = pbr_mat("PlateScoot", (1, 1, 1, 1), rough=0.5, tex_path=TEX_DIR / "plate_scoot.png")

    # Wheels (front at y = -0.66, rear at y = +0.62)
    add_wheel("WheelF", 0.25, 0.11, (0, -0.66, 0.25), m_rubber, m_rim, m_chrome)
    add_wheel("WheelR", 0.25, 0.12, (0, +0.62, 0.25), m_rubber, m_rim, m_chrome)
    # Front mudguard + telescopic fork tubes
    add_box("FrontFender", (0.20, 0.42, 0.14), (0, -0.69, 0.47), m_body, bevel=0.05, rot=(0.25, 0, 0))
    for sx in (-0.09, 0.09):
        add_cyl(f"Fork_{sx}", 0.025, 0.48, (sx, -0.62, 0.48), m_chrome, segs=10, rot=(-0.22, 0, 0))
    # Sculpted curved Activa front apron + inner glovebox leg-shield
    add_box("FrontApron", (0.52, 0.30, 0.68), (0, -0.56, 0.72), m_body, bevel=0.09, rot=(-0.22, 0, 0))
    add_box("FrontTrim", (0.22, 0.06, 0.44), (0, -0.71, 0.74), m_accent, bevel=0.02, rot=(-0.22, 0, 0))
    # Turn indicators on apron
    for sx in (-0.21, 0.21):
        add_box(f"Ind_{sx}", (0.10, 0.06, 0.05), (sx, -0.68, 0.88), m_amb, bevel=0.015)
    # Floorboard + underbody chassis + side rounded body cowls
    add_box("Floorboard", (0.48, 0.64, 0.09), (0, -0.16, 0.28), m_dark, bevel=0.02)
    add_box("Chassis", (0.42, 0.56, 0.28), (0, 0.18, 0.36), m_dark, bevel=0.05)
    for sx in (-0.22, 0.22):
        add_box(f"SidePanel_{sx}", (0.15, 0.82, 0.36), (sx, 0.38, 0.58), m_body, bevel=0.06)
        add_box(f"Stripe_{sx}", (0.02, 0.52, 0.045), (sx * 1.32, 0.38, 0.64), m_chrome, bevel=0.005)
    # Exhaust pipe on right side
    add_cyl("Exhaust", 0.045, 0.58, (0.26, 0.48, 0.28), m_chrome, segs=12, rot=(1.42, 0, 0))
    # Handlebar cowl, headlamp, grips, wing mirrors
    add_box("HeadCowl", (0.36, 0.22, 0.18), (0, -0.49, 1.07), m_body, bevel=0.05)
    add_cyl("Headlamp", 0.095, 0.06, (0, -0.60, 1.07), m_head, segs=16, rot=(math.pi * 0.5, 0, 0))
    add_cyl("HeadBezel", 0.11, 0.04, (0, -0.59, 1.07), m_chrome, segs=16, rot=(math.pi * 0.5, 0, 0))
    add_cyl("Handlebar", 0.022, 0.72, (0, -0.46, 1.06), m_dark, segs=10, rot=(0, math.pi * 0.5, 0))
    for sx in (-0.34, 0.34):
        add_cyl(f"Grip_{sx}", 0.028, 0.13, (sx, -0.46, 1.06), m_rubber, segs=10, rot=(0, math.pi * 0.5, 0))
        add_cyl(f"MirrorStalk_{sx}", 0.008, 0.19, (sx * 0.85, -0.46, 1.18), m_chrome, segs=8, rot=(0, -sx * 0.7, 0))
        add_box(f"Mirror_{sx}", (0.11, 0.03, 0.07), (sx * 1.06, -0.45, 1.26), m_dark, bevel=0.01)
    # Long padded vinyl seat + rear grab rail + tail-light + license plate
    add_box("Seat", (0.34, 0.72, 0.13), (0, 0.28, 0.76), m_seat, bevel=0.04)
    add_box("RearFender", (0.24, 0.18, 0.30), (0, 0.80, 0.44), m_dark, bevel=0.03, rot=(-0.2, 0, 0))
    add_box("Taillamp", (0.24, 0.05, 0.09), (0, 0.82, 0.66), m_tail, bevel=0.015)
    add_box("PlateRear", (0.20, 0.02, 0.09), (0, 0.89, 0.48), m_plate, bevel=0.002, smooth=False)
    # Wooden Chai Crate strapped to rear rack + gleaming BRASS Irani Chai Samovar Kettle!
    add_box("ChaiCrate", (0.46, 0.42, 0.28), (0, 0.68, 0.90), m_crate, bevel=0.02)
    add_cyl("ChaiKettleBody", 0.145, 0.32, (0, 0.68, 1.12), m_brass, segs=18, bevel=0.02)
    add_sphere("ChaiKettleLid", 0.115, (0, 0.68, 1.29), m_brass, scale=(1, 1, 0.55))
    add_cyl("ChaiCupStack", 0.042, 0.16, (-0.15, 0.56, 1.10), m_accent, segs=12)

    # Articulated Delivery Rider (helmeted, leaning slightly forward gripping bars!)
    add_box("RiderTorso", (0.34, 0.22, 0.48), (0, 0.02, 1.10), m_shirt, bevel=0.06, rot=(-0.18, 0, 0))
    for sx in (-0.13, 0.13):
        add_box(f"Thigh_{sx}", (0.14, 0.38, 0.14), (sx, -0.14, 0.82), m_jeans, bevel=0.04, rot=(0.25, 0, 0))
        add_box(f"Shin_{sx}", (0.12, 0.14, 0.36), (sx, -0.30, 0.54), m_jeans, bevel=0.03)
        add_cyl(f"Arm_{sx}", 0.052, 0.46, (sx * 1.9, -0.22, 1.18), m_shirt, segs=10, rot=(1.18, 0, -sx * 0.45))
    add_sphere("Helmet", 0.165, (0, -0.02, 1.48), m_helmet, scale=(0.95, 1.06, 1.0))
    add_box("Visor", (0.24, 0.12, 0.11), (0, -0.15, 1.48), m_glass, bevel=0.025)

    export_vehicle("player_scooter.glb", "player_scooter.blend")


def build_auto_rickshaw():
    """Iconic Hyderabad yellow-and-green Bajaj RE CNG auto facing -Y in Blender (= +Z Godot!)"""
    reset_scene()
    m_green  = pbr_mat("AutoGreen", (0.04, 0.38, 0.20, 1), rough=0.28, metal=0.25, clearcoat=0.75)
    m_yellow = pbr_mat("AutoYellow", (0.95, 0.72, 0.08, 1), rough=0.28, metal=0.20, clearcoat=0.75)
    m_canvas = pbr_mat("CanvasTop", (0.11, 0.12, 0.13, 1), rough=0.92)
    m_dark   = pbr_mat("AutoDark", (0.12, 0.13, 0.15, 1), rough=0.72)
    m_rubber = pbr_mat("Rubber", (0.06, 0.06, 0.07, 1), rough=0.88)
    m_rim    = pbr_mat("Rim", (0.72, 0.74, 0.76, 1), rough=0.32, metal=0.82)
    m_chrome = pbr_mat("Chrome", (0.90, 0.92, 0.94, 1), rough=0.14, metal=0.96)
    m_glass  = pbr_mat("AutoGlass", (0.55, 0.72, 0.80, 1), rough=0.06, metal=0.05, clearcoat=1.0)
    m_head   = pbr_mat("Head", (1.0, 0.95, 0.78, 1), rough=0.12, emit=(1.0, 0.90, 0.65, 1), emit_str=2.0)
    m_amb    = pbr_mat("Amber", (0.98, 0.56, 0.06, 1), rough=0.25, emit=(1.0, 0.55, 0.06, 1), emit_str=0.9)
    m_tail   = pbr_mat("Tail", (0.85, 0.08, 0.08, 1), rough=0.2, emit=(0.95, 0.10, 0.08, 1), emit_str=1.3)
    m_driver = pbr_mat("DriverShirt", (0.68, 0.72, 0.76, 1), rough=0.82)
    m_skin   = pbr_mat("DriverSkin", (0.48, 0.32, 0.22, 1), rough=0.65)
    m_plate  = pbr_mat("PlateAuto", (1, 1, 1, 1), rough=0.5, tex_path=TEX_DIR / "plate_auto.png")

    # 3 grooved wheels (front center, dual rear)
    add_wheel("WheelF", 0.24, 0.12, (0, -1.04, 0.24), m_rubber, m_rim, m_chrome)
    add_wheel("WheelRL", 0.24, 0.13, (-0.58, 0.78, 0.24), m_rubber, m_rim, m_chrome)
    add_wheel("WheelRR", 0.24, 0.13, (0.58, 0.78, 0.24), m_rubber, m_rim, m_chrome)

    # Lower green steel chassis tub + curved sloping Bajaj front nose
    add_box("Floor", (1.24, 2.02, 0.16), (0, 0.04, 0.34), m_dark, bevel=0.03)
    add_box("FrontFender", (0.34, 0.56, 0.16), (0, -1.05, 0.48), m_green, bevel=0.06, rot=(0.24, 0, 0))
    add_box("FrontCowling", (1.16, 0.44, 0.68), (0, -0.84, 0.76), m_green, bevel=0.10, rot=(-0.18, 0, 0))
    add_box("FrontBumper", (1.22, 0.08, 0.07), (0, -1.22, 0.42), m_dark, bevel=0.02)
    # Bright yellow upper side beltline & rear engine bay
    add_box("RearTubGreen", (1.28, 1.02, 0.56), (0, 0.56, 0.66), m_green, bevel=0.08)
    add_box("RearYellow", (1.26, 0.88, 0.42), (0, 0.64, 1.08), m_yellow, bevel=0.07)
    add_box("SideTrimL", (0.06, 0.90, 0.20), (-0.64, 0.58, 0.96), m_yellow, bevel=0.02)
    add_box("SideTrimR", (0.06, 0.90, 0.20), (0.64, 0.58, 0.96), m_yellow, bevel=0.02)
    # Side entry open passenger doorway frame + grab bars
    for sx in (-0.61, 0.61):
        add_cyl(f"MidPillar_{sx}", 0.022, 0.96, (sx, -0.02, 1.18), m_dark, segs=8)
        add_cyl(f"FrontPillar_{sx}", 0.022, 0.72, (sx * 0.92, -0.68, 1.38), m_yellow, segs=8, rot=(-0.20, 0, 0))
        add_cyl(f"Mirror_{sx}", 0.01, 0.16, (sx * 0.96, -0.78, 1.24), m_chrome, segs=8)
        add_box(f"MirHead_{sx}", (0.11, 0.03, 0.08), (sx * 1.08, -0.78, 1.26), m_dark, bevel=0.01)

    # Sloped glass windshield + black rubber frame + wiper
    add_box("WindshieldFrame", (1.12, 0.06, 0.54), (0, -0.72, 1.34), m_yellow, bevel=0.02, rot=(-0.22, 0, 0))
    add_box("Windshield", (0.98, 0.04, 0.44), (0, -0.74, 1.34), m_glass, bevel=0.008, rot=(-0.22, 0, 0))
    add_box("Wiper", (0.025, 0.02, 0.34), (0.04, -0.78, 1.28), m_dark, bevel=0.004, rot=(-0.22, 0.45, 0))

    # Realistic bowed black canvas soft-top canopy (curved multi-ribbed silhouette!)
    add_box("CanopyMain", (1.28, 1.72, 0.28), (0, 0.14, 1.66), m_canvas, bevel=0.11)
    add_box("CanopyCrown", (1.12, 1.50, 0.14), (0, 0.16, 1.78), m_canvas, bevel=0.06)
    add_box("RearCanvasBack", (1.22, 0.14, 0.48), (0, 0.98, 1.40), m_canvas, bevel=0.04)

    # Headlight, amber blinkers, plates, rear red lamps, spare wheel
    add_cyl("Headlamp", 0.125, 0.08, (0, -1.07, 0.78), m_head, segs=18, rot=(math.pi * 0.5, 0, 0))
    add_cyl("HeadRim", 0.145, 0.05, (0, -1.06, 0.78), m_chrome, segs=18, rot=(math.pi * 0.5, 0, 0))
    for sx in (-0.42, 0.42):
        add_box(f"Ind_{sx}", (0.12, 0.06, 0.07), (sx, -1.03, 0.78), m_amb, bevel=0.015)
        add_box(f"Tail_{sx}", (0.18, 0.05, 0.09), (sx * 1.1, 1.07, 0.68), m_tail, bevel=0.012)
    add_box("PlateFront", (0.32, 0.025, 0.11), (0, -1.16, 0.56), m_plate, bevel=0.002, smooth=False)
    add_box("PlateRear", (0.32, 0.025, 0.11), (0, 1.09, 0.56), m_plate, bevel=0.002, smooth=False)
    add_cyl("SpareTire", 0.21, 0.11, (0, 1.10, 0.88), m_rubber, segs=16, rot=(math.pi * 0.5, 0, 0))

    # Interior seats + visible driver silhouette inside!
    add_box("DriverSeat", (0.44, 0.36, 0.14), (0, -0.32, 0.62), m_dark, bevel=0.03)
    add_box("PassengerBench", (1.08, 0.44, 0.16), (0, 0.48, 0.66), m_dark, bevel=0.03)
    add_box("DriverTorso", (0.34, 0.22, 0.44), (0, -0.30, 0.98), m_driver, bevel=0.06)
    add_sphere("DriverHead", 0.125, (0, -0.32, 1.32), m_skin)

    export_vehicle("auto_rickshaw.glb", "auto_rickshaw.blend")


def build_rtc_bus():
    """Authentic Hyderabad TGSRTC / TSRTC Metro Express city bus facing -Y in Blender (= +Z Godot!)"""
    reset_scene()
    m_red    = pbr_mat("BusRed", (0.72, 0.14, 0.12, 1), rough=0.28, metal=0.18, clearcoat=0.72)
    m_ivory  = pbr_mat("BusIvory", (0.92, 0.90, 0.84, 1), rough=0.30, metal=0.08, clearcoat=0.65)
    m_green  = pbr_mat("BusGreenStripe", (0.10, 0.44, 0.24, 1), rough=0.32, clearcoat=0.65)
    m_dark   = pbr_mat("BusDark", (0.11, 0.12, 0.14, 1), rough=0.74)
    m_rubber = pbr_mat("Rubber", (0.06, 0.06, 0.07, 1), rough=0.88)
    m_rim    = pbr_mat("SteelRim", (0.70, 0.72, 0.75, 1), rough=0.30, metal=0.82)
    m_chrome = pbr_mat("Chrome", (0.92, 0.93, 0.95, 1), rough=0.14, metal=0.96)
    m_glass  = pbr_mat("TintedGlass", (0.10, 0.16, 0.22, 1), rough=0.05, metal=0.18, clearcoat=1.0)
    m_head   = pbr_mat("Headlamp", (1.0, 0.96, 0.84, 1), rough=0.10, emit=(1.0, 0.94, 0.78, 1), emit_str=2.2)
    m_tail   = pbr_mat("TailRed", (0.85, 0.08, 0.08, 1), rough=0.18, emit=(0.95, 0.10, 0.08, 1), emit_str=1.6)
    m_led    = pbr_mat("LED", (1, 1, 1, 1), rough=0.35, tex_path=TEX_DIR / "tsrtc_led_board.png")
    # Connect LED texture directly to Emission Color so "2Z CHARMINAR" stays crisp black-and-amber!
    for nd in m_led.node_tree.nodes:
        if nd.type == "TEX_IMAGE":
            bsdf = m_led.node_tree.nodes.get("Principled BSDF")
            m_led.node_tree.links.new(nd.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 0.65
            break
    m_plate  = pbr_mat("PlateBus", (1, 1, 1, 1), rough=0.5, tex_path=TEX_DIR / "plate_bus.png")

    # 4 detailed rubber tires (wider dual rear wheels!)
    add_wheel("WheelFL", 0.50, 0.28, (-1.12, -2.95, 0.50), m_rubber, m_rim, m_chrome)
    add_wheel("WheelFR", 0.50, 0.28, (1.12, -2.95, 0.50), m_rubber, m_rim, m_chrome)
    add_wheel("WheelRL", 0.50, 0.44, (-1.06, 2.35, 0.50), m_rubber, m_rim, m_chrome)
    add_wheel("WheelRR", 0.50, 0.44, (1.06, 2.35, 0.50), m_rubber, m_rim, m_chrome)

    # Smooth beveled full-length TSRTC bus coachwork (2.42m × 9.6m × 3.05m)
    add_box("SkirtDark", (2.42, 9.48, 0.32), (0, 0, 0.62), m_dark, bevel=0.04)
    add_box("LowerRed", (2.44, 9.52, 0.92), (0, 0, 1.24), m_red, bevel=0.08)
    add_box("GreenBelt", (2.46, 9.54, 0.18), (0, 0, 1.72), m_green, bevel=0.02)
    add_box("UpperIvory", (2.42, 9.48, 1.08), (0, 0, 2.34), m_ivory, bevel=0.08)
    add_box("RoofCap", (2.36, 9.32, 0.24), (0, 0, 2.98), m_ivory, bevel=0.10)
    # Raised roof ventilation hatches / AC units
    for ry in (-2.0, 0.8, 3.0):
        add_box(f"RoofHatch_{ry}", (1.05, 1.15, 0.14), (0, ry, 3.14), m_dark, bevel=0.03)

    # Individual dark-tinted passenger window bays (never one flat cyan strip!)
    for wy in (-2.6, -1.2, 0.2, 1.6, 3.0):
        for sx in (-1.22, 1.22):
            add_box(f"Win_{sx}_{wy}", (0.04, 1.16, 0.82), (sx, wy, 2.30), m_glass, bevel=0.01)
    # Folding glass passenger doors on left side (Indian LHT boarding!)
    for dy in (-3.65, 3.65):
        add_box(f"Door_{dy}", (0.06, 0.92, 1.88), (-1.21, dy, 1.62), m_dark, bevel=0.015)
        add_box(f"DoorGlass_{dy}", (0.08, 0.68, 0.92), (-1.22, dy, 2.02), m_glass, bevel=0.01)

    # Front split panoramic windshield + rubber gasket + LED route board + wipers + mirrors
    add_box("FrontGasket", (2.18, 0.08, 1.04), (0, -4.74, 2.24), m_dark, bevel=0.02)
    add_box("FrontWindL", (0.98, 0.06, 0.90), (-0.52, -4.76, 2.24), m_glass, bevel=0.01)
    add_box("FrontWindR", (0.98, 0.06, 0.90), (0.52, -4.76, 2.24), m_glass, bevel=0.01)
    add_box("LEDBoard", (1.62, 0.06, 0.34), (0, -4.75, 2.86), m_led, bevel=0.01, smooth=False)
    for sx in (-0.52, 0.52):
        add_box(f"Wiper_{sx}", (0.03, 0.03, 0.64), (sx, -4.80, 2.02), m_dark, bevel=0.005, rot=(0, 0.42, 0))
    # Long-arm chrome side mirrors
    for sx in (-1.34, 1.34):
        add_cyl(f"MirArm_{sx}", 0.018, 0.36, (sx * 0.92, -4.68, 2.25), m_dark, segs=8, rot=(0, math.pi * 0.5, 0))
        add_box(f"MirHead_{sx}", (0.12, 0.06, 0.32), (sx * 1.06, -4.68, 2.15), m_dark, bevel=0.015)

    # Front bumper, radiator grille, dual headlamps, plates, rear tail cluster
    add_box("FrontBumper", (2.46, 0.24, 0.26), (0, -4.76, 0.68), m_dark, bevel=0.04)
    add_box("Grille", (1.12, 0.08, 0.34), (0, -4.76, 1.06), m_dark, bevel=0.02)
    for sx in (-0.84, 0.84):
        add_cyl(f"Head_{sx}", 0.145, 0.06, (sx, -4.77, 1.04), m_head, segs=16, rot=(math.pi * 0.5, 0, 0))
        add_cyl(f"HeadRim_{sx}", 0.165, 0.04, (sx, -4.76, 1.04), m_chrome, segs=16, rot=(math.pi * 0.5, 0, 0))
        add_box(f"Tail_{sx}", (0.28, 0.06, 0.22), (sx * 1.12, 4.77, 1.08), m_tail, bevel=0.015)
    add_box("RearWindow", (1.82, 0.06, 0.72), (0, 4.74, 2.30), m_glass, bevel=0.01)
    add_box("RearBumper", (2.46, 0.22, 0.24), (0, 4.76, 0.68), m_dark, bevel=0.04)
    add_box("PlateFront", (0.48, 0.025, 0.14), (0, -4.89, 0.68), m_plate, bevel=0.002, smooth=False)
    add_box("PlateRear", (0.48, 0.025, 0.14), (0, 4.88, 0.68), m_plate, bevel=0.002, smooth=False)

    export_vehicle("rtc_bus.glb", "rtc_bus.blend")


def build_maruti_car():
    """Realistic silver-white Indian compact hatchback facing -Y in Blender (= +Z Godot!)"""
    reset_scene()
    m_body   = pbr_mat("CarSilver", (0.80, 0.82, 0.85, 1), rough=0.22, metal=0.45, clearcoat=0.9)
    m_dark   = pbr_mat("CarDark", (0.10, 0.11, 0.13, 1), rough=0.72)
    m_rubber = pbr_mat("Rubber", (0.06, 0.06, 0.07, 1), rough=0.88)
    m_rim    = pbr_mat("Rim", (0.76, 0.78, 0.82, 1), rough=0.25, metal=0.85)
    m_chrome = pbr_mat("Chrome", (0.92, 0.93, 0.95, 1), rough=0.14, metal=0.96)
    m_glass  = pbr_mat("CarGlass", (0.12, 0.18, 0.24, 1), rough=0.05, metal=0.15, clearcoat=1.0)
    m_head   = pbr_mat("Head", (1.0, 0.96, 0.82, 1), rough=0.12, emit=(1.0, 0.94, 0.78, 1), emit_str=1.8)
    m_tail   = pbr_mat("Tail", (0.85, 0.08, 0.08, 1), rough=0.2, emit=(0.95, 0.10, 0.08, 1), emit_str=1.3)
    m_plate  = pbr_mat("PlateCar", (1, 1, 1, 1), rough=0.5, tex_path=TEX_DIR / "plate_car.png")

    add_wheel("WheelFL", 0.30, 0.18, (-0.76, -1.18, 0.30), m_rubber, m_rim, m_chrome)
    add_wheel("WheelFR", 0.30, 0.18, (0.76, -1.18, 0.30), m_rubber, m_rim, m_chrome)
    add_wheel("WheelRL", 0.30, 0.18, (-0.76, 1.18, 0.30), m_rubber, m_rim, m_chrome)
    add_wheel("WheelRR", 0.30, 0.18, (0.76, 1.18, 0.30), m_rubber, m_rim, m_chrome)

    add_box("LowerBody", (1.68, 3.68, 0.60), (0, 0, 0.62), m_body, bevel=0.12)
    add_box("Cabin", (1.46, 2.02, 0.56), (0, 0.26, 1.14), m_body, bevel=0.14)
    add_box("WindshieldF", (1.36, 0.56, 0.10), (0, -0.78, 1.13), m_glass, bevel=0.015, rot=(0.92, 0, 0))
    add_box("WindshieldR", (1.34, 0.44, 0.10), (0, 1.32, 1.13), m_glass, bevel=0.015, rot=(-1.05, 0, 0))
    for sx in (-0.76, 0.76):
        add_box(f"SideGlass_{sx}", (0.06, 1.56, 0.36), (sx, 0.28, 1.15), m_glass, bevel=0.008)
        add_box(f"Mirror_{sx}", (0.16, 0.08, 0.09), (sx * 1.16, -0.64, 0.96), m_body, bevel=0.02)
        add_box(f"Head_{sx}", (0.28, 0.10, 0.14), (sx * 0.78, -1.84, 0.72), m_head, bevel=0.03)
        add_box(f"Tail_{sx}", (0.26, 0.08, 0.16), (sx * 0.80, 1.84, 0.78), m_tail, bevel=0.02)
    add_box("Grille", (0.76, 0.08, 0.16), (0, -1.83, 0.56), m_dark, bevel=0.02)
    add_box("PlateFront", (0.40, 0.025, 0.11), (0, -1.86, 0.44), m_plate, bevel=0.002, smooth=False)
    add_box("PlateRear", (0.40, 0.025, 0.11), (0, 1.86, 0.52), m_plate, bevel=0.002, smooth=False)

    export_vehicle("maruti_car.glb", "maruti_car.blend")


if __name__ == "__main__":
    build_player_scooter()
    build_auto_rickshaw()
    build_rtc_bus()
    build_maruti_car()
    print("[OK] All 4 ultra-detailed Blender v2 vehicles exported natively facing +Z in Godot!")
