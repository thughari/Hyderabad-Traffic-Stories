class_name TrafficManager
extends Node3D
## Dense, lively, dynamically-streamed Gachibowli traffic AI (52 real-OSM vehicles:
## cars, yellow-green Bajaj RE autos, and red-ivory TSRTC buses)!
## - Spawns immediately around the player's actual road position (no empty ghost town!)
## - Dynamically recycles vehicles > 480 m away onto real connected road edges near the player
## - Solid StaticBody3D / push-back bike collision response (never ghosts through traffic!)
## - Spinning wheels & left-hand-drive lane offset matching real Hyderabad roads!

const TARGET_VEHICLES := 52
const STREAM_RADIUS := 480.0
const MIN_SPAWN_DIST := 26.0
const MAX_SPAWN_DIST := 290.0

var vehicles: Array = []
var _city_ref: Node3D
var _auto_sc: PackedScene
var _bus_sc: PackedScene
var _car_sc: PackedScene
var _rng := RandomNumberGenerator.new()

func spawn_from_map(city: Node3D, anchor_pos: Vector3 = Vector3(980.0, 0.0, 148.0)) -> void:
	_city_ref = city
	_rng.seed = 20261229
	for c in get_children():
		c.queue_free()
	vehicles.clear()

	_auto_sc = ResourceLoader.load("res://assets/models/vehicles/auto_rickshaw.glb") as PackedScene
	_bus_sc = ResourceLoader.load("res://assets/models/vehicles/rtc_bus.glb") as PackedScene
	_car_sc = ResourceLoader.load("res://assets/models/vehicles/maruti_car.glb") as PackedScene

	# Seed lively traffic ring right around the player AND major Gachibowli arterial avenues!
	var kind_pool := ["car", "auto", "car", "auto", "car", "bus"]
	var attempts := 0
	var idx := 0
	while vehicles.size() < TARGET_VEHICLES and attempts < TARGET_VEHICLES * 8:
		attempts += 1
		var ang := _rng.randf() * TAU
		var dist := _rng.randf_range(MIN_SPAWN_DIST, MAX_SPAWN_DIST) if vehicles.size() < 28 else _rng.randf_range(80.0, 440.0)
		var seed_pos := Vector3(anchor_pos.x + cos(ang) * dist, 0.0, anchor_pos.z + sin(ang) * dist)
		var route: Array[Vector3] = city.build_route_from(seed_pos, 24, idx * 31 + 17)
		idx += 1
		if route.size() < 4:
			continue
		if route[0].distance_to(anchor_pos) < 20.0:
			continue
		if _too_close_to_any(route[0], 11.5):
			continue
		var kind: String = kind_pool[vehicles.size() % kind_pool.size()]
		_create_vehicle(kind, route, vehicles.size())

	print("[TRAFFIC] Spawned %d live Hyderabad vehicles around (%.0f, %.0f)!" % [vehicles.size(), anchor_pos.x, anchor_pos.z])

func _too_close_to_any(pos: Vector3, min_d: float, ignore_v: Variant = null) -> bool:
	var md2 := min_d * min_d
	for other in vehicles:
		if other == ignore_v:
			continue
		var op: Vector3 = other["pos"]
		var dx := op.x - pos.x
		var dz := op.z - pos.z
		if dx * dx + dz * dz < md2:
			return true
	return false

