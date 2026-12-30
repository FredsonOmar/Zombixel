extends "res://codigo/jogador/isometric_actor_3d.gd"

var infected_type := "walker"
var max_health := 50
var chase_speed := 1.05
var alert_state := "idle"
var confirm_time := 0.0
var investigation_target := Vector3.ZERO
var memory_time := 0.0
var immunity := 0.0
var sprint_noise := 0.0
var sprinting := false
var sprint_exhausted := false
var aim_direction := Vector3(0.7071, 0, 0.7071)
var status: Label3D
var home: Node3D
var knockdown_time := 0.0
var balance_damage := 0

func _is_solo_campaign_player() -> bool:
	if not is_player or actor_kind != "survivor" or not is_instance_valid(home) or get("controlled_locally") != true:
		return false
	var controller := home.get("controller") as Node
	var network := controller.get("network") as Node if is_instance_valid(controller) else null
	return is_instance_valid(network) and not network.active and home.authoritative and home.player == self

func _lateral_walk_cadence_scale() -> float:
	# The campaign's articulated rig uses this sprite as its animation clock.
	return 1.0

func _ready() -> void:
	super._ready()
	home = get_parent().get_parent()
	collision_mask = 1 | 4 if is_player else 1 | 2 | 4
	if not is_player:
		match infected_type:
			"special":
				max_health = 140
				chase_speed = 5.7
				sprite.scale = Vector3(0.85, 1.45, 1)
				sprite.position.y = 0.9
				_build_special_silhouette()
			"runner":
				max_health = 75
				chase_speed = 4.6
				sprite.modulate = Color("#e4b4a0")
			"crawler":
				max_health = 35
				chase_speed = 0.65
				sprite.scale = Vector3(1.1, 0.48, 1.0)
				sprite.position.y = 0.31
				sprite.modulate = Color("#aab9cb")
			_:
				chase_speed = 1.05
				sprite.modulate = Color("#c0c8a6")
		health = max_health
		status = Label3D.new()
		status.name = "AwarenessFeedback"
		status.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		status.position.y = 1.5 if infected_type != "crawler" else 0.8
		status.font_size = 32
		status.pixel_size = 0.009
		status.outline_size = 8
		add_child(status)
		if infected_type == "special":
			status.visible = false

func _build_special_silhouette() -> void:
	# Original pixel claws extend the silhouette; no label/audio identifies this type.
	var image := Image.create(12, 28, false, Image.FORMAT_RGBA8)
	image.fill(Color.TRANSPARENT)
	for y in range(26):
		var x := 3 + int(y / 7)
		for width in range(4):
			image.set_pixel(x + width, y, Color("#382a37") if width != 3 else Color("#bd6655"))
	for side in [-1, 1]:
		var claw := Sprite3D.new()
		claw.texture = ImageTexture.create_from_image(image)
		claw.pixel_size = 0.035
		claw.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
		claw.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		claw.position = Vector3(side * 0.42, 0.65, 0)
		claw.flip_h = side < 0
		add_child(claw)

func receive_melee(amount: int) -> void:
	take_damage(amount)
	if not active:
		return
	balance_damage += 2 if home.skill_active("combat_2") else 1
	var resistance := 4 if infected_type == "special" else 3 if infected_type == "runner" else 2 if infected_type == "crawler" else 1
	if balance_damage >= resistance:
		knock_down(3.5)

func knock_down(seconds: float) -> void:
	knockdown_time = seconds
	balance_damage = 0
	attack_pending = false
	attack_time = 0
	velocity = Vector3.ZERO
	sprite.rotation.z = PI / 2
	sprite.position.y = 0.28

func aim_at(target: Vector3) -> void:
	var offset := target - global_position
	offset.y = 0
	if offset.length_squared() > 0.02:
		aim_direction = offset.normalized()
		facing = Vector2(aim_direction.dot(Vector3(0.7071, 0, -0.7071)), aim_direction.dot(Vector3(0.7071, 0, 0.7071)))

