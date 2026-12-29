extends SceneTree

var game
var failed: Array[String] = []
var passed: Array[String] = []

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func stage(point: Vector3) -> void:
	game.player.position = point
	game.campaign.set_position(game.local_identity, point)

func run() -> void:
	create_timer(50).timeout.connect(func(): quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	for i in range(5): await physics_frame
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy in game.enemies: enemy.set_physics_process(false)
	var building: Dictionary = game.campaign.layout.buildings[0]
	var id: String = building.id
	var point: Vector3 = game.campaign.layout.room_position(building, building.rooms[0])
	for room: Dictionary in building.rooms:
		stage(game.campaign.layout.room_position(building, room))
	stage(point)
	for kind: String in game.session.inventory: game.session.inventory[kind] = 0
	game.session.inventory.bed = 1
	game.session.inventory.scrap = 8
	check(game.campaign.place_bed(game.local_identity, point), "fixture places one existing bed")
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	game.infected_state[id + "_guard"] = {"dead": false, "position": point, "health": 40, "kind": "walker"}
	check(game._building_has_infected(id) and not game.campaign.activate_shelter(game.local_identity, id), "nonresident living infected blocks activation despite room checks and bed")
	game.infected_state[id + "_guard"].dead = true
	game.infected_state[id + "_guard"].health = 0
	check(game.campaign.activate_shelter(game.local_identity, id), "activation succeeds after authoritative infected death")
	game.campaign.enter_shelter(game.local_identity)
	game.session.inventory.ammo = 4
	check(not game.campaign.abandon_shelter(game.local_identity) and not game.campaign.shelter.is_empty() and game.campaign.beds.has(id), "full-bag abandonment preserves shelter and bed")
	game.session.inventory.ammo = 0
	game.session.stash.food = 1
	check(not game.campaign.abandon_shelter(game.local_identity) and game.session.stash.food == 1, "occupied shared stash rejects same-frame abandonment")
	game.session.withdraw_item("food", 1)
	check(game.campaign.abandon_shelter(game.local_identity) and not game.campaign.abandon_shelter(game.local_identity) and game.session.inventory.bed == 1, "withdrawal then duplicate abandonment returns exactly one bed")
	stage(building.entrance)
	check(game.campaign.set_barricade(game.local_identity, id, building.entrance), "fixture reinforces actual entry at retained production cost")
	game.campaign.damage_barricade(id, 25)
	game.campaign.construction_rules.repair = {"scrap": 2} # Custom cost for this checkpoint.
	game.infected_state[id + "_guard"] = {"dead": false, "position": building.entrance + Vector3(0, 0, 0.5), "health": 40, "kind": "walker"}
	check(game._entry_under_attack(id), "nonresident authoritative attacker blocks entry before restoration")
	var cached_health: float = game.campaign.barricades[id].health
	var cached_materials: int = game.session.inventory.scrap
	game.shelter_action("repair_barricade")
	check(game.campaign.barricades[id].health == cached_health and game.session.inventory.scrap == cached_materials, "streaming delay cannot grant repair or consume resources")
	DirAccess.make_dir_recursive_absolute("res://.regression/state")
	var path := "res://.regression/state/shelter-reload-fixture.json"
	check(game.save_campaign(path) == OK, "checkpoint writes a living entry attacker")
	var prior: String = game.notice_text
	check(not prior.is_empty() and game._shelter_feedback.get(game.local_identity) == prior, "blocked repair produces feedback")
	check(game.load_campaign("") == ERR_INVALID_PARAMETER and game.notice_text == prior and game._shelter_feedback.get(game.local_identity) == prior, "refused load preserves current feedback")
	check(game.load_campaign(path) == OK, "checkpoint reload restores living entry attacker state")
	check(game._shelter_feedback.is_empty() and game.notice_text.is_empty() and not game.hud.notice_label.visible, "accepted load clears stale shelter feedback immediately")
	game.set_physics_process(false)
	for actor in game.survivors.values(): actor.set_physics_process(false)
	for enemy in game.enemies: enemy.set_physics_process(false)
	game._stream_infected(Vector2(game.player.position.x, game.player.position.z))
	var attacker
	var restored_count := 0
	for enemy in game.enemies:
		if str(enemy.get_meta("id")) == id + "_guard":
			attacker = enemy
			restored_count += 1
	check(restored_count == 1 and attacker.health == 40, "persisted attacker restores once within the new-spawn exclusion radius")
	if attacker != null:
		attacker.position = building.entrance + Vector3(0, 0, 3)
		check(not game._entry_under_attack(id), "resident position takes precedence over stale cached entry position")
		attacker.position = building.entrance + Vector3(0, 0, 0.5)
	var before: float = game.campaign.barricades[id].health
	var materials: int = game.session.inventory.scrap
	check(game._entry_under_attack(id), "restored live attacker keeps its entry under attack")
	game.shelter_action("repair_barricade")
	check(before == 75 and game.campaign.barricades[id].health == before and game.session.inventory.scrap == materials, "reload cannot authorize repair or consume resources while entry is attacked")
	if attacker != null:
		game.damage_enemy(attacker, 10000)
	game.shelter_action("repair_barricade")
	check(not game._entry_under_attack(id) and game.campaign.barricades[id].health == 100 and game.session.inventory.scrap == materials - 2, "after eliminating restored attacker manual repair uses configured fixture resources")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
