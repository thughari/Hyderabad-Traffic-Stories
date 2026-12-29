class_name WorldDecorator
extends Node3D
## Rule-based AAA MultiMeshInstance3D world population engine for Gachibowli, Hyderabad!
## Populates real branching multi-species trees (Neem, Rain Tree, Gulmohar, Royal Palm),
## grass/wildflower tufts, shrubs, Deccan granite boulder outcrops, galvanized LED streetlights,
## TSRTC bus shelters, concrete benches, Swachh Hyderabad twin bins, utility boxes, rooftop
## AC/water-tank/penthouse equipment, AND circling morning birds — ALL checked cleanly against
## roads so ZERO props obstruct traffic!

var _grass_mm: MultiMeshInstance3D
var _shrub_mm: MultiMeshInstance3D
var _grass_total: int = 0
var _shrub_total: int = 0
var _birds: Array[Node3D] = []
var _bird_clock: float = 0.0
var _rng := RandomNumberGenerator.new()

func _load_tex(p: String) -> Texture2D:
	return ResourceLoader.load(p) as Texture2D if ResourceLoader.exists(p) else null

func _extract_submesh(path: String, match_name: String) -> Mesh:
	if not ResourceLoader.exists(path):
		return null
	var sc := ResourceLoader.load(path) as PackedScene
	if sc == null:
		return null
	var inst := sc.instantiate()
	var found: Mesh = null
	var st: Array[Node] = [inst]
	while not st.is_empty():
		var n: Node = st.pop_back()
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			if match_name == "" or str(mi.name).to_lower().contains(match_name.to_lower()):
				found = mi.mesh
				break
		for ch in n.get_children():
			st.append(ch)
	inst.free()
	return found

func _foliage_mat(tex_path: String, wind_str: float = 0.14, flip_v: bool = false) -> ShaderMaterial:
	var sm := ShaderMaterial.new()
	sm.shader = ResourceLoader.load("res://shaders/foliage_wind.gdshader") as Shader
	sm.set_shader_parameter("albedo_tex", _load_tex(tex_path))
	sm.set_shader_parameter("wind_strength", wind_str)
	sm.set_shader_parameter("alpha_cut", 0.38)
	sm.set_shader_parameter("flip_v", flip_v)
	return sm

func _make_mmi(mesh: Mesh, mat: Material, transforms: Array[Transform3D], cast_sh: bool = false, vis_end: float = 0.0) -> MultiMeshInstance3D:
	if mesh == null or transforms.is_empty():
		return null
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if vis_end > 0.0:
		mmi.visibility_range_end = vis_end
	add_child(mmi)
	return mmi

