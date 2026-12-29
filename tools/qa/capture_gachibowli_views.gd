extends SceneTree
## 10-view visual QA capture script for REAL Gachibowli, Hyderabad (Godot 4.8 Vulkan Forward+).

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
	print("[GB QA] %s -> err=%d (%dx%d)" % [out_path, err, img.get_width(), img.get_height()])

func _run_qa() -> void:
	var scene_res := ResourceLoader.load("res://scenes/Main.tscn") as PackedScene
	var main := scene_res.instantiate()
	root.add_child(main)
	await _wait_frames(8)

	var cam: Camera3D = main.cam
	main.set_physics_process(false)
	main.hud.set_mode("playing")

	# 1. Aerial overview of full real Gachibowli IT Corridor
	cam.global_position = Vector3(580.0, 560.0, 1080.0)
	cam.look_at(Vector3(40.0, 12.0, -80.0), Vector3.UP)
	await _save_shot("qa_gb_1_aerial.png")

	# 2. Gachibowli Flyover & Shilpa Layout elevated multi-level bridges
	cam.global_position = Vector3(-80.0, 75.0, 240.0)
	cam.look_at(Vector3(0.0, 8.0, 0.0), Vector3.UP)
	await _save_shot("qa_gb_2_flyover.png")

	# 3. Biodiversity Park + 32-ft DNA Double-Helix Pylon
	var bio: Dictionary = main.map.get_landmark("biodiversity_park")
	if not bio.is_empty():
		var bp := Vector3(float(bio["game"]["x"]), 0.0, float(bio["game"]["z"]))
		cam.global_position = bp + Vector3(-28.0, 14.0, 34.0)
		cam.look_at(bp + Vector3(0.0, 6.0, 0.0), Vector3.UP)
		await _save_shot("qa_gb_3_biodiversity.png")

	# 4. Raidurg Metro Station canopy + elevated viaduct
	var rm: Dictionary = main.map.get_landmark("raidurg_metro")
	if not rm.is_empty():
		var rp := Vector3(float(rm["game"]["x"]), 0.0, float(rm["game"]["z"]))
		cam.global_position = rp + Vector3(-68.0, 34.0, 72.0)
		cam.look_at(rp + Vector3(0.0, 10.0, 0.0), Vector3.UP)
		await _save_shot("qa_gb_4_raidurg_metro.png")

	# 5. DLF Cyber City reflective glass IT towers
	var dlf: Dictionary = main.map.get_landmark("dlf_cyber_city")
	if not dlf.is_empty():
		var dp := Vector3(float(dlf["game"]["x"]), 0.0, float(dlf["game"]["z"]))
		cam.global_position = dp + Vector3(145.0, 62.0, 165.0)
		cam.look_at(dp + Vector3(0.0, 22.0, 0.0), Vector3.UP)
		await _save_shot("qa_gb_5_dlf.png")

	# 6. IIIT-Hyderabad brick/cream lush campus
	var iiit: Dictionary = main.map.get_landmark("iiit_hyderabad")
	if not iiit.is_empty():
		var ip := Vector3(float(iiit["game"]["x"]), 0.0, float(iiit["game"]["z"]))
		cam.global_position = ip + Vector3(135.0, 56.0, 155.0)
		cam.look_at(ip + Vector3(0.0, 10.0, 0.0), Vector3.UP)
		await _save_shot("qa_gb_6_iiit.png")

	# 7. Old Mumbai Hwy + Green NH-65 Overhead Gantry Signboard
	var gpos: Vector3 = main.map.snap_to_road(Vector3(980.0, 0.0, 120.0))
	cam.global_position = gpos + Vector3(0.0, 5.2, 32.0)
	cam.look_at(gpos + Vector3(0.0, 6.8, 0.0), Vector3.UP)
	await _save_shot("qa_gb_7_gantry.png")

	# 8. Actual Player Scooter Gameplay chase cam + live minimap
	var sp: Vector3 = main.scooter.global_position
	var fwd := Vector3(sin(main.scooter.yaw), 0.0, cos(main.scooter.yaw))
	var first_stop: Dictionary = main.stops[0] if not main.stops.is_empty() else {}
	main.hud.update_minimap(sp, main.scooter.yaw, first_stop.get("pos", Vector3.ZERO), not first_stop.is_empty(), str(first_stop.get("label", "")), main.traffic.vehicles)
	var geo: Vector2 = main.map.ct.game_to_wgs84(sp)
	main.hud.update_hud(172.0, 0, 52, 99, "STOP 1/3 · %s (%d m)" % [first_stop.get("label", "DLF Cyber City"), int(round(sp.distance_to(first_stop.get("pos", Vector3.ZERO))))], geo.y, geo.x)
	cam.global_position = sp - fwd * 10.0 + Vector3(0.0, 4.7, 0.0)
	cam.look_at(sp + fwd * 12.0 + Vector3(0.0, 2.4, 0.0), Vector3.UP)
	await _save_shot("qa_gb_8_gameplay.png")

	# 9. Mindspace Junction Flyover & IT skyline
	var mf: Dictionary = main.map.get_landmark("mindspace_flyover")
	if not mf.is_empty():
		var mp := Vector3(float(mf["game"]["x"]), 0.0, float(mf["game"]["z"]))
		cam.global_position = mp + Vector3(-110.0, 48.0, 125.0)
		cam.look_at(mp + Vector3(0.0, 12.0, 0.0), Vector3.UP)
		await _save_shot("qa_gb_9_mindspace.png")

	# 10. 4-Vehicle lineup on Gachibowli arterial road
	main.hud.set_mode("title")
	main.hud._title_panel.visible = false
	var line_origin: Vector3 = sp
	var placed := {}
	for v in main.traffic.vehicles:
		var k := str(v["kind"])
		if placed.has(k): continue
		var n: Node3D = v["node"]
		if k == "auto": n.position = line_origin + Vector3(2.4, 0.08, 0.2)
		elif k == "car": n.position = line_origin + Vector3(-2.6, 0.08, 0.0)
		elif k == "bus": n.position = line_origin + Vector3(-6.4, 0.08, -1.5)
		n.rotation.y = main.scooter.yaw
		placed[k] = true
	cam.global_position = line_origin + fwd * 11.5 + Vector3(4.5, 2.8, 0.0)
	cam.look_at(line_origin + Vector3(-1.5, 1.35, 0.0), Vector3.UP)
	await _save_shot("qa_gb_10_vehicles.png")

	print("[GB QA DONE] All 10 real Gachibowli views captured!")
	quit(0)
