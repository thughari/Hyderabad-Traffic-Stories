# Source Attribution & Licensing

## Geographic Data
- **Source:** OpenStreetMap via Overpass API
- **License:** Open Database License (ODbL) 1.0 — https://opendatacommons.org/licenses/odbl/1-0/
- **Attribution:** © OpenStreetMap contributors — https://www.openstreetmap.org/copyright
- **Usage:** All road centerlines, building footprints, named historic landmarks, POIs, crossings, and traffic signals in `assets/geographic/` are derived directly from OpenStreetMap extracts cached locally in `assets/geographic/raw/charminar_osm_raw.json`. Exact endpoint, extraction timestamp, CRS, and bounding box are recorded in `assets/geographic/metadata/source_metadata.json`.

## Coordinate Reference Systems
- **Source CRS:** WGS84 (`EPSG:4326`)
- **Metric Processing CRS:** UTM Zone 44N (`EPSG:32644`)
- **Game Origin:** Extracted OSM centroid of Charminar (recorded in `assets/geographic/metadata/coordinate_transform.json`)

## Landmark 3D Models
Custom procedural `.glb` models in `assets/models/landmarks/` (`charminar.glb`, `mecca_masjid.glb`, `gulzar_houz.glb`, `kaman_arch.glb`, `pathergatti_arcade.glb`) were generated cleanly by `tools/geography/generate_landmark_models.py` using publicly documented architectural proportions (e.g., Charminar ~20 m square plan / ~56 m total height; Mecca Masjid ~67 × 54 m prayer hall / ~23 m facade height) without copying unlicensed satellite/street-view photographs or proprietary 3D assets.

## Voice Audio
In-game spoken character dialogue uses the user's browser-native **Web Speech API** (`window.speechSynthesis`) with live subtitle captions. No proprietary third-party voice recordings are redistributed.
