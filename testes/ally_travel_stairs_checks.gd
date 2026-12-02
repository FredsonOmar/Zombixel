extends SceneTree
## Production hospital geometry and NPC drive; staging never moves the ally after creation.
var game
var passed: Array[String] = []
var failed: Array[String] = []
var id := "stairs_fixture"
var max_step := 0.0
var unsupported_frames := 0
var maximum_unsupported := 0
var traveled := 0.0
var captured_flight := false

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func stage_owner(point: Vector3) -> void:
	game.player.position = point
	game.campaign.set_position(game.local_identity, point)
func finish() -> void:
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func travel(destination: Vector3, expected: String, limit: int = 6500, move_owner_on_stairs: bool = false) -> bool:
	var actor = game.ally_runtime.nodes[id]
	for i in range(limit):
		if move_owner_on_stairs and actor.global_position.y > 1.0 and actor.global_position.y < 2.0:
			destination += Vector3(2, 0, 0)
			stage_owner(destination)
			move_owner_on_stairs = false
		var before: Vector3 = actor.global_position
		game.ally_runtime.tick(1.0 / 60.0)
		await physics_frame
		var after: Vector3 = actor.global_position
		max_step = maxf(max_step, before.distance_to(after))
		traveled += before.distance_to(after)
		var ray := PhysicsRayQueryParameters3D.create(after + Vector3(0, 0.15, 0), after - Vector3(0, 0.32, 0), 1)
		var hit: Dictionary = actor.get_world_3d().direct_space_state.intersect_ray(ray)
		unsupported_frames = unsupported_frames + 1 if hit.is_empty() else 0
		maximum_unsupported = maxi(maximum_unsupported, unsupported_frames)
		if not captured_flight and after.y > 1.4 and after.y < 1.8 and DisplayServer.get_name() != "headless":
			captured_flight = true
			game.camera.position = after + Vector3(8, 10, 8)
			game.camera.look_at(after + Vector3(0, 0.5, 0), Vector3.UP)
			RenderingServer.render_loop_enabled = true
			await process_frame
			await process_frame
			RenderingServer.force_draw()
			DirAccess.make_dir_recursive_absolute("res://output/validation/ally-travel")
			if root.get_texture().get_image().save_png("res://output/validation/ally-travel/08-physical-stairs.png") != OK: push_error("Failed to capture actual ally stair traversal")
			RenderingServer.render_loop_enabled = false
		if after.distance_to(destination) <= 1.5 and game.allies.records[id].state == expected and actor.is_on_floor(): return true
		if str(game.ally_runtime.motion_status.get(id, "")).begins_with("blocked"):
			print("STAIRS BLOCKED ", game.ally_runtime.motion_status[id], " at ", after, " destination ", destination)
			return false
	print("STAIRS LIMIT at ", actor.global_position, " destination ", destination, " status ", game.ally_runtime.motion_status[id])
	return false
func run() -> void:
	# Long physical traversal stays identical; draw only the explicit inspection
	# frame instead of rendering every simulation step in this isolated fixture.
	RenderingServer.render_loop_enabled = false
	create_timer(500).timeout.connect(func(): push_error("ALLY STAIRS TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	for i in range(4): await physics_frame
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	var layout = game.campaign.layout
	var hospital: Dictionary = layout.hospital
	var origin: Vector3 = hospital.position
	for room: Dictionary in hospital.rooms: stage_owner(layout.room_position(hospital, room))
	var bed: Vector3 = layout.room_position(hospital, hospital.rooms[0])
	stage_owner(bed)
	for kind: String in game.session.inventory: game.session.inventory[kind] = 0
	game.session.inventory.bed = 1
	check(game.campaign.place_bed(game.local_identity, bed) and game.campaign.activate_shelter(game.local_identity, hospital.id), "hospital fixture activates an inspected real ground-floor shelter")
	var shelter: Vector3 = game.ally_shelter_point()
	stage_owner(shelter + Vector3(0.7, 0, 0))
	game.refresh_stream(true)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	for i in range(3): await physics_frame
	check(game.environment_stream.building_nodes.has(hospital.id), "production streamed hospital includes both physical flights and upper slabs")
	check(game.register_existing_ally(id, "Escadas", game.local_identity, shelter), "one existing ally starts at ground shelter without DEV or recruitment")
	game.allies.configure({"enabled": false})
	game.ally_action("send", id)
	check(await travel(shelter, "waiting", 30), "initial physical arrival waits at the active shelter")
	game.session.inventory.radio = 1
	game.session.radio_charge = 100
	game.session.set_radio_on(true)
	var floor_one := origin + Vector3(12, 3.2, -12)
	stage_owner(floor_one)
	game.ally_action("call_radio", id)
	check(game.allies.records[id].state == "returning", "radio calls a ground ally toward the owner on hospital floor one")
	check(await travel(floor_one, "following", 6500, true), "ally physically climbs first flight and replans mid-flight when its upper-ward owner moves")
	if not failed.is_empty():
		await finish()
		return
	var second_flight: Dictionary = hospital.stairs[1]
	var midway: Vector3 = second_flight.start.lerp(second_flight.end, 0.5)
	stage_owner(midway)
	check(await travel(midway, "following"), "ally reaches an owner standing on the physical second flight without demanding a flat slab")
	var floor_two := origin + Vector3(12, 6.4, 12)
	stage_owner(floor_two)
	check(await travel(floor_two, "following"), "following ally crosses supported upper halls and climbs the second flight")
	check(game.ally_runtime.nodes[id].global_position.y > 6.2, "floor two completion uses actual capsule height, not stair metadata")
	if not failed.is_empty():
		await finish()
		return
	game.ally_action("send", id)
	check(game.allies.records[id].state == "to_shelter", "nearby upper-floor send begins autonomous outbound shelter travel")
	check(await travel(shelter, "waiting", 10000), "outbound ally descends both actual flights and waits at ground shelter")
	check(absf(game.ally_runtime.nodes[id].global_position.y) < 0.15, "return-to-ground completion is physically on the original ground slab")
	# Repeat the full ascent after the outbound journey: no restaging or pose reset.
	stage_owner(floor_two)
	game.ally_action("call_radio", id)
	check(await travel(floor_two, "following", 10000), "a fresh radio journey restarts from shelter through both flights without teleport")
	check(max_step < 0.12 and traveled > 250.0, "every sampled production motion step is bounded and traverses the actual long route")
	check(maximum_unsupported <= 2, "continuous travel never drops through the upper stairwell slab opening")
	var walls_solid := true
	for floor: int in range(3):
		var ray := PhysicsRayQueryParameters3D.create(origin + Vector3(22, floor * 3.2 + 0.5, 0), origin + Vector3(26, floor * 3.2 + 0.5, 0), 1)
		walls_solid = walls_solid and not game.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()
	check(walls_solid and game.ally_runtime.nodes[id].collision_mask & 1 != 0, "ground and both upper-floor walls retain real collision throughout traversal")
	print("STAIRS PHYSICS max_step=", max_step, " unsupported=", maximum_unsupported, " traveled=", traveled)
	await finish()
