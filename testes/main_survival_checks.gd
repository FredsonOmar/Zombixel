extends SceneTree

class HudProbe extends "res://codigo/mundo/survival_world_3d.gd":
	var loot_queries := 0
	func nearest_loot() -> Node3D:
		loot_queries += 1
		return super.nearest_loot()

class CompactRouteProbe extends "res://codigo/sistema/main.gd":
	var route_queries := 0
	var clearance_queries := 0
	var slab_queries := 0
	var visibility_queries := 0
	var force_eager_graph := false
	var force_uncached_goal := false
	var goal_geometry_queries := 0
	var searches_by_frame: Dictionary = {}
	var searched_origins: Dictionary = {}
	var force_unlimited_search := false
	var force_fixed_budget := false
	var work_by_frame: Dictionary = {}
	func _navigation_search_limit() -> int:
		return 4 if force_fixed_budget else super._navigation_search_limit()
	func _perform_navigation_search(from: Vector2, to: Vector2) -> Variant:
		var result: Variant = super._perform_navigation_search(from, to)
		work_by_frame[Engine.get_physics_frames()] = navigation_work_this_frame
		return result
	var search_admissions: Dictionary = {}
	var first_request_frame: Dictionary = {}
	var max_request_wait := 0
	func _claim_navigation_search(enemy: CharacterBody2D) -> bool:
		var id := enemy.get_instance_id()
		var frame := Engine.get_physics_frames()
		if not first_request_frame.has(id):
			first_request_frame[id] = frame
		var requested_at := int(first_request_frame[id])
		var admitted := true if force_unlimited_search else super._claim_navigation_search(enemy)
		if admitted:
			search_admissions[id] = int(search_admissions.get(id, 0)) + 1
			max_request_wait = maxi(max_request_wait, frame - requested_at)
			first_request_frame.erase(id)
		return admitted
	func _cancel_navigation_search(enemy: CharacterBody2D) -> void:
		first_request_frame.erase(enemy.get_instance_id())
		super._cancel_navigation_search(enemy)
	func _corner_goal_clear(id: int, point: Vector2, goal: Vector2) -> bool:
		if force_uncached_goal:
			goal_geometry_queries += 1
			return _local_navigation_clear(point, goal)
		if not navigation_goal_visibility.has(goal) or not navigation_goal_visibility[goal].has(id):
			goal_geometry_queries += 1
		return super._corner_goal_clear(id, point, goal)
	func _use_lazy_navigation_graph() -> bool:
		return not force_eager_graph and super._use_lazy_navigation_graph()
	func _local_navigation_clear(from: Vector2, to: Vector2) -> bool:
		visibility_queries += 1
		return super._local_navigation_clear(from, to)
	func _segment_hits_rect(from: Vector2, to: Vector2, rect: Rect2) -> bool:
		slab_queries += 1
		return super._segment_hits_rect(from, to, rect)
	func _navigation_segment_clear(from: Vector2, to: Vector2) -> bool:
		clearance_queries += 1
		return super._navigation_segment_clear(from, to)
	func _navigation_clearance_state(from: Vector2, to: Vector2, margin: float) -> int:
		clearance_queries += 1
		return super._navigation_clearance_state(from, to, margin)
	func _next_detour_waypoint(from: Vector2, to: Vector2) -> Variant:
		route_queries += 1
		var frame := Engine.get_physics_frames()
		searches_by_frame[frame] = int(searches_by_frame.get(frame, 0)) + 1
		searched_origins[from] = true
		return super._next_detour_waypoint(from, to)

class CompactArenaProbe extends CompactRouteProbe:
	func _build_obstacles() -> void:
		# The open arena isolates crowd behavior from the normal map geometry.
		_add_obstacle(Vector2(450, 450), Vector2(100, 100), Color.WHITE)
	func _build_enemies() -> void:
		pass

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var passed: Array[String] = []
	var failed: Array[String] = []
	var text := "configured main scene opens the generated survival campaign while preserving the compact prototype"
	var ok := str(ProjectSettings.get_setting("application/run/main_scene")) == "res://cenas/principal/expedition_campaign.tscn" and ResourceLoader.exists("res://cenas/prototipos/survival_prototype.tscn")
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)
	await _check_fractional_health(passed, failed)
	await _check_ui_work(passed, failed)
	await _check_isometric_compatibility(passed, failed)
	await _check_long_run(passed, failed)
	await _check_checkpoint_interruption(passed, failed)
	await _check_compact_2d_terminal(passed, failed)
	await _check_compact_2d_obstacles(passed, failed)
	await _check_compact_2d_pursuit(passed, failed)
	await _check_compact_2d_route_stability(passed, failed)
	await _check_compact_2d_corner_clearance(passed, failed)
	await _check_compact_2d_group_pursuit(passed, failed)
	await _check_compact_2d_horde_queue(passed, failed)
	await _check_compact_2d_open_hordes(passed, failed)
	await _check_compact_2d_horde_transitions(passed, failed)
	await _check_compact_2d_distance_tiers(passed, failed)
	await _check_compact_2d_moving_clearance(passed, failed)
	await _check_compact_2d_spatial_index(passed, failed)
	await _check_compact_2d_lazy_graph(passed, failed)
	await _check_compact_2d_shared_goal(passed, failed)
	await _check_compact_2d_search_budget(passed, failed)
	await _check_compact_2d_sustained_budget(passed, failed)
	await _check_compact_2d_adaptive_budget(passed, failed)
	await _check_compact_2d_navigation_frontier(passed, failed)
	await _check_compact_2d_navigation_workspace(passed, failed)
	await _check_compact_2d_region_cache(passed, failed)
	await _check_compact_2d_geometry_equivalence(passed, failed)
	await _check_compact_2d_origin_cache(passed, failed)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _check(ok: bool, label: String, passed: Array[String], failed: Array[String]) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)

