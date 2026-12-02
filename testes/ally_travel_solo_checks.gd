extends SceneTree

var game
var passed: Array[String] = []
var failed: Array[String] = []
var id := "solo_fixture"

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func frames(n: int = 2) -> void:
	for i in range(n): await physics_frame
func stage(point: Vector3) -> void:
	game.player.position = point
	game.campaign.set_position(game.local_identity, point)
func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = true
	root.push_input(event, true)
	await frames()
	event = event.duplicate()
	event.pressed = false
	root.push_input(event, true)
	await frames()
func travel_until(state: String, limit: int = 1100) -> void:
	for i in range(limit):
		game.ally_runtime.tick(1.0 / 60.0)
		await physics_frame
		if game.allies.records[id].state == state: return
func capture(_label: String) -> void:
	pass
func click_ally(action: String) -> void:
	game.hud.show_tab("allies")
	game.hud.refresh()
	var button: Button = game.hud.ally_buttons[id][action]
	game.hud.ally_scroll.ensure_control_visible(button)
	await frames(3)
	var at: Vector2 = button.get_global_rect().get_center()
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	root.push_input(motion, true)
	await process_frame
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = pressed
		root.push_input(event, true)
		await frames(2)
	game.hud.close_panels()
func run() -> void:
	create_timer(150).timeout.connect(func(): push_error("ALLY SOLO FLOW TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	await frames(4)
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	var building: Dictionary = game.campaign.layout.buildings[0]
	for room: Dictionary in building.rooms:
		stage(game.campaign.layout.room_position(building, room))
	var bed_point: Vector3 = game.campaign.layout.room_position(building, building.rooms[0])
	stage(bed_point)
	for kind: String in game.session.inventory: game.session.inventory[kind] = 0
	game.session.inventory.bed = 1 # Existing item fixture, not a new recipe.
	check(game.campaign.place_bed(game.local_identity, bed_point) and game.campaign.activate_shelter(game.local_identity, building.id), "fixture activates real inspected building with carried bed through production API")
	var start: Vector3 = building.entrance + Vector3(0, 0, 10)
	stage(start + Vector3(1, 0, 0))
	game.refresh_stream(true)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	check(game.register_existing_ally(id, "Companheira • provisória", game.local_identity, start), "existing NPC adapter creates physical ally at fixture location")
	game._show_notice("Cenário isolado de teste • aliado e abrigo preparados; arte reutilizada.")
	await frames(3)
	await key(KEY_F)
	check(game.hud.active_tab == "allies", "real F interaction opens ally conversation page near NPC")
	await capture("01-conversation")
	game.hud.close_panels()
	await click_ally("send")
	check(game.allies.records[id].state == "to_shelter" and game.allies.records[id].position.distance_to(start) < 0.01, "send command begins solo journey without teleporting actor")
	await travel_until("waiting")
	check(game.allies.records[id].state == "waiting" and game.allies.records[id].position.distance_to(game.ally_shelter_point()) <= 1.6, "ally physically walks through actual entrance and waits inside active shelter")
	await capture("02-waiting-at-shelter")
	check(game.allies.records[id].event.is_empty() and game.allies.records[id].pending.is_empty(), "waiting at shelter has no fabricated danger event")
	game.allies.configure({"enabled": true, "rate_per_second": 1000.0}) # Deterministic arrival-race fixture.
	game.allies.random_source = func(): return 0.0
	game.allies.send(id, game.local_identity, game.allies.records[id].position)
	game.ally_runtime.tick(0.016)
	check(game.allies.records[id].state == "waiting" and game.allies.records[id].event.is_empty(), "already-arrived shelter resident cannot receive a false event before arrival settles")
	game.allies.configure({"enabled": false})
	stage(game.allies.records[id].position + Vector3(0.7, 0, 0))
	game.ally_action("call_local", id)
	check(game.allies.records[id].state == "returning", "nearby interaction starts local solo return rather than teleport")
	await travel_until("following", 120)
	check(game.allies.records[id].state == "following", "local return physically rejoins group")
	game.ally_action("send", id)
	await travel_until("waiting", 120)
	stage(start + Vector3(8, 0, 0))
	game.ally_action("call_radio", id)
	check(game.allies.records[id].state == "waiting", "remote call rejects missing or inactive radio")
	game.session.inventory.radio = 1
	game.session.radio_charge = 100
	game.session.set_radio_on(true)
	await click_ally("call_radio")
	check(game.allies.records[id].state == "returning", "ready portable radio starts a real solo journey back to group")
	game.allies.configure({"enabled": true, "rate_per_second": 1.0, "kidnapped_timeout": 12.0, "trapped_timeout": 12.0}) # Provisional test-only schedule.
	game.allies.random_source = func(): return 0.0
	game.ally_runtime.tick(1.0 / 60.0)
	check(game.allies.records[id].state in ["trapped", "kidnapped"] and not game.allies.records[id].event.is_empty() and not game.ally_runtime.hostiles.is_empty(), "controlled rare roll during radio return creates physical encounter threats")
	var event_kind: String = game.allies.records[id].state
	check(event_kind != "following" and event_kind != "waiting", "event interruption remains confined to solo travel")
	game.hud.show_tab("allies")
	game.hud.refresh()
	check(not game.hud.ally_rows[id].title.text.contains("trapped") and not game.hud.ally_rows[id].title.text.contains("kidnapped"), "actual danger title translates internal travel state codes")
	game.hud.close_panels()
	var event: Dictionary = game.allies.records[id].event
	check(event.get("approx_position", Vector3.ZERO).distance_to(game.allies.records[id].position) <= game.allies.config.approx_radius and game.ally_context().rows[0].approx.contains("aproximada"), "SOS displays bounded approximate location, not a personal map marker")
	await capture("03-solo-danger")
	stage(game.allies.records[id].position + Vector3(0.65, 0, 0))
	for guard in game.ally_runtime.hostiles.duplicate():
		game.damage_enemy(guard, 10000, game.local_identity)
	await click_ally("rescue")
	check(game.allies.records[id].state == "to_shelter" and game.allies.records[id].target.distance_to(game.ally_shelter_point()) < 0.01, "combat rescue sends ally to shelter instead of back to group")
	await capture("04-rescued-to-shelter")
	game.allies.configure({"enabled": false})
	await travel_until("waiting", 240)
	check(game.allies.records[id].state == "waiting", "rescued ally completes physical shelter-bound journey")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
