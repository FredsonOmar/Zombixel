extends SceneTree
## Existing valid cartography must never prevent loading an entire old campaign.
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)
func run() -> void:
	create_timer(45).timeout.connect(func(): push_error("PHYSICAL MAP LEGACY TIMEOUT"); quit(1))
	var state = load("res://codigo/sistema/campaign_state.gd").new()
	state.setup(812)
	var owner: Dictionary = state.add_player("owner")
	var document: Dictionary = state.to_dict()
	document.version = 3
	for field: String in ["beds", "construction_rules", "site_storage_levels"]: document.erase(field)
	for box: Dictionary in document.layout.containers.values():
		for kind: String in ["paper", "pencil", "pen", "map"]: box.contents.erase(kind)
	for box: Dictionary in document.containers.values():
		for kind: String in ["paper", "pencil", "pen", "map"]: box.remaining.erase(kind)
	var record: Dictionary = document.players.owner
	record.erase("loot")
	record.erase("inspected_rooms")
	record.session.version = 3
	record.session.state.erase("exploration_rewards")
	for field: String in ["inventory", "stash"]:
		for kind: String in ["paper", "pencil", "pen", "map", "bed"]: record.session.state[field].erase(kind)
	record.map.version = 1
	record.map.state.erase("active_destination")
	for field in ["street_cells", "interior_cells", "faded_buildings", "minimap_rotates"]:
		record.map.state.erase(field)
	for i: int in range(160): record.map.state.waypoints.append([i, i])
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(state.layout)
	check(model.apply_dict(record.map) == OK and model.waypoints.size() == 160 and model.active_destination == -1, "legacy map v1 preserves every previously valid point beyond the new-creation limit without inventing a destination")
	if model.waypoints.size() == 160:
		check(model.set_active_destination(159) and model.destination_direction(Vector3.ZERO).is_equal_approx(Vector2.ONE.normalized()), "preserved high-index legacy destination remains selectable and usable")
		var again = load("res://codigo/mundo/campaign_map.gd").new()
		again.configure(state.layout)
		check(again.apply_dict(model.to_dict()) == OK and again.to_dict() == model.to_dict(), "upgraded map v2 also reloads all legacy points and its high active index without later truncation")
	var restored = load("res://codigo/sistema/campaign_state.gd").new()
	var decoded: Dictionary = JSON.parse_string(JSON.stringify(document, "", true, true))
	check(restored.apply_dict(decoded) == OK and restored.players.get("owner", {}).get("map", owner.map).waypoints.size() == 160, "entire pre-physical-map campaign JSON with more than 128 points migrates instead of refusing the save")
	if restored.players.has("owner"):
		var current: Dictionary = restored.to_dict()
		check(state.apply_dict(JSON.parse_string(JSON.stringify(current, "", true, true))) == OK and state.players.owner.map.waypoints.size() == 160, "migrated campaign v6 roundtrip retains all historical markers")
	var blank = load("res://codigo/mundo/campaign_map.gd").new()
	blank.configure(state.layout)
	check(blank.has_method("exploration_cell") and blank.has_method("nearby_poi_ids"), "existing map model offers pure proximity and cell queries for independent exploration rewards")
	if blank.has_method("exploration_cell") and blank.has_method("nearby_poi_ids"):
		var building: Dictionary = state.layout.buildings[0]
		var cell: String = blank.exploration_cell(building.entrance)
		var nearby: Array[String] = blank.nearby_poi_ids(building.entrance)
		check(not cell.is_empty() and nearby.has(building.id) and blank.visited.is_empty() and blank.discovered.is_empty(), "pure progression queries reveal no terrain POIs or other consultation data without a physical map")
		check(blank.exploration_cell(Vector3(INF, 0, 0)).is_empty() and blank.nearby_poi_ids(Vector3(INF, 0, 0)).is_empty(), "pure progression queries reject nonfinite positions without recording anything")
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
