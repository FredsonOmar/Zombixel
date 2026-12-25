extends RefCounted
## Read real static box collider faces, never infer impermeability from
## collision alone. Author must explicitly tag the body with water_barrier_material.
const Boundary = preload("res://assets/3d/mapas/colecao_vila_ripple_boundary_material.gd")
const MAX_SHAPES := 32
const MAX_DISTANCE := .60

static func face(shape: CollisionShape3D,point: Vector3,surface: float) -> Dictionary:
	if not is_instance_valid(shape) or not shape.is_inside_tree() or shape.disabled or not shape.shape is BoxShape3D or not shape.get_parent() is StaticBody3D or not point.is_finite() or not is_finite(surface):
		return {}
	var body := shape.get_parent() as StaticBody3D
	var material := String(body.get_meta("water_barrier_material",""))
	if Boundary.response(material,1.0).x<=0.0:
		return {}
	var transform := shape.global_transform
	var basis := transform.basis
	if absf(basis.y.normalized().dot(Vector3.UP))<.9999 or absf(basis.x.normalized().dot(Vector3.UP))>.005 or absf(basis.z.normalized().dot(Vector3.UP))>.005:
		return {}
	if absf(basis.x.normalized().dot(basis.z.normalized()))>.005 or absf(basis.determinant())<.000001:
		return {}
	var half: Vector3 = shape.shape.size*.5
	var local := transform.affine_inverse()*Vector3(point.x,surface,point.z)
	if absf(local.y)>=half.y-.001 or absf(local.x)<=half.x and absf(local.z)<=half.z:
		return {}
	var candidates: Array[Dictionary] = []
	for side in [-1.0,1.0]:
		if local.x*side>half.x:
			candidates.append({"a":Vector3(side*half.x,local.y,-half.z),"b":Vector3(side*half.x,local.y,half.z)})
		if local.z*side>half.z:
			candidates.append({"a":Vector3(-half.x,local.y,side*half.z),"b":Vector3(half.x,local.y,side*half.z)})
	var p := Vector2(point.x,point.z)
	var best := {}
	var nearest := MAX_DISTANCE
	for candidate in candidates:
		var a: Vector3 = transform*candidate.a
		var b: Vector3 = transform*candidate.b
		var start := Vector2(a.x,a.z)
		var finish := Vector2(b.x,b.z)
		if start.distance_to(finish)<.05:
			continue
		var distance := p.distance_to(Geometry2D.get_closest_point_to_segment(p,start,finish))
		if distance<nearest:
			nearest = distance
			best = {"a":start,"b":finish,"material":material,"shape_id":shape.get_instance_id(),"distance":distance}
	return best

static func nearby(shapes: Array,point: Vector3,surface: float) -> Array[Dictionary]:
	var walls: Array[Dictionary] = []
	for i in range(mini(shapes.size(),MAX_SHAPES)):
		if not is_instance_valid(shapes[i]) or not shapes[i] is CollisionShape3D:
			continue
		var wall := face(shapes[i],point,surface)
		if not wall.is_empty():
			walls.append(wall)
	walls.sort_custom(func(a,b):return a.distance<b.distance if not is_equal_approx(a.distance,b.distance) else a.shape_id<b.shape_id)
	return walls
