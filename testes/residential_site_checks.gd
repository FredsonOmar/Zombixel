extends SceneTree
## Physical site contracts; artistic quality is a separate graphical gate.
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("_run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func _run() -> void:
	create_timer(45).timeout.connect(func(): push_error("RESIDENTIAL SITE TIMEOUT"); quit(1))
	var holder := Node3D.new()
	root.add_child(holder)
	var materials: Dictionary = {}
	for key: String in ["soil", "asphalt", "concrete", "foundation", "gravel", "wood", "trim", "metal"]:
		materials[key] = StandardMaterial3D.new()
	var site: Node3D = load("res://codigo/mundo/residencial/residential_site_geometry.gd").build(holder, materials)
	await physics_frame
	await physics_frame
	var space: PhysicsDirectSpaceState3D = holder.get_world_3d().direct_space_state
	var supported: bool = true
	for at: Vector3 in [Vector3(-17, 0, 0), Vector3(-13, 0, 0), Vector3(-5, 0, 3.3), Vector3(5, 0, 2.7), Vector3(11, 0, 12)]:
		var hit: Dictionary = space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 3, at + Vector3.DOWN * 2))
		supported = supported and not hit.is_empty() and absf(float(hit.get("position", Vector3(0, 100, 0)).y)) < 0.2
	check(supported, "road sidewalk approach and driveway have physical support matching ground scale")
	check(site.get_node_or_null("Road") is MeshInstance3D and site.get_node_or_null("GardenSoil") is MeshInstance3D, "asphalt and soil use distinct physical material surfaces")
	check(site.find_children("SidewalkPanel*", "MeshInstance3D", true, false).size() >= 20 and site.find_children("Curb*", "MeshInstance3D", true, false).size() >= 20, "sidewalk and curb have real segmented metre-scale geometry")
	var slab: MeshInstance3D = site.get_node("SidewalkPanel_24")
	var arrays: Array = slab.mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var correct_top: bool = true
	var top_faces: int = 0
	for index in range(0, vertices.size(), 3):
		if is_equal_approx(vertices[index].y, 0.072) and is_equal_approx(vertices[index + 1].y, 0.072) and is_equal_approx(vertices[index + 2].y, 0.072):
			top_faces += 1
			correct_top = correct_top and normals[index].y > 0.99
	check(correct_top and top_faces == 8, "beveled concrete has outward top normals instead of an inside-out lit surface")
	var route: bool = true
	for x in range(-12, 6):
		var at := Vector3(x, 0.85, 3.3)
		var query := PhysicsShapeQueryParameters3D.new()
		var capsule := CapsuleShape3D.new()
		capsule.radius = 0.28
		capsule.height = 1.6
		query.shape = capsule
		query.transform.origin = at
		route = route and space.intersect_shape(query).is_empty()
	check(route, "a real capsule has unobstructed clearance from sidewalk across the approach")
	var perimeter_paved := true
	var perimeter_clear := true
	var perimeter: Array[Vector3] = []
	for x in range(-12, 6): perimeter.append(Vector3(x, 0, 9.65))
	for z in range(3, 10): perimeter.append(Vector3(5, 0, z))
	for at: Vector3 in perimeter:
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.5, at + Vector3.DOWN))
		perimeter_paved = perimeter_paved and not hit.is_empty() and str(hit.collider.name).begins_with("Approach_")
		var shape := PhysicsShapeQueryParameters3D.new()
		var capsule := CapsuleShape3D.new()
		capsule.radius = 0.28
		capsule.height = 1.6
		shape.shape = capsule
		shape.transform.origin = at + Vector3.UP * 0.85
		perimeter_clear = perimeter_clear and space.intersect_shape(shape).is_empty()
	check(perimeter_paved and perimeter_clear, "continuous paved capsule-clear L approach follows garden perimeter then turns to the entrance")
	check(site.find_children("*", "Light3D", true, false).is_empty() and site.find_children("*", "Camera3D", true, false).is_empty(), "site builder does not own lighting camera or gameplay")
	holder.free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
