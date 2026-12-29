extends Node3D
## Root controller for Hyderabad Rush Hour: Chai Run (v2 — Bright Morning Real Hyderabad!).
## Uses HyderabadCityV2 (exact Shapely boolean-unioned OSM roads/plazas + 3,500+ morning pastel buildings),
## Blender v2 realistic vehicles (+Z forward natively!), morning sky shader, directional minimap & meme audio.

const RUN_DURATION := 180.0

var map: HyderabadCityV2
var scooter: ScooterController
var traffic: TrafficManager
var bump_mgr: BumpEventManager
var hud: HUD
var cam: Camera3D

var mode: String = "title"
var aerial_cam: bool = false
var time_elapsed: float = 0.0
var time_left: float = RUN_DURATION
var calm: int = 50
var chai_temp: float = 100.0
var bumps: int = 0
var stop_idx: int = 0
var stops: Array = []
var stop_beacons: Array[Node3D] = []
var _calm_timer: float = 0.0

func _ready() -> void:
	_setup_morning_environment()

	map = HyderabadCityV2.new()
	add_child(map)
	map.init_world()

	scooter = ScooterController.new()
	add_child(scooter)
	scooter.honked.connect(_on_scooter_honked)

	traffic = TrafficManager.new()
	add_child(traffic)
	traffic.spawn_from_map(map)

	bump_mgr = BumpEventManager.new()
	add_child(bump_mgr)
	bump_mgr.event_started.connect(func(t): mode = "bump"; scooter.active = false; hud.show_bump(t))
	bump_mgr.event_resolved.connect(_on_bump_resolved)
	bump_mgr.event_finished.connect(_on_bump_finished)

	cam = Camera3D.new()
	cam.fov = 56.0
	cam.far = 1400.0
	add_child(cam)

	hud = HUD.new()
	add_child(hud)
	hud.start_pressed.connect(_start_run)
	hud.resume_pressed.connect(_toggle_pause)
	hud.restart_pressed.connect(_start_run)
	hud.camera_toggle_pressed.connect(func(): aerial_cam = not aerial_cam)
	hud.mute_toggle_pressed.connect(func(): VoiceManager.toggle_mute())
	hud.choice_selected.connect(func(c): bump_mgr.resolve(c))
	hud.touch_input.connect(func(thr, st): scooter.touch_throttle = thr; scooter.touch_steer = st)
	hud.touch_honk.connect(func(): scooter.trigger_honk())

	_setup_real_stops()
	_place_player_at_start()
	hud.setup_minimap(map.drivable_segments, map.landmarks_by_key)
	hud.set_mode("title")

func _setup_morning_environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	sky.radiance_size = Sky.RADIANCE_SIZE_512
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
	env.ambient_light_energy = 0.92
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY

	# Crisp natural daylight SSAO + light haze (zero dark night crush or orange filter!)
	env.ssao_enabled = true
	env.ssao_radius = 1.4
	env.ssao_intensity = 0.95
	env.ssao_power = 1.2

	env.glow_enabled = true
	env.glow_normalized = true
	env.glow_intensity = 0.14
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.65

	env.fog_enabled = true
	env.fog_light_color = Color("dce8f2")
	env.fog_light_energy = 0.9
	env.fog_density = 0.00050
	env.fog_aerial_perspective = 0.55
	env.fog_sky_affect = 0.12

	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.84
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.05
	env.adjustment_saturation = 1.08
	we.environment = env
	add_child(we)

	# Warm crisp 8:30 AM Hyderabad morning sunlight (34° elevation) casting clean diagonal shadows!
	var sun := DirectionalLight3D.new()
	sun.light_color = Color("fff0d2")
	sun.light_energy = 1.78
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 240.0
	sun.directional_shadow_blend_splits = true
	sun.shadow_bias = 0.05
	sun.shadow_normal_bias = 1.3
	sun.rotation_degrees = Vector3(-34.0, -44.0, 0.0)
	add_child(sun)

