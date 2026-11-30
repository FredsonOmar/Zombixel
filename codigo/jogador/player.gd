extends CharacterBody2D

signal health_changed(value: int)
signal attack_requested(origin: Vector2, direction: Vector2)
signal defeated

const WALK_SPEED := 190.0
const ATTACK_COOLDOWN := 0.48

var health := 100
var supplies := 0
var facing := Vector2.DOWN
var attack_cooldown := 0.0
var controls_enabled := true
var hit_flash := 0.0

func _ready() -> void:
	collision_layer = 1
	collision_mask = 3
	var shape := CircleShape2D.new()
	shape.radius = 12.0
	var collision := CollisionShape2D.new()
	collision.shape = shape
	add_child(collision)
	var camera := Camera2D.new()
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 7.0
	camera.zoom = Vector2(1.0, 1.0)
	add_child(camera)
	camera.make_current()
	queue_redraw()

func _physics_process(delta: float) -> void:
	attack_cooldown = maxf(0.0, attack_cooldown - delta)
	hit_flash = maxf(0.0, hit_flash - delta)
	if not controls_enabled:
		velocity = Vector2.ZERO
		return
	var direction := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if direction.length_squared() > 0.01:
		facing = direction.normalized()
	velocity = direction * WALK_SPEED
	move_and_slide()
	queue_redraw()

func _unhandled_input(event: InputEvent) -> void:
	if not controls_enabled:
		return
	if event.is_action_pressed("attack") and not event.is_echo() and attack_cooldown <= 0.0:
		attack_cooldown = ATTACK_COOLDOWN
		attack_requested.emit(global_position, facing)
		queue_redraw()

func take_damage(amount: int, _source: Vector2 = Vector2.ZERO) -> void:
	if not controls_enabled or amount <= 0:
		return
	health = maxi(0, health - amount)
	hit_flash = 0.22
	health_changed.emit(health)
	queue_redraw()
	if health == 0:
		controls_enabled = false
		defeated.emit()

func add_supply(_resource_name: String) -> void:
	supplies += 1

func _draw() -> void:
	var coat := Color("#bd7048") if hit_flash <= 0.0 else Color("#f2c7a4")
	draw_circle(Vector2(1, 13), 12.0, Color(0, 0, 0, 0.24))
	draw_rect(Rect2(-11, -7, 22, 22), Color("#354842"), true)
	draw_rect(Rect2(-8, -4, 16, 16), coat, true)
	draw_rect(Rect2(-10, -2, 5, 12), Color("#dfb85d"), true)
	draw_circle(Vector2(0, -11), 8.5, Color("#d8b189"))
	draw_arc(Vector2.ZERO, 23.0, facing.angle() - 0.32, facing.angle() + 0.32, 16, Color(1, 0.85, 0.56, 0.75), 2.0)
