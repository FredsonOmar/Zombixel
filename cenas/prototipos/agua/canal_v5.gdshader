shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled;

uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D planar_reflection : repeat_disable, filter_linear;
uniform bool planar_enabled = false;
uniform vec2 current_direction = vec2(0.0, 1.0);
uniform float current_velocity : hint_range(0.0, 2.0) = 0.42;
uniform float turbidity : hint_range(0.0, 2.0) = 0.55;
instance uniform vec4 obstacle = vec4(0.0); // XZ, radius, wake strength
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 absorption = vec3(3.2, 1.35, 0.82);
uniform vec4 scatter_color : source_color = vec4(0.08, 0.25, 0.28, 1.0);
uniform vec4 sky_color : source_color = vec4(0.65, 0.75, 0.82, 1.0);
uniform vec4 horizon_color : source_color = vec4(0.42, 0.48, 0.45, 1.0);
uniform vec3 sun_direction = vec3(-0.435, 0.788, -0.435);
uniform float sun_strength : hint_range(0.0, 3.0) = 0.9;
uniform float flow_speed : hint_range(0.0, 2.0) = 0.45;
uniform float wave_strength : hint_range(0.0, 1.0) = 0.65;
uniform float refraction_strength : hint_range(0.0, 1.0) = 0.55;
uniform float foam_strength : hint_range(0.0, 1.0) = 0.45;
uniform bool reflections_enabled = true;
uniform float geometric_amplitude : hint_range(0.0, 0.12) = 0.045;
uniform float roughness : hint_range(0.02, 0.35) = 0.045;
uniform float water_ior = 1.333;
uniform float reflection_distance = 8.0;
instance uniform vec4 ripple_event = vec4(0.0, 0.0, -1.0, 0.0); // world XZ, age in seconds, strength
// Full rectangle in world XZ; the same on every chunk.
instance uniform vec4 bank_bounds = vec4(0.0);
varying vec3 world_position;

