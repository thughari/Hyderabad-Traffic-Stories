class_name ScooterController
extends CharacterBody3D
## Player delivery scooter controller (CharacterBody3D) for Blender v2 scooter GLB.
## v2 model natively faces +Z FORWARD in Godot (zero PI rotation hacks!), with spinning wheels!

signal honked(is_spam: bool)

var speed: float = 0.0
var yaw: float = PI
var steer_visual: float = 0.0
var bump_grace: float = 0.0
var honk_cooldown: float = 0.0
var _honk_times: Array[float] = []
var _model: Node3D
var _wheels: Array[Node3D] = []
var active: bool = false

var touch_throttle: float = 0.0
var touch_steer: float = 0.0

func _ready() -> void:
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.72
	cap.height = 1.6
	col.shape = cap
	col.position.y = 0.9
	add_child(col)

	var scene := ResourceLoader.load("res://assets/models/vehicles/player_scooter.glb") as PackedScene
	if scene != null:
		_model = scene.instantiate() as Node3D
		# v2 Blender scooter natively faces +Z forward!
		add_child(_model)
		_find_wheels(_model)

	# Subtle morning daytime running lamp beam
	var beam := SpotLight3D.new()
	beam.light_color = Color("fff0c8")
	beam.light_energy = 1.6
	beam.spot_range = 18.0
	beam.spot_angle = 34.0
	beam.position = Vector3(0.0, 1.07, 0.72)
	beam.rotation_degrees = Vector3(-12.0, 180.0, 0.0)
	add_child(beam)

func _find_wheels(node: Node) -> void:
	if node is Node3D and str(node.name).begins_with("Wheel"):
		_wheels.append(node as Node3D)
	for ch in node.get_children():
		_find_wheels(ch)

func place_at(pos: Vector3, facing_yaw: float) -> void:
	global_position = Vector3(pos.x, 0.14, pos.z)
	yaw = facing_yaw
	rotation.y = yaw
	speed = 0.0
	velocity = Vector3.ZERO
	if _model != null:
		_model.rotation.z = 0.0

func tick(delta: float, on_road: bool) -> void:
	honk_cooldown = maxf(0.0, honk_cooldown - delta)
	bump_grace = maxf(0.0, bump_grace - delta)
	if not active:
		return

	var thr := Input.get_axis("brake", "accelerate")
	if absf(touch_throttle) > 0.05:
		thr = touch_throttle
	var steer := Input.get_axis("steer_right", "steer_left")
	if absf(touch_steer) > 0.05:
		steer = touch_steer

	var max_fwd := 22.0 if on_road else 13.5
	var max_rev := -7.5
	if absf(thr) > 0.05:
		speed = clampf(speed + thr * 28.0 * delta, max_rev, max_fwd)
	else:
		var drag := 18.0 * delta
		speed = 0.0 if absf(speed) <= drag else speed - signf(speed) * drag

	var flip := -1.0 if speed < -1.2 else 1.0
	yaw = wrapf(yaw + steer * 2.25 * flip * delta, -PI, PI)
	rotation.y = yaw

	steer_visual = lerpf(steer_visual, steer, delta * 10.0)
	if _model != null:
		# Natively +Z forward: negative roll leans INTO left turns (+steer)!
		_model.rotation.z = lerpf(_model.rotation.z, -steer * minf(1.0, absf(speed) / 14.0) * 0.18, delta * 8.0)

	# Spin front & rear alloy wheels realistically
	for w in _wheels:
		w.rotate_x(speed * delta / 0.25)

	var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
	velocity.x = fwd.x * speed
	velocity.z = fwd.z * speed
	velocity.y = 0.0 if is_on_floor() else -18.0 * delta
	move_and_slide()
	global_position.y = maxf(0.08, global_position.y)

	if Input.is_action_just_pressed("honk"):
		trigger_honk()

func trigger_honk() -> void:
	if honk_cooldown > 0.0 or not active:
		return
	honk_cooldown = 0.25
	var now := Time.get_ticks_msec() / 1000.0
	var fresh: Array[float] = []
	for t in _honk_times:
		if now - t < 2.6:
			fresh.append(t)
	fresh.append(now)
	_honk_times = fresh
	var is_spam := _honk_times.size() >= 4
	VoiceManager.play_sfx("scooter_horn")
	if is_spam:
		VoiceManager.play_voice("spam_honk")
		_honk_times = [now]
	honked.emit(is_spam)
