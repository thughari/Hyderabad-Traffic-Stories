class_name BumpEventManager
extends Node3D
## Nonviolent comedic minor-bump drama: two cartoon 3D drivers exit & gesture,
## a curious crowd gathers, traffic backs up, "Bhai, indicator?" bubble + recorded voice plays,
## and the player chooses Offer Chai / Apologize / Wait It Out.

signal event_started(title_text: String)
signal event_resolved(choice: String, calm_delta: int, time_cost: float)
signal event_finished(vehicle: Dictionary)

const BUMP_KEYS := ["bump_indicator", "bump_mirror", "bump_slow"]
const BUMP_TITLES := ["“Bhai, indicator?”", "“Arey ustaad, mirror hai na?”", "“Bhai, slow! Chai chal rahi hai!”"]

var active: bool = false
var resolving: bool = false
var center_pos: Vector3 = Vector3.ZERO
var _vehicle: Dictionary = {}
var _driver_1: Node3D
var _driver_2: Node3D
var _bubble: Label3D
var _timer: float = 0.0
var _count: int = 0

func _build_cartoon_person(shirt_col: Color, has_cap: bool) -> Node3D:
	var root := Node3D.new()
	var skin := StandardMaterial3D.new()
	skin.albedo_color = Color("e0ac80")
	var shirt := StandardMaterial3D.new()
	shirt.albedo_color = shirt_col
	var pants := StandardMaterial3D.new()
	pants.albedo_color = Color("362c3d")
	var cap_mat := StandardMaterial3D.new()
	cap_mat.albedo_color = Color("fff5dc") if has_cap else Color("23191d")

	var legs := MeshInstance3D.new()
	var lm := BoxMesh.new()
	lm.size = Vector3(0.46, 0.8, 0.28)
	legs.mesh = lm
	legs.material_override = pants
	legs.position.y = 0.4
	root.add_child(legs)

	var torso := MeshInstance3D.new()
	var tm := BoxMesh.new()
	tm.size = Vector3(0.62, 0.85, 0.36)
	torso.mesh = tm
	torso.material_override = shirt
	torso.position.y = 1.15
	root.add_child(torso)

	var head := MeshInstance3D.new()
	var hm := SphereMesh.new()
	hm.radius = 0.25
	hm.height = 0.5
	head.mesh = hm
	head.material_override = skin
	head.position.y = 1.82
	root.add_child(head)

	var cap := MeshInstance3D.new()
	var cm := SphereMesh.new()
	cm.radius = 0.265
	cm.height = 0.28
	cm.is_hemisphere = true
	cap.mesh = cm
	cap.material_override = cap_mat
	cap.position.y = 1.9
	root.add_child(cap)

	var arm_l := MeshInstance3D.new()
	var am := BoxMesh.new()
	am.size = Vector3(0.16, 0.62, 0.16)
	arm_l.mesh = am
	arm_l.material_override = shirt
	arm_l.position = Vector3(0.42, 1.32, 0.1)
	arm_l.rotation.x = -0.8
	root.add_child(arm_l)

	var arm_r := MeshInstance3D.new()
	arm_r.mesh = am
	arm_r.material_override = shirt
	arm_r.position = Vector3(-0.42, 1.32, 0.1)
	arm_r.rotation.x = -0.5
	root.add_child(arm_r)

	return root

func trigger(player_pos: Vector3, vehicle: Dictionary) -> void:
	if active:
		return
	active = true
	resolving = false
	_timer = 0.0
	_vehicle = vehicle
	_vehicle["in_drama"] = true
	_vehicle["speed"] = 0.0
	center_pos = (player_pos + (vehicle["pos"] as Vector3)) * 0.5 + Vector3(2.8, 0.0, 2.2)
	center_pos.y = 0.14

	for c in get_children():
		c.queue_free()

	_driver_1 = _build_cartoon_person(Color("1f7a74"), false)
	_driver_1.position = center_pos + Vector3(-1.4, 0.0, 0.0)
	_driver_1.rotation.y = PI * 0.5
	add_child(_driver_1)

	_driver_2 = _build_cartoon_person(Color("2c7e47"), true)
	_driver_2.position = center_pos + Vector3(1.4, 0.0, 0.0)
	_driver_2.rotation.y = -PI * 0.5
	add_child(_driver_2)

	var crowd_cols := [Color("c84b7a"), Color("f0a630"), Color("3c5ca8"), Color("2ea39a"), Color("d85a3a")]
	for i in range(5):
		var a := 0.55 + float(i) / 4.0 * (PI * 1.45)
		var bystander := _build_cartoon_person(crowd_cols[i], i % 2 == 0)
		bystander.position = center_pos + Vector3(cos(a) * 5.0, 0.0, sin(a) * 5.0)
		bystander.rotation.y = atan2(-cos(a), -sin(a))
		add_child(bystander)

	var idx := _count % BUMP_KEYS.size()
	_count += 1

	_bubble = Label3D.new()
	_bubble.text = BUMP_TITLES[idx]
	_bubble.font_size = 42
	_bubble.modulate = Color("fff6d6")
	_bubble.outline_modulate = Color("241820")
	_bubble.outline_size = 8
	_bubble.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_bubble.position = center_pos + Vector3(1.4, 3.1, 0.0)
	add_child(_bubble)

	VoiceManager.play_sfx("bump_comedy")
	VoiceManager.play_voice(BUMP_KEYS[idx])
	event_started.emit(BUMP_TITLES[idx])

func resolve(choice: String) -> void:
	if not active or resolving:
		return
	resolving = true
	_timer = 0.0
	var calm_delta := 10
	var time_cost := 9.0
	if choice == "chai":
		calm_delta = 50
		time_cost = 8.0
		_bubble.text = "“Wah bhai, Irani chai! No tension!”"
		VoiceManager.play_voice("resolve_chai")
	elif choice == "apologize":
		calm_delta = 25
		time_cost = 4.0
		_bubble.text = "“Arre koi baat nahi, safe ride!”"
		VoiceManager.play_voice("resolve_apologize")
	else:
		_bubble.text = "“Chalo bhai, next time indicator!”"
		VoiceManager.play_voice("resolve_wait")
	event_resolved.emit(choice, calm_delta, time_cost)

func _process(delta: float) -> void:
	if not active:
		return
	_timer += delta
	if _driver_1 != null and _driver_2 != null:
		_driver_1.position.y = absf(sin(_timer * 7.0)) * 0.18
		_driver_2.position.y = absf(sin(_timer * 7.0 + 1.5)) * 0.22
	if resolving and _timer >= 2.1:
		active = false
		resolving = false
		var v := _vehicle
		_vehicle = {}
		for c in get_children():
			c.queue_free()
		event_finished.emit(v)
