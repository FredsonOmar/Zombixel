extends RefCounted
## Cosmetic radial travel-time approximation, not a full refraction solver.
## Each direction integrates local shallow-water speed and attenuation.
## A new profile must be built if the origin or water field changes.
const SECTORS := 16
const STEP := .025
const MAX_RADIUS := .45
const MIN_DEPTH := .005
const GRAVITY := 9.81
const MAX_SAMPLES := SECTORS * 18

var rays: Array[Dictionary] = []
var samples := 0
var initial_radius := 0.0

static func speed(depth: float) -> float:
	if not is_finite(depth) or depth < MIN_DEPTH:
		return 0.0
	return clampf(sqrt(GRAVITY*minf(depth,.2)),.18,.9)

static func attenuation(depth: float) -> float:
	# Empirical visual damping per metre, stronger in shallow water.
	return lerpf(8.0,.8,smoothstep(MIN_DEPTH,.12,depth))

func build(center: Vector2, caps: PackedFloat32Array, start_radius: float, depth_at: Callable) -> bool:
	rays.clear()
	samples = 0
	initial_radius = 0.0
	if caps.size()!=SECTORS or not center.is_finite() or not is_finite(start_radius) or not depth_at.is_valid():
		return false
	initial_radius = clampf(start_radius,0.0,MAX_RADIUS)
	for i in range(SECTORS):
		var cap := clampf(caps[i],0.0,MAX_RADIUS) if is_finite(caps[i]) else 0.0
		var angle := TAU*(float(i)+.5)/float(SECTORS)
		var axis := Vector2(cos(angle),sin(angle))
		var distances := PackedFloat32Array([0.0])
		var times := PackedFloat32Array([0.0])
		var losses := PackedFloat32Array([0.0])
		var stopped := false
		for step in range(1,ceili(cap/STEP)+1):
			var from := float(distances[-1])
			var to := minf(float(step)*STEP,cap)
			var value: Variant = depth_at.call(center+axis*((from+to)*.5))
			samples += 1
			var h := float(value) if value is float or value is int else 0.0
			var c := speed(h)
			if c<=0.0:
				stopped = true
				break
			var length := to-from
			var travel := maxf(0.0,to-maxf(from,initial_radius))
			distances.append(to)
			times.append(float(times[-1])+travel/c)
			losses.append(float(losses[-1])+length*attenuation(h))
		rays.append({"distances":distances,"times":times,"losses":losses,"stopped":stopped})
	return true

func sector_at(index: int, age: float) -> Vector2:
	if rays.size()!=SECTORS or not is_finite(age):
		return Vector2.ZERO
	var ray := rays[posmod(index,SECTORS)]
	var distances: PackedFloat32Array = ray.distances
	var times: PackedFloat32Array = ray.times
	var losses: PackedFloat32Array = ray.losses
	if distances.size()<2:
		return Vector2.ZERO
	age = maxf(age,0.0)
	for j in range(1,times.size()):
		var t0 := float(times[j-1])
		var t1 := float(times[j])
		if t1>age and t1>t0:
			var d0 := maxf(float(distances[j-1]),initial_radius)
			var d1 := float(distances[j])
			var d := lerpf(d0,d1,clampf((age-t0)/(t1-t0),0.0,1.0))
			var f := inverse_lerp(float(distances[j-1]),d1,d)
			return Vector2(d,exp(-lerpf(losses[j-1],losses[j],f)))
	# Once the crest reaches the sampled edge, decay rather than cross it.
	var end := float(distances[-1])
	var tail := exp(-maxf(0.0,age-float(times[-1]))*18.0)
	return Vector2(end,exp(-float(losses[-1]))*tail)

func at_angle(angle: float, age: float) -> Vector2:
	if not is_finite(angle):
		return Vector2.ZERO
	var index := fposmod(angle/TAU*float(SECTORS)-.5,float(SECTORS))
	var left := floori(index)
	var fraction := index-float(left)
	return sector_at(left,age).lerp(sector_at(left+1,age),fraction)
