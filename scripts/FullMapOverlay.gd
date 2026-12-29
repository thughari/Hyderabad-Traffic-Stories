class_name FullMapOverlay
extends Control
## Interactive full-screen map of the ENTIRE real Gachibowli, Hyderabad corridor!
## Click anywhere on the map to drop a waypoint pin -> guides both the circular minimap
## and a translucent 3D waypoint beacon in the live world! Right-click or button clears it.

signal waypoint_picked(world_pos: Vector3, label: String)
signal waypoint_cleared
signal close_requested

var road_segments: Array = []
var landmarks: Dictionary = {}
var traffic_positions: Array = []
var player_pos: Vector3 = Vector3.ZERO
var player_yaw: float = 0.0
var waypoint_pos: Vector3 = Vector3.ZERO
var has_waypoint: bool = false
var waypoint_label: String = ""

var world_half_extent: float = 1600.0
var _hover_geo_lbl: Label
var _map_canvas: Control
var _clear_btn: Button
var _map_rect: Rect2 = Rect2()

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	_sync_to_viewport()
	get_viewport().size_changed.connect(_sync_to_viewport)
	_build_ui()

func _sync_to_viewport() -> void:
	var vp := get_viewport().get_visible_rect().size
	position = Vector2.ZERO
	size = vp
	if _map_canvas != null:
		_map_canvas.position = Vector2(20.0, 74.0)
		_map_canvas.size = Vector2(maxf(100.0, vp.x - 40.0), maxf(100.0, vp.y - 94.0))
		_map_canvas.queue_redraw()

func _build_ui() -> void:
	var header := PanelContainer.new()
	var hs := StyleBoxFlat.new()
	hs.bg_color = Color(0.08, 0.12, 0.18, 0.94)
	hs.border_color = Color("ffbe42")
	hs.set_border_width_all(2)
	hs.set_corner_radius_all(12)
	hs.content_margin_left = 16; hs.content_margin_right = 16
	hs.content_margin_top = 10; hs.content_margin_bottom = 10
	header.add_theme_stylebox_override("panel", hs)
	header.set_anchors_preset(Control.PRESET_TOP_WIDE)
	header.offset_left = 20; header.offset_right = -20
	header.offset_top = 14; header.offset_bottom = 64
	header.z_index = 2

	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 14)
	var title := Label.new()
	title.text = "GACHIBOWLI FULL MAP — Click anywhere to set Waypoint"
	title.add_theme_color_override("font_color", Color("fff4da"))
	hb.add_child(title)

	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(sp)

	_hover_geo_lbl = Label.new()
	_hover_geo_lbl.text = "17.43950°N, 78.36450°E"
	_hover_geo_lbl.add_theme_color_override("font_color", Color("8ce8ff"))
	hb.add_child(_hover_geo_lbl)

	_clear_btn = Button.new()
	_clear_btn.text = "Clear Pin"
	_clear_btn.pressed.connect(func():
		has_waypoint = false
		waypoint_label = ""
		waypoint_cleared.emit()
		_map_canvas.queue_redraw()
	)
	hb.add_child(_clear_btn)

	var close_btn := Button.new()
	close_btn.text = "Close (Tab)"
	close_btn.pressed.connect(func(): close_requested.emit())
	hb.add_child(close_btn)

	header.add_child(hb)
	add_child(header)

	_map_canvas = Control.new()
	_map_canvas.mouse_filter = Control.MOUSE_FILTER_STOP
	_map_canvas.draw.connect(_draw_map)
	_map_canvas.gui_input.connect(_on_canvas_input)
	add_child(_map_canvas)
	_sync_to_viewport()

func setup(segs: Array, lm_by_key: Dictionary) -> void:
	road_segments = segs
	landmarks = lm_by_key
	# Compute exact extent from real loaded roads
	var max_ext := 1550.0
	for s in segs:
		max_ext = maxf(max_ext, maxf(absf(float(s["ax"])), absf(float(s["az"]))))
	world_half_extent = clampf(max_ext + 80.0, 1200.0, 2200.0)
	if _map_canvas != null:
		_map_canvas.queue_redraw()

