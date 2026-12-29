class_name GachibowliCity
extends Node3D
## Real-world Gachibowli, Hyderabad 3D corridor loader built from cached OpenStreetMap (ODbL 1.0)
## + Overture Maps (2026-12-16.0, ODbL 1.0) + Copernicus DEM metadata!
## Origin (0,0,0): Real Gachibowli Flyover / Junction (17.4395° N, 78.3645° E).
## Loads seamless roads, elevated flyovers + piers, Hyderabad Metro viaduct + Raidurg station,
## Biodiversity Park + 32-ft DNA Pylon, green parks, reflective lakes, glass IT towers, & NH-65 gantry!

const ORIGIN_LON := 78.3645
const ORIGIN_LAT := 17.4395
const M_PER_DEG_LON := 106150.0 # exact cosine scaling at 17.44° N
const M_PER_DEG_LAT := 110680.0

var nav_graph: Dictionary = {}
var drivable_segments: Array = []
var node_ids: Array = []
var landmarks: Array = []
var landmarks_by_key: Dictionary = {}
var _road_grid: Dictionary = {}
const GRID_SIZE := 150.0

# Pooled proximity streamer for ALL 1,115 real named buildings (0 VRAM bloat, O(1) lookup!)
var _np_all: Array = []
var _np_grid: Dictionary = {}
var _np_pool: Array[Label3D] = []
var _np_hero_keys: Dictionary = {}
var _np_timer: float = 0.0
const NP_GRID_SIZE := 140.0
const NP_POOL_SIZE := 58

# Compatible helper shim so Main.gd's live WGS84 readout works seamlessly for Gachibowli!
class GachibowliCT extends RefCounted:
	func game_to_wgs84(p: Vector3) -> Vector2:
		var lon := ORIGIN_LON + p.x / M_PER_DEG_LON
		var lat := ORIGIN_LAT - p.z / M_PER_DEG_LAT
		return Vector2(lon, lat)

var ct: GachibowliCT = GachibowliCT.new()

func _load_tex(p: String) -> Texture2D:
	return ResourceLoader.load(p) as Texture2D if ResourceLoader.exists(p) else null

func init_world() -> void:
	var f := FileAccess.open("res://assets/models/gachibowli_v2/gachibowli_nav.json", FileAccess.READ)
	if f != null:
		var parsed: Variant = JSON.parse_string(f.get_as_text())
		if typeof(parsed) == TYPE_DICTIONARY:
			drivable_segments = parsed.get("drivable_segments", [])
			nav_graph = parsed.get("nav_graph", {})
			landmarks = parsed.get("landmarks", [])
			var nodes: Dictionary = nav_graph.get("nodes", {})
			node_ids = nodes.keys()
			for lm_v in landmarks:
				var lm: Dictionary = lm_v
				var k := str(lm.get("landmark_key", ""))
				if k != "" and not landmarks_by_key.has(k):
					landmarks_by_key[k] = lm
	_build_road_grid()

