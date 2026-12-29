extends "res://codigo/jogador/isometric_actor_3d.gd"
## Existing atlas, provisional NPC appearance. Driven only by authoritative runtime.tick.
var infected_type := "ally"
var knockdown_time := 0.0
var aim_direction := Vector3.FORWARD
var alert_state := "idle"
var memory_time := 0.0
var investigation_target := Vector3.ZERO
var role := "ally"
var runtime: Node3D
var owner_identity := ""
var attack_target: CharacterBody3D
var _walking_pose := false

func _ready() -> void:
	is_player = false
	super._ready()
	collision_layer = 2 if role == "ally" else 4
	collision_mask = 1 | 4 if role == "ally" else 1 | 2
	floor_snap_length = 0.3
	floor_constant_speed = true
	set_physics_process(false)
	if role == "hostile": sprite.modulate = Color("#bd8b78")
	elif role == "ally": sprite.modulate = Color("#a8c8e5")

func _physics_process(_delta: float) -> void:
	pass

func drive(delta: float, direction: Vector3, speed: float) -> void:
	cooldown = maxf(0.0, cooldown - delta)
	stun_time = maxf(0.0, stun_time - delta)
	knockdown_time = maxf(0.0, knockdown_time - delta)
	attack_time = maxf(0.0, attack_time - delta)
	var desired := direction
	desired.y = 0.0
	if not active or stun_time > 0 or knockdown_time > 0 or attack_time > 0:
		desired = Vector3.ZERO
	if desired.length_squared() > 0.001:
		aim_direction = desired.normalized()
		facing = Vector2(aim_direction.dot(Vector3(0.7071, 0, -0.7071)), aim_direction.dot(Vector3(0.7071, 0, 0.7071)))
	velocity.x = desired.x * speed
	velocity.z = desired.z * speed
	velocity.y = -0.2 if is_on_floor() else velocity.y - 20.0 * delta
	var before := global_position
	move_and_slide()
	var travel := Vector2(global_position.x - before.x, global_position.z - before.z).length()
	# Keep the ally's walk pose through small fluctuations near the start threshold.
	var threshold := 0.001 if role == "ally" and _walking_pose else 0.002
	var clip := "walk" if travel > threshold else "idle"
	if attack_time > 0: clip = "attack"
	if stun_time > 0 or knockdown_time > 0 or not active: clip = "hurt"
	_walking_pose = clip == "walk"
	var travel_speed := travel / maxf(delta, 0.000001)
	animate_actor(clip, facing, travel_speed)
	sprite.rotation.z = PI / 2 if knockdown_time > 0 or not active else 0.0
	sprite.position.y = 0.25 if knockdown_time > 0 or not active else 0.61

func take_damage(amount: int) -> void:
	if amount <= 0 or not active: return
	health = maxi(0, health - amount)
	active = health > 0
	stun_time = 0.22
	attack_pending = false
	attack_time = 0.0
	alert_state = "chase"
	memory_time = 4.0
	# Campaign melee calls the actor directly; publish before a refresh can restore HP.
	if runtime != null and has_meta("guard_id"): runtime._sync_guards()

func receive_melee(amount: int) -> void:
	take_damage(amount)
	if active: knock_down(3.5)

func knock_down(seconds: float) -> void:
	knockdown_time = maxf(0.0, seconds)
	attack_pending = false
	attack_time = 0.0

func hear_noise(origin: Vector3, radius: float) -> void:
	if active and global_position.distance_to(origin) <= radius:
		investigation_target = origin
		memory_time = 6.0
		alert_state = "investigate"