func _setup_real_stops() -> void:
	var defs := [
		{"key": "laad_bazaar", "label": "Laad Bazaar", "voice": "deliver_laad", "color": Color("e04f86")},
		{"key": "gulzar_houz", "label": "Gulzar Houz", "voice": "deliver_gulzar", "color": Color("1ca39a")},
		{"key": "pathergatti", "label": "Pathergatti", "voice": "deliver_pathergatti", "color": Color("e68a20")}
	]
	stops.clear()
	stop_beacons.clear()
	for i in range(defs.size()):
		var d: Dictionary = defs[i]
		var lm := map.get_landmark(str(d["key"]))
		var raw := Vector3(float(lm["game"]["x"]), 0.0, float(lm["game"]["z"])) if not lm.is_empty() else Vector3(0.0, 0.0, -80.0 * (i + 1))
		var pos := map.snap_to_road(raw)
		stops.append({"label": d["label"], "voice": d["voice"], "pos": pos})

		var beacon := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 2.4
		cyl.bottom_radius = 3.6
		cyl.height = 38.0
		beacon.mesh = cyl
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(d["color"].r, d["color"].g, d["color"].b, 0.22)
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.emission_enabled = true
		mat.emission = d["color"]
		mat.emission_energy_multiplier = 0.55
		beacon.material_override = mat
		beacon.position = Vector3(pos.x, 19.0, pos.z)
		beacon.visible = (i == 0)
		add_child(beacon)
		stop_beacons.append(beacon)

func _place_player_at_start() -> void:
	# Clean wide south boulevard framing Charminar dead ahead in morning sunlight!
	var sp := map.snap_to_road(Vector3(-4.0, 0.0, 46.0))
	scooter.place_at(sp, atan2(-sp.x, -sp.z))
	scooter.visible = true

func _start_run() -> void:
	time_left = RUN_DURATION
	calm = 50
	chai_temp = 100.0
	bumps = 0
	stop_idx = 0
	_calm_timer = 0.0
	for i in range(stop_beacons.size()):
		stop_beacons[i].visible = (i == 0)
	_place_player_at_start()
	mode = "playing"
	scooter.active = true
	hud.set_mode("playing")
	VoiceManager.play_voice("start_run")

func _toggle_pause() -> void:
	if mode == "playing":
		mode = "paused"
		scooter.active = false
		hud.set_mode("paused")
	elif mode == "paused":
		mode = "playing"
		scooter.active = true
		hud.set_mode("playing")

func _on_scooter_honked(is_spam: bool) -> void:
	if is_spam:
		calm = maxi(0, calm - 5)
	else:
		traffic.yield_near(scooter.global_position, 16.0)

func _on_bump_resolved(_choice: String, calm_delta: int, time_cost: float) -> void:
	calm += calm_delta
	time_left = maxf(1.0, time_left - time_cost)
	hud.hide_bump()

func _on_bump_finished(vehicle: Dictionary) -> void:
	if not vehicle.is_empty():
		vehicle["in_drama"] = false
		vehicle["yield_timer"] = 1.6
	scooter.bump_grace = 5.5
	scooter.visible = true
	scooter.active = true
	mode = "playing"
	hud.set_mode("playing")

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_mute"):
		VoiceManager.toggle_mute()
	elif event.is_action_pressed("toggle_camera") and mode == "playing":
		aerial_cam = not aerial_cam
	elif event.is_action_pressed("pause"):
		_toggle_pause()
	elif event.is_action_pressed("restart") and mode in ["playing", "paused", "ended"]:
		_start_run()
	elif mode == "bump" and bump_mgr.active and not bump_mgr.resolving:
		if event.is_action_pressed("choice_1"): bump_mgr.resolve("chai")
		elif event.is_action_pressed("choice_2"): bump_mgr.resolve("apologize")
		elif event.is_action_pressed("choice_3"): bump_mgr.resolve("wait")

