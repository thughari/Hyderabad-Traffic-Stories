"""
download_osm.py
Downloads and caches real OpenStreetMap data for Old City Hyderabad around Charminar
via the Overpass API (single cached extract — never spams public endpoints).

Usage:
    python tools/geography/download_osm.py [--force]
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "assets" / "geographic" / "raw"
META_DIR = ROOT / "assets" / "geographic" / "metadata"
RAW_FILE = RAW_DIR / "charminar_osm_raw.json"
META_FILE = META_DIR / "source_metadata.json"

# Approximate exploration center for initial Overpass query only (actual landmark coordinates
# will come directly from the returned OSM objects!).
CENTER_LAT = 17.36156
CENTER_LON = 78.47466
EXPLORATION_RADIUS_M = 1500

# Bounding box (~1.5 km around Charminar, refined later in extract_features.py to connected streets)
# ~0.0135 deg lat ≈ 1.50 km, ~0.0141 deg lon ≈ 1.50 km at 17.36°N
BBOX = (
    round(CENTER_LAT - 0.0135, 6),  # south (~17.34806)
    round(CENTER_LON - 0.0141, 6),  # west  (~78.46056)
    round(CENTER_LAT + 0.0135, 6),  # north (~17.37506)
    round(CENTER_LON + 0.0141, 6),  # east  (~78.48876)
)

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

OVERPASS_QUERY = f"""
[out:json][timeout:90];
(
  way["highway"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["building"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["building"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["historic"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["historic"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["historic"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["tourism"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["tourism"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["amenity"~"^(place_of_worship|cafe|restaurant|fast_food|fountain|marketplace|bank|pharmacy|bakery)$"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["amenity"~"^(place_of_worship|cafe|restaurant|fast_food|fountain|marketplace)$"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["shop"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["highway"~"^(crossing|traffic_signals|bus_stop)$"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["name"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["name"~"Charminar|Laad|Mecca|Makkah|Pathergatti|Gulzar|Kaman|Choodi|Bazaar|Masjid",i]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["name"~"Charminar|Laad|Mecca|Makkah|Pathergatti|Gulzar|Kaman|Choodi|Bazaar|Masjid",i]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
);
out body;
>;
out skel qt;
""".strip()


def download(force: bool = False) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    if RAW_FILE.exists() and not force:
        size_mb = RAW_FILE.stat().st_size / (1024 * 1024)
        print(f"[CACHE] Using existing OSM extract: {RAW_FILE} ({size_mb:.2f} MB). Use --force to re-download.")
        return

    headers = {
        "User-Agent": "HyderabadRushHourChaiRun/2.0 (Educational Old City 3D Reconstruction)"
    }
    last_err = None
    for endpoint in OVERPASS_ENDPOINTS:
        print(f"[FETCH] Querying Overpass endpoint: {endpoint}")
        try:
            resp = requests.post(
                endpoint,
                data={"data": OVERPASS_QUERY},
                headers=headers,
                timeout=120,
            )
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
                print(f"[WARN] {endpoint} returned {last_err}")
                continue
            payload = resp.json()
            elements = payload.get("elements", [])
            if len(elements) < 500:
                last_err = f"Unexpectedly small extract ({len(elements)} elements)"
                print(f"[WARN] {last_err}")
                continue

            RAW_FILE.write_text(json.dumps(payload), encoding="utf-8")
            size_mb = RAW_FILE.stat().st_size / (1024 * 1024)

            counts = {}
            for el in elements:
                t = el.get("type", "unknown")
                counts[t] = counts.get(t, 0) + 1

            meta = {
                "source_name": "OpenStreetMap via Overpass API",
                "source_url": endpoint,
                "osm_timestamp": payload.get("osm3s", {}).get("timestamp_osm_base"),
                "extraction_date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "source_crs": "EPSG:4326",
                "processing_crs": "EPSG:32644",
                "exploration_center_wgs84": {"lat": CENTER_LAT, "lon": CENTER_LON},
                "exploration_radius_m": EXPLORATION_RADIUS_M,
                "exploration_bbox_swne": {
                    "south": BBOX[0],
                    "west": BBOX[1],
                    "north": BBOX[2],
                    "east": BBOX[3],
                },
                "element_counts": counts,
                "file_size_bytes": RAW_FILE.stat().st_size,
                "license": "Open Database License (ODbL) 1.0",
                "attribution": "© OpenStreetMap contributors (https://www.openstreetmap.org/copyright)",
                "query": OVERPASS_QUERY,
            }
            META_FILE.write_text(json.dumps(meta, indent=2), encoding="utf-8")
            print(f"[OK] Saved {RAW_FILE} ({size_mb:.2f} MB) with elements={counts}")
            print(f"[OK] Saved metadata: {META_FILE}")
            return
        except Exception as exc:
            last_err = str(exc)
            print(f"[WARN] Failed {endpoint}: {last_err}")

    print(f"[ERROR] All Overpass endpoints failed. Last error: {last_err}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Re-download even if cached raw file exists")
    args = parser.parse_args()
    download(force=args.force)
