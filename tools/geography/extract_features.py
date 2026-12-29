"""
extract_features.py
Extracts roads, buildings, historic landmarks (Charminar, Mecca Masjid, Gulzar Houz,
Laad Bazaar, Pathergatti, Char Kaman), shops/POIs, pedestrian crossings, and traffic signals
from the cached raw Overpass OSM JSON extract.

Refines the exploration boundary (~1.5 km) to follow connected streets covering all required
landmarks and writes WGS84 (EPSG:4326) GeoJSON files under assets/geographic/processed/.
"""
import json
import re
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, mapping
from shapely.ops import unary_union
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[2]
RAW_FILE = ROOT / "assets" / "geographic" / "raw" / "charminar_osm_raw.json"
OUT_DIR = ROOT / "assets" / "geographic" / "processed"
META_DIR = ROOT / "assets" / "geographic" / "metadata"

# Required landmark match rules (name patterns, never fabricated coordinates!)
LANDMARK_PATTERNS = [
    ("charminar", re.compile(r"\bchar\s*minar\b", re.I)),
    ("mecca_masjid", re.compile(r"\b(mecca|makkah)\s*masjid\b", re.I)),
    ("gulzar_houz", re.compile(r"\bgulzar\s*(houz|hauz|haus)\b", re.I)),
    ("laad_bazaar", re.compile(r"\b(laad|lad)\s*baza+r\b|choodi\s*baza+r", re.I)),
    ("pathergatti", re.compile(r"\bpather\s*gatti\b|\bpathar\s*gatti\b", re.I)),
    ("char_kaman", re.compile(r"\b(char|kali|machli|sher-e-batil|shere\s*batil)\s*kaman\b", re.I)),
    ("high_court", re.compile(r"\bhigh\s*court\b", re.I)),
    ("salar_jung", re.compile(r"\bsalar\s*jung\b", re.I)),
    ("chowmahalla", re.compile(r"\bchowmahalla\b", re.I)),
]


def _pick_tags(tags: dict) -> dict:
    keep = {}
    for k in (
        "name", "name:en", "name:te", "name:ur", "name:hi",
        "highway", "oneway", "width", "lanes", "surface", "maxspeed", "sidewalk", "junction", "bridge", "tunnel",
        "building", "height", "building:levels", "min_height", "roof:shape", "material",
        "historic", "heritage", "tourism", "amenity", "shop", "cuisine", "religion", "denomination",
        "addr:street", "addr:suburb", "crossing", "traffic_signals",
    ):
        if k in tags and tags[k] not in (None, ""):
            keep[k] = str(tags[k])
    return keep


def _ring_coords(nd_refs, nodes):
    coords = []
    for ref in nd_refs:
        if ref in nodes:
            lon, lat = nodes[ref]
            coords.append((lon, lat))
    return coords


def _assemble_multipolygon(rel, ways, nodes):
    outers = []
    for m in rel.get("members", []):
        if m.get("type") == "way" and m.get("role") in ("outer", ""):
            w = ways.get(m["ref"])
            if not w:
                continue
            coords = _ring_coords(w.get("nodes", []), nodes)
            if len(coords) >= 4:
                if coords[0] != coords[-1]:
                    coords.append(coords[0])
                try:
                    p = Polygon(coords)
                    if not p.is_valid:
                        p = make_valid(p)
                    if p.geom_type == "Polygon":
                        outers.append(p)
                    elif p.geom_type == "MultiPolygon":
                        outers.extend(list(p.geoms))
                except Exception:
                    pass
    if not outers:
        return None
    u = unary_union(outers)
    if u.geom_type in ("Polygon", "MultiPolygon"):
        return u
    return None


