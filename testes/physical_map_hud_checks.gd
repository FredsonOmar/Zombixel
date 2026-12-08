extends SceneTree
## Production HUD + explicit dependency fixtures; never reads saves or opens a microphone.
const HudChecks = preload("res://testes/full_campaign_hud_checks.gd")
var passed: Array[String] = []
var failed: Array[String] = []

class MapWorld extends HudChecks.FixtureWorld:
	var authorize_craft := false
	func craft_map() -> void:
		# Deliberately does not craft: HUD must request authority, never grant an item.
		calls.append(["craft_map"])
		if authorize_craft:
			session.craft_map()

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
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		root.push_input(event, true)
		await process_frame
	await process_frame

func run() -> void:
	create_timer(30).timeout.connect(func(): check(false, "physical map HUD watchdog"); finish())
	root.content_scale_size = Vector2i(640, 360)
	root.size = Vector2i(640, 360)
	var world := MapWorld.new()
	world.session = load("res://codigo/sistema/full_session.gd").new()
	world.campaign = HudChecks.FixtureCampaign.new()
	world.campaign.layout = load("res://codigo/mundo/world_layout.gd").new()
	world.campaign.layout.generate(20261024)
	world.map_model = load("res://codigo/mundo/campaign_map.gd").new()
	world.map_model.configure(world.campaign.layout)
	world.player = HudChecks.FixturePlayer.new()
	world.add_child(world.player)
	root.add_child(world)
	var hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = world
	root.add_child(hud)
	hud.set_details_visible(true)
	await process_frame
	check(hud.nav_buttons.has("craft"), "existing survivor modal exposes Criação tab")
	if not hud.nav_buttons.has("craft"):
		hud.queue_free()
		world.queue_free()
		await process_frame
		finish()
		return
	var changes: Array = []
	hud.panels_changed.connect(func(tab): changes.append(tab))
	hud.show_tab("inventory")
	await click_control(hud.nav_buttons.craft)
	check(hud.active_tab == "craft" and changes.back() == "craft" and not world.paused, "real Criação click emits non-pausing root policy")
	var bounds_ok: bool = hud.nav_buttons.size() == 6
	var previous_end := 0.0
	for button: Button in hud.nav_buttons.values():
		bounds_ok = bounds_ok and button.position.x >= previous_end and button.get_rect().end.x <= 604.0 and button.size.x >= button.get_minimum_size().x
		previous_end = button.get_rect().end.x
	check(bounds_ok, "six complete navigation tabs fit within existing 604px modal")
	check(hud.get("craft_map_button") is Button, "map recipe has explicit craft control")
	check(hud.craft_map_button.disabled and world.calls.is_empty(), "missing recipe disables action and opening creates no free map")
	world.session.inventory.paper = 1
	world.session.inventory.pencil = 1
	hud.refresh()
	check(not hud.craft_map_button.disabled and not world.session.in_shelter, "paper and pencil allow crafting anywhere without workshop")
	var before: Dictionary = world.session.inventory.duplicate(true)
	await click_control(hud.craft_map_button)
	check(world.calls == [["craft_map"]] and world.session.inventory == before and not world.session.has_map(), "real craft click forwards authority exactly once without HUD consumption or free craft")
	world.session.inventory.pencil = 0
	world.session.inventory.pen = 1
	hud.refresh()
	check(not hud.craft_map_button.disabled, "pen is a valid alternative writing tool")
	await capture(hud, "craft-ready")
	world.authorize_craft = true
	await click_control(hud.craft_map_button)
	check(world.calls == [["craft_map"], ["craft_map"]] and world.session.inventory.paper == 0 and world.session.inventory.pen == 0 and world.session.has_map(), "authorized actual button action consumes pen recipe instantly and carries one map")
	check(hud.craft_map_button.disabled and hud.craft_materials.text.contains("Mapa ×1"), "completed recipe refreshes carried map feedback and disables unavailable repeat")
	await click_control(hud.craft_map_button)
	check(world.calls.size() == 2, "disabled exhausted recipe never submits duplicate craft")
	for kind in ["paper", "pencil", "pen", "map"]:
		check(hud.inventory_counts.has(kind) and hud.stock_counts.has(kind) and hud.quantity_inputs.has(kind) and hud.withdraw_buttons.has(kind), "new item has localized inventory and scrollable stock controls: " + kind)
	await _test_new_item_scrolls(hud)
	world.session.permadead = true
	hud.refresh()
	check(hud.craft_map_button.disabled, "dead survivor cannot craft")
	world.session.permadead = false
	_test_carried_map(hud, world, changes)
	_test_minimap_edge_marker(world.campaign.layout)
	_test_cartographic_labels(world.campaign.layout)
	_test_cartographic_floor_and_leaders()
	_test_paper_symbols_and_culling(world.campaign.layout)
	_test_dense_cartography(world.campaign.layout)
	_test_interior_presentation()
	_test_destination_safety(world.campaign.layout)
	await _test_compass(hud, world)
	hud.queue_free()
	world.queue_free()
	await process_frame
	finish()

