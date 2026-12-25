extends SceneTree
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
var world: Node3D
var actors: Node3D
var infected: CharacterBody3D
var failed: Array[String] = []
var passed: Array[String] = []

class TestWorld extends Node3D:
	var session = preload("res://codigo/sistema/full_session.gd").new()
	var combat: RefCounted = null
	var player: CharacterBody3D
	var authoritative := true
	var hits := 0
	func simulation_paused() -> bool: return false
	func sight_range(_kind: String) -> float: return 8.0
	func target_crouched() -> bool: return false
	func enemy_attack(_enemy: CharacterBody3D) -> void: hits += 1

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

func survivor(pos: Vector3) -> CharacterBody3D:
	var actor := Actor.new()
	actor.position = pos
	actors.add_child(actor)
	actor.set_physics_process(false)
	return actor

func spawn(kind: String, distance: float = 0.9) -> void:
	if is_instance_valid(infected):
		infected.queue_free()
		await process_frame
	world.player.position = Vector3(0, 0.05, distance)
	world.hits = 0
	infected = Actor.new()
	infected.is_player = false
	infected.actor_kind = "infected"
	infected.infected_type = kind
	actors.add_child(infected)
	for _i in range(80):
		await physics_frame
		if infected.attack_pending: break

func impact() -> void:
	for _i in range(80):
		await physics_frame
		if not infected.attack_pending: break

func run() -> void:
	create_timer(60).timeout.connect(func(): push_error("INFECTED COMBAT TIMEOUT"); quit(1))
	world = TestWorld.new()
	root.add_child(world)
	box_at(Vector3(0, -0.5, 0), Vector3(100, 1, 100))
	actors = Node3D.new()
	world.add_child(actors)
	world.player = survivor(Vector3(0, 0.05, 0.9))
	var recovery: Dictionary = {}
	for kind: String in ["walker", "runner", "crawler", "special"]:
		await spawn(kind, 1.8 if kind == "special" else 0.9)
		check(infected.attack_pending and world.hits == 0 and infected.aim_direction.dot(Vector3.BACK) > 0.99, kind + " telegraphs and faces intended target before impact")
		await impact()
		check(world.hits == 1, kind + " delivers exactly one valid impact")
		recovery[kind] = infected.attack_recovery
		var pos: Vector3 = infected.position
		await frames(10)
		check(world.hits == 1 and Vector2(infected.position.x - pos.x, infected.position.z - pos.z).length() < 0.05, kind + " stays committed to recovery without repeated damage")
	check(recovery.runner < recovery.walker and recovery.walker < recovery.crawler and recovery.crawler < recovery.special, "distinct recovery windows across four types")
	await spawn("walker")
	world.player.position = Vector3(0, 0.05, -0.9)
	await impact()
	check(world.hits == 0, "moving behind locked attack avoids damage even within range")
	await spawn("walker")
	var wall := box_at(Vector3(0, 0.5, 0.45), Vector3(2, 1, 0.08))
	await impact()
	check(world.hits == 0, "wall introduced during windup blocks impact")
	wall.queue_free()
	await frames(3)
	await spawn("runner")
	infected.take_damage(1)
	await frames(45)
	check(world.hits == 0 and not infected.attack_pending, "ordinary hit interrupts runner windup")
	await spawn("walker")
	var original: CharacterBody3D = world.player
	world.player = survivor(Vector3(0, 0.05, 0.85))
	original.position = Vector3(20, 0.05, 20)
	await impact()
	check(world.hits == 0, "target switch during windup cannot transfer attack to another survivor")
	original.queue_free()
	await frames(3)
	await spawn("special", 1.8)
	var initial: Vector3 = infected.position
	var locked: Vector3 = infected.charge_direction
	world.player.position = Vector3(1.5, 0.05, 1.8)
	await impact()
	check(world.hits == 0 and infected.charge_direction == locked and infected.position.z > initial.z + 0.4 and absf(infected.position.x - initial.x) < 0.05, "special lunges on committed heading and misses sidestep")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
