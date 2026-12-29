class_name WeatherSystem
extends Node3D
## Unified Dynamic Weather, Wetness, GPU Rain, Lightning & Cinematic Color Grading System!
## Modes: Clear | Golden | Drizzle | Heavy Rain | Storm | Night
## Couples seamlessly with:
##  - Road/flyover wet_road.gdshader (darkening, roughness drop, puddles, animated ripples!)
##  - Wind-driven GPUParticles3D rain streaks + ground splash rings around player
##  - Screen-space slanted rain streak overlay (screen_rain.gdshader)
##  - Directional sunlight elevation/color, HDR sky tint, atmospheric fog & volumetric beams
##  - HDR bloom & distant lightning flashes in Storm mode
##  - Matching cinematic Color Grading presets (color_grade.gdshader)

signal weather_changed(mode_name: String)

const MODES := ["Clear", "Golden", "Drizzle", "Heavy Rain", "Storm", "Night"]
const GRADE_PRESETS := ["Daylight", "Golden Hour", "Overcast", "Rainy", "Storm", "Night", "Cinematic"]

var current_mode: String = "Clear"
var current_grade: String = "Daylight"
var wetness: float = 0.0
var rain_intensity: float = 0.0

var _target_wet: float = 0.0
var _target_rain: float = 0.0
var _env: Environment
var _sun: DirectionalLight3D
var _shafts: Node3D
var _road_mat: ShaderMaterial
var _rain_particles: GPUParticles3D
var _splash_particles: GPUParticles3D
var _screen_rain_mat: ShaderMaterial
var _grade_mat: ShaderMaterial
var _lightning_timer: float = 5.0
var _flash_energy: float = 0.0
var _base_sun_energy: float = 1.66
var _quality_scale: float = 1.0

func setup(env: Environment, sun: DirectionalLight3D, shafts: Node3D, city: GachibowliCity) -> void:
	_env = env
	_sun = sun
	_shafts = shafts
	_attach_wet_road_shader(city)
	_build_rain_gpu_particles()
	_build_post_layers()
	set_weather("Clear")

func _attach_wet_road_shader(city: GachibowliCity) -> void:
	if city == null:
		return
	_road_mat = ShaderMaterial.new()
	_road_mat.shader = ResourceLoader.load("res://shaders/wet_road.gdshader") as Shader
	var a_tex := ResourceLoader.load("res://assets/textures/polyhaven/asphalt_02/albedo.png") as Texture2D
	var r_tex := ResourceLoader.load("res://assets/textures/polyhaven/asphalt_02/roughness.png") as Texture2D
	_road_mat.set_shader_parameter("albedo_tex", a_tex)
	_road_mat.set_shader_parameter("roughness_tex", r_tex)
	_road_mat.set_shader_parameter("base_tint", Color(0.64, 0.66, 0.70))
	_road_mat.set_shader_parameter("wetness", 0.0)
	_road_mat.set_shader_parameter("rain_intensity", 0.0)

	# Apply wet_road shader cleanly to ground asphalt & elevated flyover decks!
	for ch in city.get_children():
		var nm := str(ch.name).to_lower()
		if nm.contains("roads_asphalt") or nm.contains("flyover_decks"):
			var st: Array[Node] = [ch]
			while not st.is_empty():
				var n: Node = st.pop_back()
				if n is MeshInstance3D:
					(n as MeshInstance3D).material_override = _road_mat
				for k in n.get_children():
					st.append(k)

func _build_rain_gpu_particles() -> void:
	# 1. Wind-slanted stretched GPU raindrop streaks around the player!
	_rain_particles = GPUParticles3D.new()
	_rain_particles.amount = 1400
	_rain_particles.lifetime = 0.85
	_rain_particles.visibility_aabb = AABB(Vector3(-45, -24, -45), Vector3(90, 48, 90))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(38.0, 2.0, 38.0)
	pm.direction = Vector3(0.24, -1.0, 0.08)
	pm.spread = 4.0
	pm.initial_velocity_min = 24.0
	pm.initial_velocity_max = 31.0
	pm.gravity = Vector3(0.0, -9.8, 0.0)
	_rain_particles.process_material = pm

	var q := QuadMesh.new(); q.size = Vector2(0.045, 1.35)
	var rm := StandardMaterial3D.new()
	rm.albedo_color = Color(0.80, 0.88, 0.98, 0.52)
	rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	q.material = rm
	_rain_particles.draw_pass_1 = q
	_rain_particles.emitting = false
	add_child(_rain_particles)

	# 2. Ground raindrop splash bursts directly on the road around the player!
	_splash_particles = GPUParticles3D.new()
	_splash_particles.amount = 160
	_splash_particles.lifetime = 0.28
	var spm := ParticleProcessMaterial.new()
	spm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	spm.emission_box_extents = Vector3(18.0, 0.1, 18.0)
	spm.direction = Vector3(0.0, 1.0, 0.0)
	spm.spread = 35.0
	spm.initial_velocity_min = 0.8
	spm.initial_velocity_max = 1.9
	spm.gravity = Vector3(0.0, -8.5, 0.0)
	_splash_particles.process_material = spm
	var sq := QuadMesh.new(); sq.size = Vector2(0.32, 0.20)
	var ring_img := Image.create(32, 32, false, Image.FORMAT_RGBA8)
	for py in range(32):
		for px in range(32):
			var rd := Vector2(px - 15.5, py - 15.5).length() / 15.5
			var a := clampf(1.0 - absf(rd - 0.65) * 4.5, 0.0, 1.0) * smoothstep(1.0, 0.72, rd)
			ring_img.set_pixel(px, py, Color(0.86, 0.92, 1.0, a * 0.52))
	var sm := StandardMaterial3D.new()
	sm.albedo_texture = ImageTexture.create_from_image(ring_img)
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	sq.material = sm
	_splash_particles.draw_pass_1 = sq
	_splash_particles.emitting = false
	add_child(_splash_particles)

