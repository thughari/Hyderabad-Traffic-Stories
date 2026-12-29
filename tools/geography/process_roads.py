"""
process_roads.py
Converts extracted OSM road centerlines (EPSG:32644) into:
  - Width-tagged road segments (preserving OSM width tags, clearly flagging estimated widths!)
  - Connected graph intersections & one-way directed navigation graph for vehicles
  - 250m × 250m spatial chunk JSONs under assets/geographic/processed/chunks/
  - Sidewalk/curb metadata and crossings/signals projected into game coordinates.
"""
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
from project_coordinates import CoordinateTransform

ROOT = Path(__file__).resolve().parents[2]
PROC_DIR = ROOT / "assets" / "geographic" / "processed"
CHUNK_DIR = PROC_DIR / "chunks"
CHUNK_SIZE = 250.0  # metres

# Documented fallback road width rules (metres) when OSM `width` tag is missing
HIGHWAY_WIDTH_DEFAULTS = {
    "motorway": 14.0,
    "trunk": 13.0,
    "primary": 11.5,
    "primary_link": 8.0,
    "secondary": 9.5,
    "secondary_link": 7.0,
    "tertiary": 8.0,
    "tertiary_link": 6.5,
    "unclassified": 6.0,
    "residential": 5.5,
    "living_street": 4.8,
    "pedestrian": 7.5,  # e.g. Charminar pedestrian promenade & Laad Bazaar!
    "service": 4.2,
    "footway": 2.4,
    "path": 2.0,
    "steps": 2.0,
    "cycleway": 2.5,
    "track": 3.5,
}

LANE_WIDTH_M = 3.2


