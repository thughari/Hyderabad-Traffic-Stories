extends SceneTree
func _initialize(): call_deferred("_run")
func _run():
    var main = ResourceLoader.load("res://scenes/Main.tscn").instantiate()
    root.add_child(main)
    for _i in range(8): await process_frame
    main._start_explore()
    main.traffic.visible = false
    main.set_physics_process(false)
    for ch in main.map.get_children():
        if ch.name.to_lower().contains("divider") or ch.name.to_lower().contains("road_div"):
            print("FOUND:", ch.name, " visible=", ch.visible, " kids=", ch.get_children())
            for k in ch.get_children():
                if k is MeshInstance3D:
                    print("  MI:", k.name, " vis=", k.visible, " aabb=", k.get_aabb(), " mat=", k.material_override, " tex=", k.material_override.albedo_texture if k.material_override else null)
    main.cam.global_position = Vector3(954.0, 8.0, 174.0)
    main.cam.look_at(Vector3(935.0, 0.4, 148.0), Vector3.UP)
    for _i in range(6): await process_frame
    root.get_texture().get_image().save_png("res://reports/qa_divider_nobus.png")
    quit(0)
