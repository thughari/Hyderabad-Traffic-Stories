class_name HUD
extends CanvasLayer
## Cross-platform desktop + mobile HUD built programmatically for Hyderabad Rush Hour: Chai Run.
## Includes Title Screen, Pause, End Summary, Route Badge, Timer, Stops 0/3, Calm Points,
## Chai Warmth %, WGS84 GPS readout, Spoken Voice Subtitle chip, Bump Choices, and Touch Controls.

signal start_pressed
signal resume_pressed
signal restart_pressed
signal camera_toggle_pressed
signal camera_zoom_delta(factor: float)
signal camera_center_pressed
signal graphics_preset_changed(preset: String)
signal weather_cycle_pressed
signal color_grade_changed(preset: String)
signal mute_toggle_pressed
signal map_toggle_pressed
signal waypoint_selected(pos: Vector3, label: String)
signal waypoint_cleared
signal choice_selected(choice: String)
signal touch_input(throttle: float, steer: float)
signal touch_honk

var _title_panel: PanelContainer
var _hud_bar: HBoxContainer
var _pause_panel: PanelContainer
var _end_panel: PanelContainer
var _bump_panel: PanelContainer
var _subtitle_panel: PanelContainer
var _subtitle_lbl: Label
var _touch_bar: HBoxContainer
var _minimap: Minimap
var _minimap_wrap: Control
var _minimap_lbl: Label
var _full_map: FullMapOverlay
var _speed_lbl: Label
var _heading_lbl: Label
var _cam_bar: PanelContainer
var _wx_btn: Button

var _route_lbl: Label
var _timer_lbl: Label
var _stops_lbl: Label
var _calm_lbl: Label
var _chai_lbl: Label
var _geo_lbl: Label
var _bump_title: Label
var _end_title: Label
var _end_summary: Label
var _sub_timer: float = 0.0

var _touch_l := false
var _touch_r := false
var _touch_g := false
var _touch_b := false

func _ready() -> void:
	layer = 10
	_build_ui()
	VoiceManager.subtitle_shown.connect(_on_subtitle)

func _make_box_style(bg: Color, border: Color, radius: int = 12) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(2)
	s.set_corner_radius_all(radius)
	s.content_margin_left = 14
	s.content_margin_right = 14
	s.content_margin_top = 10
	s.content_margin_bottom = 10
	return s

