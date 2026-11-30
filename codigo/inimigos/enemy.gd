extends CharacterBody2D

signal attacked_player(amount: int, position: Vector2)
signal removed(enemy: Node2D)

const WALK_SPEED := 62.0
const NOTICE_RANGE := 310.0
const STRIKE_RANGE := 28.0

var target: CharacterBody2D
var health := 45
var attack_timer := 0.0
var wobble := 0.0
var is_dead := false

func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	var shape := CircleShape2D.new()
	shape.radius = 13.0
	var collision := CollisionShape2D.new()
	collision.shape = shape
	add_child(collision)

func _physics_process(delta: float) -> void:
	if is_dead or not is_instance_valid(target):
		return
	attack_timer = maxf(0.0, attack_timer - delta)
	wobble += delta * 4.0
	var offset := target.global_position - global_position
	var distance := offset.length()
	if distance <= NOTICE_RANGE and distance > STRIKE_RANGE:
		velocity = offset.normalized() * WALK_SPEED
		move_and_slide()
	elif distance <= STRIKE_RANGE and attack_timer <= 0.0:
		attack_timer = 1.15
		attacked_player.emit(9, global_position)
	else:
		velocity = Vector2.ZERO
	queue_redraw()

func take_damage(amount: int) -> void:
	if is_dead:
		return
	health -= amount
	if health <= 0:
		is_dead = true
		removed.emit(self)
		queue_free()
	else:
		queue_redraw()

func _draw() -> void:
	draw_circle(Vector2(1, 13), 13.0, Color(0, 0, 0, 0.23))
	draw_circle(Vector2(sin(wobble) * 1.5, 0), 13.0, Color("#69775d"))
	draw_circle(Vector2(-4, -3), 2.0, Color("#e5c36c"))
	draw_circle(Vector2(4, -3), 2.0, Color("#e5c36c"))
	draw_line(Vector2(-4, 5), Vector2(5, 5), Color("#332d29"), 2.0)
	draw_arc(Vector2.ZERO, 19.0, -0.9, 0.9, 12, Color("#b56c53"), 2.0)