func _test_carried_map(hud, world, changes: Array) -> void:
	world.session.inventory.map = 0
	hud.close_panels()
	check(hud.minimap.visible and not hud.minimap.has_physical_map and not hud.map_panel.visible and hud.minimap.get_display_data().pois.is_empty(), "no carried map keeps empty minimap shell visible but denies both cartographic consultations")
	hud.show_tab("craft")
	var count := changes.size()
	hud.show_tab("map")
	check(hud.active_tab == "craft" and changes.size() == count and not hud.map_panel.visible, "map access without carried item preserves current tab and root policy")
	check(hud.notice_label.text.begins_with("Fabrique e carregue"), "map denial explains the required craft and carry action")
	world.session.inventory.map = 1
	hud.close_panels()
	check(hud.minimap.visible, "carried map enables existing minimap")
	check(not hud.notice_label.text.begins_with("Fabrique e carregue"), "regaining carried map clears obsolete access-denial guidance")
	hud.show_tab("map")
	check(hud.active_tab == "map" and hud.map_panel.visible, "carried map unlocks full map")
	world.session.inventory.map = 0
	hud.refresh()
	check(hud.active_tab.is_empty() and hud.minimap.visible and not hud.minimap.has_physical_map and not hud.map_panel.visible and changes.back() == "", "losing carried map closes consultation but preserves empty minimap shell and notifies root immediately")
	world.session.stash.map = 1
	hud.show_tab("map")
	check(hud.active_tab.is_empty() and not hud.map_panel.visible, "stored map does not authorize consultation")
	check(world.map_model.visited.is_empty() and world.map_model.discovered.is_empty() and world.map_model.observations.is_empty(), "HUD map transitions never reveal unknown world details")

func _test_new_item_scrolls(hud) -> void:
	hud.show_tab("inventory")
	await process_frame
	var bag_scroll: ScrollContainer = hud.inventory_counts.map.get_parent().get_parent().get_parent()
	bag_scroll.ensure_control_visible(hud.inventory_counts.map.get_parent())
	await process_frame
	check(bag_scroll.scroll_vertical > 0 and bag_scroll.get_global_rect().encloses(hud.inventory_counts.map.get_global_rect()), "inventory scroll reaches newly added final map row")
	hud.show_tab("stock")
	await process_frame
	var stock_scroll: ScrollContainer = hud.stock_counts.map.get_parent().get_parent().get_parent()
	stock_scroll.ensure_control_visible(hud.stock_counts.map.get_parent())
	await process_frame
	check(stock_scroll.scroll_vertical > 0 and stock_scroll.get_global_rect().encloses(hud.stock_counts.map.get_global_rect()), "stock scroll reaches newly added final map row")
	for pair: Array in [["paper", "Papel"], ["pencil", "Lápis"], ["pen", "Caneta"], ["map", "Mapa"]]:
		check(hud.inventory_counts[pair[0]].text.begins_with(pair[1]) and hud.stock_counts[pair[0]].text.begins_with(pair[1]), "new resource displays localized name in both lists: " + pair[0])
	hud.show_tab("craft")