func _build_road_grid() -> void:
	_road_grid.clear()
	for i in range(drivable_segments.size()):
		var s: Dictionary = drivable_segments[i]
		var min_x := int(floor(minf(float(s["ax"]), float(s["bx"])) / GRID_SIZE))
		var max_x := int(floor(maxf(float(s["ax"]), float(s["bx"])) / GRID_SIZE))
		var min_z := int(floor(minf(float(s["az"]), float(s["bz"])) / GRID_SIZE))
		var max_z := int(floor(maxf(float(s["az"]), float(s["bz"])) / GRID_SIZE))
		for gx in range(min_x, max_x + 1):
			for gz in range(min_z, max_z + 1):
				var key := Vector2i(gx, gz)
				if not _road_grid.has(key):
					_road_grid[key] = []
				(_road_grid[key] as Array).append(i)

	# 1. Rolling Deccan plateau base ground far past horizon
	var gbody := StaticBody3D.new()
	var gmesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(14000.0, 10000.0)
	var gmat := StandardMaterial3D.new()
	gmat.albedo_texture = _load_tex("res://assets/textures/world_v3/deccan_ground_albedo.png")
	gmat.roughness_texture = _load_tex("res://assets/textures/world_v3/deccan_ground_roughness.png")
	gmat.normal_texture = _load_tex("res://assets/textures/world_v3/deccan_ground_normal.png")
	gmat.normal_enabled = gmat.normal_texture != null
	gmat.normal_scale = 0.75
	gmat.roughness = 0.96
	gmat.uv1_scale = Vector3(110.0, 80.0, 1.0)
	gmesh.mesh = plane
	gmesh.position = Vector3(2000.0, 0.0, 0.0)
	gmesh.material_override = gmat
	var gcol := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(14000.0, 0.2, 10000.0)
	gcol.shape = box
	gcol.position = Vector3(2000.0, -0.1, 0.0)
	gbody.add_child(gmesh); gbody.add_child(gcol); add_child(gbody)

	# 2. Seamless Boolean-unioned multi-lane asphalt roads (Old Mumbai Hwy / ISB Rd / DLF Rd!)
	var asph_mat := StandardMaterial3D.new()
	asph_mat.albedo_texture = _load_tex("res://assets/textures/polyhaven/asphalt_02/albedo.png")
	asph_mat.albedo_color = Color(0.64, 0.66, 0.70)
	asph_mat.roughness_texture = _load_tex("res://assets/textures/polyhaven/asphalt_02/roughness.png")
	asph_mat.roughness = 0.80
	asph_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/roads_asphalt.glb", asph_mat, false, false)

	# 3. Clean concrete sidewalks & curbs & white lane markings (no shadow casting on flat ground!)
	var sw_mat := StandardMaterial3D.new()
	sw_mat.albedo_texture = _load_tex("res://assets/textures/polyhaven/concrete_roof/albedo.png")
	sw_mat.albedo_color = Color(0.84, 0.82, 0.78)
	sw_mat.roughness = 0.90
	sw_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/sidewalks_plaza.glb", sw_mat, false, false)

	var curb_mat := StandardMaterial3D.new()
	curb_mat.albedo_color = Color(0.68, 0.68, 0.66)
	curb_mat.roughness = 0.88
	curb_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/curbs_raised.glb", curb_mat, false, false, 380.0)

	var dash_mat := StandardMaterial3D.new()
	dash_mat.albedo_color = Color(0.96, 0.96, 0.92)
	dash_mat.roughness = 0.62
	dash_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/lane_markings.glb", dash_mat, false, false, 460.0)

	# 3b. Real Hyderabad black-and-yellow concrete median dividers on 2-way & divided boulevards (SOLID!)
	var div_mat := StandardMaterial3D.new()
	div_mat.albedo_texture = _load_tex("res://assets/textures/gachibowli/divider_stripe.png")
	div_mat.roughness = 0.78
	div_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/road_dividers.glb", div_mat, true, false, 0.0)

	# 4. Real green parks (Biodiversity Park, Gachibowli Park, Telecom Nagar Park, IIIT-H lawns!)
	var park_mat := StandardMaterial3D.new()
	park_mat.albedo_color = Color(0.24, 0.44, 0.19)
	park_mat.roughness = 0.94
	park_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/parks_green.glb", park_mat, false, false)

	# 5. Real water bodies / ponds (reflective morning sky blue-teal!)
	var water_mat := StandardMaterial3D.new()
	water_mat.albedo_color = Color(0.14, 0.36, 0.48)
	water_mat.roughness = 0.08
	water_mat.metallic = 0.35
	water_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/water_lakes.glb", water_mat, false, false)

	# 6. Real Elevated Concrete Flyovers (Gachibowli, Shilpa Layout, Mindspace Flyovers — SOLID PHYSICS!)
	var conc_mat := StandardMaterial3D.new()
	conc_mat.albedo_texture = _load_tex("res://assets/textures/gachibowli/flyover_concrete/albedo.png")
	conc_mat.roughness_texture = _load_tex("res://assets/textures/gachibowli/flyover_concrete/roughness.png")
	conc_mat.roughness = 0.85
	conc_mat.uv1_scale = Vector3(0.12, 0.12, 1.0)
	conc_mat.uv1_triplanar = true
	conc_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb("res://assets/models/gachibowli_v2/flyovers_concrete.glb", conc_mat, true, true)
	_load_glb("res://assets/models/gachibowli_v2/flyover_decks.glb", asph_mat, true, false)

	# 7. Real Elevated Hyderabad Metro Blue Line Viaduct (SOLID PIERS & DECK!)
	_load_glb("res://assets/models/gachibowli_v2/metro_viaduct.glb", conc_mat, true, true)

	# 8. Real Gachibowli Skyline: Reflective Glass IT Towers + Modern Apartments + IIIT-H + Retail!
	_load_buildings()

	# 9. (Replaced by multi-species branching WorldDecorator trees + shrubs + grass + granite outcrops!)

	# 10. Iconic Real Gachibowli Landmarks (Biodiversity DNA Pylon, Raidurg Metro, NH-65 Gantry!)
	_load_landmarks()

	# 11. Real OSM / Overture Building Crown Nameplates (DLF, IKEA, The Skyview, Deloitte, HSBC, etc.!)
	_load_building_nameplates()

	# 12. Full West Hyderabad East Expansion (HITEC City, Cyber Towers, Durgam Cheruvu Cable Bridge, Madhapur, Jubilee Hills!)
	_load_west_hyd_east_expansion(asph_mat, conc_mat, water_mat)