func _build_post_layers() -> void:
	# Layer 4: Screen-space rain streaks (behind HUD layer 10!)
	var cl_r := CanvasLayer.new(); cl_r.layer = 4
	var cr_r := ColorRect.new(); cr_r.set_anchors_preset(Control.PRESET_FULL_RECT); cr_r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_screen_rain_mat = ShaderMaterial.new()
	_screen_rain_mat.shader = ResourceLoader.load("res://shaders/screen_rain.gdshader") as Shader
	_screen_rain_mat.set_shader_parameter("rain_amount", 0.0)
	cr_r.material = _screen_rain_mat
	cl_r.add_child(cr_r); add_child(cl_r)

	# Layer 6: Cinematic Color Grading pass!
	var cl_g := CanvasLayer.new(); cl_g.layer = 6
	var cr_g := ColorRect.new(); cr_g.set_anchors_preset(Control.PRESET_FULL_RECT); cr_g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_grade_mat = ShaderMaterial.new()
	_grade_mat.shader = ResourceLoader.load("res://shaders/color_grade.gdshader") as Shader
	cr_g.material = _grade_mat
	cl_g.add_child(cr_g); add_child(cl_g)

func cycle_weather() -> String:
	var idx := MODES.find(current_mode)
	var next_m: String = MODES[(idx + 1) % MODES.size()]
	set_weather(next_m)
	return next_m

func set_weather(mode_name: String) -> void:
	current_mode = mode_name
	if _env != null and mode_name != "Night":
		_env.background_mode = Environment.BG_SKY
	match mode_name:
		"Clear":
			_target_wet = 0.0; _target_rain = 0.0
			_apply_lighting(Color("ffeed0"), 1.66, Vector3(-34.0, -44.0, 0.0), Color("d8e6f0"), 0.00056, 0.90, 0.36, 0.80, true)
			apply_color_grade("Daylight")
		"Golden":
			_target_wet = 0.08; _target_rain = 0.0
			_apply_lighting(Color("ffbe6b"), 1.52, Vector3(-13.0, -52.0, 0.0), Color("f2cfa2"), 0.00072, 0.82, 0.48, 0.84, true)
			apply_color_grade("Golden Hour")
		"Drizzle":
			_target_wet = 0.58; _target_rain = 0.36
			_apply_lighting(Color("dce6f0"), 1.05, Vector3(-40.0, -32.0, 0.0), Color("b8c6d4"), 0.0011, 0.72, 0.38, 0.78, false)
			apply_color_grade("Overcast")
		"Heavy Rain":
			_target_wet = 0.92; _target_rain = 0.82
			_apply_lighting(Color("a8bbd0"), 0.78, Vector3(-44.0, -28.0, 0.0), Color("7d92a8"), 0.00175, 0.58, 0.52, 0.74, false)
			apply_color_grade("Rainy")
		"Storm":
			_target_wet = 1.0; _target_rain = 1.0
			_apply_lighting(Color("7b93b0"), 0.55, Vector3(-48.0, -20.0, 0.0), Color("4e627a"), 0.00235, 0.46, 0.68, 0.76, false)
			apply_color_grade("Storm")
		"Night":
			_target_wet = 0.25; _target_rain = 0.0
			_apply_lighting(Color("6c8cff"), 0.32, Vector3(-22.0, 32.0, 0.0), Color("0d162c"), 0.00145, 0.24, 0.78, 0.92, false)
			if _env != null:
				_env.background_mode = Environment.BG_COLOR
				_env.background_color = Color("0c152b")
			apply_color_grade("Night")
	weather_changed.emit(mode_name)

