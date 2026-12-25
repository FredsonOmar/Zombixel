extends SceneTree
## GUI integration for the production HUD; no saves, networking or microphone capture.
var passed: Array[String] = []
var failed: Array[String] = []

class FixtureCampaign extends RefCounted:
	var layout

class FixtureNetwork extends RefCounted:
	var active := true
	var is_host := false
	var peers := {}

class FixturePlayer extends Node3D:
	var aim_direction := Vector3(1, 0, 0)

class FixtureWorld extends Node:
	var session
	var campaign
	var player: Node3D
	var local_identity := "hud-fixture"
	var combat
	var network
	var voice
	var map_open := false
	var skills_open := false
	var paused := false
	var finished := false
	var authoritative := true
	var notice_text := ""
	var calls: Array = []
	var map_model
	func local_record() -> Dictionary:
		return {"map": map_model, "status": "active", "sleeping": false}
	var deposit_reject := false
	func confirm_deposit(selection: Dictionary) -> void:
		calls.append(["deposit", selection.duplicate()])
		if authoritative and not deposit_reject:
			session.confirm_deposit(selection)
		notice_text = "Transferência confirmada; excedentes permanecem na mochila."
	func expand_storage() -> void:
		calls.append(["expand"])
		session.expand_storage()
	var withdraw_budget := -1
	func withdraw(kind: String) -> void:
		calls.append(["withdraw", kind])
		if authoritative and withdraw_budget != 0:
			session.withdraw_item(kind, 1)
			if withdraw_budget > 0: withdraw_budget -= 1
	func repair(kind: String) -> void:
		calls.append(["repair", kind])
		session.repair_weapon(kind)
	func upgrade(kind: String) -> void:
		calls.append(["upgrade", kind])
		session.upgrade_handling(kind)
	func buy_skill(id: String) -> void:
		calls.append(["skill", id])
		session.buy_skill(id)
	func study_manual(kind: String) -> void:
		calls.append(["study", kind])
		session.study_manual(kind)
	func consume(kind: String) -> void:
		calls.append(["consume", kind])
	func transfer_nearest(kind: String) -> void:
		calls.append(["transfer", kind])
	func host_private(port: int, code: String) -> void:
		calls.append(["host", port, code])
	func join_private(address: String, port: int, code: String) -> void:
		calls.append(["join", address, port, code])
	func copy_invite(address: String) -> void:
		calls.append(["invite", address])
	func disconnect_session() -> void:
		calls.append(["disconnect"])
	func enable_microphone() -> void:
		calls.append(["microphone"])
	func toggle_radio() -> void:
		calls.append(["radio"])
	func craft_map() -> void:
		calls.append(["craft_map"])
		session.craft_map()

func _initialize() -> void:
	if "--preferences-write" in OS.get_cmdline_user_args():
		call_deferred("_preferences_process_probe", true)
	elif "--preferences-read" in OS.get_cmdline_user_args():
		call_deferred("_preferences_process_probe", false)
	else:
		call_deferred("run")

func _preferences_process_probe(write: bool) -> void:
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.resource_preferences_path = "user://hud_preferences_restart_test.json"
	hud._load_resource_preferences()
	if write:
		check(hud.resource_filters.inventory == "all" and hud.resource_sort.stock == "default", "fresh process starts with default preferences")
		hud.resource_filters.inventory = "vitals"
		hud.resource_hide_empty.inventory = true
		hud.resource_sort.inventory = "name"
		hud.resource_filters.stock = "materials"
		hud.resource_sort.stock = "quantity"
		hud._save_resource_preferences()
		check(FileAccess.file_exists(hud.resource_preferences_path) and hud.resource_preferences_warning.is_empty(), "first process saves preferences before exiting")
	else:
		check(hud.resource_filters.inventory == "vitals" and hud.resource_hide_empty.inventory and hud.resource_sort.inventory == "name", "second process restores inventory preferences")
		check(hud.resource_filters.stock == "materials" and not hud.resource_hide_empty.stock and hud.resource_sort.stock == "quantity", "second process restores independent stock preferences")
		DirAccess.remove_absolute(hud.resource_preferences_path)
	hud.free()
	finish()

func check(ok: bool, message: String) -> void:
	(passed if ok else failed).append(message)
	print(("PASS " if ok else "FAIL ") + message)

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func run() -> void:
	create_timer(35).timeout.connect(func(): check(false, "HUD watchdog"); finish())
	check(FileAccess.file_exists("res://codigo/interface/full_campaign_hud.gd"), "complete campaign HUD exists")
	if not failed.is_empty():
		finish()
		return
	root.content_scale_size = Vector2i(640, 360)
	root.size = Vector2i(640, 360)
	var world := FixtureWorld.new()
	world.session = load("res://codigo/sistema/full_session.gd").new()
	world.campaign = FixtureCampaign.new()
	world.campaign.layout = load("res://codigo/mundo/world_layout.gd").new()
	world.campaign.layout.generate(20261024)
	world.map_model = load("res://codigo/mundo/campaign_map.gd").new()
	world.map_model.configure(world.campaign.layout)
	world.player = FixturePlayer.new()
	world.add_child(world.player)
	root.add_child(world)
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = world
	hud.resource_preferences_path = "user://hud_preferences_test_%d.json" % OS.get_process_id()
	root.add_child(hud)
	hud.set_details_visible(true)
	await process_frame
	hud.refresh()
	check(hud.status_panel.size.y == 64 and hud.help_panel.size.y == 40, "compact 640x360 status and help bands have final live dimensions")
	check(hud.active_tab == "" and not hud.modal.visible, "campaign starts with the world unobscured")
	var changes: Array = []
	hud.panels_changed.connect(func(tab): changes.append(tab))
	hud.show_tab("inventory")
	await process_frame
	check(hud.modal.visible and hud.active_tab == "inventory" and changes == ["inventory"], "opening inventory emits root-owned modal policy")
	check(not world.paused and not world.map_open and not world.skills_open, "HUD never silently sets root pause or map flags")
	hud.close_panels()
	check(not hud.modal.visible and changes.back() == "", "closing panels restores unobscured view and notifies root")
	await _test_controller_navigation(hud, world)
	await _test_focus_recovery(hud, world)
	await _test_visual_states(hud, world)
	await _test_action_hierarchy(hud, world)
	await _test_resource_readability(hud, world)
	await _test_deposit_summary(hud, world)
	await _test_review_navigation(hud, world)
	await _test_quantity_controller(hud, world)
	await _test_batch_selection(hud, world)
	await _test_deposit_receipt(hud, world)
	await _test_withdraw_quantities(hud, world)
	await _test_resource_filters(hud, world)
	await _test_hide_empty_resources(hud, world)
	await _test_resource_sort(hud, world)
	await _test_resource_preferences(hud, world)
	await _test_resource_reset(hud, world)
	world.session.damage_weapon("melee", 85)
	hud.refresh()
	check(hud.warning_label.text.contains("Pé de cabra") and not hud.warning_label.text.contains("15%"), "near-break warning is discreet outside inventory")
	hud.show_tab("inventory")
	hud.refresh()
	check(hud.weapon_labels.melee.text.contains("15%"), "inventory shows exact selected weapon durability")
	check(world.calls.is_empty(), "opening and refreshing panels never invokes gameplay or microphone actions")
	world.session.shelter_built = true
	world.session.in_shelter = true
	world.session.stash.ammo = 22
	var before: Dictionary = world.session.inventory.duplicate(true)
	hud.show_tab("stock")
	hud.prepare_transfer()
	await process_frame
	check(hud.quantity_inputs.food.value == 2 and hud.quantity_inputs.water.value == 2, "first batch review selects all carried resources")
	check(world.session.inventory == before and world.session.stash_count() == 22, "batch review is read-only before explicit confirmation")
	check(hud.deposit_preview.accepted == {"food": 2} and hud.deposit_preview.excess.has("water"), "review lists accepted quantities and overflow using real slot allocation")
	check(hud.review_label.text.contains("mochila"), "overflow warns that excess remains carried")
	hud.quantity_inputs.food.value = 1
	hud.refresh()
	check(hud.quantity_inputs.food.value == 1 and hud.deposit_preview.accepted.food == 1, "refresh preserves the player's edited batch selection")
	await click_control(hud.confirm_button)
	check(world.calls.back()[0] == "deposit" and world.session.inventory.food == 1 and world.session.stash.food == 1 and world.session.stash.water == 1, "confirmation sends only the reviewed selection and deposits accepted units")
	check(world.session.inventory.water == 1 and world.session.stash_count() == 24, "overflow is kept in the backpack after confirmation")
	hud.close_panels()
	hud.show_tab("stock")
	check(hud.quantity_inputs.food.value <= world.session.inventory.food and hud.confirm_button.disabled, "full storage remains reviewable without enabling empty confirmation")
	check(hud.confirm_button.tooltip_text.contains("Indisponível") and hud.confirm_button.tooltip_text.contains("cabe"), "deposit confirmation explains when no selected item fits")
	_test_workshop(hud, world)
	_test_network(hud, world)
	_test_skills(hud, world)
	_test_withdraw(hud, world)
	await _test_map(hud, world)
	await _test_input_and_restart(hud, world)
	await _test_action_help(hud, world)
	await _test_menu_continuity(hud, world)
	await capture_panels(hud)
	await capture_matrix(hud)
	world.queue_free()
	hud.queue_free()
	await process_frame
	finish()

func _test_workshop(hud, world) -> void:
	check(hud.get("repair_buttons") != null, "workshop has weapon-specific repair controls")
	if hud.get("repair_buttons") == null:
		return
	world.session.stash.scrap = 30
	hud.show_tab("workshop")
	check(hud.repair_buttons.melee.text.contains(str(world.session.repair_cost("melee"))), "repair quotes the actual proportional selected-weapon cost")
	check(hud.repair_buttons.firearm.disabled, "intact weapon repair is disabled")
	check(hud.repair_buttons.melee.tooltip_text.contains(str(world.session.repair_cost("melee"))) and hud.repair_buttons.firearm.tooltip_text.contains("100%"), "workshop tooltips show current repair cost and intact weapon reason")
	hud.repair_buttons.melee.pressed.emit()
	check(world.calls.back() == ["repair", "melee"] and world.session.weapon_durability("melee") == 100, "weapon-specific repair uses production root callback")
	hud.upgrade_buttons.firearm.pressed.emit()
	check(world.session.weapons.firearm.handling == 1 and world.session.weapons.melee.handling == 0, "handling modification affects only the selected weapon")
	world.session.damage_weapon("melee", 100)
	hud.refresh()
	check(hud.repair_buttons.melee.disabled and hud.upgrade_buttons.melee.disabled, "destroyed weapon cannot be repaired or modified in workshop")
	check(hud.repair_buttons.melee.tooltip_text.contains("Destruída") and hud.upgrade_buttons.firearm.tooltip_text.contains("aplicado"), "workshop feedback reflects destroyed and upgraded weapon states")
	var old_capacity: int = world.session.stash_capacity()
	hud.expand_button.pressed.emit()
	check(world.session.stash_capacity() > old_capacity and world.calls.back() == ["expand"], "storage expansion spends scrap through real callback and updates capacity")
	world.session.in_shelter = false
	hud.refresh()
	check(hud.expand_button.disabled and hud.repair_buttons.firearm.disabled and hud.upgrade_buttons.firearm.disabled, "workshop facilities are disabled outside the constructed shelter")
	check(hud.expand_button.tooltip_text.contains("abrigo"), "workshop expansion explains the shelter restriction")

