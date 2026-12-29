shader_type sky;
// Crisp 8:30 AM Hyderabad Morning Sky Shader:
// Deep cerulean zenith -> sunlit pale-blue & warm ivory horizon haze,
// realistic analytical billowing white morning clouds (zero grid artifacts!), warm golden sun disc.

uniform vec3 top_color : source_color = vec3(0.18, 0.44, 0.78);
uniform vec3 mid_color : source_color = vec3(0.46, 0.69, 0.90);
uniform vec3 horizon_color : source_color = vec3(0.88, 0.91, 0.92);
uniform vec3 warm_haze : source_color = vec3(0.98, 0.90, 0.76);
uniform vec3 sun_dir = vec3(-0.62, 0.52, -0.58);
uniform vec3 sun_color : source_color = vec3(1.0, 0.95, 0.84);

float wave_clouds(vec2 p, float t) {
	float v = 0.0;
	float a = 0.52;
	mat2 rot = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
	vec2 q = p;
	for (int i = 0; i < 5; i++) {
		float n = sin(q.x + t * 0.14 + cos(q.y * 0.85 - t * 0.08)) * 0.5 + 0.5;
		float m = cos(q.y * 1.12 + sin(q.x * 0.74 + t * 0.10)) * 0.5 + 0.5;
		v += (n * m) * a;
		q = rot * (q * 1.88) + vec2(1.4, -2.1);
		a *= 0.53;
	}
	return v;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float h = clamp(d.y, 0.0, 1.0);
	float sdot = max(dot(d, normalize(sun_dir)), 0.0);

	vec3 hor = mix(horizon_color, warm_haze, pow(sdot, 1.8) * 0.58);
	vec3 col = mix(hor, mid_color, smoothstep(0.0, 0.28, h));
	col = mix(col, top_color, smoothstep(0.22, 0.82, h));

	// Bright warm morning sun disc + atmospheric Mie scatter
	col += sun_color * pow(sdot, 14.0) * 0.22;
	col += sun_color * pow(sdot, 420.0) * 2.1;

	// Soft drifting bright white cumulus clouds with cool sky-blue shadows
	if (d.y > 0.03) {
		vec2 cuv = d.xz / (d.y + 0.26) * 1.35 + vec2(TIME * 0.008, TIME * 0.003);
		float c = smoothstep(0.30, 0.70, wave_clouds(cuv, TIME));
		float fade = smoothstep(0.03, 0.17, d.y) * smoothstep(0.96, 0.26, d.y);
		vec3 shadow_c = vec3(0.70, 0.78, 0.88);
		vec3 lit_c = mix(vec3(0.97, 0.97, 0.98), vec3(1.0, 0.96, 0.88), pow(sdot, 2.0) * 0.5);
		vec3 cloud_col = mix(shadow_c, lit_c, 0.48 + 0.52 * pow(sdot, 1.5));
		col = mix(col, cloud_col, c * fade * 0.62);
	}

	if (d.y < 0.0) {
		col = mix(horizon_color * 0.76, vec3(0.50, 0.48, 0.44), clamp(-d.y * 4.0, 0.0, 1.0));
	}
	COLOR = col;
}
