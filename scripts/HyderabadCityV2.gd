class_name HyderabadCityV2
extends Node3D
## Real-world Gachibowli and Financial District map built from OpenStreetMap data.

const ROYAL_AXIS_ROT_Y := -deg_to_rad(11.7)
const ROAD_GRID_SIZE := 250.0

const MORNING_FACADE_NAMES := [
	"facade_cream_heritage", "facade_ochre_pathergatti", "facade_mint_oldcity",
	"facade_peach_laad", "facade_sky_residential", "facade_whitewash_haveli",
	"facade_sandstone_hist", "facade_modern_glass",
]

var ct: CoordinateTransform
var nav_graph: Dictionary = {}
var drivable_segments: Array = []
var node_ids: Array = []
var landmarks: Array = []
var landmarks_by_key: Dictionary = {}
var road_grid: Dictionary = {}

func _load_tex(p: String) -> Texture2D:
	return ResourceLoader.load(p) as Texture2D if ResourceLoader.exists(p) else null

func init_world() -> void:
	ct = CoordinateTransform.load_from_json()

	# Load clean navigation graph & exact landmark coordinates
	var f := FileAccess.open("res://assets/models/city_v2/city_v2_nav.json", FileAccess.READ)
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
			for segment_v in drivable_segments:
				var segment: Dictionary = segment_v
				var min_x := int(floor(minf(float(segment["ax"]), float(segment["bx"])) / ROAD_GRID_SIZE))
				var max_x := int(floor(maxf(float(segment["ax"]), float(segment["bx"])) / ROAD_GRID_SIZE))
				var min_z := int(floor(minf(float(segment["az"]), float(segment["bz"])) / ROAD_GRID_SIZE))
				var max_z := int(floor(maxf(float(segment["az"]), float(segment["bz"])) / ROAD_GRID_SIZE))
				for gx in range(min_x, max_x + 1):
					for gz in range(min_z, max_z + 1):
						var cell := "%d_%d" % [gx, gz]
						if not road_grid.has(cell):
							road_grid[cell] = []
						(road_grid[cell] as Array).append(segment)

	# 1. Ground plane extends beyond the complete neighborhood extract.
	var ground_body := StaticBody3D.new()
	var g_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(6800.0, 6800.0)
	var g_mat := StandardMaterial3D.new()
	g_mat.albedo_texture = _load_tex("res://assets/textures/polyhaven/concrete_roof/albedo.png")
	g_mat.albedo_color = Color(0.84, 0.79, 0.71)
	g_mat.normal_enabled = true
	g_mat.normal_texture = _load_tex("res://assets/textures/polyhaven/concrete_roof/normal.png")
	g_mat.roughness = 0.94
	g_mat.uv1_scale = Vector3(260.0, 260.0, 1.0)
	g_mesh.mesh = plane
	g_mesh.material_override = g_mat
	var g_col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(6800.0, 0.2, 6800.0)
	g_col.shape = box
	g_col.position.y = -0.1
	ground_body.add_child(g_mesh)
	ground_body.add_child(g_col)
	add_child(ground_body)

	# 2. Exact Shapely-unioned Asphalt Roads (crisp top-down UVs — ZERO streaky triplanar!)
	var asph_mat := StandardMaterial3D.new()
	asph_mat.albedo_texture = _load_tex("res://assets/textures/polyhaven/asphalt_02/albedo.png")
	asph_mat.albedo_color = Color(0.72, 0.72, 0.76)
	asph_mat.normal_enabled = false
	asph_mat.roughness_texture = _load_tex("res://assets/textures/polyhaven/asphalt_02/roughness.png")
	asph_mat.roughness = 0.86
	asph_mat.uv1_scale = Vector3(1.0, 1.0, 1.0)
	asph_mat.uv1_triplanar = false
	asph_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb_override("res://assets/models/city_v2/roads_asphalt.glb", asph_mat, false)

	var green_mat := StandardMaterial3D.new()
	green_mat.albedo_color = Color("6b965f")
	green_mat.roughness = 0.95
	green_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb_override("res://assets/models/city_v2/parks_green.glb", green_mat, false)

	var water_mat := StandardMaterial3D.new()
	water_mat.albedo_color = Color("589bb8")
	water_mat.roughness = 0.34
	water_mat.metallic = 0.04
	water_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb_override("res://assets/models/city_v2/water_features.glb", water_mat, false)

	# 3. Raised sidewalks and pedestrian ways.
	var sw_mat := StandardMaterial3D.new()
	sw_mat.albedo_texture = _load_tex("res://assets/textures/polyhaven/cobblestone/albedo.png")
	sw_mat.albedo_color = Color(0.92, 0.87, 0.80)
	sw_mat.normal_enabled = false
	sw_mat.roughness = 0.90
	sw_mat.uv1_scale = Vector3(1.0, 1.0, 1.0)
	sw_mat.uv1_triplanar = false
	sw_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_load_glb_override("res://assets/models/city_v2/sidewalks_plaza.glb", sw_mat, false)

	# 4. OSM building footprints extruded into collision-enabled facades and roofs.
	_load_buildings_v2()

	# 5. OSM-mapped trees.
	var tree_root := _load_glb_keep_mats("res://assets/models/city_v2/trees_morning.glb")
	if tree_root != null:
		var bark_m := StandardMaterial3D.new()
		bark_m.albedo_color = Color(0.26, 0.19, 0.13)
		bark_m.roughness = 0.94
		var leaf_m := StandardMaterial3D.new()
		leaf_m.albedo_color = Color(0.17, 0.36, 0.14)
		leaf_m.roughness = 0.88
		var ts: Array[Node] = [tree_root]
		while not ts.is_empty():
			var tn: Node = ts.pop_back()
			if tn is MeshInstance3D:
				var tmi := tn as MeshInstance3D
				if str(tmi.name) == "trunks":
					tmi.material_override = bark_m
				elif str(tmi.name) == "canopy":
					tmi.material_override = leaf_m
			for tc in tn.get_children():
				ts.append(tc)

	# 6. Named OSM buildings and places remain discoverable as in-world labels.
	_load_landmarks()

