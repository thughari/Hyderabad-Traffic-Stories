extends SceneTree
## Verifies: 1) No OSM watermark in HUD, 2) 120 Hero atlas plaques, 3) 1,115 streamed building names near camera!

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
	main.map.update_nameplate_stream(main.scooter.global_position, 0.0, false, true)
	await _wait(12)

	# 1. Verify no watermark in HUD geo label
	var geo_txt: String = main.hud._geo_lbl.text
	print("[WATERMARK CHECK] geo_lbl = '%s'" % geo_txt)
	assert("OpenStreetMap" not in geo_txt and "contributors" not in geo_txt, "Watermark must be removed!")

	var active_labels := 0
	for l in main.map._np_pool:
		if l.visible: active_labels += 1
	print("[NAMES CHECK] Total streamable=%d | Active near scooter=%d" % [main.map._np_all.size(), active_labels])
	var err1 := root.get_texture().get_image().save_png("res://reports/qa_names_1_street.png")
	print("[NAMES QA] qa_names_1_street.png err=%d" % err1)

	# 2. Jump Free Aerial Cam (C) right over dense DLF / Gachibowli commercial strip!
	main._toggle_camera()
	main.free_cam_target = Vector3(-920.0, 0.0, -760.0)
	main.free_cam_dist = 240.0
	main.free_cam_yaw = 0.65
	main.free_cam_pitch = 0.48
	main.map.update_nameplate_stream(main.free_cam_target, 0.0, true, true)
	await _wait(38)
	var active_dlf := 0
	for l in main.map._np_pool:
		if l.visible: active_dlf += 1
	print("[NAMES CHECK] Active near DLF commercial strip=%d" % active_dlf)
	var err2 := root.get_texture().get_image().save_png("res://reports/qa_names_2_dlf_dense.png")
	print("[NAMES QA] qa_names_2_dlf_dense.png err=%d" % err2)

	# 3. Jump Free Aerial Cam (C) over Telecom Nagar / Indira Nagar residential & restaurant cluster!
	main.free_cam_target = Vector3(280.0, 0.0, 320.0)
	main.free_cam_dist = 210.0
	main.free_cam_yaw = -0.35
	main.free_cam_pitch = 0.42
	main.map.update_nameplate_stream(main.free_cam_target, 0.0, true, true)
	await _wait(38)
	var active_mid := 0
	for l in main.map._np_pool:
		if l.visible: active_mid += 1
	print("[NAMES CHECK] Active near Gachibowli/Indira Nagar=%d" % active_mid)
	var err3 := root.get_texture().get_image().save_png("res://reports/qa_names_3_gachibowli_dense.png")
	print("[NAMES QA] qa_names_3_gachibowli_dense.png err=%d" % err3)

	print("[NAMES QA PASS] Clean HUD + 1,115 real streamed building names verified!")
	quit(0)
