extends Node2D

const PLAYER_SCRIPT = preload("res://codigo/jogador/player.gd")
const ENEMY_SCRIPT = preload("res://codigo/inimigos/enemy.gd")
const PICKUP_SCRIPT = preload("res://codigo/combate/pickup.gd")
const SHELTER_SCRIPT = preload("res://codigo/mundo/shelter.gd")
const HUD_SCRIPT = preload("res://codigo/interface/hud.gd")

const SUPPLIES_REQUIRED := 3
const INTERACTION_RANGE := 64.0
# Match the compact enemy's circular collision shape.
const ENEMY_RADIUS := 13.0
const CORNER_MARGIN := 2.0
const NAV_CELL_SIZE := 128.0
const NAV_INDEX_MIN_OBSTACLES := 16
const NAV_MAX_CELL_VISITS := 1024
const NAV_REGION_CACHE_LIMIT := 256
const NAV_REGION_CACHE_MAX_CANDIDATES := 128
const NAV_LAZY_MIN_OBSTACLES := 32
const NAV_VISIBILITY_CACHE_LIMIT := 65536
const NAV_GOAL_CACHE_LIMIT := 8
const NAV_ORIGIN_CACHE_LIMIT := 32
const NAV_ORIGIN_CACHE_MAX_VERTICES := 4096
const NAV_SEARCHES_PER_FRAME := 4
const NAV_MIN_SEARCHES_PER_FRAME := 2
const NAV_WORK_BUDGET := 24000
const NAV_BUDGET_MIN_ENEMIES := 8

