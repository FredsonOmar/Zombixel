extends SceneTree

const Steps = preload("res://codigo/apresentacao/audio/passos_campanha.gd")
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
	game.seed_override = 12
	root.add_child(game)
	game.set_physics_process(false)
	game.set_process(false)
	var actor: CharacterBody3D = game.player
	actor.set_physics_process(false)
	var layout = game.campaign.layout
	var stream = game.environment_stream
	var fx = stream.water_fx
	var river := Rect2()
	for body: Dictionary in layout.water:
		if body.type == "river":
			river = body.rect
	check(river.has_area(), "river present")
	var center := Vector2(river.get_center().x, layout.FORD_Z)
	actor.position = Vector3(center.x, 0.1, center.y)
	game.local_record().position = actor.position
	game.refresh_stream(true)
	await physics_frame
	await physics_frame
	var matched := true
	var hits := 0
	for side: float in [-1.0, 1.0]:
		for row in 31:
			var z := center.y - 7.5 + row * 0.5
			var edge: float = center.x + side * (river.size.x * 0.5 - layout.ford_inset(z, side < 0.0))
			for delta: float in [-0.12, 0.12]:
				var point := Vector2(edge + side * delta, z)
				var wet := delta < 0.0
				var foot := Vector3(point.x, layout.height_at(point), point.y)
				var cursor: int = fx.cursor
				var samples: Array[Dictionary] = [{"foot":foot,"velocity":Vector3.RIGHT * 3.0}]
				fx.advance(0.5, samples, layout, 0.0, 0.0)
				var ray := PhysicsRayQueryParameters3D.create(foot + Vector3.UP * 0.6, foot - Vector3.UP, 1)
				ray.exclude = [actor.get_rid()]
				var hit: Dictionary = actor.get_world_3d().direct_space_state.intersect_ray(ray)
				if hit.is_empty() or absf(hit.position.y - foot.y) > 0.015:
					matched = false
				if wet != (layout.river_depth_at(point) > 0.0) or wet != (Steps.surface_at(point, layout) == "agua") or wet != (fx.cursor != cursor):
					print("MISMATCH ",point," wet ",wet)
					matched = false
				hits += 1
	check(matched and hits == 124, "124 shoreline samples agree on support, depth, footsteps and splashes")
	for item: Dictionary in layout.crossings:
		if item.type == "bridge":
			var at: Vector2 = item.rect.get_center()
			check(Steps.surface_at(at, layout) == "concreto" and layout.river_depth_at(at) > 2.0, str(item.id))
	# Move the campaign body through both lips. Keep its own collision mask and floor snap.
	for direction: float in [1.0, -1.0]:
		var z := center.y + 2.0 * direction
		actor.position = Vector3(center.x - 31.0 * direction, 0.08, z)
		var lowest := 0.0
		var travelled := 0.0
		for tick in 740:
			await physics_frame
			actor.velocity = Vector3(direction * 6.0, -3.0, 0.0)
			actor.move_and_slide()
			lowest = minf(lowest, actor.position.y)
			travelled = (actor.position.x - center.x) * direction + 31.0
			if travelled >= 62.0:
				break
		print("BODY ", direction, " distance ", travelled, " lowest ", lowest, " exit ", actor.position)
		check(travelled >= 62.0 and lowest < -0.26 and lowest > -0.34 and absf(actor.position.y) < 0.03, "physical crossing " + str(direction))
		stream.refresh(actor.position, true)
		await physics_frame
		await physics_frame
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
