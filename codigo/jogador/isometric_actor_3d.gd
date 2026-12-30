extends CharacterBody3D

const ANIMATION_DATA_PATH := "res://assets/actors/animations.json"
const PIXEL_SIZE := 0.043
const FACING_HYSTERESIS := 0.12
const GAIT_SPEEDS := {"walk": 3.6, "run": 5.94, "crouch_walk": 1.8}

var actor_kind := "survivor"
var health := 100
var supplies := 0
var walk_speed := 3.6
var active := true
var is_player := true
var cooldown := 0.0
var stun_time := 0.0
var attack_time := 0.0
var attack_pending := false
var facing := Vector2.DOWN
var sprite: AnimatedSprite3D
var weapon: MeshInstance3D

func _ready() -> void:
	collision_layer = 2 if is_player else 4
	collision_mask = 1
	floor_snap_length = 0.2
	var capsule := CollisionShape3D.new()
	var capsule_shape := CapsuleShape3D.new()
	capsule_shape.radius = 0.24
	capsule_shape.height = 0.8
	capsule.position.y = 0.4
	capsule.shape = capsule_shape
	add_child(capsule)
	_build_ground_shadow()
	_build_sprite()
	if is_player:
		_build_weapon()

func _build_ground_shadow() -> void:
	var shadow := MeshInstance3D.new()
	shadow.name = "GroundingShadow"
	var mesh := SphereMesh.new()
	mesh.radius = 0.34
	mesh.height = 0.055
	shadow.mesh = mesh
	shadow.position = Vector3(0.0, 0.035, 0.0)
	shadow.scale = Vector3(1.0, 0.32, 0.68)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.035, 0.04, 0.035, 0.38)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	shadow.material_override = material
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(shadow)

func _build_sprite() -> void:
	sprite = AnimatedSprite3D.new()
	sprite.name = "PixelSprite"
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ANIMATION_DATA_PATH))
	sprite.sprite_frames = _load_frames(data)
	sprite.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	sprite.pixel_size = PIXEL_SIZE
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	sprite.shaded = false
	sprite.centered = true
	# The centered quad must place the authored foot pivot at the body origin.
	# Keep infected presentation unchanged until its own atlas is reviewed.
	sprite.position.y = (float(data["pivot"][1]) - float(data["size"][1]) * 0.5) * sprite.pixel_size if actor_kind == "survivor" else 0.61
	sprite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sprite)
	sprite.play("idle_south")

func _load_frames(data: Dictionary) -> SpriteFrames:
	var atlas: Texture2D = load("res://assets/actors/%s_atlas.png" % actor_kind)
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	for animation_name in data["animations"]:
		var clip: Dictionary = data["animations"][animation_name]
		frames.add_animation(animation_name)
		frames.set_animation_speed(animation_name, float(clip["fps"]))
		frames.set_animation_loop(animation_name, bool(clip["loop"]))
		for frame_index in range(int(clip["frames"])):
			var texture := AtlasTexture.new()
			texture.atlas = atlas
			texture.region = Rect2(frame_index * 40, int(clip["row"]) * 48, 40, 48)
			frames.add_frame(animation_name, texture)
	return frames

func _build_weapon() -> void:
	weapon = MeshInstance3D.new()
	weapon.name = "CrowbarVisual"
	var rod := CylinderMesh.new()
	rod.top_radius = 0.035
	rod.bottom_radius = 0.035
	rod.height = 0.72
	weapon.mesh = rod
	var metal := StandardMaterial3D.new()
	metal.albedo_color = Color("#9b7862")
	metal.metallic = 0.62
	metal.roughness = 0.38
	weapon.material_override = metal
	# The billboard already has a grounding shadow; a separate rod shadow
	# looks detached because the sprite itself does not cast one.
	weapon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(weapon)
	sprite.frame_changed.connect(_update_weapon_pose)
	sprite.animation_changed.connect(_update_weapon_pose)
	_update_weapon_pose()

func _update_weapon_pose() -> void:
	# Match the near hand from build_actor_art.py in the fixed-Y billboard.
	# Walk frames retain these upper-body pixels in the refined atlas.
	var clip := String(sprite.animation)
	var west := clip.ends_with("_west")
	var side := -1.0 if west else 1.0
	var hand_x := 9.0
	var hand_y := 35.0
	if clip.begins_with("walk_"):
		hand_y -= roundf(sin(float(sprite.frame) * PI / 4.0) * 2.0)
	elif clip.begins_with("hurt_") and sprite.frame < 2 and (west or clip.ends_with("_east")):
		hand_x -= 2.0
	var screen_right := Vector3(1.0, 0.0, -1.0).normalized()
	var toward_camera := Vector3(1.0, 0.0, 1.0).normalized()
	weapon.position = screen_right * side * hand_x * sprite.pixel_size + Vector3.UP * (sprite.position.y + (24.0 - hand_y) * sprite.pixel_size) + toward_camera * 0.06
	weapon.basis = Basis(toward_camera, side * deg_to_rad(18.0))

func locomotion_state(moved: bool, running: bool, crouched: bool) -> String:
	if crouched:
		return "crouch_walk" if moved else "crouch_idle"
	if not moved:
		return "idle"
	return "run" if running else "walk"

func _lateral_walk_cadence_scale() -> float:
	# The legacy lateral walk shifts a planted boot by three pixels per frame.
	# A modest 16 Hz cadence reduces slip without changing the physical speed.
	return 4.0 / 3.0 if is_player and actor_kind == "survivor" else 1.0