# Only this prototype changes pursuit; the shared enemy script stays untouched.
class CompactEnemy extends "res://codigo/inimigos/enemy.gd":
	var replan_time := 0.0
	var waypoint := Vector2.ZERO
	var planned_target := Vector2.ZERO
	var planned_origin := Vector2.ZERO
	var planned_revision := -1
	var has_waypoint := false
	var passing_side := 0.0
	var passing_blocker: CharacterBody2D
	var passing_goal := Vector2.ZERO
	var crowd_wait_time := 0.0
	var crowd_blocker: CharacterBody2D
	var crowd_blocker_position := Vector2.ZERO
	var crowd_wait_origin := Vector2.ZERO
	var crowd_wait_direction := Vector2.ZERO
	var crowd_wait_revision := -1
	var pursuit_collision := KinematicCollision2D.new()
	const IDLE_VISUAL_INTERVAL := 6
	var idle_phase := 0
	var idle_elapsed := 0.0
	var distant_idle := false
	const CLEARANCE_CACHE_MARGIN := 8.0
	var clearance_revision := -1
	var clearance_from := Vector2.ZERO
	var clearance_to := Vector2.ZERO

	func _ready() -> void:
		super._ready()
		collision_mask |= 2

	func _advance_pursuit(offset: Vector2, delta: float) -> void:
		var direction := offset.normalized()
		var speed := minf(WALK_SPEED, offset.length() / maxf(delta, 0.001))
		var lookahead := minf(10.0, offset.length())
		var world = get_parent()
		# A packed queue need not test every possible sidestep each frame.
		# Retry immediately if the blocker moves or disappears, the desired
		# direction changes, or scenery changes; otherwise retry in 150 ms.
		if crowd_wait_time > 0.0 and is_instance_valid(crowd_blocker) and not crowd_blocker.is_queued_for_deletion():
			if crowd_wait_revision == int(world.navigation_revision) and crowd_blocker.global_position.distance_squared_to(crowd_blocker_position) <= 0.25 and global_position.distance_squared_to(crowd_wait_origin) <= 0.25 and direction.dot(crowd_wait_direction) > 0.995:
				velocity = Vector2.ZERO
				return
		crowd_wait_time = 0.0
		crowd_blocker = null
		# Finish a chosen pass before steering back toward the target. Otherwise
		# a follower can oscillate between two stationary attackers.
		if is_instance_valid(passing_blocker) and not passing_blocker.is_queued_for_deletion():
			var pass_offset := passing_goal - global_position
			if pass_offset.length() > 2.0 and not test_move(global_transform, pass_offset.normalized() * minf(10.0, pass_offset.length())):
				velocity = pass_offset.normalized() * minf(WALK_SPEED, pass_offset.length() / maxf(delta, 0.001))
				move_and_slide()
				return
		passing_blocker = null
		if test_move(global_transform, direction * lookahead, pursuit_collision):
			var collider := pursuit_collision.get_collider()
			if collider is CharacterBody2D and collider.collision_layer & 2 != 0:
				# Pass a blocking infected on a consistent side. If neither
				# side fits, queue behind it rather than pushing the group.
				var sides := [1.0, -1.0] if passing_side >= 0.0 else [-1.0, 1.0]
				for side: float in sides:
					# Try a committed tangent around the current blocker first.
					var radial: Vector2 = global_position - collider.global_position
					var tangent := radial.normalized().rotated(-side * PI * 0.5)
					var pass_offset := tangent * 22.0 + radial.normalized() * 4.0
					if not test_move(global_transform, pass_offset):
						passing_side = side
						passing_blocker = collider
						passing_goal = global_position + pass_offset
						velocity = pass_offset.normalized() * speed
						move_and_slide()
						return
				for side: float in sides:
					for degrees: float in [35.0, 65.0, 90.0]:
						var candidate := direction.rotated(deg_to_rad(degrees) * side)
						if not test_move(global_transform, candidate * lookahead):
							passing_side = side
							velocity = candidate * speed
							move_and_slide()
							return
				# Close the remaining gap with a short safe step.
				if test_move(global_transform, direction * speed * delta):
					crowd_wait_time = 0.15
					crowd_blocker = collider
					crowd_blocker_position = collider.global_position
					crowd_wait_origin = global_position
					crowd_wait_direction = direction
					crowd_wait_revision = world.navigation_revision
					velocity = Vector2.ZERO
					return
		velocity = direction * speed
		move_and_slide()

	func _pursuit_segment_clear(from: Vector2, to: Vector2) -> bool:
		var world = get_parent()
		var local_from: Vector2 = world.to_local(from)
		var local_to: Vector2 = world.to_local(to)
		# A certified segment has an extra empty margin. If both endpoints
		# remain within that margin, every point on the new segment does too.
		# Never cache a blocked or merely tangent path.
		if clearance_revision == int(world.navigation_revision) and local_from.distance_squared_to(clearance_from) <= CLEARANCE_CACHE_MARGIN * CLEARANCE_CACHE_MARGIN and local_to.distance_squared_to(clearance_to) <= CLEARANCE_CACHE_MARGIN * CLEARANCE_CACHE_MARGIN:
			return true
		clearance_revision = -1
		var state: int = world._navigation_clearance_state(local_from, local_to, CLEARANCE_CACHE_MARGIN)
		if state == 2:
			clearance_revision = world.navigation_revision
			clearance_from = local_from
			clearance_to = local_to
		return state != 0

	func _update_distant_idle(delta: float) -> void:
		# Perception and cooldown remain exact each physics step. Only the
		# cosmetic update is batched; no pursuit/formation work is performed.
		if not distant_idle:
			distant_idle = true
			has_waypoint = false
			planned_revision = -1
			replan_time = 0.0
			passing_blocker = null
			crowd_wait_time = 0.0
			crowd_blocker = null
		velocity = Vector2.ZERO
		attack_timer = maxf(0.0, attack_timer - delta)
		idle_elapsed += delta
		if Engine.get_physics_frames() % IDLE_VISUAL_INTERVAL == idle_phase:
			wobble += idle_elapsed * 4.0
			idle_elapsed = 0.0
			queue_redraw()

	func _physics_process(delta: float) -> void:
		if is_dead or not is_instance_valid(target):
			get_parent()._cancel_navigation_search(self)
			velocity = Vector2.ZERO
			return
		var goal := target.global_position
		var distance_squared := global_position.distance_squared_to(goal)
		if distance_squared > NOTICE_RANGE * NOTICE_RANGE:
			get_parent()._cancel_navigation_search(self)
			_update_distant_idle(delta)
			return
		if distant_idle:
			distant_idle = false
			wobble += idle_elapsed * 4.0
			idle_elapsed = 0.0
		crowd_wait_time = maxf(0.0, crowd_wait_time - delta)
		var world = get_parent()
		var distance := sqrt(distance_squared)
		if distance <= STRIKE_RANGE and world._clear_scenery_path(global_position, goal):
			world._cancel_navigation_search(self)
			has_waypoint = false
			planned_revision = -1
			replan_time = 0.0
			passing_blocker = null
			crowd_wait_time = 0.0
			crowd_blocker = null
			velocity = Vector2.ZERO
			super._physics_process(delta)
			return
		# Dense crowds in open space can use stable, separated approach slots.
		# Attack eligibility and perception still use the actual player.
		var slot: Variant = world._open_horde_goal(self, goal)
		if slot is Vector2:
			goal = slot
			if global_position.distance_to(goal) <= 1.0:
				world._cancel_navigation_search(self)
				attack_timer = maxf(0.0, attack_timer - delta)
				wobble += delta * 4.0
				velocity = Vector2.ZERO
				passing_blocker = null
				crowd_blocker = null
				crowd_wait_time = 0.0
				has_waypoint = false
				planned_revision = -1
				queue_redraw()
				return
		if (slot is Vector2 or distance > STRIKE_RANGE) and _pursuit_segment_clear(global_position, goal):
			world._cancel_navigation_search(self)
			has_waypoint = false
			planned_revision = -1
			replan_time = 0.0
			attack_timer = maxf(0.0, attack_timer - delta)
			wobble += delta * 4.0
			_advance_pursuit(goal - global_position, delta)
			queue_redraw()
			return
		attack_timer = maxf(0.0, attack_timer - delta)
		wobble += delta * 4.0
		replan_time -= delta
		# Keep valid corners until reached; searching every quarter second
		# can switch between equal-cost detours and wastes work for static goals.
		var target_shift := planned_target.distance_to(goal)
		var refresh := planned_revision != int(world.navigation_revision)
		if has_waypoint:
			refresh = refresh or global_position.distance_to(waypoint) <= 0.05 or not world._navigation_segment_clear(global_position, waypoint)
			refresh = refresh or (target_shift > 16.0 and replan_time <= 0.0)
		else:
			# A failed search remains valid until geometry or either endpoint changes.
			refresh = refresh or (replan_time <= 0.0 and (target_shift > 0.5 or planned_origin.distance_to(global_position) > 0.5))
			# A previously deferred corner arrival must not restart the cooldown.
			refresh = refresh or world.navigation_search_queue.has(get_instance_id())
		if refresh:
			if world._claim_navigation_search(self):
				var next_point: Variant = world._perform_navigation_search(global_position, goal)
				has_waypoint = next_point is Vector2 and global_position.distance_to(next_point) > 0.05
				if has_waypoint:
					waypoint = next_point
				planned_target = goal
				planned_origin = global_position
				planned_revision = world.navigation_revision
				replan_time = 0.25
			elif has_waypoint and (global_position.distance_to(waypoint) <= 0.05 or not world._navigation_segment_clear(global_position, waypoint)):
				# Pending work may retain a safe corner, never a blocked edge.
				has_waypoint = false
		else:
			world._cancel_navigation_search(self)
		velocity = Vector2.ZERO
		if has_waypoint:
			var offset := waypoint - global_position
			if offset.length() > 0.01:
				_advance_pursuit(offset, delta)
		queue_redraw()

