extends "res://testes/campaign_infected_combat_checks.gd"

const STEP := 1.0 / 60.0

func run() -> void:
	for scenario in ["clear", "cover", "switch"]:
		world = TestWorld.new()
		root.add_child(world)
		box_at(Vector3(0, -0.5, 0), Vector3(10, 1, 10))
		actors = Node3D.new()
		world.add_child(actors)
		var original := survivor(Vector3(0, 0.05, 0.9))
		world.player = original
		await spawn("runner")
		infected.set_physics_process(false)
		for tick in 60:
			if infected.attack_time - STEP <= 0.12:
				break
			infected._physics_process(STEP)
			await physics_frame
		check(infected.attack_pending and infected.attack_target == original and infected.attack_time > 0.12 and infected.attack_time - STEP <= 0.12 and world.hits == 0, scenario + " committed before impact")
		var wall: StaticBody3D
		if scenario == "cover":
			wall = box_at(Vector3(0, 1, 0.45), Vector3(2, 2, 0.08))
		elif scenario == "switch":
			original.position.x = 2.0
			world.player = survivor(Vector3(0, 0.05, 0.9))
		await physics_frame
		check(infected.can_see_player() == (scenario != "cover"), scenario + " visibility on impact")
		infected._physics_process(STEP)
		var expected := 1 if scenario == "clear" else 0
		check(not infected.attack_pending and world.hits == expected, scenario + " single impact decision")
		if wall != null:
			wall.queue_free()
		world.player = original
		original.position.x = 0
		await physics_frame
		for tick in 5:
			infected._physics_process(STEP)
			await physics_frame
		check(infected.can_see_player() and world.hits == expected and not infected.attack_pending, scenario + " no replay after visibility returns")
		world.queue_free()
		await process_frame
		await physics_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
