extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, description: String) -> void:
	print(("PASS " if value else "FAIL ") + description)
	if value:
		passed.append(description)
	else:
		failed.append(description)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	await frames(2)
	key(code, false)
	await frames(2)

func _run() -> void:
	create_timer(30).timeout.connect(func(): push_error("ISOMETRIC TEST TIMEOUT"); quit(2))
	var packed := load("res://cenas/prototipos/isometric_3d.tscn") as PackedScene
	game = packed.instantiate()
	root.add_child(game)
	current_scene = game
	await frames(5)
	check(game.player is CharacterBody3D, "new scene runs player as a 3D physics actor")
	check(game.enemies.size() == 3, "new scene spawns the infected group")
	check(game.camera.projection == Camera3D.PROJECTION_ORTHOGONAL, "game camera uses orthographic isometric projection")
	check(game.player.sprite is AnimatedSprite3D, "pixel-art survivor is animated inside the 3D world")
	check(game.find_child("AbandonedStore", true, false) != null, "scene builds a layered 3D environment")
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	var sprite: AnimatedSprite3D = game.player.sprite
	var atlas_data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/actors/animations.json"))
	var pivot_height := (float(atlas_data["pivot"][1]) - float(atlas_data["size"][1]) * 0.5) * sprite.pixel_size
	check(is_equal_approx(sprite.position.y, pivot_height), "survivor atlas foot pivot aligns with the body origin")
	check(is_equal_approx(game.enemies[0].sprite.position.y, 0.61), "infected retains legacy billboard height")
	check(is_equal_approx(game.player.get_node("GroundingShadow").position.y, 0.035), "ground shadow placement remains unchanged")
	var asphalt: MeshInstance3D = game.get_node("WeatheredAsphalt")
	var floor_shape: CollisionShape3D = game.get_node("GroundCollision").get_child(0)
	var floor_box := floor_shape.shape as BoxShape3D
	var collision_top := floor_shape.global_position.y + floor_box.size.y * 0.5
	check(is_equal_approx(collision_top, 0.005), "physical floor elevation remains unchanged")
	check(is_equal_approx(asphalt.global_position.y, collision_top), "asphalt visual plane matches collision surface")
	check(absf(game.player.global_position.y - collision_top) < 0.015, "settled survivor body remains on the physical floor")
	check(absf(game.player.global_position.y + sprite.position.y - pivot_height - asphalt.global_position.y) < 0.015, "survivor authored foot pivot meets visible asphalt")
	var weapon: MeshInstance3D = game.player.weapon
	var screen_right := Vector3(1, 0, -1).normalized()
	var toward_camera := Vector3(1, 0, 1).normalized()
	for direction in ["south", "east", "north", "west"]:
		var side := -1.0 if direction == "west" else 1.0
		sprite.play("walk_" + direction)
		for i in range(8):
			sprite.set_frame_and_progress(i, 0.0)
			var hand_y := 35.0 - roundf(sin(float(i) * PI / 4.0) * 2.0)
			var expected := screen_right * side * 9.0 * sprite.pixel_size + Vector3.UP * (44.0 - hand_y) * sprite.pixel_size + toward_camera * 0.06
			check(weapon.position.distance_to(expected) < 0.001, "%s frame %d keeps crowbar at authored hand" % [direction, i])
		sprite.play("idle_" + direction)
		check(is_equal_approx(weapon.position.y, 9.0 * sprite.pixel_size), direction + " idle restores resting grip")
	for direction in ["east", "west"]:
		var side := -1.0 if direction == "west" else 1.0
		sprite.play("hurt_" + direction)
		for i in range(3):
			sprite.set_frame_and_progress(i, 0.0)
			var expected_x := side * (7.0 if i < 2 else 9.0) * sprite.pixel_size
			check(is_equal_approx(weapon.position.dot(screen_right), expected_x), direction + " hurt grip follows recoil " + str(i))
		check(weapon.basis.y.dot(screen_right) * side < 0.0, direction + " weapon tilt mirrors direction")
	check(weapon.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "weapon does not cast detached shadow from billboard")
	game.player.animate_actor("idle", Vector2.DOWN)
	var start: Vector3 = game.player.global_position
	key(KEY_D, true)
	await frames(24)
	check(game.player.global_position.distance_to(start) > 0.8, "WASD moves the 3D survivor with collision physics")
	check(sprite.animation == "walk_east", "pixel sprite selects directional walking animation while moving")
	key(KEY_D, false)
	await frames(2)
	Input.action_press("move_right")
	await frames(12)
	Input.action_release("move_right")
	await frames(2)
	check(String(sprite.animation).begins_with("idle"), "releasing movement returns sprite to idle")
	for _i in range(3):
		var item: Node3D = game.pickups[0]
		game.player.global_position = item.global_position + Vector3(0.0, 0.0, 0.55)
		await frames(2)
		await tap(KEY_F)
	check(game.player.supplies == 3 and game.pickups.size() == 1, "F collects three supplies exactly once")
	var enemy: CharacterBody3D = game.enemies[0]
	game.player.facing = Vector2.DOWN
	enemy.global_position = game.player.global_position + Vector3(0.7778,0,0.7778)
	await frames(2)
	await tap(KEY_SPACE)
	check(not weapon.visible, "weapon remains hidden during attack")
	await frames(14)
	check(enemy.health == 25, "melee impact damages the infected in facing direction")
	await frames(20)
	check(weapon.visible, "weapon returns after attack")
	await tap(KEY_SPACE)
	await frames(15)
	check(game.enemies.size() == 2, "second melee hit removes infected")
	game.player.global_position = game.BASE
	await frames(2)
	await tap(KEY_F)
	check(game.finished and game.won, "delivering three supplies completes the expedition")
	await tap(KEY_R)
	await frames(5)
	var fresh = current_scene
	check(fresh != game and fresh.player.health == 100 and fresh.player.supplies == 0 and fresh.enemies.size() == 3, "R restarts a clean 3D expedition")
	print("RESULT ", JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
