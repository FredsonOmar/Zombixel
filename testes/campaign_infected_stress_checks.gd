extends SceneTree
## Fixed-step headless load scenario, not a rendered FPS benchmark.
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
const Director = preload("res://codigo/inimigos/infected_intensity_3d.gd")
var world: Node3D
var passed: Array[String] = []
var failed: Array[String] = []

class TestWorld extends Node3D:
	var hits: Dictionary = {}
class Context extends Node3D:
	var session = preload("res://codigo/sistema/full_session.gd").new()
	var combat: RefCounted = null
	var player: CharacterBody3D
	var authoritative := true
	func simulation_paused() -> bool: return false
	func sight_range(_kind: String) -> float: return 12.0
	func target_crouched() -> bool: return false
	func enemy_attack(enemy: CharacterBody3D) -> void:
		var hits: Dictionary = get_parent().hits
		hits[enemy.get_instance_id()] = int(hits.get(enemy.get_instance_id(), 0)) + 1

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	if ok: passed.append(label)
	else: failed.append(label)

func spawn(pos: Vector3, target: CharacterBody3D = null, kind: String = "walker") -> CharacterBody3D:
	var context := Context.new()
	context.player = target
	var group := Node3D.new()
	context.add_child(group)
	var actor := Actor.new()
	actor.position = pos
	if target != null:
		actor.is_player = false
		actor.actor_kind = "infected"
		actor.infected_type = kind
	else:
		context.player = actor
	group.add_child(actor)
	world.add_child(context)
	if target == null: actor.set_physics_process(false)
	return actor

func scenario(count: int) -> void:
	world = TestWorld.new()
	root.add_child(world)
	var floor_body := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(100, 1, 100)
	collision.shape = shape
	floor_body.position.y = -0.5
	floor_body.add_child(collision)
	world.add_child(floor_body)
	var target := spawn(Vector3.ZERO)
	var crowd: Array[CharacterBody3D] = []
	var kinds := ["walker", "walker", "runner", "crawler", "special"]
	for i in range(count):
		var angle := TAU * float(i % 10) / 10.0 + float(i / 10) * 0.19
		var radius := 3.0 + floorf(float(i) / 10.0) * 1.1
		crowd.append(spawn(Vector3(cos(angle), 0, sin(angle)) * radius, target, kinds[i % kinds.size()]))
	var initial: Array[Vector3] = []
	for actor in crowd: initial.append(actor.position)
	var max_pending := 0
	var finite := true
	var start := Time.get_ticks_usec()
	var peak_memory := 0.0
	for frame in range(900):
		await physics_frame
		var pending := 0
		for actor in crowd:
			if actor.attack_pending: pending += 1
			finite = finite and actor.position.is_finite() and actor.position.y > -0.2
		max_pending = maxi(max_pending, pending)
		if frame % 60 == 0:
			peak_memory = maxf(peak_memory, Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0)
	var elapsed := float(Time.get_ticks_usec() - start) / 1000000.0
	var moved := 0
	for i in range(count):
		if crowd[i].position.distance_to(initial[i]) > 0.5: moved += 1
	print("LOAD count=", count, " frames=900 wall_seconds=", elapsed, " static_memory_mib=", peak_memory, " distinct_attackers=", world.hits.size(), " moved=", moved, " max_pending=", max_pending)
	check(finite and moved >= count * 0.8, "%d infected remain finite and most advance" % count)
	check(max_pending == Director.MAX_SIMULTANEOUS and world.hits.size() >= 3, "%d infected preserve attack cap and multiple attackers" % count)
	world.queue_free()
	await process_frame
	await physics_frame

func run() -> void:
	create_timer(180).timeout.connect(func(): push_error("INFECTED STRESS TIMEOUT"); quit(1))
	for count in [10, 25, 50]:
		await scenario(count)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
