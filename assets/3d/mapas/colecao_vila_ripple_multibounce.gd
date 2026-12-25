extends RefCounted
## Bounded image-source reference for up to two specular bounces.
## All legs are sampled for water and tested against finite barriers.
const Boundary = preload("res://assets/3d/mapas/colecao_vila_ripple_boundary_material.gd")
const MAX_WALLS := 4
const MAX_PATH := .49
const STEP := .025
const EPS := .00001
const MAX_QUERIES := 384

static func mirror(p: Vector2,wall: Dictionary) -> Vector2:
	var a: Vector2 = wall.a
	var axis: Vector2 = Vector2(wall.b)-a
	var n := Vector2(-axis.y,axis.x).normalized()
	return p-2.0*n*(p-a).dot(n)

# Intersection fractions along path and wall respectively.
static func intersection(a: Vector2,b: Vector2,wall: Dictionary) -> Vector2:
	var ray := b-a
	var segment: Vector2 = wall.b-wall.a
	var offset: Vector2 = wall.a-a
	var denominator := ray.cross(segment)
	if absf(denominator)<EPS:
		return Vector2(-1,-1)
	return Vector2(offset.cross(segment)/denominator,offset.cross(ray)/denominator)

static func prepare(walls: Array) -> Array[Dictionary]:
	var valid: Array[Dictionary] = []
	for raw in walls:
		if not raw is Dictionary:
			continue
		var a: Variant = raw.get("a")
		var b: Variant = raw.get("b")
		if not a is Vector2 or not b is Vector2 or not a.is_finite() or not b.is_finite() or a.distance_to(b)<EPS:
			continue
		valid.append({"a":a,"b":b,"material":String(raw.get("material","unknown"))})
		if valid.size()>=MAX_WALLS:
			break
	return valid

static func trace(center: Vector2,point: Vector2,radius: float,walls: Array,wet: Callable) -> Dictionary:
	var result := {"paths":[],"queries":0}
	if not center.is_finite() or not point.is_finite() or not is_finite(radius) or radius<0.0 or not wet.is_valid():
		return result
	var barriers := prepare(walls)
	result.queries = 2
	if not bool(wet.call(center)) or not bool(wet.call(point)):
		return result
	var candidates: Array[Dictionary] = []
	for i in range(barriers.size()):
		if Boundary.response(barriers[i].material,1.0).x<=0.0:
			continue
		for j in range(-1,barriers.size()):
			if j==i or (j>=0 and Boundary.response(barriers[j].material,1.0).x<=0.0):
				continue
			var first_image := mirror(center,barriers[i])
			var points := PackedVector2Array([center])
			var ids := PackedInt32Array([i])
			var target := point
			var second_hit := Vector2.ZERO
			if j>=0:
				var second_image := mirror(first_image,barriers[j])
				var crossing := intersection(point,second_image,barriers[j])
				if crossing.x<=EPS or crossing.x>=1.0-EPS or crossing.y<=EPS or crossing.y>=1.0-EPS:
					continue
				second_hit = point.lerp(second_image,crossing.x)
				target = second_hit
				ids.append(j)
			var crossing := intersection(target,first_image,barriers[i])
			if crossing.x<=EPS or crossing.x>=1.0-EPS or crossing.y<=EPS or crossing.y>=1.0-EPS:
				continue
			points.append(target.lerp(first_image,crossing.x))
			if j>=0:
				points.append(second_hit)
			points.append(point)
			var length := 0.0
			var gain := 1.0
			var blocked := false
			for k in range(points.size()-1):
				var start := points[k]
				var finish := points[k+1]
				var distance := start.distance_to(finish)
				length += distance
				if distance<EPS:
					blocked = true
					break
				for barrier in barriers:
					var hit := intersection(start,finish,barrier)
					if hit.x>EPS and hit.x<1.0-EPS and hit.y>=0.0 and hit.y<=1.0:
						blocked = true
				if k<ids.size():
					var wall := barriers[ids[k]]
					var axis: Vector2 = (Vector2(wall.b)-Vector2(wall.a)).normalized()
					var normal := Vector2(-axis.y,axis.x)
					var incident := (finish-start).normalized()
					var outgoing := (points[k+2]-finish).normalized()
					# A bounce must return to the incident side.
					if incident.dot(normal)*outgoing.dot(normal)>=0.0:
						blocked = true
					var edge_distance := minf(finish.distance_to(wall.a),finish.distance_to(wall.b))
					gain *= Boundary.response(wall.material,absf(incident.dot(normal))).x*smoothstep(0.0,.025,edge_distance)
			if blocked or length>MAX_PATH or radius+EPS<length-points[-1].distance_to(points[-2]):
				continue
			candidates.append({"points":points,"walls":ids,"length":length,"gain":gain*exp(-2.0*length)})
	# Shortest paths first, so bounded sampling favors earliest arrivals.
	candidates.sort_custom(func(a,b):return a.length<b.length)
	var total := 0.0
	for path in candidates:
		var points: PackedVector2Array = path.points
		var valid := true
		for k in range(points.size()-1):
			var count := maxi(1,ceili(points[k].distance_to(points[k+1])/STEP))
			for s in range(count):
				if result.queries>=MAX_QUERIES:
					return _normalize(result,total)
				result.queries += 1
				if not bool(wet.call(points[k].lerp(points[k+1],(float(s)+.5)/float(count)))):
					valid = false
					break
			if not valid:
				break
		if valid and path.gain>EPS:
			result.paths.append(path)
			total += path.gain
	return _normalize(result,total)

static func _normalize(result: Dictionary,total: float) -> Dictionary:
	var scale := minf(1.0,.85/maxf(total,EPS))
	for path in result.paths:
		path.gain = float(path.gain)*scale
	return result
