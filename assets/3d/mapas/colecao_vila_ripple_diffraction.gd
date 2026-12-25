extends RefCounted
## V69: bounded secondary-source approximation for finite barriers.
## This is a cosmetic model, not a solution of the wave equation.
const MAX_PATH := .49
const SHADOW_WIDTH := .035
const PATH_STEP := .025
const MAX_EDGE_GAIN := .50
const EPS := .00001

static func prepare(center: Vector2,a: Vector2,b: Vector2) -> Dictionary:
	if not center.is_finite() or not a.is_finite() or not b.is_finite():
		return {}
	var segment := b-a
	var length := segment.length()
	if length<EPS or absf((center-a).cross(segment)/length)<EPS:
		return {}
	var closest := a+segment*clampf((center-a).dot(segment)/segment.length_squared(),0.0,1.0)
	if center.distance_to(closest)>MAX_PATH:
		return {}
	return {"center":center,"a":a,"b":b}

# Smoothly suppress the direct wave inside the geometric shadow. The
# transition is measured along the wall, not along an arbitrary angle.
static func shadow(point: Vector2,wall: Dictionary) -> float:
	if wall.is_empty() or not point.is_finite():
		return 0.0
	var center: Vector2 = wall.center
	var a: Vector2 = wall.a
	var segment: Vector2 = wall.b-a
	var ray := point-center
	var denom := ray.cross(segment)
	if absf(denom)<EPS:
		return 0.0
	var t := (a-center).cross(segment)/denom
	var u := (a-center).cross(ray)/denom
	if t<=EPS or t>=1.0-EPS or u<=0.0 or u>=1.0:
		return 0.0
	var clearance := minf(u,1.0-u)*segment.length()
	return smoothstep(0.0,SHADOW_WIDTH,clearance)

static func _wet_leg(a: Vector2,b: Vector2,wet_at: Callable) -> bool:
	var n := maxi(1,ceili(a.distance_to(b)/PATH_STEP))
	for i in range(n):
		if not bool(wet_at.call(a.lerp(b,(float(i)+.5)/float(n)))):
			return false
	return true

# Each endpoint is a delayed secondary source. Both legs must stay wet;
# the wall endpoint itself is excluded from sampling (it is the obstacle).
# Gains sum to at most half the direct amplitude lost to the shadow.
static func sample(point: Vector2,wall: Dictionary,radius: float,wet_at: Callable) -> Dictionary:
	var result := {"direct":0.0,"shadow":0.0,"paths":[]}
	if wall.is_empty() or not point.is_finite() or not is_finite(radius) or radius<0.0 or not wet_at.is_valid():
		return result
	var center: Vector2 = wall.center
	var direct_distance := center.distance_to(point)
	if direct_distance>MAX_PATH or not bool(wet_at.call(center)) or not bool(wet_at.call(point)):
		return result
	var shade := shadow(point,wall)
	result.shadow = shade
	if shade<1.0 and _wet_leg(center,point,wet_at):
		result.direct = 1.0-shade
	if shade<=EPS:
		return result
	for edge in [wall.a,wall.b]:
		var endpoint: Vector2 = edge
		var incoming := center.distance_to(endpoint)
		var outgoing := point.distance_to(endpoint)
		var length := incoming+outgoing
		if length>MAX_PATH or radius+EPS<incoming or outgoing<EPS:
			continue
		if not _wet_leg(center,endpoint,wet_at) or not _wet_leg(endpoint,point,wet_at):
			continue
		var excess := maxf(0.0,length-direct_distance)
		var gain := shade*MAX_EDGE_GAIN*.5*exp(-4.0*excess-1.5*length)
		result.paths.append({"edge":endpoint,"length":length,"gain":gain})
	return result

# Signed Gaussian crest/trough matches the interference module's packet.
# The direct wave and delayed edge waves combine before amplitude clipping.
static func height(point: Vector2,wall: Dictionary,radius: float,wet_at: Callable) -> float:
	var field := sample(point,wall,radius,wet_at)
	var direct_distance := point.distance_to(Vector2(wall.get("center",Vector2.ZERO)))
	var h := float(field.direct)*_packet(direct_distance,radius)
	for path in field.paths:
		h += float(path.gain)*_packet(float(path.length),radius)
	return clampf(h,-.012,.012)

static func _packet(distance: float,radius: float) -> float:
	var a := (distance-radius)/.014
	var b := (distance-radius+.027)/.019
	return .005*(exp(-a*a)-.58*exp(-b*b))
