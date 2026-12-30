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
var _glance_remaining := 0.0
var _glance_facing := Vector2.ZERO
var _fall_progress := 0.0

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

func _can_glance() -> bool:
	return active and is_on_floor() and not _walking_pose and not attack_pending and attack_time <= 0.0 and cooldown <= 0.0 and stun_time <= 0.0 and knockdown_time <= 0.0 and Vector2(velocity.x, velocity.z).is_zero_approx()

func glance_at(point: Vector3) -> void:
	if not _can_glance(): return
	var offset := point - global_position
	offset.y = 0.0
	if offset.is_zero_approx(): return
	_glance_facing = _project_facing(offset.normalized())
	_glance_remaining = 0.8
	animate_actor("idle", _glance_facing)

func _project_facing(direction: Vector3) -> Vector2:
	return Vector2(direction.dot(Vector3(0.7071, 0, -0.7071)), direction.dot(Vector3(0.7071, 0, 0.7071)))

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
		facing = _project_facing(aim_direction)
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
	# A glance only overrides the idle sprite, never the actual aim or orders.
	if _glance_remaining > 0.0:
		_glance_remaining = maxf(0.0, _glance_remaining - delta)
		if clip != "idle" or not direction.is_zero_approx() or not _can_glance():
			_glance_remaining = 0.0
	animate_actor(clip, _glance_facing if _glance_remaining > 0.0 else facing, travel_speed)
	_update_fall_pose(delta)

func _update_fall_pose(delta: float) -> void:
	var down := knockdown_time > 0.0 or not active
	if down and _is_solo_lia():
		# Finish rising within the existing knockdown window.
		var limit := minf(1.0, knockdown_time / 0.22) if active else 1.0
		_fall_progress = minf(limit, _fall_progress + delta / 0.16)
	else:
		_fall_progress = 1.0 if down else 0.0
	var weight := smoothstep(0.0, 1.0, _fall_progress)
	sprite.rotation.z = PI * 0.5 * weight
	sprite.position.y = lerpf(0.61, 0.25, weight)

func _is_solo_lia() -> bool:
	if role != "ally" or not has_meta("ally_id") or not is_instance_valid(runtime): return false
	var world = runtime.get("world")
	if not is_instance_valid(world) or not world.authoritative: return false
	var network = world.get("network")
	if is_instance_valid(network) and network.active: return false
	var id := str(get_meta("ally_id"))
	return id == "lia_recruit" or runtime.state.records.get(id, {}).get("name", "") == "Lia"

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