float hash21(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0)), f.x), f.y);
}
vec3 reconstruct(vec2 uv, float depth, mat4 inverse_projection) {
	vec4 v = inverse_projection * vec4(uv * 2.0 - 1.0, depth, 1.0);
	return v.xyz / v.w;
}
vec2 project_uv(vec3 v, mat4 projection) {
	vec4 c = projection * vec4(v, 1.0);
	return c.xy / c.w * 0.5 + 0.5;
}
bool in_screen(vec2 uv) {
	return all(greaterThan(uv, vec2(0.002))) && all(lessThan(uv, vec2(0.998)));
}
// Shared height function for geometry and optical normals. Noncommensurate wave vectors
// avoid the repeated lattice of the earlier sine-only normal field.
float shore_fade(vec2 p) {
	if (bank_bounds.z <= bank_bounds.x || bank_bounds.w <= bank_bounds.y) { return 1.0; }
	vec2 d = min(p-bank_bounds.xy,bank_bounds.zw-p);
	return smoothstep(0.24,0.72,min(d.x,d.y));
}
float wave_height(vec2 p,float t,float detail) {
	vec2 adv = p-normalize(current_direction+vec2(0.00001))*t*current_velocity;
	vec2 q = p+vec2(noise2(adv*0.51),noise2(adv*0.47+17.0))*1.25;
	float h = sin(dot(q,vec2(0.82,2.63))-t*1.8)*0.46
		+ sin(dot(q,vec2(-2.17,1.41))-t*2.13)*0.28
		+ sin(dot(q,vec2(3.83,4.91))-t*3.7)*0.16
		+ sin(dot(q,vec2(-6.32,7.77))-t*4.8)*0.07*detail
		+ sin(dot(q,vec2(9.13,3.71))-t*5.31)*0.03*detail;
	return h * geometric_amplitude * shore_fade(p);
}
float impact_height(vec2 p,float now) {
	float age = ripple_event.z;
	if (ripple_event.w <= 0.0 || age < 0.0 || age > 5.0) { return 0.0; }
	float d = length(p-ripple_event.xy);
	float ring = d-age*1.25;
	return sin(ring*15.0)*exp(-ring*ring*3.0-age*0.9)*ripple_event.w*0.025*shore_fade(p);
}
float wake_height(vec2 p,float t) {
	if (obstacle.z <= 0.0 || obstacle.w <= 0.0) { return 0.0; }
	vec2 d = p-obstacle.xy;
	vec2 axis = normalize(current_direction+vec2(0.00001));
	float down = dot(d,axis);
	float across = abs(dot(d,vec2(-axis.y,axis.x)));
	float spread = obstacle.z + max(0.0,down)*0.24;
	float offset = (across-spread)/0.20;
	float arms = exp(-offset*offset);
	float tail = smoothstep(0.0,obstacle.z,down)*exp(-max(0.0,down)*0.42);
	float bow_offset = (length(d)-obstacle.z-0.10)/0.23;
	float bow = exp(-bow_offset*bow_offset)*(1.0-smoothstep(-0.3,0.15,down));
	float waves = sin(down*11.0-t*6.0+across*5.0);
	return (arms*tail*waves*0.022+bow*0.010)*obstacle.w*shore_fade(p);
}
float surface_height(vec2 p,float t,float detail,float now) {
	return wave_height(p,t,detail)+impact_height(p,now)+wake_height(p,t);
}
vec2 water_slope(vec2 p,float t,float detail,float now) {
	float e = 0.035;
	float hx = surface_height(p+vec2(e,0.0),t,detail,now)-surface_height(p-vec2(e,0.0),t,detail,now);
	float hz = surface_height(p+vec2(0.0,e),t,detail,now)-surface_height(p-vec2(0.0,e),t,detail,now);
	vec2 q = p + vec2(noise2(p*0.81-t*0.17),noise2(p*0.67+t*0.11))*0.95;
	vec2 fine = vec2(0.7,-0.4)*sin(dot(q,vec2(8.7,-5.1))-t*5.7)*0.055;
	fine += vec2(-0.3,0.9)*sin(dot(q,vec2(4.3,10.9))-t*6.9)*0.042;
	return (vec2(hx,hz)/(2.0*e)*1.5+fine*detail)*wave_strength;
}
void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
	if (NORMAL.y > 0.8) {
		VERTEX.y += surface_height(wp.xz,TIME*flow_speed,0.0,TIME);
	}
	world_position = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
}
void fragment() {
	vec2 p = world_position.xz;
	float t = TIME * flow_speed;
	float footprint = max(length(dFdx(p)), length(dFdy(p)));
	float detail = 1.0 - smoothstep(0.06, 0.30, footprint);
	vec3 up_view = normalize((VIEW_MATRIX * vec4(0.0,1.0,0.0,0.0)).xyz);
	if (dot(NORMAL,up_view) < 0.8) { discard; }
	vec2 slope = water_slope(p,t,detail,TIME);
	vec3 n_world = normalize(vec3(-slope.x,1.0,-slope.y));
	vec3 n = normalize((VIEW_MATRIX * vec4(n_world,0.0)).xyz);
	// Orthographic rays are parallel; perspective rays converge at the camera.
	vec3 eye = PROJECTION_MATRIX[3][3] > 0.5 ? vec3(0.0,0.0,1.0) : normalize(VIEW);
	vec3 surface = VERTEX;
	float raw = textureLod(scene_depth, SCREEN_UV, 0.0).r;
	vec3 bottom = reconstruct(SCREEN_UV,raw,INV_PROJECTION_MATRIX);
	float thickness = clamp(surface.z-bottom.z,0.0,12.0);
	// Snell's law: estimate the submerged ray endpoint and project it back to screen.
	vec3 refracted_ray = refract(-eye,n,1.0/water_ior);
	float vertical_depth = clamp(world_position.y-(INV_VIEW_MATRIX*vec4(bottom,1.0)).y,0.0,3.0);
	vec3 ray_world_down = (INV_VIEW_MATRIX*vec4(refracted_ray,0.0)).xyz;
	float travel = vertical_depth/max(0.15,-ray_world_down.y);
	vec2 physical_uv = project_uv(surface+refracted_ray*travel,PROJECTION_MATRIX);
	vec2 refracted_uv = clamp(mix(SCREEN_UV,physical_uv,refraction_strength),vec2(0.002),vec2(0.998));
	vec3 shifted = reconstruct(refracted_uv,textureLod(scene_depth,refracted_uv,0.0).r,INV_PROJECTION_MATRIX);
	// Reject foreground silhouettes and samples outside the actual water rectangle.
	vec3 shifted_world = (INV_VIEW_MATRIX * vec4(shifted,1.0)).xyz;
	bool has_bounds = bank_bounds.z > bank_bounds.x && bank_bounds.w > bank_bounds.y;
	bool valid = shifted.z < surface.z - 0.008 && shifted_world.y < world_position.y + 0.015;
	if (has_bounds) {
		valid = valid && all(greaterThan(shifted_world.xz,bank_bounds.xy))
			&& all(lessThan(shifted_world.xz,bank_bounds.zw));
	}
	if (!valid) { refracted_uv = SCREEN_UV; shifted = bottom; }
	thickness = clamp(length(surface-shifted),0.0,12.0);
	vec3 floor_world = (INV_VIEW_MATRIX * vec4(shifted,1.0)).xyz;
	float blur = clamp(thickness*turbidity*2.0,0.0,2.0);
	vec3 transmitted = textureLod(scene_color,refracted_uv,blur).rgb;
	// Approximate focused light on shallow submerged surfaces, attenuated with depth.
	vec2 cp = floor_world.xz * 4.2;
	vec2 warp = vec2(noise2(cp*0.43+t*0.24),noise2(cp*0.37-t*0.21))*2.3;
	float c1 = sin(cp.x+warp.x+sin(cp.y*0.73-t)*1.5);
	float c2 = sin(cp.y+warp.y+sin(cp.x*0.59+t)*1.7);
	float caustic = pow(clamp(1.0-abs(c1+c2)*0.82,0.0,1.0),11.0);
	transmitted *= 1.0 + caustic * 0.32 * exp(-thickness*2.2) * detail;
	vec3 transmission = exp(-absorption * thickness);
	vec3 water = transmitted * transmission + scatter_color.rgb * (vec3(1.0)-transmission);

	vec3 ray = reflect(-eye,n);
	vec3 ray_world = normalize((INV_VIEW_MATRIX * vec4(ray,0.0)).xyz);
	vec3 reflection = mix(horizon_color.rgb,sky_color.rgb,smoothstep(0.0,0.8,ray_world.y));
	// Bounded screen-space ray march; off-screen/missing surfaces fall back to sky.
	if (planar_enabled) {
		// The reflected camera has opposite handedness along screen X.
		vec2 uv = vec2(1.0-SCREEN_UV.x,SCREEN_UV.y);
		vec2 perturb = n.xy-up_view.xy;
		uv += vec2(-perturb.x,perturb.y)*0.085;
		vec2 uv_safe = clamp(uv,vec2(0.003),vec2(0.997));
		float border = smoothstep(0.0,0.055,min(min(uv.x,uv.y),min(1.0-uv.x,1.0-uv.y)));
		reflection = mix(reflection,texture(planar_reflection,uv_safe).rgb,border);
	} else if (reflections_enabled && ray_world.y > 0.0) {
		float prev_gap = -1.0;
		for (int i=0; i<24; i++) {
			float distance = 0.10 + float(i)*reflection_distance/24.0;
			vec3 point = surface + n*0.035 + ray*distance;
			vec2 uv = project_uv(point,PROJECTION_MATRIX);
			if (!in_screen(uv)) { break; }
			float d = textureLod(scene_depth,uv,0.0).r;
			if (d <= 0.00001) { prev_gap = -1.0; continue; }
			vec3 hit = reconstruct(uv,d,INV_PROJECTION_MATRIX);
			float gap = hit.z-point.z;
			vec3 hit_world = (INV_VIEW_MATRIX*vec4(hit,1.0)).xyz;
			if (gap >= 0.0 && prev_gap < 0.0 && gap < 0.35 && hit_world.y > world_position.y+0.025) {
				float edge_fade = smoothstep(0.0,0.08,min(min(uv.x,uv.y),min(1.0-uv.x,1.0-uv.y)));
				reflection = mix(reflection,textureLod(scene_color,uv,0.0).rgb,edge_fade*0.90);
				break;
			}
			prev_gap = gap;
		}
	}
	// Exact dielectric Fresnel for an air-water boundary.
	float cos_i = clamp(dot(n,eye),0.001,1.0);
	float cos_t = sqrt(max(0.0,1.0-(1.0-cos_i*cos_i)/(water_ior*water_ior)));
	float rs = (cos_i-water_ior*cos_t)/(cos_i+water_ior*cos_t);
	float rp = (water_ior*cos_i-cos_t)/(water_ior*cos_i+cos_t);
	float fresnel = 0.5*(rs*rs+rp*rp);
	vec3 result = mix(water,reflection,fresnel);
	float alignment = max(0.0,dot(ray_world,normalize(sun_direction)));
	float alpha = max(0.035,roughness);
	float glint = pow(alignment,1.5/(alpha*alpha))*0.15 + pow(alignment,110.0)*0.014;
	result += vec3(1.0,0.91,0.73)*glint*sun_strength;

	// Sparse, advected patches of foam only where water contacts a bank.
	float foam = 0.0;
	if (has_bounds) {
		vec2 inside = min(p-bank_bounds.xy,bank_bounds.zw-p);
		float edge = max(0.0,min(inside.x,inside.y)-0.24);
		float patch = noise2(p*vec2(3.8,2.2)+vec2(0.0,-t*0.85));
		float lace = noise2(p*8.5+vec2(t*0.18,-t*1.5));
		float band = 1.0-smoothstep(0.06,0.25+patch*0.15,edge);
		foam = band*smoothstep(0.52,0.84,patch*0.68+lace*0.32)*foam_strength;
	}
	// Thin foam breaks into moving cells rather than a continuous painted edge.
	if (obstacle.z > 0.0 && obstacle.w > 0.0) {
		vec2 d = p-obstacle.xy;
		vec2 axis = normalize(current_direction+vec2(0.00001));
		float down = dot(d,axis);
		float across = abs(dot(d,vec2(-axis.y,axis.x)));
		float tail = smoothstep(0.05,0.45,down)*exp(-max(down,0.0)*0.65);
		float offset = (across-obstacle.z-max(down,0.0)*0.24)/0.12;
		float arms = exp(-offset*offset);
		float streak = smoothstep(0.48,0.83,noise2(p*vec2(6.0,3.0)-axis*t*1.6));
		foam = max(foam,tail*arms*streak*0.72*obstacle.w);
	}
	float bubbles = noise2(p*23.0+vec2(0.0,-t*1.7));
	foam *= mix(0.52,1.0,smoothstep(0.28,0.72,bubbles));
	result = mix(result,vec3(0.65,0.71,0.66),foam);
	ALBEDO = max(result,vec3(0.0));
	ALPHA = 1.0;
}