func _test_network(hud, world) -> void:
	check(hud.get("address_input") != null, "private team UI provides real IP port and access code inputs")
	if hud.get("address_input") == null:
		return
	world.calls.clear()
	hud.show_tab("network")
	hud.refresh()
	check(world.calls.is_empty() and hud.voice_label.text.contains("V") and hud.voice_label.text.contains("B"), "network panel explains proximity and radio PTT without automatic microphone capture")
	hud.address_input.text = "not-an-ip"
	hud.code_input.text = "private-test"
	hud.join_button.pressed.emit()
	check(world.calls.is_empty() and not hud.network_feedback.is_empty(), "invalid address is explained before invoking connection")
	hud.address_input.text = "192.168.1.23"
	hud.port_input.value = 28123
	hud.join_button.pressed.emit()
	check(world.calls.back() == ["join", "192.168.1.23", 28123, "private-test"], "join forwards exact entered IP port and access code")
	hud.host_button.pressed.emit()
	check(world.calls.back() == ["host", 28123, "private-test"], "host forwards explicit port and private code")
	hud.invite_button.pressed.emit()
	check(world.calls.back() == ["invite", "192.168.1.23"], "invitation uses explicit advertised IP instead of hardcoded loopback")
	hud.microphone_button.pressed.emit()
	check(world.calls.back() == ["microphone"], "microphone activation requires explicit opt-in action")
	world.voice = load("res://codigo/sistema/campaign_voice.gd").new()
	world.add_child(world.voice)
	# Simulate already-granted consent; never instantiate/play a microphone.
	world.voice.capturing = true
	hud.refresh()
	hud.microphone_button.pressed.emit()
	check(not world.voice.capturing and world.voice.get_node_or_null("OptInMicrophone") == null, "explicit second microphone click revokes consent without ever capturing in the test")
	hud.radio_button.pressed.emit()
	check(world.calls.back() == ["radio"], "radio toggle is an explicit root request")
	hud.disconnect_button.pressed.emit()
	check(world.calls.back() == ["disconnect"], "session disconnect is available without resetting the survivor")
	var calls_before: Array = world.calls.duplicate()
	check(hud.action_help_panel.visible and hud.invite_button.tooltip_text.contains("anfitrião"), "solo network help explains invite restriction")
	hud.join_button.grab_focus()
	check(hud.action_help_label.text.contains("IP") and hud.action_help_label.text.contains("código"), "join help explains required inputs without mouse")
	world.network = FixtureNetwork.new()
	hud.refresh()
	check(hud.host_button.disabled and hud.join_button.disabled and hud.host_button.tooltip_text.contains("Desconecte"), "online connection blocks hosting and joining with explanation")
	check(root.gui_get_focus_owner() == hud.nav_buttons.network, "online transition recovers focus from join")
	world.network.is_host = true
	hud.refresh()
	check(not hud.invite_button.disabled and not hud.invite_button.tooltip_text.contains("Indisponível"), "host role enables invitation and clears old reason")
	hud.microphone_button.grab_focus()
	check(hud.action_help_label.text.contains("opcional") and world.calls == calls_before, "voice help never opts into microphone")
	world.network = null
	hud.refresh()

func _test_skills(hud, world) -> void:
	check(hud.get("skill_buttons") != null, "skills panel supplies four complete scrollable trees")
	if hud.get("skill_buttons") == null:
		return
	var definitions: Dictionary = world.session.get_script().get_script_constant_map().get("SKILLS", {})
	check(not definitions.is_empty() and hud.skill_buttons.size() == definitions.size() and hud.skill_tree_buttons.size() == 4, "every public FullSession skill ID has a control, not legacy two-perk trees")
	world.session.xp = 100
	hud.show_tab("skills")
	check(hud.skill_buttons.combat_wear.disabled and hud.skill_requirements.combat_wear.text.contains("Contra-ataque") and hud.skill_requirements.combat_wear.text.contains("Empurrão"), "multi-parent skill visibly requires both prerequisites")
	check(hud.skill_buttons.combat_wear.tooltip_text.contains("Contra-ataque") and hud.skill_buttons.combat_wear.tooltip_text.contains("Empurrão") and hud.skill_buttons.combat_wear.tooltip_text.contains("Indisponível"), "skill tooltip explains both unmet prerequisites in player-facing language")
	hud.skill_buttons.combat_counter.pressed.emit()
	hud.skill_buttons.combat_push.pressed.emit()
	check(not hud.skill_buttons.combat_wear.disabled and world.session.has_skill("combat_counter") and world.session.has_skill("combat_push"), "buying prerequisite skills unlocks their dependent control")
	hud.skill_buttons.combat_wear.pressed.emit()
	check(world.session.has_skill("combat_wear") and hud.skill_buttons.combat_wear.disabled, "skill purchase spends XP and marks acquired node")
	check(hud.skill_buttons.combat_wear.tooltip_text.contains("Adquirida") and not hud.skill_buttons.combat_wear.tooltip_text.contains("Indisponível"), "acquired skill replaces unavailable feedback with completion")
	hud.show_skill_tree("survival")
	check(hud.active_skill_tree == "survival" and hud.skill_lists.survival.get_parent().visible and not hud.skill_lists.combat.get_parent().visible, "four tree tabs show their complete scroll list independently")
	world.session.inventory.manual_survival = 1
	hud.refresh()
	check(hud.skill_buttons.survival_special.disabled, "carried manual does not unlock study before delivery to the shelter")
	world.session.in_shelter = true
	world.session.confirm_deposit({"manual_survival": 1})
	hud.refresh()
	check(not hud.skill_buttons.survival_special.disabled, "delivered manual enables explicit study inside the shelter")
	hud.skill_buttons.survival_special.pressed.emit()
	check(world.calls.back() == ["study", "manual_survival"] and world.session.has_skill("survival_special") and world.session.inventory.manual_survival == 0 and world.session.stash.manual_survival == 0, "manual study uses the specific production root callback once")
	check(not world.paused and not world.skills_open, "skills panel emits policy without assuming root ownership of pause")

func click_control(control: Control) -> void:
	var at: Vector2 = control.get_global_rect().get_center()
	var move := InputEventMouseMotion.new()
	move.position = at
	move.global_position = at
	root.push_input(move, true)
	await process_frame
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = at
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		root.push_input(event, true)
		await process_frame
	await process_frame

func _test_withdraw(hud, world) -> void:
	check(hud.get("withdraw_buttons") != null, "stock offers explicit withdrawal controls")
	if hud.get("withdraw_buttons") == null:
		return
	world.session.in_shelter = true
	hud.show_tab("stock")
	var before: int = world.session.inventory.food
	hud.withdraw_buttons.food.pressed.emit()
	hud.confirm_button.pressed.emit()
	check(world.calls.back() == ["withdraw", "food"] and world.session.inventory.food == before + 1, "withdraw kind callback moves exactly one real stored resource")
	world.session.in_shelter = false
	hud.refresh()
	check(hud.withdraw_buttons.water.disabled, "withdrawal is disabled outside the shelter")
	check(hud.withdraw_buttons.water.tooltip_text.contains("Indisponível") and hud.withdraw_buttons.water.tooltip_text.contains("abrigo"), "withdrawal tooltip explains shelter access restriction")

func _test_map(hud, world) -> void:
	check(hud.minimap != null and hud.map_panel != null and hud.minimap != hud.map_panel, "HUD dynamically creates distinct production map and minimap views")
	if hud.minimap == null or hud.map_panel == null:
		return
	# Explicitly carry a physical map; ordinary campaign/new-HUD fixtures get none.
	world.session.inventory.map = 1
	hud.close_panels()
	hud.refresh()
	check(hud.minimap.minimap and hud.minimap.size == Vector2(105, 105) and hud.minimap.position.x == 527, "rotating minimap occupies only its right-hand 105px square")
	check(hud.minimap.model == world.map_model and hud.minimap.model.layout == world.campaign.layout, "both cartographic views share the local player's configured real map")
	check(is_equal_approx(hud.minimap.heading, -PI / 2.0) and hud.minimap.minute == world.session.minute, "minimap uses actor aim heading and current observation time instead of unchanged body yaw")
	hud.show_tab("map")
	check(hud.map_panel.visible and not hud.modal.visible and hud.map_panel.size == Vector2(616, 328) and hud.map_panel.position == Vector2(12, 16), "full paper map nearly fills the contracted viewport without overlapping other menus")
	check(not world.map_open and not world.paused, "map opening leaves input and simulation ownership to root")
	await process_frame
	var point: Vector2 = hud.map_panel.global_position + hud.map_panel.map_content_rect.get_center()
	await click_position(point)
	check(world.map_model.waypoints.is_empty(), "first map click selects a destination without prematurely adding a waypoint")
	await click_position(point)
	await click_position(point + Vector2(12, 8))
	await click_position(point + Vector2(12, 8))
	check(world.map_model.waypoints.size() == 2, "real map pointer input adds multiple free personal waypoints")
	await click_position(point, MOUSE_BUTTON_RIGHT)
	check(world.map_model.waypoints.size() == 1, "real right click removes the nearest waypoint without a route or world mutation")

func click_position(at: Vector2, button: MouseButton = MOUSE_BUTTON_LEFT) -> void:
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = at
		event.button_index = button
		event.pressed = pressed
		root.push_input(event, true)
		await process_frame

func tap_controller(button: JoyButton) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = button
		event.pressed = pressed
		root.push_input(event, true)
		await process_frame

func _test_controller_navigation(hud, world) -> void:
	# Let the initial window resize and restored world HUD finish layout before the first click.
	await process_frame
	await process_frame
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
	await click_control(hud.inventory_open_button)
	check(hud.active_tab == "inventory", "mouse opens the backpack directly from the compact HUD")
	hud.close_panels()
	await tap_controller(JOY_BUTTON_START)
	check(hud.active_tab == "inventory" and root.gui_get_focus_owner() == hud.nav_buttons.inventory, "controller Menu opens backpack with visible initial tab focus")
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab == "stock" and root.gui_get_focus_owner() == hud.nav_buttons.stock, "right shoulder switches immediately to the next tab and focuses it")
	await tap_controller(JOY_BUTTON_LEFT_SHOULDER)
	check(hud.active_tab == "inventory", "left shoulder returns to the previous tab")
	await tap_controller(JOY_BUTTON_LEFT_SHOULDER)
	check(hud.active_tab == "skills", "left shoulder wraps from the first to the last tab")
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab == "inventory", "right shoulder wraps from the last to the first tab")
	check(world.calls.is_empty(), "cycling tabs never executes gameplay actions")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	var focused: Control = root.gui_get_focus_owner()
	check(focused != null and hud.pages.inventory.is_ancestor_of(focused), "controller directional input reaches backpack actions below the tab row")
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab == "stock" and root.gui_get_focus_owner() == hud.nav_buttons.stock, "shoulder shortcut works from a focused page action without activating it")
	check(world.calls.is_empty(), "leaving a focused action via shoulder does not execute it")
	await tap_controller(JOY_BUTTON_B)
	await tap_controller(JOY_BUTTON_START)
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == hud.nav_buttons.stock, "directional input moves focus to the next tab")
	await tap_controller(JOY_BUTTON_A)
	check(hud.active_tab == "stock", "controller confirmation opens the focused tab")
	await tap_controller(JOY_BUTTON_B)
	check(hud.active_tab.is_empty() and root.gui_get_focus_owner() == null, "controller Back closes the modal and releases its focus")
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab.is_empty(), "shoulder shortcut does not open a menu during gameplay")
	await tap_controller(JOY_BUTTON_Y)
	check(hud.active_tab.is_empty() and hud.notice_label.text.begins_with("Fabrique e carregue"), "controller map shortcut preserves carried-map requirement")
	world.session.inventory.map = 1
	hud.refresh()
	await tap_controller(JOY_BUTTON_Y)
	await tap_controller(JOY_BUTTON_LEFT_SHOULDER)
	check(hud.active_tab == "map", "shoulder shortcut does not switch away from the personal map")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	await tap_controller(JOY_BUTTON_A)
	check(hud.active_tab == "map" and hud.map_panel.has_pending_destination and world.map_model.waypoints.is_empty(), "controller selects a map point before saving it")
	await tap_controller(JOY_BUTTON_A)
	check(world.map_model.waypoints.size() == 1, "second controller confirmation creates one personal waypoint")
	await tap_controller(JOY_BUTTON_X)
	check(world.map_model.waypoints.is_empty(), "controller removes the mark near its cursor")
	for index in range(10):
		world.map_model.add_waypoint(Vector2(-3000 + index * 500, -3200))
	var original: Vector2 = world.map_model.waypoints[1]
	await tap_controller(JOY_BUTTON_A)
	await tap_controller(JOY_BUTTON_A)
	check(hud.map_panel.replacement_pending, "controller opens the replacement choice at the ten-mark limit")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	await tap_controller(JOY_BUTTON_A)
	check(world.map_model.waypoints.size() == 10 and world.map_model.waypoints[1] != original and not hud.map_panel.replacement_pending, "controller replaces the selected mark without increasing the limit")
	while not world.map_model.waypoints.is_empty():
		world.map_model.remove_waypoint(world.map_model.waypoints.size() - 1)
	await tap_controller(JOY_BUTTON_B)
	check(hud.active_tab.is_empty() and not hud.map_panel.visible and not world.paused, "controller exits map without assuming root simulation ownership")
	world.session.inventory.map = 0
	hud.refresh()

