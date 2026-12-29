"""
project_coordinates.py
Shared coordinate transformation module (WGS84 EPSG:4326 <-> UTM Zone 44N EPSG:32644 <-> local game XYZ).
Mirrored identically in src/world/CoordinateTransform.js.

Game Axis Convention (Three.js right-handed Y-up):
    +X = East  (Easting - OriginEasting, metres)
    +Y = Up    (Elevation, metres)
    +Z = South (-(Northing - OriginNorthing), metres; therefore -Z = North toward Gulzar Houz & Pathergatti)
"""
import json
from pathlib import Path

from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "assets" / "geographic" / "processed"
META_DIR = ROOT / "assets" / "geographic" / "metadata"
TRANSFORM_FILE = META_DIR / "coordinate_transform.json"

WGS84_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True)
UTM_TO_WGS84 = Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True)


class CoordinateTransform:
    def __init__(self, origin_lon: float, origin_lat: float, origin_name: str = "Charminar", osm_id: str = ""):
        self.origin_lon = float(origin_lon)
        self.origin_lat = float(origin_lat)
        e, n = WGS84_TO_UTM.transform(self.origin_lon, self.origin_lat)
        self.origin_easting = float(e)
        self.origin_northing = float(n)
        self.origin_name = origin_name
        self.osm_id = osm_id

    def wgs84_to_utm(self, lon: float, lat: float) -> tuple[float, float]:
        return WGS84_TO_UTM.transform(lon, lat)

    def utm_to_wgs84(self, easting: float, northing: float) -> tuple[float, float]:
        return UTM_TO_WGS84.transform(easting, northing)

    def utm_to_game(self, easting: float, northing: float, elevation: float = 0.0) -> tuple[float, float, float]:
        x = easting - self.origin_easting
        z = -(northing - self.origin_northing)
        return (x, elevation, z)

    def game_to_utm(self, x: float, z: float) -> tuple[float, float]:
        easting = x + self.origin_easting
        northing = -z + self.origin_northing
        return (easting, northing)

    def wgs84_to_game(self, lon: float, lat: float, elevation: float = 0.0) -> tuple[float, float, float]:
        e, n = self.wgs84_to_utm(lon, lat)
        return self.utm_to_game(e, n, elevation)

    def game_to_wgs84(self, x: float, z: float) -> tuple[float, float]:
        e, n = self.game_to_utm(x, z)
        return self.utm_to_wgs84(e, n)

    def to_dict(self) -> dict:
        return {
            "source_crs": "EPSG:4326",
            "metric_crs": "EPSG:32644",
            "utm_zone": 44,
            "hemisphere": "north",
            "origin_name": self.origin_name,
            "origin_osm_id": self.osm_id,
            "origin_wgs84": {"lon": self.origin_lon, "lat": self.origin_lat},
            "origin_utm44n": {"easting": self.origin_easting, "northing": self.origin_northing},
            "axes": {
                "+X": "East (metres)",
                "+Y": "Up (metres)",
                "+Z": "South (metres, so -Z is North)"
            },
            "formulas": {
                "game_x": "easting - origin_easting",
                "game_z": "-(northing - origin_northing)",
                "easting": "game_x + origin_easting",
                "northing": "-game_z + origin_northing"
            }
        }

    @classmethod
    def load(cls, path: Path = TRANSFORM_FILE) -> "CoordinateTransform":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            origin_lon=data["origin_wgs84"]["lon"],
            origin_lat=data["origin_wgs84"]["lat"],
            origin_name=data.get("origin_name", "Charminar"),
            osm_id=data.get("origin_osm_id", ""),
        )


def compute_and_save_transform() -> CoordinateTransform:
    landmarks_path = PROCESSED_DIR / "raw_landmarks_wgs84.geojson"
    if not landmarks_path.exists():
        raise FileNotFoundError(f"Run extract_features.py first: {landmarks_path} not found")

    fc = json.loads(landmarks_path.read_text(encoding="utf-8"))
    charminar_feat = None
    for f in fc.get("features", []):
        if f.get("properties", {}).get("landmark_key") == "charminar":
            charminar_feat = f
            break

    if not charminar_feat:
        raise ValueError("Charminar landmark not found in raw_landmarks_wgs84.geojson!")

    lon, lat = charminar_feat["geometry"]["coordinates"]
    osm_id = charminar_feat["properties"].get("osm_id", "")
    ct = CoordinateTransform(lon, lat, "Charminar", osm_id)

    META_DIR.mkdir(parents=True, exist_ok=True)
    TRANSFORM_FILE.write_text(json.dumps(ct.to_dict(), indent=2), encoding="utf-8")

    # Verify reversibility immediately
    gx, _, gz = ct.wgs84_to_game(lon, lat)
    rlon, rlat = ct.game_to_wgs84(gx, gz)
    err_e, err_n = ct.wgs84_to_utm(rlon, rlat)
    roundtrip_err = ((err_e - ct.origin_easting) ** 2 + (err_n - ct.origin_northing) ** 2) ** 0.5
    print(f"[OK] Origin saved: Charminar ({osm_id}) = ({lat:.7f} N, {lon:.7f} E)")
    print(f"     UTM 44N = ({ct.origin_easting:.3f} E, {ct.origin_northing:.3f} N)")
    print(f"     Origin round-trip error = {roundtrip_err:.6f} m")
    return ct


def project_geojson_to_game_and_utm(ct: CoordinateTransform) -> None:
    """Projects raw WGS84 GeoJSON extracts into UTM44N GeoJSONs for QGIS + validation."""
    import geopandas as gpd

    names = [
        "raw_roads_wgs84.geojson",
        "raw_buildings_wgs84.geojson",
        "raw_landmarks_wgs84.geojson",
        "raw_pois_wgs84.geojson",
        "boundary_wgs84.geojson",
    ]
    for name in names:
        src = PROCESSED_DIR / name
        if not src.exists():
            continue
        gdf = gpd.read_file(src)
        if gdf.empty:
            continue
        utm_gdf = gdf.to_crs("EPSG:32644")
        out_name = name.replace("_wgs84.geojson", "_utm44n.geojson")
        out_path = PROCESSED_DIR / out_name
        utm_gdf.to_file(out_path, driver="GeoJSON")
        print(f"[OK] Projected {len(utm_gdf):5d} features -> {out_path.name}")


if __name__ == "__main__":
    ct = compute_and_save_transform()
    project_geojson_to_game_and_utm(ct)
