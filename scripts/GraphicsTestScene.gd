extends Node3D
## Dedicated 12-Technique Graphics Validation Scene (`res://scenes/GraphicsTest.tscn`)!
## Showcases ALL 12 techniques side-by-side in Godot 4.8 Forward Mobile:
##  1. PBR Materials   2. Normal Mapping   3. Alpha Mapping   4. Cascaded Shadows
##  5. IBL + Probe     6. HDR Emissives    7. Planar Reflect  8. GPU Particles
##  9. Clearcoat      10. Volumetrics     11. HDR Bloom      12. Radial Motion Blur

var cam: Camera3D
var env_ref: Environment
var planar_refl: PlanarReflector
var vol_shafts: Node3D
var _moving_car: Node3D
var _mb_mat: ShaderMaterial
var _t: float = 0.0

func _load_tex(p: String) -> Texture2D:
	return ResourceLoader.load(p) as Texture2D if ResourceLoader.exists(p) else null

func _ready() -> void:
	# Sky + IBL + HDR Bloom + ACES Tone Mapping
	var we := WorldEnvironment.new()
	env_ref = Environment.new()
	env_ref.background_mode = Environment.BG_SKY
	var sky := Sky.new(); sky.radiance_size = Sky.RADIANCE_SIZE_256
	var sm := ShaderMaterial.new()
	sm.shader = ResourceLoader.load("res://shaders/morning_sky.gdshader") as Shader
	sky.sky_material = sm
	env_ref.sky = sky
	env_ref.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env_ref.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env_ref.glow_enabled = true; env_ref.glow_normalized = true
	env_ref.glow_intensity = 0.48; env_ref.glow_hdr_threshold = 1.1
	env_ref.glow_bloom = 0.14; env_ref.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	env_ref.tonemap_mode = Environment.TONE_MAPPER_ACES; env_ref.tonemap_exposure = 0.84
	we.environment = env_ref; add_child(we)

	# Cascaded Directional Sun Shadow (4 splits!)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color("ffeed0"); sun.light_energy = 1.75
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 60.0
	sun.rotation_degrees = Vector3(-32.0, -38.0, 0.0)
	add_child(sun)

	# Ground wet asphalt road with PBR + Normal Map!
	var road := MeshInstance3D.new()
	var rpm := PlaneMesh.new(); rpm.size = Vector2(40.0, 40.0)
	var rmat := StandardMaterial3D.new()
	rmat.albedo_texture = _load_tex("res://assets/textures/polyhaven/asphalt_02/albedo.png")
	rmat.roughness_texture = _load_tex("res://assets/textures/polyhaven/asphalt_02/roughness.png")
	rmat.normal_texture = _load_tex("res://assets/textures/polyhaven/asphalt_02/normal.png")
	rmat.normal_enabled = true; rmat.normal_scale = 1.1
	rmat.roughness = 0.34 # wet sheen!
	rmat.uv1_scale = Vector3(8.0, 8.0, 1.0)
	road.mesh = rpm; road.material_override = rmat; add_child(road)

	# TRUE SubViewport Planar Reflective Water Pool!
	var water := MeshInstance3D.new()
	var wpm := PlaneMesh.new(); wpm.size = Vector2(12.0, 9.0)
	water.mesh = wpm; water.position = Vector3(-2.8, 0.08, 0.8); add_child(water)
	planar_refl = PlanarReflector.new(); add_child(planar_refl)
	planar_refl.setup(water, 0.08, 512, _load_tex("res://assets/textures/world_v3/deccan_ground_normal.png"))

	# Detailed PBR Brick/Glass Building Backdrop
	var bldg := MeshInstance3D.new()
	var bb := BoxMesh.new(); bb.size = Vector3(8.5, 9.0, 4.5)
	var bmat := StandardMaterial3D.new()
	bmat.albedo_texture = _load_tex("res://assets/textures/gachibowli/campus_iiit_brick/albedo.png")
	bmat.roughness = 0.82
	bldg.mesh = bb; bldg.material_override = bmat; bldg.position = Vector3(0.0, 4.5, -7.2); add_child(bldg)

	# Tinted Alpha-Blended Glass Wall
	var glass := MeshInstance3D.new()
	var gb := BoxMesh.new(); gb.size = Vector3(4.2, 3.6, 0.14)
	var gmat := StandardMaterial3D.new()
	gmat.albedo_color = Color(0.55, 0.82, 0.96, 0.34)
	gmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	gmat.roughness = 0.06; gmat.metallic = 0.25
	glass.mesh = gb; glass.material_override = gmat; glass.position = Vector3(5.2, 1.8, -2.5); add_child(glass)

	# Metallic Chrome & Brushed Gold Spheres + Clearcoat Painted Sphere
	for spec in [
		[Vector3(2.8, 1.0, -0.5), Color("d8dde6"), 0.98, 0.08, false], # Chrome
		[Vector3(4.8, 1.0, 0.2),  Color("d9aa42"), 0.92, 0.24, false], # Brushed Gold
		[Vector3(6.8, 1.0, 0.9),  Color("c82828"), 0.15, 0.32, true],  # Automotive Clearcoat Red!
	]:
		var s := MeshInstance3D.new(); var sm_m := SphereMesh.new(); sm_m.radius = 0.82; sm_m.height = 1.64
		var m := StandardMaterial3D.new(); m.albedo_color = spec[1]; m.metallic = spec[2]; m.roughness = spec[3]
		if spec[4]:
			m.clearcoat_enabled = true; m.clearcoat = 1.0; m.clearcoat_roughness = 0.08
		s.mesh = sm_m; s.material_override = m; s.position = spec[0]; add_child(s)

	# Realistic Branching Tree (Alpha Cutout + Wind Sway!)
	var tree_sc := ResourceLoader.load("res://assets/models/world_v3/tree_gulmohar.glb") as PackedScene
	if tree_sc != null:
		var tr := tree_sc.instantiate() as Node3D; tr.position = Vector3(-7.5, 0.0, -2.8)
		var bark_m := StandardMaterial3D.new(); bark_m.albedo_texture = _load_tex("res://assets/textures/world_v3/bark_albedo.png")
		var leaf_m := ShaderMaterial.new(); leaf_m.shader = ResourceLoader.load("res://shaders/foliage_wind.gdshader") as Shader
		leaf_m.set_shader_parameter("albedo_tex", _load_tex("res://assets/textures/world_v3/gulmohar_bloom_card.png"))
		for c in tr.get_children():
			if c is MeshInstance3D:
				(c as MeshInstance3D).material_override = bark_m if "bark" in str(c.name) else leaf_m
		add_child(tr)

	# HDR Emissive Signal Beacons + Real OmniLight3D!
	for spec_e in [[Vector3(-1.4, 2.8, -4.5), Color("ff2a2a")], [Vector3(0.0, 2.8, -4.5), Color("ffbe1c")], [Vector3(1.4, 2.8, -4.5), Color("16f07a")]]:
		var orb := MeshInstance3D.new(); var om := SphereMesh.new(); om.radius = 0.42; om.height = 0.84
		var em := StandardMaterial3D.new(); em.albedo_color = spec_e[1]; em.emission_enabled = true; em.emission = spec_e[1]; em.emission_energy_multiplier = 4.2
		orb.mesh = om; orb.material_override = em; orb.position = spec_e[0]; add_child(orb)
		var ol := OmniLight3D.new(); ol.light_color = spec_e[1]; ol.light_energy = 1.6; ol.omni_range = 7.5; ol.position = spec_e[0]; add_child(ol)

	# Clearcoat Moving Car (tests motion blur + clearcoat + shadow!)
	var car_sc := ResourceLoader.load("res://assets/models/vehicles/maruti_car.glb") as PackedScene
	if car_sc != null:
		_moving_car = car_sc.instantiate() as Node3D
		_moving_car.position = Vector3(-6.0, 0.05, 5.2)
		_moving_car.rotation_degrees.y = 90.0
		add_child(_moving_car)

	# GPU Particles (Steam / Smoke Plume!)
	var gp := GPUParticles3D.new(); gp.amount = 64; gp.lifetime = 2.4; gp.position = Vector3(-4.8, 0.4, -3.5)
	var pm := ParticleProcessMaterial.new(); pm.direction = Vector3(0.2, 1.0, 0.0); pm.spread = 20.0
	pm.initial_velocity_min = 0.9; pm.initial_velocity_max = 1.8; pm.gravity = Vector3(0, 0.4, 0)
	gp.process_material = pm
	var qm := QuadMesh.new(); qm.size = Vector2(0.85, 0.85)
	var qmat := StandardMaterial3D.new(); qmat.albedo_color = Color(0.95, 0.95, 0.98, 0.35); qmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; qmat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; qmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	qm.material = qmat; gp.draw_pass_1 = qm; add_child(gp)

	# Volumetric Light Shafts
	vol_shafts = Node3D.new(); add_child(vol_shafts)
	var vs_m := ShaderMaterial.new(); vs_m.shader = ResourceLoader.load("res://shaders/volumetric_shaft.gdshader") as Shader
	vs_m.set_shader_parameter("intensity", 0.16)
	var vc := CylinderMesh.new(); vc.top_radius = 1.2; vc.bottom_radius = 4.2; vc.height = 18.0
	var vmi := MeshInstance3D.new(); vmi.mesh = vc; vmi.material_override = vs_m
	vmi.position = Vector3(-4.0, 7.2, -2.5); vmi.rotation_degrees = Vector3(22, -28, 18); vol_shafts.add_child(vmi)

	# IBL ReflectionProbe
	var pr := ReflectionProbe.new(); pr.size = Vector3(32, 18, 32); pr.position = Vector3(0, 4, 0); pr.update_mode = ReflectionProbe.UPDATE_ONCE; add_child(pr)

	# Camera + Subtle Motion Blur Post Layer
	cam = Camera3D.new(); cam.fov = 52.0; cam.position = Vector3(1.5, 4.4, 12.6); add_child(cam)
	cam.look_at(Vector3(0.2, 1.9, -1.5), Vector3.UP)
	var cl := CanvasLayer.new(); var cr := ColorRect.new(); cr.set_anchors_preset(Control.PRESET_FULL_RECT); cr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mb_mat = ShaderMaterial.new(); _mb_mat.shader = ResourceLoader.load("res://shaders/motion_blur.gdshader") as Shader
	_mb_mat.set_shader_parameter("blur_strength", 0.004)
	cr.material = _mb_mat; cl.add_child(cr); add_child(cl)

func _process(delta: float) -> void:
	_t += delta
	if _moving_car != null:
		_moving_car.position.x = sin(_t * 0.9) * 5.8
	if planar_refl != null:
		planar_refl.sync_camera(cam)
