extends SceneTree
## Production scene/input/AI integration, not a second combat model fixture suite.
## Run in the regression runner's isolated copy; never access user saves or devices.
var passed: Array[String] = []
var failed: Array[String] = []
var game
var enemy
var origin: Vector3
var enemy_id: String
const SAVE := "res://output/validation/playable-combat-v3.json"

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, message: String) -> void:
	(passed if ok else failed).append(message)
	print(("PASS " if ok else "FAIL ") + message)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame
	# Sample after production callbacks, not physics_frame's previous-frame state.
	await process_frame

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	await frames(1)
	key(code, false)
	await frames(1)

func aim(point: Vector3) -> Vector2:
	var at: Vector2 = game.camera.unproject_position(Vector3(point.x, game.player.position.y, point.z))
	var motion := InputEventMouseMotion.new()
	motion.position = at
	root.push_input(motion, true)
	return at

func click(at: Vector2, button: MouseButton = MOUSE_BUTTON_LEFT) -> void:
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = at
		event.button_index = button
		event.pressed = pressed
		root.push_input(event, true)
		await frames(1)

func clear_enemies() -> void:
	for actor: CharacterBody3D in game.enemies:
		actor.get_parent().get_parent().queue_free()
	game.enemies.clear()
	# Suppress unrelated ambient respawns, preserving real production streaming.
	for building: Dictionary in game.campaign.layout.buildings:
		game.infected_state[str(building.id) + "_guard"] = {"dead": true, "position": building.entrance, "health": 0, "kind": "walker"}

func spawn(offset: Vector3, kind: String = "walker") -> void:
	clear_enemies()
	game._spawn_enemy_record(enemy_id, origin + offset, kind)
	enemy = game.enemies.back()

func reset_combat() -> void:
	game.combat.reset()
	game.session.hunger = 40.0 # Disable natural healing so one AI hit has an exact HP ledger.
	game.session.stamina = game.session.stamina_limit()
	game.player.position = origin
	game.player.velocity = Vector3.ZERO
	game.player.stun_time = 0.0
	game.campaign.set_position(game.local_identity, origin)

func capture(label: String) -> void:
	if DisplayServer.get_name() == "headless" or not OS.get_cmdline_user_args().has("--capture"):
		return
	game.hud.refresh()
	# Flush queued CanvasItem redraws before reading the actual rendered image.
	await process_frame
	RenderingServer.force_draw()
	var path := "res://output/validation/playable-combat-%s.png" % label
	var error := root.get_texture().get_image().save_png(path)
	if error != OK: check(false, "capture failed " + path)
	print("CAPTURE ", path)

func isolate_scene(node: Node) -> void:
	if node.get_script() != null and node.get_script().resource_path == "res://codigo/sistema/expedition_campaign.gd":
		node.start_in_developer_mode = false
		node.automatic_persistence = false
		node.seed_override = 812