func _build_ui() -> void:
	var cream := Color("fbf0da")
	var ink := Color("241820")
	var marigold := Color("ffbe42")
	var dusk := Color(0.12, 0.09, 0.19, 0.9)

	# --- Top HUD Bar ---
	_hud_bar = HBoxContainer.new()
	_hud_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_hud_bar.offset_left = 12
	_hud_bar.offset_right = -12
	_hud_bar.offset_top = 10
	_hud_bar.add_theme_constant_override("separation", 10)
	add_child(_hud_bar)

	var route_p := PanelContainer.new()
	route_p.add_theme_stylebox_override("panel", _make_box_style(dusk, marigold, 12))
	_route_lbl = Label.new()
	_route_lbl.text = "Gachibowli · Click Minimap or Tab to mark a point"
	_route_lbl.add_theme_color_override("font_color", Color("fff6e0"))
	route_p.add_child(_route_lbl)
	_hud_bar.add_child(route_p)

	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_bar.add_child(spacer)

	var stats_p := PanelContainer.new()
	stats_p.add_theme_stylebox_override("panel", _make_box_style(dusk, Color("ffbe42"), 12))
	var sh := HBoxContainer.new()
	sh.add_theme_constant_override("separation", 14)
	_speed_lbl = Label.new(); _speed_lbl.text = "0 km/h"; _speed_lbl.add_theme_color_override("font_color", Color("fff6e0"))
	_heading_lbl = Label.new(); _heading_lbl.text = "N"; _heading_lbl.add_theme_color_override("font_color", Color("5eead4"))
	_timer_lbl = Label.new(); _timer_lbl.text = "OPEN"; _timer_lbl.add_theme_color_override("font_color", Color("fbbf24"))
	_stops_lbl = Label.new(); _stops_lbl.visible = false
	_calm_lbl = Label.new(); _calm_lbl.visible = false
	_chai_lbl = Label.new(); _chai_lbl.visible = false
	for l in [_timer_lbl, _speed_lbl, _heading_lbl]:
		sh.add_child(l)
	stats_p.add_child(sh)
	_hud_bar.add_child(stats_p)

	for spec in [["Golden (F)", "wx"], ["Map (Tab)", "map"], ["Cam (C)", "cam"], ["Audio (M)", "mute"], ["Pause (P)", "pause"]]:
		var btn := Button.new()
		btn.text = spec[0]
		if spec[1] == "wx": _wx_btn = btn
		btn.pressed.connect(func():
			if spec[1] == "wx": weather_cycle_pressed.emit()
			elif spec[1] == "map": map_toggle_pressed.emit()
			elif spec[1] == "cam": camera_toggle_pressed.emit()
			elif spec[1] == "mute": mute_toggle_pressed.emit()
			else: resume_pressed.emit()
		)
		_hud_bar.add_child(btn)

	# --- Live Spoken Subtitle Chip ---
	_subtitle_panel = PanelContainer.new()
	_subtitle_panel.add_theme_stylebox_override("panel", _make_box_style(dusk, marigold, 99))
	_subtitle_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_subtitle_panel.offset_top = 74
	_subtitle_panel.offset_left = -260
	_subtitle_panel.offset_right = 260
	_subtitle_panel.visible = false
	_subtitle_lbl = Label.new()
	_subtitle_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_subtitle_lbl.add_theme_color_override("font_color", Color("fff6e0"))
	_subtitle_panel.add_child(_subtitle_lbl)
	add_child(_subtitle_panel)

	# --- Live Heading-Up Directional Minimap (Bottom-Right) ---
	_minimap_wrap = Control.new()
	_minimap_wrap.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_minimap_wrap.offset_right = -16
	_minimap_wrap.offset_bottom = -38
	_minimap_wrap.offset_left = -202
	_minimap_wrap.offset_top = -246
	_minimap_wrap.mouse_filter = Control.MOUSE_FILTER_PASS
	_minimap_wrap.visible = false
	_minimap = Minimap.new()
	_minimap.position = Vector2(5, 0)
	_minimap.size = Vector2(176, 176)
	_minimap.minimap_clicked.connect(func(): map_toggle_pressed.emit())
	_minimap_wrap.add_child(_minimap)
	var mp_pill := PanelContainer.new()
	mp_pill.add_theme_stylebox_override("panel", _make_box_style(dusk, marigold, 99))
	mp_pill.position = Vector2(0, 178)
	mp_pill.custom_minimum_size = Vector2(186, 28)
	mp_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_minimap_lbl = Label.new()
	_minimap_lbl.text = "Click Map · Free Explore"
	_minimap_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_minimap_lbl.add_theme_color_override("font_color", Color("fff3d4"))
	_minimap_lbl.add_theme_font_size_override("font_size", 11)
	mp_pill.add_child(_minimap_lbl)
	_minimap_wrap.add_child(mp_pill)
	add_child(_minimap_wrap)

	# --- Free Aerial Camera Controls Bar (visible only while Cam (C) is active) ---
	_cam_bar = PanelContainer.new()
	_cam_bar.add_theme_stylebox_override("panel", _make_box_style(dusk, marigold, 99))
	_cam_bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_cam_bar.offset_bottom = -52
	_cam_bar.offset_top = -100
	_cam_bar.offset_left = -380
	_cam_bar.offset_right = 380
	_cam_bar.visible = false
	var ch := HBoxContainer.new()
	ch.alignment = BoxContainer.ALIGNMENT_CENTER
	ch.add_theme_constant_override("separation", 8)
	var cam_hint := Label.new()
	cam_hint.text = "Free Cam · Click: Focus · Drag: Pan · R-Drag/Q·E: Orbit · Scroll: Zoom · WASD"
	cam_hint.add_theme_color_override("font_color", Color("fff6e0"))
	cam_hint.add_theme_font_size_override("font_size", 12)
	ch.add_child(cam_hint)
	for spec in [["−", "zout"], ["+", "zin"], ["Center", "center"], ["Back (C)", "exit"]]:
		var cb := Button.new()
		cb.text = spec[0]
		cb.custom_minimum_size = Vector2(36 if spec[0].length() == 1 else 66, 28)
		var ck: String = spec[1]
		cb.pressed.connect(func():
			if ck == "zout": camera_zoom_delta.emit(1.28)
			elif ck == "zin": camera_zoom_delta.emit(0.78)
			elif ck == "center": camera_center_pressed.emit()
			else: camera_toggle_pressed.emit()
		)
		ch.add_child(cb)
	_cam_bar.add_child(ch)
	add_child(_cam_bar)

	# --- Full-Screen Interactive Click-to-Mark Map Overlay ---
	_full_map = FullMapOverlay.new()
	_full_map.waypoint_picked.connect(func(pos, lbl): waypoint_selected.emit(pos, lbl))
	_full_map.waypoint_cleared.connect(func(): waypoint_cleared.emit())
	_full_map.close_requested.connect(func(): map_toggle_pressed.emit())
	add_child(_full_map)

	# --- Live WGS84 Coordinate Readout ---
	_geo_lbl = Label.new()
	_geo_lbl.text = "17.43950°N, 78.36450°E"
	_geo_lbl.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_geo_lbl.offset_top = -30
	_geo_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_geo_lbl.add_theme_color_override("font_color", Color("ffdf9a"))
	add_child(_geo_lbl)

	# --- Minor-Bump Choice Dialog ---
	_bump_panel = PanelContainer.new()
	_bump_panel.add_theme_stylebox_override("panel", _make_box_style(cream, ink, 16))
	_bump_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_bump_panel.offset_bottom = -44
	_bump_panel.offset_top = -170
	_bump_panel.offset_left = -290
	_bump_panel.offset_right = 290
	_bump_panel.visible = false
	var bv := VBoxContainer.new()
	bv.add_theme_constant_override("separation", 8)
	_bump_title = Label.new()
	_bump_title.text = "“Bhai, indicator?”"
	_bump_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_bump_title.add_theme_color_override("font_color", ink)
	bv.add_child(_bump_title)
	var bh := HBoxContainer.new()
	bh.alignment = BoxContainer.ALIGNMENT_CENTER
	bh.add_theme_constant_override("separation", 10)
	for c in [["1 · Offer Chai (+50 Calm, −8s)", "chai", Color("ffcb54")], ["2 · Apologize (+25 Calm, −4s)", "apologize", Color("9fe3dc")], ["3 · Wait It Out (+10 Calm, −9s)", "wait", Color("e4c7f2")]]:
		var cb := Button.new()
		cb.text = c[0]
		cb.add_theme_color_override("font_color", ink)
		cb.add_theme_color_override("font_hover_color", ink)
		cb.add_theme_color_override("font_focus_color", ink)
		cb.add_theme_stylebox_override("normal", _make_box_style(c[2], ink, 10))
		cb.add_theme_stylebox_override("hover", _make_box_style(c[2].lightened(0.12), ink, 10))
		var ck: String = c[1]
		cb.pressed.connect(func(): choice_selected.emit(ck))
		bh.add_child(cb)
	bv.add_child(bh)
	_bump_panel.add_child(bv)
	add_child(_bump_panel)

	# --- Mobile Touch Controls (auto-visible on touch/handheld platforms) ---
	_touch_bar = HBoxContainer.new()
	_touch_bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_touch_bar.offset_left = 18
	_touch_bar.offset_right = -18
	_touch_bar.offset_bottom = -36
	_touch_bar.offset_top = -100
	_touch_bar.visible = OS.has_feature("mobile")
	_build_touch_btn("◀", "left")
	_build_touch_btn("▶", "right")
	var tsp := Control.new(); tsp.size_flags_horizontal = Control.SIZE_EXPAND_FILL; _touch_bar.add_child(tsp)
	var hb := Button.new(); hb.text = "HONK"; hb.custom_minimum_size = Vector2(78, 56); hb.pressed.connect(func(): touch_honk.emit()); _touch_bar.add_child(hb)
	var tsp2 := Control.new(); tsp2.size_flags_horizontal = Control.SIZE_EXPAND_FILL; _touch_bar.add_child(tsp2)
	_build_touch_btn("▼", "brake")
	_build_touch_btn("▲", "gas")
	add_child(_touch_bar)

	# --- Title Screen ---
	_title_panel = PanelContainer.new()
	_title_panel.add_theme_stylebox_override("panel", _make_box_style(cream, ink, 20))
	_title_panel.set_anchors_preset(Control.PRESET_CENTER)
	_title_panel.offset_left = -260; _title_panel.offset_right = 260
	_title_panel.offset_top = -140; _title_panel.offset_bottom = 140
	var tv := VBoxContainer.new()
	tv.alignment = BoxContainer.ALIGNMENT_CENTER
	tv.add_theme_constant_override("separation", 12)
	var title := Label.new()
	title.text = "HYDERABAD RUSH HOUR\nGachibowli IT Corridor (Real 3D)"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_color_override("font_color", ink)
	tv.add_child(title)
	var sub := Label.new()
	sub.text = "Gachibowli Flyover · DLF Cyber City · IIIT-H · Biodiversity Park · Raidurg Metro"
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_color_override("font_color", Color("432f3a"))
	tv.add_child(sub)
	var start_btn := Button.new()
	start_btn.text = "Start Exploring"
	start_btn.pressed.connect(func(): start_pressed.emit())
	tv.add_child(start_btn)
	_title_panel.add_child(tv)
	add_child(_title_panel)

	# --- Pause Screen ---
	_pause_panel = PanelContainer.new()
	_pause_panel.add_theme_stylebox_override("panel", _make_box_style(cream, ink, 16))
	_pause_panel.set_anchors_preset(Control.PRESET_CENTER)
	_pause_panel.offset_left = -195; _pause_panel.offset_right = 195; _pause_panel.offset_top = -155; _pause_panel.offset_bottom = 155
	_pause_panel.visible = false
	var pv := VBoxContainer.new(); pv.alignment = BoxContainer.ALIGNMENT_CENTER; pv.add_theme_constant_override("separation", 6)
	var pl := Label.new(); pl.text = "Chai Break — Paused"; pl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; pl.add_theme_color_override("font_color", ink)
	var rb := Button.new(); rb.text = "Resume"; rb.pressed.connect(func(): resume_pressed.emit())
	var rs := Button.new(); rs.text = "Restart"; rs.pressed.connect(func(): restart_pressed.emit())
	var gql := Label.new(); gql.text = "Graphics Quality"; gql.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; gql.add_theme_color_override("font_color", Color("432f3a"))
	var gq := OptionButton.new()
	for p_name in ["Ultra", "High", "Medium", "Low", "Mobile"]:
		gq.add_item(p_name)
	gq.select(1) # High default for Desktop GTX 1650
	gq.item_selected.connect(func(idx: int): graphics_preset_changed.emit(gq.get_item_text(idx)))
	var cgl := Label.new(); cgl.text = "Color Grading"; cgl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; cgl.add_theme_color_override("font_color", Color("432f3a"))
	var cg := OptionButton.new()
	for g_name in ["Daylight", "Golden Hour", "Overcast", "Rainy", "Storm", "Night", "Cinematic"]:
		cg.add_item(g_name)
	cg.item_selected.connect(func(idx: int): color_grade_changed.emit(cg.get_item_text(idx)))
	pv.add_child(pl); pv.add_child(rb); pv.add_child(rs); pv.add_child(gql); pv.add_child(gq); pv.add_child(cgl); pv.add_child(cg)
	_pause_panel.add_child(pv); add_child(_pause_panel)

	# --- End Screen ---
	_end_panel = PanelContainer.new()
	_end_panel.add_theme_stylebox_override("panel", _make_box_style(cream, ink, 18))
	_end_panel.set_anchors_preset(Control.PRESET_CENTER)
	_end_panel.offset_left = -220; _end_panel.offset_right = 220; _end_panel.offset_top = -120; _end_panel.offset_bottom = 120
	_end_panel.visible = false
	var ev := VBoxContainer.new(); ev.alignment = BoxContainer.ALIGNMENT_CENTER; ev.add_theme_constant_override("separation", 10)
	_end_title = Label.new(); _end_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _end_title.add_theme_color_override("font_color", ink)
	_end_summary = Label.new(); _end_summary.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _end_summary.add_theme_color_override("font_color", Color("432f3a"))
	var again := Button.new(); again.text = "Ride Again"; again.pressed.connect(func(): restart_pressed.emit())
	ev.add_child(_end_title); ev.add_child(_end_summary); ev.add_child(again)
	_end_panel.add_child(ev); add_child(_end_panel)