func _test_minimap_edge_marker(layout: RefCounted) -> void:
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(layout)
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.minimap = true
	view.model = model
	root.add_child(view)
	check(view.get_minimap_destination_marker().is_empty(), "no active destination produces no minimap marker")
	var safe: Rect2 = view.map_content_rect.grow(-10.0)
	for direction: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN, Vector2(1, 1).normalized(), Vector2(-2, -1).normalized()]:
		model.add_waypoint(direction * 100.0)
		var marker: Dictionary = view.get_minimap_destination_marker()
		var at: Vector2 = marker.get("position", Vector2.ZERO)
		var offset: Vector2 = at - safe.get_center()
		var on_edge: bool = is_equal_approx(absf(offset.x), safe.size.x / 2.0) or is_equal_approx(absf(offset.y), safe.size.y / 2.0)
		check(marker.get("offscreen", false) and on_edge and safe.grow(0.01).has_point(at) and offset.normalized().is_equal_approx(direction) and marker.get("direction", Vector2.ZERO).is_equal_approx(direction), "distant minimap destination points along exact bearing at safe border " + str(direction))
	model.replace_waypoint(model.active_destination, Vector2(100, 0))
	model.minimap_rotates = true
	view.heading = PI / 2.0
	var rotated: Dictionary = view.get_minimap_destination_marker()
	check(rotated.get("direction", Vector2.ZERO).is_equal_approx(Vector2.DOWN), "edge arrow uses same rotation as minimap geometry")
	view.player_position = Vector3(95, 0, 0)
	var near: Dictionary = view.get_minimap_destination_marker()
	check(not near.is_empty() and not near.get("offscreen", true) and near.get("position", Vector2.ZERO).is_equal_approx(view.world_to_map(Vector2(100, 0))), "approaching a target restores its exact local marker")
	view.player_position = Vector3(100, 0, 0)
	check(view.get_minimap_destination_marker().get("position", Vector2.ZERO).is_equal_approx(view.map_content_rect.get_center()), "reaching destination keeps finite centered marker")
	view.has_physical_map = false
	check(view.get_minimap_destination_marker().is_empty(), "no carried paper map suppresses edge marker")
	view.has_physical_map = true
	view.minimap = false
	check(view.get_minimap_destination_marker().is_empty(), "paper map retains original full-map marker behavior")
	view.minimap = true
	model.set_active_destination(-1)
	check(view.get_minimap_destination_marker().is_empty() and model.waypoints.size() == 6, "clearing active destination hides arrow without removing saved marks")
	check(model.visited.is_empty() and model.discovered.is_empty() and model.rooms.is_empty() and model.observations.is_empty(), "minimap projections never reveal world knowledge")
	view.free()

func _test_cartographic_labels(layout: RefCounted) -> void:
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(layout)
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	root.add_child(view)
	check(view.get_poi_label_layout().is_empty(), "blank paper has no place names")
	# Controlled presentation fixture: several known symbols share a small area.
	# The real model is still empty; this isolates label placement from generation.
	var pois: Dictionary = {}
	for id: String in ["a", "b", "c", "d", "e", "f"]:
		pois[id] = {"title": "Casa " + id, "position": Vector3(1200, 0, 1200), "looted": id == "a"}
	view._display.pois = pois
	var labels: Array = view.get_poi_label_layout()
	check(not labels.is_empty() and labels.size() < pois.size() and labels[0].id == "b", "crowded paper prioritizes unlooted known places and suppresses excess names")
	var valid: bool = true
	for i: int in range(labels.size()):
		var rect: Rect2 = labels[i].rect
		valid = valid and view.map_content_rect.encloses(rect) and pois.has(labels[i].id)
		for j: int in range(i):
			valid = valid and not rect.intersects(labels[j].rect)
	check(valid, "paper labels stay inside map and never overlap one another")
	check(labels == view.get_poi_label_layout(), "unchanged paper label layout is deterministic")
	var mark_at: Vector2 = labels[0].rect.get_center() if not labels.is_empty() else view.world_to_map(Vector2(1200, 1200))
	model.add_waypoint(view.map_to_world(mark_at))
	var marker: Vector2 = view.world_to_map(model.waypoints[0])
	var reserved := Rect2(marker - Vector2.ONE * 8, Vector2.ONE * 16)
	valid = true
	for label: Dictionary in view.get_poi_label_layout():
		valid = valid and not reserved.intersects(label.rect)
	check(valid, "paper names leave the active destination unobstructed")
	model.remove_waypoint(0)
	view.minimap = true
	view.player_position = Vector3(1180, 0, 1180)
	view._display.pois = pois
	var player: Vector2 = view.map_content_rect.get_center()
	var player_rect := Rect2(player - Vector2.ONE * 11, Vector2.ONE * 22)
	var local_labels: Array = view.get_poi_label_layout()
	valid = not local_labels.is_empty()
	for label: Dictionary in local_labels:
		valid = valid and not player_rect.intersects(label.rect) and view.map_content_rect.encloses(label.rect)
	check(valid, "minimap names never cover player or leave viewport")
	view.has_physical_map = false
	check(view.get_poi_label_layout().is_empty(), "label placement respects carried map gate even with cached data")
	check(model.discovered.is_empty() and model.visited.is_empty() and model.rooms.is_empty(), "label placement never mutates cartographic knowledge")
	view.free()

