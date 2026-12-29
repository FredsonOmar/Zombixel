extends SceneTree
## Real production HUD pointer input; fixture supplies only root-owned context/authority.
const HudChecks = preload("res://testes/full_campaign_hud_checks.gd")
var passed: Array[String] = []
var failed: Array[String] = []

class ShelterWorld extends HudChecks.FixtureWorld:
	var context: Dictionary = {}
	var survivor_status := "active"
	func local_record() -> Dictionary:
		return {"map": map_model, "status": survivor_status, "sleeping": false}
	func shelter_context() -> Dictionary:
		return context.duplicate(true)
	func shelter_action(op: String) -> void:
		calls.append(["shelter_action", op])

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, message: String) -> void:
	(passed if ok else failed).append(message)
	print(("PASS " if ok else "FAIL ") + message)

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func click_control(control: Control) -> void:
	var at := control.get_global_rect().get_center()
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	root.push_input(motion, true)
	await process_frame
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = at
		event.global_position = at
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		root.push_input(event, true)
		await process_frame
	await process_frame

func setup_world(world) -> void:
	world.session = load("res://codigo/sistema/full_session.gd").new()
	world.campaign = HudChecks.FixtureCampaign.new()
	world.campaign.layout = load("res://codigo/mundo/world_layout.gd").new()
	world.campaign.layout.generate(20261024)
	world.map_model = load("res://codigo/mundo/campaign_map.gd").new()
	world.map_model.configure(world.campaign.layout)
	world.player = HudChecks.FixturePlayer.new()
	world.add_child(world.player)
	root.add_child(world)

func reveal(hud, control: Control) -> void:
	hud.shelter_scroll.ensure_control_visible(control)
	await process_frame
	await process_frame

