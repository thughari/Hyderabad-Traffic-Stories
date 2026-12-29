"""Download an OpenStreetMap extract for Gachibowli and the Financial District."""
import argparse
import datetime
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW_FILE = ROOT / "assets" / "geographic" / "raw" / "gachibowli_osm_raw.json"
META_FILE = ROOT / "assets" / "geographic" / "metadata" / "gachibowli_source_metadata.json"

# The extract covers both districts and their connecting road network.
BBOX = (17.396, 78.309, 17.464, 78.390)
OVERPASS_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)
OVERPASS_QUERY = f"""
[out:json][timeout:180];
(
  way["highway"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["building"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["building"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["landuse"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["landuse"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["natural"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["natural"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["waterway"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["waterway"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["name"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["name"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["name"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["amenity"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["amenity"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["leisure"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["leisure"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["leisure"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["tourism"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["tourism"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["office"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["office"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["shop"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["natural"="tree"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
);
out body geom;
>;
out skel qt;
""".strip()


def main(force: bool = False) -> None:
    RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
    META_FILE.parent.mkdir(parents=True, exist_ok=True)
    if RAW_FILE.exists() and not force:
        print(f"[CACHE] Using existing OSM extract: {RAW_FILE}")
        return
    errors = []
    for endpoint in OVERPASS_ENDPOINTS:
        print(f"[FETCH] {endpoint}")
        try:
            response = requests.post(
                endpoint,
                data={"data": OVERPASS_QUERY},
                headers={"User-Agent": "HyderabadTrafficStories/1.0 (OpenStreetMap data import)"},
                timeout=240,
            )
            response.raise_for_status()
            payload = response.json()
            elements = payload.get("elements", [])
            if len(elements) < 1000:
                raise ValueError(f"Extract unexpectedly small: {len(elements)} elements")
            RAW_FILE.write_text(json.dumps(payload), encoding="utf-8")
            counts = {}
            for element in elements:
                kind = element.get("type", "unknown")
                counts[kind] = counts.get(kind, 0) + 1
            metadata = {
                "source_name": "OpenStreetMap via Overpass API",
                "source_url": endpoint,
                "osm_timestamp": payload.get("osm3s", {}).get("timestamp_osm_base"),
                "extraction_date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "source_crs": "EPSG:4326",
                "bbox_south_west_north_east": {
                    "south": BBOX[0], "west": BBOX[1], "north": BBOX[2], "east": BBOX[3],
                },
                "element_counts": counts,
                "file_size_bytes": RAW_FILE.stat().st_size,
                "license": "Open Database License (ODbL) 1.0",
                "attribution": "© OpenStreetMap contributors (https://www.openstreetmap.org/copyright)",
                "query": OVERPASS_QUERY,
            }
            META_FILE.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
            print(f"[OK] {len(elements)} elements, {RAW_FILE.stat().st_size / 1048576:.1f} MB")
            return
        except (requests.RequestException, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{endpoint}: {exc}")
            print(f"[WARN] {errors[-1]}")
    print("[ERROR] All Overpass endpoints failed:\n" + "\n".join(errors), file=sys.stderr)
    raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Download a fresh extract")
    main(force=parser.parse_args().force)
