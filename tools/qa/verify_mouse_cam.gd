extends SceneTree
## Verifies mouse-driven camera movement in BOTH normal riding mode AND Free Aerial Cam (C).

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
	await _wait(6)

	# 1. Chase mode: left-click & drag orbits camera around the scooter
	var dn := InputEventMouseButton.new()
	dn.button_index = MOUSE_BUTTON_LEFT; dn.pressed = true; dn.position = Vector2(500, 300)
	main._unhandled_input(dn)
	var mv := InputEventMouseMotion.new()
	mv.relative = Vector2(180, -40); mv.position = Vector2(680, 260)
	main._unhandled_input(mv)
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT; up.pressed = false; up.position = Vector2(680, 260)
	main._unhandled_input(up)
	await _wait(20)
	assert(absf(main.chase_yaw_offset) > 0.5, "Chase yaw should orbit on mouse drag!")
	print("[MOUSE QA] Chase drag orbit OK: yaw_off=%.2f pitch=%.2f" % [main.chase_yaw_offset, main.chase_pitch])

	# 2. Chase mode: scroll zooms in/out
	var d0: float = main.chase_dist
	var wh := InputEventMouseButton.new()
	wh.button_index = MOUSE_BUTTON_WHEEL_DOWN; wh.pressed = true
	main._unhandled_input(wh)
	assert(main.chase_dist > d0, "Chase scroll down should zoom out!")
	print("[MOUSE QA] Chase zoom OK: %.1fm -> %.1fm" % [d0, main.chase_dist])

	# 3. Chase mode: double-click resets cleanly
	var dbl := InputEventMouseButton.new()
	dbl.button_index = MOUSE_BUTTON_LEFT; dbl.pressed = true; dbl.double_click = true
	main._unhandled_input(dbl)
	var dbl_up := InputEventMouseButton.new()
	dbl_up.button_index = MOUSE_BUTTON_LEFT; dbl_up.pressed = false
	main._unhandled_input(dbl_up)
	assert(absf(main.chase_yaw_offset) < 0.001, "Double click should reset chase camera!")
	print("[MOUSE QA] Chase double-click reset OK!")

	# 4. Capture orbited chase screenshot to inspect visually!
	main.chase_yaw_offset = 1.15; main.chase_pitch = 0.28; main.chase_dist = 14.5
	await _wait(30)
	var err_chase := root.get_texture().get_image().save_png("res://reports/qa_mouse_chase_orbit.png")
	print("[MOUSE QA] qa_mouse_chase_orbit.png err=%d" % err_chase)

	# 5. Free aerial cam: single click focuses clicked 3D world point!
	main._toggle_camera()
	await _wait(12)
	var before_t: Vector3 = main.free_cam_target
	var c_dn := InputEventMouseButton.new()
	c_dn.button_index = MOUSE_BUTTON_LEFT; c_dn.pressed = true; c_dn.position = Vector2(360, 260)
	main._unhandled_input(c_dn)
	var c_up := InputEventMouseButton.new()
	c_up.button_index = MOUSE_BUTTON_LEFT; c_up.pressed = false; c_up.position = Vector2(360, 260)
	main._unhandled_input(c_up)
	assert(main.free_cam_target.distance_to(before_t) > 5.0, "Click should glide/focus target!")
	print("[MOUSE QA] Free-cam click-to-focus OK: %s -> %s" % [before_t, main.free_cam_target])

	# 6. Free aerial cam: left-drag pans cleanly
	var before_pan: Vector3 = main.free_cam_target
	var p_dn := InputEventMouseButton.new()
	p_dn.button_index = MOUSE_BUTTON_LEFT; p_dn.pressed = true; p_dn.position = Vector2(600, 300)
	main._unhandled_input(p_dn)
	var p_mv := InputEventMouseMotion.new()
	p_mv.relative = Vector2(120, 80); p_mv.position = Vector2(720, 380)
	main._unhandled_input(p_mv)
	var p_up := InputEventMouseButton.new()
	p_up.button_index = MOUSE_BUTTON_LEFT; p_up.pressed = false; p_up.position = Vector2(720, 380)
	main._unhandled_input(p_up)
	assert(main.free_cam_target.distance_to(before_pan) > 5.0, "Drag should pan free cam!")
	print("[MOUSE QA] Free-cam drag-pan OK: moved %.1fm" % main.free_cam_target.distance_to(before_pan))

	print("[MOUSE QA PASS] All mouse camera interactions verified!")
	quit(0)