func _test_focus_recovery(hud, world) -> void:
	var calls_before: Array = world.calls.duplicate()
	hud.show_tab("inventory")
	hud.consume_buttons.food.grab_focus()
	await process_frame
	hud.refresh()
	check(root.gui_get_focus_owner() == hud.consume_buttons.food, "ordinary refresh preserves a valid focused action")
	check(hud.consume_buttons.food.tooltip_text.contains("Comida") and not hud.consume_buttons.food.tooltip_text.contains("Indisponível"), "inventory tooltip identifies the available resource")
	var food: int = world.session.inventory.food
	world.session.inventory.food = 0
	hud.refresh()
	check(hud.consume_buttons.food.disabled and root.gui_get_focus_owner() == hud.nav_buttons.inventory, "resource depletion returns focus to the current tab instead of a disabled action")
	check(hud.consume_buttons.food.tooltip_text.contains("Indisponível") and hud.transfer_buttons.food.tooltip_text.contains("mochila"), "empty resource explains why use and transfer are disabled")
	await tap_controller(JOY_BUTTON_A)
	check(world.calls == calls_before and hud.active_tab == "inventory", "confirm after focus recovery cannot execute another resource action")
	world.session.inventory.food = food
	hud.refresh()
	check(not hud.consume_buttons.food.disabled and not hud.consume_buttons.food.tooltip_text.contains("Indisponível"), "restoring resource clears stale disabled feedback")
	hud.show_tab("settings")
	await process_frame
	check(root.gui_get_focus_owner() == hud.minimap_orientation, "minimap settings opens with focus on its actual option, not the close button")
	check(hud.action_help_panel.visible and hud.action_help_label.text.contains("norte") and hud.action_help_label.text.contains("minimapa"), "settings orientation help is accessible without hover")
	check(hud.footer.text.contains("Preferência pessoal"), "settings footer describes personal preference rather than consumption")
	check(Rect2(Vector2.ZERO, Vector2(640, 360)).encloses(hud.action_help_panel.get_global_rect()) and hud.action_help_panel.get_global_rect().encloses(hud.action_help_button.get_global_rect()), "contextual strip and action fit logical canvas")
	hud.show_tab("inventory")
	hud.nav_buttons.stock.disabled = true
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab == "craft" and root.gui_get_focus_owner() == hud.nav_buttons.craft, "shoulder navigation skips disabled tabs")
	hud.nav_buttons.stock.disabled = false
	hud.nav_buttons.stock.hide()
	hud.show_tab("inventory")
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab == "craft", "shoulder navigation skips hidden tabs")
	hud.nav_buttons.stock.show()
	hud.close_panels()
	hud.refresh()
	check(root.gui_get_focus_owner() == null and world.calls == calls_before, "focus recovery never steals world input or invokes gameplay")

func _test_action_help(hud, world) -> void:
	if not hud.has_method("_cycle_blocked_action"):
		check(false, "modal exposes blocked action help without a mouse")
		return
	var calls_before: Array = world.calls.duplicate()
	var food: int = world.session.inventory.food
	world.session.inventory.food = 0
	hud.show_tab("inventory")
	await process_frame
	check(hud.action_help_panel.visible and hud.action_help_button.visible, "inventory exposes blocked action help even with disabled actions")
	var next: Control = hud.nav_buttons.inventory
	var reachable := false
	for i in range(100):
		next = next.find_next_valid_focus()
		if next == null:
			break
		if next == hud.action_help_button:
			reachable = true
			break
	check(reachable, "blocked help button participates in keyboard focus traversal")
	hud.action_help_button.grab_focus()
	var first: String = hud.action_help_label.text
	await tap_controller(JOY_BUTTON_A)
	check(hud.action_help_label.text != first and world.calls == calls_before, "controller cycles blocked reasons without executing gameplay")
	var selected: String = hud.action_help_label.text
	hud.refresh()
	check(hud.action_help_label.text == selected, "ordinary refresh preserves selected blocked reason")
	world.session.inventory.food = maxi(1, food)
	hud.refresh()
	hud.consume_buttons.food.grab_focus()
	await process_frame
	check(hud.action_help_label.text.contains("Comida") and not hud.action_help_label.text.contains("Indisponível"), "focused available action displays current description without hover")
	world.session.inventory.food = 0
	hud.refresh()
	check(hud.action_help_label.text.contains("Comida") and hud.action_help_label.text.contains("mochila"), "depleted focused action displays reason after safe focus recovery")
	hud.show_tab("stock")
	check(not hud.action_help_label.text.contains("Usar:"), "switching tabs removes stale action help")
	hud.close_panels()
	check(not hud.action_help_panel.visible and root.gui_get_focus_owner() == null, "closing menu hides action help and releases focus")
	check(hud.action_help_label.tooltip_text.is_empty(), "closing menu clears contextual tooltip as well as visible text")
	check(hud.help_panel.visible == hud.details_visible, "closing contextual help restores optional world controls")
	world.session.inventory.food = food
	hud.refresh()
	check(world.calls == calls_before, "reading action help never invokes root actions")

func _test_menu_continuity(hud, world) -> void:
	var calls_before: Array = world.calls.duplicate()
	hud.show_tab("inventory")
	await process_frame
	var scroll: ScrollContainer = hud.inventory_counts.food.get_parent().get_parent().get_parent()
	scroll.scroll_vertical = 90
	await process_frame
	var saved: int = scroll.scroll_vertical
	check(saved > 0, "inventory has real scrollable content")
	hud.show_tab("stock")
	await process_frame
	hud.show_tab("inventory")
	await process_frame
	check(scroll.scroll_vertical == saved, "returning to inventory preserves its scroll position")
	var food: int = world.session.inventory.food
	world.session.inventory.food = maxi(1, food)
	hud.refresh()
	hud.consume_buttons.food.grab_focus()
	await process_frame
	hud.show_tab("inventory")
	check(root.gui_get_focus_owner() == hud.consume_buttons.food, "reopening current tab preserves valid action focus")
	world.session.inventory.food = food
	hud.show_tab("skills")
	await process_frame
	var combat_scroll: ScrollContainer = hud.skill_lists.combat.get_parent()
	combat_scroll.scroll_vertical = 100
	await process_frame
	var combat_saved: int = combat_scroll.scroll_vertical
	hud.show_skill_tree("stealth")
	await process_frame
	hud.show_skill_tree("combat")
	await process_frame
	check(combat_saved > 0 and combat_scroll.scroll_vertical == combat_saved, "each skill tree preserves its own scroll position")
	hud.close_panels()
	check(world.calls == calls_before and root.gui_get_focus_owner() == null, "menu continuity never executes actions or captures world focus")

func _test_input_and_restart(hud, world) -> void:
	hud.show_tab("stock")
	await process_frame
	await process_frame
	check(hud.review_label.size.y >= 80, "accepted and excess review text occupies real visible scroll content, not a zero-height label")
	check(hud.quantity_inputs.food.get_global_rect().end.x <= hud.withdraw_buttons.food.get_global_rect().position.x, "quantity spinbox and withdrawal button have non-overlapping live bounds")
	check(hud.get("status_fields") != null, "each vital label aligns with its own compact progress bar")
	hud.close_panels()
	world.paused = true
	hud.refresh()
	check(hud.help_label.text.contains("PAUSADO"), "explicit root pause has visible resume guidance")
	world.paused = false
	world.finished = true
	hud.refresh()
	check(hud.help_label.text.contains("N") and hud.help_label.text.contains("ENCERRADA"), "campaign completion displays the confirmed new-campaign restart command")
	world.finished = false
	hud.show_tab("inventory")
	await process_frame
	if hud.get("consume_buttons") != null:
		await click_control(hud.consume_buttons.food)
		check(world.calls.back() == ["consume", "food"], "real inventory mouse click forwards consumable kind")
		await click_control(hud.transfer_buttons.food)
		check(world.calls.back() == ["transfer", "food"], "real transfer click follows the root's single-argument kind contract")
	else:
		check(false, "inventory exposes working consumable and transfer controls")
	await click_control(hud.nav_buttons.network)
	check(hud.active_tab == "network", "real viewport mouse input switches the modal tab")
	hud.show_tab("skills")
	hud.show_skill_tree("combat")
	await process_frame
	var scroll: ScrollContainer = hud.skill_lists.combat.get_parent()
	var last_card: Control = hud.skill_buttons.combat_special.get_parent()
	scroll.ensure_control_visible(last_card)
	await process_frame
	check(scroll.scroll_vertical > 0 and scroll.get_global_rect().encloses(last_card.get_global_rect()), "scrolling reaches the entire last combat skill card, not only the first two perks")
	hud.show_tab("network")
	world.notice_text = "Callback feedback remains visible while the modal is open"
	hud.refresh()
	check(not hud.notice_label.get_global_rect().intersects(hud.modal.get_global_rect()), "root action notices are not hidden underneath the modal")
	hud.close_panels()
	var fresh = load("res://codigo/interface/full_campaign_hud.gd").new()
	var fresh_world := FixtureWorld.new()
	fresh_world.session = load("res://codigo/sistema/full_session.gd").new()
	fresh_world.player = Node3D.new()
	fresh_world.add_child(fresh_world.player)
	root.add_child(fresh_world)
	fresh.world = fresh_world
	root.add_child(fresh)
	await process_frame
	fresh.refresh()
	check(fresh.active_tab.is_empty() and not fresh.modal.visible and fresh_world.calls.is_empty() and fresh_world.session.skills.is_empty(), "new HUD lifecycle starts closed without retaining purchases batches or microphone consent")
	fresh.queue_free()
	fresh_world.queue_free()
	await process_frame

