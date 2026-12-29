class_name TrafficManager
extends Node3D
## Spawns and updates real-OSM-routed auto-rickshaws, TSRTC city buses, and compact hatchbacks!
## Every Blender v2 GLB natively faces +Z FORWARD in Godot (zero PI rotation hacks!), with spinning wheels!

var vehicles: Array = []

func spawn_from_map(city: HyderabadCityV2) -> void:
	for c in get_children():
		c.queue_free()
	vehicles.clear()

	var auto_sc := ResourceLoader.load("res://assets/models/vehicles/auto_rickshaw.glb") as PackedScene
	var bus_sc := ResourceLoader.load("res://assets/models/vehicles/rtc_bus.glb") as PackedScene
	var car_sc := ResourceLoader.load("res://assets/models/vehicles/maruti_car.glb") as PackedScene

	var seeds := [
		[Vector3(0, 0, -45), "auto"], [Vector3(32, 0, -12), "auto"],
		[Vector3(-45, 0, -25), "car"], [Vector3(-12, 0, 48), "bus"],
		[Vector3(25, 0, -110), "auto"], [Vector3(-60, 0, -80), "car"],
		[Vector3(48, 0, -195), "auto"], [Vector3(10, 0, -240), "bus"],
		[Vector3(-110, 0, 60), "auto"], [Vector3(75, 0, 25), "car"],
		[Vector3(-130, 0, -90), "auto"], [Vector3(20, 0, 80), "auto"],
		[Vector3(-20, 0, -150), "car"], [Vector3(60, 0, -150), "auto"],
		[Vector3(0, 0, -180), "auto"], [Vector3(-50, 0, 20), "bus"],
		[Vector3(-90, 0, -20), "auto"], [Vector3(110, 0, -60), "car"]
	]

	for i in range(seeds.size()):
		var seed_pos: Vector3 = seeds[i][0]
		var kind: String = seeds[i][1]
		var route := city.build_route_from(seed_pos, 26, i * 17 + 13)
		if route.size() < 3 or route[0].distance_to(Vector3(-4.0, 0.0, 46.0)) < 16.0:
			continue
		var res: PackedScene = bus_sc if kind == "bus" else (car_sc if kind == "car" else auto_sc)
		if res == null:
			continue
		var pivot := Node3D.new()
		var mesh := res.instantiate() as Node3D
		# All Blender v2 vehicles natively face +Z forward!
		pivot.add_child(mesh)
		var wheels: Array[Node3D] = []
		_find_wheels(mesh, wheels)

		pivot.position = route[0]
		add_child(pivot)
		vehicles.append({
			"kind": kind,
			"node": pivot,
			"mesh": mesh,
			"wheels": wheels,
			"wheel_r": 0.50 if kind == "bus" else (0.30 if kind == "car" else 0.24),
			"route": route,
			"wp_idx": 1,
			"pos": route[0],
			"yaw": atan2(route[1].x - route[0].x, route[1].z - route[0].z),
			"base_speed": 6.2 if kind == "bus" else (8.6 if kind == "car" else 7.6),
			"speed": 6.0,
			"radius": 2.6 if kind == "bus" else (1.8 if kind == "car" else 1.4),
			"yield_timer": 0.0,
			"in_drama": false,
			"phase": float(i) * 0.9
		})

func _find_wheels(node: Node, out: Array[Node3D]) -> void:
	if node is Node3D and str(node.name).begins_with("Wheel"):
		out.append(node as Node3D)
	for ch in node.get_children():
		_find_wheels(ch, out)

func yield_near(pos: Vector3, radius: float = 16.0) -> void:
	for v in vehicles:
		if not v["in_drama"] and (v["pos"] as Vector3).distance_to(pos) < radius:
			v["yield_timer"] = 1.8

func update_traffic(delta: float, player_pos: Vector3, drama_active: bool, drama_pos: Vector3) -> void:
	var t_now := Time.get_ticks_msec() / 1000.0
	for v in vehicles:
		v["yield_timer"] = maxf(0.0, float(v["yield_timer"]) - delta)
		if bool(v["in_drama"]):
			continue
		var route: Array[Vector3] = v["route"]
		var wp_idx: int = v["wp_idx"]
		var tgt: Vector3 = route[wp_idx]
		var pos: Vector3 = v["pos"]
		var d := Vector2(tgt.x - pos.x, tgt.z - pos.z)
		if d.length() < 3.2:
			wp_idx = (wp_idx + 1) % route.size()
			v["wp_idx"] = wp_idx
			tgt = route[wp_idx]
			d = Vector2(tgt.x - pos.x, tgt.z - pos.z)

		var target_yaw := atan2(d.x, d.y)
		v["yaw"] = lerp_angle(float(v["yaw"]), target_yaw, delta * 4.2)

		var stop := false
		if drama_active and pos.distance_to(drama_pos) < 16.0:
			stop = true
		if not stop and pos.distance_to(player_pos) < float(v["radius"]) + 5.2:
			stop = true

		var desired_sp := 0.0 if stop else (float(v["base_speed"]) * 0.42 if float(v["yield_timer"]) > 0.0 else float(v["base_speed"]))
		v["speed"] = lerpf(float(v["speed"]), desired_sp, delta * 4.0)
		var yaw: float = v["yaw"]
		var sp: float = v["speed"]
		pos.x += sin(yaw) * sp * delta
		pos.z += cos(yaw) * sp * delta
		v["pos"] = pos
		var node: Node3D = v["node"]
		var bob := sin(t_now * 10.0 + float(v["phase"])) * minf(0.025, sp * 0.003)
		node.position = Vector3(pos.x, 0.08 + bob, pos.z)
		node.rotation.y = yaw
		var wr: float = v["wheel_r"]
		for w in v["wheels"]:
			(w as Node3D).rotate_x(sp * delta / wr)
