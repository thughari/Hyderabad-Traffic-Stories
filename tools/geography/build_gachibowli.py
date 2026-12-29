"""Build the playable Gachibowli and Financial District map from cached OSM data."""
import json
import math
import re
from pathlib import Path

import numpy as np
import shapely
import trimesh
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[2]
RAW_FILE = ROOT / "assets" / "geographic" / "raw" / "gachibowli_osm_raw.json"
META_FILE = ROOT / "assets" / "geographic" / "metadata" / "coordinate_transform.json"
OUT_DIR = ROOT / "assets" / "models" / "city_v2"
RADIUS_M = 3150.0
ORIGIN_LAT, ORIGIN_LON = 17.4290, 78.3505
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True)
OX, OY = TO_UTM.transform(ORIGIN_LON, ORIGIN_LAT)
DRIVABLE_HW = {
    "motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link",
    "secondary", "secondary_link", "tertiary", "tertiary_link", "unclassified",
    "residential", "living_street", "service",
}
ROAD_WIDTHS = {
    "motorway": 18.0, "motorway_link": 10.0, "trunk": 15.0, "trunk_link": 10.0,
    "primary": 13.0, "primary_link": 9.0, "secondary": 10.5, "secondary_link": 8.0,
    "tertiary": 8.0, "tertiary_link": 6.5, "unclassified": 6.0,
    "residential": 5.5, "living_street": 4.5, "service": 4.0,
    "pedestrian": 6.0, "footway": 2.4, "path": 2.0, "cycleway": 2.5,
}
WALL_GROUPS = [
    "facade_cream_heritage", "facade_ochre_pathergatti", "facade_mint_oldcity",
    "facade_peach_laad", "facade_sky_residential", "facade_whitewash_haveli",
    "facade_sandstone_hist", "facade_modern_glass",
]
TO_WGS = Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True)


def _game_xy(lon: float, lat: float) -> tuple[float, float]:
    east, north = TO_UTM.transform(lon, lat)
    return east - OX, -(north - OY)


def _name(tags: dict) -> str:
    return str(tags.get("name:en") or tags.get("name") or tags.get("official_name") or "").strip()


def _tag_height(tags: dict) -> float | None:
    raw = str(tags.get("height") or "").strip().lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(ft|feet|')?", raw)
    if m:
        value = float(m.group(1))
        value = value * 0.3048 if m.group(2) else value
        if 2.5 <= value <= 250.0:
            return value
    try:
        levels = float(re.search(r"\d+(?:\.\d+)?", str(tags.get("building:levels") or "")).group())
        if 1 <= levels <= 80:
            return levels * 3.3
    except (AttributeError, TypeError, ValueError):
        pass
    return None


def _way_coords(element: dict) -> list[tuple[float, float]]:
    return [(float(p["lon"]), float(p["lat"])) for p in element.get("geometry", [])]


def _polygons_for(element: dict):
    if element["type"] == "way":
        coords = _way_coords(element)
        if len(coords) >= 4 and coords[0] == coords[-1]:
            poly = Polygon([_game_xy(lon, lat) for lon, lat in coords]).buffer(0)
            if not poly.is_empty:
                yield from _iter_polygons(poly)
        return
    if element["type"] != "relation":
        return
    rings = []
    for member in element.get("members", []):
        if member.get("type") != "way" or member.get("role") not in ("outer", ""):
            continue
        coords = member.get("geometry", [])
        if len(coords) >= 4:
            xy = [_game_xy(float(p["lon"]), float(p["lat"])) for p in coords]
            rings.append(LineString(xy))
    for poly in polygonize(rings):
        yield from _iter_polygons(poly.buffer(0))


def _iter_polygons(geom):
    if geom.geom_type == "Polygon":
        yield geom
    elif hasattr(geom, "geoms"):
        for part in geom.geoms:
            yield from _iter_polygons(part)


def _triangulate(poly: Polygon, y: float):
    if poly.is_empty or poly.area < 0.2:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)
    triangles = shapely.constrained_delaunay_triangles(poly)
    vertices, faces = [], []
    for tri in triangles.geoms:
        if tri.geom_type != "Polygon":
            continue
        coords = list(tri.exterior.coords)
        if len(coords) != 4 or not poly.covers(tri.representative_point()):
            continue
        a, b, c = coords[:3]
        if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0:
            b, c = c, b
        i = len(vertices)
        vertices.extend([(a[0], y, a[1]), (b[0], y, b[1]), (c[0], y, c[1])])
        faces.append((i, i + 1, i + 2))
    return np.asarray(vertices, dtype=np.float32), np.asarray(faces, dtype=np.int32)


