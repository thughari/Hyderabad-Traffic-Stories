shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform sampler2D reflection_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec3 deep_color : source_color = vec3(0.05, 0.16, 0.24);
uniform vec3 shallow_color : source_color = vec3(0.11, 0.30, 0.38);
uniform float wave_speed : hint_range(0.01, 0.5) = 0.045;
uniform float wave_strength : hint_range(0.0, 0.08) = 0.024;
uniform float reflection_strength : hint_range(0.0, 1.0) = 0.82;
uniform float roughness_val : hint_range(0.02, 0.5) = 0.07;

void fragment() {
	vec2 uv1 = UV * 6.0 + vec2(TIME * wave_speed, TIME * wave_speed * 0.72);
	vec2 uv2 = UV * 9.5 + vec2(-TIME * wave_speed * 0.65, TIME * wave_speed * 0.88);
	vec3 n1 = texture(normal_tex, uv1).rgb * 2.0 - 1.0;
	vec3 n2 = texture(normal_tex, uv2).rgb * 2.0 - 1.0;
	vec3 n_mix = normalize(mix(n1, n2, 0.5));

	// Fresnel blend between deep lake color and TRUE planar mirror reflection!
	float ndv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fresnel = pow(1.0 - ndv, 3.2) * 0.88 + 0.12;

	vec2 ref_uv = vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y) + n_mix.xy * wave_strength;
	ref_uv = clamp(ref_uv, vec2(0.002), vec2(0.998));
	vec3 refl = texture(reflection_tex, ref_uv).rgb;

	vec3 water_base = mix(deep_color, shallow_color, n_mix.x * 0.5 + 0.5);
	ALBEDO = mix(water_base, refl, clamp(fresnel * reflection_strength, 0.0, 0.92));
	NORMAL_MAP = n_mix * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 0.45;
	ROUGHNESS = roughness_val;
	METALLIC = 0.18;
	SPECULAR = 0.85;
}
