extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func run() -> void:
	create_timer(100).timeout.connect(func(): quit(1))
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 1
	root.add_child(game)
	game.set_physics_process(false)
	var stream = game.environment_stream
	var layout = game.campaign.layout
	var rain = stream.rainfall
	var start: Vector3 = game.player.position
	var rx := 0.0
	for river: Dictionary in layout.water:
		if river.type == "river":
			rx = river.rect.get_center().x
	check(rx > 0, "river seed")
	for minute: float in [119, 127.5, 150, 172.5, 180, 510, 1230]:
		game.campaign.elapsed_minutes = minute
		game._update_grass_contact(0.1)
		var expected := 0.5 if minute in [127.5,172.5] else (1.0 if minute in [150.0,1230.0] else 0.0)
		check(is_equal_approx(game.precipitation(),expected) and is_equal_approx(stream.water_fx.rain, expected) and rain.visible == (expected > 0.0) and (expected == 0.0 or is_equal_approx(rain.material.get_shader_parameter("amount"), expected)), "clock water rain %s" % minute)
	var hospital: Vector3 = layout.hospital.position
	for at: Vector3 in [hospital,Vector3(rx,0,1536),start,Vector3(rx,0,1536)]:
		game.player.position = at
		game.campaign.players[game.local_identity].position = at
		game.refresh_stream(true)
		if at.z == 1536:
			stream.refresh(Vector3(rx,0,1472),true)
		game._update_grass_contact(0.25)
		await physics_frame
		await physics_frame
		check(rain.visible and is_equal_approx(stream.water_fx.rain,1.0) and rain.position.distance_to(at) < 44.0,"rain follows %s" % at)
		if at == hospital:
			check(rain.covered(Vector2(at.x,at.z)),"hospital sheltered")
			var sheltered := true
			for i in rain.multimesh.visible_instance_count:
				var point: Vector3 = rain.position + rain.multimesh.get_instance_transform(i).origin
				sheltered = sheltered and not rain.covered(Vector2(point.x,point.z))
			check(sheltered,"no rain column inside roofs")
		if at.z != 1536: continue
		# The northern sample is outside the 3x3 neighbourhood at z=1536.
		# Move one metre across the seam to keep both sides resident.
		game.player.position = at - Vector3.BACK
		game.local_record().position = game.player.position
		game.refresh_stream()
		await physics_frame
		await physics_frame
		for offset: Vector2 in [Vector2(-28.1,0),Vector2(-25.4,0),Vector2(2.1,0),Vector2(18.1,-11.5),Vector2(4.1,-50),Vector2(-0.1,-128.1),Vector2(0.1,-127.9),Vector2(28.1,0)]:
			var point := at + Vector3(offset.x,0,offset.y)
			var xz := Vector2(point.x,point.z)
			var ray := PhysicsRayQueryParameters3D.create(point - Vector3.UP*0.04,point - Vector3.UP*5,1)
			if absf(offset.x) > 28 or offset.y == 0.0: ray.from = point + Vector3.UP*0.5
			var hit: Dictionary = stream.get_world_3d().direct_space_state.intersect_ray(ray)
			var measured: float = hit.position.y if not hit.is_empty() else -99.0
			print("BED ",xz," ",measured)
			check(absf(measured-layout.height_at(xz)) < 0.015,"physical depth %s" % offset)
		game.player.position = at
		game.local_record().position = at
		game.player.position.y = -0.3
		game.player.velocity = Vector3.RIGHT * 4
		var cursor: int = stream.water_fx.cursor
		game._update_grass_contact(0.5)
		check(cursor != stream.water_fx.cursor,"wet feet in ford")
	check(is_equal_approx(layout.river_depth_at(Vector2(rx,1536)),0.3225) and is_equal_approx(layout.river_depth_at(Vector2(rx,1408)),2.4225),"ford and deep reach")
	check(layout.height_at(Vector2(rx,0)) == 0 and layout.river_depth_at(Vector2(rx,0)) > 2.0, "deck over deep water")
	game.water_rain = 0.0
	game._update_grass_contact(0.1)
	check(not rain.visible and stream.water_fx.rain == 0,"clear override")
	game.queue_free()
	await process_frame
	print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
