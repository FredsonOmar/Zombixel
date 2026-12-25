extends SceneTree
## Production HUD, real pointer input; world fixture owns all travel authority.
const HudChecks = preload("res://testes/full_campaign_hud_checks.gd")
var passed: Array[String] = []
var failed: Array[String] = []

class AllyWorld extends HudChecks.FixtureWorld:
	var context: Dictionary = {"rows": [], "message": "", "has_shelter": false, "events_enabled": true}
	func ally_context() -> Dictionary:
		return context.duplicate(true)
	func ally_action(action: String, id: String) -> void:
		calls.append(["ally_action", action, id])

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

func test_page(hud, world) -> void:
	check(hud.nav_buttons.keys() == ["inventory", "stock", "craft", "workshop", "network", "skills"], "six main navigation tabs preserved exactly")
	check(not hud.modal.visible and not hud.help_panel.visible and hud.status_panel.size.y == 32, "allies never adds a permanent gameplay overlay")
	hud.show_tab("shelter")
	await process_frame
	await process_frame
	hud.shelter_scroll.ensure_control_visible(hud.ally_open_button)
	await process_frame
	await process_frame
	check(hud.shelter_scroll.get_global_rect().encloses(hud.ally_open_button.get_global_rect()), "shelter entry is reachable inside existing scroll without overlap")
	await click_control(hud.ally_open_button)
	check(hud.active_tab == "allies" and hud.modal.visible and not world.paused, "real shelter entry opens non-pausing allies page")
	check(hud.ally_provisional_label.text.contains("PROVISÓRIO") and hud.ally_provisional_label.text.contains("especialidades"), "page clearly labels provisional visual and absent specialties")
	check(hud.ally_empty_label.text == "Nenhum aliado NPC registrado; recrutamento ainda não implementado" and hud.ally_empty_label.is_visible_in_tree(), "empty roster explicitly states no NPCs or implemented recruitment")
	check(hud.ally_buttons.is_empty() and world.calls.is_empty(), "no recruitment buttons or gameplay/microphone commands on empty page")
	check(hud.body.get_global_rect().encloses(hud.ally_scroll.get_global_rect()) and hud.modal.get_global_rect().end == Vector2(622, 314), "allies page stays inside unchanged 640x360 modal layout")
	hud.close_panels()
	hud.show_tab("allies")
	check(hud.active_tab == "allies", "root J/F routing can open page through show_tab without HUD key handler")

func test_legacy() -> void:
	var world := HudChecks.FixtureWorld.new()
	setup_world(world)
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = world
	root.add_child(hud)
	hud.show_tab("shelter")
	check(not hud.ally_open_button.visible, "legacy world without API safely hides allies entry")
	hud.close_panels()
	hud.show_tab("allies")
	check(hud.active_tab.is_empty() and not hud.modal.visible, "legacy world denies direct allies page without callback errors")
	hud.queue_free()
	world.queue_free()
	await process_frame

func reveal(hud, control: Control) -> void:
	hud.ally_scroll.ensure_control_visible(control)
	await process_frame
	await process_frame

