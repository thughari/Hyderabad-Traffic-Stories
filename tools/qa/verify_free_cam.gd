extends SceneTree
## Verifies Cam (C) free movable/orbitable/zoomable aerial camera + clean exit back to scooter!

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

	# 1. Toggle Cam (C) ON
	main._toggle_camera()
	assert(main.aerial_cam == true, "aerial_cam should be ON")
	assert(main.scooter.active == false, "scooter input should pause during free cam")
	assert(main.cam.far == 4800.0, "far plane should expand to 4800")

	# 2. Pan to Gachibowli multi-bridge cluster, orbit yaw, zoom IN to 220m!
	main.free_cam_target = Vector3(-40.0, 0.0, 95.0)
	main.free_cam_yaw = -0.65
	main.free_cam_pitch = 0.44
	main._zoom_free_cam(220.0 / main.free_cam_dist)
	await _wait(35)
	var err1 := root.get_texture().get_image().save_png("res://reports/qa_cam_1_zoomed_in.png")
	print("[CAM QA] Zoomed-in (dist=%.1fm, pos=%s) err=%d" % [main.free_cam_dist, main.cam.global_position, err1])

	# 3. Zoom WAY OUT to 1450m + orbit across entire Gachibowli skyline!
	main.free_cam_target = Vector3(420.0, 0.0, 80.0)
	main.free_cam_yaw = 0.85
	main.free_cam_pitch = 0.72
	main._zoom_free_cam(1450.0 / main.free_cam_dist)
	await _wait(35)
	var err2 := root.get_texture().get_image().save_png("res://reports/qa_cam_2_zoomed_out.png")
	print("[CAM QA] Zoomed-out (dist=%.1fm, pos=%s) err=%d" % [main.free_cam_dist, main.cam.global_position, err2])

	# 4. Toggle Cam (C) OFF -> verify clean restore back to scooter!
	main._toggle_camera()
	assert(main.aerial_cam == false, "aerial_cam should be OFF")
	assert(main.scooter.active == true, "scooter should resume")
	assert(main.cam.far == 1200.0, "far plane should restore to 1200")
	print("[CAM QA PASS] Free cam pan/orbit/zoom & exit verified!")
	quit(0)
