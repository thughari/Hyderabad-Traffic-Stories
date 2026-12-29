class_name TrafficSignalManager
extends Node3D
## Live alternating 2-phase Hyderabad traffic signal lights placed at real 4-way Gachibowli intersections!
## - Realistic N-S / E-W alternating cycle (Green 11s -> Amber 2.5s -> Red 13.5s)
## - Bright daylight-readable emissive RED / AMBER / GREEN LED signal heads on galvanized mast arms
## - Exposes should_stop(pos, yaw) so TrafficManager AI stops smoothly ONLY at red/amber lights!

const CYCLE_LEN := 27.0 # 11s Green + 2.5s Amber + 13.5s Red
const GREEN_END := 11.0
const AMBER_END := 13.5

var signals: Array = [] # Array of dicts: {pos, offset, ns_mats, ew_mats, ns_state, ew_state}
var _clock: float = 0.0
var _mat_pole: StandardMaterial3D
var _mat_box: StandardMaterial3D
var _mat_off: StandardMaterial3D

func setup(city: GachibowliCity) -> void:
	for c in get_children():
		c.queue_free()
	signals.clear()

	_mat_pole = StandardMaterial3D.new()
	_mat_pole.albedo_color = Color(0.54, 0.56, 0.58)
	_mat_pole.metallic = 0.55
	_mat_pole.roughness = 0.42

	_mat_box = StandardMaterial3D.new()
	_mat_box.albedo_color = Color(0.11, 0.12, 0.14)
	_mat_box.roughness = 0.65

	_mat_off = StandardMaterial3D.new()
	_mat_off.albedo_color = Color(0.16, 0.16, 0.16)
	_mat_off.roughness = 0.4

	var f := FileAccess.open("res://assets/models/gachibowli_v2/traffic_signals.json", FileAccess.READ)
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	if typeof(parsed) != TYPE_ARRAY:
		return

	var list: Array = parsed
	for i in range(list.size()):
		var item: Dictionary = list[i]
		var sx := float(item.get("x", 0.0))
		var sz := float(item.get("z", 0.0))
		var near := city.nearest_road(Vector3(sx, 0.0, sz), 30.0)
		var hw := 9.2
		if not near.is_empty():
			hw = maxf(6.5, float((near["seg"] as Dictionary).get("half_w", 9.0)))
		_build_intersection(Vector3(sx, 0.0, sz), hw + 1.8, float(i) * 4.7, true)

	# Ensure there is also a visible signalized stop/pedestrian gantry right ahead of the starting arterial!
	var start_ahead := city.snap_to_road(Vector3(960.0, 0.0, 52.0))
	if not _has_signal_near(start_ahead, 60.0):
		var near_s := city.nearest_road(start_ahead, 30.0)
		var hw_s := 10.2
		if not near_s.is_empty():
			hw_s = maxf(8.5, float((near_s["seg"] as Dictionary).get("half_w", 10.0)))
		_build_intersection(start_ahead, hw_s + 1.8, 1.5, false)

	print("[SIGNALS] Built %d live alternating Gachibowli traffic signals!" % signals.size())
	_update_lights()

func _has_signal_near(p: Vector3, r: float) -> bool:
	for s in signals:
		if (s["pos"] as Vector3).distance_to(p) < r:
			return true
	return false