func test_roster(hud, world) -> void:
	var rows: Array[Dictionary] = []
	for i in range(8):
		rows.append({"id": "npc-%d" % i, "name": "Aliado %d" % i, "state": "travelling", "status": "A caminho do abrigo", "nearby": i == 0, "can_send": true, "can_call_local": true, "can_call_radio": true, "can_rescue": true, "approx": "ao norte do hospital", "remaining": 12.5})
	world.context = {"rows": rows, "message": "SOS · localização aproximada: ao norte do hospital", "has_shelter": true, "events_enabled": true}
	hud.refresh()
	await process_frame
	await process_frame
	check(hud.ally_buttons.size() == 8, "authoritative roster creates one action group per ally")
	if hud.ally_buttons.size() != 8:
		return
	check(not hud.ally_empty_label.visible and hud.ally_list.size.y > hud.ally_scroll.size.y, "nonempty roster replaces empty state with vertically scrolling rows")
	check(hud.footer.text == world.context.message and hud.ally_summary_label.text.contains("Abrigo ativo"), "persistent SOS feedback and shared shelter status stay in allies page")
	check(hud.ally_rows["npc-0"].status.text.contains("restantes") and hud.ally_rows["npc-0"].status.text.contains("Próximo") and hud.ally_rows["npc-0"].location.text == "SOS · Local aproximado: ao norte do hospital", "travel progress, proximity and approximate textual SOS use supplied context")
	# Exercise actual wheel input as well as programmatic reachability below.
	var at: Vector2 = hud.ally_scroll.get_global_rect().get_center()
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	root.push_input(motion, true)
	await process_frame
	for i in range(4):
		for down in [true, false]:
			var wheel := InputEventMouseButton.new()
			wheel.position = at
			wheel.global_position = at
			wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
			wheel.pressed = down
			root.push_input(wheel, true)
			await process_frame
	check(hud.ally_scroll.scroll_vertical > 0, "actual mouse wheel scrolls allies roster")
	var inventory: Dictionary = world.session.inventory.duplicate(true)
	for action in ["send", "call_local", "call_radio", "rescue"]:
		var button: Button = hud.ally_buttons["npc-0"][action]
		await reveal(hud, button)
		var before: int = world.calls.size()
		await click_control(button)
		check(world.calls.size() == before + 1 and world.calls.back() == ["ally_action", action, "npc-0"], "real pointer delegates exact authorized ally action: " + action)
		check(world.session.inventory == inventory and world.voice == null, "ally action never mutates inventory or starts microphone: " + action)
		var key: String = {"send": "can_send", "call_local": "can_call_local", "call_radio": "can_call_radio", "rescue": "can_rescue"}[action]
		world.context.rows[0][key] = false
		# Deliberately no refresh before the real click: UI permission is stale.
		before = world.calls.size()
		await click_control(button)
		check(world.calls.size() == before and hud.ally_buttons["npc-0"][action].disabled, "stale permission is reconsulted on actual click: " + action)
		await click_control(hud.ally_buttons["npc-0"][action])
		check(world.calls.size() == before, "disabled permission never sends a command: " + action)
		world.context.rows[0][key] = true
		hud.refresh()
	# Matching ID, not index or another ally's true permission, authorizes the click.
	var missing_button: Button = hud.ally_buttons["npc-0"].send
	await reveal(hud, missing_button)
	world.context.rows.remove_at(0)
	var count: int = world.calls.size()
	await click_control(missing_button)
	check(world.calls.size() == count and not hud.ally_buttons.has("npc-0"), "removed target cannot borrow another row's enabled permission")
	await process_frame
	await process_frame
	var layout_ok := true
	var prior_bottom := 0.0
	for id in hud.ally_buttons:
		var group: Dictionary = hud.ally_buttons[id]
		var card: Control = group.send.get_parent().get_parent()
		layout_ok = layout_ok and card.position.y >= prior_bottom and card.get_rect().end.x <= hud.ally_list.size.x + 0.5
		prior_bottom = card.get_rect().end.y
		for child in card.get_children():
			if child is Label:
				layout_ok = layout_ok and child.size.y > 0 and child.get_visible_line_count() == child.get_line_count()
		for action in group:
			var button: Button = group[action]
			await reveal(hud, button)
			layout_ok = layout_ok and hud.ally_scroll.get_global_rect().encloses(button.get_global_rect()) and button.size.y >= 24 and button.size.x >= 90
			var previous_end := -1.0
			for sibling: Button in button.get_parent().get_children():
				layout_ok = layout_ok and sibling.position.x >= previous_end
				previous_end = sibling.get_rect().end.x
	check(layout_ok and hud.ally_scroll.scroll_vertical > 0, "all roster rows and four compact buttons are readable, non-overlapping and scroll-reachable at 640x360")
	world.context.rows[-1].state = "at_shelter"
	world.context.rows[-1].status = "Chegou ao abrigo"
	world.context.rows[-1].remaining = 0.0
	world.context.rows[-1].can_rescue = false
	world.context.rows[-1].approx = ""
	hud.refresh()
	check(hud.ally_buttons["npc-7"].rescue.disabled, "authoritative completed journey disables rescue without local simulation")
	check(hud.ally_rows["npc-7"].status.text.contains("Chegou ao abrigo") and not hud.ally_rows["npc-7"].status.text.contains("restantes") and not hud.ally_rows["npc-7"].location.text.contains("SOS"), "completed journey replaces progress and old SOS with authoritative arrival")
	world.context.rows = []
	world.context.message = ""
	world.context.has_shelter = false
	world.context.events_enabled = false
	hud.refresh()
	check(hud.ally_buttons.is_empty() and hud.ally_empty_label.visible and hud.ally_summary_label.text.contains("desabilitados"), "restart/empty authoritative roster clears old rows and travel-event presentation")
	check(not hud.action_help_panel.visible and hud.action_help_label.text.is_empty(), "empty roster clears help and removed target references")