func populate(city: GachibowliCity) -> void:
	_rng.seed = 20261230
	for c in get_children():
		c.queue_free()
	_birds.clear()

	# Shared PBR Materials
	var bark_mat := StandardMaterial3D.new()
	bark_mat.albedo_texture = _load_tex("res://assets/textures/world_v3/bark_albedo.png")
	bark_mat.roughness = 0.94

	var granite_mat := StandardMaterial3D.new()
	granite_mat.albedo_texture = _load_tex("res://assets/textures/world_v3/deccan_granite_albedo.png")
	granite_mat.roughness = 0.88

	var steel_mat := StandardMaterial3D.new(); steel_mat.albedo_color = Color("8f98a3"); steel_mat.metallic = 0.65; steel_mat.roughness = 0.36
	var lamp_cool := StandardMaterial3D.new(); lamp_cool.albedo_color = Color("d8eeff"); lamp_cool.emission_enabled = true; lamp_cool.emission = Color("b6ddff"); lamp_cool.emission_energy_multiplier = 2.6
	var lamp_warm := StandardMaterial3D.new(); lamp_warm.albedo_color = Color("ffd08a"); lamp_warm.emission_enabled = true; lamp_warm.emission = Color("ffa838"); lamp_warm.emission_energy_multiplier = 2.6
	var shelter_blue := StandardMaterial3D.new(); shelter_blue.albedo_color = Color("164b8c"); shelter_blue.roughness = 0.42; shelter_blue.metallic = 0.25
	var shelter_board := StandardMaterial3D.new(); shelter_board.albedo_texture = _load_tex("res://assets/textures/world_v3/bus_shelter_board.png"); shelter_board.roughness = 0.4
	var conc_mat := StandardMaterial3D.new(); conc_mat.albedo_color = Color("b6b3ab"); conc_mat.roughness = 0.88
	var green_bin := StandardMaterial3D.new(); green_bin.albedo_color = Color("1f8a4c"); green_bin.roughness = 0.55
	var blue_bin := StandardMaterial3D.new(); blue_bin.albedo_color = Color("1b63b8"); blue_bin.roughness = 0.55
	var util_mat := StandardMaterial3D.new(); util_mat.albedo_color = Color("5a6670"); util_mat.metallic = 0.4; util_mat.roughness = 0.62
	var ac_mat := StandardMaterial3D.new(); ac_mat.albedo_color = Color("aeb4bc"); ac_mat.metallic = 0.35; ac_mat.roughness = 0.55
	var tank_mat := StandardMaterial3D.new(); tank_mat.albedo_color = Color("1e2228"); tank_mat.roughness = 0.48
	var pent_mat := StandardMaterial3D.new(); pent_mat.albedo_color = Color("cbc6bc"); pent_mat.roughness = 0.86

	# Collect rule-based placements directly from Gachibowli's real road segments!
	var neem_t: Array[Transform3D] = []
	var rain_t: Array[Transform3D] = []
	var gulm_t: Array[Transform3D] = []
	var palm_t: Array[Transform3D] = []
	var shrub_t: Array[Transform3D] = []
	var grass_t: Array[Transform3D] = []
	var rock_t: Array[Transform3D] = []
	var lamp_cool_t: Array[Transform3D] = []
	var lamp_warm_t: Array[Transform3D] = []
	var shelter_t: Array[Transform3D] = []
	var bench_t: Array[Transform3D] = []
	var bin_t: Array[Transform3D] = []
	var util_t: Array[Transform3D] = []
	var roof_t: Array[Transform3D] = []

	var segs: Array = city.drivable_segments
	var lamp_pts: Array[Vector2] = []
	var tree_pts: Array[Vector2] = []
	var shelter_pts: Array[Vector2] = []

	for s_i in range(segs.size()):
		var s: Dictionary = segs[s_i]
		var hw_cls := str(s.get("hw", ""))
		if hw_cls not in ["motorway", "trunk", "primary", "secondary", "tertiary"]:
			continue
		var ax := float(s["ax"]); var az := float(s["az"])
		var bx := float(s["bx"]); var bz := float(s["bz"])
		var dx := bx - ax; var dz := bz - az
		var L := sqrt(dx * dx + dz * dz)
		if L < 18.0:
			continue
		var ux := dx / L; var uz := dz / L
		var nx := -uz; var nz := ux
		var half_w := float(s.get("half_w", 8.0))
		var road_yaw := atan2(dx, dz)

		# 1. Dual Color-Temp LED Streetlight Poles (Cool white on arterials, Warm amber on secondary/service!)
		var l_step := 38.0 if hw_cls in ["motorway", "trunk", "primary"] else 48.0
		var pos_s := 14.0
		while pos_s < L - 10.0 and (lamp_cool_t.size() + lamp_warm_t.size()) < 440:
			var side := 1.0 if ((int(pos_s) + s_i) % 2 == 0) else -1.0
			var lx := ax + ux * pos_s + nx * side * (half_w + 1.55)
			var lz := az + uz * pos_s + nz * side * (half_w + 1.55)
			if _far_from(lamp_pts, lx, lz, 26.0):
				lamp_pts.append(Vector2(lx, lz))
				var l_yaw := atan2(-nx * side, -nz * side) + PI * 0.5
				var xf := Transform3D(Basis.from_euler(Vector3(0.0, l_yaw, 0.0)), Vector3(lx, 0.0, lz))
				if hw_cls in ["motorway", "trunk", "primary"]:
					lamp_cool_t.append(xf)
				else:
					lamp_warm_t.append(xf)
			pos_s += l_step

		# 2. TSRTC Bus Shelters + Benches + Swachh Bins on major primary/trunk avenues!
		if hw_cls in ["motorway", "trunk", "primary"] and L > 42.0 and shelter_t.size() < 34:
			var mx := (ax + bx) * 0.5 + nx * (half_w + 4.4)
			var mz := (az + bz) * 0.5 + nz * (half_w + 4.4)
			var near_chk := city.nearest_road(Vector3(mx, 0.0, mz), 4.0)
			if (near_chk.is_empty() or not bool(near_chk.get("on_road", false))) and _far_from(shelter_pts, mx, mz, 130.0):
				shelter_pts.append(Vector2(mx, mz))
				var b_ang := road_yaw - PI * 0.5
				shelter_t.append(Transform3D(Basis.from_euler(Vector3(0.0, b_ang, 0.0)), Vector3(mx, 0.08, mz)))
				var bx_p := mx + ux * 4.4; var bz_p := mz + uz * 4.4
				bin_t.append(Transform3D(Basis.from_euler(Vector3(0.0, b_ang, 0.0)), Vector3(bx_p, 0.08, bz_p)))
				var bn_x := mx - ux * 4.6; var bn_z := mz - uz * 4.6
				bench_t.append(Transform3D(Basis.from_euler(Vector3(0.0, b_ang, 0.0)), Vector3(bn_x, 0.08, bn_z)))

		# 3. Utility electrical boxes along secondary/tertiary sidewalks
		if hw_cls in ["secondary", "tertiary"] and L > 34.0 and util_t.size() < 75 and (s_i % 6 == 0):
			var ux_p := ax + ux * (L * 0.4) - nx * (half_w + 2.8)
			var uz_p := az + uz * (L * 0.4) - nz * (half_w + 2.8)
			if not _is_on_road(city, ux_p, uz_p):
				util_t.append(Transform3D(Basis.from_euler(Vector3(0.0, road_yaw, 0.0)), Vector3(ux_p, 0.0, uz_p)))

		# 4. Lush branching Avenue Trees (Rain Trees, Neem, Gulmohar, Royal Palms) cleanly OFF asphalt!
		var t_step := 28.0
		var ts := 10.0
		while ts < L - 8.0 and (neem_t.size() + rain_t.size() + gulm_t.size() + palm_t.size()) < 940:
			for side in [-1.0, 1.0]:
				var s_f: float = float(side)
				var tx: float = ax + ux * ts + nx * s_f * (half_w + _rng.randf_range(5.2, 8.8))
				var tz: float = az + uz * ts + nz * s_f * (half_w + _rng.randf_range(5.2, 8.8))
				if _is_on_road(city, tx, tz) or not _far_from(tree_pts, tx, tz, 14.5):
					continue
				tree_pts.append(Vector2(tx, tz))
				var sc := _rng.randf_range(0.78, 1.24)
				var t_xf := Transform3D(Basis.from_euler(Vector3(0.0, _rng.randf() * TAU, 0.0)).scaled(Vector3(sc, sc * _rng.randf_range(0.9, 1.15), sc)), Vector3(tx, 0.0, tz))
				var roll := _rng.randf()
				if hw_cls in ["motorway", "trunk"] and roll < 0.28:
					palm_t.append(t_xf)
				elif roll < 0.56:
					neem_t.append(t_xf)
				elif roll < 0.80:
					rain_t.append(t_xf)
				else:
					gulm_t.append(t_xf)
			ts += t_step

	# 5. Fill open Gachibowli ground plots around player spawn, Biodiversity Park & IT corridors with
	#    natural shrubs, wild grass tufts, extra trees & iconic Deccan granite boulder outcrops!
	var anchor := Vector2(964.0, 147.0)
	for _k in range(3400):
		var px: float; var pz: float
		if _k < 1100:
			# Lush immediate foreground around starting Gachibowli/Deloitte corridor!
			var ang := _rng.randf() * TAU
			var dist := _rng.randf_range(16.0, 290.0)
			px = anchor.x + cos(ang) * dist
			pz = anchor.y + sin(ang) * dist
		else:
			px = _rng.randf_range(-1380.0, 1380.0)
			pz = _rng.randf_range(-1380.0, 1380.0)
		if _is_on_road(city, px, pz):
			continue
		var r_sel := _rng.randf()
		if r_sel < 0.62 and grass_t.size() < 2200:
			var gs := _rng.randf_range(1.15, 2.35)
			grass_t.append(Transform3D(Basis.from_euler(Vector3(0.0, _rng.randf() * TAU, 0.0)).scaled(Vector3(gs, gs * _rng.randf_range(0.75, 1.3), gs)), Vector3(px, 0.0, pz)))
		elif r_sel < 0.87 and shrub_t.size() < 760:
			var ss := _rng.randf_range(0.85, 1.75)
			shrub_t.append(Transform3D(Basis.from_euler(Vector3(0.0, _rng.randf() * TAU, 0.0)).scaled(Vector3(ss, ss * _rng.randf_range(0.8, 1.25), ss)), Vector3(px, 0.0, pz)))
		elif r_sel < 0.94 and rock_t.size() < 150:
			var rs := _rng.randf_range(0.75, 2.1)
			rock_t.append(Transform3D(Basis.from_euler(Vector3(0.0, _rng.randf() * TAU, 0.0)).scaled(Vector3(rs, rs * _rng.randf_range(0.7, 1.25), rs)), Vector3(px, -0.15, pz)))
		elif neem_t.size() + rain_t.size() < 980 and _far_from(tree_pts, px, pz, 15.0):
			tree_pts.append(Vector2(px, pz))
			var sc2 := _rng.randf_range(0.82, 1.35)
			neem_t.append(Transform3D(Basis.from_euler(Vector3(0.0, _rng.randf() * TAU, 0.0)).scaled(Vector3(sc2, sc2, sc2)), Vector3(px, 0.0, pz)))

	# 6. Rooftop AC chillers, black Sintex water tanks & elevator penthouses on real named buildings!
	var f_b := FileAccess.open("res://assets/models/gachibowli_v2/building_nameplates_all.json", FileAccess.READ)
	if f_b != null:
		var parsed_b: Variant = JSON.parse_string(f_b.get_as_text())
		if typeof(parsed_b) == TYPE_ARRAY:
			var b_list: Array = parsed_b
			for bi in range(0, mini(b_list.size(), 420), 2):
				var bd: Dictionary = b_list[bi]
				var area := float(bd.get("area", 0.0))
				if area < 180.0:
					continue
				var bh := float(bd.get("h", 14.0))
				var rsc := clampf(sqrt(area) * 0.032, 0.75, 2.1)
				roof_t.append(Transform3D(Basis.from_euler(Vector3(0.0, _rng.randf() * TAU, 0.0)).scaled(Vector3(rsc, clampf(rsc, 0.85, 1.6), rsc)), Vector3(float(bd["x"]), bh - 0.1, float(bd["z"]))))

	# Build crisp MultiMeshInstance3Ds (1 draw call per mesh species!)
	var dir_w := "res://assets/models/world_v3/"
	_make_mmi(_extract_submesh(dir_w + "tree_neem.glb", "bark"), bark_mat, neem_t, false)
	_make_mmi(_extract_submesh(dir_w + "tree_neem.glb", "foliage"), _foliage_mat("res://assets/textures/world_v3/neem_leaf_card.png", 0.14), neem_t, true)

	_make_mmi(_extract_submesh(dir_w + "tree_raintree.glb", "bark"), bark_mat, rain_t, false)
	_make_mmi(_extract_submesh(dir_w + "tree_raintree.glb", "foliage"), _foliage_mat("res://assets/textures/world_v3/raintree_leaf_card.png", 0.11), rain_t, true)

	_make_mmi(_extract_submesh(dir_w + "tree_gulmohar.glb", "bark"), bark_mat, gulm_t, false)
	_make_mmi(_extract_submesh(dir_w + "tree_gulmohar.glb", "foliage"), _foliage_mat("res://assets/textures/world_v3/gulmohar_bloom_card.png", 0.15), gulm_t, true)

	_make_mmi(_extract_submesh(dir_w + "tree_palm.glb", "bark"), bark_mat, palm_t, false)
	_make_mmi(_extract_submesh(dir_w + "tree_palm.glb", "foliage"), _foliage_mat("res://assets/textures/world_v3/palm_frond_card.png", 0.22), palm_t, false)

	_shrub_mm = _make_mmi(_extract_submesh(dir_w + "shrub_bush.glb", ""), _foliage_mat("res://assets/textures/world_v3/shrub_card.png", 0.12, false), shrub_t, false)
	_shrub_total = shrub_t.size()
	_grass_mm = _make_mmi(_extract_submesh(dir_w + "grass_clump.glb", ""), _foliage_mat("res://assets/textures/world_v3/grass_tuft_card.png", 0.18, true), grass_t, false)
	_grass_total = grass_t.size()

	_make_mmi(_extract_submesh(dir_w + "boulder_granite.glb", ""), granite_mat, rock_t, true)

	_make_mmi(_extract_submesh(dir_w + "street_light.glb", "pole"), steel_mat, lamp_cool_t, false)
	_make_mmi(_extract_submesh(dir_w + "street_light.glb", "lamp"), lamp_cool, lamp_cool_t, false)
	_make_mmi(_extract_submesh(dir_w + "street_light.glb", "pole"), steel_mat, lamp_warm_t, false)
	_make_mmi(_extract_submesh(dir_w + "street_light.glb", "lamp"), lamp_warm, lamp_warm_t, false)

	_make_mmi(_extract_submesh(dir_w + "bus_shelter.glb", "frame"), shelter_blue, shelter_t, false)
	_make_mmi(_extract_submesh(dir_w + "bus_shelter.glb", "board"), shelter_board, shelter_t, false)

	_make_mmi(_extract_submesh(dir_w + "bench_concrete.glb", ""), conc_mat, bench_t, false)
	_make_mmi(_extract_submesh(dir_w + "swachh_bins.glb", "green"), green_bin, bin_t, false)
	_make_mmi(_extract_submesh(dir_w + "swachh_bins.glb", "blue"), blue_bin, bin_t, false)
	_make_mmi(_extract_submesh(dir_w + "utility_box.glb", ""), util_mat, util_t, false)

	_make_mmi(_extract_submesh(dir_w + "rooftop_pack.glb", "ac_unit"), ac_mat, roof_t, false)
	_make_mmi(_extract_submesh(dir_w + "rooftop_pack.glb", "water_tank"), tank_mat, roof_t, false)
	_make_mmi(_extract_submesh(dir_w + "rooftop_pack.glb", "penthouse"), pent_mat, roof_t, false)

	_spawn_hyd_cultural_props(city)
	_spawn_circling_birds()
	print("[WORLD v3] Populated: Neem=%d Rain=%d Gulmohar=%d Palm=%d Shrubs=%d Grass=%d Boulders=%d Lamps=%d(%dC/%dW) Shelters=%d Rooftops=%d" % [
		neem_t.size(), rain_t.size(), gulm_t.size(), palm_t.size(), shrub_t.size(), grass_t.size(), rock_t.size(), lamp_cool_t.size() + lamp_warm_t.size(), lamp_cool_t.size(), lamp_warm_t.size(), shelter_t.size(), roof_t.size()
	])