func _create_vehicle(kind: String, route: Array[Vector3], phase_idx: int) -> void:
	var res: PackedScene = _bus_sc if kind == "bus" else (_car_sc if kind == "car" else _auto_sc)
	if res == null:
		return
	var pivot := Node3D.new()
	var mesh := res.instantiate() as Node3D
	pivot.add_child(mesh)
	_apply_vehicle_clearcoat(mesh)
	_add_hyderabadi_plates_and_memes(pivot, kind, phase_idx)
	var wheels: Array[Node3D] = []
	_find_wheels(mesh, wheels)

	# Solid lightweight StaticBody3D box collider so the player scooter collides physically with traffic!
	var sb := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bx := BoxShape3D.new()
	if kind == "bus":
		bx.size = Vector3(2.4, 2.8, 9.2); cs.position = Vector3(0.0, 1.5, 0.0)
	elif kind == "car":
		bx.size = Vector3(1.75, 1.45, 3.8); cs.position = Vector3(0.0, 0.8, 0.0)
	else:
		bx.size = Vector3(1.3, 1.7, 2.45); cs.position = Vector3(0.0, 0.9, 0.0)
	cs.shape = bx
	sb.add_child(cs)
	pivot.add_child(sb)

	var p0 := route[0]
	var yaw0 := atan2(route[1].x - p0.x, route[1].z - p0.z)
	pivot.position = Vector3(p0.x, 0.08, p0.z)
	pivot.rotation.y = yaw0
	add_child(pivot)

	vehicles.append({
		"kind": kind,
		"node": pivot,
		"wheels": wheels,
		"wheel_r": 0.50 if kind == "bus" else (0.30 if kind == "car" else 0.24),
		"route": route,
		"wp_idx": 1,
		"pos": p0,
		"yaw": yaw0,
		"base_speed": 6.6 if kind == "bus" else (9.8 if kind == "car" else 8.2),
		"speed": 6.0 if kind == "bus" else 8.4,
		"radius": 2.9 if kind == "bus" else (1.9 if kind == "car" else 1.45),
		"half_w": 1.25 if kind == "bus" else (0.92 if kind == "car" else 0.68),
		"half_l": 4.65 if kind == "bus" else (1.95 if kind == "car" else 1.28),
		"yield_timer": 0.0,
		"in_drama": false,
		"phase": float(phase_idx) * 0.73,
		"lane_off": 2.8 if (phase_idx % 2 == 0) else 1.2,
	})

func _respawn_near(v: Dictionary, player_pos: Vector3) -> void:
	if _city_ref == null:
		return
	for _t in range(8):
		var ang := _rng.randf() * TAU
		var dist := _rng.randf_range(105.0, 340.0)
		var sp := Vector3(player_pos.x + cos(ang) * dist, 0.0, player_pos.z + sin(ang) * dist)
		var route: Array[Vector3] = _city_ref.build_route_from(sp, 24, _rng.randi() % 99999)
		if route.size() >= 4 and route[0].distance_to(player_pos) > 52.0 and not _too_close_to_any(route[0], 11.5, v):
			v["route"] = route
			v["wp_idx"] = 1
			v["pos"] = route[0]
			v["yaw"] = atan2(route[1].x - route[0].x, route[1].z - route[0].z)
			return

func _find_wheels(node: Node, out: Array[Node3D]) -> void:
	if node is Node3D and str(node.name).begins_with("Wheel"):
		out.append(node as Node3D)
	for ch in node.get_children():
		_find_wheels(ch, out)