var navigation_obstacles: Array[Rect2] = []
var navigation_cells: Dictionary = {}
var navigation_region_cache: Dictionary = {}
var navigation_large_obstacles: Array[int] = []
var navigation_graph := AStar2D.new()
var navigation_points := PackedVector2Array()
var navigation_workspace: NavigationWorkspace
var navigation_visibility: Dictionary = {}
var navigation_goal_visibility: Dictionary = {}
var navigation_origin_visibility: Dictionary = {}
var navigation_search_queue: Array[int] = []
var navigation_search_frame := -1
var navigation_searches_this_frame := 0
var navigation_work_this_frame := 0
var navigation_measuring_search := false
var navigation_dirty := true
var navigation_revision := 0
var horde_slots: Dictionary = {}
var horde_slot_origin := Vector2(INF, INF)
var horde_slot_revision := -1
var horde_slot_count := -1
var horde_next_scan_frame := 0

var player: CharacterBody2D
var shelter: Node2D
var hud: Control
var pickups: Array[Node2D] = []
var enemies: Array[CharacterBody2D] = []
var finished := false

func _ready() -> void:
	_build_ground()
	_build_obstacles()
	_build_shelter()
	_build_player()
	_build_pickups()
	_build_enemies()
	_build_hud()
	_update_hud()

func _process(_delta: float) -> void:
	if finished:
		if Input.is_action_just_pressed("restart"):
			get_tree().reload_current_scene()
		return
	if Input.is_action_just_pressed("interact"):
		interact_nearest()
	_update_hud()

func _unhandled_input(event: InputEvent) -> void:
	if finished and event.is_action_pressed("restart"):
		get_tree().reload_current_scene()

func _draw() -> void:
	draw_rect(Rect2(-1100, -850, 2200, 1700), Color("#283a30"), true)
	# Worn footpaths connect the camp to nearby scavenging spots.
	var road := PackedVector2Array([Vector2(-760, 180), Vector2(-480, 120), Vector2(-220, 42), Vector2(0, 0), Vector2(230, -70), Vector2(500, -130), Vector2(760, -180)])
	draw_polyline(road, Color("#695c43"), 94.0, true)
	draw_polyline(road, Color("#887753"), 76.0, true)
	var side_path := PackedVector2Array([Vector2(-60, 0), Vector2(-120, -180), Vector2(-250, -370), Vector2(-310, -650)])
	draw_polyline(side_path, Color("#695c43"), 70.0, true)
	draw_polyline(side_path, Color("#887753"), 56.0, true)
	for i in range(100):
		var x := float((i * 193) % 1900) - 950.0
		var y := float((i * 317) % 1450) - 725.0
		var radius := 2.0 + float(i % 4)
		draw_circle(Vector2(x, y), radius, Color(0.74, 0.70, 0.52, 0.10))
	draw_rect(Rect2(-760, -700, 1520, 1400), Color("#92a177"), false, 3.0)

func _build_ground() -> void:
	queue_redraw()

func _build_obstacles() -> void:
	_add_obstacle(Vector2(205, -12), Vector2(150, 108), Color("#625548"))
	_add_obstacle(Vector2(420, 175), Vector2(112, 86), Color("#5b5947"))
	_add_obstacle(Vector2(-375, 255), Vector2(132, 94), Color("#655344"))
	_add_obstacle(Vector2(-470, -330), Vector2(180, 112), Color("#5a5848"))
	_add_obstacle(Vector2(580, -410), Vector2(92, 150), Color("#625548"))
	_add_obstacle(Vector2(0, -500), Vector2(280, 70), Color("#53634e"))
	_add_obstacle(Vector2(0, 500), Vector2(280, 70), Color("#53634e"))
	_add_obstacle(Vector2(-700, 0), Vector2(70, 1400), Color("#53634e"))
	_add_obstacle(Vector2(700, 0), Vector2(70, 1400), Color("#53634e"))

func _add_obstacle(at: Vector2, dimensions: Vector2, color: Color) -> void:
	var envelope := Rect2(at - dimensions * 0.5, dimensions).grow(ENEMY_RADIUS)
	navigation_obstacles.append(envelope)
	_index_navigation_obstacle(navigation_obstacles.size() - 1, envelope)
	navigation_dirty = true
	navigation_revision += 1
	var body := StaticBody2D.new()
	body.position = at
	body.collision_layer = 1
	body.collision_mask = 0
	var shape := RectangleShape2D.new()
	shape.size = dimensions
	var collision := CollisionShape2D.new()
	collision.shape = shape
	body.add_child(collision)
	var polygon := Polygon2D.new()
	polygon.polygon = PackedVector2Array([Vector2(-dimensions.x/2, -dimensions.y/2), Vector2(dimensions.x/2, -dimensions.y/2), Vector2(dimensions.x/2, dimensions.y/2), Vector2(-dimensions.x/2, dimensions.y/2)])
	polygon.color = color
	body.add_child(polygon)
	var trim := Polygon2D.new()
	trim.polygon = PackedVector2Array([Vector2(-dimensions.x/2 + 7, -dimensions.y/2 + 7), Vector2(dimensions.x/2 - 7, -dimensions.y/2 + 7), Vector2(dimensions.x/2 - 7, -dimensions.y/2 + 12), Vector2(-dimensions.x/2 + 7, -dimensions.y/2 + 12)])
	trim.color = Color("#ad936c")
	body.add_child(trim)
	add_child(body)

func _build_shelter() -> void:
	shelter = SHELTER_SCRIPT.new()
	shelter.position = Vector2.ZERO
	shelter.activated.connect(_on_shelter_activated)
	add_child(shelter)

