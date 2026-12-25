extends SceneTree
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
var world: Node3D
var player: CharacterBody3D
var failed: Array[String] = []
var passed: Array[String] = []

class TestWorld extends Node3D:
	var hits: Dictionary = {}

class Context extends Node3D:
	var session = preload("res://codigo/sistema/full_session.gd").new()
	var combat: RefCounted = null
	var player: CharacterBody3D
	var authoritative := true
	var sight := 0.0
	func simulation_paused() -> bool: return false
	func sight_range(_kind: String) -> float: return sight
	func target_crouched() -> bool: return false
	func enemy_attack(enemy: CharacterBody3D) -> void:
		get_parent().hits[enemy.get_instance_id()] = true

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

func spawn(pos: Vector3, sight: float, kind: String = "walker", authority: bool = true) -> CharacterBody3D:
	var context := Context.new()
	context.sight = sight
	context.authoritative = authority
	context.player = player
	var group := Node3D.new()
	context.add_child(group)
	var actor := Actor.new()
	actor.is_player = false
	actor.actor_kind = "infected"
	actor.infected_type = kind
	actor.position = pos
	group.add_child(actor)
	world.add_child(context)
	return actor

func setup() -> void:
	world = TestWorld.new()
	root.add_child(world)
	box_at(Vector3(0, -0.5, 0), Vector3(100, 1, 100))
	var context := Context.new()
	var group := Node3D.new()
	context.add_child(group)
	player = Actor.new()
	player.position = Vector3(0, 0.05, 5)
	group.add_child(player)
	context.player = player
	world.add_child(context)
	player.set_physics_process(false)

func run() -> void:
	create_timer(60).timeout.connect(func(): push_error("INFECTED HORDE TIMEOUT"); quit(1))
	setup()
	var wall := box_at(Vector3(-1.5, 1, 0), Vector3(0.2, 2, 3))
	var source := spawn(Vector3.ZERO, 8.0, "runner")
	var near := spawn(Vector3(3.5, 0, 0), 0.0)
	var distant := spawn(Vector3(7, 0, 0), 0.0)
	var blocked := spawn(Vector3(-3, 0, 0), 0.0)
	var remote := spawn(Vector3(2, 0, -2), 0.0, "walker", false)
	var busy := spawn(Vector3(1, 0, -3), 0.0)
	await frames(4)
	busy.hear_noise(Vector3(1, 0, -8), 30.0)
	await frames(12)
	check(source.alert_state == "confirm" and near.alert_state == "idle", "runner does not alert neighbors before confirming sight")
	await frames(24)
	check(source.alert_state == "chase" and near.alert_state == "investigate", "confirmed sight recruits nearby idle infected across separate contexts")
	var origin: Vector3 = near.investigation_target
	check(origin.distance_to(Vector3.ZERO) < 0.2 and origin.distance_to(player.position) > 4.0, "alert reveals sender position, not survivor position")
	check(blocked.alert_state == "idle", "solid wall blocks local alarm")
	check(distant.alert_state == "idle", "out of range infected stays idle without relay cascade")
	check(remote.alert_state == "idle", "non-authoritative neighbor ignores alarm")
	check(busy.investigation_target == Vector3(1, 0, -8), "alarm does not overwrite existing sound investigation")
	player.position = Vector3(20, 0.05, 20)
	await frames(90)
	check(near.investigation_target == origin and distant.alert_state == "idle", "hidden survivor movement does not propagate or trigger a second hop")
	var late := spawn(Vector3(2, 0, 0), 0.0)
	player.position = Vector3(0, 0.05, 5)
	await frames(45)
	check(late.alert_state == "idle", "rapid reacquisition cannot spam another alarm")
	wall.queue_free()
	world.queue_free()
	await process_frame
	setup()
	player.position = Vector3(0, 0.05, 0)
	var crowd: Array[CharacterBody3D] = []
	for i in range(5):
		crowd.append(spawn(Vector3(0, 0, -2.0 - i * 0.75), 10.0))
	var max_side := 0.0
	var early_side := 0.0
	var min_gap := INF
	var all_attacked_frame := -1
	for frame in range(720):
		await physics_frame
		if all_attacked_frame < 0 and world.hits.size() == crowd.size():
			all_attacked_frame = frame
		for i in range(crowd.size()):
			max_side = maxf(max_side, absf(crowd[i].position.x))
			if frame < 45:
				early_side = maxf(early_side, absf(crowd[i].position.x))
			for j in range(i + 1, crowd.size()):
				min_gap = minf(min_gap, crowd[i].position.distance_to(crowd[j].position))
	print("CROWD attackers=", world.hits.size(), " lateral=", max_side, " early_lateral=", early_side, " all_attacked_frame=", all_attacked_frame, " min_gap=", min_gap)
	check(early_side > 0.15, "crowd begins lateral separation before the stall recovery interval")
	check(max_side > 0.7, "following infected spread laterally instead of staying in one file")
	check(world.hits.size() >= 3, "at least three distinct infected physically reach and attack survivor")
	check(min_gap > 0.43, "crowd respects physical capsule separation")
	world.queue_free()
	await process_frame
	setup()
	player.position = Vector3(40, 0.05, 40)
	box_at(Vector3(-0.85, 1, 0), Vector3(0.6, 2, 5))
	box_at(Vector3(0.85, 1, 0), Vector3(0.6, 2, 5))
	crowd.clear()
	for i in range(3):
		crowd.append(spawn(Vector3(0, 0, -3.5 - i * 0.75), 0.0))
	await frames(3)
	for actor in crowd:
		actor.hear_noise(Vector3(0, 0, 5), 30.0)
	await frames(1000)
	var exited := 0
	for actor in crowd:
		if actor.position.z > 2.8: exited += 1
	check(exited == 3, "all three infected traverse a narrow passage without lateral deadlock")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
