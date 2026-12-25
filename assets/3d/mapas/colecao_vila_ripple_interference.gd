extends RefCounted
## V63: bounded, signed cosmetic wave field. A single material composites
## all contributing sources before lighting. No authority over water or cargo.
const MAX_SOURCES := 4
const SECTORS := 16
const MAX_RADIUS := .45
const MAX_SLOPE := .45
const MAX_HEIGHT := .012
const MIN_DEPTH := .005
const Reflection = preload("res://assets/3d/mapas/colecao_vila_ripple_reflection.gd")
const Boundary = preload("res://assets/3d/mapas/colecao_vila_ripple_boundary_material.gd")
const ReflectionGradient = preload("res://assets/3d/mapas/colecao_vila_ripple_reflection_gradient.gd")
const PathMask = preload("res://assets/3d/mapas/colecao_vila_ripple_path_mask.gd")
const Diffraction = preload("res://assets/3d/mapas/colecao_vila_ripple_diffraction.gd")
const EdgeMask = preload("res://assets/3d/mapas/colecao_vila_ripple_diffraction_mask.gd")
# Cosmetic anisotropy from supplied surface velocity, independent of
# centre transport. Never stretch the shoreline mask.
const MAX_FLOW_SPEED := .65
const MAX_STRETCH := .22

static func flow_parameters(value: Variant) -> Vector3:
	if not value is Vector2 or not value.is_finite():
		return Vector3(1,0,0)
	var speed: float = minf(value.length(),MAX_FLOW_SPEED)
	if speed<.000001:
		return Vector3(1,0,0)
	var axis: Vector2 = value.normalized()
	return Vector3(axis.x,axis.y,MAX_STRETCH*speed/MAX_FLOW_SPEED)

static func flow_metric(point: Vector2,flow: Vector3) -> Vector3:
	var axis := Vector2(flow.x,flow.y)
	var factor := 1.0+flow.z
	var parallel := point.dot(axis)
	var stretched := point+axis*parallel*(1.0/factor-1.0)
	var r := stretched.length()
	var gradient := (point+axis*parallel*(1.0/(factor*factor)-1.0))/maxf(r,.0001)
	return Vector3(r,gradient.x,gradient.y)

# Optional angular crest radii and attenuation, sampled at sector midpoints.
# Invalid or absent profiles preserve the original circular field.
static func angular_profile(value: Variant,radius: float) -> PackedVector2Array:
	var result := PackedVector2Array()
	for i in range(SECTORS):
		var sample := Vector2(radius,1.0)
		if value is PackedVector2Array and value.size()==SECTORS and value[i].is_finite():
			sample = Vector2(clampf(value[i].x,0.0,MAX_RADIUS),clampf(value[i].y,0.0,1.0))
		result.append(sample)
	return result

# Cubic interpolation gives a continuous first derivative at every sector
# midpoint. zw contain the angular derivatives of radius and attenuation.
static func angular_gradient(point: Vector2,profile: PackedVector2Array) -> Vector4:
	var index := fposmod(atan2(point.y,point.x)/TAU*float(SECTORS)-.5,float(SECTORS))
	var left := floori(index)
	var t := index-float(left)
	var a := profile[left]
	var b := profile[(left+1)%SECTORS]
	var value := a.lerp(b,t*t*(3.0-2.0*t))
	var derivative := (b-a)*(6.0*t*(1.0-t)*float(SECTORS)/TAU)
	return Vector4(value.x,value.y,derivative.x,derivative.y)

static func angular_sample(point: Vector2,profile: PackedVector2Array) -> Vector2:
	var sample := angular_gradient(point,profile)
	return Vector2(sample.x,sample.y)

static func prepare_sources(origin: Vector3, candidates: Array) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	if not origin.is_finite():
		return result
	for source in candidates:
		var at: Vector3 = source.get("center",Vector3.INF)
		var caps: PackedFloat32Array = source.get("sectors",PackedFloat32Array())
		var radius := float(source.get("radius",0.0))
		var strength := float(source.get("strength",0.0))
		var age := float(source.get("age",0.0))
		var lifetime := float(source.get("lifetime",0.0))
		if not at.is_finite() or absf(at.y-origin.y)>.025 or caps.size()!=SECTORS:
			continue
		if not is_finite(radius) or not is_finite(strength) or not is_finite(age) or not is_finite(lifetime) or lifetime<=0.0 or age<0.0 or age>=lifetime or radius<0.0 or radius>MAX_RADIUS+.1:
			continue
		var offset := Vector2(at.x-origin.x,at.z-origin.z)
		if offset.length()>MAX_RADIUS*2.0:
			continue
		var safe := PackedFloat32Array()
		for cap in caps:
			safe.append(clampf(cap,0.0,MAX_RADIUS) if is_finite(cap) else 0.0)
		var envelope := clampf(strength,0.0,1.0)*(1.0-smoothstep(.10,1.0,age/lifetime))
		if envelope<=.0001:
			continue
		var wall: Dictionary = source.get("wall",{})
		var reflection := {}
		if not wall.is_empty():
			var base := Vector2(origin.x,origin.z)
			var a: Vector2 = wall.get("a",Vector2.INF)
			var b: Vector2 = wall.get("b",Vector2.INF)
			if wall.has("material"):
				reflection = Boundary.prepare(offset,a-base,b-base,String(wall.material))
				if not reflection.is_empty():
					var properties: Vector2 = Boundary.MATERIALS[String(wall.material)]
					reflection.oblique_loss = properties.y
			else:
				reflection = Reflection.prepare(offset,a-base,b-base,float(wall.get("reflectivity",0.0)))
		var path_limits := PackedFloat32Array()
		path_limits.resize(PathMask.RAYS)
		path_limits.fill(PathMask.MAX_PATH)
		var supplied: Variant = source.get("path_limits")
		if supplied is PackedFloat32Array:
			path_limits.fill(0.0)
			if supplied.size()==PathMask.RAYS:
				for j in range(PathMask.RAYS):
					path_limits[j] = clampf(supplied[j],0.0,PathMask.MAX_PATH) if is_finite(supplied[j]) else 0.0
		var diffraction := {}
		var edge_limits := PackedFloat32Array()
		edge_limits.resize(32)
		edge_limits.fill(0.0)
		if source.get("diffraction_enabled",false) and not wall.is_empty():
			var base := Vector2(origin.x,origin.z)
			diffraction = Diffraction.prepare(offset,Vector2(wall.get("a",Vector2.INF))-base,Vector2(wall.get("b",Vector2.INF))-base)
			var supplied_edges: Variant = source.get("edge_limits")
			if supplied_edges is PackedFloat32Array and supplied_edges.size()==32:
				for j in range(32):
					edge_limits[j] = clampf(supplied_edges[j],0.0,.49) if is_finite(supplied_edges[j]) else 0.0
		result.append({"diffraction":diffraction,"edge_limits":edge_limits,"path_limits":path_limits,"reflection":reflection,"offset":offset,"radius":radius,"amplitude":envelope,"caps":safe,"order":result.size(),"flow":flow_parameters(source.get("flow",Vector2.ZERO)),"angular":angular_profile(source.get("angular"),radius)})
	# Retain the strongest contributors, with stable input order for ties.
	result.sort_custom(func(a,b):return int(a.order)<int(b.order) if float(a.amplitude)==float(b.amplitude) else float(a.amplitude)>float(b.amplitude))
	result.resize(mini(result.size(),MAX_SOURCES))
	return result

