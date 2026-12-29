extends Node3D
## Root controller for Hyderabad Rush Hour: Gachibowli Open Exploration (NO timer, NO delivery fail!)
## - Free-roam riding across real OpenStreetMap + Overture Maps Gachibowli (flyovers, metro, parks, IT towers)
## - Click bottom-right Minimap OR press Tab to open the FULL interactive map & click to drop a waypoint pin!
## - Circular minimap + translucent 3D waypoint beacon guide you straight to your marked point!
## - Free aerial Cam (C): movable, rotatable, zoomable + click-to-focus over the full terrain!

var map: GachibowliCity
var scooter: ScooterController
var traffic: TrafficManager
var signals: TrafficSignalManager
var police: PoliceVanManager
var decorator: WorldDecorator
var gpu_particles: GraphicsParticles
var planar_refl: PlanarReflector
var vol_shafts: Node3D
var weather: WeatherSystem
var _sun_ref: DirectionalLight3D
var motion_blur_enabled: bool = true
var _mb_mat: ShaderMaterial
var _prev_cam_yaw: float = 0.0
var hud: HUD
var cam: Camera3D
var env_ref: Environment

var mode: String = "title" # title | playing | map | paused
var aerial_cam: bool = false
var time_elapsed: float = 0.0

# Free movable/zoomable aerial camera state (Cam C)
var free_cam_target: Vector3 = Vector3.ZERO
var free_cam_dist: float = 380.0
var free_cam_yaw: float = 0.0
var free_cam_pitch: float = 0.72 # radians (~41 deg tilt)
var _cam_dragging_pan: bool = false
var _cam_dragging_orbit: bool = false
var _mouse_down_pos: Vector2 = Vector2.ZERO
var _mouse_drag_dist: float = 0.0

# Interactive mouse-orbit & zoom chase camera state (while riding!)
var chase_yaw_offset: float = 0.0
var chase_pitch: float = 0.34 # radians (~20 deg down-tilt)
var chase_dist: float = 10.8
var _chase_dragging: bool = false
var _chase_idle_timer: float = 0.0
var _cam_shake: float = 0.0

var has_waypoint: bool = false
var waypoint_pos: Vector3 = Vector3.ZERO
var waypoint_label: String = ""
var _wp_beacon: MeshInstance3D

func _ready() -> void:
	_setup_morning_environment()

	map = GachibowliCity.new()
	add_child(map)
	map.init_world()

	scooter = ScooterController.new()
	add_child(scooter)
	scooter.honked.connect(_on_scooter_honked)
	scooter.collided.connect(func(strength: float, _wpos: Vector3): _cam_shake = maxf(_cam_shake, strength * 0.52))
	scooter.crashed.connect(func(wpos: Vector3, reason: String):
		VoiceManager.subtitle_shown.emit("Rider", "Ayyo! Fell off the bike — getting back up!")
		if police != null:
			police.dispatch_to(wpos, reason)
	)

	_place_player_at_start()

	traffic = TrafficManager.new()
	add_child(traffic)
	traffic.spawn_from_map(map, scooter.global_position)

	signals = TrafficSignalManager.new()
	add_child(signals)
	signals.setup(map)

	police = PoliceVanManager.new()
	add_child(police)
	police.setup(map, traffic)
	police.status_message.connect(func(speaker: String, text: String): VoiceManager.subtitle_shown.emit(speaker, text))

	decorator = WorldDecorator.new()
	add_child(decorator)
	decorator.populate(map)

	gpu_particles = GraphicsParticles.new()
	add_child(gpu_particles)
	gpu_particles.setup(scooter)

	_setup_ibl_probe_and_reflection()
	_setup_volumetric_shafts()
	_setup_motion_blur_layer()

	weather = WeatherSystem.new()
	add_child(weather)
	weather.setup(env_ref, _sun_ref, vol_shafts, map)
	weather.set_weather("Golden") # Atmospheric Hyderabad twilight default (press F to cycle!)
	weather.snap_instant()
	weather.weather_changed.connect(func(m: String):
		if hud != null: hud.set_weather_label(m)
		VoiceManager.subtitle_shown.emit("Weather", "Switched to %s" % m)
	)

	cam = Camera3D.new()
	cam.fov = 56.0
	cam.far = 1200.0
	add_child(cam)

	_build_waypoint_beacon()

	hud = HUD.new()
	add_child(hud)
	hud.start_pressed.connect(_start_explore)
	hud.resume_pressed.connect(_toggle_pause)
	hud.restart_pressed.connect(_start_explore)
	hud.camera_toggle_pressed.connect(_toggle_camera)
	hud.camera_zoom_delta.connect(_zoom_free_cam)
	hud.camera_center_pressed.connect(func(): free_cam_target = scooter.global_position)
	hud.graphics_preset_changed.connect(func(preset: String): GraphicsSettings.apply_preset(preset, self))
	hud.weather_cycle_pressed.connect(func(): weather.cycle_weather())
	hud.color_grade_changed.connect(func(g: String): weather.apply_color_grade(g))
	hud.mute_toggle_pressed.connect(func(): VoiceManager.toggle_mute())
	hud.map_toggle_pressed.connect(_toggle_full_map)
	hud.waypoint_selected.connect(_on_waypoint_selected)
	hud.waypoint_cleared.connect(_on_waypoint_cleared)
	hud.touch_input.connect(func(thr, st): scooter.touch_throttle = thr; scooter.touch_steer = st)
	hud.touch_honk.connect(func(): scooter.trigger_honk())

	hud.setup_minimap(map.drivable_segments, map.landmarks_by_key)
	hud.set_mode("title")