func _test_cartographic_floor_and_leaders() -> void:
	var layout = load("res://testes/physical_cartography_checks.gd").FixtureLayout.new()
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(layout)
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	view.minimap = true
	view.player_position = Vector3(0, 0, 54)
	root.add_child(view)
	check(view.get_minimap_interior_records("house").is_empty(), "unvisited building has no minimap interior")
	model.visit(Vector3(0, 0, 54))
	model.visit(Vector3(0, 3.1, 54))
	view.refresh()
	var lower: Array = view.get_minimap_interior_records("house")
	check(lower.size() == 1 and lower[0].floor == 0, "ground floor shows only its recorded patches")
	view.player_position.y = 3.1
	var upper: Array = view.get_minimap_interior_records("house")
	check(upper.size() == 1 and upper[0].floor == 1, "slightly below upper floor resolves the same level for recording and display")
	view.player_position.y = 1.6
	var before: Dictionary = model.discovered.duplicate(true)
	check(view.get_minimap_interior_records("house").is_empty(), "mid-stair height does not show a different floor plan")
	model.visit(Vector3(5, 1.6, 54))
	check(model.get_recorded_interiors("house", 0) == lower and model.get_recorded_interiors("house", 1) == upper, "mid-stair traversal records no additional interior patches")
	view.player_position.y = 3.2
	view.has_physical_map = false
	check(view.get_minimap_interior_records("house").is_empty(), "interior display respects physical map gate")
	view.has_physical_map = true
	view.minimap = false
	view.player_position = Vector3(-100, 0, -100)
	view.refresh()
	check(view.get_minimap_interior_records("house").is_empty(), "paper map never displays interior plans")
	var labels: Array = view.get_poi_label_layout()
	var symbol: Rect2 = view._poi_symbol_rect(view.get_display_data().pois.house)
	var valid: bool = labels.size() == 1
	if valid:
		var label: Dictionary = labels[0]
		var rect: Rect2 = label.rect
		valid = not rect.intersects(symbol) and symbol.grow(0.01).has_point(label.leader_from) and rect.grow(0.01).has_point(label.leader_to) and label.leader_from.distance_to(label.leader_to) > 0.0
	check(valid, "paper label avoids footprint and leader connects symbol to its own name")
	check(model.get_recorded_interiors("house", 0) == lower and model.get_recorded_interiors("house", 1) == upper and model.discovered == before, "presentation does not discover additional buildings or interiors")
	view.free()

