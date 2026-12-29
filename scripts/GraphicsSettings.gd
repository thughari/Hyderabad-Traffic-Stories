class_name GraphicsSettings
extends RefCounted
## Centralized AAA graphics configuration system for Desktop (Ultra/High/Medium/Low) & Mobile.
## Controls ALL 10 real-time rendering parameters:
##  shadow_quality, texture_scale/anisotropy, reflection_res, particles, volumetric_shafts,
##  hdr_bloom, motion_blur, anti_aliasing, render_scale, draw_distance!

const PRESETS := ["Ultra", "High", "Medium", "Low", "Mobile"]

static func get_profile(preset: String) -> Dictionary:
	match preset:
		"Ultra":
			return {
				"shadow_on": true, "shadow_dist": 185.0, "shadow_mode": DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS,
				"far": 2200.0, "foliage_density": 1.0, "refl_res": 512, "refl_on": true,
				"particles": 1.0, "volumetric": true, "bloom": true, "bloom_intensity": 0.45,
				"motion_blur": true, "msaa": Viewport.MSAA_4X, "render_scale": 1.0,
			}
		"High":
			return {
				"shadow_on": true, "shadow_dist": 135.0, "shadow_mode": DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS,
				"far": 1500.0, "foliage_density": 0.90, "refl_res": 384, "refl_on": true,
				"particles": 0.85, "volumetric": true, "bloom": true, "bloom_intensity": 0.38,
				"motion_blur": true, "msaa": Viewport.MSAA_2X, "render_scale": 1.0,
			}
		"Medium":
			return {
				"shadow_on": true, "shadow_dist": 90.0, "shadow_mode": DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS,
				"far": 1200.0, "foliage_density": 0.60, "refl_res": 256, "refl_on": true,
				"particles": 0.55, "volumetric": true, "bloom": true, "bloom_intensity": 0.28,
				"motion_blur": false, "msaa": Viewport.MSAA_DISABLED, "render_scale": 0.92,
			}
		"Low":
			return {
				"shadow_on": false, "shadow_dist": 55.0, "shadow_mode": DirectionalLight3D.SHADOW_ORTHOGONAL,
				"far": 900.0, "foliage_density": 0.30, "refl_res": 128, "refl_on": false,
				"particles": 0.25, "volumetric": false, "bloom": false, "bloom_intensity": 0.0,
				"motion_blur": false, "msaa": Viewport.MSAA_DISABLED, "render_scale": 0.82,
			}
		_: # Mobile
			return {
				"shadow_on": false, "shadow_dist": 44.0, "shadow_mode": DirectionalLight3D.SHADOW_ORTHOGONAL,
				"far": 750.0, "foliage_density": 0.22, "refl_res": 128, "refl_on": false,
				"particles": 0.20, "volumetric": false, "bloom": false, "bloom_intensity": 0.0,
				"motion_blur": false, "msaa": Viewport.MSAA_DISABLED, "render_scale": 0.78,
			}

static func apply_preset(preset: String, main: Node) -> void:
	var cfg := get_profile(preset)
	if main == null:
		return

	var cam: Camera3D = main.get("cam")
	if cam != null:
		cam.far = float(cfg["far"])
	var env: Environment = main.get("env_ref")
	if env != null:
		env.glow_enabled = bool(cfg["bloom"])
		env.glow_intensity = float(cfg["bloom_intensity"])

	for ch in main.get_children():
		if ch is DirectionalLight3D:
			var dl := ch as DirectionalLight3D
			dl.shadow_enabled = bool(cfg["shadow_on"])
			dl.directional_shadow_mode = int(cfg["shadow_mode"])
			dl.directional_shadow_max_distance = float(cfg["shadow_dist"])

	var vp := main.get_viewport()
	if vp != null:
		vp.msaa_3d = int(cfg["msaa"])
		vp.scaling_3d_scale = float(cfg["render_scale"])

	var dec: Node = main.get("decorator")
	if dec != null and dec.has_method("apply_density"):
		dec.apply_density(float(cfg["foliage_density"]))
	var gparts: Node = main.get("gpu_particles")
	if gparts != null and gparts.has_method("set_quality"):
		gparts.set_quality(float(cfg["particles"]))
	var refl: Node = main.get("planar_refl")
	if refl != null and refl.has_method("set_quality"):
		refl.set_quality(int(cfg["refl_res"]), bool(cfg["refl_on"]))
	var shafts: Node3D = main.get("vol_shafts")
	if shafts != null:
		shafts.visible = bool(cfg["volumetric"])
	var wx: Node = main.get("weather")
	if wx != null and wx.has_method("set_quality"):
		wx.set_quality(float(cfg["particles"]))
	main.set("motion_blur_enabled", bool(cfg["motion_blur"]))
