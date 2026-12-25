extends RefCounted
## Stateful damped modal response to successive signed impulses.
## No terrain queries after basin certification; caller must invalidate
## when wet topology, depth, or barriers change.
const Resonance = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance.gd")
const MODE_LIMIT := .004
var basin: Dictionary = {}
var states := PackedVector2Array()

func reset(certified: Dictionary) -> bool:
	basin = {}
	states.clear()
	if certified.is_empty() or certified.get("modes",[]).size()!=Resonance.MODES:
		return false
	basin = certified.duplicate(true)
	states.resize(Resonance.MODES)
	states.fill(Vector2.ZERO)
	return true

func impact(point: Vector2,impulse: float) -> bool:
	if basin.is_empty() or not point.is_finite() or not is_finite(impulse):
		return false
	var relative := point-Vector2(basin.origin)
	var x := relative.dot(basin.axis)
	var y := relative.dot(basin.tangent)
	if x<0.0 or x>float(basin.width) or absf(y)>float(basin.span)*.5:
		return false
	for i in range(states.size()):
		var mode: Vector3 = basin.modes[i]
		var s := states[i]
		# An instantaneous impulse changes velocity only. Project the
		# requested velocity onto the remaining modal energy budget,
		# rather than scaling displacement and introducing a height jump.
		var requested := s.y+clampf(impulse,-.1,.1)*cos(mode.x*x)/float(Resonance.MODES)
		var velocity_limit := mode.y*sqrt(maxf(0.0,MODE_LIMIT*MODE_LIMIT-s.x*s.x))
		s.y = clampf(requested,-velocity_limit,velocity_limit)
		states[i] = s
	return true

# Normalized modal energy (per unit modal mass), in squared velocity
# units. The energy of a free damped mode is non-increasing.
func energy() -> float:
	var total := 0.0
	for i in range(states.size()):
		var s := states[i]
		var omega: float = basin.modes[i].y
		total += .5*(s.y*s.y+omega*omega*s.x*s.x)
	return total

# Check both displacement and velocity; a zero crossing is not rest.
func is_quiet(tolerance: float = .00001) -> bool:
	if not is_finite(tolerance) or tolerance<0.0:
		return false
	for i in range(states.size()):
		var s := states[i]
		var omega: float = basin.modes[i].y
		if Vector2(s.x,s.y/omega).length()>tolerance:
			return false
	return true

func advance(delta: float) -> void:
	if basin.is_empty() or not is_finite(delta) or delta<=0.0:
		return
	for i in range(states.size()):
		var mode: Vector3 = basin.modes[i]
		var s := states[i]
		var gamma := mode.z
		var wd := sqrt(maxf(mode.y*mode.y-gamma*gamma,.00000001))
		var c := s.x
		var d := (s.y+gamma*c)/wd
		var phase := wd*delta
		var envelope := exp(-gamma*delta)
		var q := c*cos(phase)+d*sin(phase)
		var v := -gamma*q+wd*(-c*sin(phase)+d*cos(phase))
		states[i] = Vector2(q,v)*envelope

func amplitudes() -> Vector3:
	return Vector3(states[0].x,states[1].x,states[2].x) if states.size()==3 else Vector3.ZERO

# Smooth open-end support along the wall tangent. Rigid wall antinodes
# are not faded along the normal axis.
func evaluate(point: Vector2) -> Vector3:
	if basin.is_empty() or not point.is_finite():
		return Vector3.ZERO
	var relative := point-Vector2(basin.origin)
	var x := relative.dot(basin.axis)
	var y := relative.dot(basin.tangent)
	if x<0.0 or x>float(basin.width) or absf(y)>float(basin.span)*.5:
		return Vector3.ZERO
	var h := 0.0
	var dx := 0.0
	for i in range(states.size()):
		var k: float = basin.modes[i].x
		h += states[i].x*cos(k*x)
		dx -= states[i].x*k*sin(k*x)
	var taper_width := minf(.04,float(basin.span)*.25)
	var t := clampf((float(basin.span)*.5-absf(y))/taper_width,0.0,1.0)
	var fade := t*t*(3.0-2.0*t)
	var dy := -signf(y)*6.0*t*(1.0-t)/taper_width
	var slope := Vector2(basin.axis)*dx*fade+Vector2(basin.tangent)*h*dy
	return Vector3(h*fade,slope.x,slope.y)