func _test_paper_symbols_and_culling(layout: RefCounted) -> void:
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(layout)
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	root.add_child(view)
	var shapes: Array = []
	var valid: bool = true
	for kind: String in ["house", "shop", "workshop", "clinic", ""]:
		var shape: PackedVector2Array = view.paper_symbol_shape(kind)
		valid = valid and not shapes.has(shape) and not Geometry2D.triangulate_polygon(shape).is_empty()
		for point: Vector2 in shape:
			valid = valid and absf(point.x) <= view.PAPER_SYMBOL_RADIUS and absf(point.y) <= view.PAPER_SYMBOL_RADIUS
		shapes.append(shape)
	check(valid, "paper legend uses five distinct bounded drawable glyphs")
	check(view.paper_symbol_shape("hospital") == view.paper_symbol_shape("clinic"), "medical buildings share one legend symbol")
	check(view.paper_symbol_shape("unknown") == view.paper_symbol_shape(""), "unclassified buildings use generic symbol")
	check(view.get_visible_poi_ids().is_empty(), "static legend cannot disclose an unknown building")
	view.minimap = true
	view.player_position = Vector3.ZERO
	view._display.pois = {
		"near": {"position": Vector3.ZERO, "footprint": Rect2(-4, -4, 8, 8), "looted": false, "title": "Casa"},
		"edge": {"position": Vector3(40, 0, 0), "footprint": Rect2(32, -4, 16, 8), "looted": false, "title": "Oficina"},
		"far": {"position": Vector3(200, 0, 200), "footprint": Rect2(190, 190, 20, 20), "looted": false, "title": "Casa"}}
	var ids: Array = view.get_visible_poi_ids()
	check(ids.has("near") and ids.has("edge") and not ids.has("far"), "minimap culls remote footprints but retains partially visible buildings")
	model.minimap_rotates = true
	view.heading = PI / 4.0
	check(view.get_visible_poi_ids() == ids, "rotated minimap retains intersecting footprints and culls distant buildings")
	view.player_position = Vector3(200, 0, 200)
	check(view.get_visible_poi_ids() == ["far"], "moving into a known area restores its visible symbol")
	view.has_physical_map = false
	check(view.get_visible_poi_ids().is_empty(), "visible symbol query cannot bypass physical map gate")
	check(model.discovered.is_empty() and model.visited.is_empty() and model.rooms.is_empty(), "glyph and visibility queries never mutate map knowledge")
	view.free()

func _test_dense_cartography(layout: RefCounted) -> void:
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(layout)
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	root.add_child(view)
	var center: Vector2 = view.map_content_rect.get_center()
	var pois: Dictionary = {}
	for entry: Array in [["a", Vector2(0, 0)], ["b", Vector2(4, 0)], ["c", Vector2(25, 0)], ["d", Vector2(0, 0)]]:
		var point: Vector2 = view.map_to_world(center + entry[1])
		pois[entry[0]] = {"position": Vector3(point.x, 0, point.y), "footprint": Rect2(point - Vector2.ONE * 5, Vector2.ONE * 10), "looted": false, "title": "Casa", "type": "house"}
	view._display.pois = pois
	var scales: Dictionary = view.get_paper_symbol_scales()
	check(scales.size() == 4 and is_equal_approx(scales.b, 0.5) and scales.c == 1.0, "crowded paper shrinks nearby glyphs while isolated symbols retain full size")
	check(scales.a == view.PAPER_MIN_SYMBOL_SCALE and scales.d == scales.a, "coincident symbols keep a bounded minimum scale")
	var a: Rect2 = view._poi_symbol_rect(pois.a, scales.a)
	var b: Rect2 = view._poi_symbol_rect(pois.b, scales.b)
	check(not a.intersects(b) and a.get_center().is_equal_approx(center) and b.get_center().is_equal_approx(center + Vector2(4, 0)), "adaptive symbols reduce overlap without moving real positions")
	check(scales == view.get_paper_symbol_scales() and view.get_display_data().pois == pois, "symbol sizing is deterministic and does not mutate known geometry")
	view.minimap = true
	check(view.get_paper_symbol_scales().is_empty(), "minimap keeps actual footprint scale")
	view.minimap = false
	view.has_physical_map = false
	check(view.get_paper_symbol_scales().is_empty(), "adaptive glyphs require a carried map")
	view.free()
	var fixture = load("res://testes/physical_cartography_checks.gd").FixtureLayout.new()
	fixture.road_segments.append({"a": Vector2(0, -100), "b": Vector2(0, 100), "width": 10.0})
	model.configure(fixture)
	var empty: Dictionary = model.to_dict()
	model.get_recorded_streets()
	check(not model._street_geometry_dirty, "empty street cache becomes clean")
	model.visit(Vector3(-80, 0, 0))
	check(model._street_geometry_dirty, "new occupied street cell invalidates cache")
	var first: Array = model.get_recorded_streets()
	var first_state: Dictionary = model.to_dict()
	model.visit(Vector3(-80, 0, 0))
	check(not model._street_geometry_dirty and model.get_recorded_streets() == first, "repeated street sample reuses clean cached geometry")
	var copy: Array = model.get_recorded_streets()
	var line: PackedVector2Array = copy[0]
	line[0] = Vector2(999, 999)
	copy[0] = line
	copy.clear()
	check(model.get_recorded_streets() == first, "cached geometry remains detached from caller edits")
	model.visit(Vector3(0, 0, -80))
	var separate: Array = model.get_recorded_streets()
	var local: bool = separate.size() == 4
	for stroke: PackedVector2Array in separate:
		local = local and stroke[0].distance_to(stroke[1]) <= 2.01 and stroke[0].length() > 70.0
	check(local, "unvisited crossing stays blank between separately recorded road arms")
	model.visit(Vector3.ZERO)
	var crossed: Array = model.get_recorded_streets()
	local = crossed.size() == 8
	for stroke: PackedVector2Array in crossed:
		local = local and stroke[0].distance_to(stroke[1]) <= 2.01
	check(local, "visited crossing records only occupied curb cells without bridging gaps")
	var state: Dictionary = model.to_dict()
	check(model.apply_dict(state) == OK and not model._street_geometry_dirty and model.get_recorded_streets() == crossed, "identical authority snapshot retains clean street cache")
	check(model.apply_dict(first_state) == OK and model._street_geometry_dirty and model.get_recorded_streets() == first, "changed authority snapshot rebuilds cached geometry")
	check(model.apply_dict(empty) == OK and model.get_recorded_streets().is_empty(), "restoring empty map removes cached streets")
	model.visit(Vector3(-80, 0, 0))
	model.get_recorded_streets()
	model.configure(fixture)
	check(model.get_recorded_streets().is_empty(), "new character clears cached streets")