static func bank_factor(p: Vector2,caps: PackedFloat32Array) -> float:
	var r := p.length()
	var step := TAU/float(SECTORS)
	var angle := fposmod(atan2(p.y,p.x),TAU)
	var sector := mini(SECTORS-1,floori(angle/step))
	var f := angle/step-float(sector)
	var cap := float(caps[sector])
	var left := minf(cap,caps[posmod(sector-1,SECTORS)])
	var right := minf(cap,caps[(sector+1)%SECTORS])
	var shore := lerpf(left,cap,smoothstep(0.0,.32,f))
	shore = lerpf(shore,right,smoothstep(.68,1.0,f))
	shore = minf(shore,cap*cos(step*.5)/maxf(cos((f-.5)*step),.01))
	return smoothstep(0.0,.045,shore-r)

# A signed, damped Gaussian crest/trough pair with analytic radial slope.
# Units: height in metres, slope dimensionless.
static func packet(distance: float,radius: float,amplitude: float) -> Vector2:
	var a := (distance-radius)/.014
	var b := (distance-radius+.027)/.019
	var crest := exp(-a*a)
	var trough := -.58*exp(-b*b)
	return Vector2(crest+trough,-2.0*a*crest/.014-2.0*b*trough/.019)*(.005*amplitude)

# Smoothly truncate negligible Gaussian tails, including taper derivative.
# Zero selects the untruncated reference for diagnostics.
static func windowed_gaussian(x: float,cutoff: float) -> Vector2:
	var distance := absf(x)
	if cutoff>0.0 and distance>=cutoff:
		return Vector2.ZERO
	var value := exp(-x*x)
	var derivative := -2.0*x*value
	if cutoff>0.0 and distance>cutoff-1.0:
		var t := cutoff-distance
		var taper := t*t*(3.0-2.0*t)
		derivative = derivative*taper-value*6.0*t*(1.0-t)*signf(x)
		value *= taper
	return Vector2(value,derivative)

static func packet_windowed(distance: float,radius: float,amplitude: float,cutoff: float) -> Vector2:
	var a := windowed_gaussian((distance-radius)/.014,cutoff)
	var b := windowed_gaussian((distance-radius+.027)/.019,cutoff)*-.58
	return Vector2(a.x+b.x,a.y/.014+b.y/.019)*(.005*amplitude)

static func detail_cutoff(distance: float) -> float:
	return lerpf(5.0,4.0,smoothstep(8.0,24.0,distance)) if is_finite(distance) else 5.0

static func evaluate(point: Vector2,sources: Array,cutoff: float = 0.0) -> Vector3:
	var height := 0.0
	var slope := Vector2.ZERO
	for source in sources:
		var delta: Vector2 = point-source.offset
		var metric := flow_metric(delta,source.get("flow",Vector3(1,0,0)))
		var edge := bank_factor(delta,source.caps)
		var front := angular_gradient(delta,source.angular)
		var sample := packet_windowed(metric.x,front.x,float(source.amplitude),cutoff)
		var angular := Vector2(-delta.y,delta.x)/maxf(delta.length_squared(),.00000001)
		var shade := EdgeMask.shadow_gradient(point,source.diffraction)
		height += sample.x*front.y*edge*(1.0-shade.x)
		# Chain rule for both directional travel time and attenuation.
		slope += (((Vector2(metric.y,metric.z)-angular*front.z)*sample.y*front.y+angular*front.w*sample.x)*(1.0-shade.x)-Vector2(shade.y,shade.z)*sample.x*front.y)*edge
		if shade.x>0.0:
			var secondary := EdgeMask.field(point,source.diffraction,source.edge_limits,float(source.radius),shade)*float(source.amplitude)
			height += secondary.x
			slope += Vector2(secondary.y,secondary.z)
		var reflection: Dictionary = source.get("reflection",{})
		var reflected := ReflectionGradient.sample(point,reflection,float(source.radius))
		if reflected.y>0.0 and edge>0.0:
			var direction := (point-Vector2(reflection.image)).normalized()
			var image_delta := point-Vector2(reflection.image)
			var phase := clampf((PathMask.limit_at(image_delta,source.path_limits)-reflected.x)/.025,0.0,1.0)
			var mask := phase*phase*(3.0-2.0*phase)
			var mask_gradient := -direction*(6.0*phase*(1.0-phase)/.025)
			var bounce := packet_windowed(reflected.x,float(source.radius),float(source.amplitude),cutoff)
			height += bounce.x*reflected.y*edge*mask
			slope += ((direction*bounce.y*reflected.y+Vector2(reflected.z,reflected.w)*bounce.x)*mask+mask_gradient*bounce.x*reflected.y)*edge
	slope = slope.limit_length(MAX_SLOPE)
	return Vector3(clampf(height,-MAX_HEIGHT,MAX_HEIGHT),slope.x,slope.y)

