class_name GraphicsParticles
extends Node3D
## Context-aware GPU particle systems (`GPUParticles3D`) for Gachibowli:
##  1) Golden morning pollen / atmospheric dust motes drifting across sunlight
##  2) Falling tropical leaves drifting lazily from trees
##  3) Rising chai steam from the scooter's brass kettle (`ChaiKettleBody`)
##  4) Speed-reactive exhaust / road dust plume behind the rear tire!

var _pollen: GPUParticles3D
var _leaves: GPUParticles3D
var _steam: GPUParticles3D
var _dust: GPUParticles3D
var _quality: float = 1.0

func _soft_dot_mat(col: Color, unshaded: bool = true) -> StandardMaterial3D:
	var img := Image.create(32, 32, false, Image.FORMAT_RGBA8)
	for y in range(32):
		for x in range(32):
			var d := Vector2(x - 15.5, y - 15.5).length() / 15.5
			var a := clampf(1.0 - d * d, 0.0, 1.0)
			img.set_pixel(x, y, Color(col.r, col.g, col.b, col.a * a))
	var tex := ImageTexture.create_from_image(img)
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if unshaded else BaseMaterial3D.SHADING_MODE_PER_PIXEL
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	return m

func _build_quad_mesh(sz: float, mat: Material) -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2(sz, sz)
	q.material = mat
	return q

func setup(scooter: Node3D) -> void:
	# 1. Floating morning pollen / sunlit dust motes
	_pollen = GPUParticles3D.new()
	_pollen.amount = 140
	_pollen.lifetime = 6.5
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(28.0, 9.0, 28.0)
	pm.direction = Vector3(1.0, 0.15, 0.4)
	pm.spread = 38.0
	pm.initial_velocity_min = 0.35
	pm.initial_velocity_max = 1.1
	pm.gravity = Vector3(0.0, -0.05, 0.0)
	pm.scale_min = 0.55; pm.scale_max = 1.35
	_pollen.process_material = pm
	_pollen.draw_pass_1 = _build_quad_mesh(0.11, _soft_dot_mat(Color(1.0, 0.94, 0.72, 0.55)))
	add_child(_pollen)

	# 2. Falling leaves drifting gently under trees
	_leaves = GPUParticles3D.new()
	_leaves.amount = 42
	_leaves.lifetime = 7.0
	var lm := ParticleProcessMaterial.new()
	lm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	lm.emission_box_extents = Vector3(32.0, 2.0, 32.0)
	lm.direction = Vector3(0.8, -0.2, 0.5)
	lm.spread = 45.0
	lm.initial_velocity_min = 0.6
	lm.initial_velocity_max = 1.8
	lm.gravity = Vector3(0.0, -0.75, 0.0)
	lm.angular_velocity_min = -45.0; lm.angular_velocity_max = 45.0
	lm.scale_min = 0.8; pm.scale_max = 1.3
	_leaves.process_material = lm
	_leaves.draw_pass_1 = _build_quad_mesh(0.24, _soft_dot_mat(Color(0.36, 0.54, 0.20, 0.92), false))
	add_child(_leaves)

	# 3. Chai kettle rising steam (attached to scooter!)
	if scooter != null:
		_steam = GPUParticles3D.new()
		_steam.amount = 22
		_steam.lifetime = 1.6
		_steam.position = Vector3(0.0, 1.08, -0.58)
		var sm := ParticleProcessMaterial.new()
		sm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		sm.emission_sphere_radius = 0.12
		sm.direction = Vector3(0.0, 1.0, -0.2)
		sm.spread = 22.0
		sm.initial_velocity_min = 0.45
		sm.initial_velocity_max = 0.95
		sm.gravity = Vector3(0.0, 0.35, 0.0)
		sm.scale_min = 0.6; sm.scale_max = 1.9
		_steam.process_material = sm
		_steam.draw_pass_1 = _build_quad_mesh(0.18, _soft_dot_mat(Color(1.0, 0.98, 0.94, 0.20)))
		scooter.add_child(_steam)

		# 4. Rear tire road dust / exhaust plume (scaled live by scooter speed!)
		_dust = GPUParticles3D.new()
		_dust.amount = 48
		_dust.lifetime = 0.95
		_dust.position = Vector3(0.0, 0.18, -0.88)
		var dm := ParticleProcessMaterial.new()
		dm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		dm.emission_sphere_radius = 0.18
		dm.direction = Vector3(0.0, 0.28, -1.0)
		dm.spread = 28.0
		dm.initial_velocity_min = 0.8
		dm.initial_velocity_max = 2.6
		dm.gravity = Vector3(0.0, 0.25, 0.0)
		dm.scale_min = 0.7; dm.scale_max = 2.1
		_dust.process_material = dm
		_dust.draw_pass_1 = _build_quad_mesh(0.36, _soft_dot_mat(Color(0.76, 0.66, 0.54, 0.36)))
		_dust.amount_ratio = 0.0
		scooter.add_child(_dust)

func set_quality(q: float) -> void:
	_quality = clampf(q, 0.0, 1.0)
	if _pollen != null: _pollen.amount_ratio = _quality; _pollen.emitting = _quality > 0.05
	if _leaves != null: _leaves.amount_ratio = _quality; _leaves.emitting = _quality > 0.05
	if _steam != null: _steam.amount_ratio = maxf(0.25, _quality); _steam.emitting = _quality > 0.05

func follow_player(pos: Vector3, speed: float) -> void:
	if _pollen != null:
		_pollen.global_position = pos + Vector3(0.0, 4.5, 0.0)
	if _leaves != null:
		_leaves.global_position = pos + Vector3(0.0, 10.5, 0.0)
	if _dust != null:
		var spd_fac := clampf((absf(speed) - 2.5) / 14.0, 0.0, 1.0)
		_dust.amount_ratio = spd_fac * _quality
