extends SceneTree
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var main := (ResourceLoader.load("res://scenes/Main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for _i in range(10): await physics_frame
	main._start_explore()
	main.set_physics_process(false)
	# Frame straight down the dual-carriageway boulevard where real concrete median dividers run!
	main.cam.global_position = Vector3(954.0, 6.2, 168.0)
	main.cam.look_at(Vector3(923.0, 0.4, 134.0), Vector3.UP)
	# Hide traffic just for this pure geometry check? No, keep traffic, just move cam above bus!
	for _i in range(8): await process_frame
	var err := root.get_texture().get_image().save_png("res://reports/qa_divider_closeup.png")
	print("[DIV QA] qa_divider_closeup.png err=%d" % err)
	# Check physics ray hit on top of road_dividers.glb!
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(Vector3(943.7, 5.0, 158.1), Vector3(943.7, -1.0, 158.1))
	var hit: Dictionary = space.intersect_ray(q)
	print("[DIV QA] Ray hit @ (943.7,158.1): ", hit)
	# Also check Police Van rear window & badge!
	main.police.dispatch_to(Vector3(964.0, 0.0, 147.0), "Test")
	main.police.van_node.position = Vector3(964.0, 0.08, 147.0)
	main.police.van_node.rotation.y = 0.0
	main.cam.global_position = Vector3(966.2, 2.5, 139.8)
	main.cam.look_at(Vector3(964.0, 1.3, 147.0), Vector3.UP)
	for _i in range(6): await process_frame
	var err2 := root.get_texture().get_image().save_png("res://reports/qa_police_rear.png")
	print("[DIV QA] qa_police_rear.png err=%d" % err2)
	quit(0)