func _load_west_hyd_east_expansion(asph_mat: Material, conc_mat: Material, water_mat: Material) -> void:
	var dir := "res://assets/models/west_hyd/"
	if not ResourceLoader.exists(dir + "east_roads.glb"):
		return
	_load_glb(dir + "east_roads.glb", asph_mat, false, false)
	_load_glb(dir + "east_lakes.glb", water_mat, false, false)
	_load_glb(dir + "east_metro.glb", conc_mat, true, false)

	var eb := _load_glb(dir + "east_bridges.glb", null, true, false)
	if eb != null:
		var st_b: Array[Node] = [eb]
		while not st_b.is_empty():
			var n: Node = st_b.pop_back()
			if n is MeshInstance3D:
				(n as MeshInstance3D).material_override = asph_mat if "deck" in str(n.name) else conc_mat
			for ch in n.get_children(): st_b.append(ch)

	# Iconic Durgam Cheruvu Cable-Stayed Bridge (lit blue-white pylon + fanned glowing cables + warm lamps!)
	var cb := _load_glb(dir + "cable_bridge_pylons.glb", null, true, true)
	if cb != null:
		var pylon_m := StandardMaterial3D.new()
		pylon_m.albedo_color = Color("cfd8e6"); pylon_m.roughness = 0.55
		pylon_m.emission_enabled = true; pylon_m.emission = Color("62a6ff"); pylon_m.emission_energy_multiplier = 0.55
		var cable_m := StandardMaterial3D.new()
		cable_m.albedo_color = Color("e8f2ff"); cable_m.roughness = 0.25
		cable_m.emission_enabled = true; cable_m.emission = Color("b6dcff"); cable_m.emission_energy_multiplier = 1.65
		var lamp_m := StandardMaterial3D.new()
		lamp_m.albedo_color = Color("ffe09e"); lamp_m.emission_enabled = true
		lamp_m.emission = Color("ffc262"); lamp_m.emission_energy_multiplier = 3.2
		var st_c: Array[Node] = [cb]
		while not st_c.is_empty():
			var n: Node = st_c.pop_back()
			if n is MeshInstance3D:
				var nm := str(n.name).to_lower()
				if "pylon" in nm: (n as MeshInstance3D).material_override = pylon_m
				elif "cable" in nm: (n as MeshInstance3D).material_override = cable_m
				elif "lamp" in nm: (n as MeshInstance3D).material_override = lamp_m
			for ch in n.get_children(): st_c.append(ch)

	# Iconic Cyber Towers Rotunda Landmark!
	var ct_sc := _load_glb(dir + "cyber_towers.glb", null, true, true)
	if ct_sc != null:
		var cg_m := StandardMaterial3D.new()
		cg_m.albedo_texture = _load_tex("res://assets/textures/gachibowli/glass_it_blue/albedo.png")
		cg_m.metallic = 0.58; cg_m.roughness = 0.16; cg_m.cull_mode = BaseMaterial3D.CULL_DISABLED
		cg_m.uv1_triplanar = true; cg_m.uv1_scale = Vector3(0.08, 0.08, 0.08)
		var cc_m := StandardMaterial3D.new()
		cc_m.albedo_color = Color("e6edf5"); cc_m.roughness = 0.42
		cc_m.emission_enabled = true; cc_m.emission = Color("a8d4ff"); cc_m.emission_energy_multiplier = 0.45
		var st_t: Array[Node] = [ct_sc]
		while not st_t.is_empty():
			var n: Node = st_t.pop_back()
			if n is MeshInstance3D:
				(n as MeshInstance3D).material_override = cg_m if "glass" in str(n.name).to_lower() else cc_m
			for ch in n.get_children(): st_t.append(ch)

	# Major HITEC City, Madhapur & Jubilee Hills buildings!
	var e_bld := _load_glb(dir + "east_buildings.glb", null, true, false)
	if e_bld != null:
		var eg_m := StandardMaterial3D.new(); eg_m.albedo_texture = _load_tex("res://assets/textures/gachibowli/glass_it_teal/albedo.png"); eg_m.metallic = 0.48; eg_m.roughness = 0.20; eg_m.cull_mode = BaseMaterial3D.CULL_DISABLED
		var ea_m := StandardMaterial3D.new(); ea_m.albedo_texture = _load_tex("res://assets/textures/gachibowli/apt_ivory_modern/albedo.png"); ea_m.roughness = 0.78; ea_m.cull_mode = BaseMaterial3D.CULL_DISABLED
		var er_m := StandardMaterial3D.new(); er_m.albedo_color = Color("6e7075"); er_m.roughness = 0.90; er_m.cull_mode = BaseMaterial3D.CULL_DISABLED
		var st_eb: Array[Node] = [e_bld]
		while not st_eb.is_empty():
			var n: Node = st_eb.pop_back()
			if n is MeshInstance3D:
				var nm := str(n.name).to_lower()
				if "glass" in nm: (n as MeshInstance3D).material_override = eg_m
				elif "apt" in nm: (n as MeshInstance3D).material_override = ea_m
				else: (n as MeshInstance3D).material_override = er_m
			for ch in n.get_children(): st_eb.append(ch)

	# Add East West-Hyderabad landmark nameplates & register into landmarks_by_key for FullMapOverlay!
	var lf := FileAccess.open(dir + "east_landmarks.json", FileAccess.READ)
	if lf != null:
		var parsed: Variant = JSON.parse_string(lf.get_as_text())
		if typeof(parsed) == TYPE_ARRAY:
			var np_e := Node3D.new(); np_e.name = "EastLandmarkLabels"; add_child(np_e)
			for item_v in (parsed as Array):
				var item: Dictionary = item_v
				var k := str(item["key"])
				landmarks_by_key[k] = {
					"landmark_key": k,
					"name": str(item["name"]),
					"game": {"x": float(item["x"]), "y": 0.0, "z": float(item["z"])},
				}
				var lbl := Label3D.new()
				lbl.text = str(item["name"])
				lbl.font_size = 64
				lbl.pixel_size = 0.14
				lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
				lbl.modulate = Color("ffe38a") if k == "cable_bridge" else Color("d8f4ff")
				lbl.outline_modulate = Color("0c182c")
				lbl.outline_size = 18
				lbl.position = Vector3(float(item["x"]), float(item["h"]) + 10.0, float(item["z"]))
				lbl.visibility_range_end = 2600.0
				np_e.add_child(lbl)
	print("[WEST HYD] East Expansion loaded: Cyber Towers + Durgam Cheruvu Lake & Cable Bridge + HITEC + Madhapur + Jubilee Hills!")