static func make_material(sources: Array) -> ShaderMaterial:
	var shader := Shader.new()
	shader.code = """
shader_type spatial;
render_mode cull_disabled, depth_draw_never, diffuse_burley, specular_schlick_ggx;
uniform int source_count = 0;
uniform bool compartment_active = false;
uniform bool compartment_gpu_active = false;
uniform sampler2D compartment_gpu_field : filter_nearest, repeat_disable;
uniform bool compartment_gpu_gradients = false;
uniform bool compartment_gpu_cells = false;
uniform bool compartment_gpu_temporal = false;
uniform bool compartment_gpu_cubic = false;
uniform bool compartment_gpu_conservative = false;
uniform bool compartment_gpu_conservative_compact = false;
uniform float compartment_gpu_sample_dt = 0.0;
uniform float compartment_gpu_alpha = 1.0;
uniform sampler2D compartment_gpu_previous : filter_nearest, repeat_disable;
uniform sampler2D compartment_gpu_cell_stencils : filter_nearest, repeat_disable;
uniform sampler2D compartment_gpu_stencils : filter_nearest, repeat_disable;
uniform int circulation_count = 0;
uniform int foam_count = 0;
uniform vec4 foam_patches[8];
uniform vec4 foam_shapes[8];
uniform float foam_fragments[8];
uniform float foam_ages[8];
uniform vec2 foam_strains[8];
uniform float foam_packing[8];
uniform bool foam_bubbles_enabled = false;
uniform bool foam_film_enabled = false;
uniform bool foam_curvature_enabled = false;
uniform bool foam_network_enabled = false;
uniform int foam_quality = 2;
uniform float foam_bubble_phase = 0.0;
uniform int foam_bank_count = 0;
uniform vec4 foam_bank_lines[8];
uniform vec4 foam_bank_weights[8];
uniform int foam_trail_count = 0;
uniform vec4 foam_trail_lines[24];
uniform vec4 foam_trail_limits[24];
uniform vec4 foam_trail_weights[24];
uniform vec4 circulation_loops[4];
uniform float circulation_phase = 0.0;
uniform bool compartment_shore_active = false;
uniform float compartment_surface = 0.0;
uniform float packet_cutoff = 5.0;
// Optional signed second-order field, in composite-local metres.
uniform bool echo_active = false;
uniform bool resonance_active = false;
uniform bool resonance_2d_active = false;
uniform vec4 resonance_2d_frame = vec4(0.0,0.0,1.0,0.0);
uniform vec2 resonance_2d_size = vec2(1.0);
uniform vec4 resonance_2d_modes[8];
uniform vec4 resonance_frame = vec4(0.0,0.0,1.0,0.0);
uniform vec2 resonance_size = vec2(1.0);
uniform vec3 resonance_amplitudes = vec3(0.0);
uniform sampler2D echo_field : filter_nearest, repeat_disable;
uniform vec4 echo_bounds = vec4(0.0,0.0,1.0,1.0);
uniform vec4 waves[4];
uniform vec3 flows[4];
uniform float banks[64];
uniform vec2 angular_profiles[64];
uniform vec4 reflection_walls[4];
uniform vec4 reflection_data[4];
uniform float reflection_roughness[4];
uniform float reflection_limits[128];
uniform vec4 diffraction_walls[4];
uniform int diffraction_active[4];
uniform float diffraction_limits[128];
varying vec2 local_xz;
varying vec3 compartment_field;
varying vec2 compartment_shore;
// Monotone Hermite in height units: limit the signed tangent sum
// to three times the secant. The cubic Bezier control points then
// stay ordered between the endpoints (no artificial extrema).
float bounded_height(vec2 a,vec2 b,float t,float dt) {
	float d = b.x-a.x;
	if (abs(d)<1e-10) { return mix(a.x,b.x,t); }
	float u = clamp(a.y*dt/d,0.0,3.0);
	float v = clamp(b.y*dt/d,0.0,3.0);
	float scale = min(1.0,3.0/max(u+v,0.00001));
	float p = t*t;
	float q = p*t;
	float h = a.x+d*((-2.0*q+3.0*p)+(q-2.0*p+t)*u*scale+(q-p)*v*scale);
	return clamp(h,min(a.x,b.x),max(a.x,b.x));
}
void vertex() {
	local_xz = VERTEX.xz;
	compartment_field = vec3(0.0);
	compartment_shore = UV;
	if (compartment_active) {
		if (compartment_gpu_active) {
			vec3 field;
			if (compartment_gpu_cells) {
				int sample_id = int(UV2.x+0.5);
				field = vec3(0.0);
				int terms = int(texelFetch(compartment_gpu_cell_stencils,ivec2(0,sample_id),0).r+0.5);
				for (int j=1;j<17;j++) {
					if (j>terms) { break; }
					vec4 term = texelFetch(compartment_gpu_cell_stencils,ivec2(j,sample_id),0);
					int cell_id = int(term.x+0.5);
					ivec2 at = ivec2(cell_id%256,cell_id/256);
					vec4 current = texelFetch(compartment_gpu_field,at,0);
					float h = current.x;
					if (compartment_gpu_temporal) {
						vec2 previous = texelFetch(compartment_gpu_previous,at,0).rg;
						float t = clamp(compartment_gpu_alpha,0.0,1.0);
						if (compartment_gpu_conservative) {
							// De Casteljau, with ordered endpoint controls.
							float c1 = current.z;
							float c2 = current.w;
							if (compartment_gpu_conservative_compact) {
								c1 = texelFetch(compartment_gpu_field,ivec2(cell_id,1),0).r;
								c2 = texelFetch(compartment_gpu_field,ivec2(cell_id,2),0).r;
							}
							float p = mix(previous.x,c1,t);
							float q = mix(c1,c2,t);
							float r = mix(c2,current.x,t);
							h = mix(mix(p,q,t),mix(q,r,t),t);
						} else {
							h = compartment_gpu_cubic ? bounded_height(previous,current.xy,t,compartment_gpu_sample_dt) : mix(previous.x,current.x,t);
						}
					}
					field += h*term.yzw;
				}
			} else if (compartment_gpu_gradients) {
				int sample_id = int(UV2.x+0.5);
				field = vec3(texelFetch(compartment_gpu_field,ivec2(sample_id%256,sample_id/256),0).r,0.0,0.0);
				int terms = int(texelFetch(compartment_gpu_stencils,ivec2(0,sample_id),0).r+0.5);
				for (int j=1;j<10;j++) {
					if (j>terms) { break; }
					vec3 term = texelFetch(compartment_gpu_stencils,ivec2(j,sample_id),0).rgb;
					int neighbor_id = int(term.x+0.5);
					float h = texelFetch(compartment_gpu_field,ivec2(neighbor_id%256,neighbor_id/256),0).r;
					field.yz += h*term.yz;
				}
			} else {
				field = texelFetch(compartment_gpu_field,ivec2(VERTEX_ID%256,VERTEX_ID/256),0).rgb;
			}
			VERTEX.y = compartment_surface+field.x;
			NORMAL = normalize(vec3(-field.y,1.0,-field.z));
		}
		compartment_field = vec3(VERTEX.y-compartment_surface,-NORMAL.xz/max(NORMAL.y,0.0001));
	}
}
float bank_factor(vec2 p,int index) {
	float r = length(p);
	float step = 6.28318530718/16.0;
	float a = mod(atan(p.y,p.x)+6.28318530718,6.28318530718);
	int s = min(15,int(floor(a/step)));
	float f = a/step-float(s);
	float cap = banks[index*16+s];
	float left = min(cap,banks[index*16+(s+15)%16]);
	float right = min(cap,banks[index*16+(s+1)%16]);
	float shore = mix(left,cap,smoothstep(0.0,0.32,f));
	shore = mix(shore,right,smoothstep(0.68,1.0,f));
	shore = min(shore,cap*cos(step*0.5)/max(cos((f-0.5)*step),0.01));
	return smoothstep(0.0,0.045,shore-r);
}
// Finite segment image-source reflection. Reflection is optional per source.
vec4 reflection_path(vec2 p, int i) {
	vec4 info = reflection_data[i];
	if (info.z<=0.0 || waves[i].z<info.w) { return vec4(0.0); }
	vec2 a = reflection_walls[i].xy;
	vec2 b = reflection_walls[i].zw;
	vec2 image = waves[i].xy-2.0*info.xy*info.w;
	vec2 path = p-image;
	float distance = length(path);
	float denom = dot(path,info.xy);
	if (dot(p-a,info.xy)<-0.00001 || distance<0.00001 || distance>0.49 || denom<0.00001) { return vec4(0.0); }
	float t = dot(a-image,info.xy)/denom;
	vec2 axis = b-a;
	float u = dot(image+path*t-a,axis)/max(dot(axis,axis),0.0000000001);
	if (t<0.0 || t>1.00001 || u<0.0 || u>1.0) { return vec4(0.0); }
	vec2 direction = path/distance;
	vec2 tangent = normalize(axis);
	float end_phase = clamp(min(u,1.0-u)*length(axis)/0.025,0.0,1.0);
	float taper = end_phase*end_phase*(3.0-2.0*end_phase);
	vec2 end_gradient = (t*tangent-info.xy*t*dot(path,tangent)/denom)*(u>0.5 ? -1.0 : 1.0);
	vec2 taper_gradient = end_gradient*(6.0*end_phase*(1.0-end_phase)/0.025);
	float cosine = clamp(denom/distance,0.0,1.0);
	float loss = reflection_roughness[i];
	float coherent = 1.0-loss*(1.0-cosine);
	vec2 coherent_gradient = (info.xy-direction*cosine)*(loss/distance);
	float attenuation = info.z*exp(-2.0*distance);
	float gain = attenuation*taper*coherent;
	vec2 gain_gradient = attenuation*(taper_gradient*coherent+taper*coherent_gradient)-2.0*gain*direction;
	return vec4(distance,gain,gain_gradient);
}
float cross2(vec2 a,vec2 b) { return a.x*b.y-a.y*b.x; }
vec3 shadow_gradient(vec2 p,int i) {
	if (diffraction_active[i]==0) { return vec3(0.0); }
	vec2 a = diffraction_walls[i].xy;
	vec2 segment = diffraction_walls[i].zw-a;
	vec2 ray = p-waves[i].xy;
	vec2 offset = a-waves[i].xy;
	float denom = cross2(ray,segment);
	if (abs(denom)<0.00001) { return vec3(0.0); }
	float t = cross2(offset,segment)/denom;
	float u = cross2(offset,ray)/denom;
	if (t<=0.00001 || t>=0.99999 || u<=0.0 || u>=1.0) { return vec3(0.0); }
	float len = length(segment);
	float phase = clamp(min(u,1.0-u)*len/0.035,0.0,1.0);
	vec2 grad = (vec2(-offset.y,offset.x)-u*vec2(segment.y,-segment.x))/denom;
	grad *= (u<=0.5 ? 1.0 : -1.0)*len*6.0*phase*(1.0-phase)/0.035;
	return vec3(phase*phase*(3.0-2.0*phase),grad);
}
vec3 edge_field(vec2 p,int i,vec3 shade) {
	vec3 result = vec3(0.0);
	if (shade.x<=0.0) { return result; }
	vec2 direct = p-waves[i].xy;
	for (int e=0;e<2;e++) {
		vec2 endpoint = e==0 ? diffraction_walls[i].xy : diffraction_walls[i].zw;
		vec2 delta = p-endpoint;
		float incoming = length(waves[i].xy-endpoint);
		float outgoing = length(delta);
		float len = incoming+outgoing;
		if (waves[i].z<incoming || len>0.49 || outgoing<0.00001 || abs(len-waves[i].z)>0.10) { continue; }
		float index = mod(atan(delta.y,delta.x)/6.28318530718*16.0+16.0,16.0);
		int ray = int(floor(index));
		int base = i*32+e*16;
		float cap = min(diffraction_limits[base+ray],diffraction_limits[base+(ray+1)%16]);
		float phase = clamp((cap-outgoing)/0.025,0.0,1.0);
		if (phase<=0.0) { continue; }
		float mask = phase*phase*(3.0-2.0*phase);
		vec2 direction = delta/outgoing;
		vec2 mask_gradient = -direction*6.0*phase*(1.0-phase)/0.025;
		float attenuation = 0.25*exp(-4.0*max(0.0,len-length(direct))-1.5*len);
		float gain = attenuation*shade.x*mask;
		vec2 gain_gradient = attenuation*(shade.yz*mask+shade.x*mask_gradient)+gain*(-5.5*direction+4.0*direct/max(length(direct),0.00001));
		float a = (len-waves[i].z)/0.014;
		float b = (len-waves[i].z+0.027)/0.019;
		float crest = exp(-a*a);
		float trough = -0.58*exp(-b*b);
		float height = 0.005*(crest+trough);
		float slope = 0.005*(-2.0*a*crest/0.014-2.0*b*trough/0.019);
		result += vec3(height*gain,direction*slope*gain+height*gain_gradient);
	}
	return result;
}
// x = value; y = derivative with respect to normalized distance.
vec2 windowed_gaussian(float x) {
	float distance = abs(x);
	if (packet_cutoff>0.0 && distance>=packet_cutoff) { return vec2(0.0); }
	float value = exp(-x*x);
	float derivative = -2.0*x*value;
	if (packet_cutoff>0.0 && distance>packet_cutoff-1.0) {
		float t = packet_cutoff-distance;
		float taper = t*t*(3.0-2.0*t);
		derivative = derivative*taper-value*6.0*t*(1.0-t)*sign(x);
		value *= taper;
	}
	return vec2(value,derivative);
}
// Four texels, as before: R=height, G/B=monotone nodal derivatives.
vec2 echo_hermite(float a,float b,float da,float db,float t) {
	float q = t*t;
	float c = q*t;
	return vec2((2.0*c-3.0*q+1.0)*a+(-2.0*c+3.0*q)*b+(c-2.0*q+t)*da+(c-q)*db,(6.0*q-6.0*t)*(a-b)+(3.0*q-4.0*t+1.0)*da+(3.0*q-2.0*t)*db);
}
vec3 echo_reconstruct(vec3 a,vec3 b,vec3 c,vec3 d,vec2 f) {
	vec2 lo = echo_hermite(a.r,b.r,a.g,b.g,f.x);
	vec2 hi = echo_hermite(c.r,d.r,c.g,d.g,f.x);
	vec2 dz0 = echo_hermite(a.b,b.b,0.0,0.0,f.x);
	vec2 dz1 = echo_hermite(c.b,d.b,0.0,0.0,f.x);
	vec2 value = echo_hermite(lo.x,hi.x,dz0.x,dz1.x,f.y);
	vec2 dx = echo_hermite(lo.y,hi.y,dz0.y,dz1.y,f.y);
	return vec3(value.x,dx.x,value.y);
}
// Two bounded populations of bubble rims, in metric surface coordinates.
float bubble_hash(vec2 cell) {
	return fract(sin(dot(cell,vec2(127.1,311.7)))*43758.5453);
}
// Fixed jittered centres produce unequal polygonal cells. Each film is
// evaluated from both adjacent centres, so the rupture phase is shared.
vec2 network_site(vec2 id) {
	return id+vec2(0.5)+0.44*(vec2(bubble_hash(id+vec2(5.0,17.0)),bubble_hash(id+vec2(31.0,11.0)))-0.5);
}
float network_wall(vec2 grid,float aa,float rupture) {
	vec2 base = floor(grid);
	vec2 owner = base;
	vec2 nearest = network_site(base);
	float best = dot(nearest-grid,nearest-grid);
	for (int y=-1;y<=1;y++) {
		for (int x=-1;x<=1;x++) {
			vec2 id = base+vec2(float(x),float(y));
			vec2 site = network_site(id);
			float d = dot(site-grid,site-grid);
			if (d<best) {
				best = d;
				nearest = site;
				owner = id;
			}
		}
	}
	float wall = 0.0;
	for (int y=-1;y<=1;y++) {
		for (int x=-1;x<=1;x++) {
			if (x==0 && y==0) { continue; }
			vec2 id = owner+vec2(float(x),float(y));
			vec2 site = network_site(id);
			vec2 delta = site-nearest;
			float distance_to_film = abs(dot(grid-(site+nearest)*0.5,normalize(delta)));
			if (distance_to_film>=0.012+aa) { continue; }
			float line = 1.0-smoothstep(0.012,0.012+aa,distance_to_film);
			// Commutative edge key gives the same phase on either side.
			float seed = bubble_hash(owner+id+abs(owner-id)*vec2(13.0,37.0));
			float life = smoothstep(0.05,0.28,0.5+0.5*cos(foam_bubble_phase+seed*6.2831853));
			wall = max(wall,line*mix(1.0,life,rupture));
		}
	}
	return wall;
}
vec3 bubble_population(vec2 point, float pitch, float footprint, float rupture, vec2 strain, float packing, bool detailed_network) {
	// Exactly the previous unresolved limit, without hashes or transforms.
	if (footprint>=pitch*0.45) { return vec3(0.24,0.0,0.0); }
	vec2 grid = point/pitch;
	vec2 cell = floor(grid);
	float seed = bubble_hash(cell);
	vec2 jitter = vec2(bubble_hash(cell+vec2(19.0,7.0)),bubble_hash(cell+vec2(3.0,41.0)))-0.5;
	float radius = mix(0.16,0.34,seed);
	vec2 offset = fract(grid)-0.5-jitter*0.18;
	// Symmetric determinant-one transform, with unchanged bubble centres.
	float magnitude = min(length(strain),0.35);
	float stretch = 1.0+0.55*magnitude;
	vec2 axis2 = strain/max(length(strain),0.0001);
	float mean_scale = 0.5*(stretch+1.0/stretch);
	float anis = 0.5*(1.0/stretch-stretch);
	mat2 warp = mat2(vec2(mean_scale+anis*axis2.x,anis*axis2.y),vec2(anis*axis2.y,mean_scale-anis*axis2.x));
	offset = warp*offset;
	float r = length(offset);
	float aa = clamp(footprint/pitch,0.015,0.18);
	float rim = 1.0-smoothstep(0.035,0.035+aa,abs(r-radius));
	float life = smoothstep(0.08,0.22,0.5+0.5*cos(foam_bubble_phase+seed*6.2831853));
	float survival = mix(1.0,life,rupture);
	rim *= survival;
	// Dense foam shares polygonal film boundaries. Crossfade a stationary
	// staggered hexagonal lattice instead of moving individual centres.
	if (packing>0.001) {
		vec2 spacing = vec2(1.0,1.7320508);
		vec2 a = mod(grid+spacing*0.5,spacing)-spacing*0.5;
		vec2 b = mod(grid,spacing)-spacing*0.5;
		vec2 h = dot(a,a)<dot(b,b) ? a : b;
		h = abs(h);
		float hex = max(h.x,dot(h,vec2(0.5,0.8660254)));
		float wall = (1.0-smoothstep(0.012,0.012+aa,abs(0.5-hex)))*survival;
		if (foam_network_enabled && detailed_network) {
			float irregular = 1.0-smoothstep(0.16,0.45,footprint/pitch);
			wall = mix(wall,network_wall(grid,aa,rupture),irregular);
		}
		rim = mix(rim,wall,clamp(packing,0.0,1.0));
	}
	float unresolved = smoothstep(0.13,0.45,footprint/pitch);
	vec2 dome_slope = vec2(0.0);
	if (foam_curvature_enabled) {
		// Gradient of a compact quartic cap, zero at centre and edge.
		// Never extends into a neighbouring lattice cell.
		vec2 radial = offset/max(radius,0.0001);
		float inside = max(0.0,1.0-dot(radial,radial));
		dome_slope = -(warp*radial)*inside*0.75*survival*(1.0-unresolved)*(1.0-packing*0.65);
	}
	return vec3(mix(rim,0.24,unresolved),dome_slope);
}
// Approximate thin-film colour in three wavelength bands. This is a
// bounded tint of the lit surface, not emission or spectral ray tracing.
vec3 film_colour(float thickness, float cosine_view) {
	float optical_path = 2.0*1.33*thickness*sqrt(max(0.0,1.0-(1.0-cosine_view*cosine_view)/(1.33*1.33)));
	return 0.5+0.5*cos(6.2831853*optical_path/vec3(650.0,530.0,460.0)+3.14159265);
}
void fragment() {
	float h = compartment_field.x;
	float bubble_footprint = max(length(dFdx(local_xz)),length(dFdy(local_xz)));
	vec2 slope = compartment_field.yz;
	for (int i=0;i<4;i++) {
		if (i>=source_count) { break; }
		vec2 d = local_xz-waves[i].xy;
		vec2 axis = flows[i].xy;
		float factor = 1.0+flows[i].z;
		float parallel = dot(d,axis);
		vec2 stretched = d+axis*parallel*(1.0/factor-1.0);
		float r = length(stretched);
		vec2 radial = (d+axis*parallel*(1.0/(factor*factor)-1.0))/max(r,0.0001);
		float sector = mod(atan(d.y,d.x)/6.28318530718*16.0-0.5+16.0,16.0);
		int left = int(floor(sector));
		float t = fract(sector);
		vec2 left_sample = angular_profiles[i*16+left];
		vec2 right_sample = angular_profiles[i*16+(left+1)%16];
		vec2 angular = mix(left_sample,right_sample,t*t*(3.0-2.0*t));
		vec2 angular_derivative = (right_sample-left_sample)*6.0*t*(1.0-t)*16.0/6.28318530718;
		float a = (r-angular.x)/0.014;
		float b = (r-angular.x+0.027)/0.019;
		float gain = 0.005*waves[i].w*bank_factor(d,i);
		vec3 shade = shadow_gradient(local_xz,i);
		if (gain>0.0 && (packet_cutoff<=0.0 || abs(a)<packet_cutoff || abs(b)<packet_cutoff)) {
			vec2 crest = windowed_gaussian(a);
			vec2 trough = -0.58*windowed_gaussian(b);
			float height = crest.x+trough.x;
			float derivative = crest.y/0.014+trough.y/0.019;
			vec2 angle_gradient = vec2(-d.y,d.x)/max(dot(d,d),0.00000001);
			h += height*gain*angular.y*(1.0-shade.x);
			slope += (((radial-angle_gradient*angular_derivative.x)*derivative*angular.y+angle_gradient*angular_derivative.y*height)*(1.0-shade.x)-shade.yz*height*angular.y)*gain;
		}
		if (shade.x>0.0) {
			vec3 secondary = edge_field(local_xz,i,shade)*waves[i].w;
			h += secondary.x;
			slope += secondary.yz;
		}
		vec4 reflected = vec4(0.0);
		if (gain>0.0) { reflected = reflection_path(local_xz,i); }
		if (reflected.y>0.0) {
			float ra = (reflected.x-waves[i].z)/0.014;
			float rb = (reflected.x-waves[i].z+0.027)/0.019;
			if (packet_cutoff>0.0 && abs(ra)>=packet_cutoff && abs(rb)>=packet_cutoff) { continue; }
			vec2 image = waves[i].xy-2.0*reflection_data[i].xy*reflection_data[i].w;
			vec2 direction = (local_xz-image)/max(reflected.x,0.00001);
			float ray_index = mod(atan(direction.y,direction.x)/6.28318530718*32.0+32.0,32.0);
			int ray = int(floor(ray_index));
			float cap = min(reflection_limits[i*32+ray],reflection_limits[i*32+(ray+1)%32]);
			float phase = clamp((cap-reflected.x)/0.025,0.0,1.0);
			float mask = phase*phase*(3.0-2.0*phase);
			vec2 mask_gradient = -direction*(6.0*phase*(1.0-phase)/0.025);
			if (mask<=0.0) { continue; }
			vec2 rc = windowed_gaussian(ra);
			vec2 rt = -0.58*windowed_gaussian(rb);
			float height = rc.x+rt.x;
			float derivative = rc.y/0.014+rt.y/0.019;
			h += height*gain*reflected.y*mask;
			slope += ((direction*derivative*reflected.y+reflected.zw*height)*mask+mask_gradient*height*reflected.y)*gain;
		}
	}
	if (echo_active) {
		vec2 uv = (local_xz-echo_bounds.xy)/echo_bounds.zw;
		if (all(greaterThanEqual(uv,vec2(0.0))) && all(lessThanEqual(uv,vec2(1.0)))) {
			ivec2 dims = textureSize(echo_field,0);
			vec2 grid = uv*vec2(dims-ivec2(1));
			ivec2 cell = min(ivec2(floor(grid)),dims-ivec2(2));
			vec2 f = grid-vec2(cell);
			vec3 a = texelFetch(echo_field,cell,0).rgb;
			vec3 b = texelFetch(echo_field,cell+ivec2(1,0),0).rgb;
			vec3 c = texelFetch(echo_field,cell+ivec2(0,1),0).rgb;
			vec3 d = texelFetch(echo_field,cell+ivec2(1,1),0).rgb;
			vec3 reconstructed = echo_reconstruct(a,b,c,d,f);
			float eh = reconstructed.x;
			vec2 es = reconstructed.yz*vec2(dims-ivec2(1))/echo_bounds.zw;
			// Compact support with zero height AND derivative at each edge.
			vec2 width = min(vec2(0.04),echo_bounds.zw*0.25);
			vec2 distance = min(uv,vec2(1.0)-uv)*echo_bounds.zw;
			vec2 phase = clamp(distance/width,vec2(0.0),vec2(1.0));
			vec2 fade = phase*phase*(3.0-2.0*phase);
			vec2 derivative = 6.0*phase*(1.0-phase)/width*sign(vec2(0.5)-uv);
			float support = fade.x*fade.y;
			h += eh*support;
			slope += es*support+eh*vec2(derivative.x*fade.y,derivative.y*fade.x);
		}
	}
	if (resonance_active) {
		vec2 axis = resonance_frame.zw;
		vec2 tangent = vec2(-axis.y,axis.x);
		vec2 rel = local_xz-resonance_frame.xy;
		float x = dot(rel,axis);
		float y = dot(rel,tangent);
		if (x>=0.0 && x<=resonance_size.x && abs(y)<=resonance_size.y*0.5) {
			vec3 k = vec3(1.0,2.0,3.0)*3.14159265359/resonance_size.x;
			float rh = dot(resonance_amplitudes,cos(k*x));
			float rx = -dot(resonance_amplitudes*k,sin(k*x));
			float width = min(0.04,resonance_size.y*0.25);
			float t = clamp((resonance_size.y*0.5-abs(y))/width,0.0,1.0);
			float fade = t*t*(3.0-2.0*t);
			float dy = -sign(y)*6.0*t*(1.0-t)/width;
			h += rh*fade;
			slope += axis*rx*fade+tangent*rh*dy;
		}
	}
	if (resonance_2d_active) {
		vec2 axis = resonance_2d_frame.zw;
		vec2 tangent = vec2(-axis.y,axis.x);
		vec2 rel = local_xz-resonance_2d_frame.xy;
		vec2 p = vec2(dot(rel,axis),dot(rel,tangent));
		if (all(greaterThanEqual(p,vec2(0.0))) && all(lessThanEqual(p,resonance_2d_size))) {
			float rh = 0.0;
			vec2 grad = vec2(0.0);
			for (int j=0;j<8;j++) {
				vec4 mode = resonance_2d_modes[j];
				vec2 phase = mode.xy*p;
				vec2 co = cos(phase);
				vec2 si = sin(phase);
				rh += mode.z*co.x*co.y;
				grad -= mode.z*mode.xy*si*co.yx;
			}
			h += rh;
			slope += axis*grad.x+tangent*grad.y;
		}
	}
	// Compact rotating micro-normal perturbations, not added water volume.
	for (int j=0;j<4;j++) {
		if (j>=circulation_count || !compartment_active) { break; }
		vec4 loop = circulation_loops[j];
		vec2 p = (local_xz-loop.xy)/max(loop.z,0.0001);
		float r = length(p);
		if (r<1.0 && r>0.0001) {
			vec2 radial = p/r;
			vec2 tangent = vec2(-radial.y,radial.x);
			float envelope = smoothstep(0.0,0.25,r)*(1.0-smoothstep(0.65,1.0,r));
			float phase = 12.0*r+2.0*atan(p.y,p.x)-sign(loop.w)*circulation_phase;
			float micro = 0.075*abs(loop.w)*envelope*sin(phase);
			slope += micro*(radial+sign(loop.w)*0.55*tangent);
		}
	}
	h = clamp(h,-0.012,0.012);
	slope *= min(1.0,0.45/max(length(slope),0.0001));
	vec3 n = normalize(vec3(-slope.x,1.0,-slope.y));
	NORMAL = normalize((VIEW_MATRIX*vec4(n,0.0)).xyz);
	ALBEDO = mix(vec3(0.16,0.23,0.24),vec3(0.34,0.43,0.45),smoothstep(-0.006,0.006,h));
	ROUGHNESS = compartment_shore_active ? mix(0.34,0.16,smoothstep(0.005,0.035,compartment_shore.y)) : 0.16;
	METALLIC = 0.0;
	SPECULAR = 0.5;
	float fresnel = pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),3.0);
	ALPHA = clamp((abs(h)*65.0+length(slope)*0.55)*mix(0.65,1.0,fresnel),0.0,0.56);
	float foam = 0.0;
	float foam_rupture = 0.0;
	float foam_maturity = 0.0;
	float packing = 0.0;
	vec2 foam_strain = vec2(0.0);
	for (int j=0;j<8;j++) {
		if (!compartment_active || j>=foam_count) { break; }
		vec4 patch = foam_patches[j];
		vec4 shape = foam_shapes[j];
		vec2 relative = local_xz-patch.xy;
		vec2 p = vec2(dot(relative,shape.xy),dot(relative,vec2(-shape.y,shape.x)))/max(shape.zw,vec2(0.0001));
		float r = length(p);
		float flecks = 0.55+0.45*sin(p.x*18.0+sin(p.y*13.0))*sin(p.y*17.0);
		float broken = smoothstep(0.42,0.82,flecks);
		flecks = mix(flecks,broken,foam_fragments[j]);
		float coverage = patch.w*(1.0-smoothstep(0.3,1.0,r))*flecks;
		if (coverage>foam) {
			foam_rupture = foam_fragments[j];
			foam_maturity = foam_ages[j];
			foam_strain = foam_strains[j];
			packing = foam_packing[j];
		}
		foam = max(foam,coverage);
	}
	// Each historical segment stays inside its certified cell. Segments
	// split on an open face meet at the exact recorded crossing point.
	for (int j=0;j<24;j++) {
		if (!compartment_active || j>=foam_trail_count) { break; }
		vec4 clip = foam_trail_limits[j];
		if (any(greaterThan(abs(local_xz-clip.xy),clip.zw))) { continue; }
		vec4 line = foam_trail_lines[j];
		vec4 weight = foam_trail_weights[j];
		float radius = max(weight.x,weight.z);
		if (any(lessThan(local_xz,min(line.xy,line.zw)-vec2(radius))) ||
			any(greaterThan(local_xz,max(line.xy,line.zw)+vec2(radius)))) { continue; }
		vec2 d = line.zw-line.xy;
		float t = clamp(dot(local_xz-line.xy,d)/max(dot(d,d),0.000000000001),0.0,1.0);
		float r = length(local_xz-line.xy-t*d)/max(mix(weight.x,weight.z,t),0.00005);
		float ribbon = (1.0-smoothstep(0.25,1.0,r))*mix(weight.y,weight.w,t);
		if (ribbon>foam) {
			foam_maturity = 0.0;
			foam_rupture = 0.0;
			foam_strain = vec2(0.0);
			packing = 0.0;
		}
		foam = max(foam,ribbon);
	}
	float bank_foam = 0.0;
	for (int j=0;j<8;j++) {
		if (!compartment_active || j>=foam_bank_count) { break; }
		vec4 line = foam_bank_lines[j];
		vec2 delta = line.zw-line.xy;
		vec2 relative = local_xz-line.xy;
		float t = dot(relative,delta)/max(dot(delta,delta),0.000000000001);
		if (t<0.0 || t>1.0) { continue; }
		float width = max(foam_bank_weights[j].x,0.00001);
		float r = length(relative-t*delta)/width;
		// No rounded cap beyond the certified solid portion of the face.
		float texture = 0.82+0.18*sin(local_xz.x*740.0+sin(local_xz.y*530.0));
		float coverage = foam_bank_weights[j].y*(1.0-smoothstep(0.25,1.0,r))*texture;
		if (coverage>max(bank_foam,foam)) {
			foam_maturity = foam_bank_weights[j].z;
			foam_strain = vec2(0.0);
			packing = foam_bank_weights[j].w;
		}
		bank_foam = max(bank_foam,coverage);
	}
	foam = max(foam,bank_foam);
	float film_rim = 0.0;
	vec2 bubble_slope = vec2(0.0);
	if (foam_bubbles_enabled && compartment_active && foam>0.001) {
		float rupture = foam_rupture*(1.0-clamp(bank_foam/max(foam,0.001),0.0,1.0));
		vec3 coarse = vec3(0.24,0.0,0.0);
		vec3 fine = coarse;
		if (foam_quality>0) {
			coarse = bubble_population(local_xz,0.0028,bubble_footprint,rupture,foam_strain,packing,true);
			fine = bubble_population(local_xz+vec2(0.00073,0.00041),0.00125,bubble_footprint,rupture*0.55,foam_strain,packing*.5,foam_quality>=2);
		}
		float rims = max(coarse.x,fine.x*0.65);
		bubble_slope = coarse.yz+fine.yz*0.45;
		// Crossfade fixed populations rather than rescaling their lattice:
		// aging does not slide bubble centres through stationary foam.
		float age = clamp(foam_maturity,0.0,1.0);
		if (age>0.001) {
			vec3 merged = vec3(0.24,0.0,0.0);
			if (foam_quality>0) {
				merged = bubble_population(local_xz+vec2(0.0017,0.0009),0.0046,bubble_footprint,rupture*0.8,foam_strain,packing,foam_quality>=2);
			}
			rims = mix(rims,max(merged.x,coarse.x*0.35),age);
			bubble_slope = mix(bubble_slope,merged.yz+coarse.yz*0.25,age);
		}
		film_rim = rims;
		// Cosmetic drainage: thinning film exposes more underlying water.
		foam *= mix(0.50,1.0,rims)*mix(1.0,0.68,age);
		bank_foam *= mix(0.67,1.0,rims)*mix(1.0,0.82,age);
	}
	ALBEDO = mix(ALBEDO,vec3(0.78,0.84,0.81),foam*0.8);
	ALBEDO = mix(ALBEDO,vec3(0.88,0.89,0.83),bank_foam*0.45);
	ROUGHNESS = mix(ROUGHNESS,0.65,foam);
	if (foam_quality>0 && foam_curvature_enabled && foam_bubbles_enabled && compartment_active && foam>0.001 && dot(bubble_slope,bubble_slope)>0.0) {
		vec2 micro = bubble_slope*foam*0.75;
		micro *= min(1.0,0.20/max(length(micro),0.0001));
		vec3 curved = normalize(vec3(-slope.x-micro.x,1.0,-slope.y-micro.y));
		NORMAL = normalize((VIEW_MATRIX*vec4(curved,0.0)).xyz);
	}
	if (foam_quality>0 && foam_film_enabled && foam_bubbles_enabled && compartment_active && foam>0.001 && bubble_footprint<0.0012) {
		float detail = 1.0-smoothstep(0.00025,0.0012,bubble_footprint);
		float cos_view = clamp(dot(NORMAL,VIEW),0.0,1.0);
		float thickness = mix(620.0,140.0,clamp(foam_maturity,0.0,1.0));
		thickness *= mix(0.88,1.12,bubble_hash(floor(local_xz/0.0028)));
		vec3 tint = film_colour(thickness,cos_view);
		float rim_weight = foam*film_rim*detail;
		float optical = rim_weight*mix(0.25,0.65,fresnel);
		ALBEDO = mix(ALBEDO,ALBEDO*mix(vec3(0.72),vec3(1.10),tint),optical);
		ROUGHNESS = mix(ROUGHNESS,0.22,rim_weight*0.65);
		SPECULAR = mix(SPECULAR,0.65,rim_weight);
	}
	ALPHA = max(ALPHA,foam*0.48);
	if (compartment_shore_active) {
		ALPHA *= smoothstep(0.0,0.035,compartment_shore.x);
	}
}
"""
	var material := ShaderMaterial.new()
	material.shader = shader
	material.render_priority = 2
	update_material(material,sources)
	return material

