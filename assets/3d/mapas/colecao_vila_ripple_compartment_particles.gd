extends RefCounted
## Passive subcell tracers. Axis-split crossing checks use the certified
## face graph, including the centred opening of partially open gates.
const CAP := 8
const LIFETIME := 2.0
const HISTORY_AGE := .32
const HISTORY_CAP := 12
var particles: Array[Dictionary] = []
var faces: Dictionary = {}
var centers: Dictionary = {}
var spacing := Vector2.ZERO

func setup(cells: Array[Dictionary],edges: Array[Dictionary],size: Vector2) -> void:
	particles.clear()
	faces.clear()
	centers.clear()
	spacing = size
	for cell in cells:
		centers[cell.id] = cell.point
	refresh_faces(cells,edges)

func refresh_faces(cells: Array[Dictionary],edges: Array[Dictionary]) -> void:
	faces.clear()
	for p in particles:
		# A retained trail may cross a face that has just closed.
		p.history = []
	for i in range(edges.size()):
		var a: Vector2i = cells[edges[i].a].id
		var b: Vector2i = cells[edges[i].b].id
		faces[Vector4i(a.x,a.y,b.x,b.y)] = i
		faces[Vector4i(b.x,b.y,a.x,a.y)] = i

# Preserve untouched keys. Only removed, opened or renumbered faces
# require index writes; trails are conservatively invalidated as before.
func refresh_local(cells: Array[Dictionary],old_edges: Array[Dictionary],opened: Array[Vector2i],by_pair: Dictionary,remap: PackedInt32Array) -> int:
	for p in particles:
		p.history = []
	var writes := 0
	for i in range(old_edges.size()):
		var j := remap[i]
		if i==j:
			continue
		var a: Vector2i = cells[old_edges[i].a].id
		var b: Vector2i = cells[old_edges[i].b].id
		var forward := Vector4i(a.x,a.y,b.x,b.y)
		var reverse := Vector4i(b.x,b.y,a.x,a.y)
		if j<0:
			faces.erase(forward)
			faces.erase(reverse)
		else:
			faces[forward] = j
			faces[reverse] = j
		writes += 2
	for pair in opened:
		var a: Vector2i = cells[pair.x].id
		var b: Vector2i = cells[pair.y].id
		var j: int = by_pair[pair]
		faces[Vector4i(a.x,a.y,b.x,b.y)] = j
		faces[Vector4i(b.x,b.y,a.x,a.y)] = j
		writes += 2
	return writes

func seed(id: Vector2i,strength: float) -> bool:
	if not centers.has(id) or not is_finite(strength) or strength<=0.0:
		return false
	if particles.size()>=CAP:
		particles.pop_front()
	var center: Vector2 = centers[id]
	particles.append({"id":id,"point":center,"previous":center,"velocity":Vector2.ZERO,"history":[],"age":0.0,"strength":clampf(strength,0.0,1.0)})
	return true

func _edge(id: Vector2i,direction: Vector2i) -> int:
	var other := id+direction
	return int(faces.get(Vector4i(id.x,id.y,other.x,other.y),-1))

func _speed(id: Vector2i,direction: Vector2i,edges: Array[Dictionary]) -> float:
	var i := _edge(id,direction)
	if i<0:
		return 0.0
	var e := edges[i]
	var length := spacing.x if direction.x!=0 else spacing.y
	# Inertance = face length / open cross section. Average over full face.
	return float(e.q)*float(e.inertance)*float(e.aperture)/length

# Record actual axis-split motion, not a diagonal shortcut. Split a
# crossing at the shared face and retain the certified opening clearance.
func _record(p: Dictionary,id: Vector2i,a: Vector2,b: Vector2,width: float) -> void:
	if a.distance_squared_to(b)<1e-12:
		return
	var history: Array = p.history
	var radius := minf(width,minf(spacing.x,spacing.y)*.07)
	if radius<=.00005:
		return
	var age: float = p.age
	if not history.is_empty():
		var last: Dictionary = history[-1]
		var old := Vector2(last.b)-Vector2(last.a)
		var motion := b-a
		if last.id==id and Vector2(last.b).distance_to(a)<.000001 and old.normalized().dot(motion.normalized())>.9999 and absf(old.cross(motion.normalized()))<.000001 and float(last.radius)==radius and age-float(last.start)<.08:
			last.b = b
			last.end = age
			return
	history.append({"id":id,"a":a,"b":b,"radius":radius,"start":age,"end":age})
	if history.size()>HISTORY_CAP:
		history.pop_front()

func _move(p: Dictionary,offset: float,axis: int,edges: Array[Dictionary]) -> void:
	var id: Vector2i = p.id
	var point: Vector2 = p.point
	var center: Vector2 = centers[id]
	var half := spacing[axis]*.5
	var next := point[axis]+offset
	var start := point
	var crossed := false
	var boundary := point
	var width := minf(spacing.x,spacing.y)*.07
	if absf(next-center[axis])>=half:
		var side := 1 if next>center[axis] else -1
		var direction := Vector2i(side,0) if axis==0 else Vector2i(0,side)
		var edge_index := _edge(id,direction)
		var other := 1-axis
		if edge_index<0 or absf(point[other]-center[other])>spacing[other]*.5*float(edges[edge_index].aperture):
			next = center[axis]+float(side)*half*.999
		else:
			p.id = id+direction
			crossed = true
			boundary[axis] = center[axis]+float(side)*half
			width = minf(width,maxf(0.0,spacing[other]*.5*float(edges[edge_index].aperture)-absf(point[other]-center[other])))
	point[axis] = next
	p.point = point
	if crossed:
		_record(p,id,start,boundary,width)
		_record(p,p.id,boundary,point,width)
	else:
		_record(p,id,start,point,width)

func advance(edges: Array[Dictionary],dt: float) -> void:
	if not is_finite(dt) or dt<=0.0 or spacing.x<=0.0 or spacing.y<=0.0:
		return
	for i in range(particles.size()-1,-1,-1):
		var p := particles[i]
		p.age += dt
		if p.age>=LIFETIME or not centers.has(p.id):
			particles.remove_at(i)
			continue
		var history: Array = p.history
		while not history.is_empty() and float(p.age)-float(history[0].end)>=HISTORY_AGE:
			history.pop_front()
		p.previous = p.point
		var id: Vector2i = p.id
		var rel: Vector2 = (Vector2(p.point)-Vector2(centers[id]))/spacing+Vector2(.5,.5)
		var vx := lerpf(_speed(id,Vector2i.LEFT,edges),_speed(id,Vector2i.RIGHT,edges),clampf(rel.x,0.0,1.0))
		var vy := lerpf(_speed(id,Vector2i.UP,edges),_speed(id,Vector2i.DOWN,edges),clampf(rel.y,0.0,1.0))
		_move(p,clampf(vx*dt,-spacing.x*.24,spacing.x*.24),0,edges)
		_move(p,clampf(vy*dt,-spacing.y*.24,spacing.y*.24),1,edges)
		var actual := (Vector2(p.point)-Vector2(p.previous))/dt
		p.velocity = Vector2(p.velocity).lerp(actual,1.0-exp(-18.0*dt))

func inherit(previous: RefCounted) -> void:
	particles.clear()
	for p in previous.particles:
		if centers.has(p.id) and particles.size()<CAP:
			var copy: Dictionary = p.duplicate(true)
			# Old paths may traverse an opening that has since closed.
			copy.history = []
			particles.append(copy)
