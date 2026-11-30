extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	(passed if value else failed).append(label)
	print(("PASS " if value else "FAIL ") + label)

func _run() -> void:
	create_timer(45.0).timeout.connect(func() -> void: quit(1))
	var game = load("res://codigo/sistema/expedition_campaign.gd").new()
	game.automatic_persistence = false
	game.campaign = load("res://codigo/sistema/campaign_state.gd").new()
	game.campaign.setup(812)
	var bare: Dictionary = game.campaign.add_player("bare")
	var mapped: Dictionary = game.campaign.add_player("mapped")
	mapped.session.inventory.map = 1
	game.survivors = {"bare": null, "mapped": null}
	var at: Vector3 = game.campaign.layout.hospital.entrance
	game.campaign.set_position("bare", at)
	game.campaign.set_position("mapped", at)
	game._observe_nearby()
	check(bare.session.xp > 0 and bare.session.xp == mapped.session.xp, "same physical visit earns identical cell and POI XP with or without map")
	check(bare.map.visited.is_empty() and bare.map.discovered.is_empty() and bare.map.rooms.is_empty() and bare.map.observations.is_empty(), "mapless physical visit leaves all location knowledge blank")
	check(bare.session.xp == 2 + mapped.map.nearby_poi_ids(at).size() * 8 and mapped.map.discovered.is_empty(), "unchanged XP grants two per first cell and eight per nearby POI without revealing unentered buildings")
	var earned: int = bare.session.xp
	game._observe_nearby()
	check(bare.session.xp == earned and mapped.session.xp == earned, "repeated physical observation never farms progression")
	bare.session.add_item("paper")
	bare.session.add_item("pencil")
	check(bare.session.craft_map(), "mapless explorer later crafts a physical map with real carried materials")
	game._observe_nearby()
	check(bare.session.xp == earned and bare.map.visited == mapped.map.visited and bare.map.discovered == mapped.map.discovered, "later cartography records current location without paying its exploration twice")
	bare.session.inventory.map = 0
	var remembered: Dictionary = bare.map.to_dict()
	var next: Vector3 = at + Vector3(64, 0, 64)
	game.campaign.set_position("bare", next)
	game.campaign.set_position("mapped", next)
	game._observe_nearby()
	check(bare.session.xp > earned and bare.session.xp == mapped.session.xp and bare.map.to_dict() == remembered, "new mapless physical visit still pays identically without changing retained knowledge")
	earned = bare.session.xp
	bare.session.inventory.map = 1
	game._observe_nearby()
	check(bare.session.xp == earned, "replacement physical map cannot regrant visited cell or POI rewards")
	game.contexts = {"bare": {"combat": null}}
	var legacy_points: Array[Vector2] = []
	for index: int in range(160):
		legacy_points.append(Vector2(at.x, at.z))
	bare.map.waypoints = legacy_points.duplicate()
	bare.map.active_destination = -1
	game._apply_command("bare", {"op": "waypoints", "points": legacy_points, "active": 159})
	check(bare.map.active_destination == 159 and bare.map.waypoints.size() == 160, "authenticated legacy 160 point map permits selecting destination without growth")
	var grown: Array[Vector2] = legacy_points.duplicate()
	grown.append(Vector2(at.x, at.z))
	game._apply_command("bare", {"op": "waypoints", "points": grown, "active": 160})
	check(bare.map.waypoints.size() == 160 and bare.map.active_destination == 159, "legacy command cannot grow beyond existing personal count")
	legacy_points.remove_at(159)
	game._apply_command("bare", {"op": "waypoints", "points": legacy_points, "active": 158})
	check(bare.map.waypoints.size() == 159 and bare.map.active_destination == 158, "authenticated legacy map can delete while still above new addition cap")
	legacy_points.append(Vector2(at.x, at.z))
	game._apply_command("bare", {"op": "waypoints", "points": legacy_points, "active": 159})
	check(bare.map.waypoints.size() == 159, "deleted legacy excess waypoint cannot be added back by network growth")
	game.campaign.threat_at = func(_position: Vector3) -> bool: return true
	game.campaign.damage("bare", 200.0)
	game._observe_nearby()
	check(bare.session.xp == earned, "downed survivor cannot accrue exploration XP")
	game.campaign.tick(15.0)
	check(bare.status == "waiting" and not bare.session.has_map() and bare.session.xp == earned, "ordinary death drops map but preserves XP and exploration receipts")
	game.campaign.threat_at = Callable()
	check(game.campaign.respawn("bare"), "ordinary death returns the same survivor")
	game.campaign.set_position("bare", next)
	game._observe_nearby()
	check(bare.session.xp == earned, "ordinary death and respawn do not reset exploration eligibility")
	var isolated: bool = ProjectSettings.globalize_path("res://").replace("\\", "/").contains("/.regression/state/")
	check(isolated, "progression file fixtures run only in an isolated project")
	if isolated:
		var path: String = "res://physical_map_progression_fixture.json"
		var restored = load("res://codigo/sistema/campaign_state.gd").new()
		check(game.campaign.save_to(path) == OK and restored.load_from(path) == OK, "actual campaign JSON saves and reloads private progression receipts")
		game.campaign = restored
		bare = restored.players.bare
		game._observe_nearby()
		check(bare.session.xp == earned, "save reload at a rewarded position does not farm XP")
		DirAccess.remove_absolute(path)
	_test_legacy(game)
	game.campaign.setup(813)
	bare = game.campaign.add_player("bare")
	game.survivors = {"bare": null}
	check(bare.session.xp == 0 and bare.session.exploration_rewards.is_empty() and bare.map.visited.is_empty(), "explicit new character starts with no progression receipts or cartography")
	game._observe_nearby()
	check(bare.session.xp > 0 and bare.map.visited.is_empty(), "new character can earn its own first physical exploration without a map")
	game.free()
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _test_legacy(game) -> void:
	var c = load("res://codigo/sistema/campaign_state.gd").new()
	c.setup(812)
	var record: Dictionary = c.add_player("legacy")
	var at: Vector3 = c.layout.hospital.entrance
	c.set_position("legacy", at)
	record.map.visit(at)
	# Recreate authentic v2 proximity knowledge, not new v3 first-room semantics.
	for id: String in record.map.nearby_poi_ids(at): record.map.discovered[id] = true
	var historical_map: Dictionary = record.map.to_dict()
	historical_map.version = 2
	for field: String in ["street_cells", "interior_cells", "faded_buildings", "minimap_rotates"]:
		historical_map.state.erase(field)
	record.session.xp = 41
	var old: Dictionary = c.to_dict()
	# Historical campaign v5 predates building beds and room inspections.
	old.version = 5
	for field: String in ["beds", "construction_rules", "site_storage_levels"]: old.erase(field)
	old.players.legacy.erase("inspected_rooms")
	old.players.legacy.map = historical_map
	old.players.legacy.session.version = 3
	old.players.legacy.session.state.erase("exploration_rewards")
	for kind: String in ["paper", "pencil", "pen", "map", "bed"]:
		old.players.legacy.session.state.inventory.erase(kind)
		old.players.legacy.session.state.stash.erase(kind)
	var original: Dictionary = old.duplicate(true)
	check(c.apply_dict(old) == OK and old == original, "authentic old session migration seeds receipts without mutating source document")
	game.campaign = c
	game.survivors = {"legacy": null}
	var knowledge: Dictionary = c.players.legacy.map.to_dict()
	game._observe_nearby()
	check(c.players.legacy.session.xp == 41 and not c.players.legacy.session.has_map() and c.players.legacy.map.to_dict() == knowledge, "legacy known cells and POIs never pay twice after migration even without map")
	c.players.legacy.session.inventory.map = 1
	game._observe_nearby()
	check(c.players.legacy.session.xp == 41, "legacy seeded rewards cannot farm by acquiring a map")
	var state: Dictionary = c.players.legacy.session.to_dict().state
	for cell: String in knowledge.state.visited:
		check(state.exploration_rewards.get("cell:" + cell) == true, "migration privately receipts historical cell " + cell)
	for poi: String in knowledge.state.discovered:
		check(state.exploration_rewards.get("poi:" + poi) == true, "migration privately receipts historical POI " + poi)