func _apply_vehicle_clearcoat(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var nm := str(mi.name).to_lower()
		if not nm.contains("tire") and not nm.contains("wheel") and not nm.contains("glass") and not nm.contains("window") and (nm.contains("body") or nm.contains("roof") or nm.contains("hood") or nm.contains("door") or nm.contains("panel") or nm.contains("cabin") or nm.contains("skirt")):
			var src := mi.get_active_material(0)
			if src is StandardMaterial3D:
				var m := (src as StandardMaterial3D).duplicate() as StandardMaterial3D
				m.clearcoat_enabled = true
				m.clearcoat = 0.78
				m.clearcoat_roughness = 0.16
				mi.material_override = m
	for ch in node.get_children():
		_apply_vehicle_clearcoat(ch)

func _add_hyderabadi_plates_and_memes(pivot: Node3D, kind: String, idx: int) -> void:
	# Updated Telangana TG09 license plates (yellow commercial / white private)
	var p_path := "res://assets/textures/hyd_polish/tg09_plate_yellow.png" if kind in ["auto", "bus"] else "res://assets/textures/hyd_polish/tg09_plate_white.png"
	var p_tex := ResourceLoader.load(p_path) as Texture2D if ResourceLoader.exists(p_path) else null
	if p_tex != null:
		var pm := StandardMaterial3D.new(); pm.albedo_texture = p_tex; pm.roughness = 0.35
		var pq := QuadMesh.new(); pq.size = Vector2(0.56, 0.15) if kind != "bus" else Vector2(0.72, 0.20)
		var pz := -1.24 if kind == "auto" else (-1.94 if kind == "car" else -4.64)
		var py := 0.44 if kind == "auto" else (0.50 if kind == "car" else 0.72)
		var pl := MeshInstance3D.new(); pl.mesh = pq; pl.material_override = pm
		pl.position = Vector3(0.0, py, pz); pl.rotation_degrees.y = 180.0
		pivot.add_child(pl)

	# Classic Hyderabadi Auto-Rickshaw Rear Bumper Memes ("HORN KOTTU DAARI ISTA" / "JALO MAT BARABARI KARO")!
	if kind == "auto":
		var mp := "res://assets/textures/hyd_polish/auto_meme_telugu.png" if (idx % 2 == 0) else "res://assets/textures/hyd_polish/auto_meme_hindi.png"
		var mt := ResourceLoader.load(mp) as Texture2D if ResourceLoader.exists(mp) else null
		if mt != null:
			var mm := StandardMaterial3D.new(); mm.albedo_texture = mt; mm.roughness = 0.45
			var mq := QuadMesh.new(); mq.size = Vector2(1.06, 0.22)
			var ban := MeshInstance3D.new(); ban.mesh = mq; ban.material_override = mm
			ban.position = Vector3(0.0, 0.96, -1.26); ban.rotation_degrees.y = 180.0
			pivot.add_child(ban)

func yield_near(pos: Vector3, radius: float = 18.0) -> void:
	for v in vehicles:
		if not bool(v["in_drama"]) and (v["pos"] as Vector3).distance_to(pos) < radius:
			v["yield_timer"] = 2.0

func update_traffic(delta: float, player_pos: Vector3, _drama_active: bool, _drama_pos: Vector3, signal_mgr: TrafficSignalManager = null) -> void:
	var t_now := Time.get_ticks_msec() / 1000.0
	for v in vehicles:
		var pos: Vector3 = v["pos"]
		# Recycle far-away traffic cleanly around the player so Gachibowli streets ALWAYS stay busy!
		if pos.distance_to(player_pos) > STREAM_RADIUS:
			_respawn_near(v, player_pos)
			pos = v["pos"]

		v["yield_timer"] = maxf(0.0, float(v["yield_timer"]) - delta)
		var route: Array[Vector3] = v["route"]
		var wp_idx: int = v["wp_idx"]
		var tgt: Vector3 = route[wp_idx]
		var d := Vector2(tgt.x - pos.x, tgt.z - pos.z)
		if d.length() < 3.5:
			wp_idx = (wp_idx + 1) % route.size()
			v["wp_idx"] = wp_idx
			tgt = route[wp_idx]
			d = Vector2(tgt.x - pos.x, tgt.z - pos.z)

		var target_yaw := atan2(d.x, d.y)
		v["yaw"] = lerp_angle(float(v["yaw"]), target_yaw, delta * 4.5)

		# Brake smoothly for: 1) player directly ahead in SAME lane, 2) red/amber traffic light, 3) vehicle ahead!
		var yaw: float = v["yaw"]
		var node_pos: Vector3 = (v["node"] as Node3D).position
		var fwd_v := Vector2(sin(yaw), cos(yaw))
		var p_rel := Vector2(player_pos.x - node_pos.x, player_pos.z - node_pos.z)
		var p_ahead := p_rel.dot(fwd_v)
		var p_lat := absf(p_rel.x * (-fwd_v.y) + p_rel.y * fwd_v.x)
		var stop := (player_pos.y < 2.8 and p_ahead > 0.2 and p_ahead < float(v["half_l"]) + 4.8 and p_lat < float(v["half_w"]) + 1.15)
		if not stop and signal_mgr != null and signal_mgr.should_stop(node_pos, yaw):
			stop = true
		var slow_ahead := false
		if not stop:
			for other in vehicles:
				if other == v:
					continue
				var op: Vector3 = (other["node"] as Node3D).position
				var rel := Vector2(op.x - node_pos.x, op.z - node_pos.z)
				var rd2 := rel.length_squared()
				if rd2 > 225.0:
					continue
				var ahead := rel.dot(fwd_v)
				if ahead > 0.0 and ahead < float(v["half_l"]) + float(other["half_l"]) + 5.8:
					var lat := absf(rel.x * (-fwd_v.y) + rel.y * fwd_v.x)
					if lat < float(v["half_w"]) + float(other["half_w"]) + 0.9:
						if ahead < float(v["half_l"]) + float(other["half_l"]) + 2.4:
							stop = true
						else:
							slow_ahead = true
						break
		var desired_sp := 0.0 if stop else (float(v["base_speed"]) * (0.42 if float(v["yield_timer"]) > 0.0 or slow_ahead else 1.0))
		v["speed"] = lerpf(float(v["speed"]), desired_sp, delta * (8.0 if stop else 4.2))

		var sp: float = v["speed"]
		pos.x += sin(yaw) * sp * delta
		pos.z += cos(yaw) * sp * delta
		v["pos"] = pos

		# Wider Indian left-hand multi-lane offset along travel direction
		var lane: float = v["lane_off"]
		var rx := -cos(yaw) * lane
		var rz := sin(yaw) * lane
		var node: Node3D = v["node"]
		var bob := sin(t_now * 10.0 + float(v["phase"])) * minf(0.025, sp * 0.003)
		node.position = Vector3(pos.x + rx, 0.08 + bob, pos.z + rz)
		node.rotation.y = yaw

		var wr: float = v["wheel_r"]
		for w in v["wheels"]:
			(w as Node3D).rotate_x(sp * delta / wr)

	# Solid vehicle-vs-vehicle separation pass (IMPOSSIBLE for autos to merge inside cars/buses!)
	_separate_vehicles()

func _separate_vehicles() -> void:
	var n := vehicles.size()
	for i in range(n):
		var a: Dictionary = vehicles[i]
		var na: Node3D = a["node"]
		var ra := float(a["radius"]) + 0.35
		for j in range(i + 1, n):
			var b: Dictionary = vehicles[j]
			var nb: Node3D = b["node"]
			var rb := float(b["radius"]) + 0.35
			var min_d := ra + rb
			var dx := nb.position.x - na.position.x
			var dz := nb.position.z - na.position.z
			var d2 := dx * dx + dz * dz
			if d2 >= min_d * min_d:
				continue
			var d := sqrt(maxf(0.0001, d2))
			var nx := dx / d if d2 > 0.0001 else 1.0
			var nz := dz / d if d2 > 0.0001 else 0.0
			var push := (min_d - d) * 0.52
			var ap: Vector3 = a["pos"]
			var bp: Vector3 = b["pos"]
			ap.x -= nx * push; ap.z -= nz * push
			bp.x += nx * push; bp.z += nz * push
			a["pos"] = ap; b["pos"] = bp
			na.position.x -= nx * push; na.position.z -= nz * push
			nb.position.x += nx * push; nb.position.z += nz * push
			a["speed"] = float(a["speed"]) * 0.5
			b["speed"] = float(b["speed"]) * 0.5

func resolve_scooter_collision(scooter: ScooterController) -> void:
	# Exact oriented bounding-box (OBB) vs scooter capsule separation + realistic momentum response!
	if scooter.global_position.y > 2.8:
		return # scooter is safely up on an elevated flyover above ground traffic!
	var sp := scooter.global_position
	var sr := 0.62
	for v in vehicles:
		var node: Node3D = v["node"]
		var vp := node.position
		var dx := sp.x - vp.x
		var dz := sp.z - vp.z
		if dx * dx + dz * dz > 42.0:
			continue
		var vyaw: float = v["yaw"]
		var cv := cos(vyaw)
		var sv := sin(vyaw)
		# Transform scooter center into vehicle's local XZ frame (+Z forward, +X right)
		var local_x := dx * cv - dz * sv
		var local_z := dx * sv + dz * cv
		var hw := float(v["half_w"])
		var hl := float(v["half_l"])
		var cx := clampf(local_x, -hw, hw)
		var cz := clampf(local_z, -hl, hl)
		var ex := local_x - cx
		var ez := local_z - cz
		var dist2 := ex * ex + ez * ez
		if dist2 >= sr * sr:
			continue
		var local_n := Vector2.ZERO
		var pen := 0.0
		if dist2 > 0.0001:
			var dist := sqrt(dist2)
			local_n = Vector2(ex / dist, ez / dist)
			pen = sr - dist
		else:
			# Inside box: push out through nearest face
			var ox := hw - absf(local_x)
			var oz := hl - absf(local_z)
			if ox < oz:
				local_n = Vector2(signf(local_x) if absf(local_x) > 0.001 else 1.0, 0.0)
				pen = ox + sr
			else:
				local_n = Vector2(0.0, signf(local_z) if absf(local_z) > 0.001 else 1.0)
				pen = oz + sr
		# Rotate contact normal back to world XZ
		var wn := Vector3(local_n.x * cv + local_n.y * sv, 0.0, -local_n.x * sv + local_n.y * cv).normalized()
		scooter.global_position += wn * (pen + 0.08)
		var rel_v := Vector3(sin(scooter.yaw) * scooter.speed - sv * float(v["speed"]), 0.0, cos(scooter.yaw) * scooter.speed - cv * float(v["speed"]))
		var impact_speed := maxf(2.0, -rel_v.dot(wn))
		scooter.apply_external_bump(wn, clampf(impact_speed * 0.65, 2.2, 8.8))
		# Traffic vehicle brakes sharply right on impact instead of plowing through you!
		v["speed"] = 0.0
		v["yield_timer"] = 1.8
		return
