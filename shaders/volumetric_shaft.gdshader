shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

uniform vec3 beam_color : source_color = vec3(1.0, 0.90, 0.68);
uniform float intensity : hint_range(0.0, 1.0) = 0.11;
uniform float edge_softness : hint_range(0.5, 4.0) = 2.0;
uniform float vertical_fade : hint_range(0.5, 4.0) = 1.6;
uniform float shimmer_speed : hint_range(0.0, 2.0) = 0.35;

void fragment() {
	float fresnel = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), edge_softness);
	float vfade = pow(clamp(1.0 - UV.y, 0.0, 1.0), vertical_fade) * smoothstep(0.0, 0.16, UV.y);
	float shimmer = 0.86 + 0.14 * sin(TIME * shimmer_speed + UV.x * 12.0 + UV.y * 5.0);
	ALBEDO = beam_color * intensity * fresnel * vfade * shimmer;
	ALPHA = 1.0;
}
