extends SceneTree
## Verifies ALL HYD Overdrive-inspired Hyderabad authenticity upgrades in Godot 4.8!

func _initialize() -> void:
	call_deferred("_run")

func _wait(n: int) -> void:
	for _i in range(n):
		await process_frame

func _shot(fn: String) -> void:
	await _wait(10)
	var err := root.get_texture().get_image().save_png("res://reports/" + fn)
	print("[HYD QA] %s -> err=%d" % [fn, err])

func _run() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait(12)
	main._start_explore()
	await _wait(14)

	# 1. Opening Golden twilight view with dark glass district HUD, shopfronts, speed breaker, petrol pump!
	await _shot("qa_hyd_1_dusk_opening.png")

	# 2. Close-up behind a live auto-rickshaw to inspect TG09 plate + bumper meme banner!
	main.set_physics_process(false)
	var auto_v: Dictionary = {}
	for v in main.traffic.vehicles:
		if str(v["kind"]) == "auto":
			auto_v = v
			break
	if not auto_v.is_empty():
		var an: Node3D = auto_v["node"]
		var ap := an.global_position
		var fwd := Vector3(sin(an.rotation.y), 0.0, cos(an.rotation.y))
		main.cam.global_position = ap - fwd * 4.4 + Vector3(0.0, 1.35, 0.0)
		main.cam.look_at(ap + Vector3(0.0, 0.9, 0.0), Vector3.UP)
		await _shot("qa_hyd_2_auto_meme_tg09.png")

	# 3. Close-up on Bharat Fuel Petrol Pump Canopy + glowing Indian shopfronts!
	main.cam.global_position = Vector3(1018.0, 6.2, 108.0)
	main.cam.look_at(Vector3(984.0, 2.8, 80.0), Vector3.UP)
	await _shot("qa_hyd_3_petrol_shopfronts.png")

	# 4. Elevated twilight skyline showing yellow construction tower cranes + red beacons + dual-temp lamps + 3-level flyover!
	main.cam.far = 3200.0
	main.cam.global_position = Vector3(680.0, 74.0, 240.0)
	main.cam.look_at(Vector3(120.0, 22.0, -80.0), Vector3.UP)
	await _shot("qa_hyd_4_cranes_skyline.png")

	print("[HYD QA DONE] All 4 Hyderabad authenticity views captured!")
	quit(0)
