class_name PoliceVanManager
extends Node3D
## Hyderabad Traffic Police Patrol Van incident & blockage responder!
## - Dispatches automatically when the player crashes OR when vehicles form a prolonged blockage!
## - Features white/navy van body, alternating flashing RED & BLUE roof beacons, headlights & spinning wheels!
## - Drives briskly to the accident site, stops beside it to clear stalled/blocking traffic, then drives away!

signal status_message(speaker: String, text: String)

var active: bool = false
var state: String = "idle" # idle | arriving | clearing | leaving
var van_node: Node3D
var _wheels: Array[Node3D] = []
var _light_r: MeshInstance3D
var _light_b: MeshInstance3D
var _mat_r_on: StandardMaterial3D
var _mat_b_on: StandardMaterial3D
var _mat_off: StandardMaterial3D

var _pos: Vector3 = Vector3.ZERO
var _yaw: float = 0.0
var _target: Vector3 = Vector3.ZERO
var _leave_goal: Vector3 = Vector3.ZERO
var _state_timer: float = 0.0
var _flash_clock: float = 0.0
var _jam_timer: float = 0.0
var _city_ref: GachibowliCity
var _traffic_ref: TrafficManager

func setup(city: GachibowliCity, traffic: TrafficManager) -> void:
	_city_ref = city
	_traffic_ref = traffic
	_build_van()
	van_node.visible = false

func _make_mat(col: Color, rough: float = 0.4, met: float = 0.1) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = met
	return m

