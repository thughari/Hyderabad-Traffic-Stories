extends SceneTree
## Measures real runtime FPS, frame time, draw calls, primitives, and physics/minimap cost in Godot 4.8.

func _initialize() -> void:
	call_deferred("_bench")

func _bench() -> void:
	var t0 := Time.get_ticks_msec()
	var sc := ResourceLoader.load("res://scenes/Main.tscn") as PackedScene
	var main := sc.instantiate()
	root.add_child(main)
	for _i in range(10):
		await process_frame
	var load_ms := Time.get_ticks_msec() - t0
	main._start_explore()

	# Warm up shaders
	for _i in range(15):
		await process_frame

	# Measure 60 real gameplay frames
	var start_us := Time.get_ticks_usec()
	var frames := 60
	for _i in range(frames):
		await process_frame
	var elapsed_ms := (Time.get_ticks_usec() - start_us) / 1000.0
	var avg_ms := elapsed_ms / frames
	var fps := 1000.0 / maxf(0.01, avg_ms)

	# Measure nearest_road x 100 calls
	var nr_start := Time.get_ticks_usec()
	for _i in range(100):
		main.map.nearest_road(main.scooter.global_position, 22.0)
	var nr_ms := (Time.get_ticks_usec() - nr_start) / 1000.0

	var prims := Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
	var draws := Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	var objs := Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)
	var vram := Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0)

	print("=== PERF BENCHMARK ===")
	print("Load time:      %d ms" % load_ms)
	print("Avg frame time: %.2f ms (%.1f FPS)" % [avg_ms, fps])
	print("Draw calls:     %d" % int(draws))
	print("Primitives:     %d" % int(prims))
	print("Render objects: %d" % int(objs))
	print("Video RAM:      %.1f MB" % vram)
	print("nearest_road×100: %.2f ms (%.3f ms/call)" % [nr_ms, nr_ms / 100.0])
	print("======================")
	quit(0)
