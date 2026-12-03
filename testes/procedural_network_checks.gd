extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func frames(count: int) -> void:
	for i in range(count): await process_frame

func spawn():
	var view := SubViewport.new()
	view.size = Vector2i(640, 360)
	view.own_world_3d = true
	root.add_child(view)
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	view.add_child(game)
	return game

func run() -> void:
	Engine.max_fps = 60
	create_timer(90).timeout.connect(func(): push_error("GENERATION NETWORK TIMEOUT"); quit(1))
	for version: int in [1, 2, 3, 4, 5, 6]:
		var host_game = spawn()
		var client_game = spawn()
		var fixture = load("res://codigo/sistema/campaign_state.gd").new()
		fixture.setup(17321, version)
		fixture.add_player(host_game.local_identity)
		var path: String = "res://output/validation/generation-v%d.json" % version
		check(fixture.save_to(path) == OK and host_game.load_campaign(path) == OK and host_game.campaign.layout.generation_version == version, "real playable host reloads saved generation v%d without replacing its geography" % version)
		host_game.campaign.minute = 601.0
		await frames(4)
		var port: int = 42000 + int(Time.get_ticks_msec() % 1000)
		check(host_game.network.host(port, "generation-fixture", "127.0.0.1") == OK, "loopback generation v%d host opens" % version)
		client_game.join_private("127.0.0.1", port, "generation-fixture")
		for i in range(240):
			await frames(1)
			if host_game.campaign.players.has(client_game.local_identity) and not client_game.authoritative and client_game.campaign.layout.generation_version == version:
				break
		await frames(8)
		check(host_game.campaign.players.has(client_game.local_identity) and not client_game.authoritative and client_game.campaign.layout.generation_version == version and var_to_str(host_game.campaign.layout.to_dict()) == var_to_str(client_game.campaign.layout.to_dict()), "real ENet client reconstructs identical host geometry for generation v%d" % version)
		check(client_game.environment_stream.layout == client_game.campaign.layout and not client_game.environment_stream.chunks.is_empty(), "client physics streaming uses the received world generation v%d" % version)
		check(absf(client_game.campaign.minute - host_game.campaign.minute) < 1.0, "client actually accepts live authority snapshots rather than coincidentally sharing default geometry v%d" % version)
		client_game.network.close_session()
		host_game.network.close_session()
		await frames(3)
		host_game.get_parent().queue_free()
		client_game.get_parent().queue_free()
		await frames(2)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
