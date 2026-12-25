extends RefCounted
## Conservative sampled image-source rays. The incoming leg must be wet
## before any outgoing distance is admitted. No terrain query in the shader.
## Angular interpolation uses the shorter neighbouring certified ray.
const Reflection = preload("res://assets/3d/mapas/colecao_vila_ripple_reflection.gd")
const RAYS := 32
const STEP := .025
const MAX_PATH := .49
const MAX_SAMPLES := RAYS*24

var limits := PackedFloat32Array()
var samples := 0

func build(center: Vector2,wall: Dictionary,wet_at: Callable) -> bool:
	limits.resize(RAYS)
	limits.fill(0.0)
	samples = 0
	if not center.is_finite() or not wet_at.is_valid() or wall.is_empty():
		return false
	var a: Vector2 = wall.get("a",Vector2.INF)
	var b: Vector2 = wall.get("b",Vector2.INF)
	var reflection := Reflection.prepare(center,a,b,.7)
	if reflection.is_empty():
		return false
	var image: Vector2 = reflection.image
	var normal: Vector2 = reflection.normal
	var segment := b-a
	var segment_length := segment.length()
	for i in range(RAYS):
		var angle := TAU*float(i)/float(RAYS)
		var direction := Vector2.from_angle(angle)
		var cosine := direction.dot(normal)
		if cosine<=.00001:
			continue
		var distance := float(reflection.distance)/cosine
		if distance>=MAX_PATH:
			continue
		var hit := image+direction*distance
		var u := (hit-a).dot(segment)/(segment_length*segment_length)
		if u<=0.0 or u>=1.0:
			continue
		var count := maxi(1,ceili(distance/STEP))
		var valid := true
		for j in range(count):
			samples += 1
			if not bool(wet_at.call(center.lerp(hit,(float(j)+.5)/float(count)))):
				valid = false
				break
		if not valid:
			continue
		var remaining := MAX_PATH-distance
		var outgoing_count := maxi(1,ceili(remaining/STEP))
		var end := distance
		for j in range(outgoing_count):
			var start := distance+float(j)*STEP
			var finish := minf(start+STEP,MAX_PATH)
			samples += 1
			if not bool(wet_at.call(image+direction*((start+finish)*.5))):
				break
			end = finish
		limits[i] = end
	return true

static func limit_at(delta: Vector2,values: PackedFloat32Array) -> float:
	if values.size()!=RAYS or not delta.is_finite():
		return 0.0
	var index := fposmod(atan2(delta.y,delta.x)/TAU*float(RAYS),float(RAYS))
	var left := floori(index)
	return minf(values[left],values[(left+1)%RAYS])

static func factor(delta: Vector2,values: PackedFloat32Array) -> float:
	return smoothstep(0.0,.025,limit_at(delta,values)-delta.length())
