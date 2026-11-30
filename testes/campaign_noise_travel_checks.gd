extends SceneTree
## Physical travel to a single sound, not merely a transition to investigate.
var passed: Array[String] = []
var failed: Array[String] = []
var world
var infected

class NoiseWorld extends Node3D:
	var session = preload("res://codigo/sistema/full_session.gd").new()
	var player
	var authoritative := true
	var combat
	var finished := false
	func simulation_paused() -> bool: return false
	func controls_blocked() -> bool: return false
	func sight_range(_kind: String) -> float: return 0.0
	func is_home() -> bool: return false
	func _show_notice(_text: String) -> void: pass
	func emit_noise(_origin: Vector3, _radius: float) -> void: pass

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	if ok: passed.append(label)
	else: failed.append(label)
func frames(count: int) -> void:
	for _i in range(count): await physics_frame
func run() -> void:
	create_timer(80).timeout.connect(func(): push_error("NOISE TRAVEL TIMEOUT"); quit(1))
	world = NoiseWorld.new()
	root.add_child(world)
	var floor_body := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(120, 1, 120)
	collision.shape = shape
	floor_body.position.y = -0.5
	floor_body.add_child(collision)
	world.add_child(floor_body)
	var actors := Node3D.new()
	actors.name = "Actors"
	world.add_child(actors)
	world.player = preload("res://codigo/jogador/campaign_actor.gd").new()
	world.player.position = Vector3(45, 0.1, 45)
	actors.add_child(world.player)
	world.player.set_physics_process(false)
	infected = preload("res://codigo/jogador/campaign_actor.gd").new()
	infected.is_player = false
	infected.actor_kind = "infected"
	infected.infected_type = "walker"
	infected.position = Vector3(0, 0.1, 20)
	actors.add_child(infected)
	await frames(3)
	infected.hear_noise(Vector3.ZERO, 5.0)
	check(infected.alert_state == "idle", "inaudible single sound does not create an investigation")
	infected.hear_noise(Vector3.ZERO, 32.0)
	check(infected.alert_state == "investigate" and infected.investigation_target == Vector3.ZERO, "audible distant sound records its actual origin without omniscient chase")
	await frames(480)
	check(infected.position.z < 14.0 and infected.alert_state == "investigate", "single sound investigation continues physical progress beyond the old six-second expiry")
	await frames(1200)
	check(Vector2(infected.position.x, infected.position.z).length() < 0.55, "walker physically reaches the distant twenty-metre sound origin without repeated noise or teleport")
	await frames(400)
	check(infected.alert_state == "idle", "investigation eventually returns to idle after arrival and a bounded search")
	infected.hear_noise(Vector3(10, 0, 0), 32.0)
	check(infected.alert_state == "investigate" and infected.investigation_target == Vector3(10, 0, 0), "new sound replaces the old investigation after a completed search")
	var before: float = infected.position.x
	await frames(180)
	check(infected.position.x > before + 1.0, "fresh investigation restarts physical movement rather than retaining an expired search state")
	world.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