func _build_van() -> void:
	van_node = Node3D.new()
	van_node.name = "HyderabadPoliceVan"
	add_child(van_node)

	var white := _make_mat(Color("f4f6fa"), 0.35, 0.15)
	var navy := _make_mat(Color("163268"), 0.38, 0.25)
	var glass := _make_mat(Color("1e2c3f"), 0.12, 0.65)
	var dark := _make_mat(Color("1c1e22"), 0.85, 0.05)
	var chrome := _make_mat(Color("cfd4dc"), 0.25, 0.85)
	var tail := _make_mat(Color("d92626"), 0.3, 0.1); tail.emission_enabled = true; tail.emission = Color("ff2a2a"); tail.emission_energy_multiplier = 1.6
	var head := _make_mat(Color("fff6d2"), 0.2, 0.1); head.emission_enabled = true; head.emission = Color("fff0b8"); head.emission_energy_multiplier = 2.0

	_mat_r_on = StandardMaterial3D.new(); _mat_r_on.albedo_color = Color("ff2222"); _mat_r_on.emission_enabled = true; _mat_r_on.emission = Color("ff1e1e"); _mat_r_on.emission_energy_multiplier = 4.2
	_mat_b_on = StandardMaterial3D.new(); _mat_b_on.albedo_color = Color("1f7aff"); _mat_b_on.emission_enabled = true; _mat_b_on.emission = Color("1f7aff"); _mat_b_on.emission_energy_multiplier = 4.2
	_mat_off = _make_mat(Color("282c34"), 0.3, 0.2)

	# Main van chassis (+Z forward!)
	var body := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(1.98, 1.38, 4.45); body.mesh = bm; body.material_override = white; body.position = Vector3(0.0, 1.05, 0.0); van_node.add_child(body)
	var roof := MeshInstance3D.new(); var rm := BoxMesh.new(); rm.size = Vector3(1.92, 0.34, 3.65); roof.mesh = rm; roof.material_override = white; roof.position = Vector3(0.0, 1.88, -0.22); van_node.add_child(roof)
	# Signature Hyderabad Police navy stripe along both sides + front hood band
	for sx in [-1.01, 1.01]:
		var st := MeshInstance3D.new(); var sm := BoxMesh.new(); sm.size = Vector3(0.04, 0.30, 4.32); st.mesh = sm; st.material_override = navy; st.position = Vector3(sx, 0.96, 0.0); van_node.add_child(st)
	var hood_band := MeshInstance3D.new(); var hm := BoxMesh.new(); hm.size = Vector3(1.92, 0.24, 0.08); hood_band.mesh = hm; hood_band.material_override = navy; hood_band.position = Vector3(0.0, 1.02, 2.22); van_node.add_child(hood_band)
	# Windshield, rear door window & side windows
	var wind := MeshInstance3D.new(); var wm := BoxMesh.new(); wm.size = Vector3(1.76, 0.62, 0.08); wind.mesh = wm; wind.material_override = glass; wind.position = Vector3(0.0, 1.48, 2.02); wind.rotation_degrees.x = -14.0; van_node.add_child(wind)
	var rear_w := MeshInstance3D.new(); var rwm := BoxMesh.new(); rwm.size = Vector3(1.48, 0.50, 0.06); rear_w.mesh = rwm; rear_w.material_override = glass; rear_w.position = Vector3(0.0, 1.38, -2.26); van_node.add_child(rear_w)
	for sx in [-1.00, 1.00]:
		var sw := MeshInstance3D.new(); var swm := BoxMesh.new(); swm.size = Vector3(0.04, 0.46, 3.2); sw.mesh = swm; sw.material_override = glass; sw.position = Vector3(sx, 1.50, -0.15); van_node.add_child(sw)
	# Bumpers, headlights & taillights
	for sz in [-2.26, 2.26]:
		var bp := MeshInstance3D.new(); var bpm := BoxMesh.new(); bpm.size = Vector3(2.04, 0.24, 0.14); bp.mesh = bpm; bp.material_override = dark; bp.position = Vector3(0.0, 0.46, sz); van_node.add_child(bp)
	for sx in [-0.72, 0.72]:
		var hl := MeshInstance3D.new(); var hlm := BoxMesh.new(); hlm.size = Vector3(0.32, 0.18, 0.08); hl.mesh = hlm; hl.material_override = head; hl.position = Vector3(sx, 0.84, 2.23); van_node.add_child(hl)
		var tl := MeshInstance3D.new(); var tlm := BoxMesh.new(); tlm.size = Vector3(0.28, 0.22, 0.08); tl.mesh = tlm; tl.material_override = tail; tl.position = Vector3(sx, 0.92, -2.23); van_node.add_child(tl)

	# Roof flashing RED / BLUE lightbar!
	var bar_base := MeshInstance3D.new(); var bbm := BoxMesh.new(); bbm.size = Vector3(1.24, 0.12, 0.30); bar_base.mesh = bbm; bar_base.material_override = dark; bar_base.position = Vector3(0.0, 2.10, 0.75); van_node.add_child(bar_base)
	_light_r = MeshInstance3D.new(); var lm_mesh := BoxMesh.new(); lm_mesh.size = Vector3(0.48, 0.18, 0.28); _light_r.mesh = lm_mesh; _light_r.material_override = _mat_r_on; _light_r.position = Vector3(-0.34, 2.22, 0.75); van_node.add_child(_light_r)
	_light_b = MeshInstance3D.new(); _light_b.mesh = lm_mesh; _light_b.material_override = _mat_b_on; _light_b.position = Vector3(0.34, 2.22, 0.75); van_node.add_child(_light_b)

	# "POLICE" crisp label on both sides + rear door!
	for sx in [-1.04, 1.04]:
		var lbl := Label3D.new()
		lbl.text = "POLICE"
		lbl.font_size = 44
		lbl.pixel_size = 0.0085
		lbl.modulate = Color("fff8dc")
		lbl.outline_modulate = Color("0c1e44")
		lbl.outline_size = 8
		lbl.position = Vector3(sx, 0.96, -0.1)
		lbl.rotation_degrees.y = 90.0 if sx > 0.0 else -90.0
		van_node.add_child(lbl)
	var lbl_r := Label3D.new()
	lbl_r.text = "POLICE"
	lbl_r.font_size = 42
	lbl_r.pixel_size = 0.0075
	lbl_r.modulate = Color("fff8dc")
	lbl_r.outline_modulate = Color("0c1e44")
	lbl_r.outline_size = 8
	lbl_r.position = Vector3(0.0, 0.96, -2.29)
	lbl_r.rotation_degrees.y = 180.0
	van_node.add_child(lbl_r)

	# 4 rotating wheels
	var wc := CylinderMesh.new(); wc.top_radius = 0.36; wc.bottom_radius = 0.36; wc.height = 0.24
	var hc := CylinderMesh.new(); hc.top_radius = 0.18; hc.bottom_radius = 0.18; hc.height = 0.27
	for wp in [Vector3(-0.92, 0.36, 1.38), Vector3(0.92, 0.36, 1.38), Vector3(-0.92, 0.36, -1.35), Vector3(0.92, 0.36, -1.35)]:
		var wn := Node3D.new(); wn.position = wp; van_node.add_child(wn)
		var wt := MeshInstance3D.new(); wt.mesh = wc; wt.material_override = dark; wt.rotation_degrees.z = 90.0; wn.add_child(wt)
		var wh := MeshInstance3D.new(); wh.mesh = hc; wh.material_override = chrome; wh.rotation_degrees.z = 90.0; wn.add_child(wh)
		_wheels.append(wn)

	# Solid StaticBody3D collider so scooter bounces cleanly off the police van too!
	var sb := StaticBody3D.new()
	var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(1.98, 1.9, 4.45); cs.shape = bx; cs.position.y = 1.0
	sb.add_child(cs); van_node.add_child(sb)