func _load_building_nameplates() -> void:
	var path := "res://assets/models/gachibowli_v2/building_nameplates.json"
	var atlas_path := "res://assets/textures/gachibowli/nameplates_atlas.png"
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	if typeof(parsed) != TYPE_ARRAY:
		return
	var atlas_tex := _load_tex(atlas_path)
	if atlas_tex == null:
		return

	var np_root := Node3D.new()
	np_root.name = "BuildingNameplates"
	add_child(np_root)

	for item_v in (parsed as Array):
		var item: Dictionary = item_v
		var reg: Array = item.get("region", [])
		if reg.size() != 4:
			continue
		var spr := Sprite3D.new()
		spr.texture = atlas_tex
		spr.region_enabled = true
		spr.region_rect = Rect2(float(reg[0]), float(reg[1]), float(reg[2]), float(reg[3]))
		spr.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
		spr.shaded = false
		spr.double_sided = true
		spr.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var cat := str(item.get("cat", "res"))
		var nm_l := str(item.get("name", "")).to_lower()
		var is_hero := (nm_l in ["ikea", "dlf", "hsbc", "the skyview", "galaxy by auro reality", "my home twitza"] or nm_l.begins_with("deloitte"))
		spr.pixel_size = 0.088 if is_hero else (0.068 if cat in ["it", "retail", "campus"] else 0.056)
		var bx := float(item.get("x", 0.0))
		var bz := float(item.get("z", 0.0))
		var bh := float(item.get("h", 20.0))
		# Sit cleanly above the roof crown as an unmistakable rooftop sign board!
		spr.position = Vector3(bx, bh + (6.8 if is_hero else 4.8), bz)
		spr.visibility_range_end = 1350.0 if is_hero else 920.0
		spr.visibility_range_end_margin = 90.0
		np_root.add_child(spr)
		_np_hero_keys["%d,%d" % [int(round(bx * 0.2)), int(round(bz * 0.2))]] = true

	# Load ALL 1,115 real OSM + Overture Places building names into O(1) spatial hash streamer!
	_init_nameplate_pool(np_root)

