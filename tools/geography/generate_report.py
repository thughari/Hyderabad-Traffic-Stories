"""
generate_report.py
Generates reports/geographic-validation.md from the processed metadata and validation JSON.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
META_DIR = ROOT / "assets" / "geographic" / "metadata"
PROC_DIR = ROOT / "assets" / "geographic" / "processed"
REPORTS_DIR = ROOT / "reports"


def main() -> None:
    meta = json.loads((META_DIR / "source_metadata.json").read_text(encoding="utf-8"))
    ct = json.loads((META_DIR / "coordinate_transform.json").read_text(encoding="utf-8"))
    ext = json.loads((META_DIR / "extraction_summary.json").read_text(encoding="utf-8"))
    bldgs = json.loads((PROC_DIR / "buildings_game.json").read_text(encoding="utf-8"))
    roads = json.loads((PROC_DIR / "roads_game.json").read_text(encoding="utf-8"))
    landmarks = json.loads((PROC_DIR / "landmarks_game.json").read_text(encoding="utf-8"))
    val = json.loads((REPORTS_DIR / "geographic-validation.json").read_text(encoding="utf-8"))

    t = val["tests"]
    md = [
        "# Geographic Validation Report — Hyderabad Old City Reconstruction",
        "",
        f"**Overall Status:** {'PASS' if val['overall_pass'] else 'ATTENTION REQUIRED'}",
        "",
        "## 1. Source Data & Attribution",
        "",
        f"- **Source:** {meta['source_name']}",
        f"- **Endpoint:** `{meta['source_url']}`",
        f"- **OSM Data Timestamp:** `{meta.get('osm_timestamp')}`",
        f"- **Extraction Date (UTC):** `{meta['extraction_date_utc']}`",
        f"- **Exploration Radius:** ~{meta['exploration_radius_m']} m around Charminar",
        f"- **Refined Playable Core Radius:** {ext['refined_boundary_counts']['core_radius_m']} m",
        f"- **License:** {meta['license']}",
        f"- **Attribution:** {meta['attribution']}",
        f"- **Raw Extract:** `assets/geographic/raw/charminar_osm_raw.json` ({meta['file_size_bytes'] / (1024*1024):.2f} MB)",
        "",
        "## 2. Coordinate Reference Systems & Local Origin",
        "",
        f"- **Geographic Source CRS:** `{ct['source_crs']}` (WGS84)",
        f"- **Metric Processing CRS:** `{ct['metric_crs']}` (UTM Zone 44N)",
        f"- **Local Origin:** {ct['origin_name']} (`{ct['origin_osm_id']}`)",
        f"- **Origin WGS84:** `{ct['origin_wgs84']['lat']:.7f}° N, {ct['origin_wgs84']['lon']:.7f}° E`",
        f"- **Origin UTM 44N:** `{ct['origin_utm44n']['easting']:.3f} E, {ct['origin_utm44n']['northing']:.3f} N`",
        "- **Game Axes (Three.js Y-up):** `+X = East`, `+Y = Up`, `+Z = South` (`-Z = North`)",
        f"- **Round-trip Reversibility Max Error:** `{t['9_coordinate_roundtrip_reversibility']['max_error_m']:.8f} m` (tolerance `0.01 m`)",
        "",
        "## 3. Feature Counts",
        "",
        "| Layer | Exploration Extract | Refined Boundary (Game) |",
        "| --- | ---: | ---: |",
        f"| Roads (centerline segments) | {ext['exploration_extract_counts']['roads']} | {ext['refined_boundary_counts']['roads']} |",
        f"| Buildings (polygons) | {ext['exploration_extract_counts']['buildings']} | {bldgs['total_buildings']} |",
        f"| Landmarks (named heritage) | {ext['exploration_extract_counts']['landmarks']} | {len(landmarks)} |",
        f"| POIs (shops/chai/biryani/crossings/signals) | {ext['exploration_extract_counts']['pois']} | {ext['refined_boundary_counts']['pois']} |",
        f"| Spatial Chunks (250 m × 250 m) | — | {len(bldgs['chunks'])} building / {len(roads['chunks'])} road |",
        "",
        "## 4. Attribute Coverage & Estimations",
        "",
        "### Road Widths",
        f"- Explicit OSM `width` tag: **{roads['width_sources'].get('osm_tag', 0)}** ({t['7_road_widths_tracked']['explicit_osm_pct']}%)",
        f"- Estimated from `lanes`: **{roads['width_sources'].get('estimated_from_lanes', 0)}**",
        f"- Estimated from `highway` class: **{roads['width_sources'].get('estimated_from_class', 0)}**",
        f"- One-way / roundabout directed segments: **{roads['oneway_segments']}**",
        "",
        "### Building Heights",
        f"- Explicit OSM `height` tag: **{bldgs['height_sources'].get('osm_height', 0)}**",
        f"- Derived from `building:levels` (`levels × 3.4 m + 0.6 m`): **{bldgs['height_sources'].get('osm_levels', 0)}**",
        f"- Estimated by documented building-type/district rule: **{bldgs['height_sources'].get('estimated_rule', 0)}**",
        "",
        "### District Classification",
    ]
    for dname, cnt in sorted(bldgs["district_counts"].items()):
        md.append(f"- `{dname}`: {cnt} buildings")

    md.extend([
        "",
        "## 5. Automated QA Test Results",
        "",
        "| # | Check | Status | Details |",
        "| --- | --- | :---: | --- |",
        f"| 1 | Required landmarks exist | {'PASS' if t['1_required_landmarks_exist']['pass'] else 'FAIL'} | Found: {', '.join(t['1_required_landmarks_exist']['found'])} (missing: {t['1_required_landmarks_exist']['missing'] or 'none'}) |",
        f"| 2 | Landmarks inside boundary | {'PASS' if t['2_landmarks_inside_boundary']['pass'] else 'FAIL'} | Outside: {t['2_landmarks_inside_boundary']['outside'] or 'none'} |",
        f"| 3 | Road graph connectivity | {'PASS' if t['3_road_graph_connectivity']['pass'] else 'FAIL'} | Largest component: {t['3_road_graph_connectivity']['largest_component_ratio']*100:.1f}% ({t['3_road_graph_connectivity']['component_count']} components) |",
        f"| 4 | Building polygon validity | {'PASS' if t['4_building_polygon_validity']['pass'] else 'FAIL'} | Source invalid: {t['4_building_polygon_validity']['source_invalid_count']}, repaired: {t['4_building_polygon_validity']['repaired_in_pipeline']}, degenerate skipped: {t['4_building_polygon_validity']['skipped_degenerate']} |",
        f"| 5 | Building footprint overlaps | {'PASS' if t['5_building_overlaps']['pass'] else 'FAIL'} | Pairs > 5 m²: {t['5_building_overlaps']['meaningful_overlap_pairs_gt_5m2']} |",
        f"| 6 | Road geometry gaps | {'PASS' if t['6_road_geometry_gaps']['pass'] else 'FAIL'} | Dead-end/boundary endpoints: {t['6_road_geometry_gaps']['dead_end_or_boundary_endpoints']} / {t['6_road_geometry_gaps']['unique_endpoints']} |",
        f"| 7 | Road widths tracked | {'PASS' if t['7_road_widths_tracked']['pass'] else 'FAIL'} | Explicit OSM: {t['7_road_widths_tracked']['explicit_osm_pct']}% |",
        f"| 8 | Landmark relative positions | {'PASS' if t['8_landmark_relative_positions']['pass'] else 'FAIL'} | Bearings verified relative to Charminar |",
        f"| 9 | Coordinate reversibility | {'PASS' if t['9_coordinate_roundtrip_reversibility']['pass'] else 'FAIL'} | Max err: {t['9_coordinate_roundtrip_reversibility']['max_error_m']:.6f} m |",
        f"| 10 | Game vs source alignment | {'PASS' if t['10_game_alignment_with_source']['pass'] else 'FAIL'} | Max landmark diff: {t['10_game_alignment_with_source']['max_landmark_alignment_err_m']:.6f} m |",
        "",
        "## 6. Landmark Relative Position Table (Origin = Charminar)",
        "",
        "| Landmark | Distance (m) | Bearing (°) | Game (X, Z) m | Expected | Check |",
        "| --- | ---: | ---: | --- | --- | :---: |",
    ])
    for k, chk in t["8_landmark_relative_positions"]["checks"].items():
        if "distance_m" in chk:
            md.append(f"| `{k}` | {chk['distance_m']} | {chk['bearing_from_north_deg']} | ({chk['offset_game_xz_m'][0]}, {chk['offset_game_xz_m'][1]}) | {chk['expected']} | {'PASS' if chk['pass'] else 'FAIL'} |")
        else:
            md.append(f"| `{k}` | — | — | — | — | FAIL ({chk.get('reason')}) |")

    md.extend([
        "",
        "## 7. QGIS Comparison Export",
        "",
        "Load the following GeoJSON files in QGIS (`assets/geographic/processed/qgis_comparison/`) to compare source OSM vs reconstructed game geometry directly:",
        "- `roads_utm44n.geojson` & `reconstructed_roads_wgs84.geojson`",
        "- `buildings_utm44n.geojson` & `reconstructed_buildings_wgs84.geojson`",
        "- `landmarks_utm44n.geojson`",
        "- `boundary_utm44n.geojson`",
        "",
        "## 8. Limitations & Manual Reconstruction Notes",
        "",
        "- Many Old City OSM buildings lack explicit `height` or `building:levels` tags; documented neighborhood/type estimates are applied and tagged with `height_source: \"estimated_rule\"`.",
        "- Narrow lanes inside Laad Bazaar and Pathergatti frequently omit `width` tags; fallback widths are flagged with `width_source: \"estimated_from_class\"`.",
        "- Bespoke procedural GLB models (`charminar.glb`, `mecca_masjid.glb`, `gulzar_houz.glb`, `pathergatti_arcade.glb`, `kaman_arch.glb`) are anchored at their real extracted OSM coordinates using publicly documented architectural dimensions (e.g., Charminar ~20 m square base, ~56 m height; Mecca Masjid ~67 × 54 m hall, ~23 m height). Fine sculptural carvings, calligraphy plaques, and storefront photography would require licensed field reference surveys.",
        "- Decorative props (bangle stalls, chai benches, string lights, roadside vendors) are placed along sidewalks/plazas without altering road geometry or landmark coordinates.",
    ])

    out_md = REPORTS_DIR / "geographic-validation.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[OK] Saved markdown report to {out_md}")


if __name__ == "__main__":
    main()