func capture_matrix(hud) -> void:
	if not OS.get_cmdline_user_args().has("--capture-matrix") or DisplayServer.get_name() == "headless":
		return
	var directory := ProjectSettings.globalize_path("res://output/validation/task006-v8")
	DirAccess.make_dir_recursive_absolute(directory)
	for resolution in [Vector2i(640, 360), Vector2i(1280, 720), Vector2i(1024, 768)]:
		root.size = resolution
		await process_frame
		await process_frame
		var prefix := "%dx%d" % [resolution.x, resolution.y]
		check(root.size == resolution, "window reached requested size: " + prefix)
		for tab in ["inventory", "stock", "craft", "workshop", "network", "skills", "settings", "shelter", "map", ""]:
			if tab.is_empty():
				hud.close_panels()
			else:
				hud.show_tab(tab)
			await process_frame
			var page_name: String = "play" if tab.is_empty() else tab
			if hud.action_help_panel.visible:
				var fits: bool = true
				for action in hud._visible_action_buttons():
					if action.disabled and not String(action.get_meta("action_reason", "")).is_empty():
						hud._blocked_action = action
						hud.nav_buttons.inventory.grab_focus()
					elif not action.disabled:
						action.grab_focus()
					else:
						continue
					hud._refresh_action_help()
					await process_frame
					var label: Label = hud.action_help_label
					if label.get_line_count() > label.get_visible_line_count() or not hud.action_help_panel.get_global_rect().encloses(label.get_global_rect()):
						fits = false
						print("HELP_OVERFLOW ", prefix, " ", page_name, " ", label.text)
				check(fits, "all contextual text fits: " + prefix + " " + page_name)
				# Restore normal page entry focus before recording the screenshot.
				hud._focus_modal()
				hud._refresh_action_help()
			await process_frame
			RenderingServer.force_draw()
			var path := directory.path_join(prefix + "-" + page_name + ".png")
			check(hud.active_tab == tab and root.get_texture().get_image().save_png(path) == OK, "graphical matrix capture: " + prefix + " " + page_name)
			print("MATRIX_CAPTURE ", path)
	root.size = Vector2i(640, 360)

func capture_panels(hud) -> void:
	if not OS.get_cmdline_user_args().has("--capture") or DisplayServer.get_name() == "headless":
		return
	for tab in ["inventory", "stock", "craft", "workshop", "network", "skills", "map", ""]:
		if tab.is_empty():
			hud.close_panels()
		else:
			hud.show_tab(tab)
		await process_frame
		RenderingServer.force_draw()
		var path := "res://output/validation/full-hud-%s.png" % ("play" if tab.is_empty() else tab)
		var error := root.get_texture().get_image().save_png(path)
		if error != OK:
			check(false, "graphical capture failed: " + path)
		print("CAPTURE ", path)


func _test_visual_states(hud, world) -> void:
	var calls: Array = world.calls.duplicate(true)
	hud.show_tab("inventory")
	var selected: Button = hud.nav_buttons.inventory
	var other: Button = hud.nav_buttons.stock
	var ring := selected.get_theme_stylebox("focus") as StyleBoxFlat
	check(ring != null and not ring.draw_center and ring.border_width_top == 2, "focus is a two-pixel outline, not an opaque fill")
	check(selected.get_theme_stylebox("normal").get("border_width_bottom") == 3 and other.get_theme_stylebox("normal").get("border_width_bottom") == 1, "selected tab has a persistent shape cue distinct from inactive tabs")
	check(selected.get_theme_stylebox("hover").get("border_width_bottom") == 3 and selected.get_theme_stylebox("pressed").get("border_width_bottom") == 3, "selection cue survives hover and press")
	other.grab_focus()
	await process_frame
	check(root.gui_get_focus_owner() == other and hud.active_tab == "inventory" and selected.get_theme_stylebox("normal").get("border_width_bottom") == 3, "moving focus does not erase active page selection")
	hud.show_tab("stock")
	check(other.get_theme_stylebox("normal").get("border_width_bottom") == 3 and selected.get_theme_stylebox("normal").get("border_width_bottom") == 1, "changing page moves the selection cue exactly once")
	var disabled_style := hud.confirm_button.get_theme_stylebox("disabled") as StyleBoxFlat
	var disabled_text: Color = hud.confirm_button.get_theme_color("font_disabled_color")
	check(disabled_style != null and _contrast(disabled_text, disabled_style.bg_color) >= 4.5, "disabled action text retains at least 4.5:1 contrast")
	hud.show_tab("network")
	var field_ring := hud.address_input.get_theme_stylebox("focus") as StyleBoxFlat
	check(field_ring != null and not field_ring.draw_center and field_ring.border_width_top == 2, "network field shares the non-obscuring focus outline")
	hud.show_tab("settings")
	var option_ring := hud.minimap_orientation.get_theme_stylebox("focus") as StyleBoxFlat
	check(option_ring != null and not option_ring.draw_center and option_ring.border_width_top == 2, "settings option shares the focus outline")
	hud.close_panels()
	check(world.calls == calls and root.gui_get_focus_owner() == null, "visual state changes never execute actions or retain world focus")

func _contrast(a: Color, b: Color) -> float:
	var linear_a := a.srgb_to_linear()
	var linear_b := b.srgb_to_linear()
	var l1 := linear_a.r * 0.2126 + linear_a.g * 0.7152 + linear_a.b * 0.0722
	var l2 := linear_b.r * 0.2126 + linear_b.g * 0.7152 + linear_b.b * 0.0722
	return (maxf(l1, l2) + 0.05) / (minf(l1, l2) + 0.05)

class VisualShelterWorld extends FixtureWorld:
	var context := {"building": "visual-house", "title": "Casa do teste", "active": true, "bed": true, "shared_active_title": "Casa do teste", "can_abandon": true, "stash_count": 0}
	func shelter_context() -> Dictionary:
		return context.duplicate(true)
	func shelter_action(op: String) -> void:
		calls.append(["shelter_action", op])

func _test_action_hierarchy(hud, world) -> void:
	var primary: Button = hud.confirm_button
	var secondary: Button = hud.withdraw_buttons.food
	var danger: Button = hud.shelter_buttons.abandon_shelter
	var caution: Button = hud.disconnect_button
	check(primary.get_meta("visual_action_role", "") == "primary" and hud.craft_map_button.get_meta("visual_action_role", "") == "primary" and hud.shelter_buttons.activate_shelter.get_meta("visual_action_role", "") == "primary", "primary actions have explicit roles distinct from navigation selection")
	check(primary.get_theme_stylebox("normal").get("border_width_left") == 3 and secondary.get_theme_stylebox("normal").get("border_width_left") == 1 and primary.get_theme_stylebox("normal").get("border_width_bottom") == 1, "primary actions use a left edge rather than selected-tab underline")
	check(danger.get_meta("visual_action_role", "") == "danger" and caution.get_meta("visual_action_role", "") == "caution" and danger.get_theme_stylebox("normal").get("border_color") != caution.get_theme_stylebox("normal").get("border_color"), "destructive abandonment differs from reversible disconnection")
	var readable := true
	for button: Button in [primary, secondary, danger, caution]:
		for state in ["normal", "hover", "pressed", "disabled"]:
			var style := button.get_theme_stylebox(state) as StyleBoxFlat
			var color_key: String = {"normal": "font_color", "hover": "font_hover_color", "pressed": "font_pressed_color", "disabled": "font_disabled_color"}[state]
			readable = readable and style != null and _contrast(button.get_theme_color(color_key), style.bg_color) >= 4.5
	check(readable, "all action roles retain 4.5:1 text contrast across enabled and disabled states")
	var fixture := VisualShelterWorld.new()
	fixture.session = world.session
	fixture.campaign = world.campaign
	fixture.map_model = world.map_model
	fixture.player = FixturePlayer.new()
	fixture.add_child(fixture.player)
	root.add_child(fixture)
	var fresh = load("res://codigo/interface/full_campaign_hud.gd").new()
	fresh.world = fixture
	root.add_child(fresh)
	await process_frame
	fresh.show_tab("shelter")
	await process_frame
	await process_frame
	var abandon: Button = fresh.shelter_buttons.abandon_shelter
	fresh.shelter_scroll.ensure_control_visible(abandon)
	await process_frame
	await process_frame
	var idle_style := abandon.get_theme_stylebox("normal") as StyleBoxFlat
	await _capture_action_role("abandon-idle")
	await click_control(abandon)
	var armed_style := abandon.get_theme_stylebox("normal") as StyleBoxFlat
	print("ACTION_ROLE_STATE ", abandon.text, " role=", abandon.get_meta("visual_action_role", ""), " calls=", fixture.calls, " before=", idle_style.bg_color, " after=", armed_style.bg_color)
	check(fixture.calls.is_empty() and abandon.text.contains("Confirmar") and abandon.get_meta("visual_action_role", "") == "danger_confirm" and armed_style.bg_color != idle_style.bg_color, "first click visibly arms abandonment without submitting it")
	check(_contrast(abandon.get_theme_color("font_color"), armed_style.bg_color) >= 4.5, "armed destructive confirmation remains readable")
	fresh.refresh()
	check(abandon.get_theme_stylebox("normal") == armed_style, "ordinary refresh reuses the armed visual style")
	await _capture_action_role("abandon-confirm")
	fixture.context.stash_count = 1
	fresh.refresh()
	check(abandon.disabled and abandon.get_meta("visual_action_role", "") == "danger" and not abandon.text.contains("Confirmar") and fixture.calls.is_empty(), "authority change clears the armed style and disables abandonment")
	fixture.context.stash_count = 0
	fresh.refresh()
	await click_control(abandon)
	fresh.show_tab("inventory")
	fresh.show_tab("shelter")
	check(abandon.get_meta("visual_action_role", "") == "danger" and not abandon.text.contains("Confirmar") and fixture.calls.is_empty(), "leaving the page resets the visual confirmation without submitting")
	fresh.shelter_scroll.ensure_control_visible(abandon)
	await process_frame
	await process_frame
	await click_control(abandon)
	await click_control(abandon)
	check(fixture.calls == [["shelter_action", "abandon_shelter"]] and abandon.get_meta("visual_action_role", "") == "danger", "two current clicks submit once and reset destructive style")
	fresh.queue_free()
	fixture.queue_free()
	await process_frame

func _capture_action_role(name: String) -> void:
	if not OS.get_cmdline_user_args().has("--capture-matrix") or DisplayServer.get_name() == "headless":
		return
	await process_frame
	RenderingServer.force_draw()
	var directory := ProjectSettings.globalize_path("res://output/validation/task006-v40")
	DirAccess.make_dir_recursive_absolute(directory)
	check(root.get_texture().get_image().save_png(directory.path_join(name + ".png")) == OK, "action role capture: " + name)