func _run() -> void:
	node_added.connect(isolate_scene)
	create_timer(90).timeout.connect(func(): push_error("PLAYABLE COMBAT TIMEOUT"); quit(1))
	root.content_scale_size = Vector2i(640, 360)
	root.size = Vector2i(1280, 720)
	if DisplayServer.get_name() != "headless":
		root.set_flag(Window.FLAG_NO_FOCUS, true)
		root.mouse_passthrough = true
	await frames(2)
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.seed_override = 812
	game.automatic_persistence = false
	root.add_child(game)
	game.hud.set_details_visible(true)
	current_scene = game
	clear_enemies()
	enemy_id = str(game.campaign.layout.buildings[0].id) + "_guard"
	await frames(8)
	origin = game.player.position
	check(game.get_script().resource_path == "res://codigo/sistema/expedition_campaign.gd" and game.is_physics_processing(), "configured playable scene runs the actual root simulation")
	await _mouse_and_melee()
	await _reload()
	await _actions()
	await _retired_target_hud()
	await _status_feedback()
	await _awareness_and_panels()
	await _checkpoint_and_restart()
	game.free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _mouse_and_melee() -> void:
	spawn(Vector3(2.0, 0, 0), "runner")
	enemy.cooldown = 20.0
	await frames(2)
	var at := aim(enemy.position)
	check(game.player.aim_direction.dot(Vector3.RIGHT) > 0.98, "logical mouse motion projects through the live oblique camera into world aim")
	var health: int = enemy.health
	var rounds: int = game.combat.magazine
	await click(at)
	check(enemy.health == health - 35 and game.combat.magazine == rounds - 1, "real left mouse press fires one ray hit and spends exactly one loaded round")
	reset_combat()
	spawn(Vector3(1.2, 0, 0))
	enemy.cooldown = 20.0
	await frames(2)
	aim(enemy.position)
	health = enemy.health
	var wear: float = game.session.weapon_durability("melee")
	key(KEY_SPACE, true)
	await frames(3)
	check(game.combat.swing_pending and enemy.health == health and game.session.weapon_durability("melee") == wear, "mapped melee key enters visible windup without premature damage or wear")
	key(KEY_SPACE, false)
	await frames(12)
	check(enemy.health == health - 25 and game.session.weapon_durability("melee") == wear - 4 and not game.combat.swing_pending, "production root tick applies one melee impact and one wear charge after windup")
	await frames(30)
	check(enemy.health == health - 25 and game.combat.swing_remaining == 0.0 and game.session.weapon_durability("melee") == wear - 4, "melee recovery cannot repeat impact on a held or released input edge")

func _reload() -> void:
	reset_combat()
	spawn(Vector3(0.9, 0, 0))
	enemy.cooldown = 0.0
	game.combat.magazine = 0
	game.session.inventory.ammo = 7
	await frames(2)
	var health: float = game.session.health
	await tap(KEY_R)
	var remaining: float = game.combat.reload_remaining
	check(remaining > 0 and game.combat.magazine == 0 and game.session.inventory.ammo == 7, "R begins a vulnerable timed reload without reserving or spending ammunition")
	check(game.hud.help_label.text.contains("Recarregando") and game.hud.help_label.text.contains("%.1fs" % remaining) and game.hud.help_label.text.contains("vulnerável"), "live HUD displays reload countdown and vulnerability instead of static controls")
	await capture("reload")
	await frames(6)
	check(game.combat.reload_remaining < remaining and game.hud.help_label.text.contains("%.1fs" % game.combat.reload_remaining), "reload feedback advances with production simulation time")
	await frames(45)
	check(game.session.health == health - 12 and game.combat.reload_remaining == 0.0 and game.combat.magazine == 0 and game.session.inventory.ammo == 7, "actual spawned infected impact cancels reload with single damage and no ammunition spent")
	clear_enemies()
	reset_combat()
	await tap(KEY_R)
	await frames(150)
	check(game.combat.magazine == 4 and game.session.inventory.ammo == 3 and game.combat.reload_remaining == 0, "uninterrupted reload completes through the real root and spends only loaded rounds")