func _build_player() -> void:
	player = PLAYER_SCRIPT.new()
	player.name = "Survivor"
	player.position = Vector2(0, 64)
	player.health_changed.connect(_on_health_changed)
	player.attack_requested.connect(_on_attack_requested)
	player.defeated.connect(_on_player_defeated)
	add_child(player)

func _build_pickups() -> void:
	_add_pickup("Enlatado", Color("#d7ae65"), Vector2(255, -165))
	_add_pickup("Remédio", Color("#84aaa0"), Vector2(-285, -230))
	_add_pickup("Sucata", Color("#bc8767"), Vector2(345, 315))
	_add_pickup("Água", Color("#8db5bb"), Vector2(-485, 350))

func _add_pickup(label: String, tint: Color, at: Vector2) -> void:
	var pickup: Node2D = PICKUP_SCRIPT.new()
	pickup.resource_name = label
	pickup.tint = tint
	pickup.position = at
	pickup.collected.connect(_on_pickup_collected)
	pickups.append(pickup)
	add_child(pickup)

func _build_enemies() -> void:
	_add_enemy(Vector2(110, -205))
	_add_enemy(Vector2(-350, 70))

func _add_enemy(at: Vector2) -> void:
	var enemy := CompactEnemy.new()
	# Alternate the preferred passing side so followers don't all crowd
	# the same flank. The collision probes can still choose the other side.
	enemy.passing_side = 1.0 if enemies.size() % 2 == 0 else -1.0
	enemy.idle_phase = enemies.size() % CompactEnemy.IDLE_VISUAL_INTERVAL
	enemy.position = at
	enemy.target = player
	enemy.attacked_player.connect(_on_enemy_attack)
	enemy.removed.connect(_on_enemy_removed)
	enemies.append(enemy)
	horde_slot_count = -1
	add_child(enemy)

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 10
	add_child(layer)
	hud = HUD_SCRIPT.new()
	layer.add_child(hud)

func _update_hud() -> void:
	if not is_instance_valid(hud) or not is_instance_valid(player):
		return
	var hint := ""
	if not finished:
		var nearest: Node2D = _nearest_interactable()
		if is_instance_valid(nearest):
			hint = nearest.interaction_hint()
	hud.objective = "Volte ao abrigo" if player.supplies >= SUPPLIES_REQUIRED else "Encontre %d suprimentos e volte ao abrigo." % (SUPPLIES_REQUIRED - player.supplies)
	hud.set_state(player.health, player.supplies, hint)

# Solid scenery shares layer 1 with the player. Ignore the player itself;
# enemies (layer 2) should not prevent interacting with nearby loot.
func _clear_scenery_path(from: Vector2, to: Vector2) -> bool:
	if from.is_equal_approx(to):
		return true
	var query := PhysicsRayQueryParameters2D.create(from, to, 1, [player.get_rid()])
	query.hit_from_inside = true
	return get_world_2d().direct_space_state.intersect_ray(query).is_empty()

# Slab intersection is the broad phase for the circular body's swept path.
func _segment_hits_rect(from: Vector2, to: Vector2, rect: Rect2) -> bool:
	var enter := 0.0
	var leave := 1.0
	var offset := to - from
	var low := rect.position
	var high := rect.end
	# Keep the same inclusive slab arithmetic, without dynamic axis
	# indexing or repeated Rect2 property evaluation in the hot loop.
	if is_zero_approx(offset.x):
		if from.x < low.x or from.x > high.x:
			return false
	else:
		var a: float = (low.x - from.x) / offset.x
		var b: float = (high.x - from.x) / offset.x
		enter = maxf(enter, minf(a, b))
		leave = minf(leave, maxf(a, b))
		if enter > leave:
			return false
	if is_zero_approx(offset.y):
		return from.y >= low.y and from.y <= high.y
	var a: float = (low.y - from.y) / offset.y
	var b: float = (high.y - from.y) / offset.y
	return maxf(enter, minf(a, b)) <= minf(leave, maxf(a, b))

# An expanded rectangle is a cheap broad phase, not the actual collision
# envelope: the corners of a circle's Minkowski sum are rounded.
func _swept_circle_hits_rect(from: Vector2, to: Vector2, envelope: Rect2) -> bool:
	if not _segment_hits_rect(from, to, envelope):
		return false
	var rect := envelope.grow(-ENEMY_RADIUS)
	if _segment_hits_rect(from, to, rect):
		return true
	var radius_squared := ENEMY_RADIUS * ENEMY_RADIUS
	# If the centerline misses the rectangle, the nearest pair includes
	# either a path endpoint or one of the rectangle's four vertices.
	var low := rect.position
	var high := rect.end
	if from.distance_squared_to(from.clamp(low, high)) <= radius_squared:
		return true
	if to.distance_squared_to(to.clamp(low, high)) <= radius_squared:
		return true
	# Retain Godot's exact projection and approximate-zero behavior;
	# avoid building two temporary arrays on every narrow-phase check.
	var stationary := from.is_equal_approx(to)
	return _corner_hits_segment(low, from, to, stationary, radius_squared) or _corner_hits_segment(Vector2(high.x, low.y), from, to, stationary, radius_squared) or _corner_hits_segment(high, from, to, stationary, radius_squared) or _corner_hits_segment(Vector2(low.x, high.y), from, to, stationary, radius_squared)

func _corner_hits_segment(corner: Vector2, from: Vector2, to: Vector2, stationary: bool, radius_squared: float) -> bool:
	var nearest := from if stationary else Geometry2D.get_closest_point_to_segment(corner, from, to)
	return corner.distance_squared_to(nearest) <= radius_squared

