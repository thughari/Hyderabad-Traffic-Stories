shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float enabled : hint_range(0.0, 1.0) = 1.0;
uniform float contrast : hint_range(0.7, 1.4) = 1.04;
uniform float saturation : hint_range(0.5, 1.5) = 1.06;
uniform float temperature : hint_range(-0.3, 0.3) = 0.02;
uniform vec3 shadow_tint : source_color = vec3(0.95, 0.97, 1.04);
uniform vec3 highlight_tint : source_color = vec3(1.04, 1.01, 0.95);
uniform float vignette : hint_range(0.0, 0.5) = 0.14;
uniform float midtone_gamma : hint_range(0.75, 1.3) = 1.0;

void fragment() {
	vec3 col = texture(screen_tex, SCREEN_UV).rgb;
	if (enabled > 0.5) {
		// White balance / color temperature shift
		col.r *= (1.0 + temperature * 0.42);
		col.b *= (1.0 - temperature * 0.42);

		// Shadow / highlight split toning
		float lum = dot(col, vec3(0.299, 0.587, 0.114));
		vec3 tint = mix(shadow_tint, highlight_tint, smoothstep(0.18, 0.82, lum));
		col *= tint;

		// Midtone gamma + contrast around 0.5
		col = pow(max(col, vec3(0.0)), vec3(midtone_gamma));
		col = (col - 0.5) * contrast + 0.5;

		// Saturation
		float l2 = dot(col, vec3(0.299, 0.587, 0.114));
		col = mix(vec3(l2), col, saturation);

		// Soft cinematic edge vignette
		float d = length(SCREEN_UV - vec2(0.5));
		col *= 1.0 - smoothstep(0.46, 0.92, d) * vignette;
		col = clamp(col, vec3(0.0), vec3(1.0));
	}
	COLOR = vec4(col, 1.0);
}
