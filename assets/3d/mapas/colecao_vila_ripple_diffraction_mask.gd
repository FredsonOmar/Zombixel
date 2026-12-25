extends RefCounted
const Diffraction = preload("res://assets/3d/mapas/colecao_vila_ripple_diffraction.gd")
const RAYS := 16
const STEP := .025
const MAX_PATH := .49
const MAX_SAMPLES := 680

var limits := PackedFloat32Array()
var samples := 0

func build(center: Vector2,wall: Dictionary,wet: Callable) -> bool:
	limits.resize(RAYS*2)
	limits.fill(0.0)
	samples = 0
	var barrier := Diffraction.prepare(center,wall.get("a",Vector2.INF),wall.get("b",Vector2.INF))
	if barrier.is_empty() or not wet.is_valid() or not bool(wet.call(center)):
		return false
	samples += 1
	for edge in range(2):
		var endpoint: Vector2 = barrier.a if edge==0 else barrier.b
		var incoming := center.distance_to(endpoint)
		if incoming>=MAX_PATH:
			continue
		var count := maxi(1,ceili(incoming/STEP))
		var valid := true
		for j in range(count):
			samples += 1
			if not bool(wet.call(center.lerp(endpoint,(float(j)+.5)/float(count)))):
				valid = false
				break
		if not valid:
			continue
		var remaining := MAX_PATH-incoming
		for ray in range(RAYS):
			var axis := Vector2.from_angle(TAU*float(ray)/float(RAYS))
			for j in range(ceili(remaining/STEP)):
				var start := float(j)*STEP
				var finish := minf(start+STEP,remaining)
				samples += 1
				if not bool(wet.call(endpoint+axis*((start+finish)*.5))):
					break
				limits[edge*RAYS+ray] = finish
	return true

static func limit_at(delta: Vector2,values: PackedFloat32Array,edge: int) -> float:
	if values.size()!=2*RAYS or edge<0 or edge>1:
		return 0.0
	var index := fposmod(atan2(delta.y,delta.x)/TAU*float(RAYS),float(RAYS))
	var left := floori(index)
	return minf(values[edge*RAYS+left],values[edge*RAYS+(left+1)%RAYS])

# Public attenuation lookup used by the isolated mask diagnostic.
static func factor(delta: Vector2,edge: int,values: PackedFloat32Array) -> float:
	if not delta.is_finite():
		return 0.0
	return smoothstep(0.0,STEP,limit_at(delta,values,edge)-delta.length())

# x = geometric shade, yz = analytic gradient. Smooth transitions
# near the tips; derivative of the intersection fraction via quotient rule.
static func shadow_gradient(point: Vector2,wall: Dictionary) -> Vector3:
	if wall.is_empty():
		return Vector3.ZERO
	var center: Vector2 = wall.center
	var a: Vector2 = wall.a
	var segment: Vector2 = wall.b-a
	var ray := point-center
	var offset := a-center
	var denominator := ray.cross(segment)
	if absf(denominator)<.00001:
		return Vector3.ZERO
	var t := offset.cross(segment)/denominator
	var u := offset.cross(ray)/denominator
	if t<=.00001 or t>=.99999 or u<=0.0 or u>=1.0:
		return Vector3.ZERO
	var length := segment.length()
	var phase := clampf(minf(u,1.0-u)*length/.035,0.0,1.0)
	var grad := (Vector2(-offset.y,offset.x)-u*Vector2(segment.y,-segment.x))/denominator
	grad *= (1.0 if u<=.5 else -1.0)*length*6.0*phase*(1.0-phase)/.035
	return Vector3(phase*phase*(3.0-2.0*phase),grad.x,grad.y)

# x = signed height, yz = its slope, excluding existing source envelope.
static func field(point: Vector2,wall: Dictionary,limits: PackedFloat32Array,radius: float,shade: Vector3) -> Vector3:
	if shade.x<=0.0 or limits.size()!=RAYS*2:
		return Vector3.ZERO
	var center: Vector2 = wall.center
	var direct := point-center
	var result := Vector3.ZERO
	for edge in range(2):
		var endpoint: Vector2 = wall.a if edge==0 else wall.b
		var delta := point-endpoint
		var incoming := center.distance_to(endpoint)
		var outgoing := delta.length()
		var length := incoming+outgoing
		if radius<incoming or length>MAX_PATH or outgoing<.00001 or absf(length-radius)>.10:
			continue
		var phase := clampf((limit_at(delta,limits,edge)-outgoing)/STEP,0.0,1.0)
		if phase<=0.0:
			continue
		var mask := phase*phase*(3.0-2.0*phase)
		var direction := delta/outgoing
		var mask_gradient := -direction*6.0*phase*(1.0-phase)/STEP
		var excess := maxf(0.0,length-direct.length())
		var attenuation := .25*exp(-4.0*excess-1.5*length)
		var gain := attenuation*shade.x*mask
		var gain_gradient := attenuation*(Vector2(shade.y,shade.z)*mask+shade.x*mask_gradient)+gain*(-5.5*direction+4.0*direct.normalized())
		var a := (length-radius)/.014
		var b := (length-radius+.027)/.019
		var crest := exp(-a*a)
		var trough := -.58*exp(-b*b)
		var height := .005*(crest+trough)
		var slope := .005*(-2.0*a*crest/.014-2.0*b*trough/.019)
		var grad := direction*slope*gain+height*gain_gradient
		result += Vector3(height*gain,grad.x,grad.y)
	return result