func _test_interior_presentation() -> void:
	var fixture = load("res://testes/physical_cartography_checks.gd").FixtureLayout.new()
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(fixture)
	var empty: Dictionary = model.to_dict()
	model.visit(Vector3(0, 0, 54))
	model.visit(Vector3(0, 3.2, 54))
	var lower: Array = model.get_recorded_interiors("house", 0)
	var upper: Array = model.get_recorded_interiors("house", 1)
	var initial: Dictionary = model.to_dict()
	check(model._interior_geometry.size() == 2, "interior geometry cache separates rooms and floors")
	model.visit(Vector3(0.1, 0, 54.1))
	check(model._interior_geometry.size() == 2 and model.get_recorded_interiors("house", 0) == lower, "repeated interior sample preserves cached room")
	var detached: Array = model.get_recorded_interiors("house", 0)
	detached[0].areas.clear()
	check(model.get_recorded_interiors("house", 0) == lower, "cached room patches are detached from caller edits")
	model.visit(Vector3(2, 0, 54))
	check(not model._interior_geometry.has("house:0:front") and model._interior_geometry.has("house:1:upper"), "new patch invalidates only the affected room")
	var extended: Array = model.get_recorded_interiors("house", 0)
	check(extended[0].areas.size() == 2 and model.get_recorded_interiors("house", 1) == upper, "recomputed ground floor preserves upper floor knowledge")
	model.observe_container("a", true, 1.0)
	model.observe_container("b", true, 1.0)
	check(model.get_recorded_interiors("house", 0)[0].looted and model.get_recorded_interiors("house", 1)[0].looted, "cached geometry reflects current personally observed loot state")
	var current: Dictionary = model.to_dict()
	check(model.apply_dict(current) == OK and model._interior_geometry.size() == 2, "identical snapshot retains room cache")
	check(model.apply_dict(initial) == OK and model._interior_geometry.has("house:1:upper") and not model._interior_geometry.has("house:0:front") and model.get_recorded_interiors("house", 0) == lower, "changed snapshot invalidates only changed room and restores loot state")
	check(model.apply_dict(empty) == OK and model._interior_geometry.is_empty() and model.get_recorded_interiors("house", 0).is_empty(), "restoring empty knowledge removes all cached interiors")
	model.visit(Vector3(0, 0, 54))
	model.get_recorded_interiors("house", 0)
	model.configure(fixture)
	check(model._interior_geometry.is_empty(), "new character clears room cache")
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	root.add_child(view)
	var records: Array = [{"areas": [Rect2(2, 0, 2, 2), Rect2(0, 0, 2, 2), Rect2(6, 0, 2, 2), Rect2(0, 2, 2, 2)]}, {"areas": [Rect2(4, 0, 2, 2)]}]
	var before: Array = records.duplicate(true)
	var areas: Array = view.get_interior_draw_areas(records)
	check(areas == [Rect2(0, 0, 4, 2), Rect2(6, 0, 2, 2), Rect2(0, 2, 2, 2), Rect2(4, 0, 2, 2)], "draw batching merges only contiguous patches within the same room and row")
	check(records == before and view.get_interior_draw_areas(records) == areas, "draw batching is deterministic and leaves recorded patches intact")
	var gap: Array = view.get_interior_draw_areas([{"areas": [Rect2(0, 0, 2, 2), Rect2(4, 0, 2, 2)]}])
	check(gap.size() == 2 and not gap[0].has_point(Vector2(3, 1)) and not gap[1].has_point(Vector2(3, 1)), "unvisited gap remains blank")
	var symbol := Rect2(0, 0, 6, 6)
	var label := Rect2(12, 0, 20, 6)
	var occupied: Array[Rect2] = [symbol]
	var labels: Array[Dictionary] = []
	check(view._paper_leader_clear(Vector2(6, 3), Vector2(12, 3), symbol, label, occupied, labels), "clear leader can connect its own symbol")
	occupied.append(Rect2(8, 2, 2, 2))
	check(not view._paper_leader_clear(Vector2(6, 3), Vector2(12, 3), symbol, label, occupied, labels), "leader cannot cross another symbol or navigation reservation")
	occupied.pop_back()
	labels.append({"leader_from": Vector2(9, 0), "leader_to": Vector2(9, 6)})
	check(not view._paper_leader_clear(Vector2(6, 3), Vector2(12, 3), symbol, label, occupied, labels), "leader cannot cross an existing leader")
	labels[0] = {"leader_from": Vector2(20, -2), "leader_to": Vector2(20, 8)}
	check(not view._paper_leader_clear(Vector2(6, 3), Vector2(12, 3), symbol, label, occupied, labels), "new lettering cannot cover an existing leader")
	view.free()