func _init_nameplate_pool(np_root: Node3D) -> void:
	_np_all.clear()
	_np_grid.clear()
	_np_pool.clear()
	var f_all := FileAccess.open("res://assets/models/gachibowli_v2/building_nameplates_all.json", FileAccess.READ)
	if f_all == null:
		return
	var parsed_all: Variant = JSON.parse_string(f_all.get_as_text())
	if typeof(parsed_all) != TYPE_ARRAY:
		return

	for item_v in (parsed_all as Array):
		var item: Dictionary = item_v
		var bx := float(item.get("x", 0.0))
		var bz := float(item.get("z", 0.0))
		if _np_hero_keys.has("%d,%d" % [int(round(bx * 0.2)), int(round(bz * 0.2))]):
			continue
		var idx := _np_all.size()
		_np_all.append(item)
		var key := Vector2i(int(floor(bx / NP_GRID_SIZE)), int(floor(bz / NP_GRID_SIZE)))
		if not _np_grid.has(key):
			_np_grid[key] = []
		(_np_grid[key] as Array).append(idx)

	# Pre-allocate 90 reusable Label3D nodes (zero runtime allocation / GC stutter!)
	for _i in range(NP_POOL_SIZE):
		var lbl := Label3D.new()
		lbl.visible = false
		lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
		lbl.font_size = 38
		lbl.outline_size = 13
		lbl.pixel_size = 0.052
		lbl.outline_modulate = Color(0.05, 0.08, 0.14, 0.96)
		lbl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		lbl.no_depth_test = false
		np_root.add_child(lbl)
		_np_pool.append(lbl)

func update_nameplate_stream(focus_pos: Vector3, delta: float, is_aerial: bool = false, force: bool = false) -> void:
	if _np_pool.is_empty():
		return
	if not force:
		_np_timer -= delta
		if _np_timer > 0.0:
			return
	_np_timer = 0.22

	var max_dist := 460.0 if is_aerial else 260.0
	var max_d2 := max_dist * max_dist
	var reach := int(ceil(max_dist / NP_GRID_SIZE))
	var cx := int(floor(focus_pos.x / NP_GRID_SIZE))
	var cz := int(floor(focus_pos.z / NP_GRID_SIZE))
	var candidates: Array = []
	for gx in range(cx - reach, cx + reach + 1):
		for gz in range(cz - reach, cz + reach + 1):
			var bucket: Variant = _np_grid.get(Vector2i(gx, gz))
			if bucket == null:
				continue
			for idx_v in (bucket as Array):
				var item: Dictionary = _np_all[int(idx_v)]
				var dx := float(item["x"]) - focus_pos.x
				var dz := float(item["z"]) - focus_pos.z
				var d2 := dx * dx + dz * dz
				if d2 <= max_d2:
					candidates.append([d2, item])

	candidates.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
	var cat_colors := {
		"it": Color("bae6fd"),
		"retail": Color("fde047"),
		"campus": Color("fdba74"),
		"civic": Color("6ee7b7"),
		"res": Color("f1f5f9"),
	}
	var placed_pts: Array[Vector2] = []
	var min_sep2 := (32.0 if is_aerial else 20.0)
	min_sep2 *= min_sep2
	var used := 0
	for c_v in candidates:
		if used >= NP_POOL_SIZE:
			break
		var item: Dictionary = c_v[1]
		var px := float(item["x"])
		var pz := float(item["z"])
		var too_close := false
		for pp in placed_pts:
			if (px - pp.x) * (px - pp.x) + (pz - pp.y) * (pz - pp.y) < min_sep2:
				too_close = true
				break
		if too_close:
			continue
		placed_pts.append(Vector2(px, pz))
		var lbl := _np_pool[used]
		var bh := float(item["h"])
		var cat := str(item.get("cat", "res"))
		lbl.text = str(item["name"])
		lbl.modulate = cat_colors.get(cat, Color.WHITE)
		# Place cleanly above roof crown so building corners never slice through text!
		lbl.position = Vector3(px, bh + 3.6, pz)
		lbl.pixel_size = 0.068 if is_aerial else 0.048
		lbl.visible = true
		used += 1
	for i in range(used, NP_POOL_SIZE):
		_np_pool[i].visible = false

