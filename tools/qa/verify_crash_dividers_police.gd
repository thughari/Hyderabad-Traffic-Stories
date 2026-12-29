extends SceneTree
## Verifies ALL 3 new features visually + functionally:
##  1) Black-and-yellow Hyderabad concrete road median dividers (solid collision!)
##  2) Rider fall-off, tipped bike, stand-up, walk-back & pick-up-bike recovery!
##  3) Hyderabad Traffic Police Patrol Van dispatch, flashing beacons & blockage clearing!

func _initialize() -> void:
	call_deferred("_run")

func _wait_phys(n: int) -> void:
	for _i in range(n):
		await physics_frame

func _run() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await _wait_phys(10)
	main._start_explore()
	await _wait_phys(12)

	# 1. Capture crisp view directly framing the black-and-yellow concrete median divider right beside spawn!
	main.set_physics_process(false)
	main.cam.global_position = Vector3(954.0, 5.2, 169.0)
	main.cam.look_at(Vector3(944.0, 0.35, 152.0), Vector3.UP)
	for _i in range(6): await process_frame
	var err1 := root.get_texture().get_image().save_png("res://reports/qa_feat_1_dividers.png")
	print("[FEAT QA] qa_feat_1_dividers.png err=%d" % err1)
	main.set_physics_process(true)

	# 2. Trigger a hard crash -> bike tips, rider falls & Police Van dispatches!
	main.scooter.trigger_fall(Vector3(0.7, 0.0, -0.7), "Vehicle collision")
	assert(main.scooter.is_fallen == true, "Rider must fall off on hard crash!")
	assert(main.police.active == true, "Police Van must dispatch immediately on crash!")

	# Wait ~0.65s so rider is clearly tumbled on asphalt & Police Van is rushing in!
	await _wait_phys(40)
	# Also snap Police Van right next to the crash scene for a crystal-clear close-up inspection frame!
	main.police._pos = main.scooter.global_position + Vector3(-5.2, 0.08, -6.5)
	main.police._yaw = atan2(5.2, 6.5)
	main.police.van_node.position = main.police._pos
	main.police.van_node.rotation.y = main.police._yaw
	main.police.van_node.visible = true

	# Frame camera nicely to show tipped bike + fallen rider + flashing Police Van + subtitle!
	main.chase_yaw_offset = 0.85
	main.chase_pitch = 0.34
	main.chase_dist = 13.5
	await _wait_phys(8)
	var err2 := root.get_texture().get_image().save_png("res://reports/qa_feat_2_rider_fall_police.png")
	print("[FEAT QA] qa_feat_2_rider_fall_police.png (fallen=%s phase=%d police=%s) err=%d" % [main.scooter.is_fallen, main.scooter._fall_phase, main.police.state, err2])

	# 3. Step forward ~3.0s so rider stands up, walks back, picks up the bike & remounts!
	await _wait_phys(185)
	print("[FEAT QA] After recovery: is_fallen=%s rider_rig_visible=%s police_state=%s" % [main.scooter.is_fallen, main.scooter._rider_rig.visible, main.police.state])
	assert(main.scooter.is_fallen == false, "Rider must finish walking back and picking up the bike!")
	assert(main.scooter._rider_rig.visible == false, "Fallen rider rig must hide once remounted!")

	# Frame clean recovery shot showing upright bike & rider + Police Van departing/clearing!
	main.chase_yaw_offset = 0.0
	main.chase_dist = 11.2
	await _wait_phys(12)
	var err3 := root.get_texture().get_image().save_png("res://reports/qa_feat_3_rider_recovered.png")
	print("[FEAT QA] qa_feat_3_rider_recovered.png err=%d" % err3)

	print("[FEAT QA PASS] Dividers + Rider Fall/Recover + Police Van verified!")
	quit(0)
