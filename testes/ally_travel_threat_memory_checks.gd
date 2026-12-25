extends SceneTree
const Runtime = preload("res://codigo/sistema/ally_travel_runtime.gd")
class TestLayout:
	extends RefCounted
	func passable(_point: Vector2) -> bool: return true
class TestWorld:
	extends Node3D
	var authoritative := true
	var enemies: Array = []
	var campaign := {"layout": TestLayout.new(), "ended": false}
	func simulation_paused() -> bool: return false
class TestEnemy:
	extends CharacterBody3D
	var active := true
	var home: Node
	var infected_type := "walker"
	var noise_count := 0
	func hear_noise(_origin: Vector3, _radius: float) -> void: noise_count += 1
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func age(runtime, seconds: float) -> void:
	if runtime.has_method("_age_threat_memory"): runtime._age_threat_memory(seconds)
func run() -> void:
	var world := TestWorld.new()
	root.add_child(world)
	var runtime := Runtime.new()
	world.add_child(runtime)
	runtime.world = world
	runtime.state = {"ended": false, "records": {"lia": {"state": "following"}, "other": {"state": "returning"}}}
	var body := CharacterBody3D.new()
	world.add_child(body)
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	body.add_child(shape)
	body.collision_layer = 2
	body.collision_mask = 1
	var enemy := TestEnemy.new()
	world.add_child(enemy)
	world.enemies.append(enemy)
	enemy.position = Vector3(3, 0, 0)
	var toward := Vector3.RIGHT
	await physics_frame
	await physics_frame
	var escape: Vector3 = runtime._avoid_infected("lia", body, toward)
	check(escape.dot(toward) < -0.5 and runtime.motion_status.lia == "fleeing", "visible close threat still triggers flight")
	var wall := StaticBody3D.new()
	var wall_shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.2, 3, 8)
	wall_shape.shape = box
	wall.add_child(wall_shape)
	world.add_child(wall)
	wall.position = Vector3(1.5, 0.5, 0)
	await physics_frame
	await physics_frame
	check(not runtime._los(body.position, enemy.position), "real wall occludes enemy")
	var remembered: Vector3 = runtime._avoid_infected("lia", body, toward)
	check(remembered != toward and remembered.dot(toward) <= 0.01, "recent danger prevents immediate return toward last seen position")
	check(runtime._avoid_infected("other", body, toward) == toward, "unaware ally does not inherit another ally's memory")
	check(runtime._avoid_infected("lia", body, Vector3.LEFT) == Vector3.LEFT, "safe original order continues during memory")
	var distant := TestEnemy.new()
	world.add_child(distant)
	distant.position = Vector3(0, 0, 9.5)
	world.enemies.append(distant)
	await physics_frame
	await physics_frame
	check(runtime._los(body.position, distant.position), "second distant infected remains visible")
	check(runtime._avoid_infected("lia", body, toward).is_equal_approx(remembered), "distant bystander does not cancel avoidance of hidden danger")
	check(runtime._avoid_infected("other", body, toward) == toward, "distant bystander leaves safe orders intact")
	world.enemies.erase(distant)
	distant.queue_free()
	var noises := enemy.noise_count
	enemy.position = Vector3(3, 0, 2)
	await physics_frame
	await physics_frame
	check(runtime._avoid_infected("lia", body, toward).is_equal_approx(remembered), "hidden movement cannot update last observed position")
	check(enemy.noise_count == noises, "memory does not emit new noise to hidden infected")
	age(runtime, 2.0)
	check(runtime._avoid_infected("lia", body, toward) != toward, "memory survives a short occlusion")
	world.authoritative = false
	runtime.tick(10.0)
	world.authoritative = true
	check(runtime._avoid_infected("lia", body, toward) != toward, "replica tick does not advance authoritative memory")
	age(runtime, 1.1)
	check(runtime._avoid_infected("lia", body, toward) == toward, "memory expires and original direction resumes")
	check(runtime.state.records.lia.state == "following", "temporary reaction never replaces standing order")
	enemy.position = Vector3(-3, 0, 0)
	await physics_frame
	await physics_frame
	check(runtime._avoid_infected("lia", body, Vector3.LEFT).dot(Vector3.RIGHT) > 0.5, "new visible threat takes priority")
	enemy.position = Vector3(3, 0, 0)
	await physics_frame
	await physics_frame
	check(runtime._avoid_infected("lia", body, Vector3.LEFT) != Vector3.LEFT, "new observation replaces prior remembered position")
	runtime.state.records.lia.state = "dead"
	age(runtime, 0.1)
	runtime.state.records.lia.state = "following"
	check(runtime._avoid_infected("lia", body, Vector3.LEFT) == Vector3.LEFT, "dead ally memory is discarded")
	enemy.position = Vector3(-9.5, 0, 0)
	await physics_frame
	await physics_frame
	runtime._avoid_infected("lia", body, Vector3.LEFT)
	enemy.position = Vector3(3, 0, 0)
	await physics_frame
	await physics_frame
	check(runtime._avoid_infected("lia", body, Vector3.LEFT) == Vector3.LEFT, "distant visible threat does not leave close-danger memory")
	enemy.position = Vector3(-3, 0, 0)
	await physics_frame
	await physics_frame
	runtime._avoid_infected("lia", body, Vector3.LEFT)
	runtime.dispose()
	enemy.position = Vector3(3, 0, 0)
	await physics_frame
	await physics_frame
	check(runtime._avoid_infected("lia", body, Vector3.LEFT) == Vector3.LEFT, "runtime reset clears transient memory")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
