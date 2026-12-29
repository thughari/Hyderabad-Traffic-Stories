# Gachibowli Real-World Geographic Reconstruction Validation

- **Origin (0, 0, 0):** Real Gachibowli Junction / Flyover (`17.43950° N, 78.36450° E`)
- **CRS Pipeline:** `EPSG:4326 (WGS84)` → `EPSG:32644 (UTM 44N)` → local game XYZ
- **Reversibility Error:** `3.55e-15°` (< 0.001 m)
- **OpenStreetMap Extract:** `assets/geographic/raw/gachibowli_osm_raw.json` (ODbL 1.0, `256,091` elements)
- **Overture Maps Buildings:** `assets/geographic/raw/gachibowli_overture_buildings.geojson` (`10,425` raw, `2026-12-16.0`, ODbL 1.0)
- **Copernicus DEM Elevation:** `569.0–621.0 m ASL`
- **OpenAerialMap Imagery:** `0` scenes over bbox

## Generated v2 Gachibowli Core Features
- **Buildings extruded:** `5,786` (glass IT towers, apartments, IIIT-H brick campus, retail strips)
- **Drivable road segments:** `8,044` (`7,339` graph nodes)
- **Elevated Flyovers (`bridge=yes` / `layer>=1`):** `28`
- **Hyderabad Metro Blue Line Viaduct segments:** `4`
- **Parks & green zones:** `105` | **Water bodies:** `13` | **Trees placed:** `260`

## Matched Real Gachibowli Landmarks
- `iiit_hyderabad`: **IIIT-H Library** (`node/349002531`, `17.445824° N, 78.3493093° E` → `(-1604.83, -722.58)`)
- `raidurg_metro`: **Raidurg** (`node/2422173105`, `17.4421814° N, 78.3772038° E` → `(1354.29, -278.32)`)
- `biodiversity_park`: **Biodiversity Complex** (`node/3889091701`, `17.429105° N, 78.3759577° E` → `(1201.97, 1167.76)`)
- `dlf_cyber_city`: **DLF park** (`node/5405055429`, `17.4475097° N, 78.3549186° E` → `(-1006.08, -900.97)`)
- `gachibowli_flyover`: **Gachibowli flyover bustop** (`node/5405055553`, `17.4408024° N, 78.3607926° E` → `(-392.05, -149.65)`)
- `t_hub`: **T-Hub Phase 2** (`node/10185358942`, `17.4340083° N, 78.3790249° E` → `(1535.43, 629.31)`)
- `cyber_pearl`: **Cyber Pearl I** (`way/89914112`, `17.4452082° N, 78.3766225° E` → `(1297.12, -614.31)`)
- `telecom_park`: **Telecom Nagar Park** (`way/122805508`, `17.4344081° N, 78.3660198° E` → `(153.76, 566.04)`)
- `gachibowli_park`: **Gachibowli Park** (`way/561432494`, `17.4425921° N, 78.3541665° E` → `(-1093.56, -357.56)`)
- `mindspace_flyover`: **Mindspace Junction Flyover** (`way/687564589`, `17.4393718° N, 78.3774089° E` → `(1371.82, 33.07)`)
- `shilpa_flyover`: **Shilpa Layout Flyover** (`way/824537727`, `17.4398508° N, 78.367043° E` → `(270.82, -35.11)`)

## Tallest Named Towers Preserved
- **The Skyview**: `115.5 m`
- **Galaxy By Auro Reality**: `96.2 m`
- **My Home Twitza**: `80.9 m`
- **NCC Urban Gardenia Tower**: `68.0 m`
- **Commissioner of Police, Cyberabad**: `68.0 m`
- **Deloitte tower 2**: `65.5 m`
- **Deloitte tower 1**: `65.5 m`
- **dlf**: `63.0 m`
- **Cyber Pearl II**: `62.0 m`
- **SLN Terminus**: `61.0 m`