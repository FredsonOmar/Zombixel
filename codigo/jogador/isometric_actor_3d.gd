extends CharacterBody3D

const ANIMATION_DATA_PATH := "res://assets/actors/animations.json"
const PIXEL_SIZE := 0.043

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
	sprite.sprite_frames = _load_frames()
	sprite.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	sprite.pixel_size = PIXEL_SIZE
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	sprite.shaded = false
	sprite.centered = true
	sprite.position.y = 0.61
	sprite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sprite)
	sprite.play("idle_south")

func _load_frames() -> SpriteFrames:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ANIMATION_DATA_PATH))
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
	weapon.position = Vector3(0.30, 0.48, 0.0)
	weapon.rotation.z = deg_to_rad(18)
	add_child(weapon)

func animate_actor(state: String, direction: Vector2) -> void:
	var suffix: String
	if absf(direction.x) > absf(direction.y):
		suffix = "east" if direction.x > 0 else "west"
	else:
		suffix = "south" if direction.y >= 0 else "north"
	var clip := state + "_" + suffix
	if sprite != null and sprite.sprite_frames.has_animation(clip) and sprite.animation != clip:
		sprite.play(clip)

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
	move_and_slide()
	var state := "walk" if desired.length() > 0.05 else "idle"
	if attack_time > 0.0 and is_player:
		state = "attack"
	if stun_time > 0.0:
		state = "hurt"
	animate_actor(state, facing)
	if weapon != null:
		weapon.visible = attack_time <= 0.0

func world_to_walk(input_direction: Vector2) -> Vector3:
	if input_direction == Vector2.ZERO:
		return Vector3.ZERO
	var screen_right := Vector3(0.7071, 0.0, -0.7071)
	var screen_down := Vector3(0.7071, 0.0, 0.7071)
	var result := screen_right * input_direction.x + screen_down * input_direction.y
	return result.normalized()
