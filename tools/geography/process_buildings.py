"""
process_buildings.py
Processes extracted OSM building polygons (EPSG:32644) into validated, height-resolved,
architecturally styled 3D footprint JSONs grouped into 250m × 250m spatial chunks.
Also writes landmark metadata & POI game coordinates for Three.js.
"""
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
from shapely.validation import make_valid
from project_coordinates import CoordinateTransform

ROOT = Path(__file__).resolve().parents[2]
PROC_DIR = ROOT / "assets" / "geographic" / "processed"
CHUNK_DIR = PROC_DIR / "chunks"
CHUNK_SIZE = 250.0

LEVEL_HEIGHT_M = 3.4
PLINTH_HEIGHT_M = 0.6

# Documented fallback height rules when neither `height` nor `building:levels` exists
BUILDING_HEIGHT_RULES = {
    "mosque": 12.0,
    "temple": 10.5,
    "church": 11.5,
    "public": 11.0,
    "civic": 11.0,
    "government": 12.5,
    "hospital": 12.5,
    "school": 9.8,
    "college": 11.0,
    "hotel": 12.5,
    "commercial": 10.2,
    "retail": 8.4,
    "apartments": 13.5,
    "warehouse": 6.5,
    "shed": 3.8,
    "hut": 3.6,
    "roof": 4.2,
    "kiosk": 3.4,
    "house": 6.8,
    "residential": 8.2,
    "yes": 7.8,
}


