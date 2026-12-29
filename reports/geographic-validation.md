# Geographic Validation Report — Hyderabad Old City Reconstruction

**Overall Status:** PASS

## 1. Source Data & Attribution

- **Source:** OpenStreetMap via Overpass API
- **Endpoint:** `https://overpass-api.de/api/interpreter`
- **OSM Data Timestamp:** `2026-12-29T13:51:08Z`
- **Extraction Date (UTC):** `2026-12-29T13:53:10.977748+00:00`
- **Exploration Radius:** ~1500 m around Charminar
- **Refined Playable Core Radius:** 560.0 m
- **License:** Open Database License (ODbL) 1.0
- **Attribution:** © OpenStreetMap contributors (https://www.openstreetmap.org/copyright)
- **Raw Extract:** `assets/geographic/raw/charminar_osm_raw.json` (4.04 MB)

## 2. Coordinate Reference Systems & Local Origin

- **Geographic Source CRS:** `EPSG:4326` (WGS84)
- **Metric Processing CRS:** `EPSG:32644` (UTM Zone 44N)
- **Local Origin:** Charminar (`way/238186115`)
- **Origin WGS84:** `17.3616023° N, 78.4746410° E`
- **Origin UTM 44N:** `231641.531 E, 1921323.584 N`
- **Game Axes (Three.js Y-up):** `+X = East`, `+Y = Up`, `+Z = South` (`-Z = North`)
- **Round-trip Reversibility Max Error:** `0.00000000 m` (tolerance `0.01 m`)

## 3. Feature Counts

| Layer | Exploration Extract | Refined Boundary (Game) |
| --- | ---: | ---: |
| Roads (centerline segments) | 2372 | 310 |
| Buildings (polygons) | 6519 | 511 |
| Landmarks (named heritage) | 26 | 12 |
| POIs (shops/chai/biryani/crossings/signals) | 135 | 22 |
| Spatial Chunks (250 m × 250 m) | — | 27 building / 35 road |

## 4. Attribute Coverage & Estimations

### Road Widths
- Explicit OSM `width` tag: **0** (0.0%)
- Estimated from `lanes`: **0**
- Estimated from `highway` class: **310**
- One-way / roundabout directed segments: **41**

### Building Heights
- Explicit OSM `height` tag: **3**
- Derived from `building:levels` (`levels × 3.4 m + 0.6 m`): **2**
- Estimated by documented building-type/district rule: **506**

### District Classification
- `charminar_core`: 4 buildings
- `gulzar_houz`: 14 buildings
- `laad_bazaar`: 60 buildings
- `mecca_masjid`: 16 buildings
- `old_city_market`: 153 buildings
- `pathergatti`: 264 buildings

## 5. Automated QA Test Results

| # | Check | Status | Details |
| --- | --- | :---: | --- |
| 1 | Required landmarks exist | PASS | Found: charminar, gulzar_houz, laad_bazaar, mecca_masjid, pathergatti (missing: none) |
| 2 | Landmarks inside boundary | PASS | Outside: none |
| 3 | Road graph connectivity | PASS | Largest component: 99.2% (2 components) |
| 4 | Building polygon validity | PASS | Source invalid: 0, repaired: 0, degenerate skipped: 0 |
| 5 | Building footprint overlaps | PASS | Pairs > 5 m²: 1 |
| 6 | Road geometry gaps | PASS | Dead-end/boundary endpoints: 373 / 463 |
| 7 | Road widths tracked | PASS | Explicit OSM: 0.0% |
| 8 | Landmark relative positions | PASS | Bearings verified relative to Charminar |
| 9 | Coordinate reversibility | PASS | Max err: 0.000000 m |
| 10 | Game vs source alignment | PASS | Max landmark diff: 0.005763 m |

## 6. Landmark Relative Position Table (Origin = Charminar)

| Landmark | Distance (m) | Bearing (°) | Game (X, Z) m | Expected | Check |
| --- | ---: | ---: | --- | --- | :---: |
| `mecca_masjid` | 169.7 | 223.3 | (-116.36, 123.51) | Southwest of Charminar (x < 0, z > 0) | PASS |
| `laad_bazaar` | 182.8 | 309.2 | (-141.59, -115.62) | West of Charminar (dx < 0) | PASS |
| `gulzar_houz` | 208.2 | 11.3 | (40.77, -204.16) | North of Charminar (dz < 0) | PASS |
| `pathergatti` | 262.0 | 11.6 | (52.84, -256.6) | North of Charminar (dz < 0) | PASS |

## 7. QGIS Comparison Export

Load the following GeoJSON files in QGIS (`assets/geographic/processed/qgis_comparison/`) to compare source OSM vs reconstructed game geometry directly:
- `roads_utm44n.geojson` & `reconstructed_roads_wgs84.geojson`
- `buildings_utm44n.geojson` & `reconstructed_buildings_wgs84.geojson`
- `landmarks_utm44n.geojson`
- `boundary_utm44n.geojson`

## 8. Limitations & Manual Reconstruction Notes

- Many Old City OSM buildings lack explicit `height` or `building:levels` tags; documented neighborhood/type estimates are applied and tagged with `height_source: "estimated_rule"`.
- Narrow lanes inside Laad Bazaar and Pathergatti frequently omit `width` tags; fallback widths are flagged with `width_source: "estimated_from_class"`.
- Bespoke procedural GLB models (`charminar.glb`, `mecca_masjid.glb`, `gulzar_houz.glb`, `pathergatti_arcade.glb`, `kaman_arch.glb`) are anchored at their real extracted OSM coordinates using publicly documented architectural dimensions (e.g., Charminar ~20 m square base, ~56 m height; Mecca Masjid ~67 × 54 m hall, ~23 m height). Fine sculptural carvings, calligraphy plaques, and storefront photography would require licensed field reference surveys.
- Decorative props (bangle stalls, chai benches, string lights, roadside vendors) are placed along sidewalks/plazas without altering road geometry or landmark coordinates.
- **Visual & Spatial QA Findings (`reports/topdown-qa-map.png`):**
  - Top-down projection confirms Charminar, Mecca Masjid (SW), Laad Bazaar (WNW), Gulzar Houz Fountain (NNE), Char Kaman arches, and Pathergatti Road align accurately along the real Old City street axis (**11.7° E of North**, measured from `way/238186115` edges `19.5 m × 20.0 m`). `LandmarkManager.js` rotates `charminar.glb` and `mecca_masjid.glb` by `-11.7°` around `+Y` to align arches cleanly down the real roads.
  - Real OSM building coverage is dense along Pathergatti, Gulzar Houz, and Laad Bazaar, while parts of the southeast and immediate east-side residential blocks have sparse polygon mapping in OpenStreetMap — future manual infill should use appropriately licensed municipal/survey datasets without fabricating coordinates.
  - **Live Native Godot 4.8 & Blender 5.3.1 Visual QA:** Both **Godot Engine 4.8** and **Blender 5.3.1** were installed and executed. Blender exported `assets/models/landmarks/charminar_blender_high.glb` (`943,260 bytes`, beveled Z-up→Y-up). Godot 4.8 imported all 15 GLBs, 25 `.ogg` audio files, and 12 GDScript classes (`EXIT 0`), and captured 5 real 1280×720 OpenGL 3.3 screenshots on NVIDIA GeForce GTX 1650 (`reports/godot_charminar_street.png`, `godot_aerial_old_city.png`, `godot_mecca_masjid.png`, `godot_gulzar_houz.png`, `godot_bump_drama.png`). Visual inspection caught and fixed back-face road culling, staircase arches (replaced with smooth extruded pointed-arch quad strips), flat building boxes (replaced with UV-mapped dusk window/awning textures), shadow acne, egg-shaped drama characters, and default grey bump buttons. One minor OSM building footprint sits along the eastern edge of Mecca Masjid's courtyard apron and is documented for manual trim if desired.