func _physics_process(delta: float) -> void:
	time_elapsed += delta
	if mode == "title":
		traffic.update_traffic(delta, Vector3(0, 0, -999), false, Vector3.ZERO)
		var a := time_elapsed * 0.14
		cam.global_position = Vector3(sin(a) * 68.0, 34.0 + sin(time_elapsed * 0.25) * 4.0, cos(a) * 68.0)
		cam.look_at(Vector3(0.0, 18.0, 0.0), Vector3.UP)
		return

	if mode == "bump":
		traffic.update_traffic(delta, scooter.global_position, true, bump_mgr.center_pos)
		var ang := time_elapsed * 0.35
		cam.global_position = cam.global_position.lerp(bump_mgr.center_pos + Vector3(sin(ang) * 11.5, 5.0, cos(ang) * 11.5), delta * 4.0)
		cam.look_at(bump_mgr.center_pos + Vector3(0.0, 1.8, 0.0), Vector3.UP)
		return

	if mode != "playing":
		return

	time_left -= delta
	chai_temp = maxf(25.0, chai_temp - delta * 0.12)
	if time_left <= 0.0:
		time_left = 0.0
		mode = "ended"
		scooter.active = false
		VoiceManager.play_sfx("timeout_bell")
		VoiceManager.play_voice("timeout")
		hud.show_end(false, stop_idx, calm, time_left, bumps)
		return

	var near := map.nearest_road(scooter.global_position, 22.0)
	var on_road := bool(near.get("on_road", false))
	scooter.tick(delta, on_road)
	traffic.update_traffic(delta, scooter.global_position, false, Vector3.ZERO)

	if on_road and absf(scooter.speed) > 4.0 and absf(scooter.speed) < 20.0:
		_calm_timer += delta
		if _calm_timer >= 4.5:
			_calm_timer = 0.0
			calm += 4

	if scooter.bump_grace <= 0.0 and absf(scooter.speed) > 2.5:
		for v in traffic.vehicles:
			if bool(v["in_drama"]):
				continue
			if scooter.global_position.distance_to(v["pos"]) < float(v["radius"]) + 1.45:
				bumps += 1
				calm = maxi(0, calm - 10)
				chai_temp = maxf(25.0, chai_temp - 5.0)
				scooter.visible = false
				bump_mgr.trigger(scooter.global_position, v)
				return

	if stop_idx < stops.size():
		var cur_stop: Dictionary = stops[stop_idx]
		if scooter.global_position.distance_to(cur_stop["pos"]) <= 9.5:
			stop_beacons[stop_idx].visible = false
			calm += 25 + int(round(chai_temp * 0.2))
			VoiceManager.play_sfx("delivery_chime")
			VoiceManager.play_voice(str(cur_stop["voice"]))
			stop_idx += 1
			if stop_idx >= stops.size():
				mode = "ended"
				scooter.active = false
				VoiceManager.play_sfx("victory_jingle")
				VoiceManager.play_voice("victory")
				hud.show_end(true, stop_idx, calm, time_left, bumps)
				return
			stop_beacons[stop_idx].visible = true

	var p := scooter.global_position
	var fwd := Vector3(sin(scooter.yaw), 0.0, cos(scooter.yaw))
	if aerial_cam:
		cam.global_position = cam.global_position.lerp(p + Vector3(24.0, 118.0, 96.0), delta * 3.5)
		cam.look_at(p + Vector3(0.0, 4.0, -24.0), Vector3.UP)
	else:
		cam.global_position = cam.global_position.lerp(p - fwd * 9.8 + Vector3(0.0, 4.6, 0.0), delta * 6.5)
		cam.look_at(p + fwd * 10.5 + Vector3(0.0, 2.3, 0.0), Vector3.UP)

	var geo := map.ct.game_to_wgs84(p)
	var cur_lbl := "ALL DONE"
	var stop_pos := Vector3.ZERO
	var stop_short := ""
	var has_stop := stop_idx < stops.size()
	if has_stop:
		var cs: Dictionary = stops[stop_idx]
		stop_pos = cs["pos"]
		stop_short = str(cs["label"])
		cur_lbl = "STOP %d/3 · %s (%d m)" % [stop_idx + 1, stop_short, int(round(p.distance_to(stop_pos)))]
	hud.update_hud(time_left, stop_idx, calm, int(round(chai_temp)), cur_lbl, geo.y, geo.x)
	hud.update_minimap(p, scooter.yaw, stop_pos, has_stop, stop_short, traffic.vehicles)