func take_damage(amount: int) -> void:
	if not active or (is_player and (immunity > 0 or home.is_home())):
		return
	health = maxi(0, health - amount)
	stun_time = 0.22
	attack_pending = false
	attack_time = 0
	sprite.modulate = Color("#ff8d88")
	if is_player:
		immunity = 0.65
		home.damage_flash()
	else:
		alert_state = "chase"
		memory_time = 4
	if health == 0:
		active = false
		if is_player:
			home.player_died()

func can_see_player() -> bool:
	if not is_instance_valid(home.player) or home.is_home() or home.finished:
		return false
	var offset: Vector3 = home.player.global_position - global_position
	if Input.is_key_pressed(KEY_CTRL) and offset.length() > 0.75 and aim_direction.dot(offset.normalized()) < 0.1:
		return false
	var sight: float = home.sight_range(infected_type)
	if Input.is_key_pressed(KEY_CTRL) and home.skill_active("stealth_2"):
		sight *= 0.8
	if Vector2(offset.x, offset.z).length() > sight:
		return false
	var height := Vector3(0, 0.45, 0)
	var query := PhysicsRayQueryParameters3D.create(global_position + height, home.player.global_position + height, 1)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()

func hear_noise(origin: Vector3, radius: float) -> void:
	if not active or global_position.distance_to(origin) > radius:
		return
	if alert_state != "chase":
		alert_state = "investigate"
		investigation_target = origin
		memory_time = 6.0

func _enemy_direction(delta: float) -> Vector3:
	var visible_target := can_see_player()
	if visible_target:
		investigation_target = home.player.global_position
		memory_time = 4.0
		if infected_type == "runner" and alert_state != "chase":
			alert_state = "confirm"
			confirm_time += delta
			if confirm_time < 0.55:
				return Vector3.ZERO
		alert_state = "chase"
	else:
		confirm_time = 0
		if alert_state == "confirm":
			alert_state = "idle"
		memory_time = maxf(0, memory_time - delta)
		if memory_time <= 0:
			alert_state = "idle"
		elif alert_state == "chase":
			alert_state = "investigate"
	if alert_state == "idle":
		return Vector3.ZERO
	var offset := investigation_target - global_position
	offset.y = 0
	if visible_target and offset.length() < 0.95:
		if cooldown <= 0 and not attack_pending:
			cooldown = 1.6
			attack_time = 0.7
			attack_pending = true
		return Vector3.ZERO
	if offset.length() < 0.35:
		return Vector3.ZERO
	var desired := offset.normalized()
	# Local obstacle steering; collisions remain authoritative.
	var start := global_position + Vector3(0, 0.35, 0)
	var query := PhysicsRayQueryParameters3D.create(start, start + desired * 1.0, 1)
	if not get_world_3d().direct_space_state.intersect_ray(query).is_empty():
		var best := Vector3.ZERO
		for angle in [PI / 3, -PI / 3, PI / 2, -PI / 2]:
			var side := desired.rotated(Vector3.UP, angle)
			query.to = start + side * 1.0
			if get_world_3d().direct_space_state.intersect_ray(query).is_empty():
				best = side
				break
		desired = best
	return desired

