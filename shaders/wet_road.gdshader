shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roughness_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 base_tint : source_color = vec3(0.66, 0.68, 0.72);
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
uniform float rain_intensity : hint_range(0.0, 1.0) = 0.0;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

void fragment() {
	vec3 wpos = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 alb = texture(albedo_tex, UV).rgb * base_tint;
	float base_r = texture(roughness_tex, UV).r;

	// World-space puddle mask + subtle animated raindrop concentric ripples!
	float p_noise = sin(wpos.x * 0.09) * cos(wpos.z * 0.08) + sin((wpos.x + wpos.z) * 0.05) * 0.6;
	float puddle = smoothstep(0.18, 0.78, p_noise) * wetness;

	// Wet asphalt physically darkens (light scatters deeper into thin water film!) & turns glossy!
	alb *= mix(1.0, 0.34, wetness * 0.85 + puddle * 0.15);

	float rough = mix(max(0.58, base_r * 0.92), 0.20, clamp(wetness * 0.65 + puddle * 0.45, 0.0, 0.92));

	// Animated raindrop ripple specular shimmer in puddles during active rain!
	if (rain_intensity > 0.05 && puddle > 0.08) {
		vec2 cell = floor(wpos.xz * 1.15);
		vec2 local = fract(wpos.xz * 1.15) - 0.5;
		float h = hash21(cell);
		float phase = fract(TIME * 1.45 + h * 7.0);
		float ring = abs(length(local) - phase * 0.48);
		float ripple = smoothstep(0.055, 0.0, ring) * (1.0 - phase) * rain_intensity * puddle;
		alb += vec3(0.18, 0.22, 0.28) * ripple;
		rough = max(0.08, rough - ripple * 0.22);
	}

	ALBEDO = alb;
	ROUGHNESS = rough;
	SPECULAR = mix(0.45, 0.78, wetness);
	METALLIC = puddle * 0.16;
}
