shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform float alpha_cut : hint_range(0.1, 0.9) = 0.42;
uniform vec3 tint : source_color = vec3(1.0, 1.0, 1.0);
uniform float wind_strength : hint_range(0.0, 0.5) = 0.14;
uniform float wind_speed : hint_range(0.2, 4.0) = 1.35;
uniform float roughness_val : hint_range(0.2, 1.0) = 0.82;
uniform bool flip_v = false;

void vertex() {
	vec3 wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h_fac = clamp((VERTEX.y + 0.1) * 0.18, 0.0, 1.0);
	float wave = sin(TIME * wind_speed + wpos.x * 0.35 + wpos.z * 0.27);
	float gust = cos(TIME * wind_speed * 0.62 - wpos.z * 0.41) * 0.45;
	VERTEX.x += (wave + gust) * wind_strength * h_fac;
	VERTEX.z += (wave * 0.55 - gust * 0.4) * wind_strength * h_fac;
}

void fragment() {
	vec2 uv_s = flip_v ? vec2(UV.x, 1.0 - UV.y) : UV;
	vec4 tex = texture(albedo_tex, uv_s);
	if (tex.a < alpha_cut) {
		discard;
	}
	// Subtle organic variation across instances using world position hash
	ALBEDO = tex.rgb * tint;
	ROUGHNESS = roughness_val;
	SPECULAR = 0.18;
	BACKLIGHT = vec3(0.18, 0.26, 0.08) * tex.rgb;
}