def _mesh_for_area(geom, y: float, color: list[int], name: str):
    verts, faces, offset = [], [], 0
    for poly in _iter_polygons(geom):
        v, f = _triangulate(poly, y)
        if len(f):
            verts.append(v)
            faces.append(f + offset)
            offset += len(v)
    if not verts:
        return trimesh.Trimesh()
    mesh = trimesh.Trimesh(vertices=np.vstack(verts), faces=np.vstack(faces), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            name=name, baseColorFactor=color, roughnessFactor=0.94
        )
    )
    return mesh


def _mesh_for_buildings(records: list[dict], road_union):
    wall_data = {key: ([], [], []) for key in WALL_GROUPS}
    wall_offsets = {key: 0 for key in WALL_GROUPS}
    roof_vertices, roof_faces, roof_uv = [], [], []
    roof_offset = 0
    building_union = []
    kept = 0
    core = Point(0.0, 0.0).buffer(RADIUS_M)
    road_clearance = road_union.buffer(0.35) if not road_union.is_empty else Polygon()

    for idx, record in enumerate(records):
        tags = record["tags"]
        geom = record["geom"]
        if geom.centroid.distance(Point(0, 0)) > RADIUS_M or geom.area < 12.0:
            continue
        geom = geom.intersection(core)
        if not road_clearance.is_empty and not geom.is_empty:
            geom = geom.difference(road_clearance)
        polys = [p for p in _iter_polygons(geom) if p.area >= 12.0]
        if not polys:
            continue
        poly = max(polys, key=lambda p: p.area).simplify(0.16, preserve_topology=True)
        if poly.is_empty or poly.area < 12.0:
            continue
        btype = str(tags.get("building") or tags.get("building:use") or "yes").lower()
        height = _tag_height(tags)
        if height is None:
            if btype in ("commercial", "office") and poly.area > 1000:
                height = min(45.0, 16.0 + math.sqrt(poly.area) * 0.7)
            elif btype in ("apartments", "residential") and poly.area > 500:
                height = min(32.0, 10.0 + math.sqrt(poly.area) * 0.5)
            else:
                height = 7.0 + ((idx * 2654435761) & 0xFFFF) / 65535.0 * 4.5
        cx, cz = poly.centroid.x, poly.centroid.y
        hsh = (idx * 73856093 ^ int(abs(cx) * 10) * 19349663) & 0xFFFF
        style = "facade_modern_glass" if (
            tags.get("office") or height >= 24.0 or btype in ("commercial", "office")
        ) else WALL_GROUPS[hsh % 7]
        vlist, flist, uvlist = wall_data[style]
        ring = list(poly.exterior.coords)
        for k in range(len(ring) - 1):
            ax, az = ring[k]
            bx, bz = ring[k + 1]
            edge_len = math.hypot(bx - ax, bz - az)
            if edge_len < 0.25:
                continue
            start = wall_offsets[style]
            vlist.append(np.asarray([
                (ax, 0.0, az), (bx, 0.0, bz), (bx, height, bz), (ax, height, az),
            ], dtype=np.float32))
            flist.append(np.asarray([
                (start, start + 1, start + 2), (start, start + 2, start + 3),
                (start, start + 2, start + 1), (start, start + 3, start + 2),
            ], dtype=np.int32))
            uvlist.append(np.asarray([
                (0, 0), (edge_len / 9.5, 0),
                (edge_len / 9.5, height / 10.2), (0, height / 10.2),
            ], dtype=np.float32))
            wall_offsets[style] += 4
        rv, rf = _triangulate(poly, height)
        if len(rf):
            roof_vertices.append(rv)
            roof_faces.append(rf + roof_offset)
            roof_uv.append(np.column_stack([rv[:, 0] * 0.12, rv[:, 2] * 0.12]).astype(np.float32))
            roof_offset += len(rv)
        building_union.append(poly)
        kept += 1

    scene = trimesh.Scene()
    for style, (vlist, flist, uvlist) in wall_data.items():
        if not vlist:
            continue
        verts = np.vstack(vlist)
        normals = np.zeros_like(verts)
        for i in range(0, len(verts), 4):
            a, b = verts[i], verts[i + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            length = math.hypot(dx, dz) or 1.0
            normals[i:i + 4] = (-dz / length, 0.0, dx / length)
        mesh = trimesh.Trimesh(
            vertices=verts, faces=np.vstack(flist), vertex_normals=normals, process=False
        )
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=np.vstack(uvlist),
            material=trimesh.visual.material.PBRMaterial(
                name=style, baseColorFactor=[255, 255, 255, 255], roughnessFactor=0.82
            ),
        )
        scene.add_geometry(mesh, node_name=style)
    if roof_vertices:
        roof = trimesh.Trimesh(
            vertices=np.vstack(roof_vertices), faces=np.vstack(roof_faces), process=False
        )
        roof.visual = trimesh.visual.TextureVisuals(
            uv=np.vstack(roof_uv),
            material=trimesh.visual.material.PBRMaterial(
                name="MorningRoof", baseColorFactor=[182, 183, 190, 255], roughnessFactor=0.90
            ),
        )
        scene.add_geometry(roof, node_name="roofs_concrete")
    scene.export(OUT_DIR / "buildings_v2.glb")
    return kept, unary_union(building_union) if building_union else Polygon()


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")[:48]