func _actions() -> void:
	reset_combat()
	clear_enemies()
	game.session.skills["combat_heavy"] = true
	key(KEY_SPACE, true)
	await frames(8)
	check(game.combat.mode == "charge" and game.hud.help_label.text.contains("Solte [Espaço]") and game.hud.help_label.text.contains("vulnerável"), "HUD prioritizes held heavy preparation and release guidance")
	await capture("heavy")
	await frames(22)
	key(KEY_SPACE, false)
	await frames(26)
	check(game.combat.mode == "idle" and game.combat.swing_kind == "heavy" and game.combat.swing_remaining == 0, "held heavy release finishes without retaining charge or queuing another swing")
	game.session.skills.erase("combat_heavy")
	reset_combat()
	spawn(Vector3(1.2, 0, 0))
	enemy.knock_down(3.5)
	await frames(2)
	aim(enemy.position)
	game.hud.refresh()
	check(game.hud.help_label.text.contains("Finalizar infectado caído"), "live downed target exposes contextual finish guidance")
	await tap(KEY_E)
	check(game.combat.mode == "finish" and game.hud.help_label.text.contains("Finalizando") and game.hud.help_label.text.contains("%.1fs" % game.combat.action_remaining), "HUD exposes actual finish progress timer")
	await capture("finish")
	await frames(70)
	check(game.enemies.is_empty() and game.combat.mode == "idle", "production finish completion removes the real infected and returns to idle")
	reset_combat()
	spawn(Vector3(0.9, 0, 0))
	game.session.skills["combat_counter"] = true
	await frames(2)
	aim(enemy.position)
	# Wait for the actual telegraph, then dodge in its perfect timing interval.
	for _i in range(60):
		if enemy.attack_pending and enemy.attack_time <= 0.145: break
		await frames(1)
	var health: float = game.session.health
	await tap(KEY_Q)
	await frames(5)
	check(game.combat.counter_remaining > 0 and game.session.health == health and game.combat.counter_target == enemy and game.hud.help_label.text.contains("Janela"), "actual enemy impact during perfect dodge opens visible counter window without damage")
	check(game.combat.dodge_remaining > 0.0 and not game.combat._can_counter(enemy) and game.hud.help_label.text.contains("aproxime-se e mire") and not game.hud.help_label.text.contains("Contra-atacar"), "backward dodge outside reach shows guidance rather than premature counter shortcut")
	await capture("counter_reposition")
	# Let the real dodge/recovery clocks expire, then establish reachable
	# fixture geometry without changing the granted counter timer or target.
	for _i in range(24):
		if game.combat.dodge_remaining == 0.0 and game.combat.melee_cooldown == 0.0: break
		await frames(1)
	game.player.position = origin
	game.player.velocity = Vector3.ZERO
	enemy.position = origin + Vector3(0.9, 0, 0)
	aim(enemy.position)
	await frames(2)
	check(game.combat.counter_remaining > 0.0 and game.combat.dodge_remaining == 0.0 and game.combat.melee_cooldown == 0.0 and game.combat._can_counter(enemy) and game.session.health == health and game.hud.help_label.text.contains("Contra-atacar") and game.hud.help_label.text.contains("Janela"), "recovered survivor within reach and aimed at attacker exposes live counter shortcut")
	await capture("counter")
	await frames(60)
	check(game.combat.counter_remaining == 0 and not game.hud.help_label.text.contains("Janela") and not game.hud.help_label.text.contains("Contra-atacar"), "expired counter opportunity leaves no stale HUD progress")

func _retired_target_hud() -> void:
	for block: String in ["pause", "skills", "inventory", "stun"]:
		reset_combat()
		spawn(Vector3(1.0, 0, 0))
		enemy.cooldown = 20.0
		enemy.knock_down(3.5)
		await frames(2)
		aim(enemy.position)
		await tap(KEY_E)
		check(game.combat.mode == "finish", "live retirement fixture starts a real finish: " + block)
		var old_action: float = game.combat.action_remaining
		var old_wear: float = game.session.weapon_durability("melee")
		var old_health: int = enemy.health
		# Freeze the observation within one simulation frame. Panel entry normally
		# interrupts a finish; exercise a target retirement observed while the panel
		# is already open, before its next authoritative reconciliation.
		game.enemies.erase(enemy)
		if block == "pause": game.paused = true
		elif block == "skills":
			game.skills_open = true
			game.hud.active_tab = "skills"
		elif block == "inventory": game.hud.active_tab = "inventory"
		else: game.player.stun_time = 1.0
		if block in ["skills", "inventory"]:
			game.hud.modal.visible = true
			for tab in game.hud.pages: game.hud.pages[tab].visible = tab == block
		game.hud.refresh()
		game.enemies.append(enemy)
		game.hud.refresh()
		var label: Label = game.hud.help_label
		var reason: String = "PAUSADO" if block == "pause" else "HABILIDADES" if block == "skills" else "[Esc]" if block == "inventory" else "Atordoado"
		check(label.text.contains("alvo indisponível") and label.text.contains(reason) and not label.text.contains("Finalizando"), "production HUD keeps retirement reason and blocked guidance: " + block)
		var fits := true
		for line: String in label.text.split("\n"):
			fits = fits and label.get_theme_font("font").get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x <= label.size.x
		check(fits and label.text.split("\n").size() == 2, "retired target guidance fits two production HUD rows: " + block)
		check(game.combat.action_remaining == old_action and game.session.weapon_durability("melee") == old_wear and enemy.health == old_health, "live HUD observation preserves pending action and resources: " + block)
		# Capture the exact HUD state without advancing physics or presenting a fake kill.
		if DisplayServer.get_name() != "headless" and OS.get_cmdline_user_args().has("--capture"):
			var previous_mode: int = game.process_mode
			game.process_mode = Node.PROCESS_MODE_DISABLED
			await process_frame
			await process_frame
			RenderingServer.force_draw()
			await RenderingServer.frame_post_draw
			var path := "res://output/validation/playable-combat-retired-%s.png" % block
			if root.get_texture().get_image().save_png(path) != OK: check(false, "capture failed " + path)
			print("CAPTURE ", path)
			game.process_mode = previous_mode
			check(game.combat.action_remaining == old_action and label.text.contains("alvo indisponível"), "rendered HUD state remains frozen: " + block)
		game.paused = false
		game.skills_open = false
		game.hud.close_panels()
		game.player.stun_time = 0.0
		await frames(2)
		check(game.combat.mode == "idle" and enemy.health == old_health and game.session.weapon_durability("melee") == old_wear, "production tick cancels restored retired target without damage or wear: " + block)
	clear_enemies()
	reset_combat()

