extends CharacterBody2D

signal struck(amount: int, source: Vector2)
signal killed(at: Vector2)

const VISUAL = preload("res://codigo/jogador/pixel_actor.gd")
var target: CharacterBody2D
var health := 50
var cooldown := 0.0
var stun := 0.0
var active := true
var speed := 31.0
var direction := Vector2.DOWN
var sprite: AnimatedSprite2D
var strike_time := 0.0

func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	collision_layer = 4
	collision_mask = 1
	var collider := CollisionShape2D.new()
	var shape := CircleShape2D.new()
	shape.radius = 7
	collider.shape = shape
	add_child(collider)
	var shadow := Sprite2D.new()
	shadow.texture = preload("res://assets/actors/shadow.png")
	shadow.position.y = -1
	add_child(shadow)
	sprite = VISUAL.new()
	sprite.kind = "infected"
	add_child(sprite)
	assert(is_instance_valid(target), "Infected requires an assigned survivor target")

func _physics_process(delta: float) -> void:
	if not active:
		sprite.stop()
		return
	cooldown = maxf(0, cooldown - delta)
	stun = maxf(0, stun - delta)
	strike_time = maxf(0,strike_time-delta)
	var offset := target.global_position - global_position
	if stun > 0:
		velocity = velocity.move_toward(Vector2.ZERO, delta * 400)
	elif offset.length() < 18 and cooldown == 0:
		cooldown = 1.3
		strike_time = 0.3
		velocity = Vector2.ZERO
		struck.emit(10, global_position)
	elif offset.length() < 200 and offset.length() > 18:
		direction = offset.normalized()
		velocity = direction * speed
	else:
		velocity = Vector2.ZERO
	move_and_slide()
	var state := "walk" if get_real_velocity().length() > 3 else "idle"
	if strike_time > 0:
		state = "attack"
	if stun > 0:
		state = "hurt"
	sprite.pose(state,direction)
	sprite.speed_scale = 0.7 if state == "walk" else 1.0
	sprite.modulate = Color(1.7, 1.2, 0.9) if stun > 0.1 else Color.WHITE

func take_damage(amount: int, source: Vector2) -> void:
	if not active:
		return
	health -= amount
	stun = 0.25
	velocity = (global_position - source).normalized() * 145
	if health <= 0:
		active = false
		killed.emit(global_position)
		queue_free()