func _build_touch_btn(lbl: String, id: String) -> void:
	var b := Button.new()
	b.text = lbl
	b.custom_minimum_size = Vector2(62, 56)
	b.button_down.connect(func(): _set_touch(id, true))
	b.button_up.connect(func(): _set_touch(id, false))
	_touch_bar.add_child(b)

func _set_touch(id: String, pressed: bool) -> void:
	if id == "left": _touch_l = pressed
	elif id == "right": _touch_r = pressed
	elif id == "gas": _touch_g = pressed
	elif id == "brake": _touch_b = pressed
	var thr := (1.0 if _touch_g else 0.0) - (1.0 if _touch_b else 0.0)
	var str_v := (1.0 if _touch_l else 0.0) - (1.0 if _touch_r else 0.0)
	touch_input.emit(thr, str_v)

func _on_subtitle(speaker: String, text: String) -> void:
	_subtitle_lbl.text = "%s: “%s”" % [speaker, text]
	_subtitle_panel.visible = true
	_sub_timer = 3.2

func _process(delta: float) -> void:
	if _sub_timer > 0.0:
		_sub_timer -= delta
		if _sub_timer <= 0.0:
			_subtitle_panel.visible = false

func set_mode(mode: String) -> void:
	_title_panel.visible = (mode == "title")
	_hud_bar.visible = (mode not in ["title", "map"])
	_pause_panel.visible = (mode == "paused")
	_end_panel.visible = (mode == "ended")
	_bump_panel.visible = (mode == "bump")
	if _minimap_wrap != null:
		_minimap_wrap.visible = (mode in ["playing", "paused"])
	if _full_map != null:
		_full_map.visible = (mode == "map")
		if mode == "map":
			_full_map._sync_to_viewport()
	if _cam_bar != null and mode != "playing":
		_cam_bar.visible = false