func _status_feedback() -> void:
	clear_enemies()
	reset_combat()
	for phase in range(3):
		game.campaign.elapsed_minutes = phase * 360.0
		game.hud.refresh()
		var title: String = ["Calmo", "Vento", "Agitado"][game.condition_index()]
		check(game.hud.conditions_label.text.contains(title), "live status presents the shared six-hour condition " + title)
	for stage: Dictionary in [{"value": 1.0, "title": "Inicial"}, {"value": 35.0, "title": "Grave"}, {"value": 80.0, "title": "Terminal"}]:
		game.session.infection = stage.value
		game.hud.refresh()
		check(game.hud.conditions_label.text.contains(stage.title) and game.hud.conditions_label.text.contains("%.1f%%" % stage.value), "infection status names " + stage.title + " stage alongside its percentage")
		await capture(String(stage.title).to_lower())
	var label: Label = game.hud.conditions_label
	var font: Font = label.get_theme_font("font")
	var font_size: int = label.get_theme_font_size("font_size")
	var lines: PackedStringArray = label.text.split("\n")
	var fits := lines.size() == 2 and label.get_line_count() == 2 and label.get_visible_line_count() == 2
	for line: String in lines:
		fits = fits and font.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x <= label.size.x
	check(fits and label.get_line_height() * label.get_line_count() <= label.size.y and game.hud.status_panel.get_global_rect().encloses(label.get_global_rect()) and not label.get_global_rect().intersects(game.hud.seed_label.get_global_rect()) and label.position.y >= game.hud.health_bar.position.y + game.hud.health_bar.size.y, "status content fits exactly two actual font rows inside 640x360 without vital bar or seed overlap")
	game.session.infection = 0.0
	game.session.immunity_minutes = 60.0
	game.hud.refresh()
	check(game.hud.conditions_label.text.contains("IMUNIDADE") and not game.hud.conditions_label.text.contains("Terminal"), "recovered survivor status replaces the stale infection stage with immunity")
	game.session.immunity_minutes = 0.0
	game.hud.refresh()
	check(game.hud.conditions_label.text.contains("SAUDÁVEL") and not game.hud.conditions_label.text.contains("IMUNIDADE"), "healthy status clears expired immunity and previous disease feedback")