func _test_resource_readability(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	var calls: Array = world.calls.duplicate(true)
	hud.show_tab("inventory")
	await process_frame
	check(hud.inventory_capacity_label.text.contains("%d/%d" % [s.bag_count(), s.capacity]) and hud.inventory_capacity_label.text.contains("%d livres" % (s.capacity - s.bag_count())), "inventory header displays exact occupied and free slots")
	check(hud.inventory_quantities.food.text == "×2" and hud.inventory_quantities.scrap.text == "×0 • vazio" and hud.inventory_quantities.food.get_theme_color("font_color") != hud.inventory_quantities.scrap.get_theme_color("font_color"), "carried and empty resources are explicitly distinguished")
	var fits := true
	for kind in hud.inventory_counts:
		var name_label: Label = hud.inventory_counts[kind]
		var count_label: Label = hud.inventory_quantities[kind]
		fits = fits and _label_fits(name_label) and _label_fits(count_label) and not name_label.get_rect().intersects(count_label.get_rect()) and not count_label.get_rect().intersects(hud.transfer_buttons[kind].get_rect())
	check(fits, "every inventory name and quantity fits without covering action buttons")
	await _capture_resource_state("inventory-available")
	s.inventory.scrap = s.capacity - s.bag_count()
	hud.refresh()
	check(hud.inventory_capacity_label.text.contains("cheio") and hud.inventory_quantities.scrap.text == "×%d" % s.inventory.scrap, "live inventory refresh reports full capacity and new count")
	await _capture_resource_state("inventory-full")
	s.inventory = inventory.duplicate(true)
	hud.show_tab("stock")
	await process_frame
	check(hud.stock_title.text.contains("0/0") and hud.stock_title.text.contains("indisponível") and not hud.stock_title.text.contains("cheio"), "unbuilt storage is unavailable rather than falsely full")
	s.shelter_built = true
	s.in_shelter = true
	s.stash.food = 3
	hud.refresh()
	check(hud.stock_bag_quantities.food.text == "Mochila 2" and hud.stock_stored_quantities.food.text == "Dep. 3" and hud.stock_title.text.contains("%d livres" % (s.stash_capacity() - s.stash_count())), "stock distinguishes carried and stored units and exact remaining slots")
	fits = true
	for kind in hud.stock_counts:
		var name_label: Label = hud.stock_counts[kind]
		var bag: Label = hud.stock_bag_quantities[kind]
		var stored: Label = hud.stock_stored_quantities[kind]
		fits = fits and _label_fits(name_label) and _label_fits(bag) and _label_fits(stored) and not name_label.get_rect().intersects(bag.get_rect()) and not bag.get_rect().intersects(stored.get_rect()) and not stored.get_rect().intersects(hud.quantity_inputs[kind].get_rect())
	check(fits, "every stock name and count fits separately from quantity selection")
	hud.quantity_inputs.food.value = 1
	var preview: Dictionary = hud.deposit_preview.duplicate(true)
	hud.refresh()
	check(hud.quantity_inputs.food.value == 1 and hud.deposit_preview == preview and s.stash.food == 3 and world.calls == calls, "readability refresh preserves selected quantities and read-only preview")
	await _capture_resource_state("stock-available")
	s.stash.ammo = s.stash_capacity() - s.stash_count()
	hud.refresh()
	check(hud.stock_title.text.contains("cheio") and hud.confirm_button.disabled and hud.deposit_preview.excess.has("food"), "full stock remains explicit while overflow stays in preview")
	await _capture_resource_state("stock-full")
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()
	check(world.calls == calls, "resource presentation never invokes a gameplay command")

func _label_fits(label: Label) -> bool:
	return label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x <= label.size.x

func _capture_resource_state(name: String) -> void:
	if not OS.get_cmdline_user_args().has("--capture-matrix") or DisplayServer.get_name() == "headless":
		return
	await process_frame
	RenderingServer.force_draw()
	var directory := ProjectSettings.globalize_path("res://output/validation/task006-v41")
	DirAccess.make_dir_recursive_absolute(directory)
	check(root.get_texture().get_image().save_png(directory.path_join(name + ".png")) == OK, "resource state capture: " + name)

func _test_deposit_summary(hud, world) -> void:
	var s = world.session
	var original_inventory: Dictionary = s.inventory.duplicate(true)
	var original_stash: Dictionary = s.stash.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	var dead: bool = s.permadead
	var calls: Array = world.calls.duplicate(true)
	s.shelter_built = true
	s.in_shelter = true
	hud.show_tab("stock")
	await process_frame
	for spin in hud.quantity_inputs.values():
		spin.value = 0
	hud.refresh()
	check(hud.review_selected.text == "Selec. 0" and hud.review_accepted.text == "Aceitos 0" and hud.review_excess.text == "Exced. 0" and hud.review_label.text.contains("Selecione"), "empty selection shows zero totals and a clear next action")
	hud.quantity_inputs.food.value = 2
	hud.quantity_inputs.water.value = 2
	check(hud.review_selected.text == "Selec. 4" and hud.review_accepted.text == "Aceitos 4" and hud.review_excess.text == "Exced. 0" and hud.review_capacity.text.contains("4/24") and hud.review_capacity.text.contains("20 livres"), "fully accepted batch projects exact future capacity")
	await _capture_resource_state("deposit-accepted")
	s.stash.ammo = s.stash_capacity() - 1
	hud.refresh()
	check(hud.review_selected.text == "Selec. 4" and hud.review_accepted.text == "Aceitos 1" and hud.review_excess.text == "Exced. 3" and hud.review_capacity.text.contains("24/24") and hud.review_capacity.text.contains("0 livres"), "partial batch shows accepted and excess totals with no remaining capacity")
	check(hud.review_excess.get_theme_color("font_color") != hud.review_accepted.get_theme_color("font_color") and not hud.confirm_button.disabled, "overflow is highlighted without blocking a valid partial transfer")
	await _capture_resource_state("deposit-partial")
	var scroll: ScrollContainer = hud.review_label.get_parent().get_parent()
	var fits := true
	for label: Label in [hud.review_selected, hud.review_accepted, hud.review_excess, hud.review_capacity]:
		fits = fits and _label_fits(label) and hud.pages.stock.get_global_rect().encloses(label.get_global_rect()) and not scroll.get_global_rect().intersects(label.get_global_rect())
	check(fits and not hud.review_selected.get_rect().intersects(hud.review_accepted.get_rect()) and not hud.review_accepted.get_rect().intersects(hud.review_excess.get_rect()), "summary stays visible above independently scrolling details without overlap")
	s.stash.ammo = s.stash_capacity()
	hud.refresh()
	check(hud.review_accepted.text == "Aceitos 0" and hud.review_excess.text == "Exced. 4" and hud.confirm_button.disabled, "live capacity loss recomputes totals and disables confirmation")
	await _capture_resource_state("deposit-full")
	s.stash.ammo = 0
	s.in_shelter = false
	hud.refresh()
	check(hud.review_accepted.text == "Aceitos 0" and hud.review_excess.text == "Exced. 4" and hud.review_capacity.text.begins_with("Sem transfer") and hud.confirm_button.disabled, "leaving shelter shows no transfer rather than a successful projection")
	s.in_shelter = true
	s.permadead = true
	hud.refresh()
	check(hud.review_accepted.text == "Aceitos 0" and hud.review_capacity.text.begins_with("Sem transfer") and hud.confirm_button.disabled, "death invalidates preview without moving items")
	s.permadead = dead
	s.shelter_built = false
	s.in_shelter = false
	hud.refresh()
	check(hud.review_capacity.text.begins_with("Dep") and not hud.review_capacity.text.contains("0/0") and hud.confirm_button.disabled, "unbuilt shelter has no misleading projected capacity")
	check(s.inventory == original_inventory and world.calls == calls, "all summary changes are read-only")
	s.inventory = original_inventory
	s.stash = original_stash
	s.shelter_built = built
	s.in_shelter = inside
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _tap_review_key(code: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.pressed = pressed
		root.push_input(event, true)
		await process_frame

func _test_review_navigation(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	var calls: Array = world.calls.duplicate(true)
	s.shelter_built = true
	s.in_shelter = true
	s.stash.ammo = s.stash_capacity() - 1
	hud.show_tab("stock")
	await process_frame
	await process_frame
	var review: ScrollContainer = hud.review_scroll
	var selection: Dictionary = hud.selected_quantities()
	var preview: Dictionary = hud.deposit_preview.duplicate(true)
	check(root.gui_get_focus_owner() == hud.nav_buttons.stock and hud.action_help_label.text.contains("Baixo"), "stock tab advertises a direct read-only review shortcut")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == review and review.draw_focus_border and hud.action_help_label.text.contains("cima/baixo"), "controller enters review with focus border and contextual instructions")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(review.scroll_vertical > 0 and root.gui_get_focus_owner() == review, "controller down scrolls review instead of moving focus")
	var scrolled: int = review.scroll_vertical
	hud.refresh()
	await process_frame
	check(review.scroll_vertical == scrolled and root.gui_get_focus_owner() == review, "live refresh preserves review scroll and focus")
	await _capture_resource_state("deposit-review-focus")
	await _tap_review_key(KEY_UP)
	check(review.scroll_vertical < scrolled and root.gui_get_focus_owner() == review, "keyboard up scrolls the focused review")
	await _tap_review_key(KEY_PAGEDOWN)
	check(review.scroll_vertical > 0, "keyboard page down advances through review details")
	await _tap_review_key(KEY_PAGEUP)
	check(review.scroll_vertical == 0, "keyboard page up returns to start of review")
	await tap_controller(JOY_BUTTON_A)
	await _tap_review_key(KEY_ENTER)
	check(world.calls == calls and hud.selected_quantities() == selection and hud.deposit_preview == preview and s.inventory == inventory, "confirm keys on review never transfer items or change selection")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == hud.quantity_inputs.values().front().get_line_edit(), "controller left exits review to editable quantities")
	hud.nav_buttons.stock.grab_focus()
	await _tap_review_key(KEY_DOWN)
	check(root.gui_get_focus_owner() == review, "keyboard can enter review directly from stock tab")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == hud.confirm_button and world.calls == calls, "right focuses valid confirmation without executing it")
	hud.nav_buttons.stock.grab_focus()
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	s.stash.ammo = s.stash_capacity()
	hud.refresh()
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == hud.nav_buttons.stock and hud.confirm_button.disabled, "right exits safely to tab when confirmation becomes unavailable")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab == "craft" and root.gui_get_focus_owner() == hud.nav_buttons.craft, "shoulder navigation still exits focused review")
	hud.show_tab("stock")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	await tap_controller(JOY_BUTTON_B)
	check(hud.active_tab.is_empty() and root.gui_get_focus_owner() == null and world.calls == calls, "back closes focused review and releases focus without commands")
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	hud._transfer_prepared = false
	hud.refresh()

func _test_quantity_controller(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	var calls: Array = world.calls.duplicate(true)
	s.shelter_built = true
	s.in_shelter = true
	hud.show_tab("stock")
	await process_frame
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	var food: SpinBox = hud.quantity_inputs.food
	var field: LineEdit = food.get_line_edit()
	check(root.gui_get_focus_owner() == field and hud.action_help_label.text.contains("X zera"), "quantity field advertises controller editing without virtual keyboard")
	var initial: float = food.value
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(food.value == initial - 1 and root.gui_get_focus_owner() == field, "controller left decreases selected quantity by one without leaving field")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(food.value == initial, "controller right increases selected quantity by one")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(food.value == food.max_value, "controller increase clamps to carried quantity")
	await tap_controller(JOY_BUTTON_X)
	check(food.value == 0 and not hud.selected_quantities().has("food") and not hud.deposit_preview.accepted.has("food"), "X clears selection and immediately recomputes deposit preview")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(food.value == 0, "controller decrease clamps at zero")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(food.value == 1 and hud.selected_quantities().food == 1 and field.text == "1", "controller increment updates displayed value and batch")
	await _capture_resource_state("deposit-quantity-focus")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.quantity_inputs.water.get_line_edit() and food.value == 1, "down moves to next resource without changing selection")
	await tap_controller(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == field, "up returns to previous resource")
	await tap_controller(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == hud.resource_filter_buttons.stock, "up from first quantity returns to category filter")
	await tap_controller(JOY_BUTTON_DPAD_UP)
	await tap_controller(JOY_BUTTON_DPAD_UP)
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	await tap_controller(JOY_BUTTON_A)
	check(root.gui_get_focus_owner() == hud.review_scroll and world.calls == calls, "A enters read-only review instead of virtual keyboard or deposit confirmation")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	s.inventory.food = 0
	hud.refresh()
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(food.value == 0 and food.max_value == 0 and root.gui_get_focus_owner() == field, "live inventory depletion clamps selection while preserving safe focus")
	s.inventory = inventory.duplicate(true)
	hud.refresh()
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(food.value == 1, "restored inventory can be selected again")
	var last: SpinBox = hud.quantity_inputs.values().back()
	last.get_line_edit().grab_focus()
	await process_frame
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.review_scroll, "down from last quantity reaches review")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	check(hud.active_tab == "craft" and world.calls == calls, "shoulder navigation remains available during quantity editing")
	hud.show_tab("stock")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	await tap_controller(JOY_BUTTON_B)
	check(hud.active_tab.is_empty() and root.gui_get_focus_owner() == null and s.inventory == inventory and s.stash == stash and world.calls == calls, "back exits quantity editing without gameplay commands or resource changes")
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	hud._transfer_prepared = false
	hud.refresh()