func _check_compact_2d_terminal(passed: Array[String], failed: Array[String]) -> void:
	var packed := load("res://cenas/principal/main.tscn") as PackedScene
	var world = packed.instantiate()
	root.add_child(world)
	world.player.position = Vector2.ZERO
	world.interact_nearest()
	_check(not world.finished, "compact 2D shelter requires three supplies", passed, failed)
	var first = world.pickups[0]
	world.player.position = first.position
	world.interact_nearest()
	world.interact_nearest()
	_check(world.player.supplies == 1, "compact 2D same-frame pickup cannot count twice", passed, failed)
	for i in range(1, 3):
		world.player.position = world.pickups[0].position
		world.interact_nearest()
	_check(world.player.supplies == 3, "compact 2D collects three distinct supplies", passed, failed)
	var enemy = world.enemies[0]
	enemy.position = Vector2(25, 0)
	enemy.velocity = Vector2.LEFT
	world.player.position = Vector2.ZERO
	world.player.facing = Vector2.RIGHT
	world.interact_nearest()
	var ending: String = world.hud.ending
	var hp: int = enemy.health
	_check(world.finished and not world.player.controls_enabled and ending.contains("concluída"), "compact 2D victory locks controls", passed, failed)
	_check(not enemy.is_physics_processing() and enemy.velocity == Vector2.ZERO, "compact 2D victory stops enemy movement", passed, failed)
	world.perform_melee_attack()
	world._on_enemy_attack(100, enemy.position)
	world._on_player_defeated()
	world._on_pickup_collected("late")
	_check(world.player.health == 100 and enemy.health == hp and world.player.supplies == 3 and world.hud.ending == ending, "compact 2D victory rejects late combat pickup and defeat callbacks", passed, failed)
	world.queue_free()
	await process_frame
	world = packed.instantiate()
	root.add_child(world)
	_check(not world.finished and world.player.health == 100 and world.player.supplies == 0 and world.enemies[0].is_physics_processing(), "compact 2D fresh scene resets terminal state", passed, failed)
	world.enemies[0].position = world.player.position + Vector2(27, 0)
	await physics_frame
	world._on_enemy_attack(100, world.enemies[0].position)
	ending = world.hud.ending
	_check(world.finished and world.player.health == 0 and world.hud.health == 0 and ending.contains("não conseguiu"), "compact 2D fatal damage resolves defeat and HUD", passed, failed)
	world.player.supplies = 3
	world._on_shelter_activated()
	_check(world.hud.ending == ending and not world.enemies[0].is_physics_processing(), "compact 2D defeat cannot be replaced by victory", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_obstacles(passed: Array[String], failed: Array[String]) -> void:
	var world = load("res://cenas/principal/main.tscn").instantiate()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world._add_obstacle(Vector2(0, 200), Vector2(4, 90), Color.WHITE)
	world.player.position = Vector2(-14, 200)
	world._add_pickup("Blocked", Color.WHITE, Vector2(6, 200))
	var blocked = world.pickups.back()
	await physics_frame
	world._update_hud()
	_check(world.hud.prompt.is_empty(), "compact 2D hides prompt for loot behind a wall", passed, failed)
	world.interact_nearest()
	_check(world.player.supplies == 0 and not blocked.is_queued_for_deletion(), "compact 2D cannot collect through a wall", passed, failed)
	world._add_pickup("Accessible", Color.WHITE, Vector2(-44, 200))
	await physics_frame
	world._update_hud()
	_check(world.hud.prompt.contains("Accessible"), "compact 2D selects reachable loot over closer blocked loot", passed, failed)
	world.interact_nearest()
	_check(world.player.supplies == 1 and not blocked.is_queued_for_deletion(), "compact 2D reachable pickup still collects", passed, failed)
	var enemy = world.enemies[0]
	enemy.position = Vector2(14, 200)
	world.player.facing = Vector2.RIGHT
	await physics_frame
	var hp: int = enemy.health
	world.perform_melee_attack()
	_check(enemy.health == hp, "compact 2D melee cannot hit through solid scenery", passed, failed)
	world._on_enemy_attack(9, enemy.position)
	_check(world.player.health == 100, "compact 2D infected cannot hit through solid scenery", passed, failed)
	enemy.position = Vector2(-14, 227)
	world.player.facing = Vector2.DOWN
	await physics_frame
	world.perform_melee_attack()
	_check(enemy.health == hp - 25, "compact 2D unobstructed melee retains damage", passed, failed)
	world._on_enemy_attack(9, enemy.position)
	_check(world.player.health == 91, "compact 2D unobstructed infected attack retains damage", passed, failed)
	world._on_enemy_attack(9, Vector2(-14, 400))
	_check(world.player.health == 91, "compact 2D distant enemy callback cannot damage player", passed, failed)
	world._add_obstacle(Vector2(0, 30), Vector2(100, 4), Color.WHITE)
	world.player.position = Vector2(0, 60)
	world.player.supplies = 3
	await physics_frame
	world._update_hud()
	world.interact_nearest()
	_check(not world.finished and world.hud.prompt.is_empty(), "compact 2D blocked shelter cannot complete expedition", passed, failed)
	world.player.position = Vector2(0, -20)
	await physics_frame
	world.interact_nearest()
	_check(world.finished and world.hud.ending.contains("concluída"), "compact 2D reachable shelter completes expedition", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_pursuit(passed: Array[String], failed: Array[String]) -> void:
	var world = load("res://cenas/principal/main.tscn").instantiate()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for other in world.enemies:
		other.set_physics_process(false)
	var enemy = world.enemies[0]
	world.player.position = Vector2(95, 200)
	enemy.position = Vector2(-95, 200)
	world._add_obstacle(Vector2(0, 200), Vector2(30, 110), Color.WHITE)
	await physics_frame
	enemy.set_physics_process(true)
	var penetrated := false
	var detoured := false
	var attacked_behind_wall := false
	for i in range(420):
		await physics_frame
		# Measure the circular body against the actual rectangle, keeping
		# the original half-pixel tolerance for physics contact.
		var nearest: Vector2 = enemy.position.clamp(Vector2(-15, 145), Vector2(15, 255))
		penetrated = penetrated or enemy.position.distance_to(nearest) < 12.5
		detoured = detoured or absf(enemy.position.y - 200.0) > 65.0
		if enemy.position.x < -15.0 and world.player.health < 100:
			attacked_behind_wall = true
		if world.player.health < 100:
			break
	_check(detoured, "compact 2D enemy goes around a rectangular obstacle", passed, failed)
	_check(not penetrated, "compact 2D detour respects enemy collision radius", passed, failed)
	_check(not attacked_behind_wall and world.player.health == 91, "compact 2D enemy resumes normal attack after reaching player", passed, failed)
	_check(enemy.position.x > 15.0, "compact 2D pursuit reaches the opposite side of the wall", passed, failed)
	enemy.set_physics_process(false)
	world.player.position = Vector2(13.75, 340)
	enemy.position = Vector2(-13.75, 340)
	world.player.health = 100
	enemy.attack_timer = 0.0
	world._add_obstacle(Vector2(0, 340), Vector2(1, 90), Color.WHITE)
	await physics_frame
	enemy.set_physics_process(true)
	for i in range(360):
		await physics_frame
		if world.player.health < 100:
			break
	_check(world.player.health == 91 and enemy.position.x > 2.0, "compact 2D close enemy detours instead of repeating blocked attacks", passed, failed)
	enemy.set_physics_process(false)
	world.player.position = Vector2(500, 400)
	enemy.position = Vector2(0, 400)
	await physics_frame
	enemy.set_physics_process(true)
	for i in range(12):
		await physics_frame
	_check(enemy.position.is_equal_approx(Vector2(0, 400)) and enemy.velocity == Vector2.ZERO, "compact 2D enemy stops outside existing notice radius", passed, failed)
	world.player.position = Vector2(90, 400)
	for i in range(30):
		await physics_frame
	_check(enemy.position.x > 20.0 and absf(enemy.position.y - 400.0) < 1.0, "compact 2D clear pursuit preserves straight movement", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_route_stability(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactRouteProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for other in world.enemies:
		other.set_physics_process(false)
	var enemy = world.enemies[0]
	world.player.position = Vector2(120, 300)
	enemy.position = Vector2(-120, 300)
	world._add_obstacle(Vector2(-45, 275), Vector2(28, 120), Color.WHITE)
	world._add_obstacle(Vector2(45, 325), Vector2(28, 120), Color.WHITE)
	await physics_frame
	enemy.set_physics_process(true)
	for i in range(60):
		await physics_frame
	_check(enemy.has_waypoint and world.route_queries <= 2, "compact 2D stable target retains detour without periodic graph searches", passed, failed)
	var before_turn := world.route_queries
	world.player.position = Vector2(125, 235)
	for i in range(24):
		await physics_frame
	_check(world.route_queries > before_turn or not enemy.has_waypoint, "compact 2D abrupt target movement refreshes detour", passed, failed)
	for i in range(450):
		await physics_frame
		if world.player.health < 100:
			break
	_check(world.player.health == 91 and enemy.position.distance_to(world.player.position) <= 28.0, "compact 2D pursuit crosses consecutive obstacles and reaches moved target", passed, failed)
	enemy.set_physics_process(false)
	world.player.position = Vector2(0, -180)
	enemy.position = Vector2(-120, -180)
	world.player.health = 100
	enemy.attack_timer = 0.0
	world._add_obstacle(Vector2(-38, -180), Vector2(12, 88), Color.WHITE)
	world._add_obstacle(Vector2(38, -180), Vector2(12, 88), Color.WHITE)
	world._add_obstacle(Vector2(0, -218), Vector2(88, 12), Color.WHITE)
	world._add_obstacle(Vector2(0, -142), Vector2(88, 12), Color.WHITE)
	await physics_frame
	var before_closed := world.route_queries
	enemy.set_physics_process(true)
	for i in range(120):
		await physics_frame
	_check(world.route_queries - before_closed == 1, "compact 2D inaccessible stationary target caches failed search", passed, failed)
	_check(enemy.position.is_equal_approx(Vector2(-120, -180)) and enemy.velocity == Vector2.ZERO and world.player.health == 100, "compact 2D unreachable target neither moves nor attacks through enclosure", passed, failed)
	var before_recovery := world.route_queries
	world.player.position = Vector2(0, -100)
	for i in range(270):
		await physics_frame
		if world.player.health < 100:
			break
	_check(world.player.health == 91 and (world.route_queries > before_recovery or not enemy.has_waypoint), "compact 2D unreachable route recovers after target leaves enclosure", passed, failed)
	enemy.set_physics_process(false)
	world.player.position = Vector2(100, -340)
	enemy.position = Vector2(-100, -340)
	world.player.health = 100
	enemy.attack_timer = 0.0
	world._add_obstacle(Vector2(0, -340), Vector2(12, 70), Color.WHITE)
	await physics_frame
	enemy.set_physics_process(true)
	for i in range(8):
		await physics_frame
	var before_change := world.route_queries
	world._add_obstacle(Vector2(100, -610), Vector2(20, 20), Color.WHITE)
	for i in range(3):
		await physics_frame
	_check(world.route_queries > before_change, "compact 2D obstacle registration invalidates cached route immediately", passed, failed)
	var graph_size: int = world.navigation_graph.get_point_count()
	for i in range(280):
		await physics_frame
		if world.player.health < 100:
			break
	_check(world.player.health == 91, "compact 2D refreshed route still reaches target", passed, failed)
	_check(graph_size > 0 and not world.navigation_dirty and world.navigation_graph.get_point_count() == graph_size, "compact 2D repeated searches leave no temporary graph vertices", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_corner_clearance(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactRouteProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for other in world.enemies:
		other.set_physics_process(false)
	var enemy = world.enemies[0]
	world._add_obstacle(Vector2(0, 200), Vector2(40, 40), Color.WHITE)
	await physics_frame
	_check(world._navigation_segment_clear(Vector2(30, 230), Vector2(90, 290)), "compact 2D rounded collision permits clear diagonal outside inflated box", passed, failed)
	_check(not world._navigation_segment_clear(Vector2(27, 227), Vector2(90, 290)), "compact 2D rounded collision rejects actual corner penetration", passed, failed)
	_check(not world._navigation_segment_clear(Vector2(-50, 220), Vector2(50, 220)), "compact 2D swept circle rejects tangent wall crossing", passed, failed)
	enemy.position = Vector2(30, 230)
	world.player.position = Vector2(90, 290)
	enemy.set_physics_process(true)
	for i in range(150):
		await physics_frame
		if world.player.health < 100:
			break
	_check(world.player.health == 91, "compact 2D infected escapes conservatively inflated corner", passed, failed)
	enemy.set_physics_process(false)
	world._add_obstacle(Vector2(-50, -300), Vector2(100, 40), Color.WHITE)
	world._add_obstacle(Vector2(-50, -232), Vector2(100, 40), Color.WHITE)
	# 28-pixel gap admits a 26-pixel diameter enemy, but not its old 30-pixel graph envelope.
	enemy.position = Vector2(-130, -266)
	world.player.position = Vector2(35, -266)
	world.player.health = 100
	enemy.attack_timer = 0.0
	await physics_frame
	_check(world._navigation_segment_clear(enemy.position, world.player.position), "compact 2D 28-pixel corridor admits 26-pixel infected", passed, failed)
	enemy.set_physics_process(true)
	for i in range(200):
		await physics_frame
		if world.player.health < 100:
			break
	_check(world.player.health == 91, "compact 2D narrow corridor supports normal pursuit", passed, failed)
	enemy.set_physics_process(false)
	enemy.position = Vector2(-130, -245)
	world.player.position = Vector2(35, -266)
	world.player.health = 100
	enemy.attack_timer = 0.0
	await physics_frame
	_check(not world._navigation_segment_clear(enemy.position, world.player.position), "compact 2D off-axis corridor entrance requires detour", passed, failed)
	var entrance: Variant = world._next_detour_waypoint(enemy.position, world.player.position)
	_check(entrance is Vector2 and absf(entrance.y + 266.0) < 3.0, "compact 2D narrow corridor exposes an entrance waypoint", passed, failed)
	enemy.set_physics_process(true)
	for i in range(220):
		await physics_frame
		if world.player.health < 100:
			break
	_check(world.player.health == 91, "compact 2D off-axis pursuit enters narrow corridor", passed, failed)
	enemy.set_physics_process(false)
	world._add_obstacle(Vector2(300, -300), Vector2(90, 30), Color.WHITE)
	world._add_obstacle(Vector2(300, -246), Vector2(90, 30), Color.WHITE)
	_check(not world._navigation_segment_clear(Vector2(230, -273), Vector2(370, -273)), "compact 2D 24-pixel corridor remains too narrow for infected", passed, failed)
	# Overlapping envelopes must not be mistaken for an open passage.
	world._add_obstacle(Vector2(-45, 275), Vector2(28, 120), Color.WHITE)
	world._add_obstacle(Vector2(45, 325), Vector2(28, 120), Color.WHITE)
	world._add_obstacle(Vector2(0, 410), Vector2(12, 70), Color.WHITE)
	enemy.position = Vector2(-100, 410)
	world.player.position = Vector2(100, 410)
	world.player.health = 100
	enemy.attack_timer = 0.0
	await physics_frame
	enemy.set_physics_process(true)
	var collided := false
	for i in range(600):
		await physics_frame
		for rect: Rect2 in world.navigation_obstacles:
			var solid := rect.grow(-13.0)
			var nearest: Vector2 = enemy.position.clamp(solid.position, solid.end)
			collided = collided or enemy.position.distance_to(nearest) < 12.5
		if world.player.health < 100:
			break
	_check(not collided, "compact 2D overlapping obstacles preserve physical clearance", passed, failed)
	_check(world.player.health == 91, "compact 2D overlapping obstacle chain can be traversed within ten seconds", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_group_pursuit(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactRouteProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	world.player.position = Vector2(55, 100)
	world.enemies[0].position = Vector2(-55, 100)
	world.enemies[1].position = Vector2(-95, 100)
	world._add_enemy(Vector2(-135, 100))
	var attackers: Dictionary = {}
	for enemy in world.enemies:
		enemy.attacked_player.connect(func(_amount: int, _at: Vector2): attackers[enemy.get_instance_id()] = true)
	var closest := INF
	await physics_frame
	for i in range(260):
		await physics_frame
		for a in range(world.enemies.size()):
			for b in range(a + 1, world.enemies.size()):
				closest = minf(closest, world.enemies[a].position.distance_to(world.enemies[b].position))
		if attackers.size() == 3 or world.finished:
			break
	_check(closest >= 25.5, "compact 2D group pursuit preserves separation between three infected", passed, failed)
	_check(attackers.size() == 3, "compact 2D followers flank stationary leader and all reach attack range", passed, failed)
	world.queue_free()
	await process_frame
	world = CompactRouteProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	world._add_obstacle(Vector2(-50, -300), Vector2(100, 40), Color.WHITE)
	world._add_obstacle(Vector2(-50, -232), Vector2(100, 40), Color.WHITE)
	world.player.position = Vector2(-5, -266)
	var leader = world.enemies[0]
	var follower = world.enemies[1]
	leader.position = Vector2(-85, -266)
	follower.position = Vector2(-120, -266)
	var hits := {"leader": 0, "follower": 0}
	leader.attacked_player.connect(func(_amount: int, _at: Vector2): hits.leader += 1)
	follower.attacked_player.connect(func(_amount: int, _at: Vector2): hits.follower += 1)
	closest = INF
	await physics_frame
	for i in range(130):
		await physics_frame
		closest = minf(closest, leader.position.distance_to(follower.position))
	_check(hits.leader > 0 and hits.follower == 0 and closest >= 25.5, "compact 2D narrow corridor queues followers without overlap", passed, failed)
	_check(absf(follower.position.y + 266.0) < 1.5 and follower.position.x > -100.0, "compact 2D queued follower remains aligned inside corridor", passed, failed)
	leader.take_damage(100)
	for i in range(120):
		await physics_frame
		if hits.follower > 0:
			break
	_check(hits.follower > 0 and world.enemies.size() == 1, "compact 2D follower resumes pursuit after leader removal", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_horde_queue(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactRouteProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	# Long narrow lane, clear of the original obstacles.
	world._add_obstacle(Vector2(-100, -320), Vector2(310, 40), Color.WHITE)
	world._add_obstacle(Vector2(-100, -252), Vector2(310, 40), Color.WHITE)
	world.player.position = Vector2(40, -286)
	world.enemies[0].position = Vector2(-2, -286)
	world.enemies[1].position = Vector2(-36, -286)
	for i in range(2, 8):
		world._add_enemy(Vector2(-2 - i * 34, -286))
	var hits: Dictionary = {}
	for enemy in world.enemies:
		enemy.attacked_player.disconnect(world._on_enemy_attack)
		enemy.attacked_player.connect(func(_amount: int, _at: Vector2): hits[enemy.get_instance_id()] = true)
	var separated := true
	var aligned := true
	await physics_frame
	for i in range(180):
		await physics_frame
		for a in range(world.enemies.size()):
			aligned = aligned and absf(world.enemies[a].position.y + 286.0) <= 1.5
			for b in range(a + 1, world.enemies.size()):
				separated = separated and world.enemies[a].position.distance_to(world.enemies[b].position) >= 25.5
	_check(separated and aligned and hits.size() == 1, "compact 2D eight infected queue without overlap or attack through leader", passed, failed)
	var tail = world.enemies.back()
	var tail_position: Vector2 = tail.position
	var wait_frames := 0
	for i in range(120):
		await physics_frame
		var wait: Variant = tail.get("crowd_wait_time")
		if wait is float and wait > 0.0:
			wait_frames += 1
	_check(wait_frames >= 80 and tail.position.distance_to(tail_position) < 1.0, "compact 2D stationary congestion backs off repeated collision probes", passed, failed)
	var advanced := true
	for removed_count in range(3):
		var leader = world.enemies[0]
		leader.take_damage(100)
		var next_leader = world.enemies[0]
		var id: int = next_leader.get_instance_id()
		for i in range(90):
			await physics_frame
			if hits.has(id):
				break
		advanced = advanced and hits.has(id)
	_check(advanced and world.enemies.size() == 5 and hits.size() == 4, "compact 2D horde advances after three successive leader removals", passed, failed)
	_check(world.route_queries == 0, "compact 2D straight horde congestion does not invoke AStar", passed, failed)
	world.player.position = Vector2(600, -286)
	await physics_frame
	await physics_frame
	var stopped := true
	for enemy in world.enemies:
		stopped = stopped and enemy.velocity == Vector2.ZERO
	_check(stopped, "compact 2D queued horde stops when player leaves perception range", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_open_hordes(passed: Array[String], failed: Array[String]) -> void:
	for count: int in [16, 32, 64]:
		var world := CompactArenaProbe.new()
		root.add_child(world)
		world.set_process(false)
		world.player.set_physics_process(false)
		world.player.position = Vector2.ZERO
		var hits: Dictionary = {}
		for i in range(count):
			var ring := i / 16
			var angle := TAU * float(i % 16) / 16.0 + float(ring) * 0.15
			world._add_enemy(Vector2.from_angle(angle) * (90.0 + 45.0 * float(ring)))
			var enemy = world.enemies.back()
			enemy.attacked_player.disconnect(world._on_enemy_attack)
			enemy.attacked_player.connect(func(_amount: int, _at: Vector2): hits[enemy.get_instance_id()] = true)
		var separated := true
		await physics_frame
		for frame in range(240):
			await physics_frame
			for a in range(count):
				for b in range(a + 1, count):
					separated = separated and world.enemies[a].position.distance_squared_to(world.enemies[b].position) >= 25.5 * 25.5
		var quadrants: Dictionary = {}
		var nearby := 0
		for enemy in world.enemies:
			if enemy.position.length() <= 28.0:
				quadrants[Vector2i(1 if enemy.position.x >= 0 else -1, 1 if enemy.position.y >= 0 else -1)] = true
				nearby += 1
		_check(separated, "compact 2D %d infected remain physically separated in open arena" % count, passed, failed)
		_check(nearby >= 4 and quadrants.size() >= 3 and hits.size() >= 4, "compact 2D %d infected occupy multiple attack flanks" % count, passed, failed)
		var before := world.clearance_queries
		var moving_frames := 0
		for frame in range(120):
			await physics_frame
			for enemy in world.enemies:
				if enemy.velocity.length_squared() > 0.01:
					moving_frames += 1
		var queries := world.clearance_queries - before
		print("HORDE_METRICS ", count, " clearance_queries=", queries, " moving_frames=", moving_frames, " attackers=", hits.size())
		_check(queries < (count - nearby) * 90, "compact 2D %d infected reduce clearance queries after settling" % count, passed, failed)
		_check(world.route_queries == 0, "compact 2D %d infected avoid AStar in open arena" % count, passed, failed)
		# Remove an actual attacker and ensure the formation releases its reservation.
		for enemy in world.enemies:
			if enemy.position.length() <= 28.0:
				var removed_id: int = enemy.get_instance_id()
				enemy.take_damage(100)
				await physics_frame
				await physics_frame
				_check(not world.horde_slots.has(removed_id) and world.horde_slots.size() == count - 1, "compact 2D %d infected release removed attack slot" % count, passed, failed)
				break
		world.player.position = Vector2(180, 0)
		hits.clear()
		for frame in range(240):
			await physics_frame
			if hits.size() >= 2:
				break
		_check(hits.size() >= 2, "compact 2D %d infected attack relocated target" % count, passed, failed)
		world._add_obstacle(Vector2(240, 60), Vector2(20, 20), Color.WHITE)
		await physics_frame
		await physics_frame
		_check(world.horde_slots.is_empty(), "compact 2D %d infected disable formation near new obstacle" % count, passed, failed)
		world.queue_free()
		await process_frame

func _check_compact_2d_horde_transitions(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	world.player.position = Vector2.ZERO
	for i in range(64):
		var angle := TAU * float(i % 16) / 16.0
		var radius := 90.0 + 45.0 * float(i / 16)
		world._add_enemy(Vector2.from_angle(angle) * radius)
		var enemy = world.enemies.back()
		enemy.set_physics_process(false)
	var probe = world.enemies[0]
	var result: Variant = world._open_horde_goal(probe, Vector2.ZERO)
	_check(result is Vector2 and world.horde_slots.size() == 64, "compact 2D all 64 nearby infected receive approach slots", passed, failed)
	# Dormant distant actors must not enlarge the local formation footprint.
	for i in range(12, 64):
		world.enemies[i].position += Vector2(1000, 1000)
	world.player.position = Vector2(300, 0)
	for i in range(12):
		world.enemies[i].position = world.player.position + Vector2.from_angle(TAU * i / 12.0) * 90.0
	world._add_obstacle(Vector2(420, 0), Vector2(20, 20), Color.WHITE)
	result = world._open_horde_goal(probe, world.player.position)
	_check(result is Vector2 and world.horde_slots.size() == 12, "compact 2D distant horde members do not disable local open formation", passed, failed)
	# A corridor entrance must disable formation while preserving ordinary navigation.
	world._add_obstacle(Vector2(300, 34), Vector2(100, 40), Color.WHITE)
	world._add_obstacle(Vector2(300, -34), Vector2(100, 40), Color.WHITE)
	result = world._open_horde_goal(probe, world.player.position)
	_check(result == null and world.horde_slots.is_empty(), "compact 2D corridor cancels open formation", passed, failed)
	# Move both the player and the nearby actors back into clear terrain.
	world.player.position = Vector2(-250, 0)
	for i in range(12):
		world.enemies[i].position = world.player.position + Vector2.from_angle(TAU * i / 12.0) * 90.0
	result = world._open_horde_goal(probe, world.player.position)
	_check(result is Vector2 and world.horde_slots.size() == 12, "compact 2D formation returns after leaving corridor", passed, failed)
	# All inactive actors leave perception; no stale slot ownership may survive.
	for enemy in world.enemies:
		enemy.position = Vector2(900, 900) + Vector2(40 * world.enemies.find(enemy), 0)
	await physics_frame
	for i in range(32):
		await physics_frame
	result = world._open_horde_goal(probe, world.player.position)
	_check(result == null and world.horde_slots.is_empty(), "compact 2D membership rescan clears out-of-range slots", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_distance_tiers(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	world.player.position = Vector2.ZERO
	for i in range(60):
		world._add_enemy(Vector2(700 + (i % 10) * 36, -300 + (i / 10) * 36))
		var enemy = world.enemies.back()
		enemy.attack_timer = 1.0
	await physics_frame
	var last: Array[float] = []
	for enemy in world.enemies:
		last.append(enemy.wobble)
	var visual_updates := 0
	var peak := 0
	var stayed_still := true
	for frame in range(60):
		await physics_frame
		var updates := 0
		for i in range(60):
			var enemy = world.enemies[i]
			if not is_equal_approx(last[i], enemy.wobble):
				updates += 1
				last[i] = enemy.wobble
			stayed_still = stayed_still and enemy.velocity == Vector2.ZERO
		visual_updates += updates
		peak = maxi(peak, updates)
	print("DISTANCE_TIER_METRICS actors=60 frames=60 visual_updates=", visual_updates, " peak=", peak)
	_check(visual_updates <= 660 and visual_updates >= 540, "compact 2D distant actors reduce idle visual updates", passed, failed)
	_check(peak <= 12, "compact 2D distant idle updates are staggered across physics frames", passed, failed)
	_check(stayed_still and world.route_queries == 0 and world.clearance_queries == 0, "compact 2D dormant actors do not move or query navigation", passed, failed)
	var cooldowns_expired := true
	for enemy in world.enemies:
		cooldowns_expired = cooldowns_expired and enemy.attack_timer <= 0.001
	_check(cooldowns_expired, "compact 2D distant actors preserve real-time cooldown expiry", passed, failed)
	var waking = world.enemies[0]
	waking.position = Vector2(-309, 0)
	await physics_frame
	await physics_frame
	_check(waking.velocity.x > 0.0 and waking.position.x > -309.0, "compact 2D actor wakes within one physics step of perception entry", passed, failed)
	waking.position = Vector2(-27, 0)
	await physics_frame
	await physics_frame
	_check(waking.windup_remaining > 0.0 and world.player.health == 100, "woken actor telegraphs before dealing damage", passed, failed)
	for step in range(ceili(waking.ATTACK_WINDUP * Engine.physics_ticks_per_second) + 1):
		await physics_frame
	_check(world.player.health == 91, "compact 2D woken actor attacks with expired cooldown", passed, failed)
	var other = world.enemies[1]
	other.position = Vector2(309, 0)
	other.attack_timer = 0.7
	await physics_frame
	await physics_frame
	_check(other.velocity.x < 0.0 and other.attack_timer > 0.6 and other.attack_timer < 0.7, "compact 2D nearby actors retain per-step movement and cooldown", passed, failed)
	other.position = Vector2(311, 0)
	await physics_frame
	await physics_frame
	_check(other.velocity == Vector2.ZERO and not other.has_waypoint, "compact 2D perception exit clears active motion immediately", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_moving_clearance(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	world.player.position = Vector2.ZERO
	world._add_enemy(Vector2(-180, 0))
	var enemy = world.enemies[0]
	await physics_frame
	var before := world.slab_queries
	var start: Vector2 = enemy.position
	for i in range(90):
		world.player.position.x += 0.45
		await physics_frame
	var queries := world.slab_queries - before
	print("MOVING_CLEARANCE_METRICS frames=90 slab_queries=", queries, " travel=", enemy.position.distance_to(start))
	_check(queries <= 25 and queries > 0, "compact 2D moving pursuit reuses safe clearance without per-frame obstacle scans", passed, failed)
	_check(absf(enemy.position.x - start.x - 93.0) < 1.1 and absf(enemy.position.y) < 0.1 and world.route_queries == 0, "compact 2D cached clearance preserves exact open pursuit speed", passed, failed)
	# Register a wall across the previously clear route.
	world._add_obstacle(Vector2(-20, 0), Vector2(12, 110), Color.WHITE)
	await physics_frame
	await physics_frame
	_check(world.route_queries > 0 and enemy.has_waypoint, "compact 2D newly registered wall invalidates clearance immediately", passed, failed)
	var penetrated := false
	for i in range(300):
		await physics_frame
		var nearest: Vector2 = enemy.position.clamp(Vector2(-26, -55), Vector2(-14, 55))
		penetrated = penetrated or enemy.position.distance_to(nearest) < 12.5
		if world.player.health < 100:
			break
	_check(not penetrated and world.player.health == 91, "compact 2D invalidated clearance detours safely and resumes attack", passed, failed)
	enemy.set_physics_process(false)
	# Compare the certified path with the exact circular geometry as both
	# endpoints move along the wall, across tangencies and around corners.
	var matches := true
	for i in range(240):
		var angle := TAU * float(i) / 240.0
		var from := Vector2(-20, 0) + Vector2.from_angle(angle) * 85.0
		var to := Vector2(-20, 0) + Vector2.from_angle(angle + 0.8) * 85.0
		matches = matches and enemy._pursuit_segment_clear(from, to) == world._navigation_segment_clear(from, to)
	_check(matches, "compact 2D clearance certificate matches exact geometry along 240 moving paths", passed, failed)
	# A moved endpoint outside the certified margin must trigger an exact
	# check even if the obstacle revision did not change.
	var clear_from := Vector2(-60, -80)
	var clear_to := Vector2(20, -80)
	var initial_clear: bool = enemy._pursuit_segment_clear(clear_from, clear_to)
	var blocked: bool = not enemy._pursuit_segment_clear(clear_from, Vector2(20, 20))
	_check(initial_clear and blocked, "compact 2D abrupt target movement cannot reuse a stale clear path", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_spatial_index(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	# Deterministic dense map with negative coordinates and multicell walls.
	for y in range(-8, 9):
		for x in range(-8, 9):
			world._add_obstacle(Vector2(x * 96, y * 96), Vector2(26, 38), Color.WHITE)
	world._add_obstacle(Vector2(-200, 865), Vector2(600, 20), Color.WHITE)
	await physics_frame
	var rng := RandomNumberGenerator.new()
	rng.seed = 230817
	var paths: Array[Vector2] = []
	for i in range(300):
		var start := Vector2(rng.randf_range(-900, 900), rng.randf_range(-900, 900))
		paths.append(start)
		paths.append(start + Vector2(rng.randf_range(-150, 150), rng.randf_range(-150, 150)))
	# Include zero-length, boundary and very long segments.
	paths.append_array([Vector2(-96, 0), Vector2(-96, 0), Vector2(64, -64), Vector2(64, 64), Vector2(-2000, 865), Vector2(2000, 865), Vector2(-100000, -100000), Vector2(100000, 100000)])
	var expected: Array[int] = []
	var before := world.slab_queries
	for i in range(0, paths.size(), 2):
		var state := 2
		for rect: Rect2 in world.navigation_obstacles:
			if world._segment_hits_rect(paths[i], paths[i + 1], rect.grow(8.0)):
				state = 1
				if world._swept_circle_hits_rect(paths[i], paths[i + 1], rect):
					state = 0
					break
		expected.append(state)
	var reference_count := world.slab_queries - before
	before = world.slab_queries
	var matches := true
	for i in range(0, paths.size(), 2):
		var actual: int = world._navigation_clearance_state(paths[i], paths[i + 1], 8.0)
		matches = matches and actual == expected[i / 2]
	var indexed_count := world.slab_queries - before
	print("SPATIAL_INDEX_METRICS obstacles=", world.navigation_obstacles.size(), " paths=", expected.size(), " reference=", reference_count, " indexed=", indexed_count)
	_check(matches, "compact 2D spatial clearance matches exhaustive reference for 304 paths", passed, failed)
	_check(indexed_count < reference_count / 5, "compact 2D spatial clearance skips distant obstacles in dense map", passed, failed)
	# Check exact paths independently; the expanded certificate has different bounds.
	var exact_matches := true
	for i in range(0, paths.size(), 2):
		exact_matches = exact_matches and world._local_navigation_clear(paths[i], paths[i + 1]) == (expected[i / 2] != 0)
	_check(exact_matches, "compact 2D indexed exact clearance preserves blocked and tangent paths", passed, failed)
	var origin := Vector2(-20, 950)
	var destination := Vector2(20, 950)
	var initially_clear: bool = world._local_navigation_clear(origin, destination)
	world._add_obstacle(Vector2(0, 950), Vector2(4, 30), Color.WHITE)
	_check(initially_clear and not world._local_navigation_clear(origin, destination), "compact 2D spatial index registers new obstacles immediately", passed, failed)
	var candidates: Array[Rect2] = world._navigation_candidates(Vector2(-500, 865), Vector2(100, 865))
	var wall := Rect2(-500, 855, 600, 20).grow(13.0)
	_check(candidates.count(wall) == 1, "compact 2D multicell obstacle appears once in spatial query", passed, failed)
	world._add_obstacle(Vector2(0, 4000), Vector2(150000, 20), Color.WHITE)
	_check(world.navigation_large_obstacles.size() == 1 and not world._local_navigation_clear(Vector2(3000, 3960), Vector2(3000, 4040)), "compact 2D oversized obstacles retain exact global collision checks", passed, failed)
	world.queue_free()
	await process_frame

func _compact_path_length(path: PackedVector2Array) -> float:
	var length := 0.0
	for i in range(1, path.size()):
		length += path[i - 1].distance_to(path[i])
	return length

func _check_compact_2d_lazy_graph(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for y in range(-5, 5):
		for x in range(-5, 5):
			world._add_obstacle(Vector2(x * 96, y * 96), Vector2(26, 38), Color.WHITE)
	await physics_frame
	var starts := [Vector2(-48, 0), Vector2(0, -48), Vector2(-144, -96), Vector2(-240, 96), Vector2(144, -192), Vector2(48, 48), Vector2(-48, -48), Vector2(48, 144)]
	var goals := [Vector2(48, 0), Vector2(0, 48), Vector2(144, 96), Vector2(240, 96), Vector2(144, 192), Vector2(48, -48), Vector2(48, 48), Vector2(-144, -48)]
	var before := world.visibility_queries
	var first := world._navigation_path_local(starts[0], goals[0])
	var cold_lazy := world.visibility_queries - before
	var vertices := world.navigation_graph.get_point_count()
	var cache_size := world.navigation_visibility.size()
	before = world.visibility_queries
	var repeat_path := world._navigation_path_local(starts[0], goals[0])
	var warm_lazy := world.visibility_queries - before
	_check(first.size() > 2 and first == repeat_path and cache_size > 0 and warm_lazy < cold_lazy, "compact 2D lazy graph reuses verified corner visibility", passed, failed)
	var lazy_routes: Array[PackedVector2Array] = []
	var valid := true
	for i in range(starts.size()):
		var path := world._navigation_path_local(starts[i], goals[i])
		lazy_routes.append(path)
		if path.is_empty():
			valid = false
			continue
		valid = valid and path[0] == starts[i] and path[-1] == goals[i]
		for j in range(1, path.size()):
			valid = valid and world._local_navigation_clear(path[j - 1], path[j])
	_check(valid and world.navigation_graph.get_point_count() == vertices, "compact 2D lazy paths use only clear edges and leave no temporary vertices", passed, failed)
	# Use the original eager graph as an independent distance reference.
	world.force_eager_graph = true
	world.navigation_dirty = true
	before = world.visibility_queries
	var eager_first := world._navigation_path_local(starts[0], goals[0])
	var cold_eager := world.visibility_queries - before
	var equivalent := absf(_compact_path_length(eager_first) - _compact_path_length(first)) < 0.02
	for i in range(starts.size()):
		var reference := world._navigation_path_local(starts[i], goals[i])
		equivalent = equivalent and not reference.is_empty() and absf(_compact_path_length(reference) - _compact_path_length(lazy_routes[i])) < 0.02
	print("LAZY_GRAPH_METRICS obstacles=", world.navigation_obstacles.size(), " vertices=", vertices, " eager=", cold_eager, " lazy=", cold_lazy, " warm=", warm_lazy, " cache=", cache_size)
	_check(equivalent, "compact 2D lazy AStar preserves eager shortest path lengths for eight routes", passed, failed)
	_check(cold_lazy * 5 < cold_eager, "compact 2D dense lazy graph avoids most cold visibility checks", passed, failed)
	world.force_eager_graph = false
	world.navigation_dirty = true
	var initial := world._navigation_path_local(starts[0], goals[0])
	var old_size := world.navigation_visibility.size()
	# Close the initial path by adding a wall across its first detour.
	var midpoint := initial[0].lerp(initial[1], 0.5)
	world._add_obstacle(midpoint, Vector2(4, 4), Color.WHITE)
	_check(world.navigation_dirty and old_size > 0 and not world._local_navigation_clear(initial[0], initial[1]), "compact 2D obstacle addition marks cached visibility stale", passed, failed)
	var changed := world._navigation_path_local(starts[0], goals[0])
	var changed_valid := not changed.is_empty()
	for i in range(1, changed.size()):
		changed_valid = changed_valid and world._local_navigation_clear(changed[i - 1], changed[i])
	_check(changed_valid and not world.navigation_dirty and changed != initial, "compact 2D lazy graph rebuilds after new wall and finds safe alternate route", passed, failed)
	# An enclosed origin has no connection to the surrounding dense graph.
	world._add_obstacle(Vector2(900, 38), Vector2(88, 12), Color.WHITE)
	world._add_obstacle(Vector2(900, -38), Vector2(88, 12), Color.WHITE)
	world._add_obstacle(Vector2(862, 0), Vector2(12, 88), Color.WHITE)
	world._add_obstacle(Vector2(938, 0), Vector2(12, 88), Color.WHITE)
	var inaccessible := world._navigation_path_local(Vector2(900, 0), Vector2(800, 0))
	_check(inaccessible.is_empty(), "compact 2D lazy graph correctly rejects inaccessible enclosed origin", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_shared_goal(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for y in range(-3, 3):
		for x in range(-3, 3):
			world._add_obstacle(Vector2(x * 96, y * 96), Vector2(26, 38), Color.WHITE)
	await physics_frame
	var goal := Vector2(48, 0)
	var starts: Array[Vector2] = []
	for i in range(12):
		starts.append(Vector2(-48, -16.5 + i * 3.0))
	for eager: bool in [true, false]:
		world.force_eager_graph = eager
		world._rebuild_navigation_graph()
		world.force_uncached_goal = true
		var before := world.goal_geometry_queries
		var expected: Array[PackedVector2Array] = []
		for origin in starts:
			expected.append(world._navigation_path_local(origin, goal))
		var uncached := world.goal_geometry_queries - before
		world.force_uncached_goal = false
		before = world.goal_geometry_queries
		var matches := true
		for i in range(starts.size()):
			var actual := world._navigation_path_local(starts[i], goal)
			matches = matches and actual.size() > 2 and actual == expected[i] and actual[0] == starts[i]
			for j in range(1, actual.size()):
				matches = matches and world._local_navigation_clear(actual[j - 1], actual[j])
		var shared := world.goal_geometry_queries - before
		var mode := "eager" if eager else "lazy"
		print("SHARED_GOAL_METRICS mode=", mode, " actors=12 uncached=", uncached, " shared=", shared)
		_check(matches, "compact 2D %s shared destination preserves twelve independent routes" % mode, passed, failed)
		_check(shared * 2 < uncached and shared > 0, "compact 2D %s shared destination reduces repeated geometry checks" % mode, passed, failed)
	# A shifted destination gets a separate entry, even for subpixel changes.
	var shifted := goal + Vector2(0, 0.125)
	world._navigation_path_local(starts[0], shifted)
	_check(world.navigation_goal_visibility.has(goal) and world.navigation_goal_visibility.has(shifted), "compact 2D destination cache distinguishes exact subpixel coordinates", passed, failed)
	# Bound memory under continuously moving destinations.
	for i in range(20):
		world._navigation_path_local(starts[0], goal + Vector2(0, float(i + 1)))
	_check(world.navigation_goal_visibility.size() == 8 and not world.navigation_goal_visibility.has(goal), "compact 2D moving destinations evict old goal cache entries", passed, failed)
	# Force a cached edge to become blocked while retaining a usable graph.
	var path := world._navigation_path_local(starts[0], goal)
	var last_corner := path[-2]
	var midpoint := last_corner.lerp(goal, 0.5)
	world._add_obstacle(midpoint, Vector2(4, 4), Color.WHITE)
	var changed := world._navigation_path_local(starts[0], goal)
	var valid := not changed.is_empty() and changed != path
	for i in range(1, changed.size()):
		valid = valid and world._local_navigation_clear(changed[i - 1], changed[i])
	_check(valid and not world.navigation_dirty and not world.navigation_goal_visibility.has(shifted), "compact 2D geometry revision invalidates shared destination visibility", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_search_budget(passed: Array[String], failed: Array[String]) -> void:
	var peaks: Array[int] = []
	for unlimited: bool in [true, false]:
		var world := CompactArenaProbe.new()
		root.add_child(world)
		world.set_process(false)
		world.player.set_physics_process(false)
		world.force_unlimited_search = unlimited
		world.player.position = Vector2(100, 0)
		world._add_obstacle(Vector2(0, 0), Vector2(20, 360), Color.WHITE)
		for i in range(32):
			world._add_obstacle(Vector2(600 + (i % 8) * 96, -600 + (i / 8) * 96), Vector2(26, 38), Color.WHITE)
		for i in range(16):
			world._add_enemy(Vector2(-100 - (i / 8) * 32, -112 + (i % 8) * 32))
		await physics_frame
		var completion_frame := -1
		var safe := true
		for i in range(12):
			await physics_frame
			for enemy in world.enemies:
				safe = safe and enemy.position.distance_to(enemy.position.clamp(Vector2(-10, -180), Vector2(10, 180))) >= 12.5
			if completion_frame < 0 and world.searched_origins.size() >= 16:
				completion_frame = i
		var peak := 0
		for searches in world.searches_by_frame.values():
			peak = maxi(peak, int(searches))
		peaks.append(peak)
		print("SEARCH_BUDGET_METRICS unlimited=", unlimited, " peak=", peak, " origins=", world.searched_origins.size(), " completion_frame=", completion_frame)
		if not unlimited:
			_check(peak <= 4 and peak > 0, "compact 2D dense horde respects four searches per physics frame", passed, failed)
			_check(completion_frame >= 0 and completion_frame <= 5 and world.navigation_search_queue.is_empty(), "compact 2D all sixteen requests complete without starvation", passed, failed)
			_check(safe, "compact 2D deferred route requests preserve wall clearance", passed, failed)
			# Trigger a fresh simultaneous replan, then invalidate queued actors.
			world._add_obstacle(Vector2(-60, 600), Vector2(20, 20), Color.WHITE)
			await physics_frame
			await physics_frame
			var queued := world.navigation_search_queue.duplicate()
			_check(not queued.is_empty(), "compact 2D geometry revision queues new detour requests", passed, failed)
			if not queued.is_empty():
				var doomed = instance_from_id(queued[-1])
				doomed.take_damage(100)
				_check(not world.navigation_search_queue.has(queued[-1]), "compact 2D dead actor releases pending request", passed, failed)
			world.player.position = Vector2(-220, 0)
			await physics_frame
			await physics_frame
			_check(world.navigation_search_queue.is_empty(), "compact 2D direct pursuit cancels queued detours", passed, failed)
			world.player.position = Vector2(100, 0)
			await physics_frame
			await physics_frame
			var had_pending := not world.navigation_search_queue.is_empty()
			world._finish("test ending")
			var searches_at_finish := world.route_queries
			for i in range(4):
				await physics_frame
			_check(had_pending and world.navigation_search_queue.is_empty() and world.route_queries == searches_at_finish, "compact 2D terminal state cancels pending navigation work", passed, failed)
		world.queue_free()
		await process_frame
	_check(peaks.size() == 2 and peaks[0] == 16 and peaks[1] <= 4, "compact 2D search budget reduces simultaneous peak from sixteen to four", passed, failed)

func _check_compact_2d_sustained_budget(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	world.player.position = Vector2(50, 0)
	world._add_obstacle(Vector2.ZERO, Vector2(20, 420), Color.WHITE)
	for i in range(32):
		world._add_obstacle(Vector2(600 + (i % 8) * 96, -600 + (i / 8) * 96), Vector2(26, 38), Color.WHITE)
	for i in range(64):
		world._add_enemy(Vector2(-40 - (i / 8) * 27, -98 + (i % 8) * 28))
	await physics_frame
	var safe := true
	var peak_queue := 0
	for frame in range(100):
		if frame % 20 == 0:
			world._add_obstacle(Vector2(500 + frame, 700), Vector2(10, 10), Color.WHITE)
		world.player.position.y = sin(float(frame) * 0.09) * 20.0
		await physics_frame
		peak_queue = maxi(peak_queue, world.navigation_search_queue.size())
		for enemy in world.enemies:
			safe = safe and enemy.position.distance_to(enemy.position.clamp(Vector2(-10, -210), Vector2(10, 210))) >= 12.5
	var peak := 0
	var least := 100000
	for value in world.searches_by_frame.values():
		peak = maxi(peak, int(value))
	for enemy in world.enemies:
		least = mini(least, int(world.search_admissions.get(enemy.get_instance_id(), 0)))
	print("SUSTAINED_BUDGET_METRICS actors=64 searches=", world.route_queries, " peak=", peak, " max_wait=", world.max_request_wait, " min_admissions=", least, " peak_queue=", peak_queue)
	_check(peak == 4 and world.route_queries >= 300, "compact 2D sustained dense load uses bounded search capacity", passed, failed)
	var pending_wait := 0
	for id in world.navigation_search_queue:
		pending_wait = maxi(pending_wait, Engine.get_physics_frames() - int(world.first_request_frame.get(id, Engine.get_physics_frames())))
	# Actors may stop requesting detours when a direct path becomes available;
	# bound waiting age rather than require unnecessary searches.
	_check(least >= 3 and world.max_request_wait <= 16 and pending_wait <= 16, "compact 2D 64 actors receive repeated service without starvation", passed, failed)
	_check(safe and world.navigation_search_queue.size() <= 64, "compact 2D moving target and repeated obstacles preserve clearance and bounded queue", passed, failed)
	# Start a fresh wave with all 64 actors behind the wall; no actor should
	# become a direct pursuer during these first sixteen steps.
	world.navigation_search_queue.clear()
	world.search_admissions.clear()
	world.first_request_frame.clear()
	world.player.position = Vector2(50, 0)
	for i in range(64):
		var enemy = world.enemies[i]
		enemy.position = Vector2(-40 - (i / 8) * 27, -98 + (i % 8) * 28)
		enemy.planned_revision = -1
		enemy.has_waypoint = false
		enemy.process_physics_priority = 0
	var before := world.route_queries
	await physics_frame
	for i in range(64):
		world.enemies[i].process_physics_priority = -i
	for frame in range(15):
		await physics_frame
	var reordered := world.route_queries - before
	print("REORDERED_BUDGET_METRICS searches=", reordered, " distinct_actors=", world.search_admissions.size())
	_check(reordered == 64 and world.search_admissions.size() == 64, "compact 2D reversed callback order retains search throughput", passed, failed)
	world.player.position = Vector2(900, 900)
	await physics_frame
	await physics_frame
	_check(world.navigation_search_queue.is_empty(), "compact 2D sustained queue drains on perception exit", passed, failed)
	world.queue_free()
	await process_frame

func _check_compact_2d_adaptive_budget(passed: Array[String], failed: Array[String]) -> void:
	var work_peaks: Array[int] = []
	var total_searches: Array[int] = []
	for fixed: bool in [true, false]:
		var world := CompactArenaProbe.new()
		root.add_child(world)
		world.set_process(false)
		world.player.set_physics_process(false)
		world.force_fixed_budget = fixed
		world.player.position = Vector2(100, 0)
		world._add_obstacle(Vector2(0, 0), Vector2(20, 360), Color.WHITE)
		# Many vertices are visible across distant sectors, making the
		# visibility work substantially heavier than the small-map fixture.
		for y in range(10):
			for x in range(10):
				world._add_obstacle(Vector2(600 + x * 96, -600 + y * 96), Vector2(26, 38), Color.WHITE)
		for i in range(16):
			world._add_enemy(Vector2(-100 - (i / 8) * 32, -112 + (i % 8) * 32))
		await physics_frame
		for frame in range(16):
			await physics_frame
		var peak_work := 0
		var min_searches := 4
		for work in world.work_by_frame.values():
			peak_work = maxi(peak_work, int(work))
		for searches in world.searches_by_frame.values():
			min_searches = mini(min_searches, int(searches))
		work_peaks.append(peak_work)
		total_searches.append(world.route_queries)
		print("ADAPTIVE_BUDGET_METRICS fixed=", fixed, " peak_work=", peak_work, " searches=", world.route_queries, " frames=", world.searches_by_frame.size(), " min_searches=", min_searches, " wait=", world.max_request_wait)
		_check(world.search_admissions.size() == 16 and world.navigation_search_queue.is_empty(), "compact 2D adaptive fixture completes all sixteen requests fixed=%s" % fixed, passed, failed)
		if not fixed:
			_check(world.max_request_wait <= 7 and world.searches_by_frame.size() >= 4, "compact 2D adaptive budget preserves bounded service", passed, failed)
		world.queue_free()
		await process_frame
	_check(work_peaks[1] < work_peaks[0] and total_searches[0] == total_searches[1], "compact 2D adaptive budget reduces peak estimated work without dropping searches", passed, failed)

func _check_compact_2d_navigation_frontier(passed: Array[String], failed: Array[String]) -> void:
	var count := 512
	var frontier = preload("res://codigo/sistema/main.gd").NavigationFrontier.new(count)
	var priorities := PackedFloat64Array()
	priorities.resize(count)
	var rng := RandomNumberGenerator.new()
	rng.seed = 230919
	for id in range(count):
		priorities[id] = float(rng.randi_range(1, 128))
		frontier.decrease(id, priorities[id])
	for i in range(1024):
		var id := rng.randi_range(0, count - 1)
		priorities[id] -= float(rng.randi_range(0, 5))
		frontier.decrease(id, priorities[id])
	_check(frontier.length == count, "compact 2D priority frontier decreases keys without duplicate entries", passed, failed)
	var exact := true
	var linear_checks := 0
	for i in range(count):
		var best := -1
		var score := INF
		for id in range(count):
			linear_checks += 1
			if priorities[id] < score:
				best = id
				score = priorities[id]
		var actual: int = frontier.pop_min()
		exact = exact and actual == best
		priorities[best] = INF
	_check(exact and frontier.pop_min() == -1, "compact 2D indexed frontier matches linear selection including ties and exhaustion", passed, failed)
	print("FRONTIER_METRICS vertices=", count, " linear_checks=", linear_checks, " heap_comparisons=", frontier.comparisons)
	_check(frontier.comparisons * 10 < linear_checks, "compact 2D priority frontier reduces comparison count by at least tenfold", passed, failed)
	frontier.decrease(9, 2.0)
	frontier.decrease(3, 2.0)
	frontier.decrease(9, 1.0)
	_check(frontier.pop_min() == 9 and frontier.pop_min() == 3 and frontier.pop_min() == -1, "compact 2D frontier can reuse removed vertex indices", passed, failed)

func _check_compact_2d_navigation_workspace(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for y in range(-3, 3):
		for x in range(-3, 3):
			world._add_obstacle(Vector2(x * 96, y * 96), Vector2(26, 38), Color.WHITE)
	# One enclosed point exercises exhausted searches between successful ones.
	world._add_obstacle(Vector2(900, 38), Vector2(88, 12), Color.WHITE)
	world._add_obstacle(Vector2(900, -38), Vector2(88, 12), Color.WHITE)
	world._add_obstacle(Vector2(862, 0), Vector2(12, 88), Color.WHITE)
	world._add_obstacle(Vector2(938, 0), Vector2(12, 88), Color.WHITE)
	var origins := [Vector2(-48, 0), Vector2(900, 0), Vector2(0, -48), Vector2(48, 48)]
	var goals := [Vector2(48, 0), Vector2(800, 0), Vector2(0, 48), Vector2(-144, -48)]
	var references: Array[PackedVector2Array] = []
	world.force_eager_graph = true
	for i in range(origins.size()):
		references.append(world._navigation_path_local(origins[i], goals[i]))
	world.force_eager_graph = false
	world.navigation_dirty = true
	var initial := world._navigation_path_local(origins[0], goals[0])
	var workspace = world.navigation_workspace
	var first_capacity: int = workspace.capacity
	var first_growths: int = workspace.growths
	var matches := not initial.is_empty() and references[1].is_empty()
	for i in range(64):
		var index := i % origins.size()
		var route := world._navigation_path_local(origins[index], goals[index])
		var reference := references[index]
		matches = matches and route.is_empty() == reference.is_empty()
		matches = matches and absf(_compact_path_length(route) - _compact_path_length(reference)) < 0.02
		for j in range(1, route.size()):
			matches = matches and world._local_navigation_clear(route[j - 1], route[j])
	_check(matches, "compact 2D reused search buffers preserve reachable and unreachable routes across 64 searches", passed, failed)
	_check(world.navigation_workspace == workspace and workspace.growths == first_growths and workspace.capacity == first_capacity, "compact 2D unchanged graph reuses one workspace without buffer growth", passed, failed)
	_check(initial == world._navigation_path_local(origins[0], goals[0]), "compact 2D subsequent searches do not mutate previously returned paths", passed, failed)
	var frontier = workspace.frontier
	_check(frontier.capacity == first_capacity and frontier.ids.size() == first_capacity, "compact 2D heap backing array stays allocated across searches", passed, failed)
	# Grow and then shrink the valid corner set with new geometry.
	for i in range(8):
		world._add_obstacle(Vector2(1300 + i * 96, 500), Vector2(20, 20), Color.WHITE)
	var grown := world._navigation_path_local(origins[0], goals[0])
	var larger: int = workspace.capacity
	_check(grown == initial and larger > first_capacity and workspace.growths == first_growths + 1, "compact 2D new vertices grow existing workspace exactly once", passed, failed)
	world._add_obstacle(Vector2(1636, 500), Vector2(800, 70), Color.WHITE)
	var shrunk := world._navigation_path_local(origins[0], goals[0])
	_check(shrunk == initial and world.navigation_points.size() + 1 < larger and workspace.capacity == larger and workspace.growths == first_growths + 1, "compact 2D reduced vertex set safely retains high water capacity", passed, failed)
	print("WORKSPACE_METRICS repeated_searches=64 initial_capacity=", first_capacity, " grown_capacity=", larger, " final_vertices=", world.navigation_points.size(), " growths=", workspace.growths)
	world.queue_free()
	await process_frame

func _check_compact_2d_region_cache(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for i in range(40):
		world._add_obstacle(Vector2(600 + i * 96, 600), Vector2(26, 38), Color.WHITE)
	world._add_obstacle(Vector2(64, 64), Vector2(12, 12), Color.WHITE)
	var blocked_from := Vector2(10, 64)
	var blocked_to := Vector2(110, 64)
	var clear_from := Vector2(10, 10)
	var clear_to := Vector2(110, 10)
	var first: Array[Rect2] = world._navigation_candidates(blocked_from, blocked_to)
	var second: Array[Rect2] = world._navigation_candidates(clear_from, clear_to)
	_check(first == second and world.navigation_region_cache.size() == 1, "compact 2D identical spatial bounds reuse one ordered candidate list", passed, failed)
	_check(not world._local_navigation_clear(blocked_from, blocked_to) and world._local_navigation_clear(clear_from, clear_to), "compact 2D shared region does not share collision decisions", passed, failed)
	world._add_obstacle(Vector2(64, 10), Vector2(12, 12), Color.WHITE)
	_check(world.navigation_region_cache.is_empty() and not world._local_navigation_clear(clear_from, clear_to), "compact 2D obstacle insertion invalidates cached region candidates", passed, failed)
	# Populate distinct empty regions, including negative coordinates.
	for i in range(300):
		var point := Vector2(-1024 - i * 128, -1024)
		world._navigation_candidates(point, point)
	_check(world.navigation_region_cache.size() == 256 and not world.navigation_region_cache.has(Vector4i(0, 0, 0, 0)), "compact 2D spatial region cache has bounded FIFO capacity", passed, failed)
	var far := Vector2(-1000, 4000)
	_check(world._local_navigation_clear(far, far), "compact 2D distant point initially has clear cached region", passed, failed)
	world._add_obstacle(Vector2(0, 4000), Vector2(150000, 20), Color.WHITE)
	_check(world.navigation_region_cache.is_empty() and not world._local_navigation_clear(far, far), "compact 2D oversized wall invalidates cached empty region", passed, failed)
	world.queue_free()
	await process_frame

# Independent reference from the pre-optimization implementation.
func _reference_slab(from: Vector2, to: Vector2, rect: Rect2) -> bool:
	var enter := 0.0
	var leave := 1.0
	var offset := to - from
	for axis in range(2):
		if is_zero_approx(offset[axis]):
			if from[axis] < rect.position[axis] or from[axis] > rect.end[axis]:
				return false
		else:
			var a: float = (rect.position[axis] - from[axis]) / offset[axis]
			var b: float = (rect.end[axis] - from[axis]) / offset[axis]
			enter = maxf(enter, minf(a, b))
			leave = minf(leave, maxf(a, b))
			if enter > leave:
				return false
	return true

func _reference_circle(from: Vector2, to: Vector2, envelope: Rect2) -> bool:
	if not _reference_slab(from, to, envelope):
		return false
	var rect := envelope.grow(-13.0)
	if _reference_slab(from, to, rect):
		return true
	for endpoint: Vector2 in [from, to]:
		if endpoint.distance_squared_to(endpoint.clamp(rect.position, rect.end)) <= 169.0:
			return true
	for corner: Vector2 in [rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)]:
		var nearest := from if from.is_equal_approx(to) else Geometry2D.get_closest_point_to_segment(corner, from, to)
		if corner.distance_squared_to(nearest) <= 169.0:
			return true
	return false

func _check_compact_2d_geometry_equivalence(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	var rng := RandomNumberGenerator.new()
	rng.seed = 230912
	var slab_matches := true
	var circle_matches := true
	var hits := 0
	for i in range(12000):
		var rect := Rect2(Vector2(rng.randf_range(-500, 500), rng.randf_range(-500, 500)), Vector2(rng.randf_range(1, 160), rng.randf_range(1, 160)))
		var envelope := rect.grow(13.0)
		var from := rect.get_center() + Vector2(rng.randf_range(-180, 180), rng.randf_range(-180, 180))
		var to := rect.get_center() + Vector2(rng.randf_range(-180, 180), rng.randf_range(-180, 180))
		match i % 6:
			0: to = from
			1: to.x = from.x
			2: to.y = from.y
			3: to = from + Vector2(0.000001, 0.000001)
		var expected := _reference_circle(from, to, envelope)
		var actual := world._swept_circle_hits_rect(from, to, envelope)
		if expected:
			hits += 1
		slab_matches = slab_matches and world._segment_hits_rect(from, to, envelope) == _reference_slab(from, to, envelope)
		circle_matches = circle_matches and actual == expected
	_check(slab_matches, "compact 2D optimized slab matches 12000 reference intersections", passed, failed)
	_check(circle_matches and hits > 0 and hits < 12000, "compact 2D optimized swept circle matches 12000 reference intersections", passed, failed)
	var rect := Rect2(0, 0, 40, 40).grow(13.0)
	_check(world._swept_circle_hits_rect(Vector2(-40, -13), Vector2(80, -13), rect) and not world._swept_circle_hits_rect(Vector2(-40, -13.01), Vector2(80, -13.01), rect), "compact 2D tangent contact remains inclusive without false positives outside radius", passed, failed)
	_check(not world._swept_circle_hits_rect(Vector2(-13, -13), Vector2(-13, -13), rect) and world._swept_circle_hits_rect(Vector2(-9, -9), Vector2(-9, -9), rect), "compact 2D stationary circular corner clearance remains exact", passed, failed)
	print("GEOMETRY_EQUIVALENCE cases=12000 hits=", hits)
	world.queue_free()
	await process_frame

func _check_compact_2d_origin_cache(passed: Array[String], failed: Array[String]) -> void:
	var world := CompactArenaProbe.new()
	root.add_child(world)
	world.set_process(false)
	world.player.set_physics_process(false)
	for y in range(-3, 3):
		for x in range(-3, 3):
			world._add_obstacle(Vector2(x * 96, y * 96), Vector2(26, 38), Color.WHITE)
	var origin := Vector2(-48, 0)
	var goal := Vector2(48, 0)
	var initial := world._navigation_path_local(origin, goal)
	var vertices := world.navigation_points.size()
	var before := world.visibility_queries
	var row := world._origin_visibility(origin)
	var warm := world.visibility_queries - before
	world.navigation_origin_visibility.clear()
	before = world.visibility_queries
	var uncached := world._origin_visibility(origin)
	var cold := world.visibility_queries - before
	_check(vertices > 0 and row.size() == vertices and row == uncached and cold == vertices and warm == 0, "compact 2D exact origin cache avoids all repeated vertex geometry checks", passed, failed)
	var same := world._navigation_path_local(origin, goal)
	_check(initial.size() > 2 and same == initial, "compact 2D cached origin preserves full route", passed, failed)
	var shifted := origin + Vector2(0, 0.125)
	before = world.visibility_queries
	var shifted_row := world._origin_visibility(shifted)
	var matches := world.visibility_queries - before == vertices and world.navigation_origin_visibility.has(shifted)
	for id in range(vertices):
		matches = matches and (shifted_row[id] != 0) == world._local_navigation_clear(shifted, world.navigation_points[id])
	_check(matches, "compact 2D subpixel origin movement performs independent exact visibility checks", passed, failed)
	for i in range(40):
		world._origin_visibility(origin + Vector2(0, float(i + 1) * 0.25))
	_check(world.navigation_origin_visibility.size() == 32 and not world.navigation_origin_visibility.has(origin), "compact 2D origin rows have bounded capacity and evict oldest positions", passed, failed)
	var path := world._navigation_path_local(origin, goal)
	world._add_obstacle(path[0].lerp(path[1], 0.5), Vector2(4, 4), Color.WHITE)
	var invalidated := world.navigation_origin_visibility.is_empty()
	var changed := world._navigation_path_local(origin, goal)
	var safe := changed.size() > 1 and changed != path
	for i in range(1, changed.size()):
		safe = safe and world._local_navigation_clear(changed[i - 1], changed[i])
	_check(invalidated and safe and world.navigation_origin_visibility.has(origin), "compact 2D new obstacle invalidates origin row and recalculates safe route", passed, failed)
	print("ORIGIN_CACHE_METRICS vertices=", vertices, " cold_checks=", cold, " warm_checks=", warm)
	world.queue_free()
	await process_frame

func _check_checkpoint_interruption(passed: Array[String], failed: Array[String]) -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var path := "res://output/validation/task23-interrupted-fixture.json"
	var temporary := path + ".tmp"
	for name in [path, temporary]:
		if FileAccess.file_exists(name) or DirAccess.dir_exists_absolute(name):
			_check(false, "interruption test refuses existing fixtures", passed, failed)
			world.queue_free()
			return
	world.session.stash.scrap = 17
	if world.save_game(path) != OK:
		_check(false, "interruption fixture can be saved", passed, failed)
		world.queue_free()
		return
	var original := FileAccess.get_file_as_string(path)
	var document: Dictionary = JSON.parse_string(original)
	var pending := document.duplicate(true)
	pending.session.base.state.stash.scrap = 29
	_write_checkpoint_fixture(temporary, pending)
	var pending_bytes := FileAccess.get_file_as_string(temporary)
	_check(world.save_game(path) == ERR_ALREADY_EXISTS and FileAccess.get_file_as_string(path) == original and FileAccess.get_file_as_string(temporary) == pending_bytes, "save never overwrites interrupted temporary file or committed checkpoint", passed, failed)
	_check(world.load_game(path) == OK and world.session.stash.scrap == 17 and FileAccess.get_file_as_string(temporary) == pending_bytes, "committed checkpoint takes precedence over uncommitted temporary", passed, failed)
	DirAccess.remove_absolute(path)
	var recovered: bool = world.load_game(path) == OK
	_check(recovered and world.session.stash.scrap == 29 and FileAccess.get_file_as_string(path) == pending_bytes and not FileAccess.file_exists(temporary), "valid orphan temporary recovers missing checkpoint without changing bytes", passed, failed)
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)
	if FileAccess.file_exists(temporary):
		DirAccess.remove_absolute(temporary)
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	file.store_string("{\"format\":")
	file.close()
	var before: Dictionary = world.session.to_dict()
	var enemy = world.enemies[0]
	_check(world.load_game(path) == ERR_INVALID_DATA and world.session.to_dict() == before and world.enemies[0] == enemy and not FileAccess.file_exists(path) and FileAccess.get_file_as_string(temporary) == "{\"format\":", "truncated orphan is preserved without mutating live state", passed, failed)
	_write_checkpoint_fixture(temporary, pending)
	file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string("broken primary")
	file.close()
	_check(world.load_game(path) == ERR_INVALID_DATA and world.session.to_dict() == before and FileAccess.get_file_as_string(path) == "broken primary" and FileAccess.get_file_as_string(temporary) == pending_bytes, "corrupt committed checkpoint never silently falls back to uncommitted data", passed, failed)
	DirAccess.remove_absolute(path)
	var future := pending.duplicate(true)
	future.version = 99
	_write_checkpoint_fixture(temporary, future)
	_check(world.load_game(path) == ERR_INVALID_DATA and not FileAccess.file_exists(path) and world.session.to_dict() == before, "future orphan version is not promoted", passed, failed)
	DirAccess.remove_absolute(temporary)
	DirAccess.make_dir_absolute(path)
	_check(world.save_game(path) == ERR_ALREADY_EXISTS and DirAccess.dir_exists_absolute(path) and not FileAccess.file_exists(temporary), "checkpoint save refuses a directory destination before writing temporary data", passed, failed)
	DirAccess.remove_absolute(path)
	world.queue_free()
	await process_frame

func _check_long_run(passed: Array[String], failed: Array[String]) -> void:
	var packed := load("res://cenas/prototipos/survival_prototype.tscn") as PackedScene
	var world = packed.instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 23012
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	await physics_frame
	var path := "res://output/validation/task23-long-run-fixture.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp"):
		_check(false, "long-run test refuses existing fixture", passed, failed)
		world.queue_free()
		return
	world.session.minute = 1430.0
	world.session.stash.food = 24
	world.session.stash.water = 24
	var cycles_ok := true
	var conditions: Dictionary = {}
	var previous_elapsed := 0.0
	for i in range(12):
		world.start_outing()
		for enemy in world.enemies:
			enemy.set_physics_process(false)
		conditions[world.session.condition_index] = true
		world.player.position = Vector3(float(i) - 5, 0, 8)
		world._physics_process(20.0)
		world.player.position = world.BASE + Vector3(0, 0, 0.6)
		world.interact_nearest()
		world.consume("food")
		world.consume("water")
		world.toggle_rest()
		world._physics_process(5.0)
		world.toggle_rest()
		var snapshot: Dictionary = world.session.to_dict()
		var map_snapshot: Dictionary = world.exploration.to_dict()
		var saved: bool = world.save_game(path) == OK
		var loaded: bool = saved and world.load_game(path) == OK
		cycles_ok = cycles_ok and loaded and world.session.to_dict() == snapshot and world.exploration.to_dict() == map_snapshot and world.session.expedition == i + 1 and world.is_home() and not world.finished and world.session.elapsed_minutes > previous_elapsed
		previous_elapsed = world.session.elapsed_minutes
		for enemy in world.enemies:
			enemy.set_physics_process(false)
		await process_frame
	_check(cycles_ok, "twelve outing rest save restore cycles preserve progression and map", passed, failed)
	_check(conditions.size() == 3 and world.session.minute < 1430.0 and previous_elapsed >= 450.0, "long run crosses midnight and all three expedition conditions", passed, failed)
	world.session.health = 0.75
	world.player.health = 1
	world.session.hunger = 0.0
	world._physics_process(0.25)
	_check(not world.finished and world.player.active and world.player.health == 1 and is_equal_approx(world.session.health, 0.55), "positive fractional health survives starvation tick without premature death", passed, failed)
	world.session.health = 0.75
	world.player.health = 1
	world.session.hunger = 0.0
	world._physics_process(1.0)
	_check(world.finished and not world.player.active and world.player.health == 0, "actual zero health triggers ordinary rescue state", passed, failed)
	world.recover_at_home()
	_check(not world.finished and world.player.active and world.player.health == 30 and world.is_home(), "ordinary rescue restores clean shelter state after starvation", passed, failed)
	world.session.health = 0.6
	world.player.health = 1
	var saved: bool = world.save_game(path) == OK
	var loaded: bool = saved and world.load_game(path) == OK
	_check(loaded and is_equal_approx(world.session.health, 0.6) and world.player.health == 1 and world.player.active, "checkpoint preserves living fractional health below one HP", passed, failed)
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)
	world.queue_free()
	await process_frame

func _check_isometric_compatibility(passed: Array[String], failed: Array[String]) -> void:
	var packed := load("res://cenas/prototipos/isometric_3d.tscn") as PackedScene
	var world = packed.instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	await physics_frame
	var enemy = world.enemies[0]
	world.player.position = Vector3(-9, 0, 2.9)
	enemy.position = Vector3(-9, 0, 1.8)
	await physics_frame
	world.player_attack(world.player, Vector2(1, -1))
	_check(enemy.health == 50, "isometric melee cannot strike through a vehicle", passed, failed)
	world.enemy_attack(enemy)
	_check(world.player.health == 100, "isometric infected cannot damage through solid scenery", passed, failed)
	world.player.position = Vector3(0, 0, 8)
	enemy.position = Vector3(5, 0, 8)
	world.player.health = 100
	world.enemy_attack(enemy)
	_check(world.player.health == 100, "isometric distant enemy callback is rejected", passed, failed)
	world.player.health = 10
	enemy.position = Vector3(0.8, 0, 8)
	await physics_frame
	world.player.velocity = Vector3.RIGHT
	world.player.attack_pending = true
	world.player.attack_time = 0.3
	enemy.velocity = Vector3.LEFT
	world.enemy_attack(enemy)
	_check(world.finished and not world.won and world.ending_panel.visible and world.player.health == 0 and world.health_label.text.contains("000"), "isometric fatal hit immediately resolves defeat and updates health HUD", passed, failed)
	_check(not world.player.attack_pending and world.player.attack_time == 0.0 and world.player.velocity == Vector3.ZERO and not enemy.active and enemy.velocity == Vector3.ZERO, "isometric terminal outcome clears pending actions", passed, failed)
	world._finish(true)
	_check(world.finished and not world.won, "isometric first terminal result cannot be replaced", passed, failed)
	var enemy_health: int = enemy.health
	world.attack_cooldown = 0.0
	world.player_attack(world.player, Vector2(1, 1))
	_check(enemy.health == enemy_health, "isometric post-ending attack cannot change enemy health", passed, failed)
	world.queue_free()
	await process_frame
	world = packed.instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for other in world.enemies:
		other.set_physics_process(false)
	world.player.health = 0
	world.player.active = false
	world._physics_process(0.01)
	_check(world.finished and not world.won, "isometric physics catches external fatal damage", passed, failed)
	world.queue_free()
	await process_frame

func _check_ui_work(passed: Array[String], failed: Array[String]) -> void:
	var world := HudProbe.new()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	await physics_frame
	world.notice_time = 0.0
	world.loot_queries = 0
	for i in range(60):
		world._update_hud()
	_check(world.loot_queries == 0, "shelter HUD avoids all 60 unnecessary loot queries", passed, failed)
	world.start_outing()
	world.notice_time = 0.0
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.loot_queries = 0
	world._update_hud()
	_check(world.loot_queries == 0 and world.hint_label.text.contains("[F]"), "shelter entrance prompt bypasses loot queries", passed, failed)
	var old_marker: Vector2 = world.map_panel.player_position
	world.player.position = Vector3(0, 0, 8)
	world._update_hud()
	_check(world.map_panel.player_position == old_marker, "closed map avoids updating its marker", passed, failed)
	world.toggle_map()
	_check(world.map_panel.player_position == Vector2(0, 8), "opening map immediately displays latest player position", passed, failed)
	world.player.position = Vector3(1, 0, 8)
	world._update_hud()
	_check(world.map_panel.player_position == Vector2(1, 8), "open map still tracks actual player position", passed, failed)
	world.toggle_map()
	world.notice_time = 0.0
	world.loot_queries = 0
	for i in range(60):
		world._physics_process(1.0 / 60.0)
	_check(world.loot_queries <= 12, "stationary exploration uses at most twelve prompt queries per second", passed, failed)
	world._add_resource("task23_perf_probe", "food", Vector3(1, 0, 8.5))
	world.interact_nearest()
	_check(world.session.collected.has("task23_perf_probe"), "actual pickup interaction performs fresh query despite prompt sampling", passed, failed)
	world.queue_free()
	await process_frame

func _check_fractional_health(passed: Array[String], failed: Array[String]) -> void:
	var scene := load("res://cenas/prototipos/survival_prototype.tscn") as PackedScene
	if scene == null:
		_check(false, "survival prototype loads", passed, failed)
		return
	var world = scene.instantiate()
	root.add_child(world)
	current_scene = world
	await physics_frame
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var session = world.session
	session.health = 60.75
	world.player.health = 60
	session.hunger = 30.0
	world.consume("food")
	_check(is_equal_approx(session.health, 60.75) and session.hunger == 65.0, "food preserves fractional health", passed, failed)
	session.health = 60.75
	world.consume("medicine")
	_check(is_equal_approx(session.health, 95.75) and world.player.health == 95, "medicine preserves fractional healing and updates actor", passed, failed)
	world.start_outing()
	session.health = 80.75
	world.player.health = 80
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	_check(world.is_home() and is_equal_approx(session.health, 80.75), "returning to shelter preserves fractional health", passed, failed)
	session.health = 80.75
	var path := "res://output/validation/task23-health-fixture.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp"):
		_check(false, "health test refuses existing fixture", passed, failed)
	else:
		var saved: bool = world.save_game(path) == OK
		_check(saved and is_equal_approx(session.health, 80.75), "checkpoint save preserves live fractional health", passed, failed)
		if saved:
			session.health = 40.0
			world.player.health = 40
			_check(world.load_game(path) == OK and is_equal_approx(world.session.health, 80.75) and world.player.health == 80, "checkpoint reload restores precise health and actor display", passed, failed)
			_check(DirAccess.remove_absolute(path) == OK, "health test removes its owned fixture", passed, failed)
	world.player.health = 42
	world.consume("water")
	_check(world.session.health == 42.0, "external integer damage remains authoritative on mismatch", passed, failed)
	_check_checkpoint_guards(world, passed, failed)
	await _check_exploration(world, passed, failed)
	await _check_dynamic_finds(world, passed, failed)
	await _check_infected_perception(world, passed, failed)
	_check_environment(world, passed, failed)
	_check_menu_transitions(world, passed, failed)
	_check_action_transitions(world, passed, failed)
	world.queue_free()
	await process_frame

func _write_checkpoint_fixture(path: String, document: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(document, "", true, true))
	file.close()

func _check_checkpoint_guards(world, passed: Array[String], failed: Array[String]) -> void:
	var path := "res://output/validation/task23-checkpoint-guards.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp") or DirAccess.dir_exists_absolute(path + ".tmp"):
		_check(false, "checkpoint guard test refuses existing fixtures", passed, failed)
		return
	if world.save_game(path) != OK:
		_check(false, "checkpoint guard fixture can be saved", passed, failed)
		return
	var original := FileAccess.get_file_as_string(path)
	var document: Dictionary = JSON.parse_string(original)
	world.magazine = 5
	_check(world.save_game(path) == ERR_INVALID_DATA and FileAccess.get_file_as_string(path) == original, "invalid live magazine cannot overwrite checkpoint", passed, failed)
	world.magazine = int(document.world.magazine)
	_write_checkpoint_fixture(path, document)
	original = FileAccess.get_file_as_string(path)
	world.session.stash.scrap = -1
	_check(world.save_game(path) == ERR_INVALID_DATA and FileAccess.get_file_as_string(path) == original, "invalid live session cannot overwrite checkpoint", passed, failed)
	world.session.stash.scrap = int(document.session.base.state.stash.scrap)
	var future := document.duplicate(true)
	future.version = 99
	_write_checkpoint_fixture(path, future)
	var foreign := FileAccess.get_file_as_string(path)
	_check(world.save_game(path) == ERR_ALREADY_EXISTS and FileAccess.get_file_as_string(path) == foreign, "future checkpoint version is never overwritten", passed, failed)
	var before: Dictionary = world.session.to_dict()
	var first_enemy = world.enemies[0]
	var invalid := document.duplicate(true)
	invalid.world.generated_finds = 4
	_write_checkpoint_fixture(path, invalid)
	_check(world.load_game(path) == ERR_INVALID_DATA and world.session.to_dict() == before and world.enemies[0] == first_enemy, "excess generated loot is rejected before replacing actors", passed, failed)
	invalid = document.duplicate(true)
	invalid.session.base.state.collected.find_99 = true
	_write_checkpoint_fixture(path, invalid)
	_check(world.load_game(path) == ERR_INVALID_DATA and world.session.to_dict() == before, "unspawned find cannot be recorded as collected", passed, failed)
	_write_checkpoint_fixture(path, document)
	var precise := 42.123456789012345
	world.session.health = precise
	world.player.health = int(precise)
	_check(world.save_game(path) == OK and world.load_game(path) == OK and world.session.health == precise, "checkpoint round trip preserves full floating point precision", passed, failed)
	_check(DirAccess.remove_absolute(path) == OK, "checkpoint guard test removes its owned fixture", passed, failed)

func _check_exploration(world, passed: Array[String], failed: Array[String]) -> void:
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	await physics_frame
	for edge in [[Vector3(-16, 0, 12), Vector3(-2, 0, 0)], [Vector3(16, 0, 12), Vector3(2, 0, 0)], [Vector3(16.5, 0, -13), Vector3(0, 0, -2)], [Vector3(16.5, 0, 13), Vector3(0, 0, 4)]]:
		var origin := Transform3D(Basis.IDENTITY, edge[0])
		_check(world.player.test_move(origin, edge[1]), "world boundary blocks escape at " + str(edge[0]), passed, failed)
	# A pickup inside the car footprint must not be collected through its body.
	world._add_resource("task23_probe", "food", Vector3(-9, 0, 1.8))
	var probe: Node3D = world.pickups.back()
	world.player.position = Vector3(-9, 0, 2.9)
	await physics_frame
	_check(world.nearest_loot() != probe, "solid vehicle blocks pickup interaction", passed, failed)
	probe.position = Vector3(-9, 0, 3.4)
	await physics_frame
	_check(world.nearest_loot() == probe, "nearby unobstructed pickup remains accessible", passed, failed)
	world.pickups.erase(probe)
	probe.queue_free()
	world.mouse_aiming = true
	world.toggle_map()
	_check(world.map_open and not world.aim_marker.visible, "map hides combat aim marker", passed, failed)
	world.toggle_map()
	_check(not world.map_open and world.aim_marker.visible, "closing map restores combat aim marker", passed, failed)
	world.player.position = Vector3(11, 0, 1)
	var previous_xp: int = world.session.xp
	world._physics_process(0.01)
	_check(world.exploration.discovered.has("industrial") and world.session.xp > previous_xp, "physical region discovery grants exploration experience", passed, failed)
	var discovered_xp: int = world.session.xp
	world._physics_process(0.01)
	_check(world.session.xp == discovered_xp, "revisiting known terrain does not duplicate discovery experience", passed, failed)
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()

func _find_pickup(world, id: String) -> Node3D:
	for item in world.pickups:
		if item.get_meta("id") == id:
			return item
	return null

func _collect_find(world, id: String) -> bool:
	var item := _find_pickup(world, id)
	if item == null:
		return false
	world.player.position = item.position + Vector3(0, 0, -0.5)
	world.interact_nearest()
	return world.session.collected.has(id)

func _check_dynamic_finds(world, passed: Array[String], failed: Array[String]) -> void:
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	await physics_frame
	var static_count: int = world.pickups.size()
	for i in range(4):
		world._add_new_find()
	_check(world.generated_finds == 3 and world.pickups.size() == static_count + 3, "dynamic finds stop at three outstanding pickups", passed, failed)
	var accessible := _collect_find(world, "find_1") and _collect_find(world, "find_2")
	_check(accessible, "generated clinic and industrial finds are accessible", passed, failed)
	await process_frame
	_check(_find_pickup(world, "find_1") == null and _find_pickup(world, "find_2") == null, "collected dynamic nodes are removed from live pickup registry", passed, failed)
	world._add_new_find()
	_check(world.generated_finds == 3 and _find_pickup(world, "find_3") == null, "next find defers when its deterministic slot overlaps outstanding loot", passed, failed)
	_check(_collect_find(world, "find_0"), "residential dynamic find is accessible", passed, failed)
	if world.generated_finds == 3:
		world._add_new_find()
	_check(world.generated_finds == 4 and _find_pickup(world, "find_3") != null, "blocked find resumes when its slot is clear", passed, failed)
	var all_accessible := true
	for i in range(3, 12):
		if i > 3:
			world._add_new_find()
		all_accessible = _collect_find(world, "find_%d" % i) and all_accessible
		world.session.deposit()
	_check(all_accessible and world.generated_finds == 12, "all nine deterministic positions support collection across repeated cycles", passed, failed)
	await process_frame
	_check(world.pickups.size() == static_count and world.session.collected.has("find_11"), "long-run generated history persists without accumulating pickup nodes", passed, failed)
	world._add_new_find()
	var remaining := _find_pickup(world, "find_12")
	if remaining == null:
		_check(false, "checkpoint has an outstanding generated find", passed, failed)
		world.session.return_home()
		return
	var position_before := remaining.position
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	var path := "res://output/validation/task23-finds-fixture.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp"):
		_check(false, "generated find test refuses existing fixture", passed, failed)
		return
	var restored: bool = world.save_game(path) == OK and world.load_game(path) == OK
	var restored_pickup := _find_pickup(world, "find_12")
	_check(restored and restored_pickup != null and restored_pickup.position == position_before and world.generated_finds == 13 and world.pickups.size() == static_count + 1 and world.session.collected.has("find_11"), "checkpoint restores outstanding find at same position without resurrecting collected nodes", passed, failed)
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)
	for enemy in world.enemies:
		enemy.set_physics_process(false)

func _check_infected_perception(world, passed: Array[String], failed: Array[String]) -> void:
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.session.minute = 12 * 60
	world.session.condition_index = 0
	var enemy = world.find_infected("walker")
	var origin := Vector3(-9, 0, 3.8)
	enemy.position = Vector3(-9, 0, -0.2)
	enemy.alert_state = "idle"
	await physics_frame
	world.emit_noise(origin, 5.0)
	_check(enemy.alert_state == "idle", "solid vehicle attenuates otherwise audible sound", passed, failed)
	world.emit_noise(origin, 12.0)
	_check(enemy.alert_state == "investigate" and enemy.investigation_target == origin, "loud sound remains audible behind solid scenery", passed, failed)
	enemy.position = Vector3(-5, 0, 8)
	origin = Vector3(-1, 0, 8)
	enemy.alert_state = "idle"
	await physics_frame
	world.emit_noise(origin, 5.0)
	_check(enemy.alert_state == "investigate" and enemy.investigation_target == origin, "unobstructed sound retains full effective range", passed, failed)
	enemy.alert_state = "chase"
	var old_target: Vector3 = enemy.investigation_target
	world.emit_noise(origin + Vector3.RIGHT, 12.0)
	_check(enemy.investigation_target == old_target, "sound does not replace a confirmed chase target", passed, failed)
	world.player.position = Vector3(8, 0, 8)
	world.player.immunity = 0.0
	var before: int = world.player.health
	world.enemy_attack(enemy)
	_check(world.player.health == before, "distant infected callback cannot damage survivor", passed, failed)
	world.player.health = before
	world.session.health = float(before)
	world.player.immunity = 0.0
	world.player.position = Vector3(-5, 0, 8)
	enemy.position = Vector3(-4, 0, 8)
	await physics_frame
	world.enemy_attack(enemy)
	_check(world.player.health == before - 12, "nearby active infected retains its normal attack damage", passed, failed)
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	enemy.alert_state = "chase"
	enemy.attack_pending = true
	enemy.attack_time = 0.5
	enemy.confirm_time = 0.4
	enemy.memory_time = 4.0
	enemy.velocity = Vector3.RIGHT
	var enemy_position: Vector3 = enemy.position
	var enemy_health: int = enemy.health
	world.interact_nearest()
	_check(world.is_home() and enemy.alert_state == "idle" and not enemy.attack_pending and enemy.attack_time == 0 and enemy.confirm_time == 0 and enemy.memory_time == 0 and enemy.velocity == Vector3.ZERO, "shelter transition clears pursuit and pending enemy attacks", passed, failed)
	world.emit_noise(enemy.position, 25.0)
	_check(enemy.alert_state == "idle", "shelter cannot emit a stale investigation event", passed, failed)
	world.start_outing()
	_check(enemy.position == enemy_position and enemy.health == enemy_health and not enemy.attack_pending, "next outing preserves infected location and health without stale strike", passed, failed)
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()

func _check_environment(world, passed: Array[String], failed: Array[String]) -> void:
	var rig = world.scene_lighting
	world.session.minute = 720.0
	world.start_outing()
	_check(rig._minute == 720.0 and rig.sun.visible and not rig.moon.visible and world.night_overlay.color.a == 0.0, "daylight matches session immediately on departure", passed, failed)
	world.session.minute = 1080.0
	world._physics_process(0.01)
	_check(rig._minute == 1080.0 and not rig.sun.visible and world.night_overlay.color.a > 0.1, "dusk advances real lights with night awareness", passed, failed)
	world.session.minute = 1140.0
	world._physics_process(0.01)
	_check(rig._minute == 1140.0 and rig.moon.visible, "moon rises after sunset", passed, failed)
	world.session.minute = 0.0
	world._physics_process(0.01)
	_check(rig._minute == 0.0 and not rig.sun.visible and rig.moon.visible, "midnight uses actual moon lighting", passed, failed)
	world.player.health = 60
	world.damage_flash()
	_check(world.damage_overlay.color.a > 0.0, "damage feedback appears immediately without waiting for physics", passed, failed)
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	_check(world.is_home() and world.night_overlay.color.a == 0.0 and rig._minute == 0.0, "shelter removes danger tint immediately while keeping night lighting", passed, failed)
	world.start_outing()
	_check(world.night_overlay.color.a > 0.1, "night departure restores danger tint immediately", passed, failed)
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	world.session.minute = 359.5
	world.toggle_rest()
	world._physics_process(1.0)
	_check(rig._minute == 361.0 and not rig.moon.visible and world.night_overlay.color.a == 0.0, "shelter rest advances dawn lighting without danger tint", passed, failed)
	world.session.minute = 420.0
	world._physics_process(0.01)
	_check(rig.sun.visible and world.night_overlay.color.a == 0.0, "sun rises after dawn in shelter", passed, failed)
	world.toggle_rest()
	world.session.minute = 720.0
	world._update_hud()
	var saved_angle: Vector3 = rig.sun.rotation_degrees
	world.session.minute = 720.2
	world._update_hud()
	_check(rig._minute == 720.0 and rig.sun.rotation_degrees == saved_angle, "sub-minute changes avoid redundant sky updates", passed, failed)
	var path := "res://output/validation/task23-light-fixture.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp"):
		_check(false, "lighting test refuses existing fixture", passed, failed)
		return
	world.session.minute = 60.0
	var saved: bool = world.save_game(path) == OK
	world.session.minute = 720.0
	world._update_hud()
	_check(saved and world.load_game(path) == OK and rig._minute == 60.0 and rig.moon.visible and not rig.sun.visible, "checkpoint immediately restores saved sky and light phase", passed, failed)
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)

func _check_menu_transitions(world, passed: Array[String], failed: Array[String]) -> void:
	world.session.stash.scrap = 12
	world.session.melee_durability = 50.0
	world.session.handling_level = 0
	world.session.resting = false
	world.toggle_skills()
	var before: Dictionary = world.session.to_dict()
	world.toggle_rest()
	world.repair("melee")
	world.upgrade()
	_check(world.session.to_dict() == before, "skills overlay blocks hidden shelter callbacks", passed, failed)
	world.toggle_skills()
	world.session.resting = false
	world.start_outing()
	world.mouse_aiming = true
	world._update_hud()
	var escape := InputEventKey.new()
	escape.keycode = KEY_ESCAPE
	escape.pressed = true
	world._unhandled_input(escape)
	_check(world.paused and world.hud.pause_panel.visible and not world.aim_marker.visible, "pause immediately hides aim and presents pause menu", passed, failed)
	var minute: float = world.session.minute
	world._physics_process(1.0)
	_check(world.session.minute == minute, "pause freezes simulation clock", passed, failed)
	world._unhandled_input(escape)
	_check(not world.paused and world.aim_marker.visible, "unpause immediately restores aim", passed, failed)
	world.melee.mode = "struggle"
	world.toggle_skills()
	_check(not world.skills_open and world.melee.mode == "struggle", "skills cannot interrupt active struggle", passed, failed)
	if world.skills_open:
		world.toggle_skills()
	world.melee.mode = "finish"
	world.toggle_map()
	_check(not world.map_open and world.melee.mode == "finish", "map cannot cancel committed contextual attack", passed, failed)
	if world.map_open:
		world.toggle_map()
	world.melee.reset()
	world.toggle_map()
	world.toggle_skills()
	_check(world.skills_open and not world.map_open and not world.map_panel.visible, "skills replaces map without overlapping overlays", passed, failed)
	world._unhandled_input(escape)
	_check(not world.skills_open and not world.paused and not world.map_open, "escape closes skills without opening pause", passed, failed)
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	world.finished = true
	world._unhandled_input(escape)
	_check(not world.paused, "ended expedition cannot open a conflicting pause overlay", passed, failed)
	world.paused = false
	world.finished = false
	world._update_hud()

func _check_action_transitions(world, passed: Array[String], failed: Array[String]) -> void:
	var session = world.session
	var initial_expedition: int = session.expedition
	world.toggle_skills()
	world.start_outing()
	_check(world.is_home() and session.expedition == initial_expedition, "skills overlay blocks departure", passed, failed)
	world.toggle_skills()
	# Restore a known shelter state even when testing the pre-fix implementation.
	if not world.is_home():
		session.return_home()
	world.start_outing()
	world.magazine = 0
	world.stamina = 100.0
	world.request_dodge()
	world.begin_reload()
	_check(world.dodge_remaining > 0 and world.reload_remaining == 0, "dodge excludes a simultaneous reload", passed, failed)
	world.dodge_remaining = 0.0
	world.reload_remaining = 0.0
	world.begin_reload()
	var carried: int = session.inventory.ammo
	world.request_dodge()
	_check(world.reload_remaining == 0 and world.dodge_remaining > 0 and session.inventory.ammo == carried and world.magazine == 0, "dodge interrupts reload without consuming reserve ammo", passed, failed)
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.player.velocity = Vector3.RIGHT
	world.player.attack_pending = true
	world.player.attack_time = 0.3
	world.player.stun_time = 0.2
	world.player.sprinting = true
	world.shot_cooldown = 0.3
	world.interact_nearest()
	_check(world.is_home() and world.dodge_remaining == 0 and world.dodge_direction == Vector3.ZERO and world.player.velocity == Vector3.ZERO and not world.player.attack_pending and world.player.attack_time == 0 and world.player.stun_time == 0 and not world.player.sprinting and world.shot_cooldown == 0, "shelter transition clears transient movement and combat", passed, failed)
	world.start_outing()
	var departure_position: Vector3 = world.player.position
	world.recover_at_home()
	_check(not world.is_home() and world.player.position == departure_position, "recovery cannot teleport a living survivor during an outing", passed, failed)
	world.player.immunity = 0.0
	world.player.health = 60
	world.session.health = 60.0
	world.magazine = 1
	world.player.stun_time = 0.0
	world.shot_cooldown = 0.0
	world.shoot()
	world.player.velocity = Vector3.RIGHT
	world.player.take_damage(1000)
	_check(world.finished and not world.player.active and world.player.health == 0 and world.player.velocity == Vector3.ZERO and world.shot_cooldown == 0 and not is_instance_valid(world.tracer), "death clears movement cooldown and shot tracer", passed, failed)
	var rescued_health: float = session.health
	session.health = rescued_health - 1.0
	world.player_died()
	_check(session.health == rescued_health - 1.0, "duplicate death event cannot reset rescue health", passed, failed)
	world.recover_at_home()
	_check(world.is_home() and not world.finished and world.player.active and world.player.health == int(session.health) and world.player.immunity == 0 and world.player.stun_time == 0 and not world.ending_panel.visible, "recovery restores shelter with clean combat state", passed, failed)
	session.permadead = true
	session.health = 0.0
	world.player.attack_pending = true
	world.player.velocity = Vector3.RIGHT
	world.permanent_end()
	world.recover_at_home()
	_check(world.finished and not world.player.active and world.player.health == 0 and not world.player.attack_pending and world.player.velocity == Vector3.ZERO and world.ending_panel.visible, "permanent death clears pending actions and cannot recover", passed, failed)