func _build_waypoint_beacon() -> void:
	_wp_beacon = MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 2.0
	cyl.bottom_radius = 3.2
	cyl.height = 90.0
	_wp_beacon.mesh = cyl
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(1.0, 0.28, 0.50, 0.26)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.emission_enabled = true
	mat.emission = Color("ff4d7d")
	mat.emission_energy_multiplier = 0.85
	_wp_beacon.material_override = mat
	_wp_beacon.visible = false
	add_child(_wp_beacon)

func _setup_morning_environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	var sky_shader_path := "res://shaders/morning_sky.gdshader"
	if ResourceLoader.exists(sky_shader_path):
		var sm := ShaderMaterial.new()
		sm.shader = ResourceLoader.load(sky_shader_path) as Shader
		sky.sky_material = sm
	else:
		var proc := ProceduralSkyMaterial.new()
		proc.sky_top_color = Color("2f6ec4")
		proc.sky_horizon_color = Color("e2edf2")
		proc.ground_bottom_color = Color("8c847a")
		sky.sky_material = proc
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.72
	env.ambient_light_energy = 0.90
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY

	# HDR Bloom (Technique 11): crisp threshold so ONLY bright emissives & glints glow!
	env.glow_enabled = true
	env.glow_normalized = true
	env.glow_intensity = 0.38
	env.glow_strength = 0.85
	env.glow_bloom = 0.10
	env.glow_hdr_threshold = 1.15
	env.glow_hdr_scale = 2.0
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	env.set_glow_level(1, 0.8)
	env.set_glow_level(2, 0.65)
	env.set_glow_level(3, 0.45)
	env.set_glow_level(4, 0.25)

	env.fog_enabled = true
	env.fog_light_color = Color("d8e6f0")
	env.fog_light_energy = 0.85
	env.fog_density = 0.00056
	env.fog_aerial_perspective = 0.28
	env.fog_sky_affect = 0.14

	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.80
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.07
	env.adjustment_saturation = 1.06
	we.environment = env
	env_ref = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.light_color = Color("ffeed0")
	sun.light_energy = 1.66
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 135.0
	sun.directional_shadow_blend_splits = true
	sun.shadow_bias = 0.045
	sun.shadow_normal_bias = 1.25
	sun.rotation_degrees = Vector3(-34.0, -44.0, 0.0)
	_sun_ref = sun
	add_child(sun)

