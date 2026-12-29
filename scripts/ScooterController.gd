class_name ScooterController
extends CharacterBody3D
## Player delivery scooter controller (CharacterBody3D) for Blender v2 scooter GLB.
## - Natively +Z forward in Godot (zero PI rotation hacks!) with spinning wheels!
## - Real solid slope/bridge/flyover ramp climbing physics (`floor_max_angle`, `floor_snap_length`, real gravity!)
## - Smooth pitch alignment to bridge ramp normals + wall/pier slide collision + gentle vehicle bump deflection!

signal honked(is_spam: bool)
signal collided(strength: float, world_pos: Vector3)
signal crashed(world_pos: Vector3, reason: String)

const GRAVITY := 26.0

var speed: float = 0.0
var yaw: float = PI
var steer_visual: float = 0.0
var bump_grace: float = 0.0
var honk_cooldown: float = 0.0
var _honk_times: Array[float] = []
var _model: Node3D
var _wheels: Array[Node3D] = []
var active: bool = false
var _last_impact_ms: int = 0
var _last_speed: float = 0.0

# Rider fall-off, stand-up, walk-back & pick-up-bike recovery animation!
var is_fallen: bool = false
var _fall_timer: float = 0.0
var _fall_phase: int = 0 # 0=tumble/slide, 1=lie&stand, 2=walk back to bike, 3=lift bike & mount
var _fall_grace: float = 0.0
var _fall_side: float = 1.0
var _rider_nodes: Array[Node3D] = []
var _rider_rig: Node3D
var _rider_arm_l: Node3D
var _rider_arm_r: Node3D
var _rider_leg_l: Node3D
var _rider_leg_r: Node3D
var _rider_pos: Vector3 = Vector3.ZERO
var _rider_start: Vector3 = Vector3.ZERO
var _rider_target: Vector3 = Vector3.ZERO

var touch_throttle: float = 0.0
var touch_steer: float = 0.0

func _ready() -> void:
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.62
	cap.height = 1.50
	col.shape = cap
	col.position.y = 0.78
	add_child(col)

	# Tune CharacterBody3D for crisp riding up/down concrete flyover ramps & solid pier hits!
	floor_max_angle = deg_to_rad(42.0)
	floor_snap_length = 0.85
	floor_stop_on_slope = true
	floor_constant_speed = true
	wall_min_slide_angle = deg_to_rad(12.0)
	max_slides = 6
	safe_margin = 0.04

	var scene := ResourceLoader.load("res://assets/models/vehicles/player_scooter.glb") as PackedScene
	if scene != null:
		_model = scene.instantiate() as Node3D
		add_child(_model)
		_find_wheels(_model)
		_find_rider_nodes(_model)
		_apply_clearcoat_paint(_model)
	_build_fallen_rider_rig()

	var beam := SpotLight3D.new()
	beam.light_color = Color("fff0c8")
	beam.light_energy = 1.6
	beam.spot_range = 18.0
	beam.spot_angle = 34.0
	beam.position = Vector3(0.0, 1.07, 0.72)
	beam.rotation_degrees = Vector3(-12.0, 180.0, 0.0)
	add_child(beam)

func _find_wheels(node: Node) -> void:
	if node is Node3D and str(node.name).begins_with("Wheel"):
		_wheels.append(node as Node3D)
	for ch in node.get_children():
		_find_wheels(ch)

func _find_rider_nodes(node: Node) -> void:
	var nm := str(node.name)
	if node is Node3D and (nm in ["RiderTorso", "Helmet", "Visor"] or nm.begins_with("Arm_") or nm.begins_with("Thigh_") or nm.begins_with("Shin_")):
		_rider_nodes.append(node as Node3D)
	for ch in node.get_children():
		_find_rider_nodes(ch)

