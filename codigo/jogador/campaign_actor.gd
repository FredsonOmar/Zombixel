extends "res://codigo/jogador/survival_actor_3d.gd"
## Context is the parent of Actors, not a hard-coded scene root.
var controlled_locally: bool = true
var network_input: Dictionary = {}
var last_attacker: CharacterBody3D

func receive_melee(amount: int) -> void:
	take_damage(amount)
	if not active:
		return
	balance_damage += 1
	var resistance: int = 4 if infected_type == "special" else 3 if infected_type == "runner" else 2 if infected_type == "crawler" else 1
	if balance_damage >= resistance:
		knock_down(0.35 if infected_type == "special" else 3.5)

var crouching: bool = false
var footstep_remaining: float = 0.0
var attack_windup: float = 0.7
var charge_direction: Vector3 = Vector3.ZERO
var investigation_arrived: bool = false
var investigation_noise_strength: float = 0.0
var investigation_scan_time: float = 0.0
const STEP_HEIGHT: float = 0.28
const InfectedSteering = preload("res://codigo/inimigos/infected_steering_3d.gd")
var infected_steering = InfectedSteering.new()
const InfectedCombat = preload("res://codigo/inimigos/infected_combat_profile.gd")
var attack_profile: Dictionary
var attack_target: CharacterBody3D
var attack_recovery: float = 0.0
const InfectedHorde = preload("res://codigo/inimigos/infected_horde_3d.gd")
var infected_horde = InfectedHorde.new()
const InfectedIntensity = preload("res://codigo/inimigos/infected_intensity_3d.gd")

func _ready() -> void:
	super._ready()
	floor_snap_length = 0.3
	floor_constant_speed = true
	if is_player:
		health = int(ceil(home.session.health))
	else:
		attack_profile = InfectedCombat.for_type(infected_type)

func is_crouching() -> bool:
	return Input.is_key_pressed(KEY_CTRL) if controlled_locally else network_input.get("crouch", false) == true

func knock_down(seconds: float) -> void:
	super.knock_down(minf(seconds, 0.35) if infected_type == "special" else seconds)
	cooldown = maxf(cooldown, knockdown_time + 0.3)

func take_damage(amount: int) -> void:
	if not active or amount <= 0 or not home.authoritative:
		return
	if is_player:
		# Campaign owns health: never subtract here AND in its callback.
		home.combat.interrupt()
		home.on_player_damaged(amount)
		health = int(ceil(home.session.health))
		stun_time = 0.22
		attack_pending = false
		attack_time = 0.0
	else:
		health = maxi(0, health - amount)
		if infected_type != "special":
			stun_time = 0.22
			attack_pending = false
			attack_time = 0.0
		# Damage alone supplies no attacker position. Never pursue an old/default point.
		if can_see_player():
			_remember_visible_target()
			alert_state = "chase"
		elif alert_state == "idle":
			_begin_investigation(global_position, 0.0)
	sprite.modulate = Color("#ff8d88")
	if health == 0:
		active = false
		attack_pending = false
		if is_player:
			home.player_died()

func can_see_player() -> bool:
	if not is_instance_valid(home.player) or not home.player.active:
		return false
	var offset: Vector3 = home.player.global_position - global_position
	if absf(offset.y) > 1.4:
		return false
	var sight: float = home.sight_range(infected_type) if home.has_method("sight_range") else 7.5
	var target_crouched: bool = home.target_crouched() if home.has_method("target_crouched") else home.player.is_crouching()
	if target_crouched:
		if offset.length() > 0.75 and aim_direction.dot(offset.normalized()) < 0.1:
			return false
		if home.session.has_skill("stealth_2"):
			sight *= 0.65
	if Vector2(offset.x, offset.z).length() > sight:
		return false
	var height := Vector3(0, 0.4, 0)
	var ray := PhysicsRayQueryParameters3D.create(global_position + height, home.player.global_position + height, 1)
	return get_world_3d().direct_space_state.intersect_ray(ray).is_empty()

func _remember_visible_target() -> void:
	investigation_target = home.player.global_position
	memory_time = 4.0
	investigation_arrived = false
	investigation_noise_strength = 0.0
	investigation_scan_time = 0.0