func update_state(p_pos: Vector3, p_yaw: float, wp_pos: Vector3, show_wp: bool, wp_lbl: String, traffic_arr: Array) -> void:
	player_pos = p_pos
	player_yaw = p_yaw
	waypoint_pos = wp_pos
	has_waypoint = show_wp
	waypoint_label = wp_lbl
	traffic_positions = traffic_arr
	if visible and _map_canvas != null:
		_map_canvas.queue_redraw()

func _compute_map_rect() -> Rect2:
	var sz := _map_canvas.size
	var side := maxf(10.0, minf(sz.x, sz.y) - 16.0)
	return Rect2((sz.x - side) * 0.5, (sz.y - side) * 0.5, side, side)

func _world_to_px(wx: float, wz: float, rect: Rect2) -> Vector2:
	var u := (wx + world_half_extent) / (world_half_extent * 2.0)
	var v := (wz + world_half_extent) / (world_half_extent * 2.0)
	return rect.position + Vector2(u * rect.size.x, v * rect.size.y)

func _px_to_world(px: Vector2, rect: Rect2) -> Vector3:
	var u := clampf((px.x - rect.position.x) / maxf(1.0, rect.size.x), 0.0, 1.0)
	var v := clampf((px.y - rect.position.y) / maxf(1.0, rect.size.y), 0.0, 1.0)
	var wx := -world_half_extent + u * world_half_extent * 2.0
	var wz := -world_half_extent + v * world_half_extent * 2.0
	return Vector3(wx, 0.0, wz)

func _on_canvas_input(event: InputEvent) -> void:
	if not visible:
		return
	var rect := _compute_map_rect()
	if event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		if rect.has_point(mm.position):
			var w := _px_to_world(mm.position, rect)
			var lon := 78.3645 + w.x / 106150.0
			var lat := 17.4395 - w.z / 110680.0
			_hover_geo_lbl.text = "%.5f°N, %.5f°E" % [lat, lon]
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_RIGHT:
			has_waypoint = false
			waypoint_label = ""
			waypoint_cleared.emit()
			_map_canvas.queue_redraw()
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT and rect.has_point(mb.position):
			var w := _px_to_world(mb.position, rect)
			# Snap nicely to named landmark if clicked within ~85m of one!
			var best_lbl := "Custom Pin"
			var best_d := 85.0
			var best_pos := w
			for lk in landmarks.keys():
				var lm: Dictionary = landmarks[lk]
				var gp: Dictionary = lm.get("game", {})
				if gp.is_empty():
					continue
				var lp := Vector3(float(gp.get("x", 0.0)), 0.0, float(gp.get("z", 0.0)))
				var d := Vector2(lp.x - w.x, lp.z - w.z).length()
				if d < best_d:
					best_d = d
					best_pos = lp
					best_lbl = str(lm.get("name", lk))
			has_waypoint = true
			waypoint_pos = best_pos
			waypoint_label = best_lbl
			waypoint_picked.emit(best_pos, best_lbl)
			_map_canvas.queue_redraw()