def _special_key(name: str) -> str:
    n = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
    if "gachibowli stadium" in n:
        return "gachibowli_stadium"
    if n == "financial district":
        return "financial_district"
    if "wipro campus" in n:
        return "wipro_campus"
    if "microsoft building 1" in n:
        return "microsoft_building_1"
    if "amazon hyderabad campus" in n:
        return "amazon_hyderabad_campus"
    if "t hub" in n or "t-hub" in name.lower():
        return "t_hub"
    return _slug(name)


def _place_data(elements: list[dict]):
    core = Point(0.0, 0.0).buffer(RADIUS_M)
    places = []
    seen = set()
    mapped_areas = (
        "gachibowli", "financial district", "nanakramguda", "gachibowli stadium",
        "hitec city", "hitech city", "gowlidoddy",
    )
    for element in elements:
        tags = element.get("tags", {})
        name = _name(tags)
        if not name:
            continue
        is_mapped_area = any(area in name.lower() for area in mapped_areas)
        if not is_mapped_area and not any(k in tags for k in (
            "building", "office", "amenity", "tourism", "leisure", "shop"
        )):
            continue
        if element["type"] == "node":
            point = Point(*_game_xy(float(element["lon"]), float(element["lat"])))
        else:
            polys = list(_polygons_for(element))
            if polys:
                point = max(polys, key=lambda p: p.area).centroid
            else:
                coords = _way_coords(element)
                if not coords:
                    continue
                game_coords = [_game_xy(lon, lat) for lon, lat in coords]
                point = LineString(game_coords).centroid if len(game_coords) > 1 else Point(game_coords[0])
        if not core.covers(point):
            continue
        dedupe = (name.casefold(), round(point.x / 16), round(point.y / 16))
        if dedupe in seen:
            continue
        seen.add(dedupe)
        utm_e, utm_n = OX + point.x, OY - point.y
        lon, lat = TO_WGS.transform(utm_e, utm_n)
        height = _tag_height(tags) or 0.0
        props = {k: str(tags[k]) for k in (
            "building", "building:levels", "height", "amenity", "office", "tourism",
            "leisure", "shop", "addr:suburb", "addr:street",
        ) if k in tags}
        places.append({
            "osm_id": f"{element['type']}/{element['id']}",
            "landmark_key": _special_key(name),
            "name": name,
            "tags": props,
            "height_m": round(height, 1),
            "wgs84": {"lat": round(lat, 7), "lon": round(lon, 7)},
            "game": {"x": round(point.x, 2), "y": round(height, 1), "z": round(point.y, 2)},
            "label": True,
        })
    return places


