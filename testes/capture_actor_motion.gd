extends SceneTree

var game: Node2D
var output := "C:/Users/Freds/AppData/Local/hermes/cache/scratch/actor-motion"

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	create_timer(20).timeout.connect(func(): push_error("CAPTURE TIMEOUT"); quit(2))
	DirAccess.make_dir_recursive_absolute(output)
	var scene: PackedScene = load("res://cenas/prototipos/urban_street.tscn")
	game = scene.instantiate()
	root.add_child(game)
	current_scene = game
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	# Fixed camera for comparing footfall and limb animation against world movement.
	var camera: Camera2D = root.get_camera_2d()
	camera.reparent(game)
	camera.global_position = Vector2(553,380)
	game.player.position = Vector2(540,425)
	for index in range(72):
		Input.action_release("move_right")
		Input.action_release("move_left")
		Input.action_release("move_up")
		Input.action_release("move_down")
		if index >= 6 and index < 24:
			Input.action_press("move_right")
		elif index >= 24 and index < 42:
			Input.action_press("move_left")
		elif index >= 42 and index < 50:
			Input.action_press("move_up")
		elif index >= 50 and index < 58:
			Input.action_press("move_down")
		if index == 60:
			Input.action_press("attack")
		elif index == 61:
			Input.action_release("attack")
		for tick in range(4):
			await physics_frame
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		var error := image.save_png(output.path_join("frame_%03d.png" % index))
		if error != OK:
			push_error("Capture failed: " + str(error))
			quit(1)
			return
	print("CAPTURED 72 actual runtime frames at ",output)
	quit(0)
