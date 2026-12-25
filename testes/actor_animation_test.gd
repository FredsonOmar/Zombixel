extends SceneTree

var errors: Array[String] = []
var game: Node2D

func _initialize() -> void:
	call_deferred("_run")

func expect(ok: bool, message: String) -> void:
	print(("PASS " if ok else "FAIL ") + message)
	if not ok:
		errors.append(message)

func frames(count: int) -> void:
	for i in range(count):
		await physics_frame

func _run() -> void:
	create_timer(15).timeout.connect(func(): push_error("ANIMATION TEST TIMEOUT"); quit(2))
	var scene: PackedScene = load("res://cenas/prototipos/urban_street.tscn")
	game = scene.instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	var visual: Node = game.player.sprite
	expect(visual is AnimatedSprite2D, "survivor uses actual frame animation, not a static sliding sprite")
	if not visual is AnimatedSprite2D:
		quit(1)
		return
	var actor := visual as AnimatedSprite2D
	expect(str(actor.animation) == "idle_south", "survivor starts in idle south")
	Input.action_press("move_right")
	await frames(8)
	expect(str(actor.animation) == "walk_east", "movement selects directional walk cycle")
	var first: int = actor.frame
	var texture_before: Texture2D = actor.sprite_frames.get_frame_texture(actor.animation,actor.frame)
	await frames(9)
	expect(actor.frame != first, "walking advances animation frames")
	var texture_after: Texture2D = actor.sprite_frames.get_frame_texture(actor.animation,actor.frame)
	expect(texture_before != texture_after, "walking swaps actual artwork")
	Input.action_release("move_right")
	await frames(3)
	expect(str(actor.animation) == "idle_east", "releasing movement returns to idle facing east")
	# Exercise the complete atlas cycle and interruption in all four directions.
	for spec in [["south","move_down",Vector2.DOWN],["north","move_up",Vector2.UP],["west","move_left",Vector2.LEFT],["east","move_right",Vector2.RIGHT]]:
		var name: String = spec[0]
		var action: String = spec[1]
		var direction: Vector2 = spec[2]
		game.player.position = Vector2(553,416)
		await frames(2)
		var start: Vector2 = game.player.position
		Input.action_press(action)
		await frames(2)
		expect(str(actor.animation) == "walk_"+name, name+" starts walking")
		var observed: Array[int] = []
		for tick in range(44):
			await frames(1)
			if not observed.has(actor.frame):
				observed.append(actor.frame)
		expect(observed.size() == 8, name+" visits all eight walk frames")
		expect((game.player.position-start).dot(direction)>30, name+" advances in the requested direction")
		Input.action_release(action)
		await frames(2)
		expect(str(actor.animation) == "idle_"+name, name+" interruption returns to directional idle")
		var stop: Vector2 = game.player.position
		await frames(8)
		expect(game.player.position.distance_to(stop)<0.1, name+" remains at rest")
	var enemy: CharacterBody2D = game.enemies[0]
	game.player.position = Vector2(550,470)
	enemy.position = Vector2(579,470)
	Input.action_press("attack")
	await frames(2)
	Input.action_release("attack")
	expect(str(actor.animation) == "attack_east", "attack selects a distinct directional body animation")
	expect(enemy.health == 50, "melee windup does not apply damage instantly")
	var weapon: Node2D = game.player.get_node_or_null("HeldCrowbar")
	expect(weapon != null, "survivor holds a visible swinging weapon")
	var angle_before: float = weapon.rotation if weapon != null else 0
	await frames(8)
	expect(enemy.health == 25, "melee impact applies damage during the swing")
	if weapon != null:
		expect(absf(weapon.rotation-angle_before)>0.2, "weapon sweeps through an arc instead of translating rigidly")
	await frames(16)
	expect(str(actor.animation) == "idle_east", "completed attack returns to idle")
	game.player.take_damage(10)
	await frames(2)
	expect(str(actor.animation) == "hurt_east", "receiving damage plays a recoil pose")
	expect(enemy.sprite is AnimatedSprite2D, "infected uses animated poses as well")
	print("ANIMATION RESULT ",JSON.stringify({"failed":errors}))
	quit(0 if errors.is_empty() else 1)
