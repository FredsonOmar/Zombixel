extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	await frames(2)
	key(code, false)
	await frames(2)

func done() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(50).timeout.connect(func(): push_error("CAMPAIGN RUNTIME TIMEOUT"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	check(game.session.has_method("buy_skill") and game.get("exploration") != null, "existing playable scene integrates campaign progression and exploration state")
	if not game.session.has_method("buy_skill") or game.get("exploration") == null:
		done()
		return
	game.start_outing()
	var ground: MeshInstance3D = game.find_child("WeatheredAsphalt", true, false)
	var ground_size: Vector2 = ground.mesh.size
	var physical_bounds := Rect2(Vector2(ground.position.x, ground.position.z) - ground_size / 2, ground_size)
	check(game.exploration.BOUNDS.encloses(physical_bounds), "map covers the actual continuous ground footprint including its outer lanes")
	var aligned_landmarks := true
	for sign in get_nodes_in_group("poi_signs"):
		var point: Vector2 = game.exploration.POIS[str(sign.get_meta("poi"))].position
		aligned_landmarks = aligned_landmarks and Vector2(sign.position.x, sign.position.z).distance_to(point) < 0.01
	check(aligned_landmarks, "discoverable 3D landmarks share their actual positions with the map instead of duplicated coordinates")
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	game.player.position = Vector3(-5, 0, 8)
	await frames(3)
	var known: int = game.exploration.visited.size()
	var old_xp: int = game.session.xp
	var clock: float = game.session.minute
	await tap(KEY_M)
	var location: Vector3 = game.player.position
	key(KEY_D, true)
	await frames(20)
	key(KEY_D, false)
	check(game.map_open and not game.simulation_paused() and game.session.minute > clock and game.player.position.distance_to(location) < 0.01, "map keeps time running but prevents the survivor from moving")
	check(game.map_panel.position.y >= 86 and game.map_panel.position.y + game.map_panel.size.y <= 316, "map leaves live infection and XP HUD visible while fitting above controls")
	check(game.exploration.visited.size() == known and game.session.xp == old_xp, "reading a map does not reveal nearby terrain or farm exploration XP")
	var enemy = game.enemies[0]
	enemy.position = game.player.position + Vector3(0.7, 0, 0)
	game.player.immunity = 0
	var health: int = game.player.health
	enemy.cooldown = 0
	enemy.set_physics_process(true)
	await frames(55)
	enemy.set_physics_process(false)
	check(game.player.health < health, "consulting map leaves survivor vulnerable to actual enemy attacks")
	var unknown := Vector2(14, 13)
	check(not game.exploration.terrain_visited(unknown), "distant terrain begins unknown")
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = game.map_panel.position + game.map_panel.world_to_map(unknown)
	root.push_input(click, true)
	await frames(2)
	click = click.duplicate()
	click.pressed = false
	root.push_input(click, true)
	await frames(2)
	check(game.exploration.has_waypoint and game.exploration.waypoint.distance_to(unknown) < 0.3 and not game.exploration.terrain_visited(unknown), "map click places waypoint inside unknown terrain without revealing it")
	await tap(KEY_M)
	game.player.stun_time = 0
	game.session.award_xp("explore", 100)
	await tap(KEY_K)
	var paused_time: float = game.session.minute
	var enemy_position: Vector3 = enemy.position
	enemy.set_physics_process(true)
	var denied_xp: int = game.session.xp
	check(not game.session.buy_skill("survival_2") and game.session.xp == denied_xp, "skill prerequisites are enforced before spending XP")
	game.skills_panel.buttons.survival_1.pressed.emit()
	await frames(40)
	check(game.skills_open and game.simulation_paused() and game.session.minute == paused_time and enemy.position == enemy_position, "skills panel freezes both survival time and active infected")
	check(game.session.has_skill("survival_1") and game.session.xp < denied_xp, "survival passive can be bought during an outing through the actual skill button")
	await tap(KEY_K)
	enemy.set_physics_process(false)
	var hunger: float = game.session.hunger
	await frames(60)
	check(game.session.hunger < hunger and hunger - game.session.hunger < 0.095, "first survival skill reduces need drain without abolishing it")
	var manual
	for item in game.pickups:
		if item.get_meta("kind") == "manual_combat":
			manual = item
			break
	check(manual != null, "special-skill manual is a real world pickup")
	game.player.position = manual.position + Vector3(0, 0, 0.5)
	await frames(2)
	await tap(KEY_F)
	check(game.session.inventory.manual_combat == 1 and not manual.visible and not game.session.has_skill("combat_special"), "carried manual occupies backpack space but does not grant its skill in the field")
	var xp_before_death: int = game.session.xp
	game.player.immunity = 0
	game.player.take_damage(1000)
	await frames(2)
	await tap(KEY_ENTER)
	check(game.session.inventory.manual_combat == 0 and game.session.stash.manual_combat == 0 and game.session.xp >= xp_before_death and game.session.has_skill("survival_1"), "ordinary death loses an undelivered manual while retaining XP and active common skills")
	game.start_outing()
	var second_manual
	for item in game.pickups:
		if item.get_meta("kind") == "manual_stealth":
			second_manual = item
			break
	game.player.position = second_manual.position + Vector3(0, 0, 0.5)
	await frames(2)
	await tap(KEY_F)
	game.player.position = game.BASE + Vector3(0, 0, 0.6)
	game.interact_nearest()
	var study_xp: int = game.session.xp
	await tap(KEY_K)
	game.skills_panel.buttons.stealth_special.pressed.emit()
	check(game.session.has_skill("stealth_special") and game.session.stash.manual_stealth == 0 and game.session.xp == study_xp, "delivered manual is studied in shelter for a special skill without an XP charge")
	game.session.stash.manual_workshop = 1
	game.skills_panel.buttons.workshop_special.pressed.emit()
	await tap(KEY_K)
	game.session.stash.scrap = 1
	game.session.firearm_durability = 20
	game._update_hud()
	check(not game.hud.repair_gun_button.disabled and game.hud.repair_gun_button.text.contains("1 suc."), "workshop manual's one-scrap repair is available through the live shelter interface")
	game.hud.repair_gun_button.pressed.emit()
	check(game.session.firearm_durability == 100 and game.session.stash.scrap == 0, "discounted workshop repair consumes exactly one deposited scrap")
	game.start_outing()
	var special = game.find_infected("special")
	if special == null:
		special = game.spawn_special(Vector3(4, 0, 8))
	game.player.position = special.position + Vector3(0.7, 0, 0)
	game.player.immunity = 0
	game.special_rng.seed = 2
	for _i in range(12):
		if game.session.infection <= 0:
			game.player.health = 100
			game.session.health = 100
			game.player.immunity = 0
			game.enemy_attack(special)
	check(game.session.infection > 0 and game.hud.campaign_label.text.contains("INFECÇÃO"), "some special bites infect and display the indicator immediately")
	var infection: float = game.session.infection
	game.player.immunity = 0
	game.player.take_damage(1000)
	await frames(2)
	var disease_during_defeat: float = game.session.infection
	await frames(30)
	check(game.finished and game.session.infection > disease_during_defeat, "ordinary defeat feedback does not silently suspend an ongoing infection")
	await tap(KEY_ENTER)
	check(game.is_home() and game.session.infection >= infection and not game.session.permadead, "ordinary combat death does not cure infection or end the protagonist permanently")
	var home_health: float = game.session.health
	await frames(120)
	check(game.session.infection > infection and game.session.health < home_health, "infection progresses and drains health even inside idle shelter")
	game.session.stash.cure = 1
	await tap(KEY_4)
	check(game.session.infection == 0 and game.session.immunity_minutes > 2 * 1440, "rare cure removes infection completely and grants multi-day temporary immunity")
	check(not game.session.try_infect(0), "temporary immunity blocks even a guaranteed infectious roll")
	# Save and restart through the existing integrated checkpoint path, never user saves.
	var checkpoint := "res://output/validation/campaign-runtime.json"
	check(game.save_game(checkpoint) == OK, "campaign checkpoint saves stash, exploration, XP, skills and immunity")
	var saved_xp: int = game.session.xp
	game.session.xp = 0
	game.exploration.clear_waypoint()
	check(game.load_game(checkpoint) == OK and game.session.xp == saved_xp and game.exploration.has_waypoint and game.session.immunity_minutes > 0, "checkpoint reload restores durable campaign and arbitrary waypoint together")
	game.session.immunity_minutes = 0
	game.session.try_infect(0)
	game.session.infection = 99.999
	await frames(6)
	check(game.session.permadead and game.finished and not game.player.active and game.ending_panel.get_node("EndingText").text.contains("DEFINITIVA"), "terminal infection ends the unique protagonist's run with explicit permanent-death feedback")
	await tap(KEY_ENTER)
	check(game.finished and game.session.permadead and game.load_game(checkpoint) != OK, "ordinary recovery and checkpoint loading cannot undo permanent death in the ended run")
	DirAccess.remove_absolute(checkpoint)
	done()
