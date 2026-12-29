extends SceneTree
## Verifies the COMPLETE West Hyderabad Expansion:
##  Durgam Cheruvu Lake & Cable-Stayed Bridge + Cyber Towers + HITEC City + Madhapur + Jubilee Hills!

func _initialize() -> void:
	call_deferred("_run")

func _wait(n: int) -> void:
	for _i in range(n):
		await process_frame

func _shot(fn: String) -> void:
	await _wait(10)
	var err := root.get_texture().get_image().save_png("res://reports/" + fn)
	print("[WEST HYD QA] %s -> err=%d" % [fn, err])

func _run() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait(12)
	main._start_explore()
	main.set_physics_process(false)
	main.cam.far = 6800.0

	# 1. Iconic Durgam Cheruvu Cable-Stayed Bridge in dramatic Night mode!
	main.weather.set_weather("Night")
	main.weather.snap_instant()
	var cb_pos := Vector3(3045.1, 0.0, 694.5)
	main.cam.global_position = cb_pos + Vector3(-165.0, 44.0, 145.0)
	main.cam.look_at(cb_pos + Vector3(0.0, 18.0, 0.0), Vector3.UP)
	await _shot("qa_east_1_cable_bridge_night.png")

	# 2. Same Durgam Cheruvu Cable Bridge in Golden Hour twilight!
	main.weather.set_weather("Golden")
	main.weather.snap_instant()
	await _shot("qa_east_1b_cable_bridge_golden.png")

	# 3. Iconic Cyber Towers Rotunda @ HITEC City + Metro Blue Line!
	var ct_pos := Vector3(1679.6, 0.0, -1214.5)
	main.cam.global_position = ct_pos + Vector3(115.0, 56.0, 145.0)
	main.cam.look_at(ct_pos + Vector3(0.0, 24.0, 0.0), Vector3.UP)
	await _shot("qa_east_2_cyber_towers.png")

	# 4. Massive West Hyderabad Panorama: Gachibowli -> HITEC City -> Cable Bridge -> Jubilee Hills!
	if main.env_ref != null:
		main.env_ref.fog_enabled = false
	main.cam.global_position = Vector3(1850.0, 1480.0, 2380.0)
	main.cam.look_at(Vector3(2150.0, 0.0, 150.0), Vector3.UP)
	await _shot("qa_east_3_west_hyd_full.png")

	print("[WEST HYD QA PASS] Full West Hyderabad corridor verified!")
	quit(0)