func _navigation_cell(point: Vector2) -> Vector2i:
	return Vector2i(floori(point.x / NAV_CELL_SIZE), floori(point.y / NAV_CELL_SIZE))

func _index_navigation_obstacle(id: int, rect: Rect2) -> void:
	# Candidate lists depend on every registered obstacle, including large walls.
	navigation_region_cache.clear()
	navigation_origin_visibility.clear()
	var first := _navigation_cell(rect.position)
	var last := _navigation_cell(rect.end)
	# Large walls remain in a small global list rather than flooding cells.
	if float(last.x - first.x + 1) * float(last.y - first.y + 1) > NAV_MAX_CELL_VISITS:
		navigation_large_obstacles.append(id)
		return
	for y in range(first.y, last.y + 1):
		for x in range(first.x, last.x + 1):
			var cell := Vector2i(x, y)
			if not navigation_cells.has(cell):
				navigation_cells[cell] = []
			navigation_cells[cell].append(id)

func _navigation_candidates(from: Vector2, to: Vector2, margin: float = 0.0) -> Array[Rect2]:
	# Small maps and very long queries retain the simple exhaustive path.
	if navigation_obstacles.size() < NAV_INDEX_MIN_OBSTACLES:
		return navigation_obstacles
	var padding := Vector2.ONE * maxf(margin, 0.0)
	var first := _navigation_cell(from.min(to) - padding)
	var last := _navigation_cell(from.max(to) + padding)
	var visits := float(last.x - first.x + 1) * float(last.y - first.y + 1)
	if visits > NAV_MAX_CELL_VISITS or visits >= navigation_obstacles.size():
		return navigation_obstacles
	# Identical inclusive cell bounds imply identical ordered candidates.
	# This cache stores only broad-phase lists, never collision decisions.
	var region := Vector4i(first.x, first.y, last.x, last.y)
	if navigation_region_cache.has(region):
		return navigation_region_cache[region]
	var seen: Dictionary = {}
	for id in navigation_large_obstacles:
		seen[id] = true
	for y in range(first.y, last.y + 1):
		for x in range(first.x, last.x + 1):
			for id in navigation_cells.get(Vector2i(x, y), []):
				seen[id] = true
	# Preserve registration order, including equal-distance goal choices.
	var ids := seen.keys()
	ids.sort()
	var candidates: Array[Rect2] = []
	for id in ids:
		candidates.append(navigation_obstacles[id])
	if candidates.size() <= NAV_REGION_CACHE_MAX_CANDIDATES:
		if navigation_region_cache.size() >= NAV_REGION_CACHE_LIMIT:
			navigation_region_cache.erase(navigation_region_cache.keys()[0])
		# All callers treat this candidate list as read-only.
		navigation_region_cache[region] = candidates
	return candidates

func _local_navigation_clear(from: Vector2, to: Vector2) -> bool:
	var candidates := _navigation_candidates(from, to)
	if navigation_measuring_search:
		# Charge the broad-phase candidate set conservatively, including
		# candidates skipped by early termination of the exact check.
		navigation_work_this_frame += 1 + candidates.size()
	for rect in candidates:
		if _swept_circle_hits_rect(from, to, rect):
			return false
	return true

func _navigation_segment_clear(from: Vector2, to: Vector2) -> bool:
	return _local_navigation_clear(to_local(from), to_local(to))

# 0: blocked; 1: exact clear; 2: clear with a conservative extra margin.
# A miss against the expanded rectangle proves both exact clearance and
# a bounded neighborhood of safe endpoint changes in a single broad phase.
func _navigation_clearance_state(from: Vector2, to: Vector2, margin: float) -> int:
	var certified := true
	for rect in _navigation_candidates(from, to, margin):
		if _segment_hits_rect(from, to, rect.grow(margin)):
			certified = false
			if _swept_circle_hits_rect(from, to, rect):
				return 0
	return 2 if certified else 1

# FIFO admission spreads expensive detour searches across physics frames.
# Only searches actually requested by active actors consume the budget.
func _claim_navigation_search(enemy: CharacterBody2D) -> bool:
	if not _use_lazy_navigation_graph() or enemies.size() < NAV_BUDGET_MIN_ENEMIES:
		_cancel_navigation_search(enemy)
		return true
	var frame := Engine.get_physics_frames()
	if navigation_search_frame != frame:
		navigation_search_frame = frame
		navigation_searches_this_frame = 0
		navigation_work_this_frame = 0
		for i in range(navigation_search_queue.size() - 1, -1, -1):
			var actor := instance_from_id(navigation_search_queue[i]) as CharacterBody2D if is_instance_id_valid(navigation_search_queue[i]) else null
			if not is_instance_valid(actor) or actor.is_queued_for_deletion() or actor.get_parent() != self or not actor.is_physics_processing():
				navigation_search_queue.remove_at(i)
	var id := enemy.get_instance_id()
	if not navigation_search_queue.has(id):
		navigation_search_queue.append(id)
	# Reserve the remaining slots for the oldest waiting requests, but
	# allow those actors to arrive in any callback order within the frame.
	# A strict head-only check can serialize the queue when priorities change.
	var remaining := _navigation_search_limit() - navigation_searches_this_frame
	var index := navigation_search_queue.find(id)
	if index >= remaining:
		return false
	navigation_search_queue.remove_at(index)
	navigation_searches_this_frame += 1
	return true

# Deterministic work proxy, not elapsed CPU time. Keep a minimum of two
# admissions per busy frame so expensive searches cannot halt the queue.
func _navigation_search_limit() -> int:
	return NAV_MIN_SEARCHES_PER_FRAME if navigation_work_this_frame >= NAV_WORK_BUDGET else NAV_SEARCHES_PER_FRAME

