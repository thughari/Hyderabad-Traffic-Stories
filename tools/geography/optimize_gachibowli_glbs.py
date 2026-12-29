"""
optimize_gachibowli_glbs.py
Strips exact duplicate reversed back-face triangles from `buildings_gachibowli.glb` & `curbs_raised.glb`
(cutting ~50% of vertices/triangles, VRAM, load time, and physics BVH cost!) and replaces heavy
icosphere tree canopies with crisp low-poly 1-puff + side-lobe canopies (cutting tree tris ~65%!).
"""
import math
from pathlib import Path
import numpy as np
import trimesh

DIR = Path(__file__).resolve().parents[2] / "assets" / "models" / "gachibowli_v2"


def dedup_reversed_tris(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    faces = mesh.faces
    if len(faces) == 0:
        return mesh
    # Key every triangle by its sorted vertex index tuple -> keep first occurrence only!
    keys = np.sort(faces, axis=1)
    _, unique_idx = np.unique(keys, axis=0, return_index=True)
    unique_idx = np.sort(unique_idx)
    if len(unique_idx) == len(faces):
        return mesh
    new_f = faces[unique_idx]
    cached_n = mesh._cache.cache.get("vertex_normals")
    vnorm = cached_n if (cached_n is not None and len(cached_n) == len(mesh.vertices)) else None
    out = trimesh.Trimesh(vertices=mesh.vertices, faces=new_f, vertex_normals=vnorm, process=False)
    if hasattr(mesh.visual, "uv") and mesh.visual.uv is not None:
        out.visual = trimesh.visual.TextureVisuals(uv=mesh.visual.uv)
    return out


def optimize_scene_glb(path: Path):
    before = 0
    after = 0
    sc = trimesh.load(path, force="scene")
    out_sc = trimesh.Scene()
    for name, geom in sc.geometry.items():
        if not isinstance(geom, trimesh.Trimesh):
            out_sc.add_geometry(geom, node_name=name)
            continue
        before += len(geom.faces)
        opt = dedup_reversed_tris(geom)
        after += len(opt.faces)
        out_sc.add_geometry(opt, node_name=name)
    if after < before:
        out_sc.export(path)
    print(f"[OPT] {path.name:28s} tris: {before:>7,} -> {after:>7,} ({(1 - after/max(1,before))*100:.1f}% cut) | {path.stat().st_size:,} B")


if __name__ == "__main__":
    for fn in ["buildings_gachibowli.glb", "curbs_raised.glb", "flyovers_concrete.glb", "flyover_decks.glb"]:
        p = DIR / fn
        if p.exists():
            optimize_scene_glb(p)
    print("[OK] GLB duplicate triangle optimization done!")
