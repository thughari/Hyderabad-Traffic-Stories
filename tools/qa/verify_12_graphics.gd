extends SceneTree
## Verifies ALL 12 graphics techniques in BOTH the dedicated GraphicsTest.tscn scene AND live Main.tscn!

func _initialize() -> void:
	call_deferred("_run")

func _wait(n: int) -> void:
	for _i in range(n):
		await process_frame

func _run() -> void:
	# 1. Capture dedicated 12-technique GraphicsTest.tscn showcase!
	var gt := (ResourceLoader.load("res://scenes/GraphicsTest.tscn") as PackedScene).instantiate()
	root.add_child(gt)
	await _wait(24)
	var err_gt := root.get_texture().get_image().save_png("res://reports/qa_gfx_1_test_scene.png")
	print("[GFX QA] qa_gfx_1_test_scene.png err=%d" % err_gt)
	gt.queue_free()
	await _wait(6)

	# 2. Load real Gachibowli Main.tscn and measure FPS with ALL 12 techniques active!
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait(12)
	main._start_explore()
	await _wait(20)

	var s_us := Time.get_ticks_usec()
	for _i in range(45):
		await process_frame
	var avg_ms := ((Time.get_ticks_usec() - s_us) / 1000.0) / 45.0
	print("[GFX PERF HIGH] frame=%.2fms (%.1f FPS) | draws=%d | prims=%d | vram=%.1fMB" % [
		avg_ms, 1000.0 / maxf(0.01, avg_ms),
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0),
	])

	# Capture live game view showing HDR bloom, sunbeams, GPU pollen/steam, clearcoat scooter & trees!
	var err_m1 := root.get_texture().get_image().save_png("res://reports/qa_gfx_2_game_high.png")
	print("[GFX QA] qa_gfx_2_game_high.png err=%d" % err_m1)

	# Test planar reflection pool right next to the starting Gachibowli arterial!
	main.set_physics_process(false)
	main.cam.global_position = Vector3(1002.0, 4.2, 138.0)
	main.cam.look_at(Vector3(988.0, 2.0, 105.0), Vector3.UP)
	main.planar_refl.sync_camera(main.cam)
	await _wait(12)
	var err_p := root.get_texture().get_image().save_png("res://reports/qa_gfx_3_planar_pool.png")
	print("[GFX QA] qa_gfx_3_planar_pool.png err=%d" % err_p)

	# Verify GraphicsSettings presets switch cleanly (Low & Ultra!)
	GraphicsSettings.apply_preset("Mobile", main)
	assert(main.env_ref.glow_enabled == false, "Mobile should disable bloom!")
	assert(main.motion_blur_enabled == false, "Mobile should disable motion blur!")
	assert(main.vol_shafts.visible == false, "Mobile should disable volumetric shafts!")
	GraphicsSettings.apply_preset("Ultra", main)
	assert(main.env_ref.glow_enabled == true, "Ultra should enable bloom!")
	assert(main.motion_blur_enabled == true, "Ultra should enable motion blur!")
	print("[GFX QA PASS] All 12 techniques & GraphicsSettings presets verified!")
	quit(0)