func dispatch_to(incident_pos: Vector3, reason: String = "Accident") -> void:
	if active:
		return
	var snapped_inc := _city_ref.snap_to_road(incident_pos)
	var spawn_hint := Vector3(snapped_inc.x - 52.0, 0.0, snapped_inc.z - 68.0)
	var spawn_pt := _city_ref.snap_to_road(spawn_hint)
	if spawn_pt.distance_to(snapped_inc) < 28.0:
		spawn_pt = snapped_inc + Vector3(-65.0, 0.0, -45.0)
	_pos = Vector3(spawn_pt.x, 0.08, spawn_pt.z)
	# Stop cleanly offset beside the accident so we never park directly inside the player!
	_target = Vector3(snapped_inc.x + 3.4, 0.08, snapped_inc.z + 2.2)
	_leave_goal = snapped_inc + Vector3(160.0, 0.0, -140.0)
	_yaw = atan2(_target.x - _pos.x, _target.z - _pos.z)
	van_node.position = _pos
	van_node.rotation.y = _yaw
	van_node.visible = true
	active = true
	state = "arriving"
	_state_timer = 0.0
	VoiceManager.play_sfx("scooter_horn")
	status_message.emit("Traffic Police", "%s! Patrol van on the way to clear the road!" % reason)
	print("[POLICE] Dispatched for '%s' from %s -> %s" % [reason, _pos, _target])

func _check_traffic_blockage(delta: float, player_pos: Vector3) -> void:
	if active or _traffic_ref == null:
		return
	var stalled_pos := Vector3.ZERO
	var stalled_cnt := 0
	for v in _traffic_ref.vehicles:
		var np: Vector3 = (v["node"] as Node3D).position
		if np.distance_to(player_pos) > 120.0:
			continue
		if float(v["speed"]) < 0.35:
			stalled_cnt += 1
			stalled_pos += np
	if stalled_cnt >= 3:
		_jam_timer += delta
		if _jam_timer >= 4.5:
			_jam_timer = 0.0
			dispatch_to(stalled_pos / float(stalled_cnt), "Traffic blockage")
	else:
		_jam_timer = maxf(0.0, _jam_timer - delta * 1.5)

func tick(delta: float, player_pos: Vector3) -> void:
	if not active:
		_check_traffic_blockage(delta, player_pos)
		return

	# Flashing red/blue LED roof beacons!
	_flash_clock += delta
	var blink_a := int(_flash_clock * 7.5) % 2 == 0
	_light_r.material_override = _mat_r_on if blink_a else _mat_off
	_light_b.material_override = _mat_off if blink_a else _mat_b_on

	if state == "arriving":
		var d := Vector2(_target.x - _pos.x, _target.z - _pos.z)
		var dist := d.length()
		if dist < 5.5:
			state = "clearing"
			_state_timer = 3.2
			status_message.emit("Traffic Police", "Clearing the blockage — hold tight, bhai!")
		else:
			var t_yaw := atan2(d.x, d.y)
			_yaw = lerp_angle(_yaw, t_yaw, delta * 5.0)
			var sp := minf(16.5, dist * 1.8)
			_pos.x += sin(_yaw) * sp * delta
			_pos.z += cos(_yaw) * sp * delta
			for w in _wheels: w.rotate_x(sp * delta / 0.36)
	elif state == "clearing":
		_state_timer -= delta
		# Gently disperse any stalled traffic vehicles right around the accident site!
		for v in _traffic_ref.vehicles:
			var np: Vector3 = (v["node"] as Node3D).position
			if np.distance_to(_target) < 22.0 and float(v["speed"]) < 0.8:
				v["yield_timer"] = 0.0
				v["speed"] = 6.5
		if _state_timer <= 0.0:
			state = "leaving"
			_state_timer = 9.0
			status_message.emit("Traffic Police", "Road cleared! Drive safe!")
			print("[POLICE] Cleared blockage at %s — departing!" % _target)
	elif state == "leaving":
		_state_timer -= delta
		var d := Vector2(_leave_goal.x - _pos.x, _leave_goal.z - _pos.z)
		var t_yaw := atan2(d.x, d.y)
		_yaw = lerp_angle(_yaw, t_yaw, delta * 3.5)
		var sp := 15.0
		_pos.x += sin(_yaw) * sp * delta
		_pos.z += cos(_yaw) * sp * delta
		for w in _wheels: w.rotate_x(sp * delta / 0.36)
		if _state_timer <= 0.0 or _pos.distance_to(player_pos) > 210.0:
			active = false
			state = "idle"
			van_node.visible = false

	van_node.position = _pos
	van_node.rotation.y = _yaw
