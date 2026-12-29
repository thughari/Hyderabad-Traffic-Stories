# Visual QA Report — Hyderabad Rush Hour: Chai Run (v2 Bright Morning Full Map & Vehicle Rebuild)

**Comparison Baseline:** User-supplied primitive prototype screenshot (`media_1798554202295_7d981415.jpg`) and previous dusk v1 map with overlapping ribbons, dark purple repeating facades, and boxy vehicles.

## 1. Full Rebuild (v2 — Old Map Scripts Deleted)
- **Trashed old procedural map scripts**: Deleted `RoadNetwork.gd`, `BuildingGenerator.gd`, `HyderabadMap.gd`, `WorldStreamer.gd`, and `LandmarkManager.gd`.
- **Exact Real-World Shapely Boolean-Unioned City (`tools/geography/build_city_v2.py`)**:
  - Built directly from cached real OpenStreetMap (`charminar_osm_raw.json`, ODbL 1.0) + Overture Maps (`overture_buildings_raw.geojson`, `2026-12-16.0`, ODbL 1.0) centered on Charminar (`way/238186115`, `17.3616023° N, 78.4746410° E`).
  - Exact `unary_union` / `buffer` / `difference` + `shapely.constrained_delaunay_triangles` triangulation exported to `assets/models/city_v2/`:
    - `roads_asphalt.glb` (seamless intersections, zero stepped curb overlaps, real Poly Haven `asphalt_02` top-down UVs)
    - `sidewalks_plaza.glb` (raised sidewalks + Charminar pedestrian promenade + Mecca Masjid apron + exact Gulzar Houz roundabout cutout)
    - `curbs_raised.glb`, `lane_markings.glb`
    - `buildings_v2.glb` (`1,875` real footprints in crisp `920 m × 920 m` core across **8 sun-baked pastel morning facade families**, concrete roofs, raised parapets, stair mumties, blue/black Sintex tanks, flat perpendicular wall normals, `create_trimesh_collision()`)
    - `trees_morning.glb` (`72` deep-olive neem/rain trees placed clear of roads & buildings)
- **Bright 8:30 AM Morning Lighting (`shaders/morning_sky.gdshader` + `scripts/Main.gd`)**:
  - Cerulean zenith → warm ivory horizon haze, analytical white morning cumulus clouds, warm morning sun (`34°` elevation, `4096` 4-split shadows, ACES Filmic, exposure `0.84`, SSAO `0.95`, subtle aerial haze).
- **4 Realistic Multi-Part Blender 5.3.1 Vehicles (`tools/blender/build_vehicles_v2_blender.py`)**:
  - **ALL 4 natively authored facing `+Z` forward in Godot** (zero `PI` rotation hacks!), with spinning wheel nodes:
    - `player_scooter.glb` (Honda Activa/Chetak style + helmeted rider with arms/legs + brass Irani chai samovar crate + chrome mirrors + `TS 09 CH 4201` plate)
    - `auto_rickshaw.glb` (Hyderabad Bajaj RE yellow-green CNG auto, curved black canvas canopy, wiper windshield, driver inside, mirrors, spare tire, `TS 09 UB 7842` plate)
    - `rtc_bus.glb` (TSRTC red-ivory-green express bus, split panoramic windshield, wipers, individual dark-tinted passenger windows, folding door, LED board, dual rear wheels, `TS 09 Z 1148` plate)
    - `maruti_car.glb` (silver compact hatchback sedan added to live traffic)

## 2. Verified 10-Angle Godot 4.8 Renders (`1280×720`, Vulkan 1.4 Forward+, GTX 1650)
- Zero script errors, zero console warnings, zero tangent warnings.
- `reports/qa_1_aerial_region.png` — Dense `1,875`-building morning Old City core around Charminar, Mecca Masjid, Gulzar Houz, Char Kaman.
- `reports/qa_3_charminar_ground.png` — Clean ivory Charminar against blue morning sky framing Char Kaman through its arch.
- `reports/qa_4_laad_bazaar.png` — Pastel Laad Bazaar facades with rolling shutters, cobblestones, stop beacon.
- `reports/qa_5_mecca_masjid.png` — Mecca Masjid morning shadows, granite masonry, ablution pool, twin minarets.
- `reports/qa_6_pathergatti.png` — Neem-lined Pathergatti avenue framing Char Kaman and historic colonnade.
- `reports/qa_8_scooter_gameplay.png` — Unobstructed chase cam down real Charminar road with brass chai samovar, seamless curbs, crisp cracked asphalt, and live heading-up minimap (`→ Laad Bazaar · 216 m`).
- `reports/qa_9_gulzar_houz.png` — Seamless circular Gulzar Houz roundabout with two yellow-green autos and neem trees.
- `reports/qa_10_vehicle_front_check.png` — Close-up lineup of TSRTC bus, compact car, delivery scooter, and auto-rickshaw — all natively facing `+Z` forward.

## 3. Honest Remaining Limitations
- The TSRTC bus LED route board (`"2Z CHARMINAR"`) compresses horizontally into bright amber bands from the front 3/4 angle due to cube-box UV scaling on its thin bezel; still needs a flat-quad front decal UV tweak if crisp readable text is desired close-up.
- Building footprints/roads are exact Overture/OSM geometry, while facade textures (`assets/textures/morning/`) are procedural 512 px morning PBR sets rather than street-view photography.
- Building heights remain estimated Old City `1–4` floor heuristics where source tags are missing; roads sit on a flat `y = 0` plane (Copernicus DEM notes ~`7–10 m` natural slope).
- Windows `.exe` / Android `.apk` export binaries still require Godot 4.8 Export Templates + Android SDK/NDK.
