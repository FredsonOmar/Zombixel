extends RefCounted
## Fit a closed rectangular basin to finite marked hydraulic faces.
## Deliberately reject gaps, interior obstacles and skewed enclosures.
const TOLERANCE := .002
const MAX_FACES := 32

static func recognize(point: Vector2,faces: Array) -> Dictionary:
	if not point.is_finite() or faces.size()<4 or faces.size()>MAX_FACES:
		return {}
	var sorted := faces.duplicate()
	for face in sorted:
		if not face is Dictionary or not face.get("a") is Vector2 or not face.get("b") is Vector2 or not face.a.is_finite() or not face.b.is_finite() or Vector2(face.a).distance_to(face.b)<.05 or not face.get("shape_id") is int:
			return {}
	sorted.sort_custom(func(a,b):return int(a.shape_id)<int(b.shape_id))
	var best := {}
	var best_area := INF
	# Try each orientation; the lowest-ID face gives a stable frame on ties.
	for reference in sorted:
		var axis := (Vector2(reference.b)-Vector2(reference.a)).normalized()
		if axis.x<-.00001 or (absf(axis.x)<=.00001 and axis.y<0.0):
			axis = -axis
		var tangent := Vector2(-axis.y,axis.x)
		var sides := [{},{},{},{}]
		var distances := [INF,INF,INF,INF]
		for face in sorted:
			var a := Vector2(face.a)-point
			var b := Vector2(face.b)-point
			var p := Vector2(a.dot(axis),a.dot(tangent))
			var q := Vector2(b.dot(axis),b.dot(tangent))
			var d := q-p
			var coordinate := -1
			if absf(d.x)<=TOLERANCE and minf(p.y,q.y)<=TOLERANCE and maxf(p.y,q.y)>=-TOLERANCE:
				coordinate = 0
			elif absf(d.y)<=TOLERANCE and minf(p.x,q.x)<=TOLERANCE and maxf(p.x,q.x)>=-TOLERANCE:
				coordinate = 1
			if coordinate<0:
				continue
			var position := (p[coordinate]+q[coordinate])*.5
			if absf(position)<TOLERANCE:
				continue
			var side := coordinate*2+int(position>0.0)
			if absf(position)<float(distances[side]):
				distances[side] = absf(position)
				sides[side] = {"face":face,"position":position,"low":minf(p[1-coordinate],q[1-coordinate]),"high":maxf(p[1-coordinate],q[1-coordinate])}
		if sides.any(func(s):return s.is_empty()):
			continue
		var low := Vector2(sides[0].position,sides[2].position)
		var high := Vector2(sides[1].position,sides[3].position)
		var size := high-low
		if size.x<.1 or size.y<.1 or size.x>.6 or size.y>.6:
			continue
		var closed := true
		var ids := PackedStringArray()
		var materials := []
		var chosen := {}
		for i in range(4):
			var other := 1 if i<2 else 0
			closed = closed and float(sides[i].low)<=low[other]+TOLERANCE and float(sides[i].high)>=high[other]-TOLERANCE
			var face: Dictionary = sides[i].face
			ids.append(str(face.shape_id))
			chosen[face.shape_id] = true
			materials.append(String(face.get("material","")))
		if not closed or chosen.size()!=4:
			continue
		# Any additional face crossing the interior invalidates the rectangle.
		var inner := Rect2(low+Vector2.ONE*TOLERANCE,size-Vector2.ONE*2.0*TOLERANCE)
		for face in sorted:
			if chosen.has(face.shape_id):
				continue
			var a := Vector2(face.a)-point
			var b := Vector2(face.b)-point
			if _segment_rect(Vector2(a.dot(axis),a.dot(tangent)),Vector2(b.dot(axis),b.dot(tangent)),inner):
				closed = false
				break
		if not closed:
			continue
		var area := size.x*size.y
		if area>=best_area-.000001:
			continue
		ids.sort()
		best_area = area
		best = {"id":":".join(ids),"origin":point+axis*low.x+tangent*low.y,"axis":axis,"size":size,"materials":materials}
	return best

static func _segment_rect(a: Vector2,b: Vector2,rect: Rect2) -> bool:
	var lo := 0.0
	var hi := 1.0
	var d := b-a
	for i in range(2):
		if absf(d[i])<.000001:
			if a[i]<rect.position[i] or a[i]>rect.end[i]:
				return false
			continue
		var t0 := (rect.position[i]-a[i])/d[i]
		var t1 := (rect.end[i]-a[i])/d[i]
		lo = maxf(lo,minf(t0,t1))
		hi = minf(hi,maxf(t0,t1))
		if lo>hi:
			return false
	return true
