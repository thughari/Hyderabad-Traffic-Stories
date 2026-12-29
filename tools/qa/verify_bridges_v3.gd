extends SceneTree
## Verifies rebuilt v3 multi-layer flyovers (L1=6.8m, L2=11.8m, L3=16.8m) + 78 real building nameplates!

func _initialize() -> void:
	call_deferred("_run")

func _wait(n: int) -> void:
	for _i in range(n):
		await process_frame

func _shot(fn: String) -> void:
	await _wait(6)
	var err := root.get_texture().get_image().save_png("res://reports/" + fn)
	print("[V3 QA] %s -> err=%d" % [fn, err])

func _run() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait(8)
	main._start_explore()
	await _wait(4)

	# Pause Main's camera follow during static inspection shots so camera stays put!
	main.set_physics_process(false)
	main.cam.far = 3600.0
	if main.env_ref != null:
		main.env_ref.fog_enabled = false

	# 1. Multi-bridge cluster: Gachibowli (L1) + Shilpa Layout (L2) + PJR (L1/L2/L3)!!
	main.cam.global_position = Vector3(-280.0, 95.0, 320.0)
	main.cam.look_at(Vector3(-40.0, 12.0, 95.0), Vector3.UP)
	await _shot("qa_v3_1_multibridge_gachibowli.png")

	# 1b. Low close-up right inside Gachibowli / PJR multi-level junction looking at piers & decks!
	main.cam.global_position = Vector3(-165.0, 22.0, 225.0)
	main.cam.look_at(Vector3(-55.0, 9.5, 95.0), Vector3.UP)
	await _shot("qa_v3_1b_pjr_closeup.png")

	# 2. Bio-Diversity Park Level 1 & Level 2 multi-layer crossing!
	main.cam.global_position = Vector3(880.0, 72.0, 1340.0)
	main.cam.look_at(Vector3(1090.0, 8.0, 1185.0), Vector3.UP)
	await _shot("qa_v3_2_biodiversity_multibridge.png")

	# 3. Mindspace Junction Flyover + IKEA + Galaxy By Auro Reality + The Skyview nameplates!
	main.cam.global_position = Vector3(1580.0, 88.0, 340.0)
	main.cam.look_at(Vector3(1190.0, 22.0, 110.0), Vector3.UP)
	await _shot("qa_v3_3_ikea_mindspace_labels.png")

	# 4. Deloitte Tower 1 & 2 + Shilpa Layout Flyover + real nameplates!
	main.cam.global_position = Vector3(530.0, 108.0, 120.0)
	main.cam.look_at(Vector3(535.0, 42.0, -230.0), Vector3.UP)
	await _shot("qa_v3_4_deloitte_labels.png")

	# 5. Opening road view (with fog restored!) showing live traffic & nameplates ahead!
	if main.env_ref != null:
		main.env_ref.fog_enabled = true
	main.cam.far = 1200.0
	var p: Vector3 = main.scooter.global_position
	var fwd := Vector3(sin(main.scooter.yaw), 0.0, cos(main.scooter.yaw))
	main.cam.global_position = p - fwd * 9.8 + Vector3(0.0, 4.6, 0.0)
	main.cam.look_at(p + fwd * 10.5 + Vector3(0.0, 2.3, 0.0), Vector3.UP)
	await _shot("qa_v3_5_gameplay_labels.png")

	print("[V3 QA DONE] All 6 bridge v3 + nameplate shots captured!")
	quit(0)
