class_name Minimap
extends Control
## Real-time heading-up directional minimap rendering the actual OpenStreetMap Hyderabad road network,
## Charminar, Gulzar Houz Fountain, Mecca Masjid, nearby traffic, pulsing stop target,
## guiding directional arrow & line, and rotating compass North marker!

var road_segments: Array = []
var landmarks: Dictionary = {}
var traffic_positions: Array = []
var player_pos: Vector3 = Vector3.ZERO
var player_yaw: float = PI
var active_stop_pos: Vector3 = Vector3.ZERO
var has_active_stop: bool = false
var stop_label: String = ""
var map_range_m: float = 240.0

func _ready() -> void:
	custom_minimum_size = Vector2(176, 176)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func setup(segs: Array, lm_by_key: Dictionary) -> void:
	road_segments = segs
	landmarks = lm_by_key
	queue_redraw()

func update_state(p_pos: Vector3, p_yaw: float, stop_pos: Vector3, show_stop: bool, s_label: String, traffic_arr: Array) -> void:
	player_pos = p_pos
	player_yaw = p_yaw
	active_stop_pos = stop_pos
	has_active_stop = show_stop
	stop_label = s_label
	traffic_positions = traffic_arr
	queue_redraw()

func _world_to_map(wx: float, wz: float, center: Vector2, rad: float) -> Vector2:
	# Heading-up transform: player forward (+sin(yaw), +cos(yaw)) ALWAYS points STRAIGHT UP on the minimap!
	var dx := wx - player_pos.x
	var dz := wz - player_pos.z
	var fx := sin(player_yaw)
	var fz := cos(player_yaw)
	var rx := -fz # screen right vector
	var rz := fx
	var local_forward := dx * fx + dz * fz
	var local_right := dx * rx + dz * rz
	var scale := rad / map_range_m
	return center + Vector2(local_right * scale, -local_forward * scale)

func _draw() -> void:
	var c := size * 0.5
	var rad := minf(size.x, size.y) * 0.5 - 6.0

	# Crisp morning GPS radar background
	draw_circle(c, rad + 3.0, Color(0.11, 0.16, 0.24, 0.88))
	draw_arc(c, rad + 3.0, 0.0, TAU, 48, Color("ffffff"), 2.8, true)

	# Helper to clip lines roughly within circle radius
	for s in road_segments:
		var pa := _world_to_map(float(s["ax"]), float(s["az"]), c, rad)
		var pb := _world_to_map(float(s["bx"]), float(s["bz"]), c, rad)
		if (pa - c).length() > rad * 1.15 and (pb - c).length() > rad * 1.15:
			continue
		pa = c + (pa - c).limit_length(rad - 2.0)
		pb = c + (pb - c).limit_length(rad - 2.0)
		var hw := str(s.get("hw", ""))
		var w := 2.6 if hw in ["primary", "secondary"] else 1.5
		var col := Color(0.92, 0.80, 0.62, 0.62) if hw in ["primary", "secondary", "tertiary"] else Color(0.75, 0.66, 0.58, 0.36)
		draw_line(pa, pb, col, w, true)

	# Real landmarks!
	if landmarks.has("mecca_masjid"):
		var lm: Dictionary = landmarks["mecca_masjid"]
		var mp := _world_to_map(float(lm["game"]["x"]), float(lm["game"]["z"]), c, rad)
		if (mp - c).length() < rad - 5.0:
			draw_rect(Rect2(mp - Vector2(5, 5), Vector2(10, 10)), Color("cbb398"), true)
	if landmarks.has("gulzar_houz"):
		var lm: Dictionary = landmarks["gulzar_houz"]
		var gp := _world_to_map(float(lm["game"]["x"]), float(lm["game"]["z"]), c, rad)
		if (gp - c).length() < rad - 5.0:
			draw_circle(gp, 4.0, Color("4ad4dc"))
	# Charminar dead at origin (0,0)
	var cp := _world_to_map(0.0, 0.0, c, rad)
	if (cp - c).length() < rad - 4.0:
		draw_circle(cp, 5.5, Color("ffd166"))
		draw_arc(cp, 5.5, 0.0, TAU, 16, Color("241820"), 1.5, true)

	# Live nearby traffic dots
	for v in traffic_positions:
		var vp: Vector3 = v["pos"]
		var tp := _world_to_map(vp.x, vp.z, c, rad)
		if (tp - c).length() < rad - 4.0:
			var col := Color("ff5c52") if str(v["kind"]) == "bus" else Color("ffcb47")
			draw_circle(tp, 2.8 if str(v["kind"]) == "bus" else 2.0, col)

	# Guiding directional route line + pulsing stop marker (clamped to rim if off-radar!)
	if has_active_stop:
		var raw_sp := _world_to_map(active_stop_pos.x, active_stop_pos.z, c, rad)
		var sp := c + (raw_sp - c).limit_length(rad - 8.0)
		var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 180.0)
		draw_line(c, sp, Color(1.0, 0.80, 0.28, 0.65), 2.2, true)
		draw_circle(sp, 5.5 + pulse * 2.5, Color(0.95, 0.35, 0.52, 0.45))
		draw_circle(sp, 4.8, Color("ffcb47"))
		draw_arc(sp, 4.8, 0.0, TAU, 14, Color("241820"), 1.5, true)

		# Small edge bearing arrow showing turn direction toward stop
		var dir := (sp - c).normalized()
		if (sp - c).length() > 18.0:
			var tip := c + dir * 24.0
			var perp := Vector2(-dir.y, dir.x)
			draw_colored_polygon(PackedVector2Array([tip, tip - dir * 8.0 + perp * 4.5, tip - dir * 8.0 - perp * 4.5]), Color("ffcb47"))

	# Rotating compass North 'N' badge on outer rim
	var n_dir := (_world_to_map(player_pos.x, player_pos.z - 100.0, c, rad) - c).normalized()
	var n_pos := c + n_dir * (rad - 8.0)
	draw_circle(n_pos, 8.5, Color("d85a3a"))
	var font := ThemeDB.fallback_font
	draw_string(font, n_pos + Vector2(-4.0, 4.5), "N", HORIZONTAL_ALIGNMENT_CENTER, -1, 11, Color("fff8e8"))

	# Player scooter chevron at center pointing straight UP
	draw_colored_polygon(
		PackedVector2Array([c + Vector2(0, -8), c + Vector2(6, 7), c + Vector2(0, 4), c + Vector2(-6, 7)]),
		Color("3cf0e0")
	)
	draw_polyline(
		PackedVector2Array([c + Vector2(0, -8), c + Vector2(6, 7), c + Vector2(0, 4), c + Vector2(-6, 7), c + Vector2(0, -8)]),
		Color("ffffff"), 1.4, true
	)
