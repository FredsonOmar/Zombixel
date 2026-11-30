extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var world
var model
var runtime

class Campaign extends RefCounted:
	var layout
	var shelter: Dictionary = {"position": Vector3(12, 0, 0)}
	var ended := false

class FixtureOwner extends CharacterBody3D:
	var active := true
	var crouched := false
	var damage := 0
	func is_crouching() -> bool: return crouched
	func take_damage(amount: int) -> void: damage += amount

class FixtureWorld extends Node3D:
	var campaign := Campaign.new()
	var survivors: Dictionary = {}
	var enemies: Array[CharacterBody3D] = []
	var authoritative := true
	var paused := false
	var notices: Array[String] = []
	func simulation_paused() -> bool: return paused
	func _show_notice(text: String) -> void: notices.append(text)
	func receive_damage(identity: String, amount: float) -> void:
		if survivors.has(identity): survivors[identity].take_damage(int(amount))

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func finish() -> void:
	if is_instance_valid(world):
		world.queue_free()
		await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func steps(count: int) -> void:
	for i in range(count):
		await physics_frame
		runtime.tick(1.0 / 60.0)
func run() -> void:
	create_timer(50).timeout.connect(func(): quit(1))
	check(ResourceLoader.exists("res://codigo/sistema/ally_travel_runtime.gd"), "physical ally runtime exists")
	if not failed.is_empty():
		await finish()
		return
	world = FixtureWorld.new()
	world.campaign.layout = load("res://codigo/mundo/world_layout.gd").new()
	world.campaign.layout.city = Rect2(-2000, -2000, 4000, 4000)
	var floor_body := StaticBody3D.new()
	var collider := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1800, 1, 1800)
	collider.shape = box
	collider.position.y = -0.5
	floor_body.add_child(collider)
	world.add_child(floor_body)
	root.add_child(world)
	model = load("res://codigo/sistema/ally_travel_state.gd").new()
	check(model.setup(world.campaign.layout, ["owner"]), "production model accepts physical fixture")
	check(model.register_ally("ana", "Ana", "owner", Vector3.ZERO), "explicit registration is the only recruitment")
	runtime = load("res://codigo/sistema/ally_travel_runtime.gd").new()
	runtime.world = world
	runtime.state = model
	world.add_child(runtime)
	check(model.send("ana", "owner", world.campaign.shelter.position), "send starts physical outbound journey")
	await steps(60)
	var actor = runtime.nodes.ana
	check(actor.global_position.x > 1.0 and actor.global_position.x < 6.0 and actor.is_on_floor(), "send progresses continuously on real floor without teleport")
	check(model.records.ana.position.distance_to(actor.global_position) < 0.01, "actual physical pose published to persistent model")
	await steps(250)
	check(model.records.ana.state == "waiting" and actor.global_position.distance_to(world.campaign.shelter.position) <= 1.5, "physical arrival changes travel to shelter waiting")
	var saved: Vector3 = actor.global_position
	model.records.ana.position = Vector3(-50, 0, 0)
	runtime.refresh()
	check(actor.global_position == saved, "refresh never reapplies saved pose onto a live actor")
	model.update_position("ana", saved)
	world.paused = true
	model.send("ana", "owner", Vector3(25, 0, 0))
	await steps(30)
	check(actor.global_position == saved, "paused runtime freezes physical bodies")
	world.paused = false
	world.authoritative = false
	await steps(30)
	check(actor.global_position == saved, "replica runtime cannot simulate host physics")
	world.authoritative = true
	model.send("ana", "owner", Vector3(10, 3.2, 0))
	await steps(10)
	check(runtime.motion_status.ana == "blocked_upper_floor" and actor.global_position.distance_to(saved) < 0.1, "unsupported upper floors stop honestly without teleport")
	# Real production local_route must detour around a metadata-matched physical wall.
	var obstacle := StaticBody3D.new()
	var obstacle_shape := CollisionShape3D.new()
	var obstacle_box := BoxShape3D.new()
	obstacle_box.size = Vector3(1, 3, 5)
	obstacle_shape.shape = obstacle_box
	obstacle_shape.position = Vector3(17, 1.5, 0)
	obstacle.add_child(obstacle_shape)
	world.add_child(obstacle)
	world.campaign.layout.cliffs.append(Rect2(16.5, -2.5, 1, 5))
	model.send("ana", "owner", Vector3(25, 0, 0))
	var max_detour := 0.0
	var continuous := true
	for i in range(550):
		var before: Vector3 = actor.global_position
		await steps(1)
		max_detour = maxf(max_detour, absf(actor.global_position.z))
		continuous = continuous and before.distance_to(actor.global_position) < 0.12
	check(continuous and max_detour > 2.8 and model.records.ana.state == "waiting", "real capsule routes around solid wall and arrives without position jumps")
	check(actor.sprite.animation.begins_with("idle"), "animation rests after actual physical arrival")
	# Long route requires authored connected roads, not a straight chord through a cliff.
	world.campaign.layout.cliffs.append(Rect2(100, -30, 20, 60))
	var roads: Array[Vector2] = [Vector2(30, 0), Vector2(30, 40), Vector2(330, 40), Vector2(330, 0)]
	world.campaign.layout.roads = roads
	world.campaign.layout._road_nodes = {roads[0]: [roads[1]], roads[1]: [roads[0], roads[2]], roads[2]: [roads[1], roads[3]], roads[3]: [roads[2]]}
	model.send("ana", "owner", Vector3(340, 0, 0))
	await steps(2)
	check(runtime.motion_status.ana == "moving", "long journey obtains a connected arterial road route")
	check(runtime.has_method("interact"), "physical interaction adapter exists")
	if runtime.has_method("interact"):
		var owner := CharacterBody3D.new()
		world.add_child(owner)
		owner.global_position = actor.global_position + Vector3(0, 0, 1)
		world.survivors.owner = owner
		check(runtime.interact("owner") == "ana" and runtime.interact("stranger").is_empty(), "physical nearby interaction is scoped to actual owner")
	var replacement = load("res://codigo/sistema/ally_travel_state.gd").new()
	replacement.setup(world.campaign.layout, ["owner"])
	runtime.setup(world, replacement)
	await process_frame
	check(runtime.nodes.is_empty() and runtime.hostiles.is_empty() and not is_instance_valid(actor), "model replacement disposes old actors without auto recruitment")
	check(runtime.has_method("can_rescue") and runtime.has_method("rescue") and runtime.has_method("damage_guard"), "runtime exposes physically verified danger and combat adapters")
	if not runtime.has_method("can_rescue"):
		await finish()
		return
	# No synthetic model: deterministic rolls drive the production event scheduler.
	model = replacement
	model.configure({"enabled": true, "rate_per_second": 1000.0})
	model.random_source = func(): return 0.6
	model.register_ally("bia", "Bia", "owner", Vector3(-30, 0, -30))
	model.send("bia", "owner", Vector3(-20, 0, -30))
	var rescuer := FixtureOwner.new()
	world.add_child(rescuer)
	rescuer.position = Vector3(-30, 0, -50)
	world.survivors.owner = rescuer
	runtime.refresh()
	var event_start: Vector3 = runtime.nodes.bia.global_position
	await steps(1)
	check(model.records.bia.state == "kidnapped" and runtime.guardnodes.size() in range(1, 5), "eligible pending event activates only with one to four real hostile bodies")
	if model.records.bia.event.is_empty():
		await finish()
		return
	check(runtime.nodes.bia.global_position.distance_to(event_start) < 0.1, "danger never relocates the captured ally")
	var guards_valid := true
	for guard in runtime.guardnodes.values():
		var distance: float = guard.global_position.distance_to(event_start)
		guards_valid = guards_valid and guard.role == "hostile" and distance >= 3.9 and distance <= 7.1 and guard in runtime.hostiles
	check(guards_valid and world.enemies.is_empty(), "kidnappers are physical separate combat targets four to seven metres away")
	var approximate: Vector3 = model.records.bia.event.approx_position
	check(approximate.distance_to(event_start) > 0.1 and approximate.distance_to(event_start) <= float(model.config.approx_radius) and not world.notices.is_empty(), "SOS gives a genuinely approximate bounded point and actual notice")
	rescuer.position = runtime.nodes.bia.global_position + Vector3(0, 0, 1)
	rescuer.crouched = false
	check(not runtime.can_rescue("bia", "owner") and not runtime.rescue("bia", "stranger"), "living guards block standing rescue and reject foreign identity")
	rescuer.crouched = true
	for guard in runtime.guardnodes.values():
		guard.aim_direction = (guard.global_position - rescuer.global_position).normalized()
		guard.alert_state = "idle"
		guard.memory_time = 0
	check(runtime.can_rescue("bia", "owner"), "crouched unseen behind unalerted kidnappers permits physical infiltration")
	var first_guard = runtime.guardnodes.values()[0]
	first_guard.alert_state = "chase"
	first_guard.memory_time = 4
	check(not runtime.can_rescue("bia", "owner"), "nearby alerted captor blocks stealth even behind its view")
	# Existing combat adapter kills physical guards; runtime persists exact health/death.
	for guard in runtime.guardnodes.values().duplicate(): runtime.damage_guard(guard, 10000, "owner")
	var all_dead := true
	for g in model.records.bia.event.guards.values(): all_dead = all_dead and g.dead and g.health == 0
	check(all_dead and runtime.hostiles.is_empty(), "guard damage immediately persists all combat deaths without world enemy mutation")
	rescuer.crouched = false
	world.campaign.shelter = {}
	check(not runtime.can_rescue("bia", "owner") and not runtime.rescue("bia", "owner"), "rescue explicitly fails when no active shelter exists")
	world.campaign.shelter = {"position": Vector3(-10, 0, -30)}
	check(runtime.rescue("bia", "owner") and model.records.bia.state == "to_shelter" and model.records.bia.target == world.campaign.shelter.position, "combat rescue always selects current active shelter, never group")
	model.configure({"enabled": false})
	await steps(500)
	check(model.records.bia.state == "waiting", "post-rescue journey physically finishes at shelter")
	# Trapped deadline visibly kills the same body, never auto-respawns.
	model.register_ally("caio", "Caio", "owner", Vector3(-60, 0, -30))
	model.send("caio", "owner", Vector3(-40, 0, -30))
	model.configure({"enabled": true, "rate_per_second": 1000.0, "trapped_timeout": 0.2})
	model.random_source = func(): return 0.0
	await steps(1)
	var victim = runtime.nodes.caio
	check(model.records.caio.state == "trapped", "outbound trapped event is backed by real walkers")
	var walkers := true
	for g in model.records.caio.event.guards.values(): walkers = walkers and g.kind == "walker"
	check(walkers, "trapped guard records retain real infected kind")
	await steps(20)
	check(model.records.caio.state == "dead" and not victim.active and runtime.nodes.caio == victim, "active deadline produces a persistent visible dead body without respawn")
	# No free support means candidate stays pending and has no running deadline.
	model.register_ally("davi", "Davi", "owner", Vector3(-100, 0, -30))
	model.send("davi", "owner", Vector3(-80, 0, -30))
	floor_body.collision_layer = 0
	await steps(1)
	check(model.records.davi.state == "to_shelter" and model.records.davi.event.is_empty() and not model.records.davi.pending.is_empty(), "no physically supported spawn keeps danger pending instead of fake active deadline")
	floor_body.collision_layer = 1
	model.configure({"enabled": false})
	model.records.davi.pending = {}
	model.register_ally("eva", "Eva", "owner", Vector3(-140, 0, -50))
	rescuer.position = Vector3(-120, 0, -50)
	runtime.refresh()
	var infected = load("res://codigo/jogador/ally_travel_actor.gd").new()
	infected.role = "walker"
	infected.infected_type = "walker"
	world.add_child(infected)
	infected.position = Vector3(-131, 0, -50)
	world.enemies.append(infected)
	await steps(1)
	check(runtime.motion_status.eva == "avoiding", "travelling ally avoids an infected before entering its sight radius")
	infected.position = runtime.nodes.eva.global_position + Vector3(4, 0, 0)
	var fleeing_start: Vector3 = runtime.nodes.eva.global_position
	await steps(20)
	check(runtime.motion_status.eva == "fleeing" and runtime.nodes.eva.global_position.x < fleeing_start.x - 0.4, "visible infected causes actual evasive motion away instead of teleport or attack")
	world.enemies.clear()
	infected.queue_free()
	model.damage("eva", 25)
	runtime.refresh()
	check(runtime.nodes.eva.health == 75 and runtime.nodes.eva.get_meta("ally_id") == "eva", "persistent ally health and infected targeting metadata reach actual actor")
	# A fresh live event exercises true guard windup, impact, LOS and restoration.
	model.register_ally("fred", "Fred", "owner", Vector3(-200, 0, -30))
	model.send("fred", "owner", Vector3(-180, 0, -30))
	model.configure({"enabled": true, "rate_per_second": 1000.0, "kidnapped_timeout": 30.0})
	model.random_source = func(): return 0.6
	rescuer.position = Vector3(-250, 0, -30)
	await steps(1)
	model.configure({"enabled": false})
	var enemy = runtime.guardnodes.values()[0]
	rescuer.position = enemy.global_position + Vector3(0.85, 0, 0)
	rescuer.crouched = false
	rescuer.damage = 0
	await steps(10)
	check(enemy.attack_pending and rescuer.damage == 0, "guard telegraphs a real windup before delivering damage")
	await steps(30)
	check(rescuer.damage == 12, "guard impact damages authenticated physical target exactly once")
	await steps(15)
	check(rescuer.damage == 12, "same guard swing cannot hit twice during recovery")
	var saved_deadline: float = model.records.fred.event.remaining
	var saved_guard_position: Vector3 = enemy.global_position
	world.paused = true
	await steps(30)
	check(model.records.fred.event.remaining == saved_deadline and enemy.global_position == saved_guard_position, "pause freezes active event deadline and guard attack physics together")
	world.paused = false
	var restored = load("res://codigo/sistema/ally_travel_state.gd").new()
	check(restored.from_dict(JSON.parse_string(JSON.stringify(model.to_dict())), world.campaign.layout, ["owner"]), "real JSON model reload includes physical event guard records")
	var guard_id: String = enemy.get_meta("guard_id")
	runtime.setup(world, restored)
	model = restored
	check(runtime.guardnodes[guard_id].global_position.distance_to(saved_guard_position) < 0.01 and runtime.nodes.fred.global_position == model.records.fred.position, "load creates bodies at saved physical poses rather than respawning threats elsewhere")
	rescuer.position = runtime.nodes.fred.global_position + Vector3(0, 0, 1)
	rescuer.crouched = true
	for guard in runtime.guardnodes.values():
		guard.aim_direction = (guard.global_position - rescuer.global_position).normalized()
		guard.alert_state = "idle"
		guard.memory_time = 0
	check(runtime.rescue("fred", "owner") and model.records.fred.state == "to_shelter", "actual stealth rescue callback succeeds while guards are living and unseen")
	var travel_before: Vector3 = runtime.nodes.fred.global_position
	world.campaign.shelter = {}
	await steps(2)
	check(runtime.motion_status.fred == "blocked_shelter_missing" and runtime.nodes.fred.global_position.distance_to(travel_before) < 0.01, "abandoned shelter stops former destination travel with explicit feedback instead of teleport")
	await finish()