func _setup_ibl_probe_and_reflection() -> void:
	# Localized ReflectionProbe (Technique 5: IBL capturing surrounding real Gachibowli buildings & sky!)
	var probe := ReflectionProbe.new()
	probe.position = Vector3(965.0, 12.0, 130.0)
	probe.size = Vector3(260.0, 80.0, 260.0)
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.intensity = 0.85
	probe.ambient_mode = ReflectionProbe.AMBIENT_ENVIRONMENT
	add_child(probe)

	# Roadside reflective plaza / rainwater mirror pool with TRUE SubViewport planar reflection (Technique 7!)
	var pool := MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(22.0, 32.0)
	pool.mesh = pm
	pool.position = Vector3(992.0, 0.14, 118.0)
	add_child(pool)
	planar_refl = PlanarReflector.new()
	add_child(planar_refl)
	var n_tex := ResourceLoader.load("res://assets/textures/world_v3/deccan_ground_normal.png") as Texture2D
	planar_refl.setup(pool, 0.14, 256, n_tex)

func _setup_volumetric_shafts() -> void:
	# Subtle additive depth-faded morning sunbeams (Technique 10: Forward Mobile volumetric approximation!)
	vol_shafts = Node3D.new()
	vol_shafts.name = "VolumetricSunShafts"
	var sm := ShaderMaterial.new()
	sm.shader = ResourceLoader.load("res://shaders/volumetric_shaft.gdshader") as Shader
	sm.set_shader_parameter("intensity", 0.085)
	sm.set_shader_parameter("beam_color", Color("ffebc2"))
	var cyl := CylinderMesh.new(); cyl.top_radius = 2.8; cyl.bottom_radius = 9.5; cyl.height = 56.0; cyl.radial_segments = 16
	for pos in [Vector3(954.0, 24.0, 102.0), Vector3(978.0, 25.0, 74.0), Vector3(948.0, 24.0, 44.0)]:
		var mi := MeshInstance3D.new()
		mi.mesh = cyl; mi.material_override = sm
		mi.position = pos; mi.rotation_degrees = Vector3(26.0, -34.0, 18.0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		vol_shafts.add_child(mi)
	add_child(vol_shafts)

func _setup_motion_blur_layer() -> void:
	# Speed- & turn-reactive radial motion blur post-process (Technique 12!)
	var cl := CanvasLayer.new()
	cl.layer = 5
	var cr := ColorRect.new()
	cr.set_anchors_preset(Control.PRESET_FULL_RECT)
	cr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mb_mat = ShaderMaterial.new()
	_mb_mat.shader = ResourceLoader.load("res://shaders/motion_blur.gdshader") as Shader
	_mb_mat.set_shader_parameter("blur_strength", 0.0)
	cr.material = _mb_mat
	cl.add_child(cr)
	add_child(cl)

func _place_player_at_start() -> void:
	# Wide Old Mumbai Hwy / Gachibowli arterial right behind the green NH-65 gantry!
	var gp := map.snap_to_road(Vector3(980.0, 0.0, 120.0))
	var sp := Vector3(gp.x, 0.0, gp.z + 28.0)
	scooter.place_at(sp, atan2(gp.x - sp.x, gp.z - sp.z))
	scooter.visible = true

func _start_explore() -> void:
	_place_player_at_start()
	aerial_cam = false
	_cam_dragging_pan = false
	_cam_dragging_orbit = false
	_chase_dragging = false
	_chase_idle_timer = 0.0
	chase_yaw_offset = 0.0
	chase_pitch = 0.34
	chase_dist = 10.8
	if env_ref != null:
		env_ref.fog_enabled = true
	hud.set_aerial_cam_ui(false)
	# Snap camera cleanly behind scooter right away (no sweep through walls from title orbit!)
	var p := scooter.global_position
	var fwd := Vector3(sin(scooter.yaw), 0.0, cos(scooter.yaw))
	cam.far = 1200.0
	cam.global_position = p - fwd * 9.8 + Vector3(0.0, 4.6, 0.0)
	cam.look_at(p + fwd * 10.5 + Vector3(0.0, 2.3, 0.0), Vector3.UP)
	mode = "playing"
	scooter.active = true
	hud.set_mode("playing")

func _toggle_pause() -> void:
	if mode == "playing":
		mode = "paused"
		scooter.active = false
		hud.set_mode("paused")
	elif mode == "paused":
		mode = "playing"
		scooter.active = true
		hud.set_mode("playing")
	elif mode == "map":
		_toggle_full_map()

func _toggle_full_map() -> void:
	if mode == "playing":
		mode = "map"
		scooter.active = false
		hud.update_minimap(scooter.global_position, scooter.yaw, waypoint_pos, has_waypoint, waypoint_label, traffic.vehicles)
		hud.set_mode("map")
	elif mode == "map":
		mode = "playing"
		scooter.active = true
		hud.set_mode("playing")

func _zoom_free_cam(factor: float) -> void:
	free_cam_dist = clampf(free_cam_dist * factor, 22.0, 2200.0)

func _toggle_camera() -> void:
	aerial_cam = not aerial_cam
	_cam_dragging_pan = false
	_cam_dragging_orbit = false
	if aerial_cam:
		# Expand far clipping plane & lift fog so the ENTIRE Gachibowli terrain is razor clear!
		cam.far = 4800.0
		if env_ref != null:
			env_ref.fog_enabled = false
		free_cam_target = scooter.global_position
		free_cam_dist = 380.0
		free_cam_yaw = scooter.yaw + PI
		free_cam_pitch = 0.72
		scooter.active = false
		hud.set_aerial_cam_ui(true)
	else:
		cam.far = 1200.0
		if env_ref != null:
			env_ref.fog_enabled = true
		scooter.active = (mode == "playing")
		hud.set_aerial_cam_ui(false)

func _on_waypoint_selected(pos: Vector3, label: String) -> void:
	has_waypoint = true
	waypoint_pos = map.snap_to_road(pos)
	waypoint_label = label
	_wp_beacon.position = Vector3(waypoint_pos.x, 45.0, waypoint_pos.z)
	_wp_beacon.visible = true
	hud.update_minimap(scooter.global_position, scooter.yaw, waypoint_pos, true, waypoint_label, traffic.vehicles)

func _on_waypoint_cleared() -> void:
	has_waypoint = false
	waypoint_label = ""
	_wp_beacon.visible = false
	hud.update_minimap(scooter.global_position, scooter.yaw, Vector3.ZERO, false, "", traffic.vehicles)

func _on_scooter_honked(is_spam: bool) -> void:
	if not is_spam:
		traffic.yield_near(scooter.global_position, 16.0)
	var lines := ["Pakkaku jarugu ra!", "Horn kottu daari ista!", "Light le bhai, chill!", "Indicator esko anna!"]
	VoiceManager.subtitle_shown.emit("Street", lines[randi() % lines.size()])

func _district_name(p: Vector3) -> String:
	if p.x > 4400.0: return "Jubilee Hills Check Post"
	if p.x > 3350.0 and p.z < 550.0: return "Madhapur · 100 Ft Rd"
	if p.x > 2400.0 and p.z > 400.0: return "Durgam Cheruvu · Cable Bridge"
	if p.x > 1400.0 and p.z < -700.0: return "HITEC City · Cyber Towers"
	if p.z > 820.0 and p.x > 650.0: return "Biodiversity Park"
	if p.x > 1020.0 and p.z < 260.0: return "Mindspace · IKEA"
	if p.x < -560.0 and p.z < -480.0: return "DLF Cyber City"
	if p.x > 340.0 and p.z < -90.0: return "Deloitte · Raidurg"
	if p.z > 420.0 and p.x < -40.0: return "Telecom Nagar"
	if p.x > 780.0: return "Gachibowli · Old Mumbai Hwy"
	return "Gachibowli Junction"

func _pick_world_point(screen_pos: Vector2) -> Dictionary:
	var origin := cam.project_ray_origin(screen_pos)
	var dir := cam.project_ray_normal(screen_pos)
	var space := get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(origin, origin + dir * 4800.0)
	var hit := space.intersect_ray(q)
	if not hit.is_empty():
		var hp: Vector3 = hit["position"]
		return {"ok": true, "pos": Vector3(clampf(hp.x, -2200.0, 2200.0), maxf(0.0, hp.y), clampf(hp.z, -2200.0, 2200.0))}
	if absf(dir.y) > 0.001:
		var t := -origin.y / dir.y
		if t > 0.0:
			var gp := origin + dir * t
			return {"ok": true, "pos": Vector3(clampf(gp.x, -2200.0, 2200.0), 0.0, clampf(gp.z, -2200.0, 2200.0))}
	return {"ok": false}

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_mute"):
		VoiceManager.toggle_mute()
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F:
		if mode == "playing":
			weather.cycle_weather()
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_TAB:
		if mode in ["playing", "map"]:
			_toggle_full_map()
	elif event.is_action_pressed("toggle_camera") and mode == "playing":
		_toggle_camera()
	elif event.is_action_pressed("pause"):
		_toggle_pause()
	elif event.is_action_pressed("restart") and mode in ["playing", "paused"]:
		_start_explore()

	if mode != "playing":
		return

	# --- Mouse orbit / zoom while riding behind the scooter ---
	if not aerial_cam:
		if event is InputEventMouseButton:
			var mbc := event as InputEventMouseButton
			if mbc.button_index == MOUSE_BUTTON_WHEEL_UP and mbc.pressed:
				chase_dist = clampf(chase_dist * 0.88, 5.5, 32.0)
			elif mbc.button_index == MOUSE_BUTTON_WHEEL_DOWN and mbc.pressed:
				chase_dist = clampf(chase_dist * 1.14, 5.5, 32.0)
			elif mbc.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE]:
				_chase_dragging = mbc.pressed
				if mbc.pressed:
					_chase_idle_timer = 0.0
					if mbc.double_click and mbc.button_index == MOUSE_BUTTON_LEFT:
						chase_yaw_offset = 0.0
						chase_pitch = 0.34
						chase_dist = 10.8
		elif event is InputEventMouseMotion and _chase_dragging:
			var mmc := event as InputEventMouseMotion
			chase_yaw_offset -= mmc.relative.x * 0.0075
			chase_pitch = clampf(chase_pitch + mmc.relative.y * 0.0055, 0.08, 1.15)
			_chase_idle_timer = 0.0
		elif event is InputEventScreenDrag:
			var sdc := event as InputEventScreenDrag
			chase_yaw_offset -= sdc.relative.x * 0.0065
			chase_pitch = clampf(chase_pitch + sdc.relative.y * 0.0045, 0.08, 1.15)
			_chase_idle_timer = 0.0
		elif event is InputEventMagnifyGesture:
			var mgc := event as InputEventMagnifyGesture
			if mgc.factor > 0.01:
				chase_dist = clampf(chase_dist / mgc.factor, 5.5, 32.0)
		return

	# --- Free Aerial Cam (C): drag-pan, click-to-focus, right-drag orbit, wheel zoom ---
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_zoom_free_cam(0.84)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_zoom_free_cam(1.19)
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				_cam_dragging_pan = true
				_mouse_down_pos = mb.position
				_mouse_drag_dist = 0.0
			else:
				_cam_dragging_pan = false
				if _mouse_drag_dist < 6.0:
					var picked := _pick_world_point(mb.position)
					if bool(picked.get("ok", false)):
						free_cam_target = picked["pos"]
						if mb.double_click:
							_zoom_free_cam(0.65)
		elif mb.button_index == MOUSE_BUTTON_RIGHT or mb.button_index == MOUSE_BUTTON_MIDDLE:
			_cam_dragging_orbit = mb.pressed
	elif event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		if _cam_dragging_orbit:
			free_cam_yaw -= mm.relative.x * 0.0065
			free_cam_pitch = clampf(free_cam_pitch + mm.relative.y * 0.0055, 0.18, 1.46)
		elif _cam_dragging_pan:
			_mouse_drag_dist += mm.relative.length()
			var scale_pan := maxf(0.18, free_cam_dist * 0.00145)
			var right := Vector3(cos(free_cam_yaw), 0.0, -sin(free_cam_yaw))
			var back := Vector3(sin(free_cam_yaw), 0.0, cos(free_cam_yaw))
			free_cam_target -= (right * mm.relative.x + back * mm.relative.y) * scale_pan
			free_cam_target.x = clampf(free_cam_target.x, -2200.0, 2200.0)
			free_cam_target.z = clampf(free_cam_target.z, -2200.0, 2200.0)
	elif event is InputEventScreenDrag:
		var sd := event as InputEventScreenDrag
		var scale_sd := maxf(0.18, free_cam_dist * 0.0016)
		var right := Vector3(cos(free_cam_yaw), 0.0, -sin(free_cam_yaw))
		var back := Vector3(sin(free_cam_yaw), 0.0, cos(free_cam_yaw))
		free_cam_target -= (right * sd.relative.x + back * sd.relative.y) * scale_sd
		free_cam_target.x = clampf(free_cam_target.x, -2200.0, 5600.0)
		free_cam_target.z = clampf(free_cam_target.z, -2200.0, 2400.0)
	elif event is InputEventMagnifyGesture:
		var mg := event as InputEventMagnifyGesture
		if mg.factor > 0.01:
			_zoom_free_cam(1.0 / mg.factor)
	elif event is InputEventKey and event.pressed:
		if event.keycode in [KEY_EQUAL, KEY_KP_ADD, KEY_Z]:
			_zoom_free_cam(0.84)
		elif event.keycode in [KEY_MINUS, KEY_KP_SUBTRACT, KEY_X]:
			_zoom_free_cam(1.19)
		elif event.keycode == KEY_HOME:
			free_cam_target = scooter.global_position

