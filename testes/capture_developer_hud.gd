extends SceneTree
## Fresh rendered evidence from the configured developer scene, with real UI input.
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
func click(control: Control) -> void:
	var at: Vector2 = control.get_global_rect().get_center()
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	root.push_input(motion, true)
	await process_frame
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = at
		event.global_position = at
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		root.push_input(event, true)
		await frames(2)
func capture(name: String) -> void:
	await frames(3)
	RenderingServer.force_draw()
	check(root.get_texture().get_image().save_png("res://output/validation/developer/"+name+".png") == OK, "fresh production render saved: " + name)
func run() -> void:
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	await frames(3)
	create_timer(100).timeout.connect(func(): push_error("DEVELOPER CAPTURE TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	current_scene = game
	await frames(6)
	DirAccess.make_dir_recursive_absolute("res://output/validation/developer")
	var until: int = Time.get_ticks_msec() + 4400
	while Time.get_ticks_msec() < until: await process_frame
	check(game.is_developer_mode() and not game.hud.conditions_label.visible and not game.hud.seed_label.visible and not game.hud.help_panel.visible and not game.hud.minimap.visible, "configured developer scene has clean default HUD with no verbose overlays")
	check(not game.hud.notice_label.visible, "initial developer instructions expire instead of remaining across the game world")
	await capture("clean")
	await click(game.hud.details_button)
	check(game.hud.conditions_label.visible and game.hud.help_panel.visible, "actual compact corner button restores optional details")
	await capture("details")
	await click(game.hud.details_button)
	game.hud.show_tab("skills")
	var all_unlocked := true
	for button: Button in game.hud.skill_buttons.values():
		all_unlocked = all_unlocked and button.text.contains("Adquirida")
	check(all_unlocked, "actual existing skills panel shows every specialization already acquired")
	await capture("skills")
	game.hud.show_tab("workshop")
	game.session.weapons.firearm.durability = 25
	game.hud.refresh()
	check(not game.hud.repair_buttons.firearm.disabled and not game.session.in_shelter, "actual workshop control is enabled outside the shelter in developer mode")
	var before: int = game.session.stash.scrap
	await click(game.hud.repair_buttons.firearm)
	check(game.session.weapon_durability("firearm") == 100 and game.session.stash.scrap == before, "actual workshop repair click restores weapon without spending sandbox supplies")
	await capture("workshop")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
