shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled;

uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D planar_reflection : repeat_disable, filter_linear;
uniform bool planar_enabled = false;
uniform sampler2D flow_field : repeat_disable, filter_linear;
uniform bool flow_simulation_enabled = false;
uniform float micro_strength : hint_range(0.0, 1.0) = 0.52;
uniform float reflection_distortion : hint_range(0.0, 0.15) = 0.032;
uniform float suspended_sediment : hint_range(0.0, 1.0) = 0.28;
uniform float contact_foam_strength : hint_range(0.0, 1.0) = 0.65;
uniform float caustic_strength : hint_range(0.0, 1.0) = 0.42;
uniform float solar_glint_strength : hint_range(0.0, 1.0) = 0.45;
uniform float mean_water_level = -0.3475;
uniform vec4 sun_tint : source_color = vec4(1.0,0.94,0.83,1.0);
uniform float reflection_softness : hint_range(0.0, 2.0) = 0.75;
uniform float wind_exposure : hint_range(0.0, 1.0) = 0.55;
uniform bool trace_refraction = true;
uniform float rain_intensity : hint_range(0.0, 1.0) = 0.0;
uniform int refraction_steps : hint_range(4, 10) = 8;
uniform float contact_darkening : hint_range(0.0, 0.5) = 0.18;
uniform float surface_chop : hint_range(0.0, 1.0) = 0.44;
uniform vec3 sediment_extinction = vec3(0.48,0.56,0.85);
uniform vec4 sediment_tint : source_color = vec4(0.30,0.27,0.17,1.0);
uniform float sediment_strength : hint_range(0.0, 1.0) = 0.48;
uniform float sky_reflection_gain : hint_range(0.0, 1.0) = 0.65;
uniform float shadow_density : hint_range(0.0,1.0) = 0.65;
uniform bool directional_sky = false;
uniform sampler2D geometry_reflection : repeat_disable, filter_linear;
uniform vec4 cloud_light : source_color = vec4(0.94,0.95,0.91,1.0);
uniform vec4 cloud_shadow : source_color = vec4(0.46,0.55,0.65,1.0);
uniform float cloud_cover = 0.57;
uniform float readable_ripples : hint_range(0.0,1.0) = 0.20;
uniform bool filtered_environment = false;
uniform float environment_cloud_amount : hint_range(0.0,1.0) = 0.42;
uniform float wave_optical_detail : hint_range(0.0,1.0) = 0.52;
uniform bool physical_spectrum = false;
uniform bool transported_foam = false;
uniform bool integrated_underwater_light = false;
uniform float underwater_sun_fraction : hint_range(0.0,1.0) = 0.38;
uniform float underwater_ambient_fraction : hint_range(0.0,1.0) = 0.72;
uniform float particle_anisotropy : hint_range(0.0,0.8) = 0.36;
// Known preview pier bounds; analytic occlusion, not a general shadow map.
instance uniform vec4 optical_pier = vec4(0.0); // half width, half length, bottom Y, top Y
uniform float optical_bank_top = -0.01;
uniform float spectral_reference_depth : hint_range(0.08,3.0) = 0.67;
uniform float spectral_wind : hint_range(0.0,1.0) = 0.52;
uniform bool projected_planar = false;
uniform mat4 mirror_view_projection;
uniform bool geometry_mask_enabled = false;
uniform int diagnostic_stage = 0; // 1 mirror, 2 flat Fresnel, 3 refraction, 4 macro, 5 normals, 6 full, 7 normals RGB, 8 confidence
uniform float diagnostic_time = -1.0;
uniform float max_refraction_pixels = 4.0; // logical 640x360
uniform float max_reflection_pixels = 5.0;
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
// Same cloud distribution as the preview sky, evaluated along the reflected ray.
float sky_hash(vec2 p) {
	vec3 q=fract(vec3(p.xyx)*0.1031);
	q+=dot(q,q.yzx+33.33);
	return fract((q.x+q.y)*q.z);
}
float sky_noise(vec2 p) {
	vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
	return mix(mix(sky_hash(i),sky_hash(i+vec2(1,0)),f.x),mix(sky_hash(i+vec2(0,1)),sky_hash(i+vec2(1,1)),f.x),f.y);
}
float cloud_field(vec2 p) {
	float v=0.0,a=0.52;
	mat2 rot=mat2(vec2(0.8,0.6),vec2(-0.6,0.8));
	for(int i=0;i<5;i++){v+=sky_noise(p)*a;p=rot*p*2.03+vec2(13.7,7.2);a*=0.48;}
	return v;
}
vec3 reflected_sky(vec3 ray, float footprint) {
	float elevation=max(ray.y,0.0);
	vec3 base=mix(horizon_color.rgb,sky_color.rgb,pow(elevation,0.48));
	float sun_dot=max(dot(ray,normalize(sun_direction)),0.0);
	base+=sun_tint.rgb*pow(sun_dot,18.0)*0.12*sun_strength;
	if(ray.y>0.008){
		vec2 p=ray.xz/(ray.y+0.18)*2.9+vec2(17.1,9.2);
		float density=cloud_field(p);
		float threshold=mix(0.74,0.30,cloud_cover);
		float width=0.035+min(0.07,footprint*0.45);
		float mask=smoothstep(threshold-width,threshold+0.12+width,density);
		float neighbor=cloud_field(p+normalize(sun_direction.xz+vec2(0.001))*0.22);
		float rim=clamp((density-neighbor)*4.5+0.48,0.0,1.0);
		vec3 cloud=mix(cloud_shadow.rgb,cloud_light.rgb,rim);
		cloud+=sun_tint.rgb*pow(sun_dot,24.0)*0.16*sun_strength;
		base=mix(base,cloud,mask*smoothstep(0.008,0.18,ray.y));
	}
	return base;
}
// Band-limited environmental radiance. Only low frequencies of the cloud field
// are retained; the lobe is intentionally broad rather than a sharp texture warp.
float cloud_lowpass(vec2 p) {
	float v=0.0,a=0.52;
	mat2 rot=mat2(vec2(0.8,0.6),vec2(-0.6,0.8));
	for(int i=0;i<3;i++){v+=sky_noise(p)*a;p=rot*p*2.03+vec2(13.7,7.2);a*=0.48;}
	return v/0.889408;
}
vec3 environmental_radiance(vec3 d,float lod) {
	float elevation=max(d.y,0.0);
	vec3 base=mix(horizon_color.rgb,sky_color.rgb,pow(elevation,0.48));
	vec2 p=d.xz/(elevation+0.32)*2.9+vec2(17.1,9.2);
	float radius=0.18+lod*0.75;
	float c=cloud_lowpass(p)*0.40;
	c+=0.15*(cloud_lowpass(p+vec2(radius,0))+cloud_lowpass(p-vec2(radius,0))+cloud_lowpass(p+vec2(0,radius))+cloud_lowpass(p-vec2(0,radius)));
	float mask=smoothstep(mix(0.70,0.27,cloud_cover)-0.14,mix(0.70,0.27,cloud_cover)+0.24,c);
	vec3 cloud=mix(cloud_shadow.rgb,cloud_light.rgb,clamp(c*0.9+0.10,0.0,1.0));
	return mix(base,cloud,mask*environment_cloud_amount*smoothstep(0.02,0.25,elevation));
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
// Directional gravity-wave spectrum. Frequencies approximate sqrt(g*k),
// with the shared artistic time scale applied by the caller.
vec2 wave_axis() {
	return normalize(current_direction+vec2(0.00001));
}
vec2 spectrum_coords(vec2 p,float t) {
	vec2 axis = wave_axis();
	vec2 q = vec2(dot(p,vec2(axis.y,-axis.x)),dot(p,axis));
	return q-vec2(0.0,t*current_velocity);
}
// Linear finite-depth gravity-capillary dispersion, SI units (m, s).
// Reference depth is constant per water body: varying omega by pixel would
// accumulate artificial phase gradients. The local solver handles bathymetry.
float physical_omega(float k) {
	return sqrt((9.81*k+0.000072*k*k*k)*tanh(k*max(0.08,spectral_reference_depth)));
}
// Returns height, derivative in cross-stream direction, derivative downstream.
vec3 physical_band(vec2 q,vec2 k,float amplitude,float phase,float seconds,float footprint) {
	float kn=length(k);
	float omega=physical_omega(kn);
	float angle=dot(q,k)-(omega+k.y*current_velocity)*seconds+phase;
	float filter_weight=1.0-smoothstep(0.65,2.5,kn*footprint);
	float a=amplitude*filter_weight;
	return vec3(a*sin(angle),a*k*cos(angle));
}
vec3 physical_spectrum_sample(vec2 p,float seconds,float footprint,bool optical) {
	vec2 axis=wave_axis();
	vec2 q=vec2(dot(p,vec2(axis.y,-axis.x)),dot(p,axis));
	vec3 h=physical_band(q,vec2(0.62,2.11),0.31,0.4,seconds,footprint);
	h+=physical_band(q,vec2(-1.21,3.68),0.21,2.1,seconds,footprint);
	h+=physical_band(q,vec2(2.74,1.33),0.16,4.5,seconds,footprint);
	h+=physical_band(q,vec2(-4.22,2.73),0.11,1.6,seconds,footprint);
	h+=physical_band(q,vec2(2.43,5.81),0.075,5.7,seconds,footprint);
	h+=physical_band(q,vec2(-5.12,5.42),0.055,3.2,seconds,footprint);
	if(optical){
		// Short wind waves are optical normals only, not sub-grid displacement.
		vec3 short_waves=physical_band(q,vec2(4.8,11.6),0.045,0.9,seconds,footprint);
		short_waves+=physical_band(q,vec2(-8.2,14.3),0.028,2.8,seconds,footprint);
		short_waves+=physical_band(q,vec2(12.9,22.4),0.012,4.8,seconds,footprint);
		short_waves+=physical_band(q,vec2(-22.3,31.1),0.006,1.7,seconds,footprint);
		h+=short_waves*mix(0.35,1.15,spectral_wind)*micro_strength;
	}
	// Exact smooth shoreline derivative for the rectangular domain.
	float fade=shore_fade(p);
	vec2 fade_grad=vec2(0.0);
	if(bank_bounds.z>bank_bounds.x && bank_bounds.w>bank_bounds.y){
		vec2 lo=p-bank_bounds.xy, hi=bank_bounds.zw-p, d=min(lo,hi);
		float r=clamp((min(d.x,d.y)-0.24)/0.48,0.0,1.0);
		float df=6.0*r*(1.0-r)/0.48;
		fade_grad=d.x<d.y ? vec2(lo.x<hi.x ? df : -df,0.0) : vec2(0.0,lo.y<hi.y ? df : -df);
	}
	vec2 grad=(vec2(axis.y,-axis.x)*h.y+axis*h.z)*fade+h.x*fade_grad;
	return vec3(h.x*fade,grad)*geometric_amplitude;
}
// Hessian of the four dominant gravity modes. World-axis rotation does not
// change the determinant of the local sun-ray Jacobian.
vec3 physical_curvature_band(vec2 q,vec2 k,float amplitude,float phase,float seconds,float footprint) {
	float kn=length(k);
	float theta=dot(q,k)-(physical_omega(kn)+k.y*current_velocity)*seconds+phase;
	float a=-amplitude*sin(theta)*(1.0-smoothstep(0.65,2.5,kn*footprint));
	return a*vec3(k.x*k.x,k.y*k.y,k.x*k.y);
}
float physical_focusing(vec2 p,float seconds,float depth,float footprint) {
	vec2 axis=wave_axis();
	vec2 q=vec2(dot(p,vec2(axis.y,-axis.x)),dot(p,axis));
	vec3 curvature=physical_curvature_band(q,vec2(0.62,2.11),0.31,0.4,seconds,footprint);
	curvature+=physical_curvature_band(q,vec2(-1.21,3.68),0.21,2.1,seconds,footprint);
	curvature+=physical_curvature_band(q,vec2(2.74,1.33),0.16,4.5,seconds,footprint);
	curvature+=physical_curvature_band(q,vec2(-4.22,2.73),0.11,1.6,seconds,footprint);
	curvature*=geometric_amplitude*shore_fade(p);
	float scale=depth*(1.0-1.0/water_ior);
	float det=(1.0+scale*curvature.x)*(1.0+scale*curvature.y)-(scale*curvature.z)*(scale*curvature.z);
	return clamp(1.0/max(0.65,det)-1.0,-0.25,0.42);
}
float spectral_height(vec2 q,float seconds,float detail) {
	float h = sin(dot(q,vec2(0.62,2.11))-seconds*4.64)*0.38;
	h += sin(dot(q,vec2(-1.21,3.68))-seconds*6.16)*0.24;
	h += sin(dot(q,vec2(2.74,1.33))-seconds*5.46)*0.16;
	h += sin(dot(q,vec2(-4.22,2.73))-seconds*7.02)*0.10;
	h += sin(dot(q,vec2(6.13,5.92))-seconds*9.15)*0.075*detail;
	h += sin(dot(q,vec2(-8.39,7.63))-seconds*10.55)*0.045*detail;
	return h;
}
float wave_height(vec2 p,float t,float detail) {
	vec2 q = spectrum_coords(p,t);
	float envelope = 0.75+0.48*noise2(q*0.29+vec2(4.2,-t*0.11));
	vec2 warp = vec2(noise2(q*0.31),noise2(q*0.34+17.0))-0.5;
	return spectral_height(q+warp*0.45,t*1.25,detail)*geometric_amplitude*envelope*shore_fade(p);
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
vec4 sample_flow(vec2 p) {
	if (!flow_simulation_enabled) { return vec4(0.0); }
	vec2 size = max(bank_bounds.zw-bank_bounds.xy,vec2(0.01));
	vec2 uv = clamp((p-bank_bounds.xy)/size,vec2(0.0),vec2(1.0));
	return textureLod(flow_field,uv,0.0);
}
float surface_height(vec2 p,float t,float detail,float now) {
	return wave_height(p,t,detail)+ (flow_simulation_enabled ? sample_flow(p).r : impact_height(p,now)+wake_height(p,t));
}
float analytic_height(vec2 p,float t,float detail,float now) {
	return wave_height(p,t,detail)+(flow_simulation_enabled ? 0.0 : impact_height(p,now)+wake_height(p,t));
}
vec2 water_slope(vec2 p,float t,float detail,float now) {
	// Closed-form spectral slope, using the same phases as the geometric displacement.
	// The slowly varying warp/envelope derivatives are neglected; near the bank use the
	// original finite difference to retain the derivative of the shoreline fade.
	vec2 axis = wave_axis();
	vec2 q0 = spectrum_coords(p,t);
	float envelope = 0.75+0.48*noise2(q0*0.29+vec2(4.2,-t*0.11));
	vec2 warp0 = vec2(noise2(q0*0.31),noise2(q0*0.34+17.0))-0.5;
	vec2 c = q0+warp0*0.45;
	float seconds = t*1.25;
	vec2 k1=vec2(0.62,2.11), k2=vec2(-1.21,3.68), k3=vec2(2.74,1.33);
	vec2 k4=vec2(-4.22,2.73), k5=vec2(6.13,5.92), k6=vec2(-8.39,7.63);
	vec2 g = k1*cos(dot(c,k1)-seconds*4.64)*0.38;
	g += k2*cos(dot(c,k2)-seconds*6.16)*0.24;
	g += k3*cos(dot(c,k3)-seconds*5.46)*0.16;
	g += k4*cos(dot(c,k4)-seconds*7.02)*0.10;
	g += (k5*cos(dot(c,k5)-seconds*9.15)*0.075+k6*cos(dot(c,k6)-seconds*10.55)*0.045)*detail;
	vec2 gradient = (vec2(axis.y,-axis.x)*g.x+axis*g.y)*geometric_amplitude*envelope*shore_fade(p);
	if (!flow_simulation_enabled || shore_fade(p)<0.999) {
		float e = 0.035;
		float hx = analytic_height(p+vec2(e,0.0),t,detail,now)-analytic_height(p-vec2(e,0.0),t,detail,now);
		float hz = analytic_height(p+vec2(0.0,e),t,detail,now)-analytic_height(p-vec2(0.0,e),t,detail,now);
		gradient = vec2(hx,hz)/(2.0*e);
	}
	vec2 q = p + vec2(noise2(p*0.81-t*0.17),noise2(p*0.67+t*0.11))*0.95;
	vec2 fine = vec2(0.7,-0.4)*sin(dot(q,vec2(8.7,-5.1))-t*5.7)*0.055;
	fine += vec2(-0.3,0.9)*sin(dot(q,vec2(4.3,10.9))-t*6.9)*0.042;
	// Advected capillary waves at two rotated scales. Filter as the pixel footprint grows.
	vec2 ad = p-normalize(current_direction+vec2(0.00001))*t*current_velocity;
	vec2 warp = vec2(noise2(ad*1.47),noise2(ad*1.89+11.0));
	vec2 q2 = ad+warp*0.38;
	float m1 = sin(dot(q2,vec2(19.7,12.4))-t*9.3);
	float m2 = sin(dot(q2,vec2(-13.4,27.6))-t*12.7);
	float m3 = sin(dot(q2,vec2(35.2,-9.8))-t*15.1);
	vec2 capillary = vec2(0.68,0.44)*m1+vec2(-0.38,0.79)*m2*0.66+vec2(0.91,-0.26)*m3*0.33;
	float gust = mix(0.28,1.0,smoothstep(0.18,0.82,noise2(ad*0.35+vec2(t*0.08,4.5)))) * wind_exposure;
	float micro_filter = detail*detail*detail;
	// Wind-aligned short ripples, independently advected from the gravity waves.
	vec2 small = spectrum_coords(p,t*1.8);
	float w = noise2(small*0.83+vec2(1.7,-t*0.2));
	float short_phase = dot(small,vec2(8.4,23.1))+w*2.8-t*8.7;
	float short_cross = dot(small,vec2(-17.4,14.3))-w*1.6-t*10.4;
	vec2 wind_ripples = vec2(0.36,0.93)*cos(short_phase)*0.052+vec2(-0.78,0.63)*cos(short_cross)*0.029;
	capillary += wind_ripples/0.045*0.65;
	return (gradient*(1.0+surface_chop*0.24)+fine*detail*(0.55+gust*0.45)+capillary*0.045*micro_strength*micro_filter*gust)*wave_strength+sample_flow(p).gb;
}
// Randomized rainfall in world coordinates; overlapping rings with independent ages.
vec2 rain_slope(vec2 p,float seconds,float footprint) {
	vec2 result = vec2(0.0);
	if (rain_intensity <= 0.001 || footprint > 0.22) { return result; }
	vec2 q = p*2.4;
	vec2 cell = floor(q);
	for (int y=-1;y<=1;y++) {
		for (int x=-1;x<=1;x++) {
			vec2 id = cell+vec2(float(x),float(y));
			float seed = hash21(id+19.7);
			float clock = seconds*mix(0.7,1.4,seed)+hash21(id+7.4);
			float cycle = floor(clock);
			float age = fract(clock);
			vec2 center = id+vec2(hash21(id+cycle*1.71),hash21(id+cycle*2.43+21.3));
			vec2 v = (q-center)/2.4;
			float r = length(v);
			float ring = r-age*0.33;
			float envelope = exp(-ring*ring*1250.0)*sin(age*3.14159265)*exp(-age*1.8);
			float enabled = step(seed,rain_intensity);
			result += v/max(r,0.01)*sin(ring*95.0)*envelope*enabled;
		}
	}
	return result*0.14*(1.0-smoothstep(0.04,0.18,footprint));
}
// Ray/box intersection, with a finite segment and safe parallel-axis handling.
float optical_box_hit(vec3 origin,vec3 direction,vec3 lo,vec3 hi,float max_dist) {
	vec3 sign_dir=mix(vec3(-1.0),vec3(1.0),greaterThanEqual(direction,vec3(0.0)));
	vec3 inv=sign_dir/max(abs(direction),vec3(0.0001));
	vec3 a=(lo-origin)*inv;
	vec3 b=(hi-origin)*inv;
	vec3 near_t=min(a,b),far_t=max(a,b);
	float enter=max(max(near_t.x,near_t.y),max(near_t.z,0.005));
	float leave=min(min(far_t.x,far_t.y),min(far_t.z,max_dist));
	return step(enter,leave);
}
float optical_occlusion(vec3 point,vec3 dir,float distance,float pad) {
	float hit=0.0;
	if (optical_pier.x>0.0 && obstacle.z>0.0) {
		vec3 lo=vec3(obstacle.x-optical_pier.x+pad,optical_pier.z,obstacle.y-optical_pier.y+pad);
		vec3 hi=vec3(obstacle.x+optical_pier.x-pad,optical_pier.w,obstacle.y+optical_pier.y-pad);
		hit=optical_box_hit(point,dir,lo,hi,distance);
	}
	if (bank_bounds.z>bank_bounds.x && bank_bounds.w>bank_bounds.y) {
		vec3 lo=vec3(bank_bounds.x+pad,mean_water_level-0.40,bank_bounds.y);
		vec3 hi=vec3(bank_bounds.x+0.24-pad,optical_bank_top,bank_bounds.w);
		hit=max(hit,optical_box_hit(point,dir,lo,hi,distance));
		lo.x=bank_bounds.z-0.24+pad;hi.x=bank_bounds.z-pad;
		hit=max(hit,optical_box_hit(point,dir,lo,hi,distance));
	}
	return hit;
}
// Trace light toward the surface through water, then toward the sun through air.
// Expanded and contracted boxes approximate a penumbra without screen-space noise.
float optical_sun_visibility(vec3 p,vec3 to_surface,vec3 sun,float water_distance,float footprint) {
	float pad=min(0.065,0.025+footprint*0.24);
	vec3 entry=p+to_surface*water_distance;
	float wide=max(optical_occlusion(p,to_surface,water_distance,-pad),optical_occlusion(entry,sun,4.0,-pad));
	float narrow=max(optical_occlusion(p,to_surface,water_distance,pad),optical_occlusion(entry,sun,4.0,pad));
	return 1.0-0.94*(wide*0.38+narrow*0.62);
}
vec3 integrated_scatter(vec3 sigma,vec3 albedo,vec3 start,vec3 end,vec3 sun,vec3 to_surface,float footprint,float sunlight) {
	float distance=min(length(end-start),12.0);
	// Without direct light, the three segment weights telescope.
	if (sunlight <= 0.001) {
		return (vec3(1.0)-exp(-sigma*distance))*albedo*underwater_ambient_fraction;
	}
	vec3 transmission_start=vec3(1.0);
	vec3 total=vec3(0.0);
	vec3 view_ray=normalize(end-start+vec3(0.000001));
	float mu=clamp(dot(view_ray,to_surface),-1.0,1.0);
	float g=particle_anisotropy;
	// HG relative to isotropic, bounded for this single-scatter approximation.
	float phase=clamp((1.0-g*g)/pow(max(0.05,1.0+g*g-2.0*g*mu),1.5),0.35,2.0);
	for(int i=0;i<3;i++){
		float a=float(i)/3.0,b=float(i+1)/3.0;
		vec3 point=start+view_ray*distance*((a+b)*0.5);
		float sun_path=max(0.0,mean_water_level-point.y)/max(to_surface.y,0.1);
		float visibility=optical_sun_visibility(point,to_surface,sun,sun_path,footprint);
		vec3 incident=vec3(underwater_ambient_fraction)+sun_tint.rgb*exp(-sigma*sun_path)*visibility*sunlight*phase*0.42;
		vec3 transmission_end=exp(-sigma*distance*b);
		vec3 weight=transmission_start-transmission_end;
		transmission_start=transmission_end;
		total+=weight*albedo*incident;
	}
	return total;
}
void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
	if (NORMAL.y > 0.8) {
		float seconds = diagnostic_time >= 0.0 ? diagnostic_time : TIME;
		if (diagnostic_stage < 1 || diagnostic_stage > 3) { VERTEX.y += physical_spectrum ? physical_spectrum_sample(wp.xz,seconds,0.0,false).x+(flow_simulation_enabled ? sample_flow(wp.xz).r : impact_height(wp.xz,seconds)+wake_height(wp.xz,seconds*flow_speed)) : surface_height(wp.xz,seconds*flow_speed,0.0,seconds); }
	}
	world_position = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
}
void fragment() {
	vec2 p = world_position.xz;
	float seconds = diagnostic_time >= 0.0 ? diagnostic_time : TIME;
	float t = seconds * flow_speed;
	float footprint = max(length(dFdx(p)), length(dFdy(p)));
	float detail = 1.0 - smoothstep(0.06, 0.30, footprint);
	vec3 up_view = normalize((VIEW_MATRIX * vec4(0.0,1.0,0.0,0.0)).xyz);
	if (dot(NORMAL,up_view) < 0.8) { discard; }
	vec2 slope = physical_spectrum ? physical_spectrum_sample(p,seconds,footprint,true).yz+sample_flow(p).gb : water_slope(p,t,detail,seconds);
	if (physical_spectrum && !flow_simulation_enabled) {
		float e=0.035;
		vec2 dx=vec2(e,0.0), dz=vec2(0.0,e);
		slope+=vec2(impact_height(p+dx,seconds)+wake_height(p+dx,t)-impact_height(p-dx,seconds)-wake_height(p-dx,t),impact_height(p+dz,seconds)+wake_height(p+dz,t)-impact_height(p-dz,seconds)-wake_height(p-dz,t))/(2.0*e);
	}
	slope+=rain_slope(p,seconds,footprint);
	// Mid-scale wind wavelets remain readable in the 640x360 camera.
	// Attenuate each frequency according to its screen-space phase change.
	vec2 axis_mid = wave_axis();
	vec2 qmid = spectrum_coords(p,t);
	float meander = noise2(qmid*0.61+vec2(3.2,-t*0.12));
	float p1 = dot(qmid,vec2(3.1,11.7))+meander*3.1-t*4.8;
	float p2 = dot(qmid,vec2(-6.8,8.4))-meander*2.0-t*3.9;
	float f1 = 1.0-smoothstep(0.65,2.6,fwidth(p1));
	float f2 = 1.0-smoothstep(0.65,2.6,fwidth(p2));
	vec2 mid = vec2(0.26,0.96)*cos(p1)*0.09*f1+vec2(-0.63,0.78)*cos(p2)*0.055*f2;
	float patch = 0.45+0.55*noise2(qmid*0.38+vec2(7.1,-t*0.08));
	if (!physical_spectrum) { slope += (vec2(axis_mid.y,-axis_mid.x)*mid.x+axis_mid*mid.y)*patch*readable_ripples*shore_fade(p)*(PROJECTION_MATRIX[3][3]>0.5 ? 1.0 : 0.55); }
	if (diagnostic_stage >= 1 && diagnostic_stage <= 3) { slope = vec2(0.0); }
	if (diagnostic_stage == 4) {
		float e=0.045;
		slope=vec2(wave_height(p+vec2(e,0),t,0.0)-wave_height(p-vec2(e,0),t,0.0),wave_height(p+vec2(0,e),t,0.0)-wave_height(p-vec2(0,e),t,0.0))/(2.0*e)*wave_strength;
		if (physical_spectrum) { slope=physical_spectrum_sample(p,seconds,footprint,false).yz; }
	}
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
	// Search the actual depth buffer along the refracted ray, rather than assuming a flat bed.
	// Keep the guarded single-sample fallback when the ray leaves the visible opaque geometry.
	if (trace_refraction && raw > 0.000001 && vertical_depth > 0.025) {
		vec3 optical_ray = normalize(mix(-eye,refracted_ray,refraction_strength));
		float reach = clamp(max(travel,length(surface-bottom))*1.9+0.12,0.12,4.0);
		float previous = 0.02;
		int steps = clamp(refraction_steps,4,10);
		if (footprint > 0.055) { steps = min(steps,5); }
		for (int step=1; step<=10; step++) {
			if (step>steps) { break; }
			float distance = reach*float(step)/float(steps);
			vec3 probe = surface+optical_ray*distance;
			vec2 uv = project_uv(probe,PROJECTION_MATRIX);
			if (!in_screen(uv)) { break; }
			float z_sample = textureLod(scene_depth,uv,0.0).r;
			if (z_sample <= 0.000001) { break; }
			vec3 hit = reconstruct(uv,z_sample,INV_PROJECTION_MATRIX);
			vec3 hit_world = (INV_VIEW_MATRIX*vec4(hit,1.0)).xyz;
			bool submerged = hit_world.y < mean_water_level+0.012;
			if (has_bounds) {
				submerged = submerged && all(greaterThan(hit_world.xz,bank_bounds.xy)) && all(lessThan(hit_world.xz,bank_bounds.zw));
			}
			if (!submerged) { break; }
			if (probe.z <= hit.z && hit.z < surface.z-0.006) {
				float lo = previous;
				float hi = distance;
				for (int refine=0; refine<3; refine++) {
					float mid = (lo+hi)*0.5;
					vec3 candidate = surface+optical_ray*mid;
					vec2 cuv = project_uv(candidate,PROJECTION_MATRIX);
					vec3 ch = reconstruct(cuv,textureLod(scene_depth,cuv,0.0).r,INV_PROJECTION_MATRIX);
					if (candidate.z <= ch.z) { hi = mid; } else { lo = mid; }
				}
				vec2 uv_hit = project_uv(surface+optical_ray*hi,PROJECTION_MATRIX);
				vec3 final_hit = reconstruct(uv_hit,textureLod(scene_depth,uv_hit,0.0).r,INV_PROJECTION_MATRIX);
				vec3 final_world = (INV_VIEW_MATRIX*vec4(final_hit,1.0)).xyz;
				bool final_valid = final_hit.z < surface.z-0.006 && final_world.y < mean_water_level+0.012;
				if (has_bounds) { final_valid = final_valid && all(greaterThan(final_world.xz,bank_bounds.xy)) && all(lessThan(final_world.xz,bank_bounds.zw)); }
				if (final_valid) { refracted_uv = uv_hit; shifted = final_hit; }
				break;
			}
			previous = distance;
		}
	}
	// Refraction cannot reconstruct opaque geometry outside the screen.
	// Fade the displacement near the viewport boundary to avoid stretched edge pixels.
	vec2 edge_dist = min(SCREEN_UV,vec2(1.0)-SCREEN_UV);
	vec2 sample_dist = min(refracted_uv,vec2(1.0)-refracted_uv);
	float edge_weight = smoothstep(0.005,0.075,min(min(edge_dist.x,edge_dist.y),min(sample_dist.x,sample_dist.y)));
	// Reject highly elongated samples at grazing angles; the screen buffer lacks hidden geometry.
	// Limit distortion in logical pixels, independently of actual render resolution.
	vec2 logical_size = vec2(640.0,360.0);
	vec2 offset_px = (refracted_uv-SCREEN_UV)*logical_size;
	float offset_len = length(offset_px);
	refracted_uv = SCREEN_UV + offset_px*min(1.0,max_refraction_pixels/max(offset_len,0.001))/logical_size;
	if (diagnostic_stage == 1 || diagnostic_stage == 2) { refracted_uv = SCREEN_UV; }
	shifted = reconstruct(refracted_uv,textureLod(scene_depth,refracted_uv,0.0).r,INV_PROJECTION_MATRIX);
	float shift_magnitude = length(refracted_uv-SCREEN_UV);
	float depth_jump = abs(shifted.z-bottom.z);
	float confidence = (1.0-smoothstep(0.035,0.105,shift_magnitude))*(1.0-0.82*smoothstep(0.22,0.85,depth_jump));
	edge_weight *= confidence;
	{ // Revalidate even when confidence is one: the pixel cap can cross a silhouette.
		vec2 safe_uv = mix(SCREEN_UV,refracted_uv,edge_weight);
		vec3 safe_hit = reconstruct(safe_uv,textureLod(scene_depth,safe_uv,0.0).r,INV_PROJECTION_MATRIX);
		vec3 safe_world = (INV_VIEW_MATRIX*vec4(safe_hit,1.0)).xyz;
		if (safe_hit.z < surface.z-0.006 && safe_world.y < mean_water_level+0.012 && (!has_bounds || (all(greaterThan(safe_world.xz,bank_bounds.xy)) && all(lessThan(safe_world.xz,bank_bounds.zw))))) {
			refracted_uv = safe_uv;
			shifted = safe_hit;
		} else {
			refracted_uv = SCREEN_UV;
			shifted = bottom;
		}
	}
	thickness = clamp(length(surface-shifted),0.0,12.0);
	vec3 floor_world = (INV_VIEW_MATRIX * vec4(shifted,1.0)).xyz;
	float blur = clamp(thickness*turbidity*2.0,0.0,2.5);
	// Guard filtered color near discontinuities: mipmaps can mix dry silhouettes with water.
	vec2 pixel = 1.0/VIEWPORT_SIZE;
	float other_depth = textureLod(scene_depth,clamp(refracted_uv+pixel*2.0,vec2(0.002),vec2(0.998)),0.0).r;
	vec3 neighbor_hit = reconstruct(clamp(refracted_uv+pixel*2.0,vec2(0.002),vec2(0.998)),other_depth,INV_PROJECTION_MATRIX);
	float discontinuity = smoothstep(0.035,0.19,abs(neighbor_hit.z-shifted.z));
	blur *= 1.0-discontinuity*0.85;
	vec3 transmitted = textureLod(scene_color,refracted_uv,blur).rgb;
	// Light focusing from the Jacobian of a refracted sun-ray map.
	// A small independent optical spectrum avoids repeating bright painted lines.
	float depth_at_hit = clamp(mean_water_level-floor_world.y,0.0,2.0);
	vec3 sun_dir = normalize(sun_direction);
	vec3 flat_ray = refract(-sun_dir,vec3(0.0,1.0,0.0),1.0/water_ior);
	vec2 entry = floor_world.xz-flat_ray.xz*depth_at_hit/max(0.2,-flat_ray.y);
	vec2 c = spectrum_coords(entry,t);
	float focus_depth = depth_at_hit*0.58;
	float ph1 = dot(c,vec2(3.1,4.2))-t*3.9;
	float ph2 = dot(c,vec2(-4.5,2.6))-t*4.5;
	float ph3 = dot(c,vec2(2.1,-5.3))-t*4.1;
	float a = sin(ph1)*0.018;
	float b = sin(ph2)*0.014;
	float cc = sin(ph3)*0.009;
	float jxx = 1.0+focus_depth*(a*9.61+b*20.25+cc*4.41);
	float jzz = 1.0+focus_depth*(a*17.64+b*6.76+cc*28.09);
	float jxz = focus_depth*(a*13.02-b*11.7-cc*11.13);
	float determinant = jxx*jzz-jxz*jxz;
	float focusing = clamp(1.0/max(0.42,abs(determinant))-1.0,-0.45,1.35);
	if (physical_spectrum) { focusing=physical_focusing(entry,seconds,depth_at_hit,footprint); }
	float incident_luma = dot(transmitted,vec3(0.2126,0.7152,0.0722));
	// Approximate occlusion from the known cylindrical obstruction along the refracted sun ray.
	float blocker = 0.0;
	if (obstacle.z > 0.0 && sun_dir.y > 0.04) {
		vec2 delta = entry-obstacle.xy;
		vec2 axis_shadow = sun_dir.xz/max(0.1,sun_dir.y);
		float along = clamp(dot(-delta,axis_shadow)/max(dot(axis_shadow,axis_shadow),0.001),0.0,0.75);
		float distance = length(delta+axis_shadow*along);
		blocker = (1.0-smoothstep(obstacle.z*0.70,obstacle.z+0.09,distance))*shadow_density;
	}
	float sun_access = smoothstep(0.035,0.23,incident_luma)*max(0.0,sun_dir.y)*clamp(sun_strength,0.0,1.0)*(1.0-blocker);
	// Preserve the original intensity only in the isolated diagnostic.
	float caustic_weight = caustic_strength*0.85;
	if (diagnostic_stage >= 1 && diagnostic_stage <= 5 || diagnostic_stage == 10 || diagnostic_stage == 11) { caustic_weight = 0.0; }
	if (diagnostic_stage == 9) { caustic_weight = caustic_strength; }
	transmitted *= 1.0+focusing*caustic_weight*sun_access*exp(-depth_at_hit*1.6)*detail;
	// Depth-dependent suspended particles and a gradual transition from transparent shallows.
	vec2 sediment_uv = floor_world.xz*0.72-vec2(0.0,t*0.12);
	float sediment = noise2(sediment_uv)*0.6+noise2(sediment_uv*2.13+9.0)*0.4;
	// Separate clear-water extinction from suspended mineral matter.
	// Near-bed material is concentrated in shallow water and disturbed wakes.
	float shallow = 1.0-smoothstep(0.08,0.65,depth_at_hit);
	float disturbed = smoothstep(0.025,0.38,sample_flow(p).a);
	float suspended = sediment_strength*(0.18+0.50*sediment+0.32*shallow+0.45*disturbed);
	if (integrated_underwater_light) {
		// Average a near-bed exponential concentration through the vertical column.
		// This is a settling profile, not a transported sediment simulation.
		float column=max(depth_at_hit,0.001)/0.24;
		float bed_average=(1.0-exp(-column))/column;
		suspended=sediment_strength*(0.18+0.38*sediment+0.48*bed_average+0.34*disturbed);
	}
	vec3 extinction = absorption*(0.9+sediment*suspended_sediment*0.25)+sediment_extinction*suspended;
	vec3 transmission = exp(-extinction*thickness);
	// The opaque scene already contains its shadows; attenuate in-scattered light in dark regions.
	float bottom_luma = dot(transmitted,vec3(0.2126,0.7152,0.0722));
	float ambient_scatter = mix(0.48,1.0,smoothstep(0.025,0.28,bottom_luma))*(1.0-blocker*0.42);
	// Single-scattering approximation integrated over the water segment.
	vec3 scatter = mix(scatter_color.rgb,sediment_tint.rgb,clamp(suspended*0.65,0.0,0.65))*(vec3(1.0)-transmission)*ambient_scatter;
	float sun_phase = 0.65+0.35*max(0.0,dot(-ray_world_down,sun_dir));
	vec3 water = transmitted*transmission+scatter*sun_phase;
	float bottom_visibility=1.0;
	if (integrated_underwater_light) {
		vec3 to_surface=-flat_ray;
		float sun_path=depth_at_hit/max(to_surface.y,0.1);
		float sunlight=max(0.0,sun_dir.y)*clamp(sun_strength,0.0,1.5);
		bottom_visibility=optical_sun_visibility(floor_world,to_surface,sun_dir,sun_path,footprint);
		// The opaque color already includes terrestrial shadows. Only attenuate
		// the estimated direct fraction for the additional underwater sun path.
		vec3 down_transmission=exp(-extinction*sun_path);
		float direct_fraction=underwater_sun_fraction*clamp(sunlight,0.0,1.0);
		// Only submerged occlusion is applied to the direct fraction here;
		// the air-side shadow is already represented by the opaque scene.
		float water_hit=optical_occlusion(floor_world,to_surface,sun_path,0.0);
		vec3 floor_light=mix(vec3(1.0),down_transmission*(1.0-0.45*water_hit),direct_fraction);
		// Remove old caustic multiplier before applying the refracted shadow-aware term.
		float old_focus=1.0+focusing*caustic_weight*sun_access*exp(-depth_at_hit*1.6)*detail;
		vec3 base_floor=transmitted/max(old_focus,0.1);
		float caustic=1.0+focusing*caustic_weight*bottom_visibility*sunlight*exp(-depth_at_hit*1.6)*detail;
		vec3 scatter_albedo=mix(scatter_color.rgb,sediment_tint.rgb,clamp(suspended*0.65,0.0,0.65));
		vec3 volume=integrated_scatter(extinction,scatter_albedo,world_position,floor_world,sun_dir,to_surface,footprint,sunlight);
		water=base_floor*floor_light*caustic*transmission+volume;
	}

	vec3 ray = reflect(-eye,n);
	vec3 ray_world = normalize((INV_VIEW_MATRIX * vec4(ray,0.0)).xyz);
	vec3 reflection = mix(horizon_color.rgb,sky_color.rgb,smoothstep(0.0,0.8,ray_world.y));
	if (filtered_environment && diagnostic_stage != 1) {
		vec3 env_normal = normalize(vec3(-slope.x*0.55,1.0,-slope.y*0.55));
		vec3 eye_world = normalize((INV_VIEW_MATRIX*vec4(eye,0.0)).xyz);
		vec3 env_ray = reflect(-eye_world,env_normal);
		reflection = environmental_radiance(env_ray,clamp(footprint*3.0+roughness,0.0,1.0));
	}
	if (directional_sky) { reflection = reflected_sky(ray_world,footprint); }
	// Bounded screen-space ray march; off-screen/missing surfaces fall back to sky.
	if (planar_enabled) {
		// The reflected camera has opposite handedness along screen X.
		vec2 uv = vec2(1.0-SCREEN_UV.x,SCREEN_UV.y);
		if (projected_planar) {
			vec4 clip = mirror_view_projection * vec4(world_position.x,mean_water_level,world_position.z,1.0);
			uv = vec2(clip.x,-clip.y)/max(clip.w,0.00001)*0.5+0.5;
		}
		vec2 perturb = n.xy-up_view.xy;
		float grazing = 1.0-clamp(dot(eye,up_view),0.0,1.0);
		vec2 displacement = vec2(-perturb.x,perturb.y)*reflection_distortion*(0.65+grazing*0.7);
		vec2 logical = displacement*vec2(640.0,360.0);
		displacement *= min(1.0,max_reflection_pixels/max(length(logical),0.001));
		if (diagnostic_stage != 1) { uv += displacement; }
		vec2 uv_safe = clamp(uv,vec2(0.003),vec2(0.997));
		float border = smoothstep(0.0,0.055,min(min(uv.x,uv.y),min(1.0-uv.x,1.0-uv.y)));
		vec2 texel = 1.0/vec2(textureSize(planar_reflection,0));
		vec2 spread = texel*reflection_softness*(0.5+wind_exposure+grazing*0.7);
		vec3 reflected = texture(planar_reflection,uv_safe).rgb*0.5;
		reflected += texture(planar_reflection,uv_safe+vec2(spread.x,0.0)).rgb*0.125;
		reflected += texture(planar_reflection,uv_safe-vec2(spread.x,0.0)).rgb*0.125;
		reflected += texture(planar_reflection,uv_safe+vec2(0.0,spread.y)).rgb*0.125;
		reflected += texture(planar_reflection,uv_safe-vec2(0.0,spread.y)).rgb*0.125;
		if (diagnostic_stage == 1) { reflected = texture(planar_reflection,uv_safe).rgb; }
		if ((directional_sky || geometry_mask_enabled) && diagnostic_stage != 1) {
			// LDR pass supplies coverage only; use HDR planar RGB for consistent radiometry.
			float coverage = texture(geometry_reflection,uv_safe).a;
			reflection = mix(reflection,reflected,border*coverage);
		} else {
			reflection = mix(reflection,reflected,border);
		}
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
	// Contact attenuation derived from the unshifted depth sample, not the distorted image.
	float contact = 1.0-smoothstep(0.015,0.15,vertical_depth);
	// Unresolved capillary facets increase the mean Fresnel at distant pixels.
	float unresolved = smoothstep(0.045,0.22,footprint)*wind_exposure;
	float reflection_weight = fresnel; // Exact dielectric energy partition; unresolved facets are filtered in the normal.
	// Gentle resolved slope modulation of transmission, using broad incident sky
	// illumination rather than adding a second narrow solar highlight.
	float broad_slope = dot(slope,normalize(sun_direction.xz+vec2(0.001)));
	float slope_filter = 1.0-smoothstep(0.05,0.22,footprint);
	float surface_variation = clamp(broad_slope*0.20,-0.045,0.045)*wave_optical_detail*slope_filter;
	if (diagnostic_stage == 0 || diagnostic_stage == 6) { water *= 1.0+surface_variation; }
	vec3 result = mix(water,reflection,reflection_weight);
	vec3 optical_only = result;
	result *= 1.0-contact*contact_darkening*(1.0-fresnel);
	float alignment = max(0.0,dot(ray_world,normalize(sun_direction)));
	float alpha = max(0.035,roughness+0.018*noise2(p*0.67-t*0.14)+rain_intensity*0.035);
	// GGX lobe, with footprint-based roughness broadening to suppress sparkles.
	vec3 light_view = normalize((VIEW_MATRIX*vec4(normalize(sun_direction),0.0)).xyz);
	vec3 h = normalize(light_view+eye);
	// Integrate the unresolved normal variation instead of drawing a narrow solar lobe
	// at every wavelet. Preserve the raw V14-style glint in diagnostic stage 10.
	bool ortho = PROJECTION_MATRIX[3][3] > 0.5;
	vec3 glint_normal = diagnostic_stage == 10 ? n : normalize(mix(up_view,n,ortho ? 0.43 : 0.78));
	float normal_variance = length(dFdx(slope))+length(dFdy(slope));
	if (diagnostic_stage != 10) {
		alpha = sqrt(alpha*alpha+pow(ortho ? 0.14 : 0.06,2.0)+min(0.08,normal_variance*0.20));
	}
	float nl = max(dot(glint_normal,light_view),0.0);
	float nv = max(dot(glint_normal,eye),0.001);
	float nh = max(dot(glint_normal,h),0.0);
	float vh = max(dot(eye,h),0.0);
	float a2 = max(0.00004,pow(alpha+footprint*0.18,4.0));
	float denom = nh*nh*(a2-1.0)+1.0;
	float d = a2/(3.14159265*denom*denom);
	float k = (alpha+1.0)*(alpha+1.0)*0.125;
	float g = (nl/(nl*(1.0-k)+k))*(nv/(nv*(1.0-k)+k));
	float f = 0.0204+0.9796*pow(1.0-vh,5.0);
	float radiance = d*g*f/(4.0*nv+0.0001);
	float glint = (0.16*radiance/(0.16+radiance))*nl;
	vec3 sun_glint = sun_tint.rgb*(diagnostic_stage == 10 ? (glint*0.72+pow(alignment,220.0)*0.022) : glint*(ortho ? 0.22 : 0.52))*sun_strength*solar_glint_strength;
	result += sun_glint;

	// Sparse, advected patches of foam only where water contacts a bank.
	float foam = 0.0;
	if (has_bounds && !transported_foam) {
		vec2 inside = min(p-bank_bounds.xy,bank_bounds.zw-p);
		float edge = max(0.0,min(inside.x,inside.y)-0.24);
		float patch = noise2(p*vec2(3.8,2.2)+vec2(0.0,-t*0.85));
		float lace = noise2(p*8.5+vec2(t*0.18,-t*1.5));
		float band = 1.0-smoothstep(0.025,0.12+patch*0.13,edge);
		float streaks = noise2(p*vec2(7.3,1.1)-wave_axis()*t*1.5);
		foam = band*smoothstep(0.58,0.87,patch*0.53+lace*0.25+streaks*0.22)*foam_strength;
	}
	// Thin foam breaks into moving cells rather than a continuous painted edge.
	if (!transported_foam && obstacle.z > 0.0 && obstacle.w > 0.0) {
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
	float stored_foam = sample_flow(p).a;
	float flow_lace = noise2(p*vec2(12.2,8.3)-normalize(current_direction+vec2(0.00001))*t*1.35);
	foam = max(foam, smoothstep(0.015,0.38,stored_foam) * mix(0.35,1.0,smoothstep(0.27,0.76,flow_lace))*contact_foam_strength);
	float bubbles = noise2(p*23.0+vec2(0.0,-t*1.7));
	if (transported_foam) {
		// Concentration is supplied by the finite-volume tracer, not a painted wake.
		vec2 advected=p-wave_axis()*seconds*current_velocity;
		float cells=noise2(advected*vec2(8.5,5.7));
		float pores=noise2(advected*vec2(19.1,16.3)+7.5);
		float fine_filter=1.0-smoothstep(0.025,0.12,footprint);
		float texture_mask=mix(0.78,mix(0.48,1.0,smoothstep(0.18,0.75,cells*0.7+pores*0.3)),fine_filter);
		float visible_concentration=max(0.0,stored_foam-0.012);
		foam=(1.0-exp(-visible_concentration*3.1))*texture_mask*contact_foam_strength;
		bubbles=mix(0.55,pores,fine_filter);
	}
	foam *= mix(0.34,1.0,smoothstep(0.28,0.72,bubbles));
	foam *= 1.0-smoothstep(0.08,0.27,footprint)*0.32;
	vec3 foam_color = mix(vec3(0.50,0.54,0.48),vec3(0.78,0.79,0.71),smoothstep(0.18,0.88,bubbles));
	result = mix(result,foam_color,foam);
	if (diagnostic_stage == 9) { result = optical_only; }
	if (diagnostic_stage == 10) { result = optical_only+sun_glint; }
	if (diagnostic_stage == 11) { result = mix(optical_only,foam_color,foam); }
	if (diagnostic_stage == 12) { result=vec3(stored_foam,stored_foam*0.8,stored_foam*0.5); }
	if (diagnostic_stage == 13) { result=transmission; }
	if (diagnostic_stage == 14) { result=vec3(bottom_visibility); }
	if (diagnostic_stage >= 1 && diagnostic_stage <= 5) { result = mix(water,reflection,fresnel); }
	if (diagnostic_stage == 1) { result = reflection; }
	if (diagnostic_stage == 7) { result = n_world*0.5+0.5; }
	if (diagnostic_stage == 8) { result = vec3(confidence,edge_weight,0.0); }
	ALBEDO = max(result,vec3(0.0));
	ALPHA = 1.0;
}