func _perform_navigation_search(from: Vector2, to: Vector2) -> Variant:
	navigation_measuring_search = navigation_search_frame == Engine.get_physics_frames() and _use_lazy_navigation_graph() and enemies.size() >= NAV_BUDGET_MIN_ENEMIES
	var result: Variant = _next_detour_waypoint(from, to)
	navigation_measuring_search = false
	return result

func _cancel_navigation_search(enemy: CharacterBody2D) -> void:
	if not navigation_search_queue.is_empty():
		navigation_search_queue.erase(enemy.get_instance_id())

func _use_lazy_navigation_graph() -> bool:
	return navigation_obstacles.size() >= NAV_LAZY_MIN_OBSTACLES

func _rebuild_navigation_graph() -> void:
	navigation_graph.clear()
	navigation_points.clear()
	navigation_visibility.clear()
	navigation_goal_visibility.clear()
	navigation_origin_visibility.clear()
	for rect in navigation_obstacles:
		var corners := rect.grow(CORNER_MARGIN)
		for point in [corners.position, Vector2(corners.end.x, corners.position.y), corners.end, Vector2(corners.position.x, corners.end.y)]:
			if _local_navigation_clear(point, point):
				navigation_graph.add_point(navigation_graph.get_point_count(), point)
				navigation_points.append(point)
	# Dense maps retain the same corner set, but evaluate visibility only
	# when A* needs an edge. Small maps keep the original eager graph.
	if not _use_lazy_navigation_graph():
		var count := navigation_graph.get_point_count()
		for a in range(count):
			for b in range(a + 1, count):
				if _local_navigation_clear(navigation_graph.get_point_position(a), navigation_graph.get_point_position(b)):
					navigation_graph.connect_points(a, b)
	navigation_dirty = false

func _cached_corner_visibility(a: int, b: int, points: PackedVector2Array) -> bool:
	var key := Vector2i(mini(a, b), maxi(a, b))
	if navigation_visibility.has(key):
		return navigation_visibility[key]
	var clear := _local_navigation_clear(points[a], points[b])
	if navigation_visibility.size() < NAV_VISIBILITY_CACHE_LIMIT:
		navigation_visibility[key] = clear
	return clear

# Shared only for exact destination coordinates and permanent vertices.
# Each actor still validates its own origin and computes its own route.
func _corner_goal_clear(id: int, point: Vector2, goal: Vector2) -> bool:
	if not navigation_goal_visibility.has(goal):
		if navigation_goal_visibility.size() >= NAV_GOAL_CACHE_LIMIT:
			navigation_goal_visibility.erase(navigation_goal_visibility.keys()[0])
		navigation_goal_visibility[goal] = {}
	var visibility: Dictionary = navigation_goal_visibility[goal]
	if not visibility.has(id):
		visibility[id] = _local_navigation_clear(point, goal)
	return visibility[id]

# The initial expansion checks every permanent vertex. Reuse its exact
# visibility row if another query starts at precisely the same position.
# Never quantize actor positions: subpixel motion can change corner clearance.
func _origin_visibility(origin: Vector2) -> PackedByteArray:
	if navigation_origin_visibility.has(origin):
		return navigation_origin_visibility[origin]
	var count := navigation_points.size()
	var visible := PackedByteArray()
	visible.resize(count)
	for id in range(count):
		visible[id] = 1 if _local_navigation_clear(origin, navigation_points[id]) else 0
	if count <= NAV_ORIGIN_CACHE_MAX_VERTICES:
		if navigation_origin_visibility.size() >= NAV_ORIGIN_CACHE_LIMIT:
			navigation_origin_visibility.erase(navigation_origin_visibility.keys()[0])
		navigation_origin_visibility[origin] = visible
	return visible

# Indexed binary min-heap. Keep one entry per open vertex and use its
# original ID as the tie breaker, matching the previous linear scan.
class NavigationFrontier:
	var ids := PackedInt32Array()
	var positions := PackedInt32Array()
	var priorities := PackedFloat64Array()
	var comparisons := 0
	var length := 0
	var capacity := 0

	func _init(count: int) -> void:
		reset(count)

	func reset(count: int) -> void:
		if count > capacity:
			capacity = count
			ids.resize(capacity)
			positions.resize(capacity)
			priorities.resize(capacity)
		length = 0
		comparisons = 0
		positions.fill(-1)

	func _less(a: int, b: int) -> bool:
		comparisons += 1
		return priorities[a] < priorities[b] or (priorities[a] == priorities[b] and a < b)

	func _swap(a: int, b: int) -> void:
		var first := ids[a]
		ids[a] = ids[b]
		ids[b] = first
		positions[ids[a]] = a
		positions[ids[b]] = b

	func decrease(id: int, priority: float) -> void:
		priorities[id] = priority
		var index := positions[id]
		if index < 0:
			index = length
			ids[index] = id
			length += 1
			positions[id] = index
		while index > 0:
			var parent := (index - 1) >> 1
			if not _less(ids[index], ids[parent]):
				break
			_swap(index, parent)
			index = parent

	func pop_min() -> int:
		if length == 0:
			return -1
		var result := ids[0]
		positions[result] = -1
		length -= 1
		var last := ids[length]
		if length == 0:
			return result
		ids[0] = last
		positions[last] = 0
		var index := 0
		while true:
			var left := index * 2 + 1
			if left >= length:
				break
			var best := left
			var right := left + 1
			if right < length and _less(ids[right], ids[left]):
				best = right
			if not _less(ids[best], ids[index]):
				break
			_swap(index, best)
			index = best
		return result