def parse_height_m(raw) -> float | None:
    if raw is None or str(raw) in ("", "None", "nan"):
        return None
    s = str(raw).strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(m|meter|meters|ft|feet|')?$", s)
    if not m:
        m2 = re.search(r"(\d+(?:\.\d+)?)", s)
        if not m2:
            return None
        val = float(m2.group(1))
        return round(val, 2) if 2.0 <= val <= 90.0 else None
    val = float(m.group(1))
    unit = m.group(2) or "m"
    if unit in ("ft", "feet", "'"):
        val *= 0.3048
    return round(val, 2) if 2.0 <= val <= 90.0 else None


def parse_levels(raw) -> float | None:
    if raw is None or str(raw) in ("", "None", "nan"):
        return None
    m = re.search(r"(\d+(?:\.\d+)?)", str(raw))
    if not m:
        return None
    lv = float(m.group(1))
    return lv if 0.5 <= lv <= 25 else None


def classify_district(gx: float, gz: float, tags: dict) -> str:
    # Real compass relative to Charminar origin (0,0): -X=West (Laad Bazaar), -Z=North (Gulzar/Pathergatti), +Z=South (Mecca Masjid)
    nm = (str(tags.get("name") or "") + " " + str(tags.get("addr:street") or "")).lower()
    if "mecca" in nm or "makkah" in nm or (gx < -40 and gx > -220 and gz > 40 and gz < 260):
        return "mecca_masjid"
    if "laad" in nm or "choodi" in nm or (gx < -20 and abs(gz) < 95):
        return "laad_bazaar"
    if "pather" in nm or gz < -260:
        return "pathergatti"
    if "gulzar" in nm or (abs(gx) < 90 and gz < -90 and gz >= -260):
        return "gulzar_houz"
    if math.hypot(gx, gz) < 110:
        return "charminar_core"
    return "old_city_market"


def classify_architectural_preset(btype: str, district: str, area_m2: float, height_m: float, tags: dict) -> str:
    """Assigns one of the 5 neighborhood architectural presets for procedural Godot building generation."""
    amenity = _clean(tags.get("amenity")).lower()
    if btype in ("mosque", "temple", "church", "chapel") or amenity == "place_of_worship":
        return "religious"
    if district in ("laad_bazaar", "pathergatti", "gulzar_houz") and btype in ("yes", "retail", "commercial", "shop"):
        return "market_arcade"
    if height_m >= 12.5 and area_m2 >= 180 and btype in ("commercial", "office", "hotel", "hospital", "apartments"):
        return "modern_commercial"
    if btype in ("commercial", "retail", "shop", "warehouse") or district == "charminar_core":
        return "historic_commercial"
    return "traditional_residential"


def _clean(val) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    return "" if s.lower() in ("", "none", "nan", "null") else s


def should_skip_custom_landmark_footprint(name: str, tags: dict, gx: float, gz: float) -> str | None:
    """Identifies footprints that will be replaced by bespoke GLB models (never lost — metadata retained!)."""
    nm = name.lower()
    dist_origin = math.hypot(gx, gz)
    if dist_origin < 28 and ("charminar" in nm or _clean(tags.get("historic")) == "monument"):
        return "charminar"
    if ("mecca masjid" in nm or "makkah masjid" in nm) and _clean(tags.get("amenity")) == "place_of_worship":
        return "mecca_masjid"
    if "gulzar houz" in nm and _clean(tags.get("amenity")) == "fountain":
        return "gulzar_houz"
    return None


def main() -> None:
    ct = CoordinateTransform.load()
    bldg_path = PROC_DIR / "raw_buildings_utm44n.geojson"
    lm_path = PROC_DIR / "raw_landmarks_utm44n.geojson"
    pois_path = PROC_DIR / "raw_pois_utm44n.geojson"
    if not bldg_path.exists():
        raise FileNotFoundError(f"Missing {bldg_path}. Run project_coordinates.py first.")

    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    gdf = gpd.read_file(bldg_path)

    buildings_out = []
    chunks = defaultdict(list)
    height_sources = defaultdict(int)
    district_counts = defaultdict(int)
    repaired_count = 0
    skipped_degenerate = 0
    custom_landmark_ids = []

    for _, row in gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            skipped_degenerate += 1
            continue
        if not geom.is_valid:
            geom = make_valid(geom)
            repaired_count += 1
        polys = [geom] if geom.geom_type == "Polygon" else (list(geom.geoms) if geom.geom_type == "MultiPolygon" else [])
        if not polys:
            skipped_degenerate += 1
            continue

        btype = str(row.get("building") or "yes").lower()
        osm_id = str(row.get("osm_id") or "")
        name = _clean(row.get("name:en")) or _clean(row.get("name"))
        name_te = _clean(row.get("name:te"))
        name_ur = _clean(row.get("name:ur"))

        h_tag = parse_height_m(row.get("height"))
        lv_tag = parse_levels(row.get("building:levels"))
        if h_tag is not None:
            height_m = h_tag
            h_src = "osm_height"
        elif lv_tag is not None:
            height_m = round(lv_tag * LEVEL_HEIGHT_M + PLINTH_HEIGHT_M, 2)
            h_src = "osm_levels"
        else:
            height_m = BUILDING_HEIGHT_RULES.get(btype, 7.8)
            h_src = "estimated_rule"

        for poly in polys:
            if poly.area < 4.0:
                skipped_degenerate += 1
                continue
            coords_utm = list(poly.exterior.coords)[:-1]  # strip closing dup
            if len(coords_utm) < 3:
                continue

            # Simplify micro-collinear jitter slightly (0.15m tolerance preserves exact footprint shape!)
            simp = poly.simplify(0.15, preserve_topology=True)
            if simp.geom_type == "Polygon" and len(simp.exterior.coords) >= 4:
                coords_utm = list(simp.exterior.coords)[:-1]

            cx_u, cy_u = poly.centroid.x, poly.centroid.y
            cgx, _, cgz = ct.utm_to_game(cx_u, cy_u, 0.0)
            district = classify_district(cgx, cgz, row)
            # Nudge tiny historic bazaar shops slightly taller for authentic continuous market frontage if estimated
            eff_height = height_m
            if h_src == "estimated_rule" and district in ("laad_bazaar", "pathergatti", "charminar_core") and poly.area >= 30:
                eff_height = round(height_m + 1.4, 2)

            replaced_by = should_skip_custom_landmark_footprint(name, row, cgx, cgz)
            if replaced_by:
                custom_landmark_ids.append({"osm_id": osm_id, "name": name, "landmark": replaced_by, "area_m2": round(poly.area, 1)})

            ring_game = []
            for e, n in coords_utm:
                gx, _, gz = ct.utm_to_game(e, n, 0.0)
                ring_game.append([round(gx, 2), round(gz, 2)])

            arch_preset = classify_architectural_preset(btype, district, poly.area, eff_height, row)
            rec = {
                "osm_id": osm_id,
                "name": name,
                "name_te": name_te,
                "name_ur": name_ur,
                "building_type": btype,
                "district": district,
                "architectural_preset": arch_preset,
                "height_m": eff_height,
                "height_source": h_src,
                "levels": lv_tag,
                "area_m2": round(poly.area, 1),
                "replaced_by_glb": replaced_by,
                "cx": round(cgx, 2),
                "cz": round(cgz, 2),
                "footprint": ring_game,
            }
            buildings_out.append(rec)
            height_sources[h_src] += 1
            district_counts[district] += 1

            ck = f"{math.floor(cgx / CHUNK_SIZE)}_{math.floor(cgz / CHUNK_SIZE)}"
            chunks[ck].append(rec)

    for ck, recs in chunks.items():
        (CHUNK_DIR / f"buildings_{ck}.json").write_text(json.dumps({"chunk": ck, "size_m": CHUNK_SIZE, "buildings": recs}), encoding="utf-8")

    # Project Landmarks to game coords
    landmarks_out = []
    if lm_path.exists():
        lgdf = gpd.read_file(lm_path)
        for _, row in lgdf.iterrows():
            pt = row.geometry
            gx, _, gz = ct.utm_to_game(pt.x, pt.y, 0.0)
            lon, lat = ct.utm_to_wgs84(pt.x, pt.y)
            landmarks_out.append({
                "osm_id": _clean(row.get("osm_id")),
                "landmark_key": _clean(row.get("landmark_key")),
                "name": _clean(row.get("name:en")) or _clean(row.get("name")),
                "name_te": _clean(row.get("name:te")),
                "name_ur": _clean(row.get("name:ur")),
                "historic": _clean(row.get("historic")),
                "amenity": _clean(row.get("amenity")),
                "wgs84": {"lat": round(lat, 7), "lon": round(lon, 7)},
                "utm44n": {"easting": round(pt.x, 3), "northing": round(pt.y, 3)},
                "game": {"x": round(gx, 3), "y": 0.0, "z": round(gz, 3)},
            })

    # Project POIs (chai stalls, cafes, biryani restaurants, bakeries, crossings, signals, shops) to game coords
    pois_out = []
    if pois_path.exists():
        pgdf = gpd.read_file(pois_path)
        for _, row in pgdf.iterrows():
            pt = row.geometry
            gx, _, gz = ct.utm_to_game(pt.x, pt.y, 0.0)
            nm = _clean(row.get("name:en")) or _clean(row.get("name"))
            pois_out.append({
                "osm_id": _clean(row.get("osm_id")),
                "name": nm,
                "name_te": _clean(row.get("name:te")),
                "name_ur": _clean(row.get("name:ur")),
                "category": _clean(row.get("poi_category")),
                "cuisine": _clean(row.get("cuisine")),
                "x": round(gx, 2),
                "z": round(gz, 2),
            })

    # Write buildings master + landmarks + pois + spatial manifest
    (PROC_DIR / "buildings_game.json").write_text(json.dumps({
        "chunk_size_m": CHUNK_SIZE,
        "total_buildings": len(buildings_out),
        "repaired_invalid": repaired_count,
        "skipped_degenerate": skipped_degenerate,
        "height_sources": dict(height_sources),
        "district_counts": dict(district_counts),
        "custom_landmark_replacements": custom_landmark_ids,
        "chunks": sorted(chunks.keys()),
    }), encoding="utf-8")

    (PROC_DIR / "landmarks_game.json").write_text(json.dumps(landmarks_out, indent=2), encoding="utf-8")
    (PROC_DIR / "pois_game.json").write_text(json.dumps(pois_out), encoding="utf-8")

    # Build combined chunk manifest for WorldStreamer.js!
    road_meta = json.loads((PROC_DIR / "roads_game.json").read_text(encoding="utf-8"))
    all_chunk_keys = sorted(set(road_meta.get("chunks", [])) | set(chunks.keys()))
    manifest = {
        "chunk_size_m": CHUNK_SIZE,
        "chunk_keys": all_chunk_keys,
        "road_chunks": sorted(road_meta.get("chunks", [])),
        "building_chunks": sorted(chunks.keys()),
        "counts": {
            "roads": road_meta["total_segments"],
            "buildings": len(buildings_out),
            "landmarks": len(landmarks_out),
            "pois": len(pois_out),
        },
        "transform_file": "geographic/metadata/coordinate_transform.json",
        "source_metadata_file": "geographic/metadata/source_metadata.json",
        "landmarks_file": "geographic/processed/landmarks_game.json",
        "pois_file": "geographic/processed/pois_game.json",
        "nav_graph_file": "geographic/processed/road_nav_graph.json",
    }
    (PROC_DIR / "map_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"[OK] Processed {len(buildings_out)} buildings into {len(chunks)} chunks (repaired={repaired_count}, skipped={skipped_degenerate})")
    print(f"     Height sources: {dict(height_sources)}")
    print(f"     Districts: {dict(district_counts)}")
    print(f"     Landmarks: {len(landmarks_out)} | POIs: {len(pois_out)} | Manifest chunks: {len(all_chunk_keys)}")


if __name__ == "__main__":
    main()
