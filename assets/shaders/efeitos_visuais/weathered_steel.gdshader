shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Opaque steel with distinct dielectric paint and oxide. Local coordinates
// keep wear attached to the mesh (one local unit is assumed to be one metre).
group_uniforms Steel;
uniform vec4 steel_color : source_color = vec4(0.68, 0.70, 0.71, 1.0);
uniform float steel_roughness : hint_range(0.08, 0.85, 0.01) = 0.30;
uniform float micro_detail : hint_range(0.0, 1.0, 0.01) = 0.65;
uniform float pattern_scale : hint_range(0.1, 20.0, 0.1) = 1.0;
uniform float finish_detail : hint_range(0.0, 1.0, 0.01) = 0.85;
uniform float scratch_amount : hint_range(0.0, 1.0, 0.01) = 0.30;
uniform float brushed_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
group_uniforms Paint;
uniform vec4 paint_color : source_color = vec4(0.24, 0.34, 0.39, 1.0);
uniform float paint_coverage : hint_range(0.0, 1.0, 0.01) = 1.0;
uniform float paint_damage : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float paint_roughness : hint_range(0.15, 0.95, 0.01) = 0.48;
// Optional authored vertex red-channel mask. Off unless explicitly enabled.
uniform float edge_wear : hint_range(0.0, 1.0, 0.01) = 0.0;
group_uniforms Corrosion;
uniform float corrosion : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform vec4 oxide_dark : source_color = vec4(0.25, 0.12, 0.065, 1.0);
uniform vec4 oxide_light : source_color = vec4(0.59, 0.30, 0.12, 1.0);
uniform float relief : hint_range(0.0, 0.006, 0.0005) = 0.002;
group_uniforms Exposure;
// Caller-controlled visual states, not an environmental simulation.
uniform float metal_wetness : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float oil_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float dirt_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float rust_runoff : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float zinc_finish : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform vec4 oil_color : source_color = vec4(0.12, 0.085, 0.045, 1.0);
uniform vec4 dirt_color : source_color = vec4(0.35, 0.29, 0.21, 1.0);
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
	float finish = clamp(finish_detail, 0.0, 1.0);
	float legacy_chip = damage * smoothstep(0.40, 0.69, patch + damage * 0.45 - 0.23);
	// Irregular small flakes and narrow, footprint-filtered coating boundaries.
	float flake = noise3(p * 29.0 + vec3(23.0, 41.0, 9.0), fp * 29.0);
	float boundary = patch * 0.78 + flake * 0.22;
	float threshold = mix(0.84, 0.39, damage);
	float aa = clamp(fwidth(boundary) * 0.85, 0.012, 0.13);
	float sharp_chip = smoothstep(threshold - aa, threshold + aa, boundary)
		* smoothstep(0.0, 0.24, damage);
	float removed = mix(legacy_chip, sharp_chip, finish);
	float authored_wear = clamp(edge_wear, 0.0, 1.0) * clamp(COLOR.r, 0.0, 1.0);
	removed = max(removed, authored_wear);
	// Scratches are sparse elongated grooves in local coordinates, not a UV stamp.
	vec3 stretch = vec3(4.0, 95.0, 95.0);
	float sfp = max(length(dFdx(p * stretch)), length(dFdy(p * stretch)));
	float scratch_field = noise3(p * stretch + vec3(51.0, 8.0, 11.0), sfp);
	float scratch = smoothstep(0.72, 0.89, scratch_field)
		* smoothstep(0.30, 0.70, islands) * clamp(scratch_amount, 0.0, 1.0)
		* (1.0 - smoothstep(0.35, 1.0, sfp));
	removed = max(removed, scratch * damage);
	float paint = coverage * (1.0 - removed);
	// Rust can only replace uncovered steel. Paint and rust are dielectric,
	// not reddish metals; all three area fractions sum to one.
	float oxide_field = noise3(p * 5.0 + vec3(31.0, 9.0, 8.0), fp * 5.0) * 0.65 + islands * 0.35;
	float rust_level = clamp(corrosion, 0.0, 1.0);
	float old_oxide = smoothstep(0.26, 0.64, oxide_field + rust_level * 0.32);
	float pit_field = noise3(p * 47.0 + vec3(71.0, 3.0, 12.0), fp * 47.0);
	float granular_oxide = smoothstep(0.32, 0.64, oxide_field * 0.78 + pit_field * 0.22 + rust_level * 0.32);
	float oxide = (1.0 - paint) * rust_level * mix(old_oxide, granular_oxide, finish);
	float bare = max(1.0 - paint - oxide, 0.0);
	vec3 steel = steel_color.rgb * (1.0 + (grain - 0.5) * 0.13 * detail);
	vec3 pigment = paint_color.rgb * (1.0 + (islands - 0.5) * 0.13 * detail);
	vec3 rust = mix(oxide_dark.rgb, oxide_light.rgb, smoothstep(0.18,0.84,islands * 0.55 + grain * 0.45));
	float resolved = 1.0 - smoothstep(0.35, 1.0, fp * 47.0);
	float pits = smoothstep(0.62, 0.84, pit_field) * finish * resolved;
	rust *= 1.0 - pits * 0.38 + (grain - 0.5) * finish * 0.35;
	vec3 brush_scale = vec3(3.0, 145.0, 145.0);
	float bfp = max(length(dFdx(p * brush_scale)), length(dFdy(p * brush_scale)));
	float brush = (noise3(p * brush_scale + vec3(7.0, 9.0, 83.0), bfp) - 0.5)
		* clamp(brushed_amount, 0.0, 1.0);
	steel *= 1.0 + brush * 0.22 - scratch * 0.20;
	pigment *= 1.0 - scratch * 0.13;
	ALBEDO = steel * bare + pigment * paint + rust * oxide;
	METALLIC = bare;
	ROUGHNESS = clamp(steel_roughness * bare + paint_roughness * paint + mix(0.77,0.96,grain) * oxide + (grain - 0.5) * 0.08 * detail + brush * bare * 0.16 + scratch * (bare + paint) * 0.15 + pits * oxide * 0.08, 0.08, 1.0);
	SPECULAR = 0.5;
	// Galvanized appearance: varied metallic patches, only on exposed metal.
	// This is a zinc-like finish, not a simulation of sacrificial protection.
	if (zinc_finish > 0.0) {
		float zinc = clamp(zinc_finish, 0.0, 1.0) * bare;
		float spangle = noise3(p * 22.0 + vec3(4.0, 53.0, 19.0), fp * 22.0);
		float flecks = smoothstep(0.30, 0.70, spangle);
		ALBEDO = mix(ALBEDO, steel_color.rgb * mix(0.72, 1.18, flecks), zinc * 0.72);
		ROUGHNESS = mix(ROUGHNESS, mix(0.31, 0.56, flecks), zinc * 0.75);
	}
	if (rust_runoff > 0.0 && rust_level > 0.0) {
		// Local +Y is up. Sample an elevated potential rust source and
		// elongated flow paths. Stains are dielectric deposits, not exposed rust.
		vec3 flow_scale = vec3(28.0, 2.8, 28.0);
		float flow_fp = max(length(dFdx(p * flow_scale)), length(dFdy(p * flow_scale)));
		float flow = noise3(p * flow_scale + vec3(11.0, 7.0, 44.0), flow_fp);
		vec3 above = p + vec3(0.0, 0.18, 0.0);
		float source = noise3(above * 5.0 + vec3(31.0, 9.0, 8.0), fp * 5.0);
		float source_islands = noise3(above * 11.0 + vec3(7.0,31.0,5.0), fp * 11.0);
		float source_patch = noise3(above * 2.4 + vec3(13.0,6.0,2.0), fp * 2.4) * 0.62 + source_islands * 0.38;
		float exposed_source = 1.0 - coverage * (1.0 - damage * smoothstep(0.40, 0.69, source_patch + damage * 0.45 - 0.23));
		float stain = clamp(rust_runoff, 0.0, 1.0) * rust_level * exposed_source
			* smoothstep(0.36, 0.72, source) * smoothstep(0.48, 0.82, flow) * 0.85;
		ALBEDO = mix(ALBEDO, mix(oxide_dark.rgb, oxide_light.rgb, flow), stain);
		METALLIC *= 1.0 - stain;
		ROUGHNESS = mix(ROUGHNESS, 0.83, stain);
	}
	if (dirt_amount > 0.0) {
		float dirt = clamp(dirt_amount, 0.0, 1.0)
			* smoothstep(0.35, 0.74, broad * 0.70 + islands * 0.30)
			* mix(0.35, 1.0, max(oxide, removed));
		ALBEDO = mix(ALBEDO, dirt_color.rgb * mix(0.72, 1.14, grain), dirt * 0.75);
		METALLIC *= 1.0 - dirt * 0.75;
		ROUGHNESS = mix(ROUGHNESS, 0.94, dirt);
	}
	if (oil_amount > 0.0) {
		float spill = noise3(p * 6.5 + vec3(42.0, 16.0, 71.0), fp * 6.5);
		float oil = clamp(oil_amount, 0.0, 1.0)
			* smoothstep(0.42, 0.69, spill * 0.75 + broad * 0.25);
		ALBEDO = mix(ALBEDO, ALBEDO * 0.55 + oil_color.rgb * 0.20, oil * 0.85);
		ROUGHNESS = mix(ROUGHNESS, 0.15, oil * 0.85);
		// Thin coating approximated by reducing the exposed metallic response.
		METALLIC *= 1.0 - oil * 0.42;
	}
	float wet = clamp(metal_wetness, 0.0, 1.0);
	if (wet > 0.0) {
		float film = wet * mix(0.58, 1.0, smoothstep(0.23, 0.72, broad));
		ALBEDO *= 1.0 - film * mix(0.05, 0.35, oxide);
		ROUGHNESS = mix(ROUGHNESS, 0.12 + oxide * 0.20, film * 0.75);
		// Water is a dielectric film over the substrate; this is a single-lobe approximation.
		METALLIC *= 1.0 - film * 0.18;
	}
	// Apparent raised oxide and paint edges. No geometric displacement.
	float h = (paint * 0.18 + oxide * (0.35 + grain * 0.65 + finish * (pit_field - 0.5) * 0.75 - pits * 0.42)
		- scratch * (bare + paint) * 0.23 + brush * bare * 0.14) * clamp(relief,0.0,0.006) * detail;
	h *= (1.0 - smoothstep(0.018,0.065,fp)) * (1.0 - wet * 0.38);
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
