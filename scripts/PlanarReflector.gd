class_name PlanarReflector
extends Node3D
## TRUE real-time planar reflection system using a mirrored SubViewport + Camera3D!
## Mirrors the active camera across the horizontal water plane (y = plane_y) so nearby trees,
## buildings, vehicles & sky genuinely reflect on water surfaces (scalable resolution!).

var water_mesh: MeshInstance3D
var viewport: SubViewport
var refl_cam: Camera3D
var _plane_y: float = 0.10
var _mat: ShaderMaterial
var _enabled: bool = true

func setup(mesh_node: MeshInstance3D, plane_y: float, res_px: int = 384, normal_tex: Texture2D = null) -> void:
	water_mesh = mesh_node
	_plane_y = plane_y

	viewport = SubViewport.new()
	viewport.size = Vector2i(res_px, res_px)
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.transparent_bg = false
	viewport.msaa_3d = Viewport.MSAA_DISABLED
	add_child(viewport)
	# Share main scene's World3D so the mirrored camera reflects ALL real geometry & sky!
	var main_vp := get_viewport()
	if main_vp != null:
		viewport.world_3d = main_vp.world_3d

	refl_cam = Camera3D.new()
	refl_cam.fov = 56.0
	refl_cam.far = 1400.0
	refl_cam.cull_mask = ~(1 << 19) # Exclude the water layer itself to prevent feedback!
	viewport.add_child(refl_cam)

	water_mesh.layers = 1 << 19
	_mat = ShaderMaterial.new()
	_mat.shader = ResourceLoader.load("res://shaders/planar_water.gdshader") as Shader
	_mat.set_shader_parameter("reflection_tex", viewport.get_texture())
	if normal_tex != null:
		_mat.set_shader_parameter("normal_tex", normal_tex)
	water_mesh.material_override = _mat

func set_quality(res_px: int, enabled: bool) -> void:
	_enabled = enabled
	if viewport != null:
		viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS if enabled else SubViewport.UPDATE_DISABLED
		if res_px > 0 and viewport.size.x != res_px:
			viewport.size = Vector2i(res_px, res_px)
	if _mat != null:
		_mat.set_shader_parameter("reflection_strength", 0.82 if enabled else 0.0)

func sync_camera(src_cam: Camera3D) -> void:
	if not _enabled or src_cam == null or refl_cam == null or water_mesh == null:
		return
	var dist := src_cam.global_position.distance_to(water_mesh.global_position)
	if dist > 165.0:
		viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	refl_cam.fov = src_cam.fov
	refl_cam.far = minf(src_cam.far, 720.0)
	var src_t := src_cam.global_transform
	var pos := src_t.origin
	# Mirror position vertically across y = _plane_y
	var m_pos := Vector3(pos.x, 2.0 * _plane_y - pos.y, pos.z)
	# Mirror forward & up vectors across horizontal plane
	var fwd := -src_t.basis.z
	var m_fwd := Vector3(fwd.x, -fwd.y, fwd.z).normalized()
	var target := m_pos + m_fwd * 50.0
	refl_cam.global_position = m_pos
	if absf(m_fwd.dot(Vector3.UP)) < 0.99:
		refl_cam.look_at(target, Vector3.UP)
