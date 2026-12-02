extends SceneTree
## Real main scene + real pointer inputs. Test recipes are fixture-only, not defaults.
var game
var passed: Array[String] = []
var failed: Array[String] = []
const OUTPUT := "res://output/validation/building-shelter/"
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func frames(n: int = 3) -> void:
	for _i: int in range(n): await physics_frame
	await process_frame
func tap(key: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = pressed
		root.push_input(event, true)
		await frames(2)
func click(control: Control) -> void:
	game.hud.shelter_scroll.ensure_control_visible(control)
	await frames(3)
	var at: Vector2 = control.get_global_rect().get_center()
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
func capture(label: String) -> void:
	await frames(3)
	RenderingServer.force_draw()
	check(root.get_texture().get_image().save_png(OUTPUT + label + ".png") == OK, "real production rendered capture: " + label)
func stage(at: Vector3) -> void:
	game.player.position = at
	game.campaign.set_position(game.local_identity, at)
func run() -> void:
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	root.content_scale_size = Vector2i(640, 360)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	create_timer(110).timeout.connect(func(): push_error("BUILDING SHELTER CAPTURE TIMEOUT"); quit(1))
	DirAccess.make_dir_recursive_absolute(OUTPUT)
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	await frames(8)
	game.player.set_physics_process(false)
	var building: Dictionary = game.campaign.layout.buildings[0]
	var start: Vector3 = game.campaign.layout.room_position(building, building.rooms[0])
	stage(start)
	game.player.aim_direction = Vector3.RIGHT
	game.refresh_stream(true)
	for enemy: CharacterBody3D in game.enemies:
		enemy.set_physics_process(false)
		if game._building_contains(building, enemy.position):
			enemy.active = false
			enemy.health = 0
	await tap(KEY_H)
	check(game.hud.active_tab == "shelter" and not game.simulation_paused(), "real H shortcut opens shelter controls without pausing campaign")
	await capture("01-pending-recipes")
	check(game.hud.shelter_buttons.craft_bed.disabled and game.hud.shelter_buttons.repair_barricade.disabled, "normal gameplay explicitly blocks pending recipes instead of using free materials")
	game.campaign.construction_rules.bed = {"scrap": 2}
	game.campaign.construction_rules.repair = {"scrap": 2}
	for kind: String in game.session.inventory: game.session.inventory[kind] = 0
	game.session.inventory.scrap = 8
	game.hud.refresh()
	await click(game.hud.shelter_buttons.craft_bed)
	await click(game.hud.shelter_buttons.place_bed)
	check(game.campaign.beds.has(building.id) and game.session.inventory.bed == 0, "real craft then placement clicks use configured fixture costs and produce actual bed")
	game.hud.close_panels()
	game._refresh_shared_props()
	await capture("02-bed-in-building")
	for room: Dictionary in building.rooms: stage(game.campaign.layout.room_position(building, room))
	stage(start)
	await tap(KEY_H)
	await click(game.hud.shelter_buttons.activate_shelter)
	check(game.campaign.shelter.get("building", "") == building.id and game.campaign.barricades.is_empty(), "real activation button succeeds after inspected rooms and bed without mandatory barricades")
	game.campaign.enter_shelter(game.local_identity)
	game.session.stash.food = 1
	game.hud.refresh()
	game.hud.shelter_scroll.ensure_control_visible(game.hud.shelter_buttons.abandon_shelter)
	await capture("03-nonempty-depot")
	check(game.hud.shelter_buttons.abandon_shelter.disabled, "live abandonment control refuses occupied shared depot")
	game.session.withdraw_item("food", 1)
	game.hud.refresh()
	await click(game.hud.shelter_buttons.abandon_shelter)
	check(not game.campaign.shelter.is_empty(), "first abandonment click asks confirmation without deactivating current shelter")
	await capture("04-confirm-abandon")
	await click(game.hud.shelter_buttons.abandon_shelter)
	check(game.campaign.shelter.is_empty() and game.session.inventory.bed == 1, "second real click atomically abandons and returns the dismantled bed")
	stage(building.entrance)
	game.hud.close_panels()
	game.command({"op": "reinforce_entry"})
	game.campaign.damage_barricade(building.id, 40)
	game._refresh_shared_props()
	game._spawn_enemy_record(building.id + "_guard", building.entrance + Vector3(0, 0, 0.8), "walker", 40)
	var enemy: CharacterBody3D = game.enemies.back()
	enemy.set_physics_process(false)
	enemy.cooldown = 0
	await tap(KEY_H)
	game.hud.shelter_scroll.ensure_control_visible(game.hud.shelter_buttons.repair_barricade)
	await capture("05-entry-under-attack")
	check(game.hud.shelter_buttons.repair_barricade.disabled and game.hud.shelter_entry_label.text.contains("Sob ataque"), "real UI explains why this damaged entrance cannot be repaired during assault")
	enemy.stun_time = 3
	game.hud.refresh()
	await click(game.hud.shelter_buttons.repair_barricade)
	check(game.campaign.barricades[building.id].health == 100, "quiet-entry repair click restores barricade with configured fixture resources")
	await capture("06-entry-repaired")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
