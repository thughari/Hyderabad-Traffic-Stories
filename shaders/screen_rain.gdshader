shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float rain_amount : hint_range(0.0, 1.0) = 0.0;
uniform float wind_tilt : hint_range(-0.4, 0.4) = 0.14;

float hash(vec2 p) {
	p = fract(p * vec2(234.34, 435.345));
	p += dot(p, p + 34.23);
	return fract(p.x * p.y);
}

void fragment() {
	vec3 col = texture(screen_tex, SCREEN_UV).rgb;
	if (rain_amount > 0.02) {
		// Subtle wind-slanted rain streaks & delicate wet lens droplets (never obscures gameplay!)
		vec2 suv = SCREEN_UV;
		suv.x += suv.y * wind_tilt;
		vec2 gv = vec2(suv.x * 46.0, suv.y * 8.0 + TIME * 4.2);
		vec2 id = floor(gv);
		vec2 f = fract(gv);
		float n = hash(id);
		float streak = smoothstep(0.09, 0.0, abs(f.x - n * 0.7 - 0.15)) * smoothstep(0.0, 0.25, f.y) * smoothstep(1.0, 0.35, f.y);
		float mask = step(1.0 - rain_amount * 0.48, n);
		col += vec3(0.76, 0.84, 0.94) * streak * mask * rain_amount * 0.26;
	}
	COLOR = vec4(col, 1.0);
}
