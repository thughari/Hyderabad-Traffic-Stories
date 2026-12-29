# Hyderabad Rush Hour: Chai Run (Native Godot 4.x)

A standalone **native 3D desktop + mobile game** built on **Godot 4.x (GDScript)**, **Blender (`bpy`)**, **real OpenStreetMap geographic data** (`OSMnx`, `GeoPandas`, `Shapely`, `PyProj`), **GLB/glTF interchange**, and **recorded offline `.ogg` dialogue & SFX audio**.

> **Architecture Migration Note**: This repository has been migrated from the earlier browser-only Three.js prototype to a single shared **Godot 4.x** project (`project.godot`) targeting **Windows 10/11**, **Android**, **Linux**, **macOS**, and **iOS** (later export target).

---

## Quick Setup & Running

Godot 4.8 and Blender 5.3.1 are installed and verified on this machine. To reproduce on another Windows machine:

```powershell
winget install --id GodotEngine.GodotEngine --exact
winget install --id BlenderFoundation.Blender --exact
```

Then:
1. Open **Godot 4.x** → **Import** → select **`D:\Hyderabad Traffic Stories\project.godot`**.
2. Wait briefly for Godot to import `.glb` models and `.ogg` audio files automatically.
3. Press **F5** (Play) to launch **Hyderabad Rush Hour: Chai Run**!

*(Export presets for Windows Desktop, Android, Linux, and macOS are preconfigured in `export_presets.cfg`. Install Godot's Export Templates in **Editor → Manage Export Templates** before exporting.)*

---

## Controls

| Action | Desktop | Mobile / Touch |
| --- | --- | --- |
| Accelerate / Brake & Reverse | `W` / `S` or `↑` / `↓` | Right-side `▲` / `▼` |
| Steer Left / Right | `A` / `D` or `←` / `→` | Left-side `◀` / `▶` |
| Polite Honk | `Space` | Center `HONK` |
| Minor-Bump Choices | `1` / `2` / `3` | Tap choice button |
| Toggle Aerial Overview Camera | `C` | Top `Cam (C)` button |
| Mute Recorded Voices & SFX | `M` | Top `Audio (M)` button |
| Pause / Restart | `P` / `Esc` / `R` | Top `Pause` button |

---

## Real-World Hyderabad Old City Reconstruction

- **Geographic Source:** OpenStreetMap via Overpass API (`assets/geographic/raw/charminar_osm_raw.json`, **4.04 MB**, `38,021` nodes, `8,937` ways, `11` relations, **ODbL 1.0**).
- **CRS & Origin:** `EPSG:4326` (WGS84) → `EPSG:32644` (UTM Zone 44N) → local Godot origin at real OSM **Charminar** (`way/238186115`, `17.3616023° N, 78.4746410° E`).
- **Architectural Presets** assigned to every extruded building polygon: `historic_commercial`, `traditional_residential`, `modern_commercial`, `religious`, `market_arcade`.
- **10/10 Geographic Validation Checks Passed** — see [geographic-validation.md](reports/geographic-validation.md), [topdown-qa-map.png](reports/topdown-qa-map.png), and QGIS comparison exports in `assets/geographic/processed/qgis_comparison/`.

---

## Asset Pipeline Commands

```bash
# Re-run GIS pipeline (uses cached raw OSM extract by default)
python tools/geography/extract_features.py
python tools/geography/project_coordinates.py
python tools/geography/process_roads.py
python tools/geography/process_buildings.py
python tools/geography/validate_geometry.py
python tools/geography/generate_report.py

# Rebuild exact Shapely boolean-unioned v2 Old City GLBs + morning PBR textures
python tools/materials/generate_morning_textures.py
python tools/geography/build_city_v2.py

# Rebuild all 4 realistic Blender 5.3.1 vehicles (+Z forward natively in Godot!)
blender --background --python tools/blender/build_vehicles_v2_blender.py

# Regenerate hero landmarks (Charminar, Mecca Masjid, Bhagyalaxmi Shrine)
blender --background --python tools/blender/build_hero_assets_blender.py

# Regenerate expressive Hyderabadi meme-style .ogg voice dialogue via edge-tts + ffmpeg
python tools/audio/generate_meme_voices.py

# Regenerate offline .ogg SFX & ambience
python tools/audio/generate_audio_assets.py
```

---

## Project Structure

```text
project.godot                 # Godot 4.x project config, input map, autoloads
export_presets.cfg            # Windows / Android / Linux / macOS presets
scenes/Main.tscn              # Entry 3D scene
scripts/                      # GDScript codebase
  CoordinateTransform.gd      # WGS84 <-> UTM 44N <-> Godot XYZ
  HyderabadMap.gd             # Master map & street props orchestrator
  RoadNetwork.gd              # OSM road ribbons, sidewalks, nav graph
  BuildingGenerator.gd        # 5-preset polygon extrusion & collision
  LandmarkManager.gd          # Real-coord GLB landmarks (-11.7° axis)
  WorldStreamer.gd            # 250 m spatial chunk streaming
  ScooterController.gd        # CharacterBody3D scooter physics & honk
  TrafficManager.gd           # OSM one-way auto/bus traffic
  BumpEventManager.gd         # Nonviolent comedic minor-bump drama
  VoiceManager.gd             # Recorded .ogg voices, SFX & ambience
  HUD.gd                      # Desktop & mobile responsive UI + subtitles
  Minimap.gd                  # Heading-up live OSM directional radar minimap
  Main.gd                     # Game loop, dusk shader sky, Forward+ PBR, 3 real stops
shaders/
  dusk_sky.gdshader           # Analytical twilight cloud sky + Mie sun + stars
assets/
  geographic/                 # Raw OSM/Overture, processed chunks, QGIS exports, metadata
  textures/polyhaven/         # CC0 1K scanned PBR maps (asphalt, cobblestone, concrete, plaster, stone)
  models/landmarks/           # 5 custom landmark GLBs
  models/vehicles/            # player_scooter, auto_rickshaw, rtc_bus GLBs
  models/street-props/        # chai stall, biryani stall, bangle cart, lamp, breaker, barrier, tree GLBs
  audio/voices/               # 17 expressive Hyderabadi meme-style .ogg dialogue clips
  audio/sfx/                  # 8 .ogg SFX & ambience clips
tools/
  geography/                  # Python GIS + validation scripts
  blender/                    # Blender bpy landmark script
  assets/                     # Vehicle & street-prop GLB generator
  audio/                      # Recorded voice & SFX generator
reports/                      # geographic-validation.json/.md & topdown-qa-map.png
```

*Map data © OpenStreetMap contributors (ODbL 1.0).*
