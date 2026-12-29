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

## Real-World Gachibowli & Financial District Map

- **Active map data:** OpenStreetMap via Overpass API (`assets/geographic/raw/gachibowli_osm_raw.json`, about 36.5 MB, 256,091 elements, ODbL 1.0). It includes mapped roads, building footprints, place names, parks, waterways, and trees in a 17.396-17.464 N / 78.309-78.390 E extract.
- **Coordinate system:** WGS84 (`EPSG:4326`) is projected to UTM Zone 44N (`EPSG:32644`) and then to Godot coordinates. The map origin is 17.42900 N, 78.35050 E.
- **Generated 3D city:** `tools/geography/build_gachibowli.py` creates a 3.15 km-radius playable map with 19,203 road segments, 9,086 extruded building footprints, 1,035 named places, parks, waterways, and mapped trees. OSM-tagged heights and floor counts are used where present; untagged building heights are visual estimates.
- **Attribution:** Map data © OpenStreetMap contributors, licensed under ODbL 1.0. No Google Maps tiles or map artwork are used.
- The previous Charminar/Old City extracts remain in the repository as historical map data; they are not the active game map.

---

## Asset Pipeline Commands

```bash
# Download or reuse the cached open Gachibowli/Financial District extract
python tools/geography/download_gachibowli_osm.py

# Rebuild the active map GLBs, navigation data, and map coordinate origin
python tools/geography/build_gachibowli.py

# Regenerate the shared morning PBR textures
python tools/materials/generate_morning_textures.py

# Rebuild all 4 realistic Blender 5.3.1 vehicles (+Z forward natively in Godot!)
blender --background --python tools/blender/build_vehicles_v2_blender.py

# Regenerate legacy Old City hero landmarks (not used by the active map)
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
geographic/                 # Gachibowli OSM extract, map metadata, and historical Old City data
models/city_v2/              # Active Gachibowli road, building, park, water, and tree GLBs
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
