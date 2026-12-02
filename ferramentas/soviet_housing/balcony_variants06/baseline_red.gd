extends SceneTree
## Expected RED: predecessor inspection cannot generate balcony variants.
func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var packed := load("res://inspection.tscn") as PackedScene
	var instance := packed.instantiate()
	root.add_child(instance)
	await process_frame
	if not instance.has_method("generate"):
		print("EXPECTED_RED: predecessor has no seeded balcony generator")
		quit(1)
	else:
		push_error("Unexpected baseline already has generation")
		quit(2)