func test_action_controls(hud, world) -> void:
	check(hud.inventory_counts.has("bed") and hud.transfer_buttons.has("bed") and hud.stock_counts.has("bed") and hud.quantity_inputs.has("bed") and hud.withdraw_buttons.has("bed"), "bed is a regular localized inventory, transfer and stock item")
	world.context = {"building": "house-a", "title": "Casa do teste", "checked": 3, "total": 3, "infected": 0, "bed": true, "bed_count": 1, "active": true, "shared_active_title": "Casa do teste", "entry_id": "door-a", "entry_health": 42.0, "entry_reinforced": true, "entry_attacked": false, "can_activate": true, "can_place": true, "can_pickup": true, "can_abandon": true, "can_reinforce": true, "can_repair": true, "can_craft_bed": true, "bed_recipe": {}, "repair_recipe": {}, "stash_count": 0}
	hud.refresh()
	check(hud.shelter_progress_label.text.contains("3/3") and hud.shelter_progress_label.text.contains("Sem infectados") and hud.shelter_bed_label.text.contains("ABRIGO ATIVO"), "completed room checks, no infected and active bed status refresh")
	world.context.infected = true
	hud.refresh()
	check(hud.shelter_progress_label.text.contains("Há infectados") and not hud.shelter_progress_label.text.contains("1 infectados"), "authoritative boolean threat is shown as presence, never a fabricated infected count")
	world.context.infected = 0
	check(hud.shelter_buttons.craft_bed.disabled and hud.shelter_buttons.repair_barricade.disabled, "even optimistic authority flags cannot make unconfigured recipes free")
	check(hud.action_help_panel.visible and hud.shelter_buttons.craft_bed.tooltip_text.contains("Receita"), "shelter exposes unconfigured recipe in contextual help")
	world.context.bed_recipe = {"scrap": 2}
	world.context.repair_recipe = {"scrap": 3}
	hud.refresh()
	check(not hud.shelter_buttons.craft_bed.disabled and not hud.shelter_buttons.repair_barricade.disabled and hud.shelter_recipe_label.text.contains("Sucata ×2") and hud.shelter_recipe_label.text.contains("Sucata ×3"), "configured fixture recipes show actual costs and unlock authorized controls")
	check(not hud.shelter_entry_label.text.contains("door-a") and hud.shelter_entry_label.text.contains("ENTRADA MAIS PRÓXIMA") and hud.shelter_entry_label.text.contains("Reforçada") and hud.shelter_entry_label.text.contains("42") and hud.shelter_entry_label.text.contains("opcional"), "nearest entry without internal ID, HP and optional reinforcement are visible")
	check(hud.shelter_buttons.craft_bed.text.contains("Sucata ×2") and hud.shelter_buttons.repair_barricade.text.contains("Sucata ×3"), "inline prices match fixture")
	check(hud.shelter_buttons.repair_barricade.get_meta("action_description").contains("Sucata ×3"), "contextual help keeps full repair price")
	world.context.repair_hint = "Falta para reparar: Sucata ×1."
	world.context.repair_shortfall = world.context.repair_hint
	world.context.can_repair = false
	hud.refresh()
	check(hud.shelter_buttons.repair_barricade.disabled and not hud.shelter_entry_label.text.contains("door-a") and hud.shelter_entry_label.text.ends_with(world.context.repair_hint), "live repair deficit")
	world.context.erase("repair_hint")
	world.context.erase("repair_shortfall")
	world.context.can_repair = true
	hud.refresh()
	check(not hud.shelter_entry_label.text.contains("Falta para reparar"), "repair deficit clears")
	var inventory: Dictionary = world.session.inventory.duplicate(true)
	for op in ["craft_bed", "place_bed", "pickup_bed", "activate_shelter", "reinforce_entry", "repair_barricade"]:
		await reveal(hud, hud.shelter_buttons[op])
		var before: int = world.calls.size()
		await click_control(hud.shelter_buttons[op])
		check(world.calls.size() == before + 1 and world.calls.back() == ["shelter_action", op] and world.session.inventory == inventory, "actual pointer sends exactly one op-only root command without local resource mutation: " + op)
	world.context.entry_attacked = true
	hud.refresh()
	check(hud.shelter_buttons.repair_barricade.disabled and hud.shelter_entry_label.text.contains("ataque"), "attacked entry blocks repair with visible explanation")
	check(hud.shelter_buttons.repair_barricade.tooltip_text.contains("ataque"), "repair help identifies current attack")
	await reveal(hud, hud.shelter_buttons.repair_barricade)
	var count: int = world.calls.size()
	await click_control(hud.shelter_buttons.repair_barricade)
	check(world.calls.size() == count, "disabled attacked repair never calls root")
	world.context.entry_attacked = false
	hud.refresh()
	await reveal(hud, hud.shelter_buttons.repair_barricade)
	# Authority changes after display, before pointer input: reject stale action locally too.
	world.context.can_repair = false
	await click_control(hud.shelter_buttons.repair_barricade)
	check(world.calls.size() == count and hud.shelter_buttons.repair_barricade.disabled, "action re-reads context instead of trusting stale enabled button")
	world.context.can_repair = true
	world.survivor_status = "dead"
	hud.refresh()
	var all_disabled := true
	for button: Button in hud.shelter_buttons.values():
		all_disabled = all_disabled and button.disabled
	check(all_disabled and hud.shelter_reason_label.text.contains("morte"), "dead local record disables every shelter action with explanation even if root flags are stale")
	check(hud.action_help_label.text.contains("Sobrevivente indisponível"), "dead survivor restriction is visible without hover")
	world.survivor_status = "active"
	world.session.permadead = true
	hud.refresh()
	check(hud.shelter_buttons.craft_bed.disabled and hud.shelter_buttons.abandon_shelter.disabled, "permadeath also gates actions without discarding the shared shelter title")
	check(hud.shelter_shared_label.text.contains("Casa do teste"), "shared team shelter remains visible after individual death")
	world.session.permadead = false
	hud.refresh()