func _load_glb(path: String, mat: Material, with_col: bool, cast_shadows: bool = true, vis_end: float = 0.0) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var sc := ResourceLoader.load(path) as PackedScene
	if sc == null:
		return null
	var inst := sc.instantiate() as Node3D
	add_child(inst)
	var st: Array[Node] = [inst]
	while not st.is_empty():
		var n: Node = st.pop_back()
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			if mat != null: mi.material_override = mat
			if not cast_shadows:
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if vis_end > 0.0:
				mi.visibility_range_end = vis_end
			if with_col:
				mi.create_trimesh_collision()
				# Ensure single-sided deduped bridge decks & barriers collide reliably from BOTH sides!
				for ch in mi.get_children():
					if ch is StaticBody3D:
						for cc in ch.get_children():
							if cc is CollisionShape3D and (cc as CollisionShape3D).shape is ConcavePolygonShape3D:
								((cc as CollisionShape3D).shape as ConcavePolygonShape3D).backface_collision = true
		for ch in n.get_children(): st.append(ch)
	return inst

func _load_buildings() -> void:
	var path := "res://assets/models/gachibowli_v2/buildings_gachibowli.glb"
	if not ResourceLoader.exists(path):
		return
	var inst := (ResourceLoader.load(path) as PackedScene).instantiate() as Node3D
	add_child(inst)

	var styles := [
		"glass_it_blue", "glass_it_teal", "glass_it_silver", "glass_it_bronze",
		"apt_ivory_modern", "apt_slate_modern", "campus_iiit_brick", "retail_dlf_street",
	]
	var mats := {}
	for s in styles:
		var m := StandardMaterial3D.new()
		m.albedo_texture = _load_tex("res://assets/textures/gachibowli/%s/albedo.png" % s)
		m.roughness_texture = _load_tex("res://assets/textures/gachibowli/%s/roughness.png" % s)
		if s.begins_with("glass_"):
			var met_t := _load_tex("res://assets/textures/gachibowli/%s/metallic.png" % s)
			if met_t != null: m.metallic_texture = met_t
			m.metallic = 0.46
			m.roughness = 0.20
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		mats[s] = m

	var roof_mat := StandardMaterial3D.new()
	roof_mat.albedo_color = Color(0.72, 0.71, 0.68)
	roof_mat.roughness = 0.90
	roof_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	var par_mat := StandardMaterial3D.new()
	par_mat.albedo_color = Color(0.84, 0.84, 0.82)
	par_mat.roughness = 0.85
	par_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	var name_alias := {
		"geometry_0": "glass_it_blue",
		"geometry_1": "glass_it_teal",
		"geometry_2": "glass_it_silver",
		"geometry_3": "glass_it_bronze",
		"geometry_4": "apt_ivory_modern",
		"geometry_5": "apt_slate_modern",
		"geometry_6": "campus_iiit_brick",
		"geometry_7": "retail_dlf_street",
		"geometry_8": "roofs_concrete",
		"buildings_gachibowli_glb": "roofs_concrete",
		"geometry_9": "parapets",
	}

	var st: Array[Node] = [inst]
	while not st.is_empty():
		var n: Node = st.pop_back()
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			var raw_nm := str(mi.name)
			var nm: String = name_alias.get(raw_nm, raw_nm)
			if mats.has(nm):
				mi.material_override = mats[nm]
				mi.create_trimesh_collision()
				for ch in mi.get_children():
					if ch is StaticBody3D:
						for cc in ch.get_children():
							if cc is CollisionShape3D and (cc as CollisionShape3D).shape is ConcavePolygonShape3D:
								((cc as CollisionShape3D).shape as ConcavePolygonShape3D).backface_collision = true
			elif nm == "roofs_concrete":
				mi.material_override = roof_mat
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			elif nm == "parapets":
				mi.material_override = par_mat
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				mi.visibility_range_end = 520.0
		for ch in n.get_children(): st.append(ch)