func _awareness_and_panels() -> void:
	reset_combat()
	spawn(Vector3(12, 0, 0))
	await frames(2)
	var sound := origin + Vector3(10, 0, 3)
	var before: Vector3 = enemy.position
	game.emit_noise(sound, 8.0)
	await frames(12)
	check(enemy.alert_state == "investigate" and enemy.investigation_target.is_equal_approx(sound) and enemy.position.distance_to(sound) < before.distance_to(sound), "real spawned AI investigates the supplied noise origin outside visual range")
	spawn(Vector3(4, 0, 0), "runner")
	await frames(8)
	check(enemy.alert_state == "confirm" and enemy.confirm_time > 0 and enemy.status.text.contains("CONFIRMANDO"), "real runner confirms a visible survivor before charging with visible actor feedback")
	await frames(35)
	check(enemy.alert_state == "chase" and enemy.position.distance_to(origin) < 4, "runner confirmation completes into actual pursuit rather than remaining a model flag")
	reset_combat()
	spawn(Vector3(0.9, 0, 0))
	await frames(2)
	await tap(KEY_K)
	var clock: float = game.campaign.minute
	var health: float = game.session.health
	var windup: float = enemy.attack_time
	await frames(45)
	check(game.skills_open and game.campaign.minute == clock and game.session.health == health and enemy.attack_time == windup and game.hud.help_label.text.contains("HABILIDADES"), "skills consultation pauses the live campaign and nearby attacking AI with panel guidance")
	await tap(KEY_K)
	# Reserve fixture space explicitly; earlier reload tests may fill all twelve slots.
	check(game.session.inventory.food > 0, "combat map fixture has a carried food unit available to reserve recipe space")
	game.session.inventory.food -= 1
	check(game.session.add_item("paper", 1) == 1 and game.session.add_item("pencil", 1) == 1 and game.session.bag_count() <= 12, "combat map fixture supplies legal carried paper and pencil without overflowing the backpack")
	game.command({"op": "craft_map"})
	check(game.session.has_map() and game.session.inventory.paper == 0 and game.session.inventory.pencil == 0 and game.session.bag_count() <= 12, "real map vulnerability test carries a production-crafted physical map")
	await tap(KEY_M)
	clock = game.campaign.minute
	var at: Vector3 = game.player.position
	key(KEY_D, true)
	await frames(48)
	key(KEY_D, false)
	check(game.map_open and game.campaign.minute > clock and game.session.health < health and game.player.position.distance_to(at) < 0.03, "full map stops movement but leaves the real survivor vulnerable to active enemy impact")
	check(not game.hud.help_label.text.contains("Contra-atacar") and not game.hud.help_label.text.contains("Finalizando"), "panel consultation never shows stale contextual combat progress")
	await tap(KEY_M)

func _checkpoint_and_restart() -> void:
	clear_enemies()
	reset_combat()
	game.session.skills["combat_heavy"] = true
	game.combat.magazine = 1
	game.session.inventory.ammo = 3
	key(KEY_SPACE, true)
	await frames(6)
	check(game.save_campaign(SAVE) == OK and game.combat.mode == "charge", "real file checkpoint can be saved during a held preparation without mutating it")
	key(KEY_SPACE, false)
	await frames(2)
	game.combat.magazine = 0
	check(game.load_campaign(SAVE) == OK, "production root reloads the explicitly isolated combat checkpoint")
	await frames(4)
	check(game.combat.magazine == 1 and game.session.inventory.ammo == 3 and game.combat.mode == "idle" and not game.combat.swing_pending and not game.pressed_attack and game.hud.active_tab.is_empty(), "load restores ammunition but clears held charge queued impact input and modal transients")
	await frames(40)
	check(game.combat.magazine == 1 and game.combat.swing_remaining == 0, "post-load production ticks do not replay a saved attack or manufacture loaded ammunition")
	for path: String in [SAVE, SAVE + ".host.json"]: DirAccess.remove_absolute(path)
	game.campaign.ended = true
	await frames(2)
	await tap(KEY_N)
	check(game.pending_checkpoint == "new" and game.hud.help_label.text.contains("ENCERRADA"), "ended campaign requires the first explicit N restart confirmation")
	await tap(KEY_N)
	game = current_scene
	await frames(8)
	check(not game.campaign.ended and game.pending_checkpoint.is_empty() and game.combat.mode == "idle" and game.hud.active_tab.is_empty(), "second N starts a genuinely fresh scene with clean combat and HUD state")
	game.automatic_persistence = false