func _physics_process(delta: float) -> void:
	if home.simulation_paused():
		return
	cooldown = maxf(0, cooldown - delta)
	stun_time = maxf(0, stun_time - delta)
	immunity = maxf(0, immunity - delta)
	attack_time = maxf(0, attack_time - delta)
	knockdown_time = maxf(0, knockdown_time - delta)
	if not active or home.controls_blocked():
		sprinting = false
		velocity = Vector3.ZERO
		animate_actor("idle", facing)
		return
	if not is_player and knockdown_time > 0:
		velocity = Vector3.ZERO
		animate_actor("hurt", facing)
		status.text = "CAÍDO • [E] finalizar" if infected_type != "special" else ""
		return
	if not is_player:
		sprite.rotation.z = 0
		sprite.position.y = 0.9 if infected_type == "special" else 0.31 if infected_type == "crawler" else 0.61
	if stun_time <= 0:
		sprite.modulate = Color.WHITE if is_player else Color("#e4b4a0") if infected_type == "runner" else Color("#aab9cb") if infected_type == "crawler" else Color("#c0c8a6")
	var desired := Vector3.ZERO
	var speed := walk_speed
	if is_player:
		sprinting = false
		if home.dodge_remaining > 0:
			velocity = home.dodge_direction * 9.5
			move_and_slide()
			animate_actor("walk", facing)
			return
		if home.player_action_locked():
			velocity = Vector3.ZERO
			return
		var movement := Input.get_vector("move_left", "move_right", "move_up", "move_down")
		desired = world_to_walk(movement)
		if not Input.is_key_pressed(KEY_SHIFT) or movement.length_squared() == 0:
			sprint_exhausted = false
		if Input.is_key_pressed(KEY_CTRL):
			speed *= 0.5
		if not home.mouse_aiming and desired.length() > 0 and attack_time <= 0:
			aim_at(global_position + desired)
		if home.sprint_requested() and home.can_sprint():
			sprinting = true
			speed *= 1.65
			sprint_noise -= delta
			if desired.length() > 0 and sprint_noise <= 0:
				sprint_noise = 0.65
				home.emit_noise(global_position, 6.0)
		if Input.is_action_just_pressed("attack") and cooldown <= 0 and home.begin_melee_swing():
			cooldown = 0.55
			attack_time = 0.38
			attack_pending = true
		if attack_pending and attack_time <= 0.20:
			attack_pending = false
			home.player_attack(self, facing)
		if home.reload_remaining > 0 or attack_time > 0:
			speed *= 0.4
	else:
		desired = _enemy_direction(delta)
		speed = chase_speed if alert_state == "chase" else minf(chase_speed, 0.85)
		if desired.length() > 0:
			aim_at(global_position + desired)
		if attack_pending and attack_time <= 0.18:
			attack_pending = false
			if global_position.distance_to(home.player.global_position) < 1.15 and can_see_player():
				home.enemy_attack(self)
		if attack_time > 0:
			desired = Vector3.ZERO
		status.text = ("CORREDOR" if infected_type == "runner" else "RASTEJANTE" if infected_type == "crawler" else "ANDARILHO") + " %d" % health
		status.modulate = Color("#e1be7b") if alert_state == "investigate" else Color("#e67b64") if alert_state in ["confirm", "chase"] else Color("#d0cfb7")
		if alert_state == "confirm":
			status.text = "! CONFIRMANDO"
		elif attack_pending:
			status.text = "! GOLPE"
		if infected_type == "special":
			status.text = ""
	if stun_time > 0:
		desired = Vector3.ZERO
	velocity = desired * speed
	var before := global_position
	move_and_slide()
	var travel_distance := Vector2(global_position.x - before.x, global_position.z - before.z).length()
	var moved := global_position.distance_to(before) > 0.002
	if is_player and sprinting:
		sprinting = moved and stun_time <= 0 and attack_time <= 0
		if sprinting:
			home.stamina = maxf(0.0, home.stamina - delta * 18.0)
			if home.stamina <= 0:
				sprint_exhausted = true
				home._show_notice("Vigor esgotado. Caminhe; solte Shift antes de correr de novo.")
	var state := locomotion_state(travel_distance > 0.002, is_player and sprinting, is_player and Input.is_key_pressed(KEY_CTRL))
	if attack_time > 0:
		state = "attack"
	if stun_time > 0:
		state = "hurt"
	animate_actor(state, facing, travel_distance / maxf(delta, 0.000001))
	if weapon != null:
		weapon.visible = attack_time <= 0
		weapon.position = Vector3(aim_direction.x * 0.30, 0.48, aim_direction.z * 0.30)