def main() -> None:
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Missing raw extract: {RAW_FILE}. Run download_osm.py first.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[LOAD] Reading {RAW_FILE} ...")
    data = json.loads(RAW_FILE.read_text(encoding="utf-8"))
    elements = data.get("elements", [])

    nodes = {}
    ways = {}
    relations = []
    node_elements = []

    for el in elements:
        t = el.get("type")
        if t == "node":
            nodes[el["id"]] = (el["lon"], el["lat"])
            if el.get("tags"):
                node_elements.append(el)
        elif t == "way":
            ways[el["id"]] = el
        elif t == "relation":
            relations.append(el)

    print(f"[PARSE] nodes={len(nodes)}, tagged_nodes={len(node_elements)}, ways={len(ways)}, relations={len(relations)}")

    # --- 1. Extract Road Centerlines ---
    roads = []
    for wid, w in ways.items():
        tags = w.get("tags", {})
        if "highway" not in tags:
            continue
        hw = tags["highway"]
        # Skip non-street indoor corridors / steps / proposals
        if hw in ("proposed", "construction", "abandoned", "razed", "elevator", "corridor"):
            continue
        coords = _ring_coords(w.get("nodes", []), nodes)
        if len(coords) < 2:
            continue
        geom = LineString(coords)
        if geom.length == 0:
            continue
        props = _pick_tags(tags)
        props["osm_id"] = f"way/{wid}"
        props["osm_type"] = "way"
        props["node_ids"] = json.dumps(w.get("nodes", []))
        roads.append({"geometry": geom, **props})

    # --- 2. Extract Building Footprints (Ways + Relations) ---
    buildings = []
    for wid, w in ways.items():
        tags = w.get("tags", {})
        if "building" not in tags:
            continue
        coords = _ring_coords(w.get("nodes", []), nodes)
        if len(coords) < 4:
            continue
        if coords[0] != coords[-1]:
            # Only close if endpoints are close enough (some unclosed OSM ways are walls/lines)
            if abs(coords[0][0] - coords[-1][0]) < 0.0005 and abs(coords[0][1] - coords[-1][1]) < 0.0005:
                coords.append(coords[0])
            else:
                continue
        geom = Polygon(coords)
        is_valid_orig = geom.is_valid
        props = _pick_tags(tags)
        props["osm_id"] = f"way/{wid}"
        props["osm_type"] = "way"
        props["orig_valid"] = bool(is_valid_orig)
        buildings.append({"geometry": geom, **props})

    for rel in relations:
        tags = rel.get("tags", {})
        if "building" not in tags:
            continue
        geom = _assemble_multipolygon(rel, ways, nodes)
        if geom is None or geom.is_empty:
            continue
        # Flatten multipolygon into separate clean parts while keeping osm_id
        parts = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
        for pi, part in enumerate(parts):
            props = _pick_tags(tags)
            props["osm_id"] = f"relation/{rel['id']}"
            props["osm_type"] = "relation"
            props["part_index"] = pi
            props["orig_valid"] = bool(part.is_valid)
            buildings.append({"geometry": part, **props})

    # --- 3. Extract Landmarks & Named Heritage Features ---
    landmark_candidates = []

    def consider_landmark(osm_id, geom, tags):
        name = tags.get("name:en") or tags.get("name") or ""
        alt = " ".join(str(tags.get(k, "")) for k in ("name", "name:en", "alt_name", "official_name"))
        is_hist = "historic" in tags or "heritage" in tags or tags.get("tourism") in ("attraction", "monument")
        matched_key = None
        for key, pat in LANDMARK_PATTERNS:
            if pat.search(alt):
                matched_key = key
                break
        if matched_key or (is_hist and name):
            pt = geom.centroid if geom.geom_type != "Point" else geom
            props = _pick_tags(tags)
            props["osm_id"] = osm_id
            props["landmark_key"] = matched_key or ""
            props["source_geom_type"] = geom.geom_type
            props["geom_area_m2_approx"] = 0.0
            landmark_candidates.append({"geometry": pt, **props})

    for el in node_elements:
        consider_landmark(f"node/{el['id']}", Point(el["lon"], el["lat"]), el.get("tags", {}))

    for wid, w in ways.items():
        tags = w.get("tags", {})
        if not tags:
            continue
        coords = _ring_coords(w.get("nodes", []), nodes)
        if len(coords) >= 4 and coords[0] == coords[-1]:
            g = Polygon(coords)
        elif len(coords) >= 2:
            g = LineString(coords)
        else:
            continue
        consider_landmark(f"way/{wid}", g, tags)

    for rel in relations:
        tags = rel.get("tags", {})
        if not tags:
            continue
        g = _assemble_multipolygon(rel, ways, nodes)
        if g is not None:
            consider_landmark(f"relation/{rel['id']}", g, tags)

    # Deduplicate primary landmarks (prefer building/polygon/historic match over random bus stop or ATM with "Charminar" in name!)
    def landmark_score(row):
        score = 0
        if row.get("historic"):
            score += 50
        if row.get("building"):
            score += 35
        if row.get("amenity") in ("place_of_worship", "fountain"):
            score += 40
        if row.get("tourism") in ("attraction", "monument"):
            score += 30
        if row.get("source_geom_type") in ("Polygon", "MultiPolygon"):
            score += 25
        # Penalize commercial shops, banks, hospitals, bus stops named after landmark
        if row.get("shop") or row.get("amenity") in ("bank", "pharmacy", "cafe", "restaurant", "bus_stop", "fast_food"):
            score -= 40
        if row.get("highway"):
            score -= 45
        nm = (row.get("name:en") or row.get("name") or "").lower()
        key = row.get("landmark_key", "")
        if key == "charminar" and nm.strip() in ("charminar", "char minar"):
            score += 40
        if key == "mecca_masjid" and ("mecca masjid" in nm or "makkah masjid" in nm):
            score += 40
        if key == "gulzar_houz" and ("gulzar" in nm):
            score += 30
        if key == "laad_bazaar" and ("laad" in nm or "lad" in nm or "choodi" in nm):
            score += 25
        if key == "pathergatti" and ("pather" in nm or "pathar" in nm):
            score += 25
        # Bonus if very close to known OSM Charminar vicinity for Charminar itself
        if key == "charminar":
            d = abs(row["geometry"].y - 17.36156) + abs(row["geometry"].x - 78.47466)
            if d < 0.0005:
                score += 40
        if key == "mecca_masjid":
            d = abs(row["geometry"].y - 17.36047) + abs(row["geometry"].x - 78.47358)
            if d < 0.0012:
                score += 30
        return score

    by_key = {}
    extra_landmarks = []
    for cand in landmark_candidates:
        key = cand["landmark_key"]
        cand["_score"] = landmark_score(cand)
        if key in ("charminar", "mecca_masjid", "gulzar_houz", "laad_bazaar", "pathergatti", "chowmahalla"):
            prev = by_key.get(key)
            if prev is None or cand["_score"] > prev["_score"]:
                by_key[key] = cand
        else:
            if cand["_score"] >= 20 or key == "char_kaman":
                extra_landmarks.append(cand)

    final_landmarks = list(by_key.values()) + extra_landmarks
    for lm in final_landmarks:
        lm.pop("_score", None)

    # Check if Gulzar Houz node exists in OSM directly; if matched road/place, report clearly
    print("[LANDMARKS] Matched primary landmarks:")
    for key in ("charminar", "mecca_masjid", "gulzar_houz", "laad_bazaar", "pathergatti"):
        lm = by_key.get(key)
        if lm:
            p = lm["geometry"]
            print(f"   - {key:14s}: {lm.get('name:en') or lm.get('name')} ({lm['osm_id']}) @ ({p.y:.6f} N, {p.x:.6f} E)")
        else:
            print(f"   - {key:14s}: NOT MATCHED directly by name pattern")

    # --- 4. Extract POIs (Shops, Chai/Cafe, Biryani/Restaurants, Bakeries, Crossings, Signals) ---
    pois = []
    for el in node_elements:
        tags = el.get("tags", {})
        hw = tags.get("highway")
        am = tags.get("amenity")
        sh = tags.get("shop")
        if hw in ("crossing", "traffic_signals", "bus_stop") or am in (
            "cafe", "restaurant", "fast_food", "fountain", "marketplace", "place_of_worship", "bakery"
        ) or sh:
            pt = Point(el["lon"], el["lat"])
            props = _pick_tags(tags)
            props["osm_id"] = f"node/{el['id']}"
            props["poi_category"] = (
                hw if hw in ("crossing", "traffic_signals", "bus_stop")
                else am if am
                else f"shop:{sh}"
            )
            pois.append({"geometry": pt, **props})

    # --- 5. Refine extraction boundary around connected Old City street network (~750m playable core inside 1.5km extract!) ---
    # Compute refined polygon: bounding hull of roads within 760m of Charminar OR containing every required landmark + buffer
    gdf_roads = gpd.GeoDataFrame(roads, crs="EPSG:4326")
    gdf_buildings = gpd.GeoDataFrame(buildings, crs="EPSG:4326")
    gdf_landmarks = gpd.GeoDataFrame(final_landmarks, crs="EPSG:4326")
    gdf_pois = gpd.GeoDataFrame(pois, crs="EPSG:4326")

    # Project temporarily to UTM44N to construct accurate metric boundary
    roads_utm = gdf_roads.to_crs("EPSG:32644")
    lm_utm = gdf_landmarks.to_crs("EPSG:32644")
    ch_pt = lm_utm[lm_utm["landmark_key"] == "charminar"].geometry.iloc[0]

    # Select core Old City neighborhood covering Charminar, Laad Bazaar, Mecca Masjid, Pathergatti, Gulzar Houz + ~550-700m surrounding streets
    # (Rich real street network & thousands of real building footprints, fast and smooth in Three.js!)
    req_pts = lm_utm[lm_utm["landmark_key"].isin(["charminar", "mecca_masjid", "gulzar_houz", "laad_bazaar", "pathergatti"])]
    min_r = 560.0
    if not req_pts.empty:
        max_lm_dist = max(ch_pt.distance(g) for g in req_pts.geometry)
        min_r = max(min_r, max_lm_dist + 220.0)
    # Clamp nicely within our 1.5km exploration extract (keep up to 800m radius = 1.6km × 1.6km real Old City!)
    core_radius = min(min_r, 780.0)

    # Refined boundary follows outer envelope of connected road segments intersecting the core radius circle
    core_circle = ch_pt.buffer(core_radius)
    core_roads = roads_utm[roads_utm.intersects(core_circle)]
    boundary_utm = unary_union([g.buffer(32) for g in core_roads.geometry]).convex_hull.intersection(ch_pt.buffer(core_radius + 45))
    boundary_gdf_utm = gpd.GeoDataFrame(
        [{"name": "Hyderabad Old City Refined Extraction Boundary", "core_radius_m": round(core_radius, 1)}],
        geometry=[boundary_utm],
        crs="EPSG:32644",
    )
    boundary_wgs84 = boundary_gdf_utm.to_crs("EPSG:4326")

    # Filter features to refined boundary (keep full primary landmarks regardless)
    bpoly = boundary_wgs84.geometry.iloc[0]
    gdf_roads_clip = gdf_roads[gdf_roads.intersects(bpoly)].copy()
    gdf_buildings_clip = gdf_buildings[gdf_buildings.intersects(bpoly)].copy()
    gdf_pois_clip = gdf_pois[gdf_pois.intersects(bpoly)].copy()
    gdf_landmarks_clip = gdf_landmarks[
        gdf_landmarks.intersects(bpoly) | gdf_landmarks["landmark_key"].isin(["charminar", "mecca_masjid", "gulzar_houz", "laad_bazaar", "pathergatti"])
    ].copy()

    # Save GeoJSONs (WGS84 EPSG:4326)
    gdf_roads_clip.to_file(OUT_DIR / "raw_roads_wgs84.geojson", driver="GeoJSON")
    gdf_buildings_clip.to_file(OUT_DIR / "raw_buildings_wgs84.geojson", driver="GeoJSON")
    gdf_landmarks_clip.to_file(OUT_DIR / "raw_landmarks_wgs84.geojson", driver="GeoJSON")
    gdf_pois_clip.to_file(OUT_DIR / "raw_pois_wgs84.geojson", driver="GeoJSON")
    boundary_wgs84.to_file(OUT_DIR / "boundary_wgs84.geojson", driver="GeoJSON")

    # Save full unclipped counts too for metadata/QA report
    summary = {
        "exploration_extract_counts": {
            "roads": len(gdf_roads),
            "buildings": len(gdf_buildings),
            "landmarks": len(gdf_landmarks),
            "pois": len(gdf_pois),
        },
        "refined_boundary_counts": {
            "core_radius_m": round(core_radius, 1),
            "roads": len(gdf_roads_clip),
            "buildings": len(gdf_buildings_clip),
            "landmarks": len(gdf_landmarks_clip),
            "pois": len(gdf_pois_clip),
        },
    }
    (META_DIR / "extraction_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[OK] Refined boundary radius = {core_radius:.1f} m around Charminar")
    print(f"[OK] Saved: roads={len(gdf_roads_clip)}, buildings={len(gdf_buildings_clip)}, landmarks={len(gdf_landmarks_clip)}, pois={len(gdf_pois_clip)}")


if __name__ == "__main__":
    main()