static func update_material(material: ShaderMaterial,sources: Array) -> void:
	var waves := PackedVector4Array()
	var flows := PackedVector3Array()
	var banks := PackedFloat32Array()
	var angular := PackedVector2Array()
	var walls := PackedVector4Array()
	var reflections := PackedVector4Array()
	var roughness := PackedFloat32Array()
	var path_limits := PackedFloat32Array()
	var edge_walls := PackedVector4Array()
	var edge_active := PackedInt32Array()
	var edge_limits := PackedFloat32Array()
	for i in range(MAX_SOURCES):
		if i<sources.size():
			var source: Dictionary = sources[i]
			waves.append(Vector4(source.offset.x,source.offset.y,source.radius,source.amplitude))
			flows.append(source.get("flow",Vector3(1,0,0)))
			banks.append_array(source.caps)
			angular.append_array(source.angular)
			path_limits.append_array(source.path_limits)
			edge_limits.append_array(source.edge_limits)
			var barrier: Dictionary = source.diffraction
			edge_active.append(int(not barrier.is_empty()))
			edge_walls.append(Vector4.ZERO if barrier.is_empty() else Vector4(barrier.a.x,barrier.a.y,barrier.b.x,barrier.b.y))
			var reflection: Dictionary = source.get("reflection",{})
			if reflection.is_empty():
				walls.append(Vector4.ZERO)
				reflections.append(Vector4.ZERO)
				roughness.append(0.0)
			else:
				walls.append(Vector4(reflection.a.x,reflection.a.y,reflection.b.x,reflection.b.y))
				reflections.append(Vector4(reflection.normal.x,reflection.normal.y,reflection.reflectivity,reflection.distance))
				roughness.append(float(reflection.get("oblique_loss",0.0)))
		else:
			waves.append(Vector4.ZERO)
			flows.append(Vector3(1,0,0))
			walls.append(Vector4.ZERO)
			reflections.append(Vector4.ZERO)
			roughness.append(0.0)
			edge_active.append(0)
			edge_walls.append(Vector4.ZERO)
			for ray in range(PathMask.RAYS):
				path_limits.append(0.0)
				edge_limits.append(0.0)
			for sector in range(SECTORS):
				banks.append(0.0)
				angular.append(Vector2.ZERO)
	material.set_shader_parameter("source_count",mini(MAX_SOURCES,sources.size()))
	material.set_shader_parameter("waves",waves)
	material.set_shader_parameter("flows",flows)
	material.set_shader_parameter("banks",banks)
	material.set_shader_parameter("angular_profiles",angular)
	material.set_shader_parameter("reflection_walls",walls)
	material.set_shader_parameter("reflection_data",reflections)
	material.set_shader_parameter("reflection_roughness",roughness)
	material.set_shader_parameter("reflection_limits",path_limits)
	material.set_shader_parameter("diffraction_walls",edge_walls)
	material.set_shader_parameter("diffraction_active",edge_active)
	material.set_shader_parameter("diffraction_limits",edge_limits)
