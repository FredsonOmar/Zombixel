extends SceneTree
## Production building interactions; isolated userdata, no personal saves.
var game
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func frames(n: int = 3) -> void:
	for _i: int in range(n): await physics_frame
	await process_frame
func stage(at: Vector3) -> void:
	game.player.position = at
	game.campaign.set_position(game.local_identity, at)
func run() -> void:
	create_timer(100).timeout.connect(func(): push_error("SHELTER RUNTIME TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	await frames(5)
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy: CharacterBody3D in game.enemies: enemy.set_physics_process(false)
	var api: bool = game.has_method("shelter_context") and game.has_method("shelter_action") and game.has_method("_building_has_infected") and game.has_method("_entry_under_attack")
	check(api, "production scene exposes building shelter interactions and authoritative threat callbacks")
	if api: await shelter_flow()
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func shelter_flow() -> void:
	var building: Dictionary = game.campaign.layout.buildings[0]
	var id: String = building.id
	var room: Dictionary = building.rooms[0]
	var start: Vector3 = game.campaign.layout.room_position(building, room)
	stage(start)
	game.player.aim_direction = Vector3.RIGHT
	game.refresh_stream(true)
	for enemy: CharacterBody3D in game.enemies: enemy.set_physics_process(false)
	check(not game.session.has_map() and game.shelter_context().checked >= 1, "physical room inspection works without consulting or carrying a map")
	check(game.shelter_context().reason.contains("cômodos") and not game.shelter_context().reason.contains("rooms_unchecked"), "actual shelter denial explains unchecked rooms in Portuguese rather than a model reason code")
	game.shelter_action("activate_shelter")
	check(game.campaign.shelter.is_empty(), "actual activation action rejects unchecked rooms and missing bed")
	var production: Dictionary = game.campaign.construction_rules.duplicate(true)
	check(production == {"bed": {"scrap": 2}, "repair": {"scrap": 1}, "barricade": {"scrap": 1}}, "production construction costs")
	game.campaign.construction_rules.bed = {}
	var old_inventory: Dictionary = game.session.inventory.duplicate(true)
	game.shelter_action("craft_bed")
	check(game.session.inventory == old_inventory and game.notice_text.contains("defin"), "missing bed recipe is explicitly pending and never grants a free bed")
	game.campaign.construction_rules.bed = production.bed
	for kind: String in game.session.inventory: game.session.inventory[kind] = 0
	game.session.inventory.scrap = 1
	game.hud.show_tab("shelter")
	game.hud.refresh()
	var craft: Button = game.hud.shelter_buttons.craft_bed
	check(craft.disabled and game.hud.shelter_reason_label.text.contains("Falta para fabricar cama: Sucata ×1."), "one scrap short")
	game.session.inventory.scrap = 2
	game.hud.refresh()
	check(not craft.disabled and not game.hud.shelter_reason_label.text.contains("Falta para fabricar"), "exact price clears deficit")
	await frames(3)
	craft.grab_focus()
	await frames(2)
	game.hud._shelter_request("craft_bed")
	await frames(5)
	var view: Rect2 = game.hud.shelter_scroll.get_global_rect()
	print("ROWS ", view, " ", craft.get_global_rect(), " ", game.hud.shelter_buttons.activate_shelter.get_global_rect(), " ", game.hud.shelter_reason_label.get_global_rect())
	check(game.hud.nav_buttons.get("shelter", game.hud.close_button).has_focus(), "spent recipe restores safe modal focus")
	check(view.encloses(craft.get_global_rect()) and view.encloses(game.hud.shelter_buttons.activate_shelter.get_global_rect()), "both action rows after crafting")
	check(game.hud.shelter_reason_label.text.count("Cama fabricada") == 1 and not game.hud.notice_label.visible and game.session.inventory.scrap == 0 and game.session.inventory.bed == 1, "single confirmation and payment")
	game.hud.close_panels()
	game.session.inventory.bed = 0
	game.session.inventory.scrap = 8
	game.shelter_action("craft_bed")
	check(game.session.inventory.bed == 1 and game.session.inventory.scrap == 6, "real command crafts a bed with production materials")
	game.shelter_action("place_bed")
	check(game.campaign.beds.has(id) and game.session.inventory.bed == 0, "placing through production action consumes carried bed inside the chosen building")
	game._refresh_shared_props()
	var bed_root: Node = game.actors.get_node_or_null("ShelterBeds")
	check(bed_root != null and bed_root.find_children("*", "MeshInstance3D", true, false).size() > 0, "placed bed has actual rendered meshes rather than a state-only marker")
	for checked: Dictionary in building.rooms:
		stage(game.campaign.layout.room_position(building, checked))
	stage(start)
	check(game.shelter_context().checked == game.shelter_context().total, "visiting every real room completes the independent inspection requirement")
	game._spawn_enemy_record(id + "_guard", start + Vector3(1, 0, 0), "walker", 40)
	var intruder: CharacterBody3D = game.enemies.back()
	intruder.set_physics_process(false)
	check(game._building_has_infected(id), "live infected in actual building prevents declaring it clear")
	game.shelter_action("activate_shelter")
	check(game.campaign.shelter.is_empty(), "activation remains denied with every room checked and bed placed but an infected alive")
	intruder.active = false
	intruder.health = 0
	game.infected_state[id + "_guard"] = {"position": intruder.position, "dead": true, "health": 0, "kind": "walker"}
	game.shelter_action("activate_shelter")
	check(not game.campaign.shelter.is_empty() and game.session.shelter_built and game.campaign.barricades.is_empty(), "cleared building activates with placed bed and no mandatory barricades")
	game.campaign.enter_shelter(game.local_identity)
	check_sleep_outlook()
	game.session.stash.food = 1
	var base: Dictionary = game.campaign.shelter.duplicate(true)
	game.shelter_action("abandon_shelter")
	check(game.campaign.shelter == base and game.campaign.beds.has(id), "production abandonment rejects nonempty shared depot without removing base or bed")
	game.session.withdraw_item("food", 1)
	# Reinforce then damage selected entrance. Quiet entry repair is distinct from weapon repair.
	stage(building.entrance)
	game.shelter_action("reinforce_entry")
	check(game.campaign.barricades.has(id), "player chooses an authored entrance and reinforces it through production action")
	game.campaign.damage_barricade(id, 25)
	intruder.position = building.entrance + Vector3(0, 0, 0.8)
	intruder.active = true
	intruder.health = 40
	intruder.stun_time = 0
	intruder.knockdown_time = 0
	intruder.cooldown = 0
	check(game._entry_under_attack(id), "specific nearby active entry attacker is detected by the repair gate")
	var scrap: int = game.session.inventory.scrap
	game.shelter_action("repair_barricade")
	check(game.campaign.barricades[id].health == 75 and game.session.inventory.scrap == scrap, "entry under attack cannot be repaired or consume materials")
	game._damage_closed_entries(0.5)
	check(game.campaign.barricades[id].health < 75, "infected attack causes persistent barricade damage")
	intruder.stun_time = 2
	var before_hp: float = game.campaign.barricades[id].health
	game.session.inventory.scrap = 0
	game.shelter_action("repair_barricade")
	check(game.notice_text == "Falta para reparar: Sucata ×1." and game.campaign.barricades[id].health == before_hp, "repair refusal is precise")
	game.session.inventory.scrap = scrap
	game.hud.show_tab("shelter")
	game.hud.refresh()
	game.campaign.construction_rules.repair = {"scrap": 2}
	game.shelter_action("repair_barricade")
	check(game.session.inventory.scrap == scrap and game.campaign.barricades[id].health == before_hp and game.notice_text.contains("Materiais alterados"), "stale affordable quote cannot charge")
	game.campaign.construction_rules.repair = production.repair
	game.hud.refresh()
	game.shelter_action("repair_barricade")
	check(game.campaign.barricades[id].health == 100 and game.session.inventory.scrap == scrap - 1, "manual repair consumes production resources only when this entry is not being attacked")
	game.hud.close_panels()
	stage(game.campaign.shelter.position)
	game.shelter_action("abandon_shelter")
	check(game.campaign.shelter.is_empty() and not game.session.shelter_built and game.session.inventory.bed == 1 and not game.campaign.beds.has(id), "completed abandonment atomically returns bed and removes active shelter")
	check(game.campaign.barricades.has(id), "abandoning a building leaves its real barricades in the world")
	intruder.stun_time = 0
	game._damage_closed_entries(20)
	check(not game.campaign.barricades.has(id) and not game.barrier_nodes.has(id), "sustained entry attack breaks barricade and removes its blocking world presentation")

func check_sleep_outlook() -> void:
	var s = game.session
	var clock: float = game.campaign.minute
	var before: Dictionary = s.to_dict().duplicate(true)
	game.hud.show_tab("shelter")
	game.hud.refresh()
	check(game.hud.shelter_reason_label.text.contains("Comida e água preservadas"), "active shelter displays protected sleep")
	s.infection = 10.0
	var protected: Dictionary = s.sleep_forecast(60.0)
	check(protected.sheltered and protected.food == s.hunger and protected.water == s.thirst and protected.infection > 10.0 and s.infection == 10.0, "protected forecast progresses infection without mutating needs")
	s.infection = 99.0
	game.hud.refresh()
	check(game.hud.shelter_reason_label.text.contains("Infecção fatal"), "shelter never hides fatal infection")
	s.infection = before.state.infection
	game.hud.close_panels()
	game.campaign.leave_shelter(game.local_identity)
	game.campaign.minute = 1260.0
	var prediction: Dictionary = s.sleep_forecast(game.campaign.minutes_to_morning())
	var copy = load("res://codigo/sistema/full_session.gd").new()
	copy.hunger = s.hunger
	copy.thirst = s.thirst
	copy.tick(360.0)
	check(is_equal_approx(prediction.food, copy.hunger) and is_equal_approx(prediction.water, copy.thirst), "nine hour camping forecast matches needs tick")
	s.thirst = 1.0
	check(game.shelter_context().reason.contains("Reserva esgotada"), "camping warns of water depletion even inside inactive rest area")
	var threat: Callable = game.campaign.threat_at
	game.campaign.threat_at = func(_at): return false
	game.command({"op": "sleep"})
	check(game.local_record().sleeping and game.notice_text.contains("Água 0.0"), "actual sleep command reports depleted water")
	game.command({"op": "sleep"})
	game.campaign.threat_at = threat
	s.thirst = before.state.thirst
	game.campaign.minute = 360.0
	check(game.campaign.minutes_to_morning() == 1440.0, "six targets tomorrow")
	game.campaign.minute = clock
	game.campaign.enter_shelter(game.local_identity)
	check(not game.local_record().sleeping and s.to_dict() == before, "preview and immediate cancel spend nothing and restore shelter state")
