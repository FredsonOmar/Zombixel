extends SceneTree
const Runtime = preload("res://codigo/sistema/ally_travel_runtime.gd")
class TestLayout:
	extends RefCounted
	func passable(_point: Vector2) -> bool: return true
class TestWorld:
	extends Node3D
	var authoritative := true
	var paused := false
	var enemies: Array = []
	var campaign := {"layout": TestLayout.new(), "ended": false}
	func simulation_paused() -> bool: return paused
class TestBody:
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
	if runtime.has_method("_age_sound_memory"): runtime._age_sound_memory(seconds)
func run() -> void:
	var world := TestWorld.new()
	root.add_child(world)
	var runtime := Runtime.new()
	world.add_child(runtime)
	runtime.world = world
	runtime.state = {"ended": false, "records": {"lia": {"state": "following"}, "other": {"state": "returning"}, "dead": {"state": "dead"}}}
	for id: String in runtime.state.records:
		var actor := TestBody.new()
		runtime.add_child(actor)
		runtime.nodes[id] = actor
	var body: CharacterBody3D = runtime.nodes.lia
	var other: CharacterBody3D = runtime.nodes.other
	other.position = Vector3(-25, 0, 0)
	var guard := TestBody.new()
	runtime.add_child(guard)
	runtime.guardnodes["guard"] = guard
	runtime.hostiles.append(guard)
	var source := Vector3(4, 0, 0)
	var toward := Vector3.RIGHT
	await physics_frame
	await physics_frame
	runtime.hear_noise(source, 7.2)
	check(runtime._avoid_infected("lia", body, toward) == toward, "even loud sprint footsteps do not interrupt orders")
	runtime.hear_noise(source, 32.0)
	var caution: Vector3 = runtime._avoid_infected("lia", body, toward)
	check(caution.dot(toward) > 0.0 and caution.length() < 0.9, "nearby loud sound slows approach without changing destination")
	check(runtime.motion_status.get("lia") == "investigating_noise", "sound reaction has distinct status")
	check(runtime._avoid_infected("other", other, toward) == toward, "distant ally does not inherit sound")
	check(runtime._avoid_infected("dead", runtime.nodes.dead, toward) == toward, "dead ally does not perceive sound")
	check(runtime._avoid_infected("lia", body, Vector3.LEFT) == Vector3.LEFT, "movement away from sound continues")
	check(guard.noise_count == 2, "existing guard hearing is preserved")
	age(runtime, 2.1)
	var guard_count := guard.noise_count
	if runtime.has_method("hear_ally_noise"):
		runtime.hear_ally_noise(source, 32.0)
	check(runtime._avoid_infected("lia", body, toward).is_equal_approx(toward * 0.5), "campaign ally-only hook creates caution")
	check(guard.noise_count == guard_count, "ally-only hook never dispatches guard hearing twice")
	age(runtime, 2.1)
	if runtime.has_method("hear_ally_noise"):
		world.authoritative = false
		runtime.hear_ally_noise(source, 32.0)
		world.authoritative = true
	check(runtime._avoid_infected("lia", body, toward) == toward, "ally-only hook respects host authority")
	if runtime.has_method("hear_ally_noise"):
		runtime.hear_ally_noise(source, INF)
		runtime.hear_ally_noise(Vector3(INF, 0, 0), 32.0)
	check(runtime._avoid_infected("lia", body, toward) == toward, "ally-only hook rejects nonfinite events")
	runtime.hear_noise(source, 32.0)
	var enemy := TestBody.new()
	world.add_child(enemy)
	enemy.position = Vector3(-3, 0, 0)
	world.enemies.append(enemy)
	await physics_frame
	await physics_frame
	check(runtime._avoid_infected("lia", body, toward).dot(toward) > 0.9 and runtime.motion_status.get("lia") == "fleeing", "visible threat overrides sound caution")
	world.enemies.clear()
	check(runtime._avoid_infected("lia", body, Vector3.LEFT).dot(Vector3.LEFT) <= 0.01, "remembered visual threat overrides sound")
	runtime._age_threat_memory(3.1)
	age(runtime, 2.1)
	check(runtime._avoid_infected("lia", body, toward) == toward, "sound expires and order resumes")
	world.authoritative = false
	runtime.hear_noise(source, 32.0)
	world.authoritative = true
	check(runtime._avoid_infected("lia", body, toward) == toward, "replica cannot create sound memory")
	world.paused = true
	runtime.hear_noise(source, 32.0)
	world.paused = false
	check(runtime._avoid_infected("lia", body, toward) == toward, "paused simulation ignores sounds")
	runtime.hear_noise(Vector3(4, 3, 0), 32.0)
	check(runtime._avoid_infected("lia", body, toward) == toward, "other floor does not trigger local caution")
	runtime.hear_noise(Vector3(13, 0, 0), 32.0)
	check(runtime._avoid_infected("lia", body, toward) == toward, "hearing has local range cap")
	var wall := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.2, 3, 8)
	shape.shape = box
	wall.add_child(shape)
	world.add_child(wall)
	wall.position = Vector3(1.5, 0.5, 0)
	await physics_frame
	await physics_frame
	runtime.hear_noise(Vector3(8, 0, 0), 32.0)
	check(runtime._avoid_infected("lia", body, toward) == toward, "wall attenuates distant sound")
	runtime.hear_noise(source, 32.0)
	check(runtime._avoid_infected("lia", body, toward).length() < 0.9, "nearby loud sound can be heard through wall")
	check(runtime.state.records.lia.state == "following", "sound never replaces standing order")
	runtime.state.records.lia.state = "dead"
	age(runtime, 0.1)
	runtime.state.records.lia.state = "following"
	check(runtime._avoid_infected("lia", body, toward) == toward, "death clears sound memory")
	runtime.hear_noise(source, 32.0)
	runtime.dispose()
	check(runtime._avoid_infected("lia", body, toward) == toward, "reset clears sound memory")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