func _test_batch_selection(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	var calls: Array = world.calls.duplicate(true)
	s.shelter_built = true
	s.in_shelter = true
	s.stash.ammo = s.stash_capacity() - 1
	var limited_stash: Dictionary = s.stash.duplicate(true)
	hud.show_tab("stock")
	await process_frame
	await process_frame
	check(hud.select_all_button.disabled and not hud.clear_selection_button.disabled, "initial full draft disables redundant select-all but allows clearing")
	check(_label_fits(hud.stock_title) and not hud.stock_title.get_rect().intersects(hud.select_all_button.get_rect()) and not hud.select_all_button.get_rect().intersects(hud.clear_selection_button.get_rect()), "batch shortcuts fit beside capacity without overlap")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	hud.review_scroll.scroll_vertical = 0
	await tap_controller(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == hud.clear_selection_button and hud.action_help_label.text.contains("Limpar"), "controller reaches available clear shortcut from review top")
	await tap_controller(JOY_BUTTON_A)
	check(hud.selected_quantities().is_empty() and hud.confirm_button.disabled and hud.clear_selection_button.disabled and root.gui_get_focus_owner() == hud.review_scroll, "clear resets entire draft and safely returns to review")
	await _capture_resource_state("deposit-batch-empty")
	hud.review_scroll.scroll_vertical = 0
	await _tap_review_key(KEY_UP)
	check(root.gui_get_focus_owner() == hud.select_all_button and hud.action_help_label.text.contains("Selecionar"), "keyboard reaches select-all from review top")
	await _tap_review_key(KEY_ENTER)
	var all_selected := true
	for kind in hud.quantity_inputs:
		all_selected = all_selected and int(hud.quantity_inputs[kind].value) == int(inventory.get(kind, 0))
	check(all_selected and hud.review_accepted.text == "Aceitos 1" and not hud.deposit_preview.excess.is_empty() and not hud.confirm_button.disabled, "select-all respects carried quantities and previews partial acceptance")
	check(root.gui_get_focus_owner() == hud.review_scroll and world.calls == calls and s.inventory == inventory and s.stash == limited_stash, "select-all does not confirm or mutate gameplay state")
	await _capture_resource_state("deposit-batch-full")
	await tap_controller(JOY_BUTTON_A)
	check(world.calls == calls, "repeated accept on review does not transfer the selected batch")
	hud.quantity_inputs.food.value = 1
	hud.review_scroll.scroll_vertical = 0
	await tap_controller(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == hud.select_all_button and not hud.clear_selection_button.disabled, "partial draft makes both shortcuts available")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == hud.clear_selection_button, "horizontal navigation switches between available shortcuts")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.review_scroll, "down leaves shortcut row without executing anything")
	await click_control(hud.clear_selection_button)
	check(hud.selected_quantities().is_empty() and world.calls == calls, "mouse can clear the draft without sending a command")
	s.in_shelter = false
	hud.refresh()
	await click_control(hud.select_all_button)
	check(not hud.selected_quantities().is_empty() and hud.confirm_button.disabled and hud.deposit_preview.accepted.is_empty() and world.calls == calls, "batch selection outside shelter remains read-only and cannot confirm")
	await tap_controller(JOY_BUTTON_RIGHT_SHOULDER)
	hud.show_tab("stock")
	check(not hud.selected_quantities().is_empty() and hud.confirm_button.disabled, "tab switching preserves draft without bypassing access rules")
	for kind in s.inventory:
		s.inventory[kind] = 0
	hud.refresh()
	check(hud.select_all_button.disabled and hud.clear_selection_button.disabled and hud.selected_quantities().is_empty() and hud.confirm_button.disabled, "empty live inventory disables both redundant shortcuts and confirmation")
	check(world.calls == calls and s.stash == limited_stash, "all batch operations leave storage and root command log unchanged")
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _test_deposit_receipt(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	var calls: Array = world.calls.duplicate(true)
	var old_notice: String = world.notice_text
	s.shelter_built = true
	s.in_shelter = true
	s.stash.ammo = s.stash_capacity() - 2
	hud.show_tab("stock")
	await process_frame
	for spin in hud.quantity_inputs.values():
		spin.value = 0
	hud.quantity_inputs.food.value = 2
	hud.quantity_inputs.water.value = 2
	check(hud.deposit_receipt.is_empty() and hud.deposit_preview.accepted == {"food": 2}, "preview does not create a transaction receipt")
	# Simulate capacity changing at the root between review and execution.
	s.stash.ammo += 1
	await click_control(hud.confirm_button)
	check(hud.deposit_receipt.status == "observed" and hud.deposit_receipt.deposited == {"food": 1} and hud.deposit_receipt.remaining == {"food": 1, "water": 2}, "receipt reports actual authority mutation rather than stale preview")
	check(hud.footer.text.contains("1 depositados / 3 na mochila") and hud.review_label.text.contains("RESULTADO DO") and hud.review_label.text.contains("NOVA REVIS"), "receipt is visibly distinct from the next preview")
	check(root.gui_get_focus_owner() == hud.review_scroll and world.calls.size() == calls.size() + 1, "confirmation returns focus to read-only receipt")
	await _capture_resource_state("deposit-receipt-partial")
	await tap_controller(JOY_BUTTON_A)
	hud.refresh()
	check(world.calls.size() == calls.size() + 1 and hud.deposit_receipt.deposited == {"food": 1}, "reading and refresh do not repeat transfer or alter receipt")
	check(hud.notice_label.text.contains("1 depositados") and not hud.notice_label.text.contains("Transferência confirmada"), "legacy generic notice is replaced by verified result")
	hud.quantity_inputs.water.value = 1
	check(hud.deposit_receipt.is_empty() and not hud.footer.text.contains("Último"), "editing a new draft clears previous receipt")
	s.stash.ammo = 0
	hud.refresh()
	world.deposit_reject = true
	await click_control(hud.confirm_button)
	check(hud.deposit_receipt.status == "observed" and hud.deposit_receipt.deposited.is_empty() and hud.review_label.text.contains("Nenhuma unidade depositada"), "authority rejection reports zero deposited instead of false success")
	world.deposit_reject = false
	world.authoritative = false
	world.network = FixtureNetwork.new()
	hud.refresh()
	var remote_inventory: Dictionary = s.inventory.duplicate(true)
	var remote_stash: Dictionary = s.stash.duplicate(true)
	await click_control(hud.confirm_button)
	check(hud.deposit_receipt == {"status": "pending"} and hud.footer.text.contains("sem confirma") and not hud.notice_label.text.contains("Transferência confirmada"), "remote request never claims success without acknowledgement")
	check(s.inventory == remote_inventory and s.stash == remote_stash, "remote request does not mutate local resources")
	await _capture_resource_state("deposit-receipt-remote")
	# An unrelated snapshot delta is not a transaction acknowledgement.
	s.inventory.water -= 1
	s.stash.water += 1
	hud.refresh()
	check(hud.deposit_receipt == {"status": "pending"}, "snapshot balance changes cannot fabricate a remote receipt")
	world.network.active = false
	await click_control(hud.confirm_button)
	check(hud.deposit_receipt == {"status": "unknown"} and not hud.notice_label.text.contains("Transferência confirmada"), "disconnected request cannot claim host acknowledgement")
	world.network = null
	world.authoritative = true
	s.inventory = inventory.duplicate(true)
	s.stash = stash.duplicate(true)
	hud.refresh()
	for spin in hud.quantity_inputs.values():
		spin.value = 0
	hud.quantity_inputs.food.value = 1
	await click_control(hud.confirm_button)
	check(hud.deposit_receipt.status == "observed" and hud.deposit_receipt.deposited == {"food": 1} and hud.deposit_receipt.remaining.is_empty(), "fully accepted local request reports exact deposited units")
	await _capture_resource_state("deposit-receipt-complete")
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	world.calls = calls
	world.notice_text = old_notice
	hud.deposit_receipt.clear()
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _test_withdraw_quantities(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	var calls: Array = world.calls.duplicate(true)
	s.shelter_built = true
	s.in_shelter = true
	for kind in s.inventory: s.inventory[kind] = 0
	s.inventory.water = 8
	s.stash.food = 7
	hud.show_tab("stock")
	hud.quantity_inputs.water.value = 2
	var draft: Dictionary = hud.selected_quantities()
	await click_control(hud.withdraw_buttons.food)
	check(hud.withdraw_kind == "food" and hud.withdraw_quantity.value == 1 and hud.withdraw_quantity.max_value == 4, "withdrawal selector is bounded by stock and free backpack slots")
	check(world.calls == calls and s.stash.food == 7 and hud.selected_quantities() == draft, "opening withdrawal is read-only and preserves deposit draft")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(hud.withdraw_quantity.value == 2 and world.calls == calls, "controller adjusts withdrawal quantity without transferring")
	await tap_controller(JOY_BUTTON_A)
	check(root.gui_get_focus_owner() == hud.review_scroll and world.calls == calls, "controller A reviews rather than withdrawing")
	await click_control(hud.select_all_button)
	check(hud.withdraw_quantity.value == 4 and hud.review_capacity.text.contains("12/12"), "maximum previews filled backpack without mutation")
	await _capture_resource_state("withdraw-review-max")
	await click_control(hud.clear_selection_button)
	check(hud.withdraw_kind.is_empty() and hud.selected_quantities() == draft and world.calls == calls, "cancel restores deposit draft without transferring")
	await click_control(hud.withdraw_buttons.food)
	hud.withdraw_quantity.value = 3
	await click_control(hud.confirm_button)
	check(s.inventory.food == 3 and s.stash.food == 4 and world.calls.size() == calls.size() + 3, "confirmed local quantity uses exactly three validated one-unit root calls")
	check(hud.review_label.text.contains("Retirados: 3 de 3") and hud.confirm_button.disabled and root.gui_get_focus_owner() == hud.review_scroll, "withdrawal reports actual result and prevents accidental repeat")
	await _capture_resource_state("withdraw-result")
	await tap_controller(JOY_BUTTON_A)
	check(world.calls.size() == calls.size() + 3, "reading withdrawal result cannot repeat transaction")
	await click_control(hud.clear_selection_button)
	s.inventory.water = 0
	hud.quantity_inputs.water.value = 0
	await click_control(hud.withdraw_buttons.food)
	hud.withdraw_quantity.value = 3
	hud.confirm_button.grab_focus()
	hud.refresh()
	check(root.gui_get_focus_owner() == hud.confirm_button, "live refresh preserves withdrawal confirmation focus independently of deposit draft")
	world.withdraw_budget = 1
	await click_control(hud.confirm_button)
	check(s.inventory.food == 4 and s.stash.food == 3 and world.calls.size() == calls.size() + 5 and hud.review_label.text.contains("Retirados: 1 de 3"), "batch stops immediately after root refuses a unit and reports partial result")
	world.withdraw_budget = -1
	await click_control(hud.clear_selection_button)
	await click_control(hud.withdraw_buttons.food)
	s.inventory.water = 8
	hud.refresh()
	check(hud.withdraw_quantity.value == 0 and hud.confirm_button.disabled, "live capacity loss clamps draft and disables confirmation")
	await click_control(hud.clear_selection_button)
	s.inventory.water = 0
	world.authoritative = false
	world.network = FixtureNetwork.new()
	hud.refresh()
	await click_control(hud.withdraw_buttons.food)
	check(hud.withdraw_quantity.max_value == 1 and hud.review_label.text.contains("uma unidade por pedido"), "remote withdrawal avoids unacknowledged batch commands")
	var before: int = s.inventory.food
	await click_control(hud.confirm_button)
	check(s.inventory.food == before and hud.review_label.text.contains("sem confirma") and world.calls.size() == calls.size() + 6, "remote withdrawal submits one request without claiming success")
	await _capture_resource_state("withdraw-remote")
	world.network.active = false
	hud.refresh()
	check(hud.confirm_button.disabled and hud.withdraw_buttons.food.disabled, "disconnection disables withdrawal")
	world.authoritative = true
	world.network = null
	hud.close_panels()
	hud.show_tab("stock")
	check(hud.withdraw_kind.is_empty() and not hud.withdraw_quantity.visible, "closing and reopening discards withdrawal draft")
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	world.calls = calls
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _test_resource_filters(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var calls: Array = world.calls.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	s.shelter_built = true
	s.in_shelter = true
	s.inventory.food = 2
	s.inventory.paper = 1
	s.stash.food = 2
	hud.show_tab("inventory")
	var button: Button = hud.resource_filter_buttons.inventory
	check(hud._visible_resource_kinds("inventory").size() == hud.inventory_rows.size(), "inventory starts with all resource rows")
	var seen: Array = []
	for i in range(5):
		hud._cycle_resource_filter("inventory", 1)
		for kind in hud._visible_resource_kinds("inventory"): seen.append(kind)
	check(seen.size() == hud.inventory_rows.size() and seen.all(func(kind): return seen.count(kind) == 1), "every current item belongs to exactly one non-all category")
	hud._cycle_resource_filter("inventory", 1)
	check(hud.resource_filters.inventory == "all", "category cycling wraps to all")
	check(button.get_global_rect().end.y <= hud.resource_filter_scrolls.inventory.get_global_rect().position.y, "inventory filter and scrolling rows do not overlap")
	await click_control(button)
	check(hud.resource_filters.inventory == "vitals" and hud.inventory_rows.food.visible and not hud.inventory_rows.paper.visible, "click filters inventory to consumables")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(hud.resource_filters.inventory == "combat" and hud._visible_resource_kinds("inventory") == ["ammo"], "controller right cycles to combat")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(hud.resource_filters.inventory == "vitals", "controller left cycles back")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.consume_buttons.food, "filter down focuses visible usable item")
	hud._cycle_resource_filter("inventory", 1)
	check(root.gui_get_focus_owner() == button and not hud.inventory_rows.food.visible, "filter hiding focused row recovers to safe filter")
	await _capture_resource_state("inventory-category-combat")
	hud.show_tab("stock")
	check(hud.resource_filters.stock == "all", "stock category is independent from inventory")
	hud._set_deposit_selection(false)
	hud.quantity_inputs.food.value = 2
	hud.quantity_inputs.paper.value = 1
	var draft: Dictionary = hud.selected_quantities()
	var preview: Dictionary = hud.deposit_preview.duplicate(true)
	var stock_button: Button = hud.resource_filter_buttons.stock
	await click_control(stock_button)
	check(hud.stock_rows.food.visible and not hud.stock_rows.paper.visible and hud.selected_quantities() == draft and hud.deposit_preview == preview, "stock filter preserves full deposit draft and preview")
	check(hud.review_label.text.contains("Fora do filtro: 1 un."), "review explicitly includes selected hidden items")
	await _capture_resource_state("stock-category-hidden-draft")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.quantity_inputs.food.get_line_edit(), "stock filter down focuses first visible quantity")
	for i in range(4): await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.review_scroll, "controller skips hidden rows and reaches review")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == hud.quantity_inputs.food.get_line_edit(), "review left returns to visible quantity")
	await click_control(hud.select_all_button)
	check(hud.selected_quantities().has("paper"), "select all still includes hidden resources")
	await click_control(hud.clear_selection_button)
	check(hud.selected_quantities().is_empty(), "clear selection clears hidden resources too")
	await click_control(hud.withdraw_buttons.food)
	var wanted: float = hud.withdraw_quantity.value
	hud._cycle_resource_filter("stock", 1)
	check(hud.withdraw_kind == "food" and hud.withdraw_quantity.value == wanted and not hud.stock_rows.food.visible, "filter does not silently cancel withdrawal draft")
	await click_control(hud.clear_selection_button)
	check(hud.withdraw_kind.is_empty() and root.gui_get_focus_owner() == hud.review_scroll, "cancel hidden withdrawal returns to safe review")
	hud.show_tab("inventory")
	check(hud.resource_filters.inventory == "combat", "inventory remembers its category across tabs")
	check(world.calls == calls and s.inventory.food == 2 and s.stash.food == 2, "filtering and navigation never transfer resources")
	while hud.resource_filters.inventory != "all": hud._cycle_resource_filter("inventory", 1)
	hud.show_tab("stock")
	while hud.resource_filters.stock != "all": hud._cycle_resource_filter("stock", 1)
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _test_hide_empty_resources(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var calls: Array = world.calls.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	s.shelter_built = true
	s.in_shelter = true
	for kind in s.inventory: s.inventory[kind] = 0
	for kind in s.stash: s.stash[kind] = 0
	s.inventory.food = 2
	s.stash.paper = 3
	hud.show_tab("inventory")
	var toggle: Button = hud.resource_empty_buttons.inventory
	check(not hud.resource_hide_empty.inventory and hud.inventory_rows.paper.visible, "default keeps empty resources visible")
	await click_control(toggle)
	check(hud.resource_hide_empty.inventory and hud._visible_resource_kinds("inventory") == ["food"], "inventory hides zero counts, including stash-only items")
	check(toggle.text == "Só disponíveis" and not hud.resource_empty_labels.inventory.get_parent().visible, "toggle indicates available-only mode")
	await _capture_resource_state("inventory-available-only")
	hud.consume_buttons.food.grab_focus()
	s.inventory.food = 0
	hud.refresh()
	check(hud._visible_resource_kinds("inventory").is_empty() and hud.resource_empty_labels.inventory.get_parent().visible, "live depletion displays explicit empty state")
	check(root.gui_get_focus_owner() == hud.resource_filter_buttons.inventory and hud.action_help_panel.visible, "live depletion recovers focus and retains filter help")
	await _capture_resource_state("inventory-empty-category")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == toggle, "empty inventory navigation reaches display toggle")
	await tap_controller(JOY_BUTTON_A)
	check(not hud.resource_hide_empty.inventory and hud.inventory_rows.food.visible, "controller can restore zero-count rows from empty state")
	hud.resource_filter_buttons.inventory.grab_focus()
	await tap_controller(JOY_BUTTON_X)
	check(hud.resource_hide_empty.inventory and hud._visible_resource_kinds("inventory").is_empty(), "controller X toggles availability on category button")
	s.inventory.food = 2
	hud.refresh()
	check(hud.inventory_rows.food.visible and not hud.resource_empty_labels.inventory.get_parent().visible, "live pickup restores row without reopening")
	hud._cycle_resource_filter("inventory", 1)
	hud._cycle_resource_filter("inventory", 1)
	check(hud.resource_filters.inventory == "combat" and hud._visible_resource_kinds("inventory").is_empty(), "availability combines with category filter")
	hud.show_tab("stock")
	check(not hud.resource_hide_empty.stock, "stock availability preference is independent")
	hud._set_deposit_selection(false)
	hud.quantity_inputs.food.value = 2
	var draft: Dictionary = hud.selected_quantities()
	var preview: Dictionary = hud.deposit_preview.duplicate(true)
	await click_control(hud.resource_empty_buttons.stock)
	check(hud._visible_resource_kinds("stock").size() == 2 and hud.stock_rows.food.visible and hud.stock_rows.paper.visible, "stock shows backpack-only and stash-only resources")
	check(hud.selected_quantities() == draft and hud.deposit_preview == preview, "availability toggle preserves deposit draft and preview")
	await _capture_resource_state("stock-available-only")
	hud._cycle_resource_filter("stock", 1)
	check(hud.stock_rows.food.visible and not hud.stock_rows.paper.visible, "stock combines category and availability")
	hud._cycle_resource_filter("stock", 1)
	check(hud._visible_resource_kinds("stock").is_empty() and hud.review_label.text.contains("Fora do filtro: 2 un."), "empty category retains hidden deposit selection")
	hud.resource_filter_buttons.stock.grab_focus()
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.review_scroll, "empty stock navigation reaches review")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == hud.review_scroll, "empty stock review never focuses hidden rows")
	await _capture_resource_state("stock-empty-hidden-draft")
	hud.show_tab("inventory")
	check(hud.resource_hide_empty.inventory and hud.resource_filters.inventory == "combat", "availability and category survive tab changes")
	check(world.calls == calls and s.inventory.food == 2 and s.stash.paper == 3, "display filters never mutate resources or submit commands")
	toggle.grab_focus()
	await _tap_review_key(KEY_SPACE)
	check(not hud.resource_hide_empty.inventory and hud.inventory_rows.ammo.visible, "keyboard activates display toggle")
	await _tap_review_key(KEY_SPACE)
	check(hud.resource_hide_empty.inventory and not hud.inventory_rows.ammo.visible, "keyboard restores available-only mode")
	hud.show_tab("stock")
	while hud.resource_filters.stock != "all": hud._cycle_resource_filter("stock", 1)
	hud.quantity_inputs.food.get_line_edit().grab_focus()
	s.inventory.food = 0
	hud.refresh()
	check(not hud.stock_rows.food.visible and hud.stock_rows.paper.visible and root.gui_get_focus_owner() == hud.resource_filter_buttons.stock, "live stock depletion hides row and recovers focus")
	check(hud.selected_quantities().is_empty() and hud.confirm_button.disabled, "live depletion clamps stale selection and blocks deposit")
	s.stash.food = 1
	hud.refresh()
	check(hud.stock_rows.food.visible and hud.quantity_inputs.food.max_value == 0, "stash refill restores withdrawal row without inventing backpack units")
	s.inventory.food = 2
	s.stash.food = 0
	hud.show_tab("inventory")
	hud._toggle_resource_empty("inventory")
	while hud.resource_filters.inventory != "all": hud._cycle_resource_filter("inventory", 1)
	hud.show_tab("stock")
	hud._toggle_resource_empty("stock")
	while hud.resource_filters.stock != "all": hud._cycle_resource_filter("stock", 1)
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _test_resource_sort(hud, world) -> void:
	var s = world.session
	var inventory: Dictionary = s.inventory.duplicate(true)
	var stash: Dictionary = s.stash.duplicate(true)
	var calls: Array = world.calls.duplicate(true)
	var built: bool = s.shelter_built
	var inside: bool = s.in_shelter
	s.shelter_built = true
	s.in_shelter = true
	for kind in s.inventory: s.inventory[kind] = 0
	for kind in s.stash: s.stash[kind] = 0
	s.inventory.food = 2
	s.inventory.water = 3
	s.inventory.scrap = 3
	s.stash.food = 5
	s.stash.paper = 4
	hud.show_tab("inventory")
	var button: Button = hud.resource_sort_buttons.inventory
	check(hud._visible_resource_kinds("inventory") == hud.inventory_rows.keys(), "default order preserves original resource order")
	await click_control(button)
	check(hud.resource_sort.inventory == "name" and hud._visible_resource_kinds("inventory").front() == "water", "alphabetical sort uses Portuguese names and ignores accents")
	check(hud.inventory_rows.water.get_index() == 0, "visual row order matches alphabetical navigation")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(hud.resource_sort.inventory == "quantity" and hud._visible_resource_kinds("inventory").slice(0, 3) == ["water", "scrap", "food"], "quantity descending uses alphabetical tie-break")
	await click_control(hud.resource_empty_buttons.inventory)
	check(hud._visible_resource_kinds("inventory") == ["water", "scrap", "food"], "quantity sorting composes with available-only filter")
	hud.consume_buttons.water.grab_focus()
	s.inventory.food = 5
	hud.refresh()
	await process_frame
	check(hud._visible_resource_kinds("inventory").front() == "food" and hud.inventory_rows.food.get_index() == 0, "live quantity changes reorder actual rows")
	check(root.gui_get_focus_owner() == hud.consume_buttons.water, "live reorder preserves focused item")
	await _capture_resource_state("inventory-sort-quantity")
	button.grab_focus()
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(hud.resource_sort.inventory == "category" and hud._visible_resource_kinds("inventory") == ["water", "food", "scrap"], "category sort groups then sorts by name")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.resource_filter_buttons.inventory, "sort down reaches category selector")
	await tap_controller(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == button, "category up reaches sort selector")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(hud.resource_sort.inventory == "quantity", "controller cycles sort backwards")
	await _tap_review_key(KEY_SPACE)
	check(hud.resource_sort.inventory == "category", "keyboard activates sort selector")
	hud.show_tab("stock")
	check(hud.resource_sort.stock == "default", "stock has independent order")
	hud._set_deposit_selection(false)
	hud.quantity_inputs.food.value = 5
	hud.quantity_inputs.water.value = 3
	var draft: Dictionary = hud.selected_quantities()
	var preview: Dictionary = hud.deposit_preview.duplicate(true)
	await click_control(hud.resource_sort_buttons.stock)
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(hud._visible_resource_kinds("stock").slice(0, 4) == ["food", "paper", "water", "scrap"], "stock quantity sort counts carried plus stored units")
	check(hud.selected_quantities() == draft and hud.deposit_preview == preview, "sorting preserves selection and authoritative preview priority")
	await click_control(hud.resource_empty_buttons.stock)
	check(hud._visible_resource_kinds("stock") == ["food", "paper", "water", "scrap"], "stock sorted availability includes stash-only items")
	await _capture_resource_state("stock-sort-quantity")
	hud.resource_sort_buttons.stock.grab_focus()
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.quantity_inputs.food.get_line_edit(), "sorted stock navigation starts at first displayed row")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == hud.quantity_inputs.paper.get_line_edit(), "controller follows sorted visual row order")
	check(_label_fits(hud.stock_title) and not hud.stock_title.get_rect().intersects(hud.resource_sort_buttons.stock.get_rect()), "sort selector fits beside stock capacity")
	hud.show_tab("inventory")
	check(hud.resource_sort.inventory == "category" and _label_fits(hud.inventory_capacity_label), "inventory remembers sort and capacity remains legible")
	check(world.calls == calls and s.inventory.food == 5 and s.stash.food == 5, "sort and navigation do not mutate resources or issue commands")
	while hud.resource_sort.inventory != "default": hud._cycle_resource_sort("inventory", 1)
	hud._toggle_resource_empty("inventory")
	hud.show_tab("stock")
	while hud.resource_sort.stock != "default": hud._cycle_resource_sort("stock", 1)
	hud._toggle_resource_empty("stock")
	check(hud._visible_resource_kinds("stock") == hud.stock_rows.keys() and hud.stock_rows.food.get_index() == 0, "default restores original visual and navigation order")
	s.inventory = inventory
	s.stash = stash
	s.shelter_built = built
	s.in_shelter = inside
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _test_resource_preferences(hud, world) -> void:
	var path: String = hud.resource_preferences_path
	var calls: Array = world.calls.duplicate(true)
	var inventory: Dictionary = world.session.inventory.duplicate(true)
	var stash: Dictionary = world.session.stash.duplicate(true)
	hud.show_tab("inventory")
	await click_control(hud.resource_filter_buttons.inventory)
	await click_control(hud.resource_empty_buttons.inventory)
	await click_control(hud.resource_sort_buttons.inventory)
	hud.show_tab("stock")
	hud._cycle_resource_filter("stock", 1)
	hud._cycle_resource_filter("stock", 1)
	hud._cycle_resource_sort("stock", 1)
	hud._cycle_resource_sort("stock", 1)
	check(FileAccess.file_exists(path) and not FileAccess.file_exists(path + ".tmp"), "preferences save immediately without temporary residue")
	var saved = JSON.parse_string(FileAccess.get_file_as_string(path))
	check(saved is Dictionary and saved.keys().size() == 3 and saved.inventory.keys().size() == 3 and saved.stock.keys().size() == 3 and saved.version == 1, "preferences store only presentation fields and version")
	check(saved.inventory == {"category": "vitals", "sort": "name", "hide_empty": true} and saved.stock == {"category": "combat", "sort": "quantity", "hide_empty": false}, "independent preferences survive repeated saves")
	var before := FileAccess.get_file_as_string(path)
	hud.refresh()
	hud.close_panels()
	check(FileAccess.get_file_as_string(path) == before, "refresh and close never rewrite preferences")
	var restored = load("res://codigo/interface/full_campaign_hud.gd").new()
	restored.world = world
	restored.resource_preferences_path = path
	root.add_child(restored)
	await process_frame
	check(restored.resource_filters == hud.resource_filters and restored.resource_sort == hud.resource_sort and restored.resource_hide_empty == hud.resource_hide_empty, "new HUD restores choices before building controls")
	restored.show_tab("inventory")
	check(restored.resource_filter_buttons.inventory.text.begins_with("Consumíveis") and restored.resource_empty_buttons.inventory.text == "Só disponíveis" and restored.resource_sort_buttons.inventory.text.begins_with("Nome A-Z"), "restored choices are visible in actual controls")
	await _capture_resource_state("inventory-restored-preferences")
	restored.show_tab("stock")
	check(restored.resource_filters.stock == "combat" and restored.resource_sort_buttons.stock.text.begins_with("Quantidade"), "stock restores its independent controls")
	restored.close_panels()
	restored.queue_free()
	await process_frame
	var probe = load("res://codigo/interface/full_campaign_hud.gd").new()
	probe.resource_preferences_path = path
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string("{broken")
	file.close()
	probe._load_resource_preferences()
	check(probe.resource_filters.inventory == "all" and probe.resource_sort.stock == "default" and not probe.resource_hide_empty.inventory and not probe.resource_preferences_warning.is_empty(), "malformed preferences safely fall back to defaults")
	file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify({"version": 1, "inventory": {"category": "unknown", "sort": "name", "hide_empty": "true"}, "stock": {"category": "maps", "sort": 4, "hide_empty": true}}))
	file.close()
	probe._load_resource_preferences()
	check(probe.resource_filters.inventory == "all" and probe.resource_sort.inventory == "name" and not probe.resource_hide_empty.inventory and probe.resource_filters.stock == "maps" and probe.resource_sort.stock == "default" and probe.resource_hide_empty.stock, "invalid fields fall back independently")
	file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify({"version": 99, "inventory": {"sort": "future"}}))
	file.close()
	before = FileAccess.get_file_as_string(path)
	probe._load_resource_preferences()
	probe.resource_sort.inventory = "quantity"
	probe._save_resource_preferences()
	check(probe.resource_preferences_read_only and FileAccess.get_file_as_string(path) == before, "unknown version is preserved")
	DirAccess.remove_absolute(path)
	probe._load_resource_preferences()
	check(probe.resource_filters.inventory == "all" and probe.resource_sort.inventory == "default" and not probe.resource_hide_empty.stock and not probe.resource_preferences_read_only, "missing file restores defaults")
	probe.resource_preferences_path = path + "/missing/prefs.json"
	probe._save_resource_preferences()
	check(not probe.resource_preferences_warning.is_empty(), "write failure is diagnosed without blocking gameplay")
	probe.free()
	check(world.calls == calls and world.session.inventory == inventory and world.session.stash == stash, "preferences never change gameplay or issue commands")
	hud._load_resource_preferences()
	hud._update_resource_filter("inventory")
	hud._update_resource_filter("stock")
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()

