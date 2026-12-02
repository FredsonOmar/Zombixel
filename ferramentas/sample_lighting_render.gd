extends SceneTree
## Short rendered sample, not a full-world performance guarantee.
var label: String = "render-sample"

func _initialize() -> void:
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--label="): label = argument.trim_prefix("--label=")
	call_deferred("_run")

func _run() -> void:
	create_timer(50).timeout.connect(func(): push_error("LIGHTING RENDER SAMPLE TIMEOUT"); quit(1))
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	var game = load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	current_scene = game
	await physics_frame
	game.player.controlled_locally = false
	game.player.network_input = {}
	game.player.position = game.campaign.layout.hospital.entrance + Vector3(0, 0.1, 5)
	game.campaign.set_position(game.local_identity, game.player.position)
	game.campaign.minute = 840.0
	game.refresh_stream(true)
	var warmup: int = Time.get_ticks_msec()
	while Time.get_ticks_msec() - warmup < 2500:
		await process_frame
	var start: int = Time.get_ticks_usec()
	var drawn: int = Engine.get_frames_drawn()
	var processed: int = Engine.get_process_frames()
	while Time.get_ticks_usec() - start < 8000000:
		await process_frame
	var elapsed: float = (Time.get_ticks_usec() - start) / 1000000.0
	var report: Dictionary = {"label": label, "seconds": elapsed, "drawn_frames": Engine.get_frames_drawn() - drawn,
		"process_frames": Engine.get_process_frames() - processed,
		"drawn_fps": (Engine.get_frames_drawn() - drawn) / elapsed,
		"mean_drawn_frame_ms": elapsed * 1000.0 / maxf(1.0, Engine.get_frames_drawn() - drawn),
		"renderer": RenderingServer.get_current_rendering_method(),
		"gpu": RenderingServer.get_video_adapter_name(), "viewport": str(root.get_texture().get_size()),
		"minute": game.campaign.minute, "player": str(game.player.position),
		"sun_shadow_mode": game.get_node("LateAfternoonSun").directional_shadow_mode,
		"lighting": "daylight with actual clock advancing, Forward+, 4xMSAA, soft sun shadows, SSAO, SSIL",
		"limits": "eight-second standing sample outside actual streamed hospital; live simulation; no fixed-fps, forced draws or screenshot writes during measurement; not all-world/action FPS"}
	print("LIGHTING RENDER SAMPLE ", JSON.stringify(report))
	var file := FileAccess.open("res://output/validation/lighting/" + label + ".json", FileAccess.WRITE)
	if file == null:
		push_error("LIGHTING SAMPLE REPORT FAILED")
		quit(1)
		return
	file.store_string(JSON.stringify(report, "\t"))
	file.close()
	quit(0)
