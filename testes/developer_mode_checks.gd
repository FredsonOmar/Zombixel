extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
var game
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)
func frames(count: int) -> void:
	for _i in range(count): await physics_frame
	await process_frame
func key(code: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = down
		root.push_input(event, true)
		await frames(2)
func finish() -> void:
	if is_instance_valid(game): game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func run() -> void:
	create_timer(80).timeout.connect(func(): push_error("DEV MODE TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	check(not game.start_in_developer_mode, "campaign defaults to normal play")
	game.start_in_developer_mode = true
	game.automatic_persistence = false
	game.seed_override = 812
	root.add_child(game)
	current_scene = game
	await frames(8)
	check(game.has_method("is_developer_mode") and game.has_method("set_developer_mode"), "production root exposes an explicit isolated developer mode")
	if not game.has_method("is_developer_mode"):
		await finish()
		return
	check(game.is_developer_mode(), "explicit developer launch starts with developer mode enabled")
	check(not game.automatic_persistence, "developer launch cannot read or automatically overwrite normal progress")
	check(game.session.skills.size() == game.session.SKILLS.size(), "every skill including physical-manual specializations starts unlocked")
	check(game.session.has_map() and game.session.inventory.radio == 1 and game.session.bag_count() <= game.session.capacity, "developer kit includes map radio and usable supplies within inventory capacity")
	check(game.session.weapon_durability("melee") == 100 and game.session.weapon_durability("firearm") == 100 and game.session.weapons.melee.handling == 1 and game.session.weapons.firearm.handling == 1, "both weapons start intact with their individual handling improvements")
	check(not game.campaign.shelter.is_empty() and game.session.shelter_built and game.session.storage_level == 3 and game.session.stash.scrap > 0, "real shelter workshop and maximum shared storage are available in developer sandbox")
	check(game.campaign._equivalent(game.campaign.to_dict(), game.campaign.to_dict()) and game.campaign.get_script().new().apply_dict(game.campaign.to_dict()) == OK, "developer sandbox remains valid campaign data rather than corrupting model invariants")
	check(not game.session.in_shelter, "developer starts in the actual world instead of pretending to be inside the shelter")
	var quiet_labels := true
	for label: Label3D in game.environment_stream.find_children("*", "Label3D", true, false):
		quiet_labels = quiet_labels and label.modulate.a == 0.0
	check(quiet_labels, "clean play suppresses floating room and building debug labels without deleting their source nodes")
	game.session.weapons.firearm.durability = 30
	var scrap: int = game.session.stash.scrap
	game.repair("firearm")
	check(game.session.weapon_durability("firearm") == 100 and game.session.stash.scrap == scrap, "developer workshop repair works outdoors without consuming supplies")
	game.session.inventory.ammo = 0
	game.combat.magazine = 0
	await key(KEY_F6)
	check(game.combat.magazine == 4 and game.session.inventory.ammo > 0 and game.session.bag_count() <= 12, "real F6 replenishes developer equipment and ammunition without overfilling")
	await key(KEY_F1)
	check(game.hud.conditions_label.visible and game.hud.help_panel.visible, "real F1 reveals optional details without deleting the existing information")
	await key(KEY_F1)
	check(not game.hud.conditions_label.visible and not game.hud.help_panel.visible and not game.hud.seed_label.visible and game.hud.minimap.visible, "real F1 hides verbose status seed controls but preserves required minimap")
	var path := "res://output/validation/dev-must-not-overwrite.json"
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string("protected fixture")
	file.close()
	check(game.save_campaign(path) == ERR_UNAUTHORIZED and FileAccess.get_file_as_string(path) == "protected fixture", "developer save refuses the exact normal target before opening or overwriting it")
	check(game.load_campaign(path) == ERR_UNAUTHORIZED, "developer mode cannot replace or mutate a normal checkpoint through load")
	game.host_private(29781, "dev-fixture")
	check(not game.network.active, "developer unlocks cannot silently enter or contaminate a normal multiplayer session")
	await key(KEY_F2)
	check(not game.is_developer_mode() and game.session.skills.is_empty() and not game.session.has_map() and game.campaign.shelter.is_empty(), "real F2 returns to the preserved normal campaign without leaking unlocked skills items or shelter")
	var normal: Dictionary = game.campaign.to_dict().duplicate(true)
	game.set_physics_process(false)
	check(game.set_developer_mode(true), "normal session can explicitly enter an isolated developer sandbox")
	game.session.xp = 999
	game.session.inventory.food = 0
	check(game.set_developer_mode(false) and game.campaign.to_dict() == normal, "leaving developer sandbox restores exact normal progress rather than saving its test mutations")
	game._show_notice("Ação indisponível.")
	game.hud.refresh()
	game.hud._notice_until = Time.get_ticks_msec() - 1
	game.hud._process(0)
	check(not game.hud.notice_label.visible, "test action feedback can expire without deleting the root message")
	game._show_notice("Ação indisponível.")
	game.hud._process(0)
	check(game.hud.notice_label.visible, "repeating the same real action makes its expired feedback visible again")
	DirAccess.remove_absolute(path)
	if DisplayServer.get_name() != "headless":
		game.set_developer_mode(true)
		game.hud.refresh()
		await frames(3)
		RenderingServer.force_draw()
		check(root.get_texture().get_image().save_png("res://output/validation/developer-clean-hud.png") == OK, "fresh graphical capture shows actual clean developer gameplay")
	await finish()