func set_aerial_cam_ui(active: bool) -> void:
	if _cam_bar != null:
		_cam_bar.visible = active

func set_weather_label(mode_name: String) -> void:
	if _wx_btn != null:
		_wx_btn.text = "%s (F)" % mode_name

func setup_minimap(segs: Array, lm_by_key: Dictionary) -> void:
	if _minimap != null:
		_minimap.setup(segs, lm_by_key)
	if _full_map != null:
		_full_map.setup(segs, lm_by_key)

func update_minimap(p_pos: Vector3, p_yaw: float, stop_pos: Vector3, show_stop: bool, stop_label: String, traffic_arr: Array) -> void:
	if _minimap != null:
		_minimap.update_state(p_pos, p_yaw, stop_pos, show_stop, stop_label, traffic_arr)
	if _full_map != null:
		_full_map.update_state(p_pos, p_yaw, stop_pos, show_stop, stop_label, traffic_arr)
	if _minimap_lbl != null:
		if show_stop:
			var d := int(round(Vector2(stop_pos.x - p_pos.x, stop_pos.z - p_pos.z).length()))
			_minimap_lbl.text = "→ %s · %d m" % [stop_label, d]
		else:
			_minimap_lbl.text = "Click Map · Set Pin"

func update_explore_hud(speed_kmh: int, heading_str: String, route_text: String, geo_lat: float, geo_lon: float) -> void:
	if _speed_lbl != null:
		_speed_lbl.text = "%d km/h" % speed_kmh
	if _heading_lbl != null:
		_heading_lbl.text = heading_str
	_route_lbl.text = route_text
	_geo_lbl.text = "%.5f°N, %.5f°E" % [geo_lat, geo_lon]

func show_bump(title_text: String) -> void:
	_bump_title.text = title_text
	_bump_panel.visible = true

func hide_bump() -> void:
	_bump_panel.visible = false

func update_hud(time_left: float, stops_done: int, calm: int, chai_pct: int, route_text: String, geo_lat: float, geo_lon: float) -> void:
	var sec := maxi(0, int(ceil(time_left)))
	_timer_lbl.text = "%d:%02d" % [sec / 60, sec % 60]
	_stops_lbl.text = "%d/3" % stops_done
	_calm_lbl.text = "CALM %d" % calm
	_chai_lbl.text = "CHAI %d%%" % chai_pct
	_route_lbl.text = route_text
	_geo_lbl.text = "%.5f°N, %.5f°E" % [geo_lat, geo_lon]

func show_end(won: bool, stops_done: int, calm: int, time_left: float, bumps: int) -> void:
	_end_title.text = "Shabash, Ustaad!" if won else "Time's Up, Bhai!"
	var sec := maxi(0, int(ceil(time_left)))
	_end_summary.text = "Stops: %d/3 · Calm: %d · Time Left: %d:%02d · Bumps: %d" % [stops_done, calm, sec / 60, sec % 60, bumps]
	set_mode("ended")
