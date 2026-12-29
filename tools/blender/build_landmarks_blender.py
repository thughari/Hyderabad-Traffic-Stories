"""
tools/blender/build_landmarks_blender.py
Reproducible Blender (bpy) headless script for upgrading/re-exporting high-detail beveled
Hyderabad Old City landmark models directly to GLB for Godot 4.x.

Uses Blender Z-up coordinates cleanly; glTF exporter converts Z-up -> Y-up via export_yup=True.

Usage:
    blender --background --python tools/blender/build_landmarks_blender.py
"""
from pathlib import Path

try:
    import bpy
except ImportError:
    raise SystemExit("Run this script inside Blender: blender --background --python tools/blender/build_landmarks_blender.py")

OUT_DIR = Path(__file__).resolve().parents[2] / "assets" / "models" / "landmarks"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name: str, rgba, rough=0.78, metal=0.05):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
    return m


def add_box(name, size, loc, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.materials.append(mat)
    return obj


def add_cyl(name, r, h, loc, mat, segs=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_cone(name, r1, r2, h, loc, mat, segs=16):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def export_glb(filename: str):
    out = OUT_DIR / filename
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_yup=True)
    print(f"[BLENDER GLB] Exported {out} ({out.stat().st_size:,} bytes)")


def build_charminar_high():
    """Charminar in Blender Z-up: ~20m × 20m plan, ~56m total minaret tip height."""
    clear_scene()
    cream = make_mat("LimePlaster", (0.92, 0.83, 0.71, 1.0), 0.78)
    sand = make_mat("Sandstone", (0.85, 0.73, 0.57, 1.0), 0.82)
    carved = make_mat("CarvedStone", (0.74, 0.58, 0.40, 1.0), 0.76)
    ivory = make_mat("IvoryDome", (0.97, 0.93, 0.86, 1.0), 0.65)
    recess = make_mat("ArchShadow", (0.24, 0.15, 0.17, 1.0), 0.92)
    gold = make_mat("GildedFinial", (0.88, 0.69, 0.27, 1.0), 0.28, 0.82)

    # Stepped base plinth (Blender Z-up!)
    add_box("PlinthOuter", (23.6, 23.6, 0.7), (0, 0, 0.35), carved, 0.08)
    add_box("PlinthInner", (21.4, 21.4, 0.5), (0, 0, 0.95), sand, 0.06)

    # Four thick corner piers (real open cross-passage!)
    for px in (-7.2, 7.2):
        for py in (-7.2, 7.2):
            add_box(f"Pier_{px}_{py}", (5.6, 5.6, 22.8), (px, py, 12.6), cream, 0.08)

    # Arch spandrel lintels framing all 4 directions
    add_box("LintelN", (12.0, 2.6, 4.2), (0, 8.7, 21.9), cream, 0.06)
    add_box("LintelS", (12.0, 2.6, 4.2), (0, -8.7, 21.9), cream, 0.06)
    add_box("LintelE", (2.6, 12.0, 4.2), (8.7, 0, 21.9), cream, 0.06)
    add_box("LintelW", (2.6, 12.0, 4.2), (-8.7, 0, 21.9), cream, 0.06)

    # Main cornice & upper gallery colonnade floor
    add_box("Cornice", (21.4, 21.4, 1.0), (0, 0, 24.4), carved, 0.08)
    add_box("UpperGallery", (20.2, 20.2, 5.2), (0, 0, 27.5), sand, 0.08)
    add_box("TerraceSlab", (20.8, 20.8, 0.8), (0, 0, 30.5), ivory, 0.06)

    # Upper arcade recessed niches (5 per side)
    for i in range(-2, 3):
        off = i * 3.1
        add_box(f"NicheN_{i}", (1.5, 0.4, 2.8), (off, 10.1, 27.4), recess)
        add_box(f"NicheS_{i}", (1.5, 0.4, 2.8), (off, -10.1, 27.4), recess)
        add_box(f"NicheE_{i}", (0.4, 1.5, 2.8), (10.1, off, 27.4), recess)
        add_box(f"NicheW_{i}", (0.4, 1.5, 2.8), (-10.1, off, 27.4), recess)

    # Parapet merlons
    for i in range(-4, 5):
        off = i * 2.15
        add_box(f"MerlonN_{i}", (1.0, 0.8, 1.4), (off, 9.6, 31.6), ivory, 0.04)
        add_box(f"MerlonS_{i}", (1.0, 0.8, 1.4), (off, -9.6, 31.6), ivory, 0.04)
        add_box(f"MerlonE_{i}", (0.8, 1.0, 1.4), (9.6, off, 31.6), ivory, 0.04)
        add_box(f"MerlonW_{i}", (0.8, 1.0, 1.4), (-9.6, off, 31.6), ivory, 0.04)

    # Rooftop mosque pavilion + central dome
    add_box("RoofMosque", (9.2, 14.4, 3.6), (-2.4, 0, 32.7), cream, 0.06)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.9, location=(-2.4, 0, 36.2))
    mdome = bpy.context.active_object
    mdome.scale = (1.0, 1.0, 0.92)
    mdome.data.materials.append(ivory)
    add_cyl("MosqueFinial", 0.14, 1.4, (-2.4, 0, 39.2), gold, 10)

    # Four towering multi-tier minarets rising to ~56m!
    for mx in (-9.3, 9.3):
        for my in (-9.3, 9.3):
            add_cyl(f"MinPlinth_{mx}_{my}", 2.65, 3.0, (mx, my, 1.5), carved, 8)
            add_cone(f"MinBase_{mx}_{my}", 2.35, 1.98, 22.0, (mx, my, 14.0), cream, 16)
            add_cone(f"Corbel1_{mx}_{my}", 2.05, 3.0, 1.2, (mx, my, 25.4), carved, 16)
            add_cyl(f"Balc1_{mx}_{my}", 3.02, 1.05, (mx, my, 26.5), ivory, 16)
            add_cone(f"MinMid_{mx}_{my}", 1.92, 1.65, 10.0, (mx, my, 31.8), cream, 16)
            add_cone(f"Corbel2_{mx}_{my}", 1.75, 2.55, 1.1, (mx, my, 37.2), carved, 16)
            add_cyl(f"Balc2_{mx}_{my}", 2.58, 1.0, (mx, my, 38.2), ivory, 16)
            add_cone(f"MinTop_{mx}_{my}", 1.58, 1.38, 7.2, (mx, my, 42.1), sand, 16)
            add_cone(f"Corbel3_{mx}_{my}", 1.45, 2.25, 0.95, (mx, my, 46.1), carved, 16)
            add_cyl(f"Balc3_{mx}_{my}", 2.26, 0.85, (mx, my, 47.0), ivory, 16)
            add_cyl(f"Cupola_{mx}_{my}", 1.45, 2.2, (mx, my, 48.5), recess, 12)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.95, location=(mx, my, 51.3))
            md = bpy.context.active_object
            md.scale = (1.0, 1.0, 1.18)
            md.data.materials.append(ivory)
            add_cyl(f"Finial_{mx}_{my}", 0.16, 2.5, (mx, my, 54.7), gold, 10)

    export_glb("charminar_blender_high.glb")


if __name__ == "__main__":
    build_charminar_high()
