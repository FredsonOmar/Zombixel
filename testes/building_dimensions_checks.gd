extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func run() -> void:
	RenderingServer.render_loop_enabled = false
	create_timer(180).timeout.connect(func(): push_error("BUILDING DIMENSIONS TIMEOUT"); quit(1))
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	for kind: String in ["house", "shop", "workshop", "clinic"]:
		var sizes: Dictionary = {}
		var smallest: float = INF
		var largest: float = 0.0
		var narrowest: float = INF
		var widest: float = 0.0
		for building: Dictionary in layout.buildings:
			if building.type != kind: continue
			sizes[building.size] = true
			smallest = minf(smallest, building.size.x * building.size.y)
			largest = maxf(largest, building.size.x * building.size.y)
			narrowest = minf(narrowest, building.size.x / building.size.y)
			widest = maxf(widest, building.size.x / building.size.y)
		check(sizes.size() >= 4 and largest / smallest >= 2.0, "same-type buildings have at least four real footprints and clearly different areas " + kind)
		check(widest / narrowest > 1.5, "width and depth vary independently rather than uniformly scaling a single box " + kind)
	var campaign = load("res://codigo/sistema/campaign_state.gd").new()
	campaign.setup(17321)
	check(campaign.layout.generation_version == 3 and var_to_str(campaign.layout.to_dict()) == var_to_str(layout.to_dict()), "actual new playable campaigns use the varied-footprint generation")
	_legacy_checks()
	_geometry_checks(layout)
	await _physical_checks(layout)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _legacy_checks() -> void:
	# Recorded from the unmodified generator, before adding footprint variation.
	var goldens: Array = [
		[1, 1, "1aa64f4f569b85aed5a3542f4241218ff6a511db5d4de8e6da4a669c1415caba"],
		[1, 7, "f684142c4463385bb60fd012ee2a9b2314428d689b7ac84a4b5890d6cbd7a75f"],
		[1, 17321, "18aecf1687e3489d2d3bdba110341df515cc71b269238544672ebf9bde871f33"],
		[2, 1, "c976a42e6b493180a93ba0074f11d136baa448f5c598a88057cecc0837b94993"],
		[2, 7, "4ef4805ae11a1e26b4e862c2e27dd16506e4c15f3991acddca6ec3972c7d8f24"],
		[2, 17321, "c230b7db8e38e64be0e15961a964f14ed1678280e2dae8d21bcb59ecf4c7d15e"]]
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	for golden: Array in goldens:
		layout.generate(golden[1], golden[0])
		check(var_to_str(layout.to_dict()).sha256_text() == golden[2], "historical world including rooms solids loot and paths is unchanged v%d seed %d" % [golden[0], golden[1]])

func _geometry_checks(layout) -> void:
	var sane: bool = true
	var doors: bool = true
	for plan: Dictionary in layout.buildings:
		var bounds: Rect2 = Rect2(-plan.size * 0.5, plan.size)
		for room: Dictionary in plan.rooms:
			sane = sane and bounds.encloses(room.rect)
			var id: String = str(plan.id) + "_" + str(room.id)
			if layout.containers.has(id):
				sane = sane and layout.containers[id].position == layout.room_position(plan, room)
		var front: Vector2 = Vector2(0, plan.size.y * 0.5 - 0.15)
		for wall: Dictionary in plan.walls:
			if wall.floor == 0:
				doors = doors and not wall.rect.grow(0.35).has_point(front)
	check(sane, "all resized rooms remain inside actual footprints with loot at their true room centres")
	check(doors, "fixed-width entrance openings remain free for a capsule rather than shrinking with buildings")
	var historical = load("res://codigo/mundo/world_layout.gd").new()
	historical.generate(17321, 2)
	check(var_to_str(historical.hospital) == var_to_str(layout.hospital), "hospital floors stairwell and cure room preserve their authored geometry")
	var alternate = load("res://codigo/mundo/world_layout.gd").new()
	alternate.generate(7)
	var changed: int = 0
	for i in range(mini(layout.buildings.size(), alternate.buildings.size())):
		if layout.buildings[i].size != alternate.buildings[i].size: changed += 1
	check(changed > 100, "different campaign seeds change dimensions throughout the city")
	alternate.generate(17321)
	check(var_to_str(alternate.to_dict()) == var_to_str(layout.to_dict()), "changing seed and regenerating restores identical dimensions rooms and solids")

