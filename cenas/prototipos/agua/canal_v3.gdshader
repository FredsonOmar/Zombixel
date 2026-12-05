shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled;

uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_linear;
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
// Five nonparallel travelling components, warped by slower turbulence.
vec2 water_slope(vec2 p, float t, float detail) {
	vec2 q = p + vec2(noise2(p * 0.43 + vec2(0.0, -t * 0.27)),
		noise2(p * 0.38 + vec2(13.0, -t * 0.19))) * 0.6;
	vec2 k1 = vec2(1.4, 3.8);
	vec2 k2 = vec2(-3.9, 2.5);
	vec2 k3 = vec2(6.7, 5.2);
	vec2 k4 = vec2(-8.0, 9.2);
	vec2 k5 = vec2(2.7, -12.4);
	vec2 s = k1 * 0.025 * cos(dot(q,k1) - t * 2.5)
		+ k2 * 0.017 * cos(dot(q,k2) - t * 2.1)
		+ k3 * 0.009 * cos(dot(q,k3) - t * 3.4);
	s += (k4 * 0.004 * cos(dot(q,k4) - t * 4.0)
		+ k5 * 0.003 * cos(dot(q,k5) - t * 4.8)) * detail;
	return s * wave_strength;
}
void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 p = world_position.xz;
	float t = TIME * flow_speed;
	float footprint = max(length(dFdx(p)), length(dFdy(p)));
	float detail = 1.0 - smoothstep(0.06, 0.30, footprint);
	vec3 up_view = normalize((VIEW_MATRIX * vec4(0.0,1.0,0.0,0.0)).xyz);
	if (dot(NORMAL,up_view) < 0.8) { discard; }
	vec2 slope = water_slope(p,t,detail);
	vec3 n_world = normalize(vec3(-slope.x,1.0,-slope.y));
	vec3 n = normalize((VIEW_MATRIX * vec4(n_world,0.0)).xyz);
	// Orthographic rays are parallel; perspective rays converge at the camera.
	vec3 eye = PROJECTION_MATRIX[3][3] > 0.5 ? vec3(0.0,0.0,1.0) : normalize(VIEW);
	vec3 surface = VERTEX;
	float raw = textureLod(scene_depth, SCREEN_UV, 0.0).r;
	vec3 bottom = reconstruct(SCREEN_UV,raw,INV_PROJECTION_MATRIX);
	float thickness = clamp(surface.z-bottom.z,0.0,12.0);
	vec2 refracted_uv = SCREEN_UV + n.xy * refraction_strength * min(thickness,1.2) * 0.075;
	// Only the perturbation bends the image; avoid distortion from the camera tilt itself.
	refracted_uv -= up_view.xy * refraction_strength * min(thickness,1.2) * 0.075;
	refracted_uv = clamp(refracted_uv,vec2(0.002),vec2(0.998));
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
	thickness = clamp(surface.z-shifted.z,0.0,12.0);
	vec3 floor_world = (INV_VIEW_MATRIX * vec4(shifted,1.0)).xyz;
	vec3 transmitted = textureLod(scene_color,refracted_uv,0.0).rgb;
	// Approximate focused light on shallow submerged surfaces, attenuated with depth.
	vec2 cp = floor_world.xz * 4.2;
	float c1 = sin(cp.x + sin(cp.y*0.83+t)*1.9-t*1.7);
	float c2 = sin(cp.y - sin(cp.x*0.73-t)*1.5+t*1.1);
	float caustic = pow(max(0.0,1.0-abs(c1+c2)*0.7),9.0);
	transmitted *= 1.0 + caustic * 0.20 * exp(-thickness*2.2) * detail;
	vec3 transmission = exp(-absorption * thickness);
	vec3 water = transmitted * transmission + scatter_color.rgb * (vec3(1.0)-transmission);

	vec3 ray = reflect(-eye,n);
	vec3 ray_world = normalize((INV_VIEW_MATRIX * vec4(ray,0.0)).xyz);
	vec3 reflection = mix(horizon_color.rgb,sky_color.rgb,smoothstep(0.0,0.8,ray_world.y));
	// Bounded screen-space ray march; off-screen/missing surfaces fall back to sky.
	if (reflections_enabled && ray_world.y > 0.0) {
		float prev_gap = -1.0;
		for (int i=0; i<24; i++) {
			float distance = 0.10 + float(i)*0.23;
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
	float fresnel = 0.0204 + 0.9796 * pow(1.0-clamp(dot(n,eye),0.0,1.0),5.0);
	vec3 result = mix(water,reflection,fresnel);
	float alignment = max(0.0,dot(ray_world,normalize(sun_direction)));
	float glint = pow(alignment,650.0) * 0.22 + pow(alignment,100.0) * 0.035;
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
	result = mix(result,vec3(0.65,0.71,0.66),foam);
	ALBEDO = max(result,vec3(0.0));
	ALPHA = 1.0;
}
