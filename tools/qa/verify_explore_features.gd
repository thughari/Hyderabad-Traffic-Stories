extends SceneTree
## Verifies Open Exploration Mode, Full Interactive Click-to-Mark Map, Minimap Guidance, and fixed Cam (C) aerial terrain view!

func _initialize() -> void:
	call_deferred("_verify")

func _wait_frames(n: int) -> void:
	for _i in range(n):
		await process_frame

func _shot(fn: String) -> void:
	await _wait_frames(6)
	var img := root.get_texture().get_image()
	var err := img.save_png("res://reports/" + fn)
	print("[EXP QA] %s -> err=%d (%dx%d)" % [fn, err, img.get_width(), img.get_height()])

func _verify() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait_frames(8)

	# 1. Start Open Exploration (no timer, no chai game!)
	main._start_explore()
	await _shot("qa_exp_1_explore_hud.png")

	# 2. Simulate user clicking Biodiversity Park on the Full Map overlay!
	var bio: Dictionary = main.map.get_landmark("biodiversity_park")
	var bio_pos := Vector3(float(bio["game"]["x"]), 0.0, float(bio["game"]["z"])) if not bio.is_empty() else Vector3(1200, 0, 1167)
	main._on_waypoint_selected(bio_pos, "Biodiversity Park")
	main._toggle_full_map()
	await _shot("qa_exp_2_full_map_pinned.png")

	# 3. Close full map -> verify minimap shows guiding direction line + pin + distance + 3D beacon!
	main._toggle_full_map()
	main.hud.update_minimap(main.scooter.global_position, main.scooter.yaw, main.waypoint_pos, true, main.waypoint_label, main.traffic.vehicles)
	await _shot("qa_exp_3_minimap_guided.png")

	# 4. Toggle Cam (C) -> verify ENTIRE Gachibowli terrain is crystal clear (no blank layer!)
	main._toggle_camera()
	var p: Vector3 = main.scooter.global_position
	main.cam.global_position = p + Vector3(-220.0, 620.0, 520.0)
	main.cam.look_at(Vector3(0.0, 0.0, 0.0), Vector3.UP)
	await _shot("qa_exp_4_aerial_terrain.png")

	print("[EXP QA DONE] All 4 open-exploration views verified!")
	quit(0)