func _apply_lighting(sun_c: Color, sun_e: float, sun_rot: Vector3, fog_c: Color, fog_d: float, amb_e: float, bloom_i: float, exp_v: float, shafts_on: bool) -> void:
	_base_sun_energy = sun_e
	if _sun != null:
		_sun.light_color = sun_c
		_sun.light_energy = sun_e
		_sun.rotation_degrees = sun_rot
	if _env != null:
		_env.fog_light_color = fog_c
		_env.fog_density = fog_d
		_env.ambient_light_energy = amb_e
		_env.glow_intensity = bloom_i
		_env.tonemap_exposure = exp_v
	if _shafts != null:
		_shafts.visible = shafts_on

func apply_color_grade(preset: String) -> void:
	current_grade = preset
	if _grade_mat == null:
		return
	var table := {
		"Daylight":    [1.04, 1.06,  0.02, Color("f6f8ff"), Color("fffbf2"), 0.10, 1.00],
		"Golden Hour": [1.08, 1.12,  0.14, Color("d8c4d8"), Color("ffdfb0"), 0.16, 0.98],
		"Overcast":    [0.98, 0.88, -0.06, Color("dce4f0"), Color("eef2f6"), 0.14, 1.02],
		"Rainy":       [1.06, 0.92, -0.10, Color("c8dcf0"), Color("dceaf8"), 0.22, 1.04],
		"Storm":       [1.14, 0.86, -0.14, Color("a8c0dc"), Color("ccd8ea"), 0.28, 1.08],
		"Night":       [1.12, 1.08, -0.16, Color("9cb0e8"), Color("ffe2aa"), 0.26, 0.94],
		"Cinematic":   [1.12, 1.04,  0.06, Color("bcd4e8"), Color("ffe6c4"), 0.24, 0.98],
	}
	var cfg: Array = table.get(preset, [1.04, 1.06, 0.02, Color("f6f8ff"), Color("fffbf2"), 0.10, 1.00])
	_grade_mat.set_shader_parameter("contrast", float(cfg[0]))
	_grade_mat.set_shader_parameter("saturation", float(cfg[1]))
	_grade_mat.set_shader_parameter("temperature", float(cfg[2]))
	_grade_mat.set_shader_parameter("shadow_tint", cfg[3])
	_grade_mat.set_shader_parameter("highlight_tint", cfg[4])
	_grade_mat.set_shader_parameter("vignette", float(cfg[5]))
	_grade_mat.set_shader_parameter("midtone_gamma", float(cfg[6]))

func set_quality(q: float) -> void:
	_quality_scale = clampf(q, 0.1, 1.0)
	if _grade_mat != null:
		_grade_mat.set_shader_parameter("enabled", 1.0 if q >= 0.25 else 0.0)

func snap_instant() -> void:
	wetness = _target_wet
	rain_intensity = _target_rain
	_sync_params()

func _sync_params() -> void:
	if _road_mat != null:
		_road_mat.set_shader_parameter("wetness", wetness)
		_road_mat.set_shader_parameter("rain_intensity", rain_intensity)
	if _screen_rain_mat != null:
		_screen_rain_mat.set_shader_parameter("rain_amount", rain_intensity * _quality_scale)
	if _rain_particles != null:
		var r_on := rain_intensity > 0.03
		_rain_particles.emitting = r_on
		_rain_particles.visible = r_on
		_rain_particles.amount_ratio = clampf(rain_intensity * _quality_scale, 0.0, 1.0)
	if _splash_particles != null:
		var s_on := rain_intensity > 0.08
		_splash_particles.emitting = s_on
		_splash_particles.visible = s_on
		_splash_particles.amount_ratio = clampf(rain_intensity * _quality_scale, 0.0, 1.0)

func tick(delta: float, player_pos: Vector3) -> void:
	wetness = lerpf(wetness, _target_wet, clampf(delta * 0.65, 0.0, 1.0))
	rain_intensity = lerpf(rain_intensity, _target_rain, clampf(delta * 1.4, 0.0, 1.0))
	_sync_params()

	if _rain_particles != null:
		_rain_particles.global_position = player_pos + Vector3(0.0, 22.0, 0.0)
	if _splash_particles != null:
		_splash_particles.global_position = player_pos + Vector3(0.0, 0.15, 0.0)

	# Distant monsoon lightning flash during Storm!
	if current_mode == "Storm" and _sun != null:
		_lightning_timer -= delta
		if _lightning_timer <= 0.0:
			_flash_energy = 2.6
			_lightning_timer = randf_range(4.5, 9.5)
		if _flash_energy > 0.01:
			_flash_energy = maxf(0.0, _flash_energy - delta * 8.0)
			_sun.light_energy = _base_sun_energy + _flash_energy
		else:
			_sun.light_energy = _base_sun_energy
