"""
download_gachibowli_data.py
Acquires REAL, legally reusable open geographic data for Gachibowli, Hyderabad:
  1. OpenStreetMap via Overpass API (ODbL 1.0) — roads, flyovers (bridge/layer), medians,
     signals, crossings, bus stops, metro stations, parks, lakes, buildings, IT campuses, shops.
  2. Overture Maps Foundation (latest release, ODbL 1.0) via DuckDB httpfs+spatial —
     conflated Google Open Buildings + OSM + Microsoft ML Buildings with heights/floors!
  3. Open-Meteo / Copernicus DEM elevation grid (rolling Deccan plateau terrain check).
  4. OpenAerialMap metadata check (CC-BY 4.0 imagery availability).

Centered on real Gachibowli Junction (Old Mumbai Hwy / ISB Rd / Gachibowli Flyover):
  ~2.4 km × 2.2 km bbox:
    south=17.4280, north=17.4485, west=78.3380, east=78.3665
  Covers:
    - Gachibowli Junction & Gachibowli Flyover (NH-65 / Old Mumbai Hwy)
    - DLF Cyber City & Indira Nagar / Telecom Nagar
    - IIIT Hyderabad campus
    - Biodiversity Park & Biodiversity Junction (Raidurg / Shilpa Layout)
    - Raidurg Metro / Mindspace approach & ISB Road / Gachibowli Circle
"""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import requests

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "assets" / "geographic" / "raw"
META_DIR = ROOT / "assets" / "geographic" / "metadata"
RAW_DIR.mkdir(parents=True, exist_ok=True)
META_DIR.mkdir(parents=True, exist_ok=True)

BBOX = {
    "south": 17.4265,
    "north": 17.4520,
    "west": 78.3380,
    "east": 78.3810,
}
HEADERS = {"User-Agent": "HyderabadChaiRun/2.0 (Educational/Game GIS Reconstruction)"}

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]


def download_osm():
    out_p = RAW_DIR / "gachibowli_osm_raw.json"
    if out_p.exists() and out_p.stat().st_size > 200_000:
        print(f"[CACHE] {out_p.name} already exists ({out_p.stat().st_size:,} B)")
        return json.loads(out_p.read_text(encoding="utf-8"))

    b = BBOX
    bb = f"{b['south']},{b['west']},{b['north']},{b['east']}"
    query = f"""
[out:json][timeout:90];
(
  way["highway"]({bb});
  way["building"]({bb});
  relation["building"]({bb});
  way["leisure"~"park|garden|pitch|playground"]({bb});
  relation["leisure"~"park|garden"]({bb});
  way["landuse"~"commercial|retail|residential|grass|forest|institutional|construction"]({bb});
  way["natural"~"water|wood|scrub|bare_rock"]({bb});
  way["railway"~"subway|rail|light_rail"]({bb});
  node["railway"~"station|subway_entrance"]({bb});
  node["highway"~"traffic_signals|crossing|bus_stop|turning_circle"]({bb});
  node["amenity"]({bb});
  node["shop"]({bb});
  node["office"]({bb});
  node["tourism"]({bb});
  node["natural"="tree"]({bb});
  way["man_made"="bridge"]({bb});
  way["barrier"="wall"]({bb});
);
(._;>;);
out body;
"""
    last_err = None
    for url in OVERPASS_MIRRORS:
        try:
            print(f"[OSM] Querying {url} ...")
            r = requests.post(url, data={"data": query}, headers=HEADERS, timeout=110)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                data = r.json()
                out_p.write_text(json.dumps(data), encoding="utf-8")
                els = data.get("elements", [])
                print(f"[OSM] Saved {out_p.name}: {len(els):,} elements ({out_p.stat().st_size:,} B)")
                return data
            last_err = f"HTTP {r.status_code}: {r.text[:200]}"
            print(f"  mirror failed: {last_err}")
        except Exception as e:
            last_err = str(e)
            print(f"  mirror error: {e}")
        time.sleep(2.0)
    raise RuntimeError(f"All Overpass mirrors failed: {last_err}")


