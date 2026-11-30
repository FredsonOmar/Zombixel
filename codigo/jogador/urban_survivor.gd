extends CharacterBody2D

signal health_changed(value: int)
signal attack_requested(origin: Vector2, direction: Vector2)
signal defeated

const SPEED := 106.0
const VISUAL = preload("res://codigo/jogador/pixel_actor.gd")
var health := 100
var supplies := 0
var facing := Vector2.DOWN
var controls_enabled := true
var cooldown := 0.0
var immunity := 0.0
var sprite: AnimatedSprite2D
var attack_time := 0.0
var attack_pending := false
var hurt_time := 0.0
var weapon: Sprite2D

func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	collision_layer = 2
	collision_mask = 1
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 7
	shape.shape = circle
	add_child(shape)
	var shadow := Sprite2D.new()
	shadow.texture = preload("res://assets/actors/shadow.png")
	shadow.position.y = -1
	add_child(shadow)
	sprite = VISUAL.new()
	add_child(sprite)
	weapon = Sprite2D.new()
	weapon.name = "HeldCrowbar"
	weapon.texture = preload("res://assets/actors/crowbar.png")
	weapon.centered = false
	weapon.offset = Vector2(-4,-25)
	add_child(weapon)
	var camera := Camera2D.new()
	camera.position = Vector2(0, -36)
	camera.position_smoothing_enabled = false
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = 1152
	camera.limit_bottom = 800
	add_child(camera)
	camera.make_current()

func _physics_process(delta: float) -> void:
	cooldown = maxf(0, cooldown - delta)
	immunity = maxf(0, immunity - delta)
	attack_time = maxf(0, attack_time - delta)
	hurt_time = maxf(0,hurt_time-delta)
	var direction := Input.get_vector("move_left", "move_right", "move_up", "move_down") if controls_enabled else Vector2.ZERO
	if direction != Vector2.ZERO and attack_time == 0:
		facing = direction
	if controls_enabled and Input.is_action_just_pressed("attack") and cooldown <= 0:
		cooldown = 0.45
		attack_time = 0.32
		attack_pending = true
	if attack_pending and attack_time <= 0.20:
		attack_pending = false
		attack_requested.emit(global_position,facing)
	velocity = direction * SPEED * (0.65 if attack_time > 0 else 1.0)
	move_and_slide()
	var state := "walk" if get_real_velocity().length() > 4 else "idle"
	if attack_time > 0:
		state = "attack"
	if hurt_time > 0:
		state = "hurt"
	sprite.pose(state,facing)
	sprite.modulate = Color(1.6, 0.7, 0.65) if immunity > 0.5 else Color.WHITE
	weapon.position = Vector2(8 if facing.x >= 0 else -8,-17)
	weapon.z_index = -1 if facing.y < -0.5 else 1
	if attack_time > 0:
		var progress := 1.0-attack_time/0.32
		weapon.rotation = facing.angle()+PI/2+lerpf(-1.4,1.2,ease(progress,0.55))
	else:
		weapon.rotation = facing.angle()+PI/2+0.65

func take_damage(amount: int, source: Vector2 = Vector2.ZERO) -> void:
	if not controls_enabled or immunity > 0:
		return
	health = maxi(0, health - amount)
	immunity = 0.7
	hurt_time = 0.18
	attack_pending = false
	attack_time = 0
	if source != Vector2.ZERO:
		velocity = (global_position - source).normalized() * 100
		move_and_slide()
	health_changed.emit(health)
	if health == 0:
		controls_enabled = false
		defeated.emit()