func _begin_investigation(origin: Vector3, strength: float) -> void:
	alert_state = "investigate"
	investigation_target = origin
	investigation_arrived = false
	investigation_scan_time = 0.0
	investigation_noise_strength = strength
	# Use actual investigation speed, including crawlers. Bound unreachable trips.
	var distance: float = Vector2(global_position.x - origin.x, global_position.z - origin.z).length()
	memory_time = clampf(distance / minf(chase_speed, 0.85) * 1.5 + 6.0, 6.0, 90.0)

func hear_noise(origin: Vector3, radius: float) -> void:
	if not home.authoritative or not active or not origin.is_finite() or not is_finite(radius) or radius <= 0.0:
		return
	var distance: float = global_position.distance_to(origin)
	if distance > radius or alert_state in ["chase", "confirm"] or attack_pending:
		return
	# Remaining audible radius approximates stimulus strength. A quiet step
	# cannot immediately divert an infected already investigating a loud sound.
	var strength: float = radius - distance
	if alert_state == "investigate" and strength < investigation_noise_strength:
		return
	_begin_investigation(origin, strength)

func receive_horde_alert(origin: Vector3) -> void:
	# An ally's alarm is only a local stimulus, not a shared player position.
	if is_player or not active or not home.authoritative or alert_state != "idle" or attack_pending:
		return
	if infected_horde.can_receive(self, origin):
		_begin_investigation(origin, 1.0)

func _enemy_direction(delta: float) -> Vector3:
	var visible_target: bool = can_see_player()
	if visible_target:
		_remember_visible_target()
		if infected_type == "runner" and alert_state != "chase":
			alert_state = "confirm"
			confirm_time += delta
			if confirm_time < 0.55:
				return Vector3.ZERO
		alert_state = "chase"
		infected_horde.observe(self, true)
	else:
		infected_horde.observe(self, false)
		confirm_time = 0.0
		memory_time = maxf(0.0, memory_time - delta)
		investigation_noise_strength = maxf(0.0, investigation_noise_strength - delta * 2.0)
		if alert_state == "confirm" or memory_time == 0.0:
			alert_state = "idle"
		elif alert_state == "chase" and not attack_pending:
			# Last sighting is a fixed point, never the hidden survivor's current position.
			_begin_investigation(investigation_target, 0.0)
	if alert_state == "idle":
		infected_steering.reset()
		return Vector3.ZERO
	var offset: Vector3 = investigation_target - global_position
	offset.y = 0.0
	if visible_target and offset.length() <= float(attack_profile.reach) and cooldown <= 0.0 and not attack_pending:
		var director = InfectedIntensity.for_target(home.player)
		director.tick(home.player, delta)
		if not director.request(self, home.player):
			infected_steering.reset()
			return Vector3.ZERO
		attack_windup = float(attack_profile.windup)
		attack_time = attack_windup
		attack_pending = true
		cooldown = attack_windup + float(attack_profile.recovery)
		attack_target = home.player
		charge_direction = offset.normalized() if offset.length_squared() > 0.01 else aim_direction.normalized()
		aim_at(global_position + charge_direction)
	if attack_pending:
		infected_steering.reset()
		return charge_direction * float(attack_profile.lunge) if attack_time <= 0.24 else Vector3.ZERO
	if attack_time > 0.0 or attack_recovery > 0.0:
		infected_steering.reset()
		return Vector3.ZERO
	if offset.length() < 0.35:
		infected_steering.reset()
		if not visible_target and alert_state == "investigate":
			if not investigation_arrived:
				investigation_arrived = true
				memory_time = minf(memory_time, 6.0)
				investigation_noise_strength = 0.0
			investigation_scan_time += delta
			if investigation_scan_time >= 0.75:
				investigation_scan_time -= 0.75
				aim_at(global_position + aim_direction.rotated(Vector3.UP, PI / 2.0))
		return Vector3.ZERO
	var desired: Vector3 = infected_steering.direction(self, investigation_target, delta)
	return infected_horde.adjust(self, desired, infected_steering)

