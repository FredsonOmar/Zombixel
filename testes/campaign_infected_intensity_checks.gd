extends SceneTree
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
const Director = preload("res://codigo/inimigos/infected_intensity_3d.gd")
var world: Node3D
var passed: Array[String] = []
var failed: Array[String] = []

class TestWorld extends Node3D:
	var paused := false
	var hits: Dictionary = {}

class Context extends Node3D:
	var session = preload("res://codigo/sistema/full_session.gd").new()
	var combat: RefCounted = null
	var player: CharacterBody3D
	var authoritative := true
	func simulation_paused() -> bool: return get_parent().paused
	func sight_range(_kind: String) -> float: return 8.0
	func target_crouched() -> bool: return false
	func enemy_attack(enemy: CharacterBody3D) -> void:
		var hits: Dictionary = get_parent().hits
		hits[enemy.get_instance_id()] = int(hits.get(enemy.get_instance_id(), 0)) + 1

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	if ok: passed.append(label)
	else: failed.append(label)

func frames(count: int) -> void:
	for _i in range(count): await physics_frame

func spawn(pos: Vector3, target: CharacterBody3D = null, authority: bool = true) -> CharacterBody3D:
	var context := Context.new()
	context.player = target
	context.authoritative = authority
	var group := Node3D.new()
	context.add_child(group)
	var actor := Actor.new()
	actor.position = pos
	if target != null:
		actor.is_player = false
		actor.actor_kind = "infected"
		actor.infected_type = "walker"
	else:
		context.player = actor
	group.add_child(actor)
	world.add_child(context)
	if target == null: actor.set_physics_process(false)
	return actor

func setup() -> void:
	world = TestWorld.new()
	root.add_child(world)
	var body := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(100, 1, 100)
	collision.shape = shape
	body.position.y = -0.5
	body.add_child(collision)
	world.add_child(body)

func run() -> void:
	create_timer(60).timeout.connect(func(): push_error("INTENSITY TIMEOUT"); quit(1))
	setup()
	var target := spawn(Vector3.ZERO)
	var other_target := spawn(Vector3(20, 0, 0))
	var crowd: Array[CharacterBody3D] = []
	for direction: Vector3 in [Vector3.FORWARD, Vector3.BACK, Vector3.LEFT, Vector3.RIGHT]:
		crowd.append(spawn(direction * 0.85, target))
	var solo := spawn(other_target.position + Vector3.BACK * 0.85, other_target)
	var remote := spawn(Vector3(0.6, 0, 0.6), target, false)
	await frames(4)
	var director = Director.for_target(target)
	var solo_director = Director.for_target(other_target)
	check(director != solo_director and solo.attack_pending, "each survivor has independent attack pacing")
	check(director.slots.size() == 2 and director.waiting.size() == 2, "two windups admitted and two queued")
	check(not remote.attack_pending and not director.participants.has(remote.get_instance_id()), "non-authoritative actor cannot reserve a slot")
	var max_pending := 0
	var rest_frames := 0
	var rest_hits := -1
	var rest_clean := true
	var saw_peak := false
	var saw_resume := false
	var solo_hits_before := 0
	var solo_hits_during := 0
	for _i in range(480):
		await physics_frame
		var pending := 0
		for actor in crowd:
			if actor.attack_pending: pending += 1
		max_pending = maxi(max_pending, pending)
		if director.phase == "peak": saw_peak = true
		if director.phase == "recovery" and not saw_resume:
			var total := 0
			for actor in crowd: total += int(world.hits.get(actor.get_instance_id(), 0))
			if rest_hits < 0:
				rest_hits = total
				solo_hits_before = int(world.hits.get(solo.get_instance_id(), 0))
			rest_frames += 1
			rest_clean = rest_clean and pending == 0 and total == rest_hits
			solo_hits_during = int(world.hits.get(solo.get_instance_id(), 0)) - solo_hits_before
		elif rest_frames > 0:
			saw_resume = true
	check(max_pending == 2, "simultaneous attacks never exceed two")
	check(saw_peak and rest_frames >= 89 and rest_frames <= 92, "four-attack burst produces approximately 1.5 seconds of recovery")
	check(rest_clean and rest_hits == 4, "all committed impacts resolve before recovery and no new hits occur during it")
	check(saw_resume and director.phase in ["build", "peak", "recovery"], "attacks resume after recovery")
	check(solo_hits_during > 0 and solo_director.phase == "build", "other survivor and solo timing unaffected by group recovery")
	var everyone_hit := true
	for actor in crowd: everyone_hit = everyone_hit and world.hits.has(actor.get_instance_id())
	check(everyone_hit, "queued attackers receive their turns without starvation")
	world.queue_free()
	await process_frame
	setup()
	target = spawn(Vector3.ZERO)
	var a := spawn(Vector3.FORWARD * 0.85, target)
	var b := spawn(Vector3.BACK * 0.85, target)
	var c := spawn(Vector3.LEFT * 0.85, target)
	var d := spawn(Vector3.RIGHT * 0.85, target)
	await frames(4)
	director = Director.for_target(target)
	var clock_before: float = director.clock
	world.paused = true
	await frames(45)
	check(director.clock == clock_before and a.attack_pending and b.attack_pending, "paused simulation freezes director and committed windups")
	world.paused = false
	a.take_damage(1)
	b.queue_free()
	await frames(4)
	check(c.attack_pending and d.attack_pending and director.slots.size() == 2, "interrupted and freed attackers release reservations")
	await frames(45)
	check(world.hits.has(c.get_instance_id()) and world.hits.has(d.get_instance_id()), "waiting attackers resolve after slot release")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
