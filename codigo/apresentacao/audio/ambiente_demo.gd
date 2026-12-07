extends SceneTree
## Listening demo without loading the campaign or its 3D assets.
const Ambient = preload("res://codigo/apresentacao/audio/ambiente_campanha.gd")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var audio := Ambient.new()
	root.add_child(audio)
	var phases := [
		["Floresta / dia", Vector3(1, 0, 0), 0.0, false],
		["Campo / perto da agua", Vector3(0, 1, 0), 1.0, false],
		["Floresta / noite", Vector3(1, 0, 0), 0.0, true],
		["Cidade / noite", Vector3(0, 0, 1), 0.0, true],
	]
	for phase in phases:
		print("AMBIENTE: ", phase[0], " (35 s)")
		if audio.set_context(phase[1], phase[2], phase[3]) != OK:
			push_error("Invalid demo context")
			quit(1)
			return
		await create_timer(35.0).timeout
	for child in audio.get_children():
		child.stop()
	audio.queue_free()
	await process_frame
	OS.delay_msec(150)
	quit()