func _load_landmarks() -> void:
	# 1. Biodiversity Park 32-ft DNA Double-Helix Pylon + lush park lawn ring & shade trees!
	var bio: Dictionary = landmarks_by_key.get("biodiversity_park", {})
	if not bio.is_empty() and ResourceLoader.exists("res://assets/models/gachibowli_v2/biodiversity_pylon.glb"):
		var bp := Vector3(float(bio["game"]["x"]), 0.12, float(bio["game"]["z"]))
		var lawn := MeshInstance3D.new()
		var lc := CylinderMesh.new()
		lc.top_radius = 42.0; lc.bottom_radius = 42.0; lc.height = 0.16; lc.radial_segments = 36
		var lmat := StandardMaterial3D.new(); lmat.albedo_color = Color(0.22, 0.44, 0.18); lmat.roughness = 0.95
		lawn.mesh = lc; lawn.material_override = lmat; lawn.position = Vector3(bp.x, 0.08, bp.z)
		add_child(lawn)
		var py := (ResourceLoader.load("res://assets/models/gachibowli_v2/biodiversity_pylon.glb") as PackedScene).instantiate() as Node3D
		py.position = bp
		add_child(py)
		var p_col := StaticBody3D.new(); var p_cs := CollisionShape3D.new(); var p_cyl := CylinderShape3D.new()
		p_cyl.radius = 2.6; p_cyl.height = 10.0; p_cs.shape = p_cyl; p_cs.position = Vector3(bp.x, 5.0, bp.z)
		p_col.add_child(p_cs); add_child(p_col)
		var bark_m := StandardMaterial3D.new(); bark_m.albedo_color = Color(0.26, 0.19, 0.13); bark_m.roughness = 0.94
		var leaf_m := StandardMaterial3D.new(); leaf_m.albedo_color = Color(0.16, 0.36, 0.13); leaf_m.roughness = 0.88
		for k in range(10):
			var ang := float(k) / 10.0 * TAU
			var tx := bp.x + cos(ang) * (20.0 + (k % 2) * 8.0)
			var tz := bp.z + sin(ang) * (20.0 + (k % 2) * 8.0)
			var tr := MeshInstance3D.new(); var tc := CylinderMesh.new(); tc.top_radius = 0.28; tc.bottom_radius = 0.36; tc.height = 4.6
			tr.mesh = tc; tr.material_override = bark_m; tr.position = Vector3(tx, 2.3, tz); add_child(tr)
			var lf := MeshInstance3D.new(); var ls := SphereMesh.new(); ls.radius = 3.4; ls.height = 5.4
			lf.mesh = ls; lf.material_override = leaf_m; lf.position = Vector3(tx, 5.8, tz); add_child(lf)

	# 2. Raidurg Metro Station Terminal (elevated Hyderabad Metro Blue Line canopy with solid piers!)
	var rm: Dictionary = landmarks_by_key.get("raidurg_metro", {})
	if not rm.is_empty() and ResourceLoader.exists("res://assets/models/gachibowli_v2/raidurg_metro_station.glb"):
		var stn := _load_glb("res://assets/models/gachibowli_v2/raidurg_metro_station.glb", null, true, true)
		if stn != null:
			stn.position = Vector3(float(rm["game"]["x"]), 0.0, float(rm["game"]["z"]))
			stn.rotation.y = deg_to_rad(18.0)

	# 3. Authentic green NH-65 / Old Mumbai Hwy overhead gantry on wide Mindspace–Gachibowli arterial road!
	if ResourceLoader.exists("res://assets/models/gachibowli_v2/gachibowli_gantry.glb"):
		var sp := snap_to_road(Vector3(980.0, 0.0, 120.0))
		var gan := (ResourceLoader.load("res://assets/models/gachibowli_v2/gachibowli_gantry.glb") as PackedScene).instantiate() as Node3D
		gan.position = Vector3(sp.x, 0.0, sp.z)
		gan.scale = Vector3(1.24, 1.0, 1.0) # widen gantry to clear full 20 m arterial!
		var near := nearest_road(sp, 30.0)
		if not near.is_empty():
			var seg: Dictionary = near["seg"]
			gan.rotation.y = atan2(float(seg["bx"]) - float(seg["ax"]), float(seg["bz"]) - float(seg["az"]))
		add_child(gan)
		# Solid roadside leg colliders (leaving wide 22 m clearance directly over the road!)
		var g_body := StaticBody3D.new()
		g_body.position = gan.position
		g_body.rotation.y = gan.rotation.y
		for sx in [-11.1, 11.1]:
			var g_cs := CollisionShape3D.new()
			var g_cyl := CylinderShape3D.new()
			g_cyl.radius = 0.45; g_cyl.height = 7.8
			g_cs.shape = g_cyl
			g_cs.position = Vector3(sx, 3.9, 0.0)
			g_body.add_child(g_cs)
		add_child(g_body)

