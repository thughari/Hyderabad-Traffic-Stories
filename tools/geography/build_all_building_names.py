"""
build_all_building_names.py
Spacially joins ALL THREE real open-data sources onto our 6,554 Gachibowli building footprints:
  1. Direct Overture/OSM building `name` / `addr:housename`
  2. Fresh Overpass API `gachibowli_osm_named_pois.json` (813 named nodes/ways/relations)
  3. Overture Maps 2026-12-16.0 `gachibowli_overture_places.geojson` (4,536 real places!)

Outputs:
  - assets/models/gachibowli_v2/building_nameplates.json      (120 Hero corporate/campus/retail plaques)
  - assets/textures/gachibowli/nameplates_atlas.png           (2048x2880 crisp bold atlas for the 120 Heroes)
  - assets/models/gachibowli_v2/building_nameplates_all.json  (ALL ~1,500-2,000+ real named buildings for streaming!)
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[2]
RAW_OV = ROOT / "assets" / "geographic" / "raw" / "gachibowli_overture_buildings.geojson"
RAW_PLACES = ROOT / "assets" / "geographic" / "raw" / "gachibowli_overture_places.geojson"
RAW_OSM_POIS = ROOT / "assets" / "geographic" / "raw" / "gachibowli_osm_named_pois.json"
OUT_DIR = ROOT / "assets" / "models" / "gachibowli_v2"
TEX_DIR = ROOT / "assets" / "textures" / "gachibowli"

TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True)
OX, OY = TO_UTM.transform(78.3645, 17.4395)
CORE_RADIUS = 1550.0


def w2g(lon: float, lat: float):
    x, y = TO_UTM.transform(lon, lat)
    return (x - OX, -(y - OY))


def clean_name(nm: str) -> str:
    s = " ".join(str(nm or "").strip().split())
    if len(s) < 2:
        return ""
    sl = s.lower()
    if sl in ("yes", "building", "house", "block", "apartment", "apartments", "office", "shop", "gate", "atm", "parking", "bus stop", "toilet", "temple", "park"):
        return ""
    if sl in ("dlf", "ikea", "hsbc", "tcs", "isb", "ibm", "kfc", "hdfc", "icici", "sbi", "dmart", "pvr", "bhel"):
        return sl.upper()
    # Shorten overly verbose legal suffixes while keeping real name crystal clear
    for tail in (" Private Limited", " Pvt. Ltd.", " Pvt Ltd", " India Private", " Limited", " LLP"):
        if s.endswith(tail) and len(s) > len(tail) + 6:
            s = s[:-len(tail)].strip()
    return s[:30]


def classify_cat(name: str, raw_cat: str) -> str:
    nl = (name + " " + raw_cat).lower()
    if any(k in nl for k in ("deloitte", "microsoft", "tcs", "hsbc", "dlf", "cyber", "skyview", "virtusa", "nexiilabs", "platina", "twitza", "galaxy", "atrium", "terminus", "vasavi", "softsol", "infosys", "wipro", "oracle", "google", "amazon", "apple", "accenture", "capgemini", "tech", "software", "it ", "solutions", "systems", "labs")):
        return "it"
    if any(k in nl for k in ("iiit", "isb", "school", "college", "university", "library", "academy", "education", "institute", "vidya")):
        return "campus"
    if any(k in nl for k in ("ikea", "mall", "market", "plaza", "hotel", "radisson", "biryani", "cafe", "bistro", "restaurant", "barbecue", "bakery", "coffee", "tea", "chai", "pizza", "burger", "supermarket", "mart", "store", "shop", "salon", "spa", "inn", "resort", "sweet")):
        return "retail"
    if any(k in nl for k in ("police", "hospital", "clinic", "diagnostic", "pharmacy", "commissioner", "bank", "post", "govt", "government", "temple", "mosque", "masjid", "church")):
        return "civic"
    return "res"


def _load_bold_font(size: int):
    for fp in [
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
        r"C:\Windows\Fonts\verdanab.ttf",
    ]:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def main():
    ov = json.loads(RAW_OV.read_text(encoding="utf-8"))
    osm_pois = json.loads(RAW_OSM_POIS.read_text(encoding="utf-8"))
    places = json.loads(RAW_PLACES.read_text(encoding="utf-8"))

    # 1. Load all real Overture building footprints in 1550m core
    blds = []
    polys = []
    for feat in ov.get("features", []):
        geom = feat.get("geometry", {})
        if geom.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        ext = geom["coordinates"][0] if geom["type"] == "Polygon" else geom["coordinates"][0][0]
        if len(ext) < 4:
            continue
        p = Polygon([w2g(c[0], c[1]) for c in ext]).buffer(0)
        if p.is_empty or p.area < 25.0 or p.centroid.distance(Point(0, 0)) > CORE_RADIUS:
            continue
        props = feat.get("properties", {})
        src_h = props.get("height")
        src_fl = props.get("num_floors")
        if src_h and isinstance(src_h, (int, float)) and 3.5 <= src_h <= 180.0:
            h = float(src_h)
        elif src_fl and isinstance(src_fl, (int, float)) and 1 <= src_fl <= 50:
            h = float(src_fl) * 3.85
        elif p.area >= 1400:
            h = 42.0
        elif p.area >= 450:
            h = 26.0
        else:
            h = 14.0

        direct_nm = clean_name(props.get("name") or "")
        blds.append({
            "x": round(p.centroid.x, 2),
            "z": round(p.centroid.y, 2),
            "h": round(h, 1),
            "area": round(p.area, 1),
            "name": direct_nm,
            "src": "building" if direct_nm else "",
            "score": 100.0 if direct_nm else 0.0,
            "cat": classify_cat(direct_nm, "") if direct_nm else "res",
        })
        polys.append(p)

    tree = STRtree(polys)
    direct_cnt = sum(1 for b in blds if b["name"])

    # 2. Spatially join all 813 fresh OSM named POIs / buildings / relations!
    osm_joined = 0
    for e in osm_pois.get("elements", []):
        t = e.get("tags", {})
        raw_nm = t.get("name") or t.get("addr:housename") or t.get("brand") or ""
        nm = clean_name(raw_nm)
        if not nm:
            continue
        if "lat" in e and "lon" in e:
            gx, gz = w2g(e["lon"], e["lat"])
        elif "center" in e:
            gx, gz = w2g(e["center"]["lon"], e["center"]["lat"])
        else:
            continue
        pt = Point(gx, gz)
        if pt.distance(Point(0, 0)) > CORE_RADIUS + 20:
            continue
        hits = tree.query(pt, predicate="intersects")
        if len(hits) == 0:
            hits = tree.query(pt.buffer(9.0), predicate="intersects")
        if len(hits) == 0:
            continue
        # Pick smallest enclosing building (avoids attaching a tiny cafe to a massive campus block if a shop building exists)
        best_idx = min((int(h) for h in hits), key=lambda idx: polys[idx].area)
        raw_cat = " ".join(str(t.get(k, "")) for k in ("amenity", "office", "shop", "tourism", "building"))
        sc = 82.0 if ("building" in t or "office" in t or "amenity" in t) else 72.0
        if sc > blds[best_idx]["score"]:
            if not blds[best_idx]["name"]:
                osm_joined += 1
            blds[best_idx]["name"] = nm
            blds[best_idx]["src"] = "osm_poi"
            blds[best_idx]["score"] = sc
            blds[best_idx]["cat"] = classify_cat(nm, raw_cat)

    # 3. Spatially join ALL 4,536 real Overture Maps 2026-12-16.0 places!
    ov_places_joined = 0
    for feat in places.get("features", []):
        props = feat.get("properties", {})
        nm = clean_name(props.get("name") or "")
        if not nm:
            continue
        conf = float(props.get("confidence") or 0.0)
        if conf < 0.28:
            continue
        lon, lat = feat["geometry"]["coordinates"]
        gx, gz = w2g(lon, lat)
        pt = Point(gx, gz)
        if pt.distance(Point(0, 0)) > CORE_RADIUS + 20:
            continue
        hits = tree.query(pt, predicate="intersects")
        if len(hits) == 0:
            hits = tree.query(pt.buffer(11.0), predicate="intersects")
        if len(hits) == 0:
            continue
        best_idx = min((int(h) for h in hits), key=lambda idx: polys[idx].area)
        # Prefer higher confidence places on unnamed buildings, never overwrite direct building tags!
        sc = 30.0 + conf * 40.0
        if sc > blds[best_idx]["score"]:
            if not blds[best_idx]["name"]:
                ov_places_joined += 1
            blds[best_idx]["name"] = nm
            blds[best_idx]["src"] = "overture_place"
            blds[best_idx]["score"] = sc
            blds[best_idx]["cat"] = classify_cat(nm, props.get("category", ""))

    # 4. Collect named buildings + unmatched POIs that sit in dense clusters (only keep real buildings!)
    named = [b for b in blds if b["name"]]
    total = len(blds)
    print(f"[DATA AUDIT] Total Gachibowli buildings in 1.55km core: {total}")
    print(f"  - Direct building name tags:      {direct_cnt}")
    print(f"  - Newly matched via OSM POIs:     +{osm_joined}")
    print(f"  - Newly matched via Overture:     +{ov_places_joined}")
    print(f"  => TOTAL REAL NAMED BUILDINGS:    {len(named)} / {total} ({100.0*len(named)/max(1,total):.1f}%)")

    # Save ALL real named buildings for proximity streaming in Godot!
    all_out = []
    for b in named:
        all_out.append({
            "name": b["name"],
            "x": b["x"],
            "z": b["z"],
            "h": b["h"],
            "cat": b["cat"],
            "area": b["area"],
            "src": b["src"],
        })
    all_path = OUT_DIR / "building_nameplates_all.json"
    all_path.write_text(json.dumps(all_out, separators=(",", ":")), encoding="utf-8")
    print(f"[STREAMING JSON] Saved {len(all_out)} real building names -> {all_path.name} ({all_path.stat().st_size:,} B)")

    # 5. Select Top 120 Hero Corporate / Campus / Retail / Landmark plaques for permanent skyline atlas!
    ranked = sorted(named, key=lambda r: (-(r["area"] * 0.42 + r["h"] * 125.0 + (2600.0 if r["src"] == "building" else 0.0))))
    heroes = []
    for c in ranked:
        if any(math.hypot(c["x"] - k["x"], c["z"] - k["z"]) < 42.0 for k in heroes):
            continue
        heroes.append({
            "name": c["name"][:26],
            "x": c["x"], "z": c["z"], "h": c["h"],
            "area": c["area"], "cat": c["cat"],
        })
        if len(heroes) >= 120:
            break

    # Bake ONE crisp 2048 x 2880 texture atlas (4 cols x 30 rows of 512 x 96)!
    COLS, ROWS = 4, 30
    CELL_W, CELL_H = 512, 96
    atlas = Image.new("RGBA", (COLS * CELL_W, ROWS * CELL_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(atlas)

    cat_theme = {
        "it":     ((10, 22, 42, 244),  (56, 189, 248, 255), (245, 251, 255, 255)),
        "campus": ((34, 22, 14, 244),  (245, 158, 11, 255), (255, 245, 226, 255)),
        "retail": ((26, 20, 12, 244),  (250, 204, 21, 255), (255, 232, 120, 255)),
        "civic":  ((10, 32, 22, 244),  (52, 211, 153, 255), (225, 255, 240, 255)),
        "res":    ((18, 24, 34, 240),  (203, 213, 225, 255), (248, 250, 252, 255)),
    }
    for i, item in enumerate(heroes):
        col, row = i % COLS, i // COLS
        x0, y0 = col * CELL_W, row * CELL_H
        rx0, ry0, rx1, ry1 = x0 + 6, y0 + 6, x0 + CELL_W - 6, y0 + CELL_H - 6
        nl = item["name"].lower()
        if nl == "ikea":
            bg, border, fg = (0, 81, 186, 252), (255, 218, 26, 255), (255, 218, 26, 255)
        elif "deloitte" in nl:
            bg, border, fg = (13, 18, 28, 250), (134, 188, 37, 255), (255, 255, 255, 255)
        elif nl == "hsbc":
            bg, border, fg = (20, 20, 26, 250), (219, 0, 17, 255), (255, 255, 255, 255)
        else:
            bg, border, fg = cat_theme.get(item["cat"], cat_theme["res"])
        draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=16, fill=bg, outline=border, width=5)
        draw.rounded_rectangle([rx0 + 6, ry0 + 14, rx0 + 18, ry1 - 14], radius=6, fill=border)

        txt = item["name"]
        fsize = 44 if len(txt) <= 12 else (38 if len(txt) <= 18 else (32 if len(txt) <= 22 else 28))
        font = _load_bold_font(fsize)
        bbox = draw.textbbox((0, 0), txt, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        while tw > (CELL_W - 64) and fsize > 20:
            fsize -= 2
            font = _load_bold_font(fsize)
            bbox = draw.textbbox((0, 0), txt, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = x0 + 20 + (CELL_W - 34 - tw) * 0.5
        ty = y0 + (CELL_H - th) * 0.5 - bbox[1]
        draw.text((tx + 2, ty + 2), txt, font=font, fill=(0, 0, 0, 200))
        draw.text((tx, ty), txt, font=font, fill=fg)
        item["region"] = [x0, y0, CELL_W, CELL_H]

    atlas_path = TEX_DIR / "nameplates_atlas.png"
    atlas.save(atlas_path)
    (OUT_DIR / "building_nameplates.json").write_text(json.dumps(heroes, indent=2), encoding="utf-8")
    print(f"[HERO ATLAS] Saved {len(heroes)} skyline plaques -> {atlas_path.name} ({atlas.size}, {atlas_path.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