func _test_destination_safety(layout: RefCounted) -> void:
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(layout)
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	root.add_child(view)
	var candidate: Vector2 = view.map_content_rect.get_center() + Vector2(0, -60)
	view._select_or_confirm(candidate)
	check(view.has_pending_destination and model.waypoints.is_empty(), "new destination stays provisional")
	view.has_physical_map = false
	view.refresh()
	check(not view.has_pending_destination and model.waypoints.is_empty(), "losing carried map discards provisional destination")
	view.has_physical_map = true
	view.refresh()
	for i: int in range(10):
		model.add_waypoint(Vector2(-2000 + i * 300, 1800))
	var saved: Vector2 = view.world_to_map(model.waypoints[0])
	view._select_or_confirm(saved)
	model.remove_waypoint(0)
	view.refresh()
	check(not view.has_pending_destination and model.waypoints.size() == 9, "removed saved candidate cannot be reactivated")
	model.add_waypoint(Vector2(1500, 1800))
	view._select_or_confirm(candidate)
	view._select_or_confirm(candidate)
	check(view.replacement_pending and view._replacement_snapshot == model.waypoints, "full map captures explicit replacement choices")
	var cancel := InputEventJoypadButton.new()
	cancel.button_index = JOY_BUTTON_X
	cancel.pressed = true
	var before: Array = model.waypoints.duplicate()
	check(view.handle_controller(cancel) and not view.replacement_pending and not view.has_pending_destination and model.waypoints == before, "controller X cancels replacement without deleting marks")
	view._select_or_confirm(candidate)
	view._select_or_confirm(candidate)
	model.remove_waypoint(0)
	model.add_waypoint(Vector2(1900, 1800))
	before = model.waypoints.duplicate()
	view.replace_selected_waypoint(0)
	check(not view.replacement_pending and model.waypoints == before, "stale replacement index cannot overwrite another saved mark")
	view._select_or_confirm(candidate)
	view._select_or_confirm(candidate)
	view.replace_selected_waypoint(2)
	check(model.waypoints.size() == 10 and model.active_destination == 2 and not view.has_pending_destination, "fresh explicit replacement still succeeds")
	model.waypoints[0] = model.waypoints[1]
	model.set_active_destination(1)
	check(view._waypoint_at(view.world_to_map(model.waypoints[0]), 8.0) == 1, "coincident marks prioritize active destination")
	model.set_active_destination(-1)
	check(view._waypoint_at(view.world_to_map(model.waypoints[0]), 8.0) == 0, "coincident inactive marks use stable earliest index")
	check(model.discovered.is_empty() and model.visited.is_empty(), "destination interaction never discovers terrain")
	view.free()

