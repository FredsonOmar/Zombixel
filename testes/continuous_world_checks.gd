extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func done() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(35).timeout.connect(func(): push_error("CONTINUOUS WORLD TIMEOUT"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	var start: Vector3 = game.player.position
	game.start_outing("industrial")
	check(game.player.position.distance_to(start) <= 1.5 and game.current_district() == "residential", "every departure uses the same shelter door instead of teleporting to a selected district")
	check(game.hud.destination_buttons.size() == 1, "shelter exposes one physical exit, not three fast-travel destinations")
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	var actor_id: int = game.player.get_instance_id()
	game.player.position = Vector3(-6, 0, 10)
	Input.action_press("move_right")
	Input.action_press("move_down")
	await frames(150)
	check(game.current_district() == "clinic", "production movement crosses into clinic continuously")
	await frames(130)
	Input.action_release("move_right")
	Input.action_release("move_down")
	await frames(2)
	check(game.current_district() == "industrial" and game.player.get_instance_id() == actor_id and current_scene == game, "industrial sector is reachable in the same scene with the same protagonist")
	game.player.position = game.BASE + Vector3(0, 0, 0.6)
	game.interact_nearest()
	check(game.is_home() and not game.finished, "continuous traversal can return to the shelter without an objective gate")
	done()