func _apply_clearcoat_paint(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var nm := str(mi.name).to_lower()
		if nm.contains("chassis") or nm.contains("apron") or nm.contains("panel") or nm.contains("fender") or nm.contains("cowl") or nm.contains("helmet") or nm.contains("visor"):
			var src := mi.get_active_material(0)
			if src is StandardMaterial3D:
				var m := (src as StandardMaterial3D).duplicate() as StandardMaterial3D
				m.clearcoat_enabled = true
				m.clearcoat = 0.85
				m.clearcoat_roughness = 0.14
				mi.material_override = m
		elif nm.contains("headlamp"):
			var hm := StandardMaterial3D.new()
			hm.albedo_color = Color("fff6d4")
			hm.emission_enabled = true; hm.emission = Color("ffefba"); hm.emission_energy_multiplier = 2.6
			mi.material_override = hm
		elif nm.contains("taillamp"):
			var tm := StandardMaterial3D.new()
			tm.albedo_color = Color("ff2e2e")
			tm.emission_enabled = true; tm.emission = Color("ff2424"); tm.emission_energy_multiplier = 2.4
			mi.material_override = tm
	for ch in node.get_children():
		_apply_clearcoat_paint(ch)

func _build_fallen_rider_rig() -> void:
	_rider_rig = Node3D.new()
	_rider_rig.name = "FallenRiderRig"
	_rider_rig.visible = false
	_rider_rig.top_level = true

	var shirt := StandardMaterial3D.new(); shirt.albedo_color = Color("5ca4d8"); shirt.roughness = 0.85
	var jeans := StandardMaterial3D.new(); jeans.albedo_color = Color("2b3446"); jeans.roughness = 0.90
	var helm := StandardMaterial3D.new(); helm.albedo_color = Color("f4a261"); helm.roughness = 0.35
	var visor := StandardMaterial3D.new(); visor.albedo_color = Color("1f2a38"); visor.roughness = 0.15

	var torso := MeshInstance3D.new(); var tb := BoxMesh.new(); tb.size = Vector3(0.42, 0.56, 0.24); torso.mesh = tb; torso.material_override = shirt; torso.position.y = 1.04; _rider_rig.add_child(torso)
	var head := MeshInstance3D.new(); var hs := SphereMesh.new(); hs.radius = 0.17; hs.height = 0.34; head.mesh = hs; head.material_override = helm; head.position.y = 1.50; _rider_rig.add_child(head)
	var vs := MeshInstance3D.new(); var vb := BoxMesh.new(); vb.size = Vector3(0.26, 0.12, 0.12); vs.mesh = vb; vs.material_override = visor; vs.position = Vector3(0.0, 1.50, 0.14); _rider_rig.add_child(vs)

	var arm_m := BoxMesh.new(); arm_m.size = Vector3(0.12, 0.48, 0.12)
	_rider_arm_l = Node3D.new(); _rider_arm_l.position = Vector3(-0.28, 1.24, 0.0); _rider_rig.add_child(_rider_arm_l)
	var al_mi := MeshInstance3D.new(); al_mi.mesh = arm_m; al_mi.material_override = shirt; al_mi.position.y = -0.22; _rider_arm_l.add_child(al_mi)
	_rider_arm_r = Node3D.new(); _rider_arm_r.position = Vector3(0.28, 1.24, 0.0); _rider_rig.add_child(_rider_arm_r)
	var ar_mi := MeshInstance3D.new(); ar_mi.mesh = arm_m; ar_mi.material_override = shirt; ar_mi.position.y = -0.22; _rider_arm_r.add_child(ar_mi)

	var leg_m := BoxMesh.new(); leg_m.size = Vector3(0.15, 0.66, 0.16)
	_rider_leg_l = Node3D.new(); _rider_leg_l.position = Vector3(-0.11, 0.72, 0.0); _rider_rig.add_child(_rider_leg_l)
	var ll_mi := MeshInstance3D.new(); ll_mi.mesh = leg_m; ll_mi.material_override = jeans; ll_mi.position.y = -0.34; _rider_leg_l.add_child(ll_mi)
	_rider_leg_r = Node3D.new(); _rider_leg_r.position = Vector3(0.11, 0.72, 0.0); _rider_rig.add_child(_rider_leg_r)
	var lr_mi := MeshInstance3D.new(); lr_mi.mesh = leg_m; lr_mi.material_override = jeans; lr_mi.position.y = -0.34; _rider_leg_r.add_child(lr_mi)
	add_child(_rider_rig)

func trigger_fall(eject_dir: Vector3, reason: String = "Hard crash") -> void:
	if is_fallen or _fall_grace > 0.0:
		return
	is_fallen = true
	_fall_timer = 0.0
	_fall_phase = 0
	speed = 0.0
	velocity = Vector3.ZERO
	_fall_side = 1.0 if (randi() % 2 == 0) else -1.0
	for rn in _rider_nodes:
		rn.visible = false
	var ed := Vector3(eject_dir.x, 0.0, eject_dir.z)
	if ed.length_squared() < 0.01:
		ed = Vector3(sin(yaw), 0.0, cos(yaw))
	ed = ed.normalized()
	_rider_start = global_position + Vector3(0.0, 0.08, 0.0)
	_rider_target = _rider_start + ed * 3.1
	_rider_pos = _rider_start
	_rider_rig.position = _rider_pos
	_rider_rig.rotation = Vector3(0.0, atan2(ed.x, ed.z), 0.0)
	_rider_rig.visible = true
	VoiceManager.play_sfx("pothole_thud")
	crashed.emit(global_position, reason)

func _tick_fall(delta: float) -> void:
	_fall_timer += delta
	var ground_y := global_position.y - 0.05
	if _fall_phase == 0:
		# 0.0..0.55s: Bike tips sideways while rider tumbles forward onto the road!
		var t := clampf(_fall_timer / 0.55, 0.0, 1.0)
		var ease_t := 1.0 - pow(1.0 - t, 2.0)
		if _model != null:
			_model.rotation.z = lerpf(0.0, _fall_side * 1.28, ease_t)
			_model.position.y = lerpf(0.0, 0.26, ease_t)
		_rider_pos = _rider_start.lerp(_rider_target, ease_t)
		_rider_pos.y = ground_y + sin(t * PI) * 0.85
		_rider_rig.position = _rider_pos
		_rider_rig.rotation.x = ease_t * 1.50 # tumbling flat onto asphalt
		if _fall_timer >= 0.55:
			_fall_phase = 1
			_fall_timer = 0.0
	elif _fall_phase == 1:
		# 0.0..0.65s: Rider gets back up onto their feet!
		var t := clampf(_fall_timer / 0.65, 0.0, 1.0)
		_rider_pos.y = ground_y
		_rider_rig.position = _rider_pos
		_rider_rig.rotation.x = lerpf(1.50, 0.0, t)
		if _fall_timer >= 0.65:
			_fall_phase = 2
			_fall_timer = 0.0
	elif _fall_phase == 2:
		# Walk/jog briskly right back to the fallen scooter with swinging arms & legs!
		var to_bike := Vector3(global_position.x - _rider_pos.x, 0.0, global_position.z - _rider_pos.z)
		var dist := to_bike.length()
		if dist < 0.75:
			_fall_phase = 3
			_fall_timer = 0.0
		else:
			var dir := to_bike / dist
			_rider_pos += dir * 3.8 * delta
			_rider_pos.y = ground_y
			_rider_rig.position = _rider_pos
			_rider_rig.rotation = Vector3(0.0, atan2(dir.x, dir.z), 0.0)
			var swing := sin(_fall_timer * 13.0) * 0.68
			_rider_leg_l.rotation.x = swing; _rider_leg_r.rotation.x = -swing
			_rider_arm_l.rotation.x = -swing; _rider_arm_r.rotation.x = swing
	else:
		# Lift fallen scooter upright & hop back on!
		var t := clampf(_fall_timer / 0.55, 0.0, 1.0)
		if _model != null:
			_model.rotation.z = lerpf(_fall_side * 1.28, 0.0, t)
			_model.position.y = lerpf(0.26, 0.0, t)
		_rider_leg_l.rotation.x = 0.0; _rider_leg_r.rotation.x = 0.0
		_rider_arm_l.rotation.x = lerpf(-0.6, 0.0, t); _rider_arm_r.rotation.x = lerpf(-0.6, 0.0, t)
		if _fall_timer >= 0.55:
			is_fallen = false
			_fall_grace = 1.9
			_rider_rig.visible = false
			for rn in _rider_nodes:
				rn.visible = true
			if _model != null:
				_model.rotation.z = 0.0
				_model.position.y = 0.0

func place_at(pos: Vector3, facing_yaw: float) -> void:
	global_position = Vector3(pos.x, maxf(0.22, pos.y + 0.14), pos.z)
	yaw = facing_yaw
	rotation.y = yaw
	speed = 0.0
	velocity = Vector3.ZERO
	if _model != null:
		_model.rotation.x = 0.0
		_model.rotation.z = 0.0
		_model.position.y = 0.0
	is_fallen = false
	_fall_grace = 0.0
	if _rider_rig != null:
		_rider_rig.visible = false
	for rn in _rider_nodes:
		rn.visible = true

func apply_external_bump(push_dir: Vector3, bounce_speed: float = 5.0) -> void:
	var n := Vector3(push_dir.x, 0.0, push_dir.z)
	if n.length_squared() < 0.001:
		return
	n = n.normalized()
	global_position += n * clampf(0.18 + bounce_speed * 0.04, 0.18, 0.55)
	speed = lerpf(speed, -speed * 0.25, 0.55)
	velocity.x += n.x * bounce_speed
	velocity.z += n.z * bounce_speed
	var now_ms := Time.get_ticks_msec()
	if now_ms - _last_impact_ms > 360:
		_last_impact_ms = now_ms
		VoiceManager.play_sfx("pothole_thud")
		var str_v := clampf(bounce_speed / 12.0, 0.2, 1.0)
		collided.emit(str_v, global_position)
		if bounce_speed >= 4.2:
			trigger_fall(n, "Vehicle collision")

func tick(delta: float, on_road: bool) -> void:
	honk_cooldown = maxf(0.0, honk_cooldown - delta)
	bump_grace = maxf(0.0, bump_grace - delta)
	_fall_grace = maxf(0.0, _fall_grace - delta)
	if is_fallen:
		_tick_fall(delta)
		return
	if not active:
		return

	var thr := Input.get_axis("brake", "accelerate")
	if absf(touch_throttle) > 0.05:
		thr = touch_throttle
	var steer := Input.get_axis("steer_right", "steer_left")
	if absf(touch_steer) > 0.05:
		steer = touch_steer

	var max_fwd := 25.0 if on_road else 15.5
	var max_rev := -8.5
	if absf(thr) > 0.05:
		speed = clampf(speed + thr * 30.0 * delta, max_rev, max_fwd)
	else:
		var drag := 18.0 * delta
		speed = 0.0 if absf(speed) <= drag else speed - signf(speed) * drag

	var flip := -1.0 if speed < -1.2 else 1.0
	yaw = wrapf(yaw + steer * 2.25 * flip * delta, -PI, PI)
	rotation.y = yaw

	var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
	velocity.x = fwd.x * speed
	velocity.z = fwd.z * speed

	# Real gravity so the scooter lands solidly on elevated flyover decks & ground roads!
	_last_speed = speed
	if is_on_floor():
		if velocity.y < 0.0:
			velocity.y = -0.5 # gentle stickiness down ramps
	else:
		velocity.y = maxf(-32.0, velocity.y - GRAVITY * delta)

	move_and_slide()

	# Realistic angle- & speed-proportional wall / pier / Jersey-barrier / building collision!
	if is_on_wall() and absf(_last_speed) > 1.2:
		var hit_n := get_wall_normal()
		hit_n.y = 0.0
		if hit_n.length_squared() > 0.001:
			hit_n = hit_n.normalized()
			var travel_dir := fwd if _last_speed >= 0.0 else -fwd
			var approach := clampf(-(travel_dir.x * hit_n.x + travel_dir.z * hit_n.z), 0.0, 1.0)
			if approach > 0.14:
				var impact_mag := absf(_last_speed) * approach
				# Glancing barrier scrape preserves most momentum; head-on rebounds realistically!
				if approach < 0.42:
					speed = _last_speed * clampf(1.0 - approach * 0.45, 0.72, 0.94)
					global_position += hit_n * 0.04
				else:
					speed = -_last_speed * clampf(0.18 + (1.0 - approach) * 0.16, 0.14, 0.34)
					global_position += hit_n * minf(0.28, 0.08 + impact_mag * 0.012)
				if _model != null:
					var side_sign := signf(hit_n.x * cos(yaw) - hit_n.z * sin(yaw))
					_model.rotation.z += side_sign * clampf(impact_mag * 0.018, 0.04, 0.24)
				var now_ms := Time.get_ticks_msec()
				if impact_mag > 2.2 and now_ms - _last_impact_ms > 340:
					_last_impact_ms = now_ms
					VoiceManager.play_sfx("pothole_thud")
					var str_w := clampf(impact_mag / 18.0, 0.15, 1.0)
					collided.emit(str_w, global_position)
					if impact_mag >= 7.8:
						trigger_fall(hit_n, "Crash into barrier")

	# Safety floor clamp strictly against falling beneath the world
	if global_position.y < 0.05:
		global_position.y = 0.05
		velocity.y = 0.0

	# Natural banking lean into turns + pitch matching flyover ramp slope!
	steer_visual = lerpf(steer_visual, steer, delta * 10.0)
	if _model != null:
		_model.rotation.z = lerpf(_model.rotation.z, -steer * minf(1.0, absf(speed) / 14.0) * 0.18, delta * 8.0)
		var target_pitch := 0.0
		if is_on_floor():
			var fn := get_floor_normal()
			var slope := fwd.dot(fn)
			target_pitch = clampf(asin(clampf(slope, -0.5, 0.5)), -0.35, 0.35)
		_model.rotation.x = lerpf(_model.rotation.x, target_pitch, delta * 10.0)

	# Spin front & rear alloy wheels realistically
	for w in _wheels:
		w.rotate_x(speed * delta / 0.25)

	if Input.is_action_just_pressed("honk"):
		trigger_honk()

func trigger_honk() -> void:
	if honk_cooldown > 0.0 or not active:
		return
	honk_cooldown = 0.25
	var now := Time.get_ticks_msec() / 1000.0
	var fresh: Array[float] = []
	for t in _honk_times:
		if now - t < 2.6:
			fresh.append(t)
	fresh.append(now)
	_honk_times = fresh
	var is_spam := _honk_times.size() >= 4
	VoiceManager.play_sfx("scooter_horn")
	if is_spam:
		VoiceManager.play_voice("spam_honk")
		_honk_times = [now]
	honked.emit(is_spam)
