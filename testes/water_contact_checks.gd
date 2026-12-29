extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ")+label)
func run() -> void:
	create_timer(60).timeout.connect(func(): quit(1))
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 1
	root.add_child(game)
	game.set_physics_process(false)
	var fx = game.environment_stream.water_fx
	var start: Vector3 = game.player.position
	var water_at := Vector3.ZERO
	var bridge := Vector3.ZERO
	for item in game.campaign.layout.crossings:
		var point: Vector2 = item.rect.get_center()
		if item.type == "shallow":
			water_at = Vector3(point.x,0,point.y)
		elif item.type == "bridge":
			bridge = Vector3(point.x,0,point.y)
	check(water_at != Vector3.ZERO and bridge != Vector3.ZERO,"crossings")
	game.player.position = water_at
	game.campaign.players[game.local_identity].position = water_at
	game.refresh_stream(true)
	game.player.velocity = Vector3.ZERO
	game._update_grass_contact(0.3)
	check(fx.cursor == 0,"idle")
	game.player.velocity = Vector3.RIGHT*4
	game.water_rain = 0.72
	game._update_grass_contact(0.3)
	check(fx.cursor == 1 and fx.drops.size()==32,"moving")
	var first_id: int = game.environment_stream.chunks[game.campaign.layout.chunk_key(Vector2(water_at.x,water_at.z))].get_instance_id()
	check(game.environment_stream.find_child("WaterSurface",true,false)!=null,"river loaded")
	check(is_equal_approx(fx.rain,0.72),"rain override")
	game.player.position = bridge
	game.campaign.players[game.local_identity].position = bridge
	game.refresh_stream(true)
	game._update_grass_contact(0.45)
	check(fx.cursor == 1,"dry bridge")
	game.player.position = start
	game.campaign.players[game.local_identity].position = start
	game.refresh_stream(true)
	game._update_grass_contact(2.0)
	check(fx.waves[0].w==0,"decay")
	game.player.position = water_at
	game.campaign.players[game.local_identity].position = water_at
	game.refresh_stream(true)
	game.player.velocity = Vector3.RIGHT*4
	game._update_grass_contact(0.3)
	check(fx.cursor == 2,"return")
	check(game.environment_stream.chunks[game.campaign.layout.chunk_key(Vector2(water_at.x,water_at.z))].get_instance_id()!=first_id,"river reloaded")
	game.queue_free()
	await process_frame
	print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
