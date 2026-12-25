extends Node2D

const SURVIVOR = preload("res://codigo/jogador/urban_survivor.gd")
const INFECTED = preload("res://codigo/inimigos/urban_infected.gd")
const LOOT = preload("res://codigo/combate/urban_loot.gd")
const HUD = preload("res://codigo/interface/urban_hud.gd")
const BASE := Vector2(963, 337)
const REQUIRED := 3
const REACH := 29.0

var actors: Node2D
var player: CharacterBody2D
var enemies: Array[CharacterBody2D] = []
var pickups: Array[Node2D] = []
var hud: CanvasLayer
var finished := false
var _interact_requested := false
var _restart_requested := false
var won := false
var blood: Array[Vector2] = []
var base_light: Polygon2D

func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var ground := Sprite2D.new()
	ground.texture = preload("res://assets/urban/street.png")
	ground.centered = false
	ground.z_index = -10
	add_child(ground)
	actors = Node2D.new()
	actors.name = "DepthSortedStreet"
	actors.y_sort_enabled = true
	add_child(actors)
	# Collision uses foot-plane coordinates, not entire visible facade/sprite.
	_wall(Vector2(576,157), Vector2(1152,316))
	_wall(Vector2(-8,550), Vector2(16,500))
	_wall(Vector2(1160,550), Vector2(16,500))
	_wall(Vector2(576,808), Vector2(1152,16))
	_prop("sedan_blue",Vector2(356,493),Vector2(103,27),Vector2(0,-13))
	_prop("sedan_rust",Vector2(732,558),Vector2(103,27),Vector2(0,-13))
	_prop("sedan_blue",Vector2(1020,690),Vector2(103,27),Vector2(0,-13))
	_prop("sedan_rust",Vector2(195,723),Vector2(103,27),Vector2(0,-13))
	_prop("tree",Vector2(274,371),Vector2(14,13),Vector2(0,-6))
	_prop("tree",Vector2(824,372),Vector2(14,13),Vector2(0,-6))
	_prop("bin",Vector2(662,330),Vector2(15,10),Vector2(0,-5))
	_prop("crate",Vector2(683,335),Vector2(20,11),Vector2(0,-5))
	_prop("bin",Vector2(1055,335),Vector2(15,10),Vector2(0,-5))
	for pos in [Vector2(445,515),Vector2(630,603),Vector2(910,607),Vector2(301,639)]:
		_prop("tire",pos,Vector2(17,10),Vector2(0,-5))
	player = SURVIVOR.new()
	player.position = Vector2(553,416)
	player.attack_requested.connect(_attack)
	player.defeated.connect(_defeated)
	actors.add_child(player)
	_spawn_loot("Enlatado","food",Vector2(609,442))
	_spawn_loot("Água","water",Vector2(425,386))
	_spawn_loot("Medicamento","medicine",Vector2(800,419))
	_spawn_loot("Enlatado","food",Vector2(598,668))
	_spawn_enemy(Vector2(735,427), 30)
	_spawn_enemy(Vector2(408,608), 28)
	_spawn_enemy(Vector2(895,657), 35)
	hud = HUD.new()
	add_child(hud)
	base_light = Polygon2D.new()
	base_light.position = BASE
	base_light.polygon = PackedVector2Array([Vector2(-14,-10),Vector2(14,-10),Vector2(24,20),Vector2(-24,20)])
	base_light.color = Color(0.7,0.67,0.4,0.12)
	base_light.z_index = -1
	add_child(base_light)
	_update_hud()

func _wall(at: Vector2, dimensions: Vector2) -> void:
	var body := StaticBody2D.new()
	body.position = at
	body.collision_layer = 1
	body.collision_mask = 0
	var collider := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = dimensions
	collider.shape = box
	body.add_child(collider)
	actors.add_child(body)

func _prop(asset: String, at: Vector2, dimensions: Vector2, offset: Vector2) -> void:
	var prop := StaticBody2D.new()
	prop.position = at
	prop.collision_layer = 1
	prop.collision_mask = 0
	var sprite := Sprite2D.new()
	var tex: Texture2D = load("res://assets/urban/" + asset + ".png")
	sprite.texture = tex
	sprite.centered = false
	sprite.position = Vector2(-tex.get_width()/2.0, -tex.get_height()+5)
	prop.add_child(sprite)
	var collider := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = dimensions
	collider.shape = shape
	collider.position = offset
	prop.add_child(collider)
	actors.add_child(prop)