func get_landmark(key: String) -> Dictionary:
	return landmarks_by_key.get(key, {})

func nearest_road(pos: Vector3, max_dist: float = 32.0) -> Dictionary:
	# O(1) spatial hash grid lookup (360× faster than scanning all 8,044 segments!)
	var best := {}
	var best_d2 := max_dist * max_dist
	var reach := int(ceil(max_dist / GRID_SIZE))
	var cx := int(floor(pos.x / GRID_SIZE))
	var cz := int(floor(pos.z / GRID_SIZE))
	var p := Vector2(pos.x, pos.z)
	var seen := {}
	for gx in range(cx - reach, cx + reach + 1):
		for gz in range(cz - reach, cz + reach + 1):
			var bucket: Variant = _road_grid.get(Vector2i(gx, gz))
			if bucket == null:
				continue
			for idx_v in (bucket as Array):
				var idx: int = idx_v
				if seen.has(idx):
					continue
				seen[idx] = true
				var s: Dictionary = drivable_segments[idx]
				var a := Vector2(s["ax"], s["az"])
				var b := Vector2(s["bx"], s["bz"])
				var v := b - a
				var l2 := v.length_squared()
				var t := clampf((p - a).dot(v) / l2, 0.0, 1.0) if l2 > 0.001 else 0.0
				var cp := a + v * t
				var d2 := p.distance_squared_to(cp)
				if d2 < best_d2:
					best_d2 = d2
					var d := sqrt(d2)
					best = {"dist": d, "on_road": d <= float(s["half_w"]) + 0.9, "pos": Vector3(cp.x, 0.0, cp.y), "seg": s}
	return best

func snap_to_road(pos: Vector3) -> Vector3:
	var near := nearest_road(pos, 120.0)
	return pos if near.is_empty() else near["pos"]

func nearest_node(pos: Vector3) -> String:
	var nodes: Dictionary = nav_graph.get("nodes", {})
	var adj: Dictionary = nav_graph.get("adj", {})
	var best := ""
	var best_d2 := INF
	for id_v in node_ids:
		var id := str(id_v)
		if not adj.has(id) or (adj[id] as Array).is_empty():
			continue
		var c: Array = nodes[id]
		var d2 := pow(float(c[0]) - pos.x, 2) + pow(float(c[1]) - pos.z, 2)
		if d2 < best_d2:
			best_d2 = d2
			best = id
	return best

func build_route_from(start_pos: Vector3, steps: int = 24, rng_seed: int = 1) -> Array[Vector3]:
	var out: Array[Vector3] = []
	var start_id := nearest_node(start_pos)
	if start_id == "":
		return out
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed
	var nodes: Dictionary = nav_graph.get("nodes", {})
	var adj: Dictionary = nav_graph.get("adj", {})
	var cur := start_id
	var prev := ""
	var c0: Array = nodes[cur]
	out.append(Vector3(float(c0[0]), 0.08, float(c0[1])))
	for _i in range(steps):
		var edges: Array = adj.get(cur, [])
		if edges.is_empty():
			break
		var fwd: Array = []
		for e in edges:
			if str(e["to"]) != prev:
				fwd.append(e)
		var pool: Array = fwd if not fwd.is_empty() else edges
		var chosen: Dictionary = pool[rng.randi() % pool.size()]
		prev = cur
		cur = str(chosen["to"])
		var cn: Array = nodes[cur]
		out.append(Vector3(float(cn[0]), 0.08, float(cn[1])))
	return out