func _load_glb_override(path: String, mat: Material, with_collision: bool) -> Node3D:
	if not ResourceLoader.exists(path):
		push_warning("Missing city_v2 GLB: " + path)
		return null
	var sc := ResourceLoader.load(path) as PackedScene
	if sc == null:
		return null
	var inst := sc.instantiate() as Node3D
	add_child(inst)
	var stack: Array[Node] = [inst]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			mi.material_override = mat
			if with_collision:
				mi.create_trimesh_collision()
		for ch in n.get_children():
			stack.append(ch)
	return inst

func _load_glb_keep_mats(path: String) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var sc := ResourceLoader.load(path) as PackedScene
	if sc == null:
		return null
	var inst := sc.instantiate() as Node3D
	add_child(inst)
	return inst

func _load_buildings_v2() -> void:
	var path := "res://assets/models/city_v2/buildings_v2.glb"
	if not ResourceLoader.exists(path):
		push_warning("Missing buildings_v2.glb!")
		return
	var sc := ResourceLoader.load(path) as PackedScene
	if sc == null:
		return
	var inst := sc.instantiate() as Node3D
	add_child(inst)

	# Build 8 crisp sunlit morning PBR facade materials
	var facade_mats := {}
	for fname in MORNING_FACADE_NAMES:
		var m := StandardMaterial3D.new()
		m.albedo_texture = _load_tex("res://assets/textures/morning/%s/albedo.png" % fname)
		m.normal_enabled = false
		m.roughness_texture = _load_tex("res://assets/textures/morning/%s/roughness.png" % fname)
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		facade_mats[fname] = m

	var roof_mat := StandardMaterial3D.new()
	roof_mat.albedo_texture = _load_tex("res://assets/textures/polyhaven/concrete_roof/albedo.png")
	roof_mat.albedo_color = Color(0.76, 0.72, 0.67)
	roof_mat.normal_enabled = false
	roof_mat.roughness = 0.92
	roof_mat.uv1_scale = Vector3(1.0, 1.0, 1.0)
	roof_mat.uv1_triplanar = false
	roof_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	var parapet_mat := StandardMaterial3D.new()
	parapet_mat.albedo_color = Color(0.86, 0.82, 0.75)
	parapet_mat.roughness = 0.88
	parapet_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	var mumty_mat := StandardMaterial3D.new()
	mumty_mat.albedo_color = Color(0.90, 0.87, 0.81)
	mumty_mat.roughness = 0.86
	mumty_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	var tank_blue := StandardMaterial3D.new()
	tank_blue.albedo_color = Color(0.16, 0.44, 0.76)
	tank_blue.roughness = 0.42
	tank_blue.cull_mode = BaseMaterial3D.CULL_DISABLED

	var tank_blk := StandardMaterial3D.new()
	tank_blk.albedo_color = Color(0.16, 0.18, 0.20)
	tank_blk.roughness = 0.50
	tank_blk.cull_mode = BaseMaterial3D.CULL_DISABLED

	var stack: Array[Node] = [inst]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			var nm := str(mi.name)
			if facade_mats.has(nm):
				mi.material_override = facade_mats[nm]
				mi.create_trimesh_collision()
			elif nm == "roofs_concrete":
				mi.material_override = roof_mat
			elif nm == "parapets":
				mi.material_override = parapet_mat
			elif nm == "mumties":
				mi.material_override = mumty_mat
			elif nm == "tanks_blue":
				mi.material_override = tank_blue
			elif nm == "tanks_black":
				mi.material_override = tank_blk
		for ch in n.get_children():
			stack.append(ch)

func _load_landmarks() -> void:
	for landmark_v in landmarks:
		var landmark: Dictionary = landmark_v
		if not bool(landmark.get("label", false)):
			continue
		var title := str(landmark.get("name", "")).strip_edges()
		var game_pos: Dictionary = landmark.get("game", {})
		if title.is_empty() or game_pos.is_empty():
			continue
		var label := Label3D.new()
		label.text = title
		label.position = Vector3(
			float(game_pos.get("x", 0.0)),
			maxf(float(game_pos.get("y", 0.0)) + 6.0, 9.0),
			float(game_pos.get("z", 0.0))
		)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.font_size = 48
		label.pixel_size = 0.005
		label.modulate = Color("fff7e6")
		label.outline_size = 6
		label.outline_modulate = Color(0.09, 0.12, 0.15, 0.95)
		label.visibility_range_begin = 0.0
		label.visibility_range_end = 560.0
		label.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		add_child(label)

func get_landmark(key: String) -> Dictionary:
	return landmarks_by_key.get(key, {})

func nearest_road(pos: Vector3, max_dist: float = 28.0) -> Dictionary:
	var best := {}
	var best_d2 := max_dist * max_dist
	var cx := int(floor(pos.x / ROAD_GRID_SIZE))
	var cz := int(floor(pos.z / ROAD_GRID_SIZE))
	var reach := int(ceil(max_dist / ROAD_GRID_SIZE)) + 1
	for gx in range(cx - reach, cx + reach + 1):
		for gz in range(cz - reach, cz + reach + 1):
			for s in road_grid.get("%d_%d" % [gx, gz], []):
				var a := Vector2(s["ax"], s["az"])
				var b := Vector2(s["bx"], s["bz"])
				var p := Vector2(pos.x, pos.z)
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
	var near := nearest_road(pos, 85.0)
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