func test_abandon_confirmation(hud, world) -> void:
	var button: Button = hud.shelter_buttons.abandon_shelter
	await reveal(hud, button)
	var count: int = world.calls.size()
	check(not button.disabled, "empty shared depot allows entering abandonment confirmation")
	await click_control(button)
	check(world.calls.size() == count and button.text.contains("Confirmar") and hud.shelter_abandon_label.text.contains("cama"), "first abandonment click shows explicit consequence confirmation without root mutation")
	check(button.tooltip_text.contains("cama") and button.tooltip_text.contains("barricadas"), "abandon confirmation help explains consequences")
	world.context.stash_count = 1
	# Leave stale can_abandon=true deliberately; HUD must fail closed on occupied depot.
	await click_control(button)
	check(world.calls.size() == count and button.disabled and not button.text.contains("Confirmar") and hud.shelter_abandon_label.text.contains("1"), "stale confirmation is invalidated by newly occupied stash even before refresh")
	check(button.tooltip_text.contains("depósito"), "abandon help explains occupied depot")
	world.context.stash_count = 0
	hud.refresh()
	await reveal(hud, button)
	await click_control(button)
	check(world.calls.size() == count and button.text.contains("Confirmar"), "emptying depot requires new first confirmation")
	world.context.building = "house-b"
	hud.refresh()
	check(not button.text.contains("Confirmar"), "moving to another building invalidates abandonment confirmation")
	await click_control(button)
	hud.show_tab("inventory")
	hud.show_tab("shelter")
	await reveal(hud, button)
	check(not button.text.contains("Confirmar") and world.calls.size() == count, "changing tabs cancels pending abandonment without root command")
	await click_control(button)
	hud.close_panels()
	hud.show_tab("shelter")
	await reveal(hud, button)
	check(not button.text.contains("Confirmar"), "closing and reopening resets destructive action confirmation")
	await click_control(button)
	await click_control(button)
	check(world.calls.size() == count + 1 and world.calls.back() == ["shelter_action", "abandon_shelter"] and not button.text.contains("Confirmar"), "two current actual clicks submit abandonment once then reset confirmation")
	world.context.active = false
	world.context.bed = false
	world.context.shared_active_title = ""
	world.context.can_abandon = false
	world.context.can_activate = false
	world.context.reason = "Coloque uma cama."
	hud.refresh()
	check(button.disabled and hud.shelter_bed_label.text.contains("Cama ausente") and hud.shelter_shared_label.text.contains("Nenhum ativo"), "authoritative abandonment completion refreshes bed/shared state without local mutation")
	world.context.checked = 0
	world.context.total = 3
	world.context.infected = 2
	world.context.reason = "Verifique todos os cômodos."
	hud.refresh()
	check(hud.shelter_progress_label.text.contains("0/3") and hud.shelter_buttons.activate_shelter.disabled, "restarted inspection visibly resets room progress and activation availability")

func test_layout(hud) -> void:
	for width in [580.0, 600.0, 360.0]:
		hud.body.size = Vector2(width, 144)
		await process_frame
		await process_frame
		var valid: bool = hud.shelter_scroll.size == Vector2(width, 144) and hud.shelter_list.size.y > 144 and hud.shelter_scroll.get_h_scroll_bar().max_value <= width
		var previous_end := 0.0
		for child: Control in hud.shelter_list.get_children():
			valid = valid and child.position.y >= previous_end - 0.5 and child.size.y >= 18 and child.get_rect().end.x <= width + 0.5
			previous_end = child.get_rect().end.y
			if child is Label:
				valid = valid and child.get_visible_line_count() == child.get_line_count()
		check(valid, "responsive scroll content has visible lines, no horizontal overflow or overlap at width " + str(width))
		for op in hud.shelter_buttons:
			var button: Button = hud.shelter_buttons[op]
			await reveal(hud, button)
			check(hud.shelter_scroll.get_global_rect().encloses(button.get_global_rect()) and button.size.y >= 27 and button.size.x >= 60, "scroll reaches actual non-overlapping button at width %s: %s" % [str(width), op])
		hud.shelter_scroll.scroll_vertical = 0
	hud.body.size = Vector2(580, 144)
	await process_frame
	await process_frame
	if DisplayServer.get_name() != "headless":
		# Captures belong to this isolated project, never user application data.
		var capture_dir := ProjectSettings.globalize_path("res://.regression/state")
		DirAccess.make_dir_recursive_absolute(capture_dir)
		for section in ["overview", "craft_bed", "repair_barricade", "abandon_shelter"]:
			if section == "overview":
				hud.shelter_scroll.scroll_vertical = 0
			else:
				await reveal(hud, hud.shelter_buttons[section])
			await process_frame
			RenderingServer.force_draw(false)
			var image := root.get_texture().get_image()
			var path := capture_dir.path_join("building_shelter_hud_" + section + ".png")
			check(image.save_png(path) == OK, "fresh graphical shelter HUD capture saved: " + section)
			print("SHELTER_CAPTURE ", path)