func _physical_checks(layout) -> void:
	var stream = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	var body := CharacterBody3D.new()
	body.floor_snap_length = 0.4
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.3
	capsule.height = 1.7
	collider.shape = capsule
	collider.position.y = 0.85
	body.add_child(collider)
	root.add_child(body)
	for kind: String in ["house", "shop", "workshop", "clinic"]:
		var options: Array[Dictionary] = []
		for plan: Dictionary in layout.buildings:
			if plan.type == kind: options.append(plan)
		options.sort_custom(func(a: Dictionary, b: Dictionary): return a.size.x * a.size.y < b.size.x * b.size.y)
		for index: int in [0, options.size() - 1]:
			var plan: Dictionary = options[index]
			body.position = plan.entrance + Vector3(0, 0.1, 5)
			body.velocity = Vector3.ZERO
			stream.refresh(body.position, true)
			await physics_frame
			await physics_frame
			var node: Node3D = stream.building_nodes[plan.id]
			var floor_mesh: MeshInstance3D = node.get_node("FloorBody/Floor")
			var footprint: Vector3 = floor_mesh.mesh.get_aabb().size
			var floor_shape: CollisionShape3D = floor_mesh.get_parent().get_child(0)
			check(node.scale == Vector3.ONE and floor_shape.shape.size == footprint and absf(footprint.x - plan.size.x) < 0.001 and absf(footprint.z - plan.size.y) < 0.001, "runtime mesh and physical floor use metre-sized geometry not visual-only node scaling %s %s" % [kind, plan.size])
			var room: Dictionary = plan.rooms[1]
			var rect: Rect2 = room.rect
			var approach: Vector3 = plan.entrance + Vector3(0, 0, -2)
			var entrance_ok: bool = await _walk_to(body, approach)
			var aisle: Vector3 = Vector3(plan.position.x + rect.get_center().x, 0, approach.z)
			var hall: Vector3 = plan.position + Vector3(rect.get_center().x, 0, rect.end.y + 1.0)
			var entered: bool = entrance_ok and await _walk_to(body, aisle) and await _walk_to(body, hall) and await _walk_to(body, layout.room_position(plan, room))
			check(entered, "real gravity-driven capsule enters door then resized back room %s %s" % [kind, plan.size])
			check(await _walk_to(body, hall) and await _walk_to(body, aisle) and await _walk_to(body, approach) and await _walk_to(body, plan.entrance + Vector3(0, 0, 5)), "capsule exits the resized room and building without teleporting %s %s" % [kind, plan.size])
			var original: Vector3 = floor_mesh.mesh.get_aabb().size
			stream.refresh(layout.returns[0], true)
			stream.refresh(plan.position, true)
			var restored: MeshInstance3D = stream.building_nodes[plan.id].get_node("FloorBody/Floor")
			check(restored.mesh.get_aabb().size == original, "streaming unload and reload preserves real building size %s %s" % [kind, plan.size])
	body.free()
	stream.free()

func _walk_to(body: CharacterBody3D, target: Vector3) -> bool:
	var budget: int = ceili(body.position.distance_to(target) * 60.0 / 12.0) + 120
	for i in range(budget):
		await physics_frame
		var direction: Vector3 = target - body.position
		direction.y = 0
		if direction.length() < 0.18 and absf(body.position.y - target.y) < 0.25:
			body.velocity = Vector3.ZERO
			return true
		var desired: Vector3 = direction.normalized() * minf(12.0, direction.length() * 8.0)
		body.velocity.x = desired.x
		body.velocity.z = desired.z
		body.velocity.y -= 18.0 / 60.0
		body.move_and_slide()
	print("DIMENSIONS WALK BLOCKED feet=%s target=%s" % [body.position, target])
	return false
