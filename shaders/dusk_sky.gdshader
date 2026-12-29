shader_type sky;
// Realistic Hyderabad dusk sky shader: deep blue-hour zenith -> rose-amber twilight horizon,
// soft setting sun glow, layered drifting evening clouds lit from below, and emerging dusk stars!

uniform vec3 top_color : source_color = vec3(0.06, 0.09, 0.22);
uniform vec3 mid_color : source_color = vec3(0.28, 0.17, 0.34);
uniform vec3 horizon_color : source_color = vec3(0.86, 0.45, 0.31);
uniform vec3 sun_dir = vec3(-0.72, 0.14, -0.68);
uniform vec3 sun_color : source_color = vec3(1.0, 0.78, 0.48);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

// Silky analytical multi-wave cloud fBM (zero grid/cell artifacts on any GPU!)
float wave_clouds(vec2 p, float t) {
	float v = 0.0;
	float a = 0.52;
	mat2 rot = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
	vec2 q = p;
	for (int i = 0; i < 5; i++) {
		float n = sin(q.x + t * 0.15 + cos(q.y * 0.87 - t * 0.09)) * 0.5 + 0.5;
		float m = cos(q.y * 1.13 + sin(q.x * 0.72 + t * 0.11)) * 0.5 + 0.5;
		v += (n * m) * a;
		q = rot * (q * 1.85) + vec2(1.7, -2.3);
		a *= 0.54;
	}
	return v;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float h = clamp(d.y, 0.0, 1.0);
	vec3 col = mix(horizon_color, mid_color, smoothstep(0.0, 0.24, h));
	col = mix(col, top_color, smoothstep(0.18, 0.76, h));

	// Soft setting sun disc & warm twilight Mie glow
	float sdot = max(dot(d, normalize(sun_dir)), 0.0);
	col += sun_color * pow(sdot, 9.0) * 0.42;
	col += sun_color * pow(sdot, 260.0) * 1.15;

	// Silky wispy evening clouds lit warm coral-gold from below
	if (d.y > 0.025) {
		vec2 cuv = d.xz / (d.y + 0.22) * 1.45 + vec2(TIME * 0.012, TIME * 0.004);
		float c = smoothstep(0.28, 0.72, wave_clouds(cuv, TIME));
		float horizon_fade = smoothstep(0.025, 0.16, d.y) * smoothstep(0.96, 0.30, d.y);
		vec3 cloud_col = mix(vec3(0.32, 0.21, 0.36), vec3(1.0, 0.64, 0.42), pow(sdot, 2.0) * 0.75 + 0.20);
		col = mix(col, cloud_col, c * horizon_fade * 0.65);
	}

	// Subtle crisp pinpoint dusk stars high in blue-hour zenith
	if (d.y > 0.36) {
		vec2 sp = d.xz / d.y * 95.0;
		vec2 cell = fract(sp) - 0.5;
		float id = hash(floor(sp));
		float dist = length(cell);
		float star = smoothstep(0.22, 0.02, dist) * step(0.992, id) * smoothstep(0.36, 0.72, d.y);
		col += vec3(0.95, 0.93, 1.0) * star * (0.55 + 0.45 * sin(TIME * 2.1 + id * 40.0));
	}

	// Ground reflection fallback
	if (d.y < 0.0) {
		col = mix(horizon_color * 0.42, vec3(0.11, 0.08, 0.13), clamp(-d.y * 4.0, 0.0, 1.0));
	}
	COLOR = col;
}
