extends SceneTree
## Verifies widened real-life roads, widened multi-layer flyovers, AND realistic OBB/wall collisions!

func _initialize() -> void:
	call_deferred("_run")

func _wait(n: int) -> void:
	for _i in range(n):
		await process_frame

func _run() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait(8)
	main._start_explore()
	await _wait(12)

	# 1. Capture wide street view at player spawn
	var err1 := root.get_texture().get_image().save_png("res://reports/qa_wide_1_street.png")
	print("[WIDE QA] qa_wide_1_street.png err=%d" % err1)

	# 2. Verify realistic OBB vehicle-vs-scooter collision + signal + traffic braking!
	var hits := {"n": 0, "max_s": 0.0}
	main.scooter.collided.connect(func(s: float, _wp: Vector3):
		hits["n"] += 1
		hits["max_s"] = maxf(hits["max_s"], s)
	)
	var v0: Dictionary = main.traffic.vehicles[0]
	var vp: Vector3 = (v0["node"] as Node3D).position
	main.scooter.place_at(Vector3(vp.x, 0.2, vp.z), 0.0)
	main.scooter.speed = 12.0
	main.traffic.resolve_scooter_collision(main.scooter)
	var sep: float = Vector2(main.scooter.global_position.x - vp.x, main.scooter.global_position.z - vp.z).length()
	print("[COLLISION QA] Vehicle OBB hit: hits=%d max_strength=%.2f sep=%.2fm v_after_spd=%.2f scooter_spd=%.2f" % [hits["n"], hits["max_s"], sep, float(v0["speed"]), main.scooter.speed])
	assert(hits["n"] >= 1, "Scooter MUST fire collided signal on vehicle impact!")
	assert(float(v0["speed"]) < 0.01, "Traffic vehicle MUST brake to 0 on impact!")
	assert(sep >= 0.8, "Scooter MUST separate cleanly outside vehicle OBB!")

	# 3. Verify solid widened flyover deck landing!
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var deck_hit := Vector3.ZERO
	for probe in [Vector3(210.0, 25.0, -50.0), Vector3(-90.0, 28.0, 88.0), Vector3(1280.0, 22.0, -20.0)]:
		var q := PhysicsRayQueryParameters3D.create(probe, Vector3(probe.x, 2.0, probe.z))
		var r := space.intersect_ray(q)
		if not r.is_empty() and (r["position"] as Vector3).y > 3.5:
			deck_hit = r["position"]
			break
	assert(deck_hit.y > 3.5, "Must hit elevated flyover deck!")
	main.scooter.place_at(Vector3(deck_hit.x, deck_hit.y + 1.4, deck_hit.z), 0.0)
	for _i in range(45):
		await physics_frame
	print("[COLLISION QA] Flyover landing: on_floor=%s y=%.2fm (deck=%.2fm)" % [main.scooter.is_on_floor(), main.scooter.global_position.y, deck_hit.y])
	assert(main.scooter.is_on_floor(), "Scooter must stand solidly on widened flyover deck!")

	# 4. Capture widened multi-bridge stack in Free Cam (C)
	main._toggle_camera()
	main.free_cam_target = Vector3(-40.0, 0.0, 95.0)
	main.free_cam_dist = 240.0
	main.free_cam_yaw = -0.62
	main.free_cam_pitch = 0.48
	await _wait(36)
	var err2 := root.get_texture().get_image().save_png("res://reports/qa_wide_2_multibridge.png")
	print("[WIDE QA] qa_wide_2_multibridge.png err=%d" % err2)

	print("[WIDE + COLLISION QA PASS] All checks passed!")
	quit(0)
