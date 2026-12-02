extends SceneTree
## Native bank portal input, physics, completion and reset checks.
## Protocol: RESULT JSON is emitted by bank_portal_acceptance.gd.
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	create_timer(150.0).timeout.connect(func(): push_error("BANK PORTAL TIMEOUT"); quit(1))
	root.size = Vector2i(1280, 800)
	var game = load("res://cenas/prototipos/bank_portal_demo.tscn").instantiate()
	root.add_child(game)
	await process_frame
	var checker = load("res://codigo/prototipos/banco/bank_portal_acceptance.gd").new()
	await checker.run(game)