func _attack_connects() -> bool:
	if not is_instance_valid(attack_target) or attack_target != home.player or not attack_target.active:
		return false
	var offset := attack_target.global_position - global_position
	return offset.length() < float(attack_profile.impact) and InfectedCombat.contains(charge_direction, offset, float(attack_profile.arc_dot)) and can_see_player()

func _player_motion() -> Vector3:
	sprinting = false
	crouching = is_crouching()
	if home.controls_blocked() or home.map_open or (home.has_method("player_action_locked") and home.player_action_locked()) or stun_time > 0.0:
		return Vector3.ZERO
	if home.combat.mode in ["finish", "stealth", "struggle"]:
		return Vector3.ZERO
	if not controlled_locally:
		var aim = network_input.get("aim", Vector3.ZERO)
		if aim is Vector3 and aim.is_finite() and Vector2(aim.x, aim.z).length_squared() > 0.001:
			aim_at(global_position + aim)
	var movement: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down") if controlled_locally else network_input.get("move", Vector2.ZERO)
	if not movement.is_finite():
		movement = Vector2.ZERO
	movement = movement.limit_length(1.0)
	var desired: Vector3 = world_to_walk(movement) * movement.length()
	var sprint_requested: bool = Input.is_key_pressed(KEY_SHIFT) if controlled_locally else network_input.get("sprint", false) == true
	if not sprint_requested or movement.length_squared() < 0.001:
		sprint_exhausted = false
	var speed: float = walk_speed * home.session.mobility_scale()
	if crouching:
		speed *= 0.5
	if home.combat.dodge_remaining > 0.0:
		return home.combat.dodge_direction * 9.5
	if home.combat.mode == "charge":
		speed *= 0.25
	elif home.combat.reload_remaining > 0.0 or home.combat.swing_remaining > 0.0:
		speed *= 0.4
	elif sprint_requested and not crouching and not sprint_exhausted and home.session.stamina > 0.0 and movement.length_squared() > 0.0:
		sprinting = true
		speed *= 1.65
	return desired * speed

func _try_step(delta: float) -> void:
	# Infected can wait for a physical contact before attempting a step.
	# The player's immediate step response remains unchanged.
	if not is_player and not is_on_wall():
		return
	var motion := Vector3(velocity.x, 0, velocity.z) * delta
	if not is_on_floor() or velocity.y > 0.1 or motion.length_squared() < 0.000001 or not test_move(global_transform, motion):
		return
	var raised: Transform3D = global_transform.translated(Vector3.UP * STEP_HEIGHT)
	if test_move(global_transform, Vector3.UP * STEP_HEIGHT) or test_move(raised, motion):
		return
	if not is_player:
		# Sample the flat top ahead of the rounded capsule lip, not the edge normal.
		var probe := global_position + motion + motion.normalized() * 0.26
		var ray := PhysicsRayQueryParameters3D.create(probe + Vector3.UP * (STEP_HEIGHT + 0.02), probe - Vector3.UP * 0.02, 1)
		var top := get_world_3d().direct_space_state.intersect_ray(ray)
		if not top.is_empty() and top.normal.y >= cos(floor_max_angle):
			var lift: float = top.position.y - global_position.y + 0.005
			if lift > 0.01 and lift <= STEP_HEIGHT and not test_move(global_transform, Vector3.UP * lift) and not test_move(global_transform.translated(Vector3.UP * lift), motion):
				global_position.y += lift
				velocity.y = 0.0
				return
	var landing := KinematicCollision3D.new()
	var advanced: Transform3D = raised.translated(motion)
	if not test_move(advanced, Vector3.DOWN * (STEP_HEIGHT + 0.02), landing):
		return
	if landing.get_normal().y < cos(floor_max_angle):
		return
	var destination: Vector3 = advanced.origin + landing.get_travel()
	var rise: float = destination.y - global_position.y
	if rise > 0.005 and rise <= STEP_HEIGHT:
		# Swept capsule checks prevent climbing walls or passing through ceilings.
		global_position = destination
		velocity.y = 0.0