func _make_lens_mat(col: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = 3.2
	m.roughness = 0.2
	return m

func _build_intersection(center: Vector3, corner_off: float, phase_offset: float, is_four_way: bool = true) -> void:
	var root := Node3D.new()
	root.position = center
	add_child(root)

	# Dedicated lens materials per intersection phase (N-S & E-W)
	var ns_mats := {
		"r": _make_lens_mat(Color("ff2b2b")),
		"y": _make_lens_mat(Color("ffb81c")),
		"g": _make_lens_mat(Color("16e36a")),
	}
	var ew_mats := {
		"r": _make_lens_mat(Color("ff2b2b")),
		"y": _make_lens_mat(Color("ffb81c")),
		"g": _make_lens_mat(Color("16e36a")),
	}

	# True 4-way intersections get all 4 poles; straight arterial crossings show matching N-S poles only!
	var corners := [
		{"pos": Vector3(corner_off, 0.0, corner_off), "yaw": 0.0, "axis": "ns"},
		{"pos": Vector3(-corner_off, 0.0, -corner_off), "yaw": PI, "axis": "ns"},
	]
	if is_four_way:
		corners.append({"pos": Vector3(-corner_off, 0.0, corner_off), "yaw": -PI * 0.5, "axis": "ew"})
		corners.append({"pos": Vector3(corner_off, 0.0, -corner_off), "yaw": PI * 0.5, "axis": "ew"})
	var lens_refs := {"ns": [], "ew": []}
	var pole_cyl := CylinderMesh.new(); pole_cyl.top_radius = 0.14; pole_cyl.bottom_radius = 0.19; pole_cyl.height = 6.2
	var arm_box := BoxMesh.new(); arm_box.size = Vector3(3.4, 0.16, 0.16)
	var head_box := BoxMesh.new(); head_box.size = Vector3(0.56, 1.62, 0.42)
	var lens_sph := SphereMesh.new(); lens_sph.radius = 0.18; lens_sph.height = 0.36

	for c in corners:
		var pn := Node3D.new()
		pn.position = c["pos"]
		pn.rotation.y = float(c["yaw"])
		root.add_child(pn)

		var pole := MeshInstance3D.new(); pole.mesh = pole_cyl; pole.material_override = _mat_pole
		pole.position.y = 3.1; pole.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		pole.visibility_range_end = 520.0
		pn.add_child(pole)

		var arm := MeshInstance3D.new(); arm.mesh = arm_box; arm.material_override = _mat_pole
		arm.position = Vector3(-1.6, 5.85, 0.0); arm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		arm.visibility_range_end = 520.0
		pn.add_child(arm)

		var head := MeshInstance3D.new(); head.mesh = head_box; head.material_override = _mat_box
		head.position = Vector3(-2.6, 5.55, 0.0); head.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		head.visibility_range_end = 520.0
		pn.add_child(head)

		# Dual-sided LED lenses so approaching AND departing sightlines read cleanly!
		var triad := {}
		var keys := ["r", "y", "g"]
		var ys := [6.03, 5.55, 5.07]
		for k_i in range(3):
			var lm_pair: Array[MeshInstance3D] = []
			for z_off in [-0.20, 0.20]:
				var lmi := MeshInstance3D.new()
				lmi.mesh = lens_sph
				lmi.position = Vector3(-2.6, ys[k_i], z_off)
				lmi.material_override = _mat_off
				lmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				lmi.visibility_range_end = 480.0
				pn.add_child(lmi)
				lm_pair.append(lmi)
			triad[keys[k_i]] = lm_pair
		(lens_refs[c["axis"]] as Array).append(triad)

	signals.append({
		"pos": center,
		"offset": phase_offset,
		"ns_mats": ns_mats,
		"ew_mats": ew_mats,
		"lens_refs": lens_refs,
		"ns_state": "g",
		"ew_state": "r",
	})

func tick(delta: float) -> void:
	_clock += delta
	_update_lights()

func _phase_for(t: float) -> String:
	var m := fposmod(t, CYCLE_LEN)
	if m < GREEN_END:
		return "g"
	elif m < AMBER_END:
		return "y"
	return "r"

func _update_lights() -> void:
	for s in signals:
		var t_ns := _clock + float(s["offset"])
		var ns_st := _phase_for(t_ns)
		# Opposite axis stays green only while N-S is red!
		var ew_st := _phase_for(t_ns + 13.5)
		if ns_st == s["ns_state"] and ew_st == s["ew_state"]:
			continue
		s["ns_state"] = ns_st
		s["ew_state"] = ew_st
		_apply_axis_state(s["lens_refs"]["ns"], s["ns_mats"], ns_st)
		_apply_axis_state(s["lens_refs"]["ew"], s["ew_mats"], ew_st)

func _apply_axis_state(triads: Array, mats: Dictionary, active_key: String) -> void:
	for triad_v in triads:
		var triad: Dictionary = triad_v
		for k in ["r", "y", "g"]:
			var mat: Material = mats[k] if k == active_key else _mat_off
			for lmi in (triad[k] as Array):
				(lmi as MeshInstance3D).material_override = mat

func should_stop(pos: Vector3, yaw: float) -> bool:
	# Check if vehicle is approaching any signal stop line (5..19m ahead) on a RED or AMBER light!
	var fwd := Vector2(sin(yaw), cos(yaw))
	var is_ns := absf(fwd.y) >= absf(fwd.x)
	for s in signals:
		var sp: Vector3 = s["pos"]
		var rel := Vector2(sp.x - pos.x, sp.z - pos.z)
		var d2 := rel.length_squared()
		if d2 > 625.0 or d2 < 25.0: # only check 5m .. 25m range
			continue
		var ahead := rel.dot(fwd)
		if ahead < 6.0 or ahead > 19.0:
			continue
		var lat := absf(rel.x * (-fwd.y) + rel.y * fwd.x)
		if lat > 14.0:
			continue
		var st: String = s["ns_state"] if is_ns else s["ew_state"]
		if st != "g":
			return true
	return false