func test_legacy_context() -> void:
	var world := HudChecks.FixtureWorld.new()
	setup_world(world)
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = world
	root.add_child(hud)
	hud.show_tab("shelter")
	await process_frame
	var disabled := true
	for button: Button in hud.shelter_buttons.values():
		disabled = disabled and button.disabled
	check(disabled and hud.shelter_recipe_label.text.contains("pendente"), "old root without shelter protocol shows disabled pending page without callback errors")
	hud.queue_free()
	world.queue_free()
	await process_frame

func run() -> void:
	create_timer(35).timeout.connect(func(): check(false, "shelter HUD watchdog"); finish())
	root.content_scale_size = Vector2i(640, 360)
	root.size = Vector2i(640, 360)
	var world := ShelterWorld.new()
	setup_world(world)
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = world
	root.add_child(hud)
	await process_frame
	check(hud.pages.has("shelter") and hud.get("shelter_open_button") is Button, "shelter has actual secondary page and visible workshop entry")
	if not hud.pages.has("shelter"):
		hud.queue_free()
		world.queue_free()
		await process_frame
		finish()
		return
	hud.show_tab("workshop")
	await click_control(hud.shelter_open_button)
	check(hud.active_tab == "shelter" and hud.modal.visible and not world.paused, "actual workshop shelter click opens non-pausing shelter page")
	check(hud.nav_buttons.size() == 6 and hud.pages.craft != null and hud.craft_map_button != null and hud.expand_button != null, "all six navigation tabs and original craft/construction controls survive")
	check(hud.shelter_buttons.craft_bed.disabled and hud.shelter_buttons.repair_barricade.disabled and hud.shelter_recipe_label.text.contains("pendente"), "empty recipes explicitly pending and never implicitly free")
	world.context = {"building": "house-a", "title": "Casa do teste", "checked": 1, "total": 3, "infected": 2, "bed": false, "active": false, "reason": "Verifique todos os cômodos.", "shared_active_title": "Hospital da equipe"}
	hud.refresh()
	check(hud.shelter_title_label.text.contains("Casa do teste") and hud.shelter_progress_label.text.contains("1/3") and hud.shelter_progress_label.text.contains("2 infectados"), "room progress and infected count are visible for current building")
	check(hud.shelter_bed_label.text.contains("Cama ausente") and hud.shelter_shared_label.text.contains("Hospital da equipe") and hud.shelter_reason_label.text.contains("Verifique"), "bed missing, shared active title and authority denial remain distinct")
	check(hud.footer.text.contains("ativo") and hud.footer.text.contains("vulnerável"), "shelter page explicitly warns world active and vulnerable")
	await test_action_controls(hud, world)
	await test_abandon_confirmation(hud, world)
	await test_layout(hud)
	hud.queue_free()
	world.queue_free()
	await process_frame
	await test_legacy_context()
	finish()
