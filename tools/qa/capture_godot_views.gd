extends SceneTree
## 9-view visual QA capture script for Hyderabad Rush Hour: Chai Run (Godot 4.8).

func _initialize() -> void:
	call_deferred("_run_qa")

func _wait_frames(count: int) -> void:
	for _i in range(count):
		await process_frame

func _save_shot(filename: String) -> void:
	await _wait_frames(5)
	var img := root.get_texture().get_image()
	var out_path := "res://reports/" + filename
	var err := img.save_png(out_path)
	print("[QA SHOT] %s -> err=%d (%dx%d)" % [out_path, err, img.get_width(), img.get_height()])

func _run_qa() -> void:
	var scene_res := ResourceLoader.load("res://scenes/Main.tscn") as PackedScene
	var main := scene_res.instantiate()
	root.add_child(main)
	await _wait_frames(8)

	var cam: Camera3D = main.cam
	main.set_physics_process(false)
	main.hud.set_mode("playing")

	# 1. Aerial view of entire reconstructed dense region
	cam.global_position = Vector3(135.0, 235.0, 255.0)
	cam.look_at(Vector3(-15.0, 0.0, -55.0), Vector3.UP)
	await _save_shot("qa_1_aerial_region.png")

	# 2. Close aerial view of hero Charminar
	cam.global_position = Vector3(42.0, 52.0, 48.0)
	cam.look_at(Vector3(0.0, 22.0, 0.0), Vector3.UP)
	await _save_shot("qa_2_charminar_aerial.png")

	# 3. Ground-level Charminar + Bhagyalaxmi Shrine
	cam.global_position = Vector3(-4.0, 4.8, 42.0)
	cam.look_at(Vector3(2.0, 17.0, 0.0), Vector3.UP)
	await _save_shot("qa_3_charminar_ground.png")

	# 4. Laad Bazaar street-level view
	var lb: Dictionary = main.map.get_landmark("laad_bazaar")
	var lp := Vector3(float(lb["game"]["x"]), 0.0, float(lb["game"]["z"])) if not lb.is_empty() else Vector3(-120, 0, -40)
	var lb_road: Vector3 = main.map.snap_to_road(lp)
	cam.global_position = lb_road + Vector3(26.0, 6.2, 12.0)
	cam.look_at(lb_road + Vector3(-10.0, 5.0, -4.0), Vector3.UP)
	await _save_shot("qa_4_laad_bazaar.png")

	# 5. Mecca Masjid surroundings
	var mm: Dictionary = main.map.get_landmark("mecca_masjid")
	if not mm.is_empty():
		var mp := Vector3(float(mm["game"]["x"]), 0.0, float(mm["game"]["z"]))
		cam.global_position = mp + Vector3(68.0, 19.0, -24.0)
		cam.look_at(mp + Vector3(-6.0, 10.0, 0.0), Vector3.UP)
		await _save_shot("qa_5_mecca_masjid.png")

	# 6. Pathergatti street view & arcades
	var pg: Dictionary = main.map.get_landmark("pathergatti")
	if not pg.is_empty():
		var pp := Vector3(float(pg["game"]["x"]), 0.0, float(pg["game"]["z"]))
		cam.global_position = pp + Vector3(-6.0, 7.2, 48.0)
		cam.look_at(pp + Vector3(0.0, 6.0, -18.0), Vector3.UP)
		await _save_shot("qa_6_pathergatti.png")

	# 7. Dense Old City residential street view
	cam.global_position = Vector3(-92.0, 26.0, -145.0)
	cam.look_at(Vector3(-120.0, 5.0, -195.0), Vector3.UP)
	await _save_shot("qa_7_dense_residential.png")

	# 8. Actual scooter gameplay chase camera + live directional minimap!
	var sp: Vector3 = main.scooter.global_position
	var fwd := Vector3(sin(main.scooter.yaw), 0.0, cos(main.scooter.yaw))
	var first_stop: Dictionary = main.stops[0] if not main.stops.is_empty() else {}
	main.hud.update_minimap(sp, main.scooter.yaw, first_stop.get("pos", Vector3.ZERO), not first_stop.is_empty(), str(first_stop.get("label", "")), main.traffic.vehicles)
	var geo: Vector2 = main.map.ct.game_to_wgs84(sp)
	main.hud.update_hud(168.0, 0, 54, 98, "STOP 1/3 · %s (%d m)" % [first_stop.get("label", "Laad Bazaar"), int(round(sp.distance_to(first_stop.get("pos", Vector3.ZERO))))], geo.y, geo.x)
	cam.global_position = sp - fwd * 9.8 + Vector3(0.0, 4.6, 0.0)
	cam.look_at(sp + fwd * 10.5 + Vector3(0.0, 2.3, 0.0), Vector3.UP)
	await _save_shot("qa_8_scooter_gameplay.png")

	# 9. Gulzar Houz Fountain + Morning Sunlight
	var gh: Dictionary = main.map.get_landmark("gulzar_houz")
	if not gh.is_empty():
		var gp := Vector3(float(gh["game"]["x"]), 0.0, float(gh["game"]["z"]))
		cam.global_position = gp + Vector3(22.0, 10.5, 28.0)
		cam.look_at(gp + Vector3(0.0, 3.0, 0.0), Vector3.UP)
		await _save_shot("qa_9_gulzar_houz.png")

	# 10. Close-up vehicle lineup check: auto + scooter + car + TSRTC bus ALL facing +fwd natively!
	main.hud.set_mode("title")
	main.hud._title_panel.visible = false
	var line_origin := Vector3(-12.0, 0.08, 30.0)
	var line_yaw := 0.0
	main.scooter.place_at(line_origin, line_yaw)
	var placed_kinds := {}
	for v in main.traffic.vehicles:
		var k := str(v["kind"])
		if placed_kinds.has(k):
			continue
		var n: Node3D = v["node"]
		if k == "auto":
			n.position = line_origin + Vector3(2.2, 0.08, 0.2)
		elif k == "car":
			n.position = line_origin + Vector3(-2.6, 0.08, 0.0)
		elif k == "bus":
			n.position = line_origin + Vector3(-6.2, 0.08, -1.5)
		n.rotation.y = line_yaw
		placed_kinds[k] = true
	cam.global_position = line_origin + Vector3(4.2, 2.8, 9.6)
	cam.look_at(line_origin + Vector3(-2.2, 1.35, 0.0), Vector3.UP)
	await _save_shot("qa_10_vehicle_front_check.png")

	print("[QA DONE] All 10 high-res v2 morning visual QA views captured!")
	quit(0)
