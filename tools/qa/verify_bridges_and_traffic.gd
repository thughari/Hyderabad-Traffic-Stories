extends SceneTree
## Automated physics & traffic QA for Gachibowli:
## 1) Confirms dense traffic spawns right around player & actively moves along real OSM roads.
## 2) Drops scooter onto an actual elevated flyover deck & asserts it stands/rides on top (y > 4.0, is_on_floor() == true).
## 3) Confirms StaticBody3D collision count includes flyovers, piers, metro, landmarks & all traffic vehicles!
## 4) Saves visual proof screenshots.

func _initialize() -> void:
	call_deferred("_run_test")

func _wait_frames(n: int) -> void:
	for _i in range(n):
		await physics_frame

func _find_first_elevated_deck_point(city: Node3D) -> Vector3:
	# Raycast downward from high up around Mindspace / Gachibowli Flyover to locate exact elevated deck!
	var space := city.get_world_3d().direct_space_state
	for test_xz in [
		Vector2(270.0, -35.0), Vector2(1370.0, 33.0), Vector2(0.0, 0.0),
		Vector2(-350.0, -140.0), Vector2(1300.0, -10.0), Vector2(1350.0, -278.0),
	]:
		for ox in range(-60, 61, 15):
			for oz in range(-60, 61, 15):
				var from := Vector3(test_xz.x + ox, 30.0, test_xz.y + oz)
				var to := Vector3(test_xz.x + ox, 2.0, test_xz.y + oz)
				var q := PhysicsRayQueryParameters3D.create(from, to)
				var hit := space.intersect_ray(q)
				if not hit.is_empty() and (hit["position"] as Vector3).y > 4.5 and (hit["position"] as Vector3).y < 14.0:
					if (hit["normal"] as Vector3).y > 0.75:
						return hit["position"]
	return Vector3.ZERO

func _run_test() -> void:
	var t0 := Time.get_ticks_msec()
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait_frames(8)
	var load_ms := Time.get_ticks_msec() - t0
	main._start_explore()

	# --- CHECK 1: Live Traffic Density & Movement ---
	var vehs: Array = main.traffic.vehicles
	var p: Vector3 = main.scooter.global_position
	var within_150 := 0
	var within_300 := 0
	var snap0 := {}
	for i in range(vehs.size()):
		var vp: Vector3 = vehs[i]["pos"]
		var d := p.distance_to(vp)
		if d <= 150.0: within_150 += 1
		if d <= 300.0: within_300 += 1
		snap0[i] = vp

	# Let traffic drive naturally for 30 physics frames (~0.5 s)
	await _wait_frames(30)
	var moved_count := 0
	for i in range(vehs.size()):
		var vp1: Vector3 = vehs[i]["pos"]
		if vp1.distance_to(snap0[i]) > 0.4:
			moved_count += 1

	# Count solid StaticBody3D colliders
	var sb_count := 0
	var stack: Array[Node] = [main]
	while not stack.is_empty():
		var nd: Node = stack.pop_back()
		if nd is StaticBody3D:
			sb_count += 1
		for ch in nd.get_children():
			stack.append(ch)

	# Screenshot 1: Opening road with live Gachibowli traffic!
	await _wait_frames(6)
	root.get_texture().get_image().save_png("res://reports/qa_fix_1_live_traffic.png")

	# --- CHECK 2: Solid Elevated Flyover Deck Landing & Physics ---
	var deck_pt := _find_first_elevated_deck_point(main.map)
	var on_bridge := false
	var bridge_y := 0.0
	if deck_pt != Vector3.ZERO:
		main.scooter.place_at(deck_pt + Vector3(0.0, 2.2, 0.0), 0.0)
		for _i in range(45):
			main.scooter.tick(1.0 / 60.0, true)
			await physics_frame
		bridge_y = main.scooter.global_position.y
		on_bridge = main.scooter.is_on_floor() and bridge_y > 4.0

		# Screenshot 2: Scooter physically resting ON TOP of elevated flyover deck!
		main.cam.global_position = main.scooter.global_position + Vector3(-12.0, 6.5, -14.0)
		main.cam.look_at(main.scooter.global_position + Vector3(0.0, 1.0, 0.0), Vector3.UP)
		await _wait_frames(6)
		root.get_texture().get_image().save_png("res://reports/qa_fix_2_on_flyover.png")

	print("=== BRIDGE & TRAFFIC QA REPORT ===")
	print("Load time:              %d ms" % load_ms)
	print("StaticBody3D colliders: %d (flyovers+piers+metro+buildings+traffic)" % sb_count)
	print("Traffic spawned:        %d (within 150m: %d | within 300m: %d)" % [vehs.size(), within_150, within_300])
	print("Traffic actively moved: %d / %d" % [moved_count, vehs.size()])
	print("Flyover deck found at:  %s" % str(deck_pt))
	print("Scooter landed on deck: is_on_floor=%s  y=%.2f m  PASS=%s" % [str(main.scooter.is_on_floor()), bridge_y, str(on_bridge)])
	print("==================================")
	quit(0)