func _test_compass(hud, world) -> void:
	check(hud.get("compass") is Control, "HUD exposes a real directional compass Control")
	if not hud.get("compass") is Control:
		return
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(15, 25, 18)
	camera.look_at(world.player.global_position)
	camera.make_current()
	world.session.inventory.map = 1
	hud.close_panels()
	check(not hud.compass.visible, "unset destination hides entire compass rather than showing idle north")
	for point: Vector2 in [Vector2(100, 0), Vector2(0, -100), Vector2(-100, 0), Vector2(100, 100)]:
		world.map_model.add_waypoint(point)
		hud.refresh()
		var origin: Vector3 = world.player.global_position
		var direction: Vector2 = world.map_model.destination_direction(origin)
		var expected: Vector2 = (camera.unproject_position(origin + Vector3(direction.x, 0, direction.y)) - camera.unproject_position(origin)).normalized()
		check(hud.compass.visible and hud.compass.direction.is_equal_approx(expected), "compass arrow follows actual camera-projected unknown destination " + str(point))
	camera.position = Vector3(-18, 25, 15)
	camera.look_at(world.player.global_position)
	world.player.position = Vector3(25, 0, 30)
	hud.refresh()
	var travel: Vector2 = world.map_model.destination_direction(world.player.global_position)
	var projected: Vector2 = (camera.unproject_position(world.player.global_position + Vector3(travel.x, 0, travel.y)) - camera.unproject_position(world.player.global_position)).normalized()
	check(hud.compass.direction.is_equal_approx(projected), "compass follows moved player and rotated camera instead of fixed world north")
	check(hud.compass.get_children().is_empty() and hud.compass.tooltip_text.is_empty(), "compass is arrow-only without bearings distance routes or world labels")
	await capture(hud, "destination")
	for tab in ["inventory", "craft", "skills", "map"]:
		hud.show_tab(tab)
		check(not hud.compass.visible, "open panel hides directional indicator: " + tab)
	hud.close_panels()
	world.session.inventory.map = 0
	hud.refresh()
	check(not hud.compass.visible and hud.minimap.visible and not hud.minimap.has_physical_map, "destination never bypasses carried map consultation gate")
	await capture(hud, "no-map")
	world.session.inventory.map = 1
	world.map_model.set_active_destination(-1)
	hud.refresh()
	check(not hud.compass.visible, "explicitly clearing destination immediately removes whole indicator")
	await capture(hud, "unset")
	hud.show_tab("craft")
	await capture(hud, "craft")
	check(world.map_model.visited.is_empty() and world.map_model.discovered.is_empty() and world.map_model.rooms.is_empty() and world.map_model.observations.is_empty(), "navigation to unknown destinations does not reveal any geography or world state")
	hud.close_panels()
	world.session = load("res://codigo/sistema/full_session.gd").new()
	world.map_model.configure(world.campaign.layout)
	hud.refresh()
	check(not hud.compass.visible and hud.minimap.visible and not hud.minimap.has_physical_map and hud.active_tab.is_empty(), "new campaign state restores map and compass gates without stale destination")

func capture(hud, suffix: String) -> void:
	if not OS.get_cmdline_user_args().has("--capture") or DisplayServer.get_name() == "headless":
		return
	await process_frame
	RenderingServer.force_draw()
	var path := "res://output/validation/physical-hud-" + suffix + ".png"
	check(root.get_texture().get_image().save_png(path) == OK, "graphical HUD capture saved: " + suffix)
	print("CAPTURE ", path)