# One scratch workspace per world; searches execute synchronously on the
# physics thread. Capacity grows only when the graph needs more vertices.
class NavigationWorkspace:
	var costs := PackedFloat64Array()
	var parents := PackedInt32Array()
	var closed := PackedByteArray()
	var frontier := NavigationFrontier.new(0)
	var capacity := 0
	var growths := 0

	func reset(count: int) -> void:
		if count > capacity:
			capacity = count
			growths += 1
			costs.resize(capacity)
			parents.resize(capacity)
			closed.resize(capacity)
		costs.fill(INF)
		parents.fill(-1)
		closed.fill(0)
		frontier.reset(count)

# A* on the implicit complete visibility graph. Euclidean distance is a
# consistent heuristic, so a popped vertex with a clear edge to the goal
# completes an optimal graph path. No speculative edge can become a route.
func _lazy_navigation_path(origin: Vector2, goal: Vector2) -> PackedVector2Array:
	var count := navigation_points.size()
	if navigation_workspace == null:
		navigation_workspace = NavigationWorkspace.new()
	var workspace := navigation_workspace
	workspace.reset(count + 1)
	var frontier := workspace.frontier
	workspace.costs[count] = 0.0
	var origin_visibility := _origin_visibility(origin)
	frontier.decrease(count, origin.distance_to(goal))
	while true:
		var before := frontier.comparisons
		var current := frontier.pop_min()
		if navigation_measuring_search:
			navigation_work_this_frame += 1 + frontier.comparisons - before
		if current < 0:
			return PackedVector2Array()
		var current_point := origin if current == count else navigation_points[current]
		if current != count and _corner_goal_clear(current, current_point, goal):
			var route := PackedVector2Array([goal])
			var cursor := current
			while cursor >= 0:
				route.append(origin if cursor == count else navigation_points[cursor])
				cursor = workspace.parents[cursor]
			route.reverse()
			return route
		workspace.closed[current] = 1
		var before_relax := frontier.comparisons
		if navigation_measuring_search:
			# The implicit visibility graph still considers every outgoing
			# candidate. Include this work independently of heap selection.
			navigation_work_this_frame += count
		for id in range(count):
			if workspace.closed[id] != 0:
				continue
			var point := navigation_points[id]
			var tentative := workspace.costs[current] + current_point.distance_to(point)
			if tentative >= workspace.costs[id]:
				continue
			var visible := origin_visibility[id] != 0 if current == count else _cached_corner_visibility(current, id, navigation_points)
			if visible:
				workspace.costs[id] = tentative
				frontier.decrease(id, tentative + point.distance_to(goal))
				workspace.parents[id] = current
		if navigation_measuring_search:
			navigation_work_this_frame += frontier.comparisons - before_relax
	return PackedVector2Array()

# The player is slightly smaller than an infected. Approach the closest
# reachable edge when its center lies inside the enemy's clearance margin.
func _navigation_goal(goal: Vector2) -> Variant:
	if _local_navigation_clear(goal, goal):
		return goal
	var best: Variant = null
	var distance := INF
	for rect in _navigation_candidates(goal, goal):
		if not _swept_circle_hits_rect(goal, goal, rect):
			continue
		var edge := rect.grow(0.5)
		for candidate in [Vector2(edge.position.x, goal.y), Vector2(edge.end.x, goal.y), Vector2(goal.x, edge.position.y), Vector2(goal.x, edge.end.y)]:
			var d: float = goal.distance_to(candidate)
			if d < distance and _local_navigation_clear(candidate, candidate):
				best = candidate
				distance = d
	return best

func _next_detour_waypoint(from: Vector2, to: Vector2) -> Variant:
	var origin := to_local(from)
	var goal: Variant = _navigation_goal(to_local(to))
	if goal == null or not _local_navigation_clear(origin, origin):
		return null
	var route := _navigation_path_local(origin, goal)
	return to_global(route[1]) if route.size() > 1 else null

func _navigation_path_local(origin: Vector2, goal: Vector2) -> PackedVector2Array:
	if _local_navigation_clear(origin, goal):
		return PackedVector2Array([origin, goal])
	if navigation_dirty:
		_rebuild_navigation_graph()
	if _use_lazy_navigation_graph():
		return _lazy_navigation_path(origin, goal)
	var start_id := navigation_graph.get_point_count()
	var goal_id := start_id + 1
	navigation_graph.add_point(start_id, origin)
	navigation_graph.add_point(goal_id, goal)
	for id in range(start_id):
		var point := navigation_graph.get_point_position(id)
		if _local_navigation_clear(origin, point):
			navigation_graph.connect_points(start_id, id)
		if _corner_goal_clear(id, point, goal):
			navigation_graph.connect_points(goal_id, id)
	var route := navigation_graph.get_point_path(start_id, goal_id)
	navigation_graph.remove_point(start_id)
	navigation_graph.remove_point(goal_id)
	return route

# Only use formation steering in genuinely open space. The normal obstacle
# planner and local queue avoidance remain responsible for confined terrain.
func _open_horde_goal(enemy: CharacterBody2D, goal: Vector2) -> Variant:
	if enemies.size() < 12:
		horde_slot_count = -1
		horde_slots.clear()
		return null
	if horde_slot_count != enemies.size() or horde_slot_revision != navigation_revision or not horde_slot_origin.is_equal_approx(goal) or Engine.get_physics_frames() >= horde_next_scan_frame:
		_rebuild_horde_slots(goal)
	if horde_slots.has(enemy.get_instance_id()):
		return goal + horde_slots[enemy.get_instance_id()]
	return null

