extends SceneTree
## Real campaign actors in a small physics world, with controllable sensory inputs.
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
var passed: Array[String] = []
var failed: Array[String] = []
var world: Node3D
var infected: CharacterBody3D

class TestWorld extends Node3D:
	var session = preload("res://codigo/sistema/full_session.gd").new()
	var combat: RefCounted = null
	var player: CharacterBody3D
	var authoritative := true
	var sight := 8.0
	func simulation_paused() -> bool: return false
	func sight_range(_kind: String) -> float: return sight
	func target_crouched() -> bool: return false

func _initialize() -> void: call_deferred("run")

func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	if ok: passed.append(label)
	else: failed.append(label)

func frames(count: int) -> void:
	for _i in range(count): await physics_frame

func box_at(pos: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.position = pos
	body.add_child(collision)
	world.add_child(body)
	return body

func run() -> void:
	create_timer(60).timeout.connect(func(): push_error("INFECTED MEMORY TIMEOUT"); quit(1))
	world = TestWorld.new()
	root.add_child(world)
	box_at(Vector3(0, -0.5, 0), Vector3(100, 1, 100))
	var actors := Node3D.new()
	world.add_child(actors)
	world.player = Actor.new()
	world.player.position = Vector3(0, 0.05, 5)
	actors.add_child(world.player)
	world.player.set_physics_process(false)
	infected = Actor.new()
	infected.is_player = false
	infected.actor_kind = "infected"
	actors.add_child(infected)
	await frames(5)
	check(infected.alert_state == "chase", "visible survivor starts pursuit")
	var seen: Vector3 = infected.investigation_target
	var wall := box_at(Vector3(0, 1, 3), Vector3(8, 2, 0.3))
	await frames(5)
	check(infected.alert_state == "investigate", "wall breaks visual pursuit")
	world.player.position = Vector3(2, 0.05, 7)
	await frames(10)
	check(infected.investigation_target.is_equal_approx(seen), "hidden movement never updates last sighting")
	wall.queue_free()
	await frames(5)
	check(infected.alert_state == "chase" and infected.investigation_target.is_equal_approx(world.player.position), "reacquisition updates memory")
	world.player.position = Vector3(40, 0.05, 40)
	await frames(5)
	check(infected.alert_state == "investigate" and infected.memory_time > 6.0, "lost sight gets travel budget rather than four-second cutoff")
	infected.hear_noise(Vector3(3, 0, 0), 20.0)
	var sound: Vector3 = infected.investigation_target
	infected.hear_noise(infected.global_position + Vector3(0.5, 0, 0), 1.0)
	check(infected.investigation_target == sound, "weak sound does not replace stronger investigation")
	infected.hear_noise(Vector3(-2, 0, 0), 35.0)
	check(infected.investigation_target == Vector3(-2, 0, 0), "stronger audible sound redirects investigation")
	await frames(260)
	check(infected.investigation_arrived and infected.alert_state == "investigate", "infected physically reaches new sound and searches")
	var heading: Vector3 = infected.aim_direction
	await frames(50)
	check(not infected.aim_direction.is_equal_approx(heading), "search visibly changes facing")
	await frames(400)
	check(infected.alert_state == "idle", "bounded search expires")
	infected.hear_noise(Vector3(1, 0, 0), 15.0)
	check(infected.alert_state == "investigate" and not infected.investigation_arrived, "new stimulus restarts investigation")
	world.authoritative = false
	var target: Vector3 = infected.investigation_target
	var pos: Vector3 = infected.global_position
	infected.hear_noise(Vector3(0, 0, 8), 50.0)
	await frames(10)
	check(infected.investigation_target == target and infected.global_position.is_equal_approx(pos), "non-authoritative actor neither redirects nor moves")
	world.authoritative = true
	infected.alert_state = "idle"
	infected.take_damage(1)
	check(infected.alert_state == "investigate" and infected.investigation_target.is_equal_approx(infected.global_position), "unseen damage does not reveal survivor or stale origin")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