func _test_resource_reset(hud, world) -> void:
	var path: String = hud.resource_preferences_path
	var calls: Array = world.calls.duplicate(true)
	var inventory: Dictionary = world.session.inventory.duplicate(true)
	var stash: Dictionary = world.session.stash.duplicate(true)
	hud.show_tab("inventory")
	hud._cycle_resource_filter("inventory", 1)
	hud._toggle_resource_empty("inventory")
	hud._cycle_resource_sort("inventory", 1)
	hud.show_tab("stock")
	hud._cycle_resource_filter("stock", 1)
	hud._toggle_resource_empty("stock")
	hud._cycle_resource_sort("stock", 1)
	var draft: Dictionary = hud.selected_quantities()
	var orientation: int = hud.minimap_orientation.selected
	hud._reset_resource_preferences()
	check(hud.resource_filters.inventory != "all", "reset is ignored outside settings")
	hud.show_tab("settings")
	await process_frame
	check(root.gui_get_focus_owner() == hud.minimap_orientation, "settings still starts on minimap option")
	await tap_controller(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == hud.resource_reset_button and hud.action_help_label.text.contains("saves"), "controller reaches reset and explains its scope")
	await tap_controller(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == hud.minimap_orientation, "controller returns to minimap option")
	await tap_controller(JOY_BUTTON_DPAD_DOWN)
	await tap_controller(JOY_BUTTON_A)
	check(hud.resource_filters == {"inventory": "all", "stock": "all"} and hud.resource_sort == {"inventory": "default", "stock": "default"} and hud.resource_hide_empty == {"inventory": false, "stock": false}, "controller resets both resource menus to defaults")
	check(hud.resource_reset_status.text.contains("salvos") and root.gui_get_focus_owner() == hud.resource_reset_button, "reset reports saved status and retains focus")
	check(hud.selected_quantities() == draft and hud.minimap_orientation.selected == orientation, "reset preserves transfer draft and minimap orientation")
	var saved = JSON.parse_string(FileAccess.get_file_as_string(path))
	check(saved.inventory == {"category": "all", "sort": "default", "hide_empty": false} and saved.stock == saved.inventory, "reset persists defaults for both pages")
	await _capture_resource_state("settings-reset-preferences")
	hud.show_tab("inventory")
	check(hud._visible_resource_kinds("inventory") == hud.inventory_rows.keys(), "inventory restores all rows and original order")
	hud._cycle_resource_sort("inventory", 1)
	hud.show_tab("settings")
	await click_control(hud.resource_reset_button)
	check(hud.resource_sort.inventory == "default", "mouse resets preferences")
	hud.show_tab("stock")
	hud._cycle_resource_sort("stock", 1)
	hud.show_tab("settings")
	hud.resource_reset_button.grab_focus()
	await _tap_review_key(KEY_SPACE)
	check(hud.resource_sort.stock == "default", "keyboard resets preferences")
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify({"version": 99, "stock": {"sort": "future"}}))
	file.close()
	var before := FileAccess.get_file_as_string(path)
	hud._load_resource_preferences()
	hud.resource_sort.stock = "quantity"
	await click_control(hud.resource_reset_button)
	check(hud.resource_sort.stock == "default" and FileAccess.get_file_as_string(path) == before and hud.resource_reset_status.text.contains("sessão"), "reset preserves incompatible file and reports session-only result")
	check(world.calls == calls and world.session.inventory == inventory and world.session.stash == stash, "reset never changes gameplay or sends commands")
	check(_label_fits(hud.resource_reset_status) and hud.pages.settings.get_global_rect().encloses(hud.resource_reset_button.get_global_rect()), "reset controls fit settings page")
	DirAccess.remove_absolute(path)
	hud._load_resource_preferences()
	hud.close_panels()
	hud._transfer_prepared = false
	hud.refresh()
