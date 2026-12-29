shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float blur_strength : hint_range(0.0, 0.04) = 0.0;
uniform vec2 center_uv = vec2(0.5, 0.48);

void fragment() {
	if (blur_strength < 0.0005) {
		COLOR = texture(screen_tex, SCREEN_UV);
	} else {
		vec2 dir = SCREEN_UV - center_uv;
		// Keep center focal area crisp; gentle radial speed blur along edges only!
		float edge = smoothstep(0.18, 0.72, length(dir));
		vec2 step_uv = dir * blur_strength * edge;
		vec3 acc = texture(screen_tex, SCREEN_UV).rgb * 0.28;
		acc += texture(screen_tex, SCREEN_UV - step_uv * 0.45).rgb * 0.22;
		acc += texture(screen_tex, SCREEN_UV - step_uv * 0.90).rgb * 0.16;
		acc += texture(screen_tex, SCREEN_UV + step_uv * 0.45).rgb * 0.20;
		acc += texture(screen_tex, SCREEN_UV + step_uv * 0.90).rgb * 0.14;
		COLOR = vec4(acc, 1.0);
	}
}
