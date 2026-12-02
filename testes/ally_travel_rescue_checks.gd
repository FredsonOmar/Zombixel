extends SceneTree
var game
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, text: String) -> void:
	(passed if ok else failed).append(text)
	print(("PASS " if ok else "FAIL ") + text)
func stage(point: Vector3) -> void:
	game.player.position = point
	game.campaign.set_position(game.local_identity, point)
func capture(_label: String) -> void:
	pass
func run() -> void:
	create_timer(80).timeout.connect(func(): push_error("ALLY RESCUE TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	for i in range(4): await physics_frame
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	var building: Dictionary = game.campaign.layout.buildings[0]
	for room: Dictionary in building.rooms: stage(game.campaign.layout.room_position(building, room))
	var bed: Vector3 = game.campaign.layout.room_position(building, building.rooms[0])
	stage(bed)
	for kind: String in game.session.inventory: game.session.inventory[kind] = 0
	game.session.inventory.bed = 1
	check(game.campaign.place_bed(game.local_identity, bed) and game.campaign.activate_shelter(game.local_identity, building.id), "rescue fixture uses real inspected building shelter")
	var origin: Vector3 = building.entrance + Vector3(0, 0, 14)
	stage(origin + Vector3(0, 0, 0.6))
	game.refresh_stream(true)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	check(game.register_existing_ally("rescue_fixture", "Aliada", game.local_identity, origin), "rescue NPC has real collision and existing atlas")
	game.allies.configure({"enabled": true, "rate_per_second": 1.0, "kidnapped_timeout": 20.0, "trapped_timeout": 20.0})
	var rolls: Array[float] = [0.0, 0.9]
	game.allies.random_source = func(): return rolls.pop_front() if not rolls.is_empty() else 0.9
	game.player.controlled_locally = false
	game.player.network_input = {"move": Vector2.ZERO, "crouch": true}
	game.ally_action("send", "rescue_fixture")
	game.ally_runtime.tick(0.016)
	check(game.allies.records.rescue_fixture.state == "kidnapped" and game.ally_runtime.hostiles.size() > 0, "controlled solo outbound encounter creates hostile human captors")
	await capture("05-human-captors")
	game.player.network_input.crouch = false
	check(not game.ally_runtime.can_rescue("rescue_fixture", game.local_identity), "standing in captors' sight cannot masquerade as stealth rescue")
	game.player.network_input.crouch = true
	check(game.ally_runtime.can_rescue("rescue_fixture", game.local_identity), "crouched approach behind live captors passes real sight and proximity checks")
	await capture("06-stealth-rescue-ready")
	var live_guards: int = game.ally_runtime.hostiles.size()
	game.ally_action("rescue", "rescue_fixture")
	check(game.allies.records.rescue_fixture.state == "to_shelter" and game.allies.records.rescue_fixture.target.distance_to(game.ally_shelter_point()) < 0.01 and live_guards > 0, "stealth rescue leaves captors alive and always sends ally toward shelter")
	game.allies.configure({"enabled": false})
	# A fresh encounter while the rescued ally is still traveling tests real melee persistence.
	game.allies.configure({"enabled": true})
	rolls.assign([0.0, 0.9])
	game.ally_runtime.tick(0.016)
	check(game.allies.records.rescue_fixture.state == "kidnapped", "rescue-bound solo travel remains eligible only when explicitly configured")
	var guard = game.ally_runtime.hostiles[0]
	stage(guard.position + Vector3(0, 0, 1))
	game.player.network_input.crouch = false
	game.player.aim_at(guard.position)
	game.session.replace_weapon("melee")
	game.hud.close_panels()
	var before: int = guard.health
	game.command({"op": "attack"})
	game.command({"op": "release"})
	game.combat.tick(0.22)
	var after: int = guard.health
	check(after < before, "production melee windup and impact damage the actual human captor")
	var guard_id: String = guard.get_meta("guard_id")
	var saved_hp: int = game.allies.records.rescue_fixture.event.guards[guard_id].health
	game.ally_runtime.refresh()
	check(saved_hp == after and guard.health == after, "melee damage persists in encounter authority and cannot be healed by refresh")
	DirAccess.make_dir_recursive_absolute("res://.regression/state")
	var path := "res://.regression/state/ally-encounter-reload.json"
	var remaining: float = game.allies.records.rescue_fixture.event.remaining
	var event_id: String = game.allies.records.rescue_fixture.event.id
	check(game.save_campaign(path) == OK and game.load_campaign(path) == OK, "active kidnapping and guard damage roundtrip through the real atomic checkpoint")
	check(game.allies.records.rescue_fixture.event.id == event_id and game.allies.records.rescue_fixture.event.remaining == remaining and game.allies.records.rescue_fixture.event.guards[guard_id].health == after and game.ally_runtime.guardnodes[guard_id].health == after, "JSON reload preserves encounter identity, rescue deadline and damaged physical captor")
	game.player.set_physics_process(false)
	# Random callbacks are deliberately transient; rebind deterministic test control.
	game.allies.random_source = func(): return rolls.pop_front() if not rolls.is_empty() else 0.9
	for body in game.ally_runtime.hostiles.duplicate(): game.damage_enemy(body, 10000, game.local_identity)
	stage(game.allies.records.rescue_fixture.position + Vector3(0, 0, 0.6))
	game.ally_action("rescue", "rescue_fixture")
	check(game.allies.records.rescue_fixture.state == "to_shelter", "combat-cleared captors permit rescue through the same checked interaction")
	game.allies.configure({"kidnapped_timeout": 0.1})
	rolls.assign([0.0, 0.9])
	game.ally_runtime.tick(0.016)
	check(game.allies.records.rescue_fixture.state == "kidnapped", "short deterministic deadline begins only after physical danger exists")
	game.ally_runtime.tick(0.11)
	check(game.allies.records.rescue_fixture.state == "dead" and game.allies.records.rescue_fixture.health == 0 and not game.ally_runtime.nodes.rescue_fixture.active, "excessive rescue delay kills the persisted ally and updates its actual actor")
	await capture("07-deadline-expired")
	game.ally_action("rescue", "rescue_fixture")
	check(game.allies.records.rescue_fixture.state == "dead", "late rescue never revives a dead ally")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
