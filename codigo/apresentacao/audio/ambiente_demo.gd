extends SceneTree
## Listening demo without loading the campaign or its 3D assets.
const Ambient = preload("res://codigo/apresentacao/audio/ambiente_campanha.gd")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.make_current()
	root.audio_listener_enable_3d = true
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
		var bodies := [{"rect": Rect2(12, -10, 10, 20)}] if phase[2] > 0 else []
		if audio.set_world_context(phase[1], bodies, phase[3]) != OK:
			push_error("Invalid demo context")
			quit(1)
			return
		await create_timer(35.0).timeout
	for child in audio.get_children():
		if child is AudioStreamPlayer or child is AudioStreamPlayer3D:
			child.stop()
	audio.queue_free()
	await process_frame
	OS.delay_msec(150)
	quit()