func _is_solo_campaign_player() -> bool:
	return false

func animate_actor(state: String, direction: Vector2, travel_speed: float = -1.0) -> void:
	if sprite == null:
		return
	var previous := str(sprite.animation)
	var previous_suffix := previous.get_slice("_", previous.get_slice_count("_") - 1)
	var previous_state := previous.trim_suffix("_" + previous_suffix)
	var axis := direction.normalized()
	var horizontal := absf(axis.x) > absf(axis.y)
	# Keep the last visual direction near diagonal boundaries during locomotion.
	# Attack and hurt still select the exact requested facing.
	if (GAIT_SPEEDS.has(state) or state in ["idle", "crouch_idle"]) and GAIT_SPEEDS.has(previous_state) and absf(absf(axis.x) - absf(axis.y)) < FACING_HYSTERESIS:
		horizontal = previous_suffix in ["east", "west"]
	var suffix: String
	if axis.is_zero_approx() and previous_suffix in ["east", "west", "north", "south"]:
		suffix = previous_suffix
	elif horizontal:
		suffix = "east" if axis.x > 0 else "west"
	else:
		suffix = "south" if axis.y >= 0 else "north"
	var clip := state + "_" + suffix
	if not sprite.sprite_frames.has_animation(clip):
		return
	# Cadence follows actual horizontal displacement, not requested input.
	# Other clips keep their authored timing, including melee and hit reactions.
	var cadence := _lateral_walk_cadence_scale() if state == "walk" and suffix in ["east", "west"] else 1.0
	sprite.speed_scale = clampf(travel_speed / float(GAIT_SPEEDS[state]) * cadence, 0.08, 2.5) if GAIT_SPEEDS.has(state) and travel_speed >= 0.0 else 1.0
	if previous == clip:
		return
	if previous_state == state and GAIT_SPEEDS.has(state) and _is_solo_campaign_player():
		# Keep the exact frame boundary when turning while playing backwards.
		if sprite.sprite_frames.get_frame_count(previous) == sprite.sprite_frames.get_frame_count(clip):
			var stride_frame := sprite.frame
			var stride_progress := sprite.frame_progress
			sprite.play(clip)
			sprite.set_frame_and_progress(stride_frame, stride_progress)
			return
	var preserve_stride := GAIT_SPEEDS.has(state) and GAIT_SPEEDS.has(previous_state)
	var phase := 0.0
	if preserve_stride:
		phase = (float(sprite.frame) + sprite.frame_progress) / float(sprite.sprite_frames.get_frame_count(previous))
	sprite.play(clip)
	if preserve_stride:
		var target_frame := phase * float(sprite.sprite_frames.get_frame_count(clip))
		sprite.set_frame_and_progress(floori(target_frame), fposmod(target_frame, 1.0))

func take_damage(amount: int) -> void:
	if not active:
		return
	health = maxi(0, health - amount)
	stun_time = 0.22
	if health <= 0:
		active = false

func _physics_process(delta: float) -> void:
	cooldown = maxf(0.0, cooldown - delta)
	stun_time = maxf(0.0, stun_time - delta)
	attack_time = maxf(0.0, attack_time - delta)
	if not active:
		velocity = Vector3.ZERO
		return
	var move := Input.get_vector("move_left", "move_right", "move_up", "move_down") if is_player else Vector2.ZERO
	if is_player:
		if Input.is_action_just_pressed("attack") and cooldown <= 0.0:
			cooldown = 0.48
			attack_time = 0.34
			attack_pending = true
		if attack_pending and attack_time <= 0.20:
			attack_pending = false
			var world := get_parent().get_parent()
			if world.has_method("player_attack"):
				world.player_attack(self, facing)
	if move.length() > 0.05:
		facing = move.normalized()
	var desired := Vector3.ZERO
	if is_player:
		desired = world_to_walk(move)
	elif is_instance_valid(get_parent().get_parent().player):
		var delta_to_player: Vector3 = get_parent().get_parent().player.global_position - global_position
		if Vector2(delta_to_player.x, delta_to_player.z).length() < 12.0 and Vector2(delta_to_player.x, delta_to_player.z).length() > 0.82:
			desired = Vector3(delta_to_player.x, 0.0, delta_to_player.z).normalized()
			facing = Vector2(desired.dot(Vector3(0.7071,0,-0.7071)), desired.dot(Vector3(0.7071,0,0.7071)))
		elif Vector2(delta_to_player.x, delta_to_player.z).length() <= 0.82 and cooldown <= 0.0:
			cooldown = 1.3
			get_parent().get_parent().enemy_attack(self)
	if stun_time > 0.0:
		desired = Vector3.ZERO
	velocity = desired * walk_speed
	var before := global_position
	move_and_slide()
	var travel_speed := Vector2(global_position.x - before.x, global_position.z - before.z).length() / maxf(delta, 0.000001)
	var state := "walk" if travel_speed > 0.12 else "idle"
	if attack_time > 0.0 and is_player:
		state = "attack"
	if stun_time > 0.0:
		state = "hurt"
	animate_actor(state, facing, travel_speed)
	if weapon != null:
		weapon.visible = attack_time <= 0.0

func world_to_walk(input_direction: Vector2) -> Vector3:
	if input_direction == Vector2.ZERO:
		return Vector3.ZERO
	var screen_right := Vector3(0.7071, 0.0, -0.7071)
	var screen_down := Vector3(0.7071, 0.0, 0.7071)
	var result := screen_right * input_direction.x + screen_down * input_direction.y
	return result.normalized()
