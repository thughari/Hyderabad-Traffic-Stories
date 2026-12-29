extends SceneTree
## Visual + Performance QA for Complete Gachibowli World v3!

func _initialize() -> void:
	call_deferred("_run")

func _wait(n: int) -> void:
	for _i in range(n):
		await process_frame

func _shot(fn: String) -> void:
	await _wait(8)
	var err := root.get_texture().get_image().save_png("res://reports/" + fn)
	print("[WORLD v3 QA] %s -> err=%d" % [fn, err])

func _run() -> void:
	var t0 := Time.get_ticks_msec()
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait(12)
	var load_ms := Time.get_ticks_msec() - t0
	main._start_explore()
	await _wait(18)

	# Measure real FPS across 45 frames
	var s_us := Time.get_ticks_usec()
	for _i in range(45):
		await process_frame
	var avg_ms := ((Time.get_ticks_usec() - s_us) / 1000.0) / 45.0
	var fps := 1000.0 / maxf(0.01, avg_ms)
	print("[WORLD v3 PERF] load=%dms | frame=%.2fms (%.1f FPS) | draws=%d | prims=%d | vram=%.1fMB" % [
		load_ms, avg_ms, fps,
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0),
	])

	# 1. Opening street gameplay view
	await _shot("qa_w3_1_street.png")

	# 2. Freeze camera follow for clean multi-angle inspection
	main.set_physics_process(false)
	main.cam.far = 3600.0

	# Low street-side close-up of grass tufts, shrubs, Deccan granite boulder & branching trees!
	main.cam.global_position = Vector3(992.0, 5.4, 178.0)
	main.cam.look_at(Vector3(968.0, 4.2, 138.0), Vector3.UP)
	await _shot("qa_w3_2_tree_closeup.png")

	# Elevated Gachibowli multi-bridge + avenues + populated rooftops!
	main.cam.global_position = Vector3(-180.0, 92.0, 270.0)
	main.cam.look_at(Vector3(60.0, 12.0, 10.0), Vector3.UP)
	await _shot("qa_w3_3_multibridge_rooftops.png")

	# Deloitte & lush tree-lined avenue + rooftop AC/tanks!
	main.cam.global_position = Vector3(720.0, 58.0, 210.0)
	main.cam.look_at(Vector3(560.0, 24.0, -160.0), Vector3.UP)
	await _shot("qa_w3_4_deloitte_avenue.png")

	# High panoramic overview showing the entire lush Gachibowli world!
	if main.env_ref != null:
		main.env_ref.fog_enabled = false
	main.cam.global_position = Vector3(1180.0, 740.0, 760.0)
	main.cam.look_at(Vector3(360.0, 0.0, 80.0), Vector3.UP)
	await _shot("qa_w3_5_overview.png")

	print("[WORLD v3 QA DONE] All 5 shots captured!")
	quit(0)