func _spawn_loot(label: String, asset: String, at: Vector2) -> void:
	var loot: Node2D = LOOT.new()
	loot.item_name = label
	loot.texture_name = asset
	loot.position = at
	loot.collected.connect(_collected)
	pickups.append(loot)
	actors.add_child(loot)

func _spawn_enemy(at: Vector2, speed: float) -> void:
	var enemy: CharacterBody2D = INFECTED.new()
	enemy.position = at
	enemy.target = player
	enemy.speed = speed
	enemy.struck.connect(_enemy_struck)
	enemy.killed.connect(_enemy_killed.bind(enemy))
	enemies.append(enemy)
	actors.add_child(enemy)

func _physics_process(_delta: float) -> void:
	# Latch one discrete input until the next physics step.
	var interact_requested := _interact_requested
	var restart_requested := _restart_requested
	_interact_requested = false
	_restart_requested = false
	if finished:
		if restart_requested:
			get_tree().reload_current_scene()
		return
	if interact_requested:
		interact_nearest()
	_update_hud()

func nearest_loot() -> Node2D:
	var nearest: Node2D
	var distance := REACH
	for item in pickups:
		var next_distance := player.global_position.distance_to(item.global_position)
		if next_distance < distance:
			nearest = item
			distance = next_distance
	return nearest

func _update_hud() -> void:
	var near := nearest_loot()
	var prompt := ""
	for item in pickups:
		item.set_highlight(item == near)
	if player.global_position.distance_to(BASE) < REACH:
		prompt = "[F] Entrar no abrigo"
	elif near != null:
		prompt = "[F] Recolher " + str(near.item_name)
	hud.set_state(player.health, player.supplies, prompt)

func interact_nearest() -> void:
	if finished:
		return
	if player.global_position.distance_to(BASE) < REACH:
		if player.supplies >= REQUIRED:
			_finish(true)
		else:
			hud.show_notice("Ainda faltam %d suprimentos." % (REQUIRED-player.supplies))
		return
	var item := nearest_loot()
	if item != null:
		item.interact()

func _collected(item: Node2D) -> void:
	player.supplies += 1
	pickups.erase(item)
	hud.show_notice("+ " + str(item.item_name))
	_update_hud()

func _attack(origin: Vector2, direction: Vector2) -> void:
	if finished:
		return
	# Ray test prevents hitting through vehicles or building walls.
	for enemy in enemies.duplicate():
		var offset: Vector2 = enemy.global_position-origin
		if offset.length() > 42 or direction.dot(offset.normalized()) < 0.1:
			continue
		var ray := PhysicsRayQueryParameters2D.create(origin,enemy.global_position,1)
		if not get_world_2d().direct_space_state.intersect_ray(ray).is_empty():
			continue
		enemy.take_damage(25, origin)

func _enemy_struck(amount: int, source: Vector2) -> void:
	if not finished:
		player.take_damage(amount, source)

func _enemy_killed(at: Vector2, enemy: Node2D) -> void:
	enemies.erase(enemy)
	blood.append(at)
	var body := Sprite2D.new()
	var corpse := AtlasTexture.new()
	corpse.atlas = preload("res://assets/actors/infected_atlas.png")
	corpse.region = Rect2(80,576,40,48)
	body.texture = corpse
	body.position = at + Vector2(-8,-3)
	body.rotation = PI/2
	body.scale = Vector2(0.85,0.85)
	body.modulate = Color(0.5,0.45,0.4)
	body.z_index = -2
	add_child(body)
	queue_redraw()

func _draw() -> void:
	for at in blood:
		draw_rect(Rect2(at-Vector2(13,4),Vector2(26,7)),Color("#653b30"))
		draw_rect(Rect2(at-Vector2(7,7),Vector2(18,12)),Color("#653b30"))

func _defeated() -> void:
	_finish(false)

func _finish(success: bool) -> void:
	# The first terminal event owns the outcome, even if signals arrive in the same frame.
	if finished:
		return
	finished = true
	_interact_requested = false
	_restart_requested = false
	won = success
	player.controls_enabled = false
	player.attack_pending = false
	player.attack_time = 0.0
	player.velocity = Vector2.ZERO
	for enemy in enemies:
		enemy.active = false
		enemy.velocity = Vector2.ZERO
	for item in pickups:
		item.set_highlight(false)
	hud.set_state(player.health, player.supplies, "")
	hud.show_ending("VOCÊ CHEGOU AO ABRIGO" if success else "A RUA COBROU SEU PREÇO")

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact") and not finished:
		_interact_requested = true
	elif event.is_action_pressed("restart") and finished:
		_restart_requested = true
