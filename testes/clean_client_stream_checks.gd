extends SceneTree
## Actual client snapshot/streaming path must enforce compact world labels.
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)
func run() -> void:
	create_timer(50).timeout.connect(func(): push_error("CLEAN CLIENT STREAM TIMEOUT"); quit(1))
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 812
	root.add_child(game)
	game.set_physics_process(false)
	game.hud.set_details_visible(false)
	game.authoritative = false
	var position: Vector3 = game.campaign.layout.hospital.entrance
	var state: Dictionary = {"seed": game.campaign.layout.seed_value, "identity": game.local_identity, "minute": game.campaign.minute, "elapsed": game.campaign.elapsed_minutes, "ended": false, "session": game.session.to_dict(), "map": game.local_record().map.to_dict(), "magazine": game.combat.magazine, "position": position, "status": "active", "sleeping": false, "survivors": [], "infected": [], "shelter": {}, "bags": {}, "barricades": {}, "weapon_finds": []}
	state.personal_containers = {}
	state.generation_version = game.campaign.layout.generation_version
	for id: String in game.campaign.layout.containers:
		if game.campaign.layout.containers[id].position.distance_to(position) <= 180:
			state.personal_containers[id] = game.local_record().loot[id].duplicate(true)
	game._snapshot(state)
	var labels: Array[Node] = game.environment_stream.find_children("*", "Label3D", true, false)
	check(labels.size() > 0, "new client snapshot streams actual hospital signs and room-label source nodes")
	var hidden := true
	for label: Label3D in labels: hidden = hidden and label.modulate.a == 0
	check(hidden and not game.hud.details_visible, "client snapshot streaming immediately keeps new building and room debug text hidden without pressing F1")
	var distant_hint := false
	var hidden_hints := true
	for node: Node3D in game.container_nodes.values():
		if node.position.distance_to(game.player.position) >= 2.5:
			for label: Label3D in node.find_children("*", "Label3D", true, false):
				distant_hint = true
				hidden_hints = hidden_hints and label.modulate.a == 0
	check(distant_hint and hidden_hints, "client snapshot keeps distant container control hints suppressed while retaining nearby interactions")
	game.hud.set_details_visible(true)
	game._snapshot(state)
	var shown := true
	for label: Label3D in game.environment_stream.find_children("*", "Label3D", true, false): shown = shown and label.modulate.a == 1
	check(shown, "client snapshot respects explicitly enabled detail labels too")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
