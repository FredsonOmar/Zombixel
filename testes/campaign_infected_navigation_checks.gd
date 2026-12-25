extends SceneTree
## Physical navigation of the production campaign actor around real colliders.
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
var passed: Array[String] = []
var failed: Array[String] = []
var world: Node3D
var actors: Node3D
var infected: CharacterBody3D

class TestWorld extends Node3D:
	var session = preload("res://codigo/sistema/full_session.gd").new()
	var combat: RefCounted = null
	var player: CharacterBody3D
	var authoritative := true
	func simulation_paused() -> bool: return false
	func sight_range(_kind: String) -> float: return 0.0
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

func spawn(pos: Vector3, kind: String = "walker") -> void:
	if is_instance_valid(infected):
		infected.queue_free()
		await process_frame
	infected = Actor.new()
	infected.is_player = false
	infected.actor_kind = "infected"
	infected.infected_type = kind
	infected.position = pos
	actors.add_child(infected)
	await frames(5)

func run() -> void:
	create_timer(130).timeout.connect(func(): push_error("INFECTED NAVIGATION TIMEOUT"); quit(1))
	world = TestWorld.new()
	root.add_child(world)
	box_at(Vector3(0, -0.5, 0), Vector3(100, 1, 100))
	actors = Node3D.new()
	world.add_child(actors)
	world.player = Actor.new()
	world.player.position = Vector3(40, 0.05, 40)
	actors.add_child(world.player)
	world.player.set_physics_process(false)
	var wall := box_at(Vector3(0, 1, 0), Vector3(5, 2, 0.4))
	await spawn(Vector3(0, 0.05, -2.5))
	var goal := Vector3(0, 0, 2.5)
	infected.hear_noise(goal, 30.0)
	var max_side := 0.0
	for i in range(1200):
		await physics_frame
		max_side = maxf(max_side, absf(infected.position.x))
	check(max_side > 2.5, "infected physically goes around the end of a broad wall")
	check(infected.position.distance_to(goal) < 0.5, "detour reaches the original sound behind the wall")
	check(infected.investigation_target == goal, "detour never replaces sensory destination")
	wall.queue_free()
	await frames(3)
	var left := box_at(Vector3(-0.85, 1, 0), Vector3(0.6, 2, 5))
	var right := box_at(Vector3(0.85, 1, 0), Vector3(0.6, 2, 5))
	await spawn(Vector3(0, 0.05, -3.5), "crawler")
	goal = Vector3(0, 0, 3.5)
	infected.hear_noise(goal, 30.0)
	await frames(850)
	check(infected.position.distance_to(goal) < 0.5, "crawler traverses a narrow corridor without false detours")
	left.queue_free()
	right.queue_free()
	await frames(3)
	var step := box_at(Vector3(0, 0.1, 0), Vector3(2, 0.2, 1))
	await spawn(Vector3(0, 0.05, -2))
	goal = Vector3(0, 0, 2)
	infected.hear_noise(goal, 30.0)
	# A 20 cm obstacle must now be climbed, not merely circumnavigated.
	var peak_y := 0.0
	var peak_side := 0.0
	for i in range(900):
		await physics_frame
		peak_y = maxf(peak_y, infected.position.y)
		peak_side = maxf(peak_side, absf(infected.position.x))
	check(peak_y >= 0.19 and peak_y <= 0.28 and peak_side < 0.5, "infected climbs the 20 cm step without detouring")
	check(infected.position.distance_to(goal) < 0.5, "infected reaches the goal after stepping down")
	step.queue_free()
	await frames(3)
	var blocker := box_at(Vector3(0, 1, 0), Vector3(4, 2, 0.4))
	await spawn(Vector3(0, 0.05, -2))
	infected.hear_noise(Vector3(0, 0, 3), 30.0)
	await frames(180)
	blocker.queue_free()
	await frames(500)
	check(infected.position.distance_to(Vector3(0, 0, 3)) < 0.5, "removed obstacle allows return to direct route")
	var other := box_at(Vector3(0, 0.4, 0), Vector3(0.6, 0.8, 0.6))
	other.collision_layer = 4 # actor layer, intentionally invisible to world rays
	await spawn(Vector3(0, 0.05, -2))
	goal = Vector3(0, 0, 2)
	infected.hear_noise(goal, 30.0)
	await frames(900)
	check(infected.position.distance_to(goal) < 0.5, "body sweep recovers from a blocker outside the world ray mask")
	other.queue_free()
	await frames(3)
	var sealed := box_at(Vector3(0, 1, 0), Vector3(2, 2, 2))
	await spawn(Vector3(0, 0.05, -3))
	infected.hear_noise(Vector3.ZERO, 30.0)
	await frames(900)
	check(infected.alert_state == "idle" and not infected.investigation_arrived, "unreachable destination expires instead of pursuing forever")
	sealed.queue_free()
	await frames(3)
	goal = infected.position + Vector3(3, 0, 0)
	infected.hear_noise(goal, 30.0)
	await frames(400)
	check(infected.position.distance_to(goal) < 0.5, "fresh stimulus resets detour after an unreachable destination")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