def download_overture():
    out_p = RAW_DIR / "gachibowli_overture_buildings.geojson"
    if out_p.exists() and out_p.stat().st_size > 200_000:
        print(f"[CACHE] {out_p.name} already exists ({out_p.stat().st_size:,} B)")
        return

    b = BBOX
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;")
    con.execute("SET s3_region='us-west-2';")

    # Try latest release confirmed earlier (2026-12-16.0), with STAC fallback check if needed
    release = "2026-12-16.0"
    try:
        stac = requests.get("https://stac.overturemaps.org/catalog.json", timeout=15).json()
        links = [lk.get("href", "") for lk in stac.get("links", []) if lk.get("rel") == "child"]
        for href in reversed(links):
            if "/202" in href:
                release = href.strip("/").split("/")[-2] if href.endswith("catalog.json") else href.strip("/").split("/")[-1]
                break
    except Exception as e:
        print(f"[OVERTURE] STAC check fallback to {release}: {e}")

    print(f"[OVERTURE] Querying release {release} over Gachibowli bbox ...")
    s3_path = f"s3://overturemaps-us-west-2/release/{release}/theme=buildings/type=building/*"
    sql = f"""
    SELECT
        id,
        names.primary AS name,
        subtype,
        class,
        height,
        num_floors,
        roof_shape,
        sources[1].dataset AS src_dataset,
        ST_AsGeoJSON(geometry) AS geom_json
    FROM read_parquet('{s3_path}', filename=false, hive_partitioning=1)
    WHERE bbox.xmin >= {b['west'] - 0.002}
      AND bbox.xmax <= {b['east'] + 0.002}
      AND bbox.ymin >= {b['south'] - 0.002}
      AND bbox.ymax <= {b['north'] + 0.002};
    """
    rows = con.execute(sql).fetchall()
    features = []
    for (oid, name, subtype, cls, height, num_floors, roof_shape, src_ds, geom_json) in rows:
        if not geom_json:
            continue
        features.append({
            "type": "Feature",
            "id": str(oid),
            "properties": {
                "name": name,
                "subtype": subtype,
                "class": cls,
                "height": float(height) if height is not None else None,
                "num_floors": int(num_floors) if num_floors is not None else None,
                "roof_shape": roof_shape,
                "source_dataset": src_ds,
                "overture_release": release,
            },
            "geometry": json.loads(geom_json),
        })
    fc = {"type": "FeatureCollection", "features": features}
    out_p.write_text(json.dumps(fc), encoding="utf-8")
    with_h = sum(1 for f in features if f["properties"]["height"] is not None or f["properties"]["num_floors"] is not None)
    print(f"[OVERTURE] Saved {len(features):,} real Gachibowli buildings ({with_h:,} with height/floors!) -> {out_p.name} ({out_p.stat().st_size:,} B)")


def sample_dem_and_oam():
    b = BBOX
    # 5×5 Copernicus elevation grid across Gachibowli
    lats, lons = [], []
    for i in range(5):
        lat = b["south"] + (b["north"] - b["south"]) * (i / 4.0)
        for j in range(5):
            lon = b["west"] + (b["east"] - b["west"]) * (j / 4.0)
            lats.append(f"{lat:.5f}")
            lons.append(f"{lon:.5f}")
    dem_info = {}
    try:
        r = requests.get(
            "https://api.open-meteo.com/v1/elevation",
            params={"latitude": ",".join(lats), "longitude": ",".join(lons)},
            headers=HEADERS, timeout=20,
        )
        if r.status_code == 200:
            elevs = r.json().get("elevation", [])
            dem_info = {
                "source": "Open-Meteo Elevation API (Copernicus DEM GLO-90/30)",
                "grid": "5x5",
                "lats": [float(x) for x in lats],
                "lons": [float(x) for x in lons],
                "elevations_m": elevs,
                "min_m": min(elevs) if elevs else None,
                "max_m": max(elevs) if elevs else None,
            }
            print(f"[DEM] Gachibowli elevation range: {dem_info['min_m']}–{dem_info['max_m']} m ASL!")
    except Exception as e:
        print(f"[DEM] warning: {e}")

    # OpenAerialMap check
    oam_info = {"checked": datetime.now(timezone.utc).isoformat(), "scenes_found": 0}
    try:
        r = requests.get(
            f"https://api.openaerialmap.org/meta?bbox={b['west']},{b['south']},{b['east']},{b['north']}",
            headers=HEADERS, timeout=20,
        )
        if r.status_code == 200:
            res = r.json().get("results", [])
            oam_info["scenes_found"] = len(res)
            oam_info["sample"] = [{"title": x.get("title"), "gsd": x.get("gsd"), "license": x.get("properties", {}).get("license")} for x in res[:5]]
            print(f"[OAM] OpenAerialMap scenes over Gachibowli: {len(res)}")
    except Exception as e:
        print(f"[OAM] warning: {e}")

    meta = {
        "area": "Gachibowli, Hyderabad, Telangana, India",
        "bbox_wgs84": BBOX,
        "acquired_utc": datetime.now(timezone.utc).isoformat(),
        "osm_license": "ODbL 1.0 (© OpenStreetMap contributors)",
        "overture_license": "ODbL 1.0 (Overture Maps Foundation)",
        "dem": dem_info,
        "openaerialmap": oam_info,
    }
    (META_DIR / "gachibowli_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("[META] Saved assets/geographic/metadata/gachibowli_metadata.json")


if __name__ == "__main__":
    download_osm()
    download_overture()
    sample_dem_and_oam()
    print("[OK] Real Gachibowli open-data acquisition complete!")
