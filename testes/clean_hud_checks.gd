extends SceneTree
## Production HUD with real session/map; no saves or live network.
const HudChecks = preload("res://testes/full_campaign_hud_checks.gd")
var passed: Array[String] = []
var failed: Array[String] = []

class StatusWorld extends HudChecks.FixtureWorld:
	var survivor_status := "active"
	var sleeping := false
	var rain := 0.0
	func condition_index() -> int: return 1
	func precipitation() -> float: return rain
	func local_record() -> Dictionary:
		return {"map": map_model, "status": survivor_status, "sleeping": sleeping}

class DevWorld extends StatusWorld:
	var developer_mode := true
	func is_developer_mode() -> bool:
		return developer_mode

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

func run() -> void:
	create_timer(25).timeout.connect(func(): check(false, "clean HUD watchdog"); finish())
	root.content_scale_size = Vector2i(640, 360)
	root.size = Vector2i(640, 360)
	var world := StatusWorld.new()
	world.session = load("res://codigo/sistema/full_session.gd").new()
	world.campaign = HudChecks.FixtureCampaign.new()
	world.campaign.layout = load("res://codigo/mundo/world_layout.gd").new()
	world.campaign.layout.generate(20261024)
	world.map_model = load("res://codigo/mundo/campaign_map.gd").new()
	world.map_model.configure(world.campaign.layout)
	world.session.inventory.map = 1
	world.player = HudChecks.FixturePlayer.new()
	world.add_child(world.player)
	root.add_child(world)
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = world
	root.add_child(hud)
	await process_frame
	hud.refresh()
	check(hud.conditions_label.text.contains("CONDIÇÃO Vento"), "dry wind")
	world.rain = 0.02
	hud.refresh()
	check(hud.conditions_label.text.contains("CONDIÇÃO Chuva"), "rain replaces wind")
	world.rain = 0.01
	hud.refresh()
	check(hud.conditions_label.text.contains("CONDIÇÃO Vento"), "wind returns at dry threshold")
	check(hud.status_panel.size.y == 32, "default top bar uses only 32px in normal mode")
	var bars_ok := true
	for bar: ProgressBar in [hud.health_bar, hud.food_bar, hud.water_bar, hud.stamina_bar]:
		bars_ok = bars_ok and bar.is_visible_in_tree() and bar.size.y <= 5 and bar.get_rect().end.y <= 32
	check(bars_ok, "all four slim survival bars stay visible inside the compact panel")
	for key: String in ["health", "hunger", "thirst", "stamina"]:
		check(hud.status_fields[key].is_visible_in_tree() and not hud.status_fields[key].text.is_empty(), "resource keeps named numeric label: " + key)
	check(not hud.conditions_label.visible and not hud.seed_label.visible, "conditions XP seed and clock are hidden by default")
	check(not hud.help_panel.visible and hud.minimap.visible and hud.minimap.has_physical_map, "control wall stays hidden while approved minimap stays visible with carried map")
	check(hud.active_tab.is_empty() and not hud.modal.visible, "clean presentation never opens a modal")
	check(hud.has_method("set_details_visible") and hud.has_method("toggle_details"), "root can own F1 using explicit HUD detail APIs")
	if hud.has_method("set_details_visible") and hud.has_method("toggle_details"):
		hud.set_details_visible(true)
		await process_frame
		check(hud.details_visible and hud.status_panel.size.y == 64 and hud.conditions_label.visible and hud.seed_label.visible and hud.help_panel.visible and hud.minimap.visible, "details restore conditions XP seed clock controls and carried minimap together")
		check(hud.conditions_label.get_visible_line_count() == 2 and hud.conditions_label.text.contains("XP") and hud.seed_label.text.contains("SEED"), "details keep both complete original status lines readable")
		check(hud.seed_label.get_rect().position.y >= hud.details_button.get_rect().end.y, "expanded seed text never overlaps corner detail button")
		hud.set_details_visible(false)
		check(not hud.details_visible and hud.status_panel.size.y == 32 and not hud.help_panel.visible and hud.minimap.visible, "explicit compact return resets optional details without hiding required minimap")
		check(hud.get("details_button") is Button and hud.details_button.is_visible_in_tree(), "compact HUD exposes clickable detail control")
		if hud.get("details_button") is Button:
			await click_control(hud.details_button)
			check(hud.details_visible and hud.help_panel.visible, "real corner button click expands details")
			await click_control(hud.details_button)
			check(not hud.details_visible and not hud.help_panel.visible, "second real click returns clean HUD")
		hud.toggle_details()
		check(hud.details_visible, "F1 helper toggles detailed mode on")
		hud.toggle_details()
		check(not hud.details_visible, "F1 helper toggles detailed mode off")
		hud.show_tab("map")
		check(hud.map_panel.visible and hud.active_tab == "map" and hud.map_panel.get_rect().size.y >= 320, "full map remains available almost fullscreen independent of detail visibility")
		hud.close_panels()
		check(hud.minimap.visible, "closing full map returns to always-visible minimap")
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(15, 25, 18)
	camera.look_at(world.player.global_position)
	camera.make_current()
	world.map_model.add_waypoint(Vector2(100, 0))
	hud.refresh()
	check(hud.compass.visible and hud.minimap.visible, "active destination compass and required minimap remain available in compact mode")
	world.session.damage_weapon("melee", 85)
	hud.refresh()
	check(hud.warning_label.is_visible_in_tree() and hud.warning_label.text.contains("Pé de cabra"), "near-break damage warning survives removal of verbose conditions")
	check(hud.get("state_label") is Label, "clean HUD exposes a concise critical-state label")
	if hud.get("state_label") is Label:
		for status: String in ["downed", "waiting", "dead"]:
			world.survivor_status = status
			hud.refresh()
			var expected: String = {"downed": "CAÍDO", "waiting": "AGUARDANDO", "dead": "FATAL"}[status]
			check(hud.state_label.visible and hud.state_label.text.contains(expected) and not hud.state_label.text.contains("WASD") and not hud.help_panel.visible, "critical state stays visible without control wall: " + status)
		world.survivor_status = "active"
		world.paused = true
		hud.refresh()
		check(hud.state_label.visible and hud.state_label.text.contains("PAUSA"), "pause remains explicit in clean mode")
		world.paused = false
		world.finished = true
		hud.refresh()
		check(hud.state_label.text.contains("ENCERRADA"), "campaign ending remains explicit without verbose controls")
		world.finished = false
		hud.refresh()
		check(not hud.state_label.visible and hud.state_label.text.is_empty(), "critical label resets after recovery or restart")
	world.combat = load("res://codigo/combate/campaign_combat.gd").new()
	world.add_child(world.combat)
	hud.refresh()
	check(hud.get("ammo_label") is Label, "armed HUD exposes a minimal ammo label")
	if hud.get("ammo_label") is Label:
		check(hud.ammo_label.visible and hud.ammo_label.text == "4/4" and hud.ammo_label.position.x >= 560 and hud.ammo_label.position.y >= 320, "loaded ammunition uses only bottom-right count")
		world.combat.magazine = 2
		hud.refresh()
		check(hud.ammo_label.text == "2/4", "ammo tracks real magazine progression")
		hud.set_details_visible(true)
		check(not hud.ammo_label.visible and hud.conditions_label.text.contains("PISTOLA 2/4"), "detailed ammo stays in conditions instead of overlapping bottom control strip")
		hud.set_details_visible(false)
		world.session.damage_weapon("firearm", 100)
		hud.refresh()
		check(not hud.ammo_label.visible, "destroyed or missing firearm never shows ammunition")
	hud.show_tab("workshop")
	check(hud.repair_buttons.melee.disabled, "normal workshop still requires built shelter and presence")
	hud.show_tab("craft")
	check(hud.craft_map_button.disabled, "normal crafting still requires actual recipe")
	hud.close_panels()
	world.notice_text = "Recarga indisponível: sem munição."
	hud.refresh()
	check(hud.notice_label.visible and hud.notice_label.text == world.notice_text, "changed world failure notice is actually visible in clean mode")
	var expiry_start := Time.get_ticks_msec()
	world.session.inventory.map = 0
	hud.show_tab("map")
	check(hud.notice_label.visible and hud.notice_label.text.begins_with("Fabrique e carregue"), "map access denial remains clear despite hidden controls")
	# Wait wall-clock time: fixed-fps regression timers may run faster than real time.
	while Time.get_ticks_msec() - expiry_start < 4300:
		OS.delay_msec(10)
		await process_frame
	check(not hud.notice_label.visible and world.notice_text == "Recarga indisponível: sem munição.", "map denial expires near four seconds without clearing world information")
	world.notice_text = "Outro erro de ação."
	hud.refresh()
	check(hud.notice_label.visible and hud.notice_label.text == world.notice_text, "changed notice becomes visible again after expiry")
	world.paused = true
	expiry_start = Time.get_ticks_msec()
	while Time.get_ticks_msec() - expiry_start < 4300:
		hud.refresh()
		OS.delay_msec(10)
		await process_frame
	check(not hud.notice_label.visible and hud.notice_label.text == world.notice_text, "persistent unchanged notice expires even across refresh and pause without erasing its text")
	world.paused = false
	hud.queue_free()
	world.queue_free()
	await process_frame
	var dev_world := DevWorld.new()
	dev_world.session = load("res://codigo/sistema/full_session.gd").new()
	root.add_child(dev_world)
	var dev_hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	dev_hud.world = dev_world
	root.add_child(dev_hud)
	await process_frame
	check(dev_hud.status_panel.size.y == 32 and not dev_hud.help_panel.visible and not dev_hud.conditions_label.visible, "developer mode is also clean by default")
	check(dev_hud.get("details_button") is Button, "developer badge is an actual public detail button")
	if dev_hud.get("details_button") is Button:
		check(dev_hud.details_button.text == "DEV · F1 detalhes", "developer badge names mode and detail shortcut without verbose controls")
		await click_control(dev_hud.details_button)
		check(dev_hud.details_visible and dev_hud.help_panel.visible, "developer badge really toggles details")
		dev_hud.set_details_visible(false)
	dev_world.session.damage_weapon("melee", 60)
	dev_world.session.weapons.melee.handling = 1
	dev_hud.show_tab("workshop")
	check(not dev_hud.repair_buttons.melee.disabled and dev_hud.repair_buttons.melee.text.contains("grátis") and dev_hud.workshop_stock.text.contains("DEV"), "developer repair is free and available outdoors with zero stash scrap")
	check(dev_hud.upgrade_buttons.melee.disabled and dev_hud.upgrade_buttons.melee.text.contains("aplicado"), "already-unlocked handling is displayed as acquired")
	await click_control(dev_hud.repair_buttons.melee)
	check(dev_world.calls == [["repair", "melee"]], "developer repair click delegates exact action to root instead of mutating session")
	dev_world.session.weapons.melee.durability = 100
	dev_hud.refresh()
	check(dev_hud.repair_buttons.melee.disabled, "undamaged developer weapon does not request repair")
	dev_world.session.damage_weapon("melee", 100)
	dev_hud.refresh()
	check(dev_hud.repair_buttons.melee.disabled, "nonexistent destroyed weapon cannot be repaired even in developer mode")
	dev_hud.show_tab("craft")
	check(not dev_hud.craft_map_button.disabled, "developer free craft is enabled without recipe while bag has space")
	dev_world.session.inventory.food += dev_world.session.capacity - dev_world.session.bag_count()
	dev_hud.refresh()
	check(dev_hud.craft_map_button.disabled, "developer free craft still respects bag capacity")
	dev_world.session.inventory.food -= 1
	dev_world.session.permadead = true
	dev_hud.refresh()
	check(dev_hud.craft_map_button.disabled, "developer free craft never enables permanently dead survivor")
	dev_world.session.permadead = false
	dev_hud.close_panels()
	check(not dev_hud.conditions_label.visible and not dev_hud.help_panel.visible and dev_hud.status_panel.size.y == 32, "closing developer menus preserves compact default")
	dev_hud.queue_free()
	dev_world.queue_free()
	await process_frame
	finish()