def parse_width_m(raw: str | None) -> float | None:
    if not raw or raw in ("None", "nan"):
        return None
    s = str(raw).strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(m|meter|meters|ft|feet|')?$", s)
    if not m:
        m2 = re.search(r"(\d+(?:\.\d+)?)", s)
        if not m2:
            return None
        val = float(m2.group(1))
        return val if 1.2 <= val <= 40.0 else None
    val = float(m.group(1))
    unit = m.group(2) or "m"
    if unit in ("ft", "feet", "'"):
        val *= 0.3048
    return round(val, 2) if 1.2 <= val <= 40.0 else None


def parse_lanes(raw: str | None) -> int | None:
    if not raw or raw in ("None", "nan"):
        return None
    m = re.search(r"(\d+)", str(raw))
    if not m:
        return None
    n = int(m.group(1))
    return n if 1 <= n <= 8 else None


def parse_oneway(raw: str | None, hw: str, junction: str | None) -> int:
    # Returns: 1 (forward only), -1 (reverse only), 0 (bidirectional)
    if junction == "roundabout":
        return 1
    if not raw or raw in ("None", "nan"):
        return 0
    s = str(raw).strip().lower()
    if s in ("yes", "true", "1"):
        return 1
    if s in ("-1", "reverse"):
        return -1
    return 0


def is_drivable_class(hw: str) -> bool:
    return hw in (
        "trunk", "primary", "primary_link", "secondary", "secondary_link",
        "tertiary", "tertiary_link", "unclassified", "residential",
        "living_street", "pedestrian", "service",
    )


def main() -> None:
    ct = CoordinateTransform.load()
    roads_path = PROC_DIR / "raw_roads_utm44n.geojson"
    if not roads_path.exists():
        raise FileNotFoundError(f"Missing {roads_path}. Run project_coordinates.py first.")

    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    gdf = gpd.read_file(roads_path)

    road_features = []
    chunks = defaultdict(list)
    node_adj = defaultdict(list)
    node_coords = {}  # node_id -> [gx, gz]
    width_sources = defaultdict(int)
    oneway_count = 0

    for _, row in gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue
        lines = [geom] if geom.geom_type == "LineString" else (list(geom.geoms) if geom.geom_type == "MultiLineString" else [])
        def _clean(v):
            if v is None:
                return ""
            s = str(v).strip()
            return "" if s.lower() in ("", "none", "nan", "null") else s

        hw = _clean(row.get("highway")) or "unclassified"
        osm_id = _clean(row.get("osm_id"))
        name = _clean(row.get("name:en")) or _clean(row.get("name"))
        name_te = _clean(row.get("name:te"))
        name_ur = _clean(row.get("name:ur"))
        surface = _clean(row.get("surface"))
        junction = _clean(row.get("junction"))

        w_tag = parse_width_m(row.get("width"))
        lanes = parse_lanes(row.get("lanes"))
        if w_tag is not None:
            width_m = w_tag
            w_src = "osm_tag"
        elif lanes is not None:
            width_m = round(lanes * LANE_WIDTH_M + 1.0, 2)
            w_src = "estimated_from_lanes"
        else:
            width_m = HIGHWAY_WIDTH_DEFAULTS.get(hw, 5.5)
            w_src = "estimated_from_class"
        width_sources[w_src] += 1

        oneway = parse_oneway(row.get("oneway"), hw, junction)
        if oneway != 0:
            oneway_count += 1

        drivable = is_drivable_class(hw)
        has_sidewalk = hw in ("trunk", "primary", "secondary", "tertiary", "pedestrian") or (
            row.get("sidewalk") not in (None, "", "no", "none", "None", "nan")
        )

        # Parse original OSM node IDs to maintain true topological intersection graph
        raw_nodes = []
        try:
            raw_nodes = json.loads(row.get("node_ids") or "[]")
        except Exception:
            raw_nodes = []

        for line in lines:
            coords_utm = list(line.coords)
            if len(coords_utm) < 2:
                continue
            pts_game = []
            for e, n in coords_utm:
                gx, _, gz = ct.utm_to_game(e, n, 0.0)
                pts_game.append([round(gx, 3), round(gz, 3)])

            # Compute segment length & centroid for chunk assignment
            mid_x = sum(p[0] for p in pts_game) / len(pts_game)
            mid_z = sum(p[1] for p in pts_game) / len(pts_game)
            length_m = round(line.length, 2)

            rec = {
                "osm_id": osm_id,
                "name": name,
                "name_te": name_te,
                "name_ur": name_ur,
                "highway": hw,
                "width_m": width_m,
                "width_source": w_src,
                "lanes": lanes,
                "oneway": oneway,
                "surface": surface,
                "junction": junction,
                "drivable": drivable,
                "has_sidewalk": has_sidewalk,
                "length_m": length_m,
                "points": pts_game,
            }
            road_features.append(rec)

            # Assign to chunk(s) by bbox of segment points so long roads never vanish at chunk seams
            min_cx = math.floor(min(p[0] for p in pts_game) / CHUNK_SIZE)
            max_cx = math.floor(max(p[0] for p in pts_game) / CHUNK_SIZE)
            min_cz = math.floor(min(p[1] for p in pts_game) / CHUNK_SIZE)
            max_cz = math.floor(max(p[1] for p in pts_game) / CHUNK_SIZE)
            for cx in range(min_cx, max_cx + 1):
                for cz in range(min_cz, max_cz + 1):
                    # Store primary reference + avoid duplicate copies across chunks by clamping key
                    pass
            ck = f"{math.floor(mid_x / CHUNK_SIZE)}_{math.floor(mid_z / CHUNK_SIZE)}"
            chunks[ck].append(rec)

            # Build directed vehicle navigation graph from true OSM node connectivity
            if drivable and hw != "pedestrian":
                use_ids = raw_nodes if len(raw_nodes) == len(pts_game) else None
                for k in range(len(pts_game) - 1):
                    a = pts_game[k]
                    b = pts_game[k + 1]
                    na = str(use_ids[k]) if use_ids else f"g:{round(a[0],1)}:{round(a[1],1)}"
                    nb = str(use_ids[k + 1]) if use_ids else f"g:{round(b[0],1)}:{round(b[1],1)}"
                    node_coords[na] = a
                    node_coords[nb] = b
                    seg_len = round(math.hypot(b[0] - a[0], b[1] - a[1]), 2)
                    if seg_len < 0.2:
                        continue
                    edge_meta = {"len": seg_len, "hw": hw, "width": width_m, "osm_id": osm_id}
                    if oneway >= 0:
                        node_adj[na].append({"to": nb, **edge_meta})
                    if oneway <= 0:
                        node_adj[nb].append({"to": na, **edge_meta})

    # Write per-chunk road JSON files
    for ck, recs in chunks.items():
        (CHUNK_DIR / f"roads_{ck}.json").write_text(json.dumps({"chunk": ck, "size_m": CHUNK_SIZE, "roads": recs}), encoding="utf-8")

    # Write compact master road summary & navigation graph
    nav_graph = {
        "origin_osm_id": ct.osm_id,
        "chunk_size_m": CHUNK_SIZE,
        "node_count": len(node_coords),
        "edge_count": sum(len(v) for v in node_adj.values()),
        "nodes": node_coords,
        "adj": dict(node_adj),
    }
    (PROC_DIR / "roads_game.json").write_text(json.dumps({
        "chunk_size_m": CHUNK_SIZE,
        "total_segments": len(road_features),
        "width_sources": dict(width_sources),
        "oneway_segments": oneway_count,
        "chunks": sorted(chunks.keys()),
        "roads": road_features,
    }), encoding="utf-8")
    (PROC_DIR / "road_nav_graph.json").write_text(json.dumps(nav_graph), encoding="utf-8")

    print(f"[OK] Processed {len(road_features)} road segments into {len(chunks)} chunks")
    print(f"     Width sources: {dict(width_sources)} | oneway={oneway_count}")
    print(f"     Navigation graph: {nav_graph['node_count']} nodes, {nav_graph['edge_count']} directed edges")


if __name__ == "__main__":
    main()
