shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Opaque steel with distinct dielectric paint and oxide. Local coordinates
// keep wear attached to the mesh (one local unit is assumed to be one metre).
group_uniforms Steel;
uniform vec4 steel_color : source_color = vec4(0.68, 0.70, 0.71, 1.0);
uniform float steel_roughness : hint_range(0.08, 0.85, 0.01) = 0.30;
uniform float micro_detail : hint_range(0.0, 1.0, 0.01) = 0.65;
uniform float pattern_scale : hint_range(0.1, 20.0, 0.1) = 1.0;
group_uniforms Paint;
uniform vec4 paint_color : source_color = vec4(0.24, 0.34, 0.39, 1.0);
uniform float paint_coverage : hint_range(0.0, 1.0, 0.01) = 1.0;
uniform float paint_damage : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float paint_roughness : hint_range(0.15, 0.95, 0.01) = 0.48;
group_uniforms Corrosion;
uniform float corrosion : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform vec4 oxide_dark : source_color = vec4(0.25, 0.12, 0.065, 1.0);
uniform vec4 oxide_light : source_color = vec4(0.59, 0.30, 0.12, 1.0);
uniform float relief : hint_range(0.0, 0.006, 0.0005) = 0.002;
group_uniforms;
varying vec3 local_at;

float hash3(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float noise3(vec3 p, float footprint) {
	if (footprint >= 1.0) {
		return 0.5;
	}
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = mix(hash3(i), hash3(i + vec3(1,0,0)), f.x);
	float b = mix(hash3(i + vec3(0,1,0)), hash3(i + vec3(1,1,0)), f.x);
	float c = mix(hash3(i + vec3(0,0,1)), hash3(i + vec3(1,0,1)), f.x);
	float d = mix(hash3(i + vec3(0,1,1)), hash3(i + vec3(1,1,1)), f.x);
	return mix(mix(mix(a,b,f.y), mix(c,d,f.y), f.z), 0.5, smoothstep(0.35,1.0,footprint));
}

void vertex() {
	local_at = VERTEX;
}

void fragment() {
	float scale = max(pattern_scale, 0.1);
	vec3 p = local_at * scale;
	float fp = max(length(dFdx(p)), length(dFdy(p)));
	float detail = clamp(micro_detail, 0.0, 1.0);
	float broad = noise3(p * 2.4 + vec3(13.0, 6.0, 2.0), fp * 2.4);
	float islands = noise3(p * 11.0 + vec3(7.0, 31.0, 5.0), fp * 11.0);
	float grain = noise3(p * 83.0 + vec3(17.0, 4.0, 61.0), fp * 83.0);
	float patch = broad * 0.62 + islands * 0.38;
	float coverage = clamp(paint_coverage, 0.0, 1.0);
	float damage = clamp(paint_damage, 0.0, 1.0);
	float chip = smoothstep(0.40, 0.69, patch + damage * 0.45 - 0.23);
	float paint = coverage * (1.0 - damage * chip);
	// Rust can only replace uncovered steel. Paint and rust are dielectric,
	// not reddish metals; all three area fractions sum to one.
	float oxide_field = noise3(p * 5.0 + vec3(31.0, 9.0, 8.0), fp * 5.0) * 0.65 + islands * 0.35;
	float rust_level = clamp(corrosion, 0.0, 1.0);
	float oxide = (1.0 - paint) * rust_level * smoothstep(0.26, 0.64, oxide_field + rust_level * 0.32);
	float bare = max(1.0 - paint - oxide, 0.0);
	vec3 steel = steel_color.rgb * (1.0 + (grain - 0.5) * 0.13 * detail);
	vec3 pigment = paint_color.rgb * (1.0 + (islands - 0.5) * 0.13 * detail);
	vec3 rust = mix(oxide_dark.rgb, oxide_light.rgb, smoothstep(0.18,0.84,islands * 0.55 + grain * 0.45));
	ALBEDO = steel * bare + pigment * paint + rust * oxide;
	METALLIC = bare;
	ROUGHNESS = clamp(steel_roughness * bare + paint_roughness * paint + mix(0.77,0.96,grain) * oxide + (grain - 0.5) * 0.08 * detail, 0.08, 1.0);
	SPECULAR = 0.5;
	// Apparent raised oxide and paint edges. No geometric displacement.
	float h = (paint * 0.18 + oxide * (0.35 + grain * 0.65)) * clamp(relief,0.0,0.006) * detail;
	h *= 1.0 - smoothstep(0.018,0.065,fp);
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 n = normalize(NORMAL);
	vec3 r1 = cross(dy,n);
	vec3 r2 = cross(n,dx);
	float det = dot(dx,r1);
	float safe_det = (det < 0.0 ? -1.0 : 1.0) * max(abs(det),0.00000001);
	vec3 grad = (r1 * dFdx(h) + r2 * dFdy(h)) / safe_det;
	grad /= max(1.0,length(grad)/0.65);
	NORMAL = normalize(n-grad);
}