func _spawn_hyd_cultural_props(city: GachibowliCity) -> void:
	var dir_p := "res://assets/models/hyd_polish/"
	# 1. Yellow IT-corridor construction tower cranes with glowing red aviation warning beacons!
	var crane_yel := StandardMaterial3D.new(); crane_yel.albedo_color = Color("eab308"); crane_yel.roughness = 0.45; crane_yel.metallic = 0.45
	var crane_red := StandardMaterial3D.new(); crane_red.albedo_color = Color("ff2424"); crane_red.emission_enabled = true; crane_red.emission = Color("ff1e1e"); crane_red.emission_energy_multiplier = 4.2
	var crane_t: Array[Transform3D] = []
	for cp in [
		Vector3(780, 0, -140), Vector3(1140, 0, 260), Vector3(520, 0, -340),
		Vector3(-680, 0, -520), Vector3(310, 0, 420), Vector3(1220, 0, -480),
		Vector3(-220, 0, -180), Vector3(880, 0, 620),
	]:
		crane_t.append(Transform3D(Basis.from_euler(Vector3(0, _rng.randf() * TAU, 0)).scaled(Vector3.ONE * _rng.randf_range(0.85, 1.25)), cp))
	_make_mmi(_extract_submesh(dir_p + "tower_crane.glb", "crane_steel"), crane_yel, crane_t, false)
	_make_mmi(_extract_submesh(dir_p + "tower_crane.glb", "beacon"), crane_red, crane_t, false)

	# 2. Iconic Bharat Fuel Petrol Pump Canopy cleanly off the starting Gachibowli arterial!
	var pump_sc := ResourceLoader.load(dir_p + "petrol_pump.glb") as PackedScene
	if pump_sc != null:
		var pump := pump_sc.instantiate() as Node3D
		pump.position = Vector3(996.0, 0.05, 86.0)
		pump.rotation_degrees.y = -24.0
		var pm_w := StandardMaterial3D.new(); pm_w.albedo_color = Color("eef2f6"); pm_w.roughness = 0.42
		var pm_b := StandardMaterial3D.new(); pm_b.albedo_color = Color("165eb2"); pm_b.roughness = 0.35
		var pm_sign := StandardMaterial3D.new(); pm_sign.albedo_texture = _load_tex("res://assets/textures/hyd_polish/petrol_fascia.png"); pm_sign.emission_enabled = true; pm_sign.emission_texture = pm_sign.albedo_texture; pm_sign.emission_energy_multiplier = 0.55
		var pm_y := StandardMaterial3D.new(); pm_y.albedo_color = Color("facc15"); pm_y.roughness = 0.4
		var pm_d := StandardMaterial3D.new(); pm_d.albedo_color = Color("334155"); pm_d.metallic = 0.5; pm_d.roughness = 0.35
		for ch in pump.get_children():
			if ch is MeshInstance3D:
				var nm := str(ch.name)
				if "fascia" in nm: ch.material_override = pm_b
				elif "bollard" in nm: ch.material_override = pm_y
				elif "dispenser" in nm: ch.material_override = pm_d
				else: ch.material_override = pm_w
		# Crisp UV-mapped BHARAT FUEL fascia boards on front & back of canopy!
		var fq := QuadMesh.new(); fq.size = Vector2(16.0, 0.96)
		for z_s in [-5.42, 5.42]:
			var fm := MeshInstance3D.new(); fm.mesh = fq; fm.material_override = pm_sign
			fm.position = Vector3(0.0, 5.85, z_s); fm.rotation_degrees.y = 180.0 if z_s < 0.0 else 0.0
			pump.add_child(fm)
		add_child(pump)

	# 3. Backlit Ground-Floor Indian Shopfront Atlas Strip (Biryani Point, Kirana, Pharmacy, Mobiles!)
	var shop_tex := _load_tex("res://assets/textures/hyd_polish/shopfront_atlas.png")
	if shop_tex != null:
		var sf_mat := StandardMaterial3D.new()
		sf_mat.albedo_texture = shop_tex
		sf_mat.emission_enabled = true
		sf_mat.emission_texture = shop_tex
		sf_mat.emission_energy_multiplier = 0.65
		sf_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		var qm := QuadMesh.new(); qm.size = Vector2(9.2, 4.4)
		var sf_t: Array[Transform3D] = []
		for sp in [
			[Vector3(948.0, 2.25, 118.0), 1.35],
			[Vector3(941.0, 2.25, 92.0),  1.35],
			[Vector3(984.0, 2.25, 62.0), -1.35],
			[Vector3(988.0, 2.25, 18.0), -1.35],
			[Vector3(932.0, 2.25, 42.0),  1.35],
		]:
			sf_t.append(Transform3D(Basis.from_euler(Vector3(0.0, float(sp[1]), 0.0)), sp[0]))
		_make_mmi(qm, sf_mat, sf_t, false)

	# 4. Crisp Zebra Crosswalk & Yellow-Black Striped Speed Breakers at starting arterial crossing!
	var zw_tex := _load_tex("res://assets/textures/hyd_polish/zebra_crosswalk.png")
	if zw_tex != null:
		var zm := StandardMaterial3D.new(); zm.albedo_texture = zw_tex; zm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; zm.roughness = 0.72
		var zq := PlaneMesh.new(); zq.size = Vector2(18.0, 4.6)
		var cp_z := city.snap_to_road(Vector3(968.0, 0.0, 56.0))
		var z_mi := MeshInstance3D.new(); z_mi.mesh = zq; z_mi.material_override = zm
		z_mi.position = Vector3(cp_z.x, 0.11, cp_z.z); z_mi.rotation_degrees.y = 14.0
		add_child(z_mi)
	var sb_tex := _load_tex("res://assets/textures/hyd_polish/speed_breaker_stripe.png")
	if sb_tex != null:
		var sbm := StandardMaterial3D.new(); sbm.albedo_texture = sb_tex; sbm.roughness = 0.75
		var sbm_mesh := BoxMesh.new(); sbm_mesh.size = Vector3(16.5, 0.18, 1.35)
		for pos_sb in [Vector3(974.0, 0.09, 98.0), Vector3(954.0, 0.09, 28.0)]:
			var p_sn := city.snap_to_road(pos_sb)
			var sb_mi := MeshInstance3D.new(); sb_mi.mesh = sbm_mesh; sb_mi.material_override = sbm
			sb_mi.position = Vector3(p_sn.x, 0.10, p_sn.z); sb_mi.rotation_degrees.y = 14.0
			add_child(sb_mi)

