class_name CoordinateTransform
extends RefCounted
## Shared coordinate transformation module mirrored identically from
## tools/geography/project_coordinates.py (WGS84 EPSG:4326 <-> UTM Zone 44N EPSG:32644 <-> Godot XYZ).
## Godot Y-up axes: +X = East, +Y = Up, +Z = South (-Z = North toward Gulzar Houz & Pathergatti).

const WGS84_A := 6378137.0
const WGS84_F := 1.0 / 298.257223563
const WGS84_E2 := WGS84_F * (2.0 - WGS84_F)
const WGS84_EP2 := WGS84_E2 / (1.0 - WGS84_E2)
const UTM_K0 := 0.9996
const UTM_LON0 := ((44.0 - 1.0) * 6.0 - 180.0 + 3.0) * PI / 180.0

var origin_name: String = "Charminar"
var origin_osm_id: String = ""
var origin_lon: float = 0.0
var origin_lat: float = 0.0
var origin_easting: float = 0.0
var origin_northing: float = 0.0

static func load_from_json(path: String = "res://assets/geographic/metadata/coordinate_transform.json") -> CoordinateTransform:
	var ct := CoordinateTransform.new()
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("CoordinateTransform: missing %s" % path)
		return ct
	var data: Variant = JSON.parse_string(f.get_as_text())
	if typeof(data) == TYPE_DICTIONARY:
		ct.origin_name = str(data.get("origin_name", "Charminar"))
		ct.origin_osm_id = str(data.get("origin_osm_id", ""))
		ct.origin_lon = float(data["origin_wgs84"]["lon"])
		ct.origin_lat = float(data["origin_wgs84"]["lat"])
		ct.origin_easting = float(data["origin_utm44n"]["easting"])
		ct.origin_northing = float(data["origin_utm44n"]["northing"])
	return ct

static func wgs84_to_utm44n(lon_deg: float, lat_deg: float) -> Vector2:
	var lat := deg_to_rad(lat_deg)
	var lon := deg_to_rad(lon_deg)
	var s := sin(lat)
	var c := cos(lat)
	var t := tan(lat)
	var n := WGS84_A / sqrt(1.0 - WGS84_E2 * s * s)
	var tt := t * t
	var cc := WGS84_EP2 * c * c
	var a := c * (lon - UTM_LON0)
	var e2 := WGS84_E2
	var e4 := e2 * e2
	var e6 := e4 * e2
	var m := WGS84_A * (
		(1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0) * lat
		- (3.0 * e2 / 8.0 + 3.0 * e4 / 32.0 + 45.0 * e6 / 1024.0) * sin(2.0 * lat)
		+ (15.0 * e4 / 256.0 + 45.0 * e6 / 1024.0) * sin(4.0 * lat)
		- (35.0 * e6 / 3072.0) * sin(6.0 * lat)
	)
	var easting := UTM_K0 * n * (
		a + (1.0 - tt + cc) * pow(a, 3) / 6.0
		+ (5.0 - 18.0 * tt + tt * tt + 72.0 * cc - 58.0 * WGS84_EP2) * pow(a, 5) / 120.0
	) + 500000.0
	var northing := UTM_K0 * (
		m + n * t * (
			a * a / 2.0
			+ (5.0 - tt + 9.0 * cc + 4.0 * cc * cc) * pow(a, 4) / 24.0
			+ (61.0 - 58.0 * tt + tt * tt + 600.0 * cc - 330.0 * WGS84_EP2) * pow(a, 6) / 720.0
		)
	)
	return Vector2(easting, northing)

static func utm44n_to_wgs84(easting: float, northing: float) -> Vector2:
	var x := easting - 500000.0
	var e2 := WGS84_E2
	var e4 := e2 * e2
	var e6 := e4 * e2
	var e1 := (1.0 - sqrt(1.0 - e2)) / (1.0 + sqrt(1.0 - e2))
	var m := northing / UTM_K0
	var mu := m / (WGS84_A * (1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0))
	var phi1 := mu + (3.0 * e1 / 2.0 - 27.0 * pow(e1, 3) / 32.0) * sin(2.0 * mu) \
		+ (21.0 * e1 * e1 / 16.0 - 55.0 * pow(e1, 4) / 32.0) * sin(4.0 * mu) \
		+ (151.0 * pow(e1, 3) / 96.0) * sin(6.0 * mu) \
		+ (1097.0 * pow(e1, 4) / 512.0) * sin(8.0 * mu)
	var s1 := sin(phi1)
	var c1 := cos(phi1)
	var t1 := tan(phi1)
	var n1 := WGS84_A / sqrt(1.0 - e2 * s1 * s1)
	var tt1 := t1 * t1
	var cc1 := WGS84_EP2 * c1 * c1
	var r1 := WGS84_A * (1.0 - e2) / pow(1.0 - e2 * s1 * s1, 1.5)
	var d := x / (n1 * UTM_K0)
	var lat := phi1 - (n1 * t1 / r1) * (
		d * d / 2.0
		- (5.0 + 3.0 * tt1 + 10.0 * cc1 - 4.0 * cc1 * cc1 - 9.0 * WGS84_EP2) * pow(d, 4) / 24.0
		+ (61.0 + 90.0 * tt1 + 298.0 * cc1 + 45.0 * tt1 * tt1 - 252.0 * WGS84_EP2 - 3.0 * cc1 * cc1) * pow(d, 6) / 720.0
	)
	var lon := UTM_LON0 + (
		d - (1.0 + 2.0 * tt1 + cc1) * pow(d, 3) / 6.0
		+ (5.0 - 2.0 * cc1 + 28.0 * tt1 - 3.0 * cc1 * cc1 + 8.0 * WGS84_EP2 + 24.0 * tt1 * tt1) * pow(d, 5) / 120.0
	) / c1
	return Vector2(rad_to_deg(lon), rad_to_deg(lat))

func utm_to_game(easting: float, northing: float, elevation: float = 0.0) -> Vector3:
	return Vector3(easting - origin_easting, elevation, -(northing - origin_northing))

func game_to_utm(pos: Vector3) -> Vector2:
	return Vector2(pos.x + origin_easting, -pos.z + origin_northing)

func wgs84_to_game(lon_deg: float, lat_deg: float, elevation: float = 0.0) -> Vector3:
	var utm := wgs84_to_utm44n(lon_deg, lat_deg)
	return utm_to_game(utm.x, utm.y, elevation)

func game_to_wgs84(pos: Vector3) -> Vector2:
	var utm := game_to_utm(pos)
	return utm44n_to_wgs84(utm.x, utm.y)