func _compass_dir(yaw: float) -> String:
	# +Z = South, -Z = North, +X = East, -X = West
	var deg := fmod(rad_to_deg(atan2(sin(yaw), -cos(yaw))) + 360.0, 360.0)
	var dirs := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
	return dirs[int(round(deg / 45.0)) % 8]

func _physics_process(delta: float) -> void:
	time_elapsed += delta
	if mode == "title":
		signals.tick(delta)
		decorator.tick(delta)
		traffic.update_traffic(delta, scooter.global_position, false, Vector3.ZERO, signals)
		var a := time_elapsed * 0.10
		cam.far = 2600.0
		cam.global_position = Vector3(sin(a) * 240.0, 125.0 + sin(time_elapsed * 0.2) * 10.0, cos(a) * 240.0)
		cam.look_at(Vector3(0.0, 12.0, 0.0), Vector3.UP)
		return

	if mode != "playing":
		return

	var near := map.nearest_road(scooter.global_position, 22.0)
	var on_road := bool(near.get("on_road", false))
	signals.tick(delta)
	decorator.tick(delta)
	if weather != null:
		weather.tick(delta, scooter.global_position)
	if not aerial_cam:
		scooter.tick(delta, on_road)
	traffic.update_traffic(delta, scooter.global_position, false, Vector3.ZERO, signals)
	police.tick(delta, scooter.global_position)
	if not aerial_cam and not scooter.is_fallen:
		traffic.resolve_scooter_collision(scooter)

	# Auto-clear waypoint gently on arrival with a nice chime (no game-over!)
	if has_waypoint and scooter.global_position.distance_to(waypoint_pos) <= 14.0:
		VoiceManager.play_sfx("delivery_chime")
		_on_waypoint_cleared()

	var p := scooter.global_position
	var fwd := Vector3(sin(scooter.yaw), 0.0, cos(scooter.yaw))
	if aerial_cam:
		# Smooth movable, rotatable & zoomable free aerial camera!
		var move_in := Vector2.ZERO
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): move_in.y -= 1.0
		if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): move_in.y += 1.0
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): move_in.x -= 1.0
		if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): move_in.x += 1.0
		if Input.is_key_pressed(KEY_Q): free_cam_yaw += 1.45 * delta
		if Input.is_key_pressed(KEY_E): free_cam_yaw -= 1.45 * delta
		if move_in.length_squared() > 0.0:
			move_in = move_in.normalized()
			var pan_spd := maxf(55.0, free_cam_dist * 0.92)
			var r_vec := Vector3(cos(free_cam_yaw), 0.0, -sin(free_cam_yaw))
			var b_vec := Vector3(sin(free_cam_yaw), 0.0, cos(free_cam_yaw))
			free_cam_target += (r_vec * move_in.x + b_vec * move_in.y) * pan_spd * delta
			free_cam_target.x = clampf(free_cam_target.x, -2200.0, 2200.0)
			free_cam_target.z = clampf(free_cam_target.z, -2200.0, 2200.0)

		var horiz := free_cam_dist * cos(free_cam_pitch)
		var vert := free_cam_dist * sin(free_cam_pitch)
		var offset := Vector3(sin(free_cam_yaw) * horiz, vert, cos(free_cam_yaw) * horiz)
		var cam_goal := free_cam_target + offset
		cam.global_position = cam.global_position.lerp(cam_goal, clampf(delta * 9.0, 0.0, 1.0))
		cam.look_at(free_cam_target, Vector3.UP)
	else:
		# Smooth chase camera with mouse click-drag orbit & scroll zoom!
		if not _chase_dragging and absf(scooter.speed) > 2.2:
			_chase_idle_timer += delta
			if _chase_idle_timer > 2.2:
				chase_yaw_offset = lerpf(chase_yaw_offset, 0.0, clampf(delta * 2.4, 0.0, 1.0))
		var eff_yaw := scooter.yaw + PI + chase_yaw_offset
		var c_horiz := chase_dist * cos(chase_pitch)
		var c_vert := maxf(1.5, chase_dist * sin(chase_pitch))
		var c_offset := Vector3(sin(eff_yaw) * c_horiz, c_vert + 1.4, cos(eff_yaw) * c_horiz)
		var look_pt := p + Vector3(0.0, 2.0, 0.0) + fwd * (4.0 * clampf(1.0 - absf(chase_yaw_offset) / PI, 0.0, 1.0))
		cam.global_position = cam.global_position.lerp(p + c_offset, clampf(delta * 8.0, 0.0, 1.0))
		if _cam_shake > 0.005:
			_cam_shake = maxf(0.0, _cam_shake - delta * 1.9)
			cam.global_position += Vector3(sin(time_elapsed * 58.0), cos(time_elapsed * 47.0) * 0.6, sin(time_elapsed * 63.0)) * _cam_shake
		cam.look_at(look_pt, Vector3.UP)

	var look_geo_pos := free_cam_target if aerial_cam else p
	map.update_nameplate_stream(look_geo_pos, delta, aerial_cam)
	if gpu_particles != null:
		gpu_particles.follow_player(p, scooter.speed)
	if planar_refl != null:
		planar_refl.sync_camera(cam)
	if _mb_mat != null:
		var spd_b := clampf((absf(scooter.speed) - 10.0) / 18.0, 0.0, 1.0) * 0.016
		var cur_yaw := cam.global_rotation.y
		var turn_b := clampf(absf(angle_difference(_prev_cam_yaw, cur_yaw)) / maxf(0.01, delta) * 0.0025, 0.0, 0.010)
		_prev_cam_yaw = cur_yaw
		var mb_val := (spd_b + turn_b) if (motion_blur_enabled and not aerial_cam) else 0.0
		_mb_mat.set_shader_parameter("blur_strength", mb_val)
	var geo := map.ct.game_to_wgs84(look_geo_pos)
	var dist_name := _district_name(look_geo_pos)
	var route_txt := "%s · Click Minimap or Tab" % dist_name
	if aerial_cam:
		route_txt = "%s · Free Cam %d m" % [dist_name, int(round(free_cam_dist))]
	elif has_waypoint:
		route_txt = "%s → %s (%d m)" % [dist_name, waypoint_label, int(round(Vector2(waypoint_pos.x - p.x, waypoint_pos.z - p.z).length()))]
	var spd_kmh := int(round(absf(scooter.speed) * 3.6))
	hud.update_explore_hud(spd_kmh, _compass_dir(scooter.yaw), route_txt, geo.y, geo.x)
	hud.update_minimap(p, scooter.yaw, waypoint_pos, has_waypoint, waypoint_label, traffic.vehicles)