func _is_on_road(city: GachibowliCity, x: float, z: float) -> bool:
	var near := city.nearest_road(Vector3(x, 0.0, z), 14.0)
	return (not near.is_empty()) and bool(near.get("on_road", false))

func _far_from(pts: Array[Vector2], x: float, z: float, min_d: float) -> bool:
	var md2 := min_d * min_d
	var start := maxi(0, pts.size() - 220)
	for i in range(start, pts.size()):
		var p := pts[i]
		if (p.x - x) * (p.x - x) + (p.y - z) * (p.y - z) < md2:
			return false
	return true

func apply_density(scale_fac: float) -> void:
	if _grass_mm != null and _grass_mm.multimesh != null:
		_grass_mm.multimesh.visible_instance_count = int(round(_grass_total * clampf(scale_fac, 0.1, 1.0)))
	if _shrub_mm != null and _shrub_mm.multimesh != null:
		_shrub_mm.multimesh.visible_instance_count = int(round(_shrub_total * clampf(scale_fac, 0.15, 1.0)))

func _spawn_circling_birds() -> void:
	var bm := StandardMaterial3D.new(); bm.albedo_color = Color("1f242c"); bm.roughness = 0.8
	var wing := BoxMesh.new(); wing.size = Vector3(1.15, 0.05, 0.24)
	for i in range(18):
		var b := Node3D.new()
		var wm := MeshInstance3D.new(); wm.mesh = wing; wm.material_override = bm
		b.add_child(wm)
		b.set_meta("center", Vector3(920.0 + _rng.randf_range(-420, 420), _rng.randf_range(42, 92), 140.0 + _rng.randf_range(-420, 420)))
		b.set_meta("rad", _rng.randf_range(26, 78))
		b.set_meta("ang", _rng.randf() * TAU)
		b.set_meta("spd", _rng.randf_range(0.32, 0.62))
		add_child(b)
		_birds.append(b)

func tick(delta: float) -> void:
	_bird_clock += delta
	for b in _birds:
		var c: Vector3 = b.get_meta("center")
		var r: float = b.get_meta("rad")
		var ang: float = float(b.get_meta("ang")) + float(b.get_meta("spd")) * delta
		b.set_meta("ang", ang)
		b.position = c + Vector3(cos(ang) * r, sin(_bird_clock * 2.2 + ang) * 2.2, sin(ang) * r)
		b.rotation.y = -ang
		b.rotation.z = sin(_bird_clock * 9.5 + ang * 3.0) * 0.28
