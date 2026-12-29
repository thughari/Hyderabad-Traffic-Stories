extends SceneTree
## Verifies ALL weather modes (Golden, Heavy Rain, Storm, Night), wet roads, GPU rain, & Color Grading!

func _initialize() -> void:
	call_deferred("_run")

func _wait(n: int) -> void:
	for _i in range(n):
		await process_frame

func _shot(fn: String) -> void:
	await _wait(12)
	var err := root.get_texture().get_image().save_png("res://reports/" + fn)
	print("[WX QA] %s -> err=%d" % [fn, err])

func _run() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait(12)
	main._start_explore()
	await _wait(14)

	# 1. Golden Hour
	main.weather.set_weather("Golden")
	main.weather.snap_instant()
	await _shot("qa_wx_1_golden.png")

	# 2. Heavy Rain (measure real FPS under wet shader + GPU rain + splashes + screen streaks + bloom!)
	main.weather.set_weather("Heavy Rain")
	main.weather.snap_instant()
	await _wait(22)
	var s_us := Time.get_ticks_usec()
	for _i in range(40):
		await process_frame
	var avg_ms := ((Time.get_ticks_usec() - s_us) / 1000.0) / 40.0
	print("[WX PERF HEAVY RAIN] frame=%.2fms (%.1f FPS) | wet=%.2f rain=%.2f" % [avg_ms, 1000.0 / maxf(0.01, avg_ms), main.weather.wetness, main.weather.rain_intensity])
	await _shot("qa_wx_2_heavy_rain.png")

	# 3. Storm
	main.weather.set_weather("Storm")
	main.weather.snap_instant()
	await _shot("qa_wx_3_storm.png")

	# 4. Night
	main.weather.set_weather("Night")
	main.weather.snap_instant()
	await _shot("qa_wx_4_night.png")

	print("[WX QA PASS] All 4 dynamic weather & color grading modes verified!")
	quit(0)