func _physics_process(delta: float) -> void:
	if home.simulation_paused() or not home.authoritative:
		return
	cooldown = maxf(0.0, cooldown - delta)
	stun_time = maxf(0.0, stun_time - delta)
	knockdown_time = maxf(0.0, knockdown_time - delta)
	if not is_player:
		attack_time = maxf(0.0, attack_time - delta)
		attack_recovery = maxf(0.0, attack_recovery - delta)
		infected_horde.tick(delta)
		if active and is_instance_valid(home.player) and home.player.has_meta(InfectedIntensity.META):
			InfectedIntensity.for_target(home.player).tick(home.player, delta)
		if not attack_pending:
			attack_target = null
	footstep_remaining = maxf(0.0, footstep_remaining - delta)
	var desired := Vector3.ZERO
	if active:
		if is_player:
			desired = _player_motion()
		elif knockdown_time <= 0.0 and stun_time <= 0.0:
			desired = _enemy_direction(delta) * (chase_speed if alert_state == "chase" else minf(chase_speed, 0.85))
			if desired.length_squared() > 0.01 and not attack_pending:
				aim_at(global_position + desired)
			if attack_pending and attack_time <= 0.12:
				attack_pending = false
				attack_recovery = float(attack_profile.pause)
				desired = Vector3.ZERO
				if _attack_connects():
					last_attacker = home.player
					if home.has_method("enemy_attack"):
						home.enemy_attack(self)
					elif not home.combat.receive_attack(self, 20 if infected_type == "special" else 12):
						home.player.take_damage(20 if infected_type == "special" else 12)
	velocity.x = desired.x
	velocity.z = desired.z
	velocity.y = -0.5 if is_on_floor() else maxf(-35.0, velocity.y - 18.0 * delta)
	var before: Vector3 = global_position
	_try_step(delta)
	move_and_slide()
	var movement: Vector3 = global_position - before
	var moved: bool = Vector2(movement.x, movement.z).length() > 0.002
	if is_player:
		sprinting = sprinting and moved and stun_time <= 0.0
		if sprinting:
			home.session.stamina = maxf(0.0, home.session.stamina - home.session.effort_cost("sprint") * delta)
			if home.session.stamina <= 0.0:
				sprint_exhausted = true
				home._show_notice("Vigor esgotado. Solte a corrida para recuperar o fôlego.")
		if moved and footstep_remaining <= 0.0:
			footstep_remaining = 0.5 if sprinting else 0.7
			var radius: float = 6.0 if sprinting else (0.4 if home.session.has_skill("stealth_1") else 0.8) if crouching else 1.5
			home.emit_noise(global_position, radius)
	var state: String = "walk" if moved else "idle"
	if attack_time > 0.0:
		state = "attack"
	if stun_time > 0.0 or knockdown_time > 0.0 or not active:
		state = "hurt"
	animate_actor(state, facing)
	if not is_player:
		sprite.rotation.z = PI / 2.0 if knockdown_time > 0.0 or not active else 0.0
		sprite.position.y = 0.28 if knockdown_time > 0.0 or not active else 0.9 if infected_type == "special" else 0.31 if infected_type == "crawler" else 0.61
		if infected_type == "special":
			sprite.position.x = charge_direction.x * (0.15 if attack_pending and attack_time > 0.24 else 0.0)
			sprite.position.z = charge_direction.z * (0.15 if attack_pending and attack_time > 0.24 else 0.0)
			status.text = ""
			status.visible = false
		else:
			status.text = "! GOLPE" if attack_pending else "! CONFIRMANDO" if alert_state == "confirm" else "CAÍDO • [Espaço/E] finalizar" if knockdown_time > 0.0 else ("CORREDOR" if infected_type == "runner" else "RASTEJANTE" if infected_type == "crawler" else "ANDARILHO")
	if stun_time <= 0.0:
		sprite.modulate = Color.WHITE if is_player else Color("#e4b4a0") if infected_type == "runner" else Color("#aab9cb") if infected_type == "crawler" else Color("#c0c8a6")
	if weapon != null:
		weapon.visible = active and attack_time <= 0.0 and home.session.has_weapon("melee")
		weapon.position = Vector3(aim_direction.x * 0.30, 0.48, aim_direction.z * 0.30)