func test_sos(hud, world) -> void:
	world.context = {"rows": [{"id": "sos-ally", "name": "Clara", "state": "stranded", "status": "Aguarda ajuda", "nearby": false, "can_send": false, "can_call_local": false, "can_call_radio": false, "can_rescue": false, "approx": "perto da igreja, a leste", "remaining": 0.0}], "message": "SOS · Clara · localização aproximada: perto da igreja, a leste", "has_shelter": true, "events_enabled": true}
	world.notice_text = world.context.message
	hud.close_panels()
	hud.refresh()
	check(hud.notice_label.visible and not hud.modal.visible and not hud.pages.allies.is_visible_in_tree(), "new root SOS briefly notifies closed quiet gameplay HUD")
	var started := Time.get_ticks_msec()
	while Time.get_ticks_msec() - started < 4250:
		hud.refresh()
		OS.delay_msec(10)
		await process_frame
	check(not hud.notice_label.visible and world.notice_text == world.context.message and not hud.modal.visible, "unchanged SOS root notice expires without erasing authority or opening a permanent overlay")
	hud.show_tab("allies")
	await process_frame
	await process_frame
	check(hud.ally_rows["sos-ally"].location.text == "SOS · Local aproximado: perto da igreja, a leste" and hud.footer.text == world.context.message and not hud.notice_label.visible, "approximate SOS stays in roster after transient notice expires even when rescue permission is unavailable")
	check(hud.ally_buttons["sos-ally"].call_radio.disabled and hud.ally_buttons["sos-ally"].rescue.disabled, "persistent SOS does not manufacture radio or rescue permissions")
	check(hud.action_help_panel.visible and hud.action_help_label.text.contains("Clara"), "ally contextual help identifies exact blocked target")
	check(hud.ally_buttons["sos-ally"].call_radio.tooltip_text.contains("rádio") and hud.ally_buttons["sos-ally"].call_radio.tooltip_text.contains("microfone"), "radio help explains text-only operation")
	var before: Array = world.calls.duplicate()
	var first: String = hud.action_help_label.text
	await click_control(hud.action_help_button)
	check(hud.action_help_label.text != first and world.calls == before, "cycling ally reasons never issues an order")
	check(world.voice == null and world.calls.all(func(command): return command[0] == "ally_action"), "page, SOS and radio action never activate microphone or invent voiced dialogue")
	if DisplayServer.get_name() != "headless":
		await process_frame
		RenderingServer.force_draw(false)
		var path := ProjectSettings.globalize_path("res://.regression/state/ally_travel_hud_sos.png")
		DirAccess.make_dir_recursive_absolute(path.get_base_dir())
		var image := root.get_texture().get_image()
		check(image.save_png(path) == OK, "fresh graphical allies SOS viewport capture saved")
		print("ALLY_HUD_CAPTURE ", path)
	hud.show_tab("network")
	check(not hud.footer.tooltip_text.contains("Clara"), "leaving allies does not leak stale SOS tooltip into another page")
	check(hud.action_help_panel.visible and not hud.action_help_label.text.contains("Clara"), "leaving allies replaces target help with network help")

func run() -> void:
	create_timer(35).timeout.connect(func(): check(false, "ally HUD watchdog"); finish())
	root.content_scale_size = Vector2i(640, 360)
	root.size = Vector2i(640, 360)
	var world := AllyWorld.new()
	setup_world(world)
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = world
	root.add_child(hud)
	await process_frame
	check(hud.pages.has("allies") and hud.get("ally_open_button") is Button, "allies has a secondary page and coherent clickable shelter entry")
	if hud.pages.has("allies"):
		await test_page(hud, world)
		await test_roster(hud, world)
		if hud.ally_buttons.is_empty():
			await test_sos(hud, world)
	hud.queue_free()
	world.queue_free()
	await process_frame
	if failed.is_empty():
		await test_legacy()
	finish()
