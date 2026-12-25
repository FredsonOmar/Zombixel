extends RefCounted
## Closed rectangular basin, eight nonzero Neumann modes.
## All four walls and approximately uniform depth must be certified.
## Cosmetic linear model: not a solver for arbitrary water geometry.
const Boundary = preload("res://assets/3d/mapas/colecao_vila_ripple_boundary_material.gd")
const ORDERS := [Vector2i(1,0),Vector2i(0,1),Vector2i(1,1),Vector2i(2,0),Vector2i(0,2),Vector2i(2,1),Vector2i(1,2),Vector2i(2,2)]
const MODE_LIMIT := .0015
const MAX_SAMPLES := 576
var basin: Dictionary = {}
var states := PackedVector2Array()

static func certify(origin: Vector2,axis: Vector2,size: Vector2,depth: float,materials: Array,depth_at: Callable) -> Dictionary:
	if not origin.is_finite() or not axis.is_finite() or axis.length()<.0001 or not size.is_finite() or size.x<.1 or size.y<.1 or size.x>.6 or size.y>.6 or not is_finite(depth) or depth<.005 or depth>.25 or materials.size()!=4 or not depth_at.is_valid():
		return {}
	var rx := Boundary.response(String(materials[0]),1.0).x*Boundary.response(String(materials[1]),1.0).x
	var ry := Boundary.response(String(materials[2]),1.0).x*Boundary.response(String(materials[3]),1.0).x
	if rx<=.001 or ry<=.001:
		return {}
	var normal := axis.normalized()
	var tangent := Vector2(-normal.y,normal.x)
	var nx := ceili(size.x/.025-.00001)
	var ny := ceili(size.y/.025-.00001)
	for x in range(nx):
		for y in range(ny):
			var point := origin+normal*size.x*(float(x)+.5)/float(nx)+tangent*size.y*(float(y)+.5)/float(ny)
			var actual: Variant = depth_at.call(point)
			if not (actual is float or actual is int) or not is_finite(float(actual)) or float(actual)<.005 or absf(float(actual)-depth)>.005:
				return {}
	var modes: Array[Vector4] = []
	for order in ORDERS:
		var k := Vector2(order)*PI/size
		var length := k.length()
		var omega := sqrt(9.81*length*tanh(length*depth))
		var speed := omega/length
		var gamma := .15-log(rx)*speed*absf(k.x)/(2.0*size.x*length)-log(ry)*speed*absf(k.y)/(2.0*size.y*length)
		if gamma>=omega:
			return {}
		modes.append(Vector4(k.x,k.y,omega,gamma))
	return {"origin":origin,"axis":normal,"tangent":tangent,"size":size,"depth":depth,"modes":modes,"samples":nx*ny}

func reset(certified: Dictionary) -> bool:
	basin = {}
	states.clear()
	if certified.get("modes",[]).size()!=ORDERS.size():
		return false
	basin = certified.duplicate(true)
	states.resize(ORDERS.size())
	states.fill(Vector2.ZERO)
	return true

func local(point: Vector2) -> Vector2:
	var d := point-Vector2(basin.origin)
	return Vector2(d.dot(basin.axis),d.dot(basin.tangent))

func contains(p: Vector2) -> bool:
	return p.is_finite() and p.x>=-.000001 and p.y>=-.000001 and p.x<=float(basin.size.x)+.000001 and p.y<=float(basin.size.y)+.000001

func impact(point: Vector2,impulse: float) -> bool:
	if basin.is_empty() or not point.is_finite() or not is_finite(impulse):
		return false
	var p := local(point)
	if not contains(p):
		return false
	for i in range(states.size()):
		var mode: Vector4 = basin.modes[i]
		var state := states[i]
		var projection := cos(mode.x*p.x)*cos(mode.y*p.y)
		var limit := mode.z*sqrt(maxf(0.0,MODE_LIMIT*MODE_LIMIT-state.x*state.x))
		state.y = clampf(state.y+clampf(impulse,-.1,.1)*projection/float(ORDERS.size()),-limit,limit)
		states[i] = state
	return true

func advance(delta: float) -> void:
	if not is_finite(delta) or delta<=0.0:
		return
	for i in range(states.size()):
		var mode: Vector4 = basin.modes[i]
		var s := states[i]
		var wd := sqrt(mode.z*mode.z-mode.w*mode.w)
		var envelope := exp(-mode.w*delta)
		if envelope<.0000000001:
			states[i] = Vector2.ZERO
			continue
		var phase := wd*delta
		var c := s.x
		var d := (s.y+mode.w*c)/wd
		var q := c*cos(phase)+d*sin(phase)
		var v := -mode.w*q+wd*(-c*sin(phase)+d*cos(phase))
		states[i] = Vector2(q,v)*envelope

func energy() -> float:
	var total := 0.0
	for i in range(states.size()):
		var s := states[i]
		var mode: Vector4 = basin.modes[i]
		total += .5*(s.y*s.y+mode.z*mode.z*s.x*s.x)
	return total

func amplitudes() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for s in states:
		out.append(s.x)
	return out

func evaluate(point: Vector2) -> Vector3:
	if basin.is_empty() or not point.is_finite():
		return Vector3.ZERO
	var p := local(point)
	if not contains(p):
		return Vector3.ZERO
	var h := 0.0
	var dx := 0.0
	var dy := 0.0
	for i in range(states.size()):
		var mode: Vector4 = basin.modes[i]
		var q := states[i].x
		var cx := cos(mode.x*p.x)
		var cy := cos(mode.y*p.y)
		h += q*cx*cy
		dx -= q*mode.x*sin(mode.x*p.x)*cy
		dy -= q*mode.y*cx*sin(mode.y*p.y)
	var gradient := Vector2(basin.axis)*dx+Vector2(basin.tangent)*dy
	return Vector3(h,gradient.x,gradient.y)