func _rebuild_horde_slots(goal: Vector2) -> void:
	var old_origin := horde_slot_origin
	var old_count := horde_slot_count
	var old_revision := horde_slot_revision
	horde_slot_origin = goal
	horde_slot_count = enemies.size()
	horde_slot_revision = navigation_revision
	horde_next_scan_frame = Engine.get_physics_frames() + 30
	var available: Array[CharacterBody2D] = []
	for infected in enemies:
		if is_instance_valid(infected) and not infected.is_queued_for_deletion() and infected.global_position.distance_to(goal) <= ENEMY_SCRIPT.NOTICE_RANGE:
			available.append(infected)
	if available.size() < 12:
		horde_slots.clear()
		return
	# Only nearby participants determine the formation footprint.
	# Rings of 6, 12, 18, ... need only the radius of the final ring.
	var capacity := 0
	var radius := 27.0
	var ring := 1
	while capacity < available.size():
		capacity += 6 * ring
		if capacity < available.size():
			ring += 1
			radius += 30.0
	var local_goal := to_local(goal)
	for rect in _navigation_candidates(local_goal, local_goal, radius + 4.0):
		if local_goal.distance_to(local_goal.clamp(rect.position, rect.end)) <= radius + 4.0:
			horde_slots.clear()
			return
	# Keep ownership stable while the player moves through open space, but
	# rescan for arrivals and departures even when the player stands still.
	if old_count == horde_slot_count and old_revision == horde_slot_revision and horde_slots.size() == available.size() and old_origin.distance_to(goal) < 32.0:
		var same_members := true
		for infected in available:
			if not horde_slots.has(infected.get_instance_id()):
				same_members = false
				break
		if same_members:
			return
	horde_slots.clear()
	var slot_ring := 1
	while not available.is_empty():
		var slot_radius := 27.0 + 30.0 * float(slot_ring - 1)
		var slot_count := 6 * slot_ring
		for index in range(slot_count):
			if available.is_empty():
				break
			var offset := Vector2.from_angle(TAU * float(index) / float(slot_count)) * slot_radius
			var point := goal + offset
			var best_index := 0
			var best_distance := INF
			for i in range(available.size()):
				var distance := available[i].global_position.distance_squared_to(point)
				if distance < best_distance:
					best_distance = distance
					best_index = i
			horde_slots[available[best_index].get_instance_id()] = offset
			available.remove_at(best_index)
		slot_ring += 1

func _nearest_interactable() -> Node2D:
	var nearest: Node2D = null
	var origin := player.global_position
	var nearest_distance := INTERACTION_RANGE
	var shelter_distance := origin.distance_to(shelter.global_position)
	if shelter_distance <= nearest_distance and _clear_scenery_path(origin, shelter.global_position):
		nearest = shelter
		nearest_distance = shelter_distance
	for pickup in pickups:
		if not is_instance_valid(pickup) or pickup.is_queued_for_deletion():
			continue
		var distance := origin.distance_to(pickup.global_position)
		if distance <= nearest_distance and (nearest == null or distance < nearest_distance) and _clear_scenery_path(origin, pickup.global_position):
			nearest = pickup
			nearest_distance = distance
	return nearest

func interact_nearest() -> void:
	if finished:
		return
	var nearest := _nearest_interactable()
	if not is_instance_valid(nearest):
		return
	# Remove before the synchronous collected signal; queue_free is deferred.
	if nearest != shelter:
		pickups.erase(nearest)
	nearest.interact(player)

func perform_melee_attack() -> void:
	_on_attack_requested(player.global_position, player.facing)

func _on_attack_requested(origin: Vector2, direction: Vector2) -> void:
	if finished:
		return
	var target_enemy: CharacterBody2D
	var best_distance := 62.0
	for enemy in enemies:
		if not is_instance_valid(enemy):
			continue
		var offset := enemy.global_position - origin
		var distance := offset.length()
		if distance < best_distance and distance > 0.0 and direction.dot(offset.normalized()) > 0.15 and _clear_scenery_path(origin, enemy.global_position):
			target_enemy = enemy
			best_distance = distance
	if is_instance_valid(target_enemy):
		target_enemy.take_damage(25)
		hud.show_notice("Golpe acertou", 0.8)
	else:
		hud.show_notice("O golpe cortou o ar", 0.8)

func _on_pickup_collected(label: String) -> void:
	if finished:
		return
	player.add_supply(label)
	hud.show_notice("Encontrado: " + label)
	pickups = pickups.filter(func(item): return is_instance_valid(item))
	_update_hud()

func _on_shelter_activated() -> void:
	if finished:
		return
	if player.supplies >= SUPPLIES_REQUIRED:
		_finish("Expedição concluída — suprimentos garantidos.")
	else:
		var missing: int = SUPPLIES_REQUIRED - player.supplies
		hud.show_notice("Ainda faltam %d suprimentos." % missing)

func _on_enemy_attack(amount: int, position: Vector2) -> void:
	if finished or amount <= 0:
		return
	if player.global_position.distance_to(position) > ENEMY_SCRIPT.STRIKE_RANGE or not _clear_scenery_path(position, player.global_position):
		return
	player.take_damage(amount, position)
	if not finished:
		hud.show_notice("Você foi ferido!", 1.0)

func _on_health_changed(_value: int) -> void:
	_update_hud()

func _on_player_defeated() -> void:
	_finish("Você não conseguiu voltar ao abrigo.")

func _finish(message: String) -> void:
	if finished:
		return
	finished = true
	navigation_search_queue.clear()
	player.controls_enabled = false
	player.velocity = Vector2.ZERO
	for enemy in enemies:
		if is_instance_valid(enemy):
			enemy.velocity = Vector2.ZERO
			enemy.set_physics_process(false)
	hud.show_notice("", 0.0)
	_update_hud()
	hud.show_ending(message)

func _on_enemy_removed(enemy: Node2D) -> void:
	navigation_search_queue.erase(enemy.get_instance_id())
	enemies.erase(enemy)
	horde_slots.erase(enemy.get_instance_id())
	horde_slot_count = -1