def main() -> None:
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Missing OSM extract: {RAW_FILE}. Run download_gachibowli_osm.py first.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(RAW_FILE.read_text(encoding="utf-8"))
    elements = data.get("elements", [])
    nodes = {
        int(e["id"]): (float(e["lon"]), float(e["lat"]))
        for e in elements if e["type"] == "node" and "lon" in e and "lat" in e
    }
    core = Point(0.0, 0.0).buffer(RADIUS_M)
    road_shapes, sidewalk_shapes, green_shapes, water_shapes = [], [], [], []
    segments, graph_nodes, adjacency = [], {}, {}
    buildings = []
    tree_points = []

    for e in elements:
        tags = e.get("tags", {})
        if e["type"] == "node" and tags.get("natural") == "tree":
            gp = _game_xy(float(e["lon"]), float(e["lat"]))
            if math.hypot(*gp) < RADIUS_M:
                tree_points.append(gp)
        if e["type"] == "way" and tags.get("building"):
            for poly in _polygons_for(e):
                if poly.centroid.distance(Point(0, 0)) <= RADIUS_M:
                    buildings.append({"geom": poly, "tags": tags})
        if e["type"] == "relation" and tags.get("building"):
            for poly in _polygons_for(e):
                if poly.centroid.distance(Point(0, 0)) <= RADIUS_M:
                    buildings.append({"geom": poly, "tags": tags})
        if e["type"] not in ("way", "relation"):
            continue

        if tags.get("natural") in ("water", "wood", "scrub") or tags.get("landuse") in (
            "grass", "forest", "meadow", "recreation_ground", "village_green", "allotments",
            "reservoir", "basin", "water",
        ) or tags.get("leisure") in ("park", "garden", "golf_course", "playground"):
            for poly in _polygons_for(e):
                if poly.area > 5.0 and poly.centroid.distance(Point(0, 0)) <= RADIUS_M:
                    (water_shapes if tags.get("natural") == "water" or tags.get("landuse") in ("reservoir", "basin") else green_shapes).append(poly.intersection(core))
        if tags.get("natural") == "water" or tags.get("landuse") in ("reservoir", "basin", "water") or tags.get("waterway") in ("river", "stream", "canal", "drain"):
            coords = _way_coords(e)
            if len(coords) >= 2:
                line = LineString([_game_xy(lon, lat) for lon, lat in coords])
                if line.centroid.distance(Point(0, 0)) < RADIUS_M:
                    water_shapes.append(line.buffer(2.0, cap_style=1))
        if e["type"] != "way" or "highway" not in tags:
            continue

        refs = e.get("nodes", [])
        coords = e.get("geometry", [])
        if len(coords) < 2:
            continue
        pts = [_game_xy(float(p["lon"]), float(p["lat"])) for p in coords]
        line = LineString(pts)
        if line.centroid.distance(Point(0, 0)) > RADIUS_M + 100.0:
            continue
        hw = str(tags["highway"])
        width = ROAD_WIDTHS.get(hw, 3.0)
        try:
            tagged_width = float(re.match(r"\s*(\d+(?:\.\d+)?)", str(tags.get("width", ""))).group(1))
            if 1.2 <= tagged_width <= 50.0:
                width = tagged_width
        except AttributeError:
            pass
        buf = line.buffer(width * 0.5, cap_style="round", join_style="round", quad_segs=4)
        if hw in DRIVABLE_HW:
            road_shapes.append(buf.intersection(core))
            if hw in ("trunk", "primary", "secondary", "tertiary"):
                sidewalk_shapes.append(line.buffer(width * 0.5 + 2.5).intersection(core))
        else:
            sidewalk_shapes.append(buf.intersection(core))

        if hw not in DRIVABLE_HW:
            continue
        oneway = str(tags.get("oneway", "")).lower()
        direction = 1 if oneway in ("yes", "1", "true") or tags.get("junction") == "roundabout" else (-1 if oneway == "-1" else 0)
        name = _name(tags)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if math.hypot((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5) > RADIUS_M:
                continue
            na = str(refs[i]) if len(refs) == len(pts) else f"g:{a[0]:.1f}:{a[1]:.1f}"
            nb = str(refs[i + 1]) if len(refs) == len(pts) else f"g:{b[0]:.1f}:{b[1]:.1f}"
            graph_nodes[na], graph_nodes[nb] = [round(a[0], 2), round(a[1], 2)], [round(b[0], 2), round(b[1], 2)]
            segment = {
                "ax": round(a[0], 2), "az": round(a[1], 2),
                "bx": round(b[0], 2), "bz": round(b[1], 2),
                "half_w": round(width * 0.5, 2), "hw": hw, "oneway": direction, "name": name,
            }
            segments.append(segment)
            edge = {"len": round(math.dist(a, b), 2), "hw": hw, "width": width, "osm_id": f"way/{e['id']}"}
            adjacency.setdefault(na, [])
            adjacency.setdefault(nb, [])
            if direction >= 0:
                adjacency[na].append({"to": nb, **edge})
            if direction <= 0:
                adjacency[nb].append({"to": na, **edge})

    road_union = unary_union([g for g in road_shapes if not g.is_empty]).buffer(0) if road_shapes else Polygon()
    sidewalk_union = unary_union([g for g in sidewalk_shapes if not g.is_empty]).buffer(0) if sidewalk_shapes else Polygon()
    sidewalk_union = sidewalk_union.difference(road_union).buffer(0)
    print(f"[GIS] Unioned {len(segments):,} road segments and {len(buildings):,} building footprints")

    road_mesh = _mesh_for_area(road_union, 0.06, [112, 114, 120, 255], "Gachibowli roads")
    road_mesh.export(OUT_DIR / "roads_asphalt.glb")
    walk_mesh = _mesh_for_area(sidewalk_union, 0.16, [204, 198, 188, 255], "Sidewalks")
    walk_mesh.export(OUT_DIR / "sidewalks_plaza.glb")
    green_union = unary_union([g for g in green_shapes if not g.is_empty]).buffer(0) if green_shapes else Polygon()
    green_mesh = _mesh_for_area(green_union, 0.025, [93, 139, 86, 255], "Parks and green space")
    green_mesh.export(OUT_DIR / "parks_green.glb")
    water_union = unary_union([g for g in water_shapes if not g.is_empty]).buffer(0) if water_shapes else Polygon()
    water_mesh = _mesh_for_area(water_union, 0.04, [80, 155, 190, 255], "Water features")
    water_mesh.export(OUT_DIR / "water_features.glb")

    landmark_data = _place_data(elements)
    building_count, bldg_union = _mesh_for_buildings(buildings, road_union)

    trunks, foliage = [], []
    for x, z in tree_points[:2400]:
        p = Point(x, z)
        if road_union.contains(p.buffer(1.0)) or bldg_union.contains(p.buffer(0.8)):
            continue
        trunk = trimesh.creation.cylinder(radius=0.18, height=3.3, sections=6)
        trunk.apply_transform(trimesh.transformations.rotation_matrix(math.pi * 0.5, [1, 0, 0]))
        trunk.apply_translation([x, 1.65, z])
        canopy = trimesh.creation.icosphere(subdivisions=1, radius=2.0)
        canopy.apply_translation([x, 4.2, z])
        trunks.append(trunk)
        foliage.append(canopy)
    tree_scene = trimesh.Scene()
    if trunks:
        trunk_mesh = trimesh.util.concatenate(trunks)
        trunk_mesh.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(
                name="Tree bark", baseColorFactor=[96, 74, 56, 255], roughnessFactor=0.95
            )
        )
        foliage_mesh = trimesh.util.concatenate(foliage)
        foliage_mesh.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(
                name="Tree canopy", baseColorFactor=[73, 128, 69, 255], roughnessFactor=0.82
            )
        )
        tree_scene.add_geometry(trunk_mesh, node_name="trunks")
        tree_scene.add_geometry(foliage_mesh, node_name="canopy")
    tree_scene.export(OUT_DIR / "trees_morning.glb")

    nav = {
        "drivable_segments": segments,
        "nav_graph": {"nodes": graph_nodes, "adj": adjacency},
        "landmarks": landmark_data,
        "stats": {
            "buildings": building_count, "named_places": len(landmark_data),
            "roads": len(segments), "trees": len(trunks),
        },
        "map": {"name": "Gachibowli and Financial District", "radius_m": RADIUS_M},
    }
    (OUT_DIR / "city_v2_nav.json").write_text(json.dumps(nav), encoding="utf-8")
    META_FILE.write_text(json.dumps({
        "source_crs": "EPSG:4326",
        "metric_crs": "EPSG:32644",
        "utm_zone": 44,
        "hemisphere": "north",
        "origin_name": "Gachibowli and Financial District map center",
        "origin_osm_id": "",
        "origin_wgs84": {"lon": ORIGIN_LON, "lat": ORIGIN_LAT},
        "origin_utm44n": {"easting": OX, "northing": OY},
        "axes": {
            "+X": "East (metres)",
            "+Y": "Up (metres)",
            "+Z": "South (metres, so -Z is North)",
        },
        "formulas": {
            "game_x": "easting - origin_easting",
            "game_z": "-(northing - origin_northing)",
            "easting": "game_x + origin_easting",
            "northing": "-game_z + origin_northing",
        },
        "source": "OpenStreetMap contributors (ODbL 1.0)",
    }, indent=2), encoding="utf-8")
    print(f"[OK] {building_count:,} buildings, {len(landmark_data):,} named places, "
          f"{len(segments):,} road segments, {len(trunks):,} mapped trees")


if __name__ == "__main__":
    main()