func _draw_map() -> void:
	var sz := _map_canvas.size
	if sz.x < 64.0 or sz.y < 64.0:
		return
	_map_canvas.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.05, 0.08, 0.13, 0.90))
	var rect := _compute_map_rect()
	_map_rect = rect
	_map_canvas.draw_rect(rect, Color(0.09, 0.13, 0.20, 0.98))
	_map_canvas.draw_rect(rect, Color("ffbe42"), false, 2.5)

	# Draw subtle compass grid lines
	for i in range(1, 4):
		var frac := float(i) / 4.0
		var gx := rect.position.x + rect.size.x * frac
		var gy := rect.position.y + rect.size.y * frac
		_map_canvas.draw_line(Vector2(gx, rect.position.y), Vector2(gx, rect.position.y + rect.size.y), Color(1, 1, 1, 0.06), 1.0)
		_map_canvas.draw_line(Vector2(rect.position.x, gy), Vector2(rect.position.x + rect.size.x, gy), Color(1, 1, 1, 0.06), 1.0)

	# Draw ALL real OSM Gachibowli roads color-coded by class!
	for s in road_segments:
		var hw := str(s.get("hw", ""))
		if hw in ["footway", "path"]:
			continue
		var pa := _world_to_px(float(s["ax"]), float(s["az"]), rect)
		var pb := _world_to_px(float(s["bx"]), float(s["bz"]), rect)
		if not rect.has_point(pa) and not rect.has_point(pb):
			continue
		var col := Color(0.55, 0.62, 0.72, 0.42)
		var w := 1.0
		if hw in ["motorway", "trunk", "motorway_link", "trunk_link"]:
			col = Color("ffcb58"); w = 2.6
		elif hw in ["primary", "primary_link", "secondary", "secondary_link"]:
			col = Color("e2ecf5"); w = 1.9
		elif hw in ["tertiary", "tertiary_link"]:
			col = Color(0.75, 0.84, 0.92, 0.78); w = 1.3
		_map_canvas.draw_line(pa, pb, col, w, true)

	# Draw traffic dots
	for v in traffic_positions:
		var vp: Vector3 = v["pos"]
		var tp := _world_to_px(vp.x, vp.z, rect)
		if rect.has_point(tp):
			_map_canvas.draw_circle(tp, 2.5 if str(v["kind"]) == "bus" else 1.8, Color("ff7866") if str(v["kind"]) == "bus" else Color("ffcb47"))

	# Draw ALL real named landmarks cleanly
	var font := ThemeDB.fallback_font
	for lk in landmarks.keys():
		var lm: Dictionary = landmarks[lk]
		var gp: Dictionary = lm.get("game", {})
		if gp.is_empty():
			continue
		var lp := _world_to_px(float(gp.get("x", 0.0)), float(gp.get("z", 0.0)), rect)
		if not rect.has_point(lp):
			continue
		var lcol := Color("4ec46a") if "park" in lk else (Color("3ba2ff") if "metro" in lk or "dlf" in lk else Color("ffbe42"))
		_map_canvas.draw_circle(lp, 5.2, lcol)
		_map_canvas.draw_arc(lp, 5.2, 0.0, TAU, 14, Color("0b1018"), 1.5, true)
		var nm := str(lm.get("name", lk)).substr(0, 22)
		_map_canvas.draw_string(font, lp + Vector2(8, 4), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("fff6e0"))

	# Draw North indicator top-right inside map
	var n_pos := Vector2(rect.position.x + rect.size.x - 24, rect.position.y + 24)
	_map_canvas.draw_circle(n_pos, 13.0, Color("d85a3a"))
	_map_canvas.draw_string(font, n_pos + Vector2(-5.0, 5.0), "N", HORIZONTAL_ALIGNMENT_CENTER, -1, 13, Color("ffffff"))

	# Draw player -> waypoint route line & pulsing pin marker!
	var pp := _world_to_px(player_pos.x, player_pos.z, rect)
	if has_waypoint:
		var wp := _world_to_px(waypoint_pos.x, waypoint_pos.z, rect)
		_map_canvas.draw_line(pp, wp, Color(1.0, 0.36, 0.56, 0.85), 2.8, true)
		_map_canvas.draw_circle(wp, 9.5, Color(1.0, 0.32, 0.52, 0.36))
		_map_canvas.draw_circle(wp, 6.2, Color("ff4d7d"))
		_map_canvas.draw_arc(wp, 6.2, 0.0, TAU, 16, Color("ffffff"), 2.0, true)
		var d_m := int(round(Vector2(waypoint_pos.x - player_pos.x, waypoint_pos.z - player_pos.z).length()))
		_map_canvas.draw_string(font, wp + Vector2(10, -8), "PIN: %s (%d m)" % [waypoint_label, d_m], HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("ffe3ec"))

	# Draw live player heading arrow
	var dir := Vector2(sin(player_yaw), cos(player_yaw))
	var perp := Vector2(-dir.y, dir.x)
	_map_canvas.draw_colored_polygon(
		PackedVector2Array([pp + dir * 10.0, pp - dir * 7.0 + perp * 6.5, pp - dir * 3.0, pp - dir * 7.0 - perp * 6.5]),
		Color("3cf0e0")
	)
	_map_canvas.draw_polyline(
		PackedVector2Array([pp + dir * 10.0, pp - dir * 7.0 + perp * 6.5, pp - dir * 3.0, pp - dir * 7.0 - perp * 6.5, pp + dir * 10.0]),
		Color("ffffff"), 1.6, true
	)
