shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D color_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 albedo_tint : source_color = vec4(1.0);
uniform float metres_per_tile = 1.0;
uniform float normal_strength = 0.5;
uniform float macro_strength = 0.16;
uniform float fine_contrast = 1.0;
// Patch size in source texture repeats. Smaller patches break long stamp runs.
uniform float patch_tiles : hint_range(0.75, 4.0, 0.05) = 1.65;
// Optional wet-surface response; zero preserves the dry material exactly.
group_uniforms Wetness;
uniform float wetness : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float wet_darkening : hint_range(0.0, 0.7, 0.01) = 0.38;
uniform float wet_patch_scale : hint_range(0.1, 2.0, 0.05) = 0.45;
uniform float wet_roughness : hint_range(0.08, 0.5, 0.01) = 0.19;
// 0 = sealed surface, 1 = highly absorbent soil. Controls film onset.
uniform float wet_porosity : hint_range(0.0, 1.0, 0.01) = 0.4;
uniform float wet_film_strength : hint_range(0.0, 1.0, 0.01) = 0.85;
group_uniforms Ageing;
// Optional surface weathering, independent of the weather system.
uniform float ageing : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float grime_strength : hint_range(0.0, 1.0, 0.01) = 0.65;
uniform vec4 grime_tint : source_color = vec4(0.66, 0.59, 0.48, 1.0);
uniform float crack_strength : hint_range(0.0, 1.0, 0.01) = 0.6;
uniform float crack_scale : hint_range(0.3, 3.0, 0.05) = 1.1;
uniform float crack_relief : hint_range(0.0, 0.025, 0.001) = 0.008;
uniform float crack_branches : hint_range(0.0, 1.0, 0.01) = 0.55;
uniform int crack_pattern : hint_enum("Asphalt fatigue", "Concrete fractures") = 0;
uniform float crack_spalling : hint_range(0.0, 1.0, 0.01) = 0.45;
group_uniforms Deposits;
// Independent artistic controls. Damp history is not instantaneous rainfall.
uniform float dust_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float moss_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float mineral_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float damp_history : hint_range(0.0, 1.0, 0.01) = 0.65;
uniform vec4 dust_color : source_color = vec4(0.49, 0.43, 0.34, 1.0);
uniform vec4 moss_color : source_color = vec4(0.25, 0.32, 0.13, 1.0);
uniform vec4 mineral_color : source_color = vec4(0.73, 0.72, 0.66, 1.0);
// 0 = sheltered, 1 = exposed; neutral midpoint retains the previous exposure.
uniform float deposit_exposure : hint_range(0.0, 1.0, 0.01) = 0.5;
uniform float deposit_detail : hint_range(0.0, 1.0, 0.01) = 0.8;
uniform float deposit_relief : hint_range(0.0, 0.008, 0.0005) = 0.0025;
group_uniforms;
varying vec3 world_at;

float value_noise(vec2 at) {
	vec2 cell = floor(at);
	vec2 local = fract(at);
	local = local * local * (3.0 - 2.0 * local);
	vec4 seeds = vec4(dot(cell, vec2(127.1, 311.7)), dot(cell + vec2(1, 0), vec2(127.1, 311.7)), dot(cell + vec2(0, 1), vec2(127.1, 311.7)), dot(cell + vec2(1), vec2(127.1, 311.7)));
	vec4 values = fract(sin(seeds) * 43758.5453);
	return mix(mix(values.x, values.y, local.x), mix(values.z, values.w, local.x), local.y);
}

vec2 offset_for(vec2 cell) {
	return fract(sin(vec2(dot(cell, vec2(127.1, 311.7)), dot(cell, vec2(269.5, 183.3)))) * 43758.5453) * 17.0;
}

// Calculate one sampling layout per fragment, shared by all PBR channels.
// The discontinuous hash offsets must NEVER enter the mip/anisotropic gradients.
vec4 irregular_sample(sampler2D map, vec2 dx, vec2 dy, vec2 weight, vec2 uv_a, vec2 uv_b, vec2 uv_c, vec2 uv_d) {
	vec4 a = textureGrad(map, uv_a, dx, dy);
	vec4 b = textureGrad(map, uv_b, dx, dy);
	vec4 c = textureGrad(map, uv_c, dx, dy);
	vec4 d = textureGrad(map, uv_d, dx, dy);
	return mix(mix(a, b, weight.x), mix(c, d, weight.x), weight.y);
}

// Fade procedural detail into its mean when a pixel covers a noise cell.
// This limits shimmering at a distant/oblique isometric camera angle.
float filtered_noise(vec2 at, float footprint) {
	// Fully filtered octaves contribute exactly their mean; skip their hashes.
	if (footprint >= 1.0) {
		return 0.5;
	}
	return mix(value_noise(at), 0.5, smoothstep(0.35, 1.0, footprint));
}

// Approximate cell boundaries using the two nearest jittered sites. The
// normalized distance is locally a bisector distance, not a texture stamp.
float fracture_distance(vec2 p) {
	vec2 cell = floor(p);
	vec2 local = fract(p);
	float first = 100.0;
	float second = 100.0;
	vec2 a = vec2(0.0);
	vec2 b = vec2(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 offset = vec2(float(x), float(y));
			vec2 site = offset + mix(vec2(0.22), vec2(0.78), offset_for(cell + offset) / 17.0);
			vec2 delta = site - local;
			float d = dot(delta, delta);
			if (d < first) {
				second = first;
				b = a;
				first = d;
				a = delta;
			} else if (d < second) {
				second = d;
				b = delta;
			}
		}
	}
	return max(second - first, 0.0) / max(2.0 * length(b - a), 0.001);
}

float segment_distance(vec2 p, vec2 a, vec2 b) {
	vec2 ab = b - a;
	float t = clamp(dot(p - a, ab) / max(dot(ab, ab), 0.000001), 0.0, 1.0);
	return length(p - a - ab * t);
}

// Sparse finite fracture paths: adjacent cells overlap, but do not force closed polygons.
float concrete_distance(vec2 p) {
	vec2 cell = floor(p);
	vec2 local = fract(p);
	float nearest = 10.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 o = vec2(float(x), float(y));
			vec2 seed = offset_for(cell + o + vec2(91.0, 37.0)) / 17.0;
			if (seed.x > 0.30) {
				vec2 mid = o + mix(vec2(0.25), vec2(0.75), seed);
				float angle = seed.y * 6.2831853;
				vec2 axis = vec2(cos(angle), sin(angle));
				vec2 across = vec2(-axis.y, axis.x);
				float span = mix(0.24, 0.68, seed.x);
				vec2 a = mid - axis * span;
				vec2 b = mid + across * (seed.x - 0.65) * 0.28;
				vec2 c = mid + axis * span + across * (seed.y - 0.5) * 0.28;
				nearest = min(nearest, min(segment_distance(local, a, b), segment_distance(local, b, c)));
			}
		}
	}
	return nearest;
}

void vertex() {
	world_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 at = world_at.xz;
	vec2 world_dx = dFdx(at);
	vec2 world_dy = dFdy(at);
	float tile = max(metres_per_tile, 0.001);
	vec2 uv = at / tile;
	vec2 dx = world_dx / tile;
	vec2 dy = world_dy / tile;
	vec2 grid = uv / max(patch_tiles, 0.75);
	vec2 cell = floor(grid);
	// Retain the original scan near patch centres; blend without hard seams.
	vec2 weight = smoothstep(vec2(0.12), vec2(0.88), fract(grid));
	// Reuse the exact same four hashed coordinates across the three PBR maps.
	vec2 uv_a = uv + offset_for(cell);
	vec2 uv_b = uv + offset_for(cell + vec2(1.0, 0.0));
	vec2 uv_c = uv + offset_for(cell + vec2(0.0, 1.0));
	vec2 uv_d = uv + offset_for(cell + vec2(1.0, 1.0));
	vec3 color = irregular_sample(color_map, dx, dy, weight, uv_a, uv_b, uv_c, uv_d).rgb;
	float footprint = max(length(world_dx), length(world_dy));
	float noise = filtered_noise(at * 0.22, footprint * 0.22) * 0.48
		+ filtered_noise(at * 0.65, footprint * 0.65) * 0.30
		+ filtered_noise(at * 2.8 + vec2(71.2), footprint * 2.8) * 0.17
		+ filtered_noise(at * 11.3, footprint * 11.3) * 0.05;
	float macro_amount = clamp(macro_strength, 0.0, 1.0);
	float macro = 1.0 - macro_amount + macro_amount * noise * 1.4;
	float luminance = dot(color, vec3(0.2126, 0.7152, 0.0722));
	float contrasted = max(0.008, 0.08 + (luminance - 0.08) * fine_contrast);
	color *= contrasted / max(luminance, 0.008);
	ALBEDO = color * albedo_tint.rgb * macro;
	// Albedo, normal and roughness keep identical patch coordinates and weights.
	NORMAL_MAP = irregular_sample(normal_map, dx, dy, weight, uv_a, uv_b, uv_c, uv_d).rgb;
	NORMAL_MAP_DEPTH = clamp(normal_strength, 0.0, 1.0);
	ROUGHNESS = clamp(irregular_sample(rough_map, dx, dy, weight, uv_a, uv_b, uv_c, uv_d).r, 0.65, 1.0);
	SPECULAR = 0.25;
	float age = clamp(ageing, 0.0, 1.0);
	float crack_retention = 0.0;
	if (age > 0.0) {
		// Broad stains with a broken edge, not repeating decals or uniform tint.
		float stain = filtered_noise(at * 0.31 + vec2(91.4, 13.7), footprint * 0.31) * 0.72
			+ filtered_noise(at * 2.4 + vec2(19.1, 52.3), footprint * 2.4) * 0.28;
		float grime = smoothstep(0.43, 0.77, stain) * age * clamp(grime_strength, 0.0, 1.0);
		ALBEDO *= mix(vec3(1.0), grime_tint.rgb, grime);
		ROUGHNESS = mix(ROUGHNESS, 0.98, grime * 0.7);
		// Exposed grains: use the existing PBR scan instead of inventing a new texture.
		float wear = smoothstep(0.57, 0.85, noise) * age * (1.0 - grime);
		ALBEDO *= 1.0 + wear * 0.12;
		if (crack_strength > 0.0) {
			float scale_c = clamp(crack_scale, 0.3, 3.0);
			vec2 p = at * scale_c;
			float fp = footprint * scale_c;
			float h = 0.0;
			// Fully faded fractures cannot affect color, roughness or retention.
			// Keep height derivatives outside this per-fragment branch.
			if (fp < 0.13) {
				vec2 warp = vec2(filtered_noise(p * 3.7 + vec2(11.2), fp * 3.7),
					filtered_noise(p * 3.7 + vec2(39.7), fp * 3.7));
				vec2 warped = p + (warp - 0.5) * 0.27;
				bool concrete = crack_pattern == 1;
				float edge = concrete ? concrete_distance(warped) : fracture_distance(warped * vec2(1.25, 0.83));
				float cluster = filtered_noise(p * 0.36 + vec2(83.1), fp * 0.36);
				float breaks = filtered_noise(p * 1.8 + vec2(46.2, 17.8), fp * 1.8);
				// Asphalt fatigue is localized into broken clusters, not an all-over mosaic.
				float gate = concrete ? smoothstep(0.28, 0.60, cluster) : smoothstep(0.42, 0.70, cluster) * smoothstep(0.30, 0.57, breaks);
				float chips = filtered_noise(p * 16.0 + vec2(27.0, 63.0), fp * 16.0);
				float width = mix(0.003, concrete ? 0.010 : 0.008, age) * mix(0.60, 1.55, chips);
				float aa = clamp(fp * 0.48, 0.001, 0.07);
				float core = 1.0 - smoothstep(max(width - aa, 0.0), width + aa, edge);
				float shoulder = 1.0 - smoothstep(width, width * 3.2 + aa, edge);
				// Short, thinner secondary fractures remain near the primary network.
				float secondary = abs(value_noise(warped * 2.4 + vec2(35.2, 8.1)) - 0.5);
				float branch = (1.0 - smoothstep(width * 0.22, width * 0.65 + aa, secondary))
					* (1.0 - smoothstep(0.02, 0.14, edge)) * clamp(crack_branches, 0.0, 1.0);
				float strength = gate * age * clamp(crack_strength, 0.0, 1.0);
				float visible = 1.0 - smoothstep(0.025, 0.13, fp);
				float crack = max(core, branch * 0.68) * strength * visible;
				float rim = max(shoulder - core, 0.0) * strength * visible * chips;
				float chip_field = filtered_noise(p * 31.0 + vec2(9.0, 57.0), fp * 31.0);
				float spall = shoulder * smoothstep(0.57, 0.82, chip_field) * strength * visible
					* clamp(crack_spalling, 0.0, 1.0) * (concrete ? 1.0 : 0.55);
				ALBEDO *= 1.0 - crack * 0.66 + rim * 0.13 + spall * 0.20;
				ROUGHNESS = mix(ROUGHNESS, 0.96, clamp(crack + rim * 0.4 + spall, 0.0, 1.0));
				crack_retention = crack;
				// Perturb the geometric normal by the screen derivatives of a shallow
				// virtual depression. No displacement, collision or new texture reads.
				h = -clamp(crack_relief, 0.0, 0.025) * (shoulder * strength * visible + spall * 0.35);
			}
			vec3 dpdx = dFdx(VERTEX);
			vec3 dpdy = dFdy(VERTEX);
			vec3 n = normalize(NORMAL);
			vec3 r1 = cross(dpdy, n);
			vec3 r2 = cross(n, dpdx);
			float det = dot(dpdx, r1);
			float safe_det = (det < 0.0 ? -1.0 : 1.0) * max(abs(det), 0.00000001);
			vec3 grad = (r1 * dFdx(h) + r2 * dFdy(h)) / safe_det;
			grad /= max(1.0, length(grad) / 0.75);
			NORMAL = normalize(n - grad);
		}
	}
	// Deposits replace a fraction of the visible substrate, not its geometry.
	// Stable patches use broad exposure variation and filtered fine structure.
	float moss_cover = 0.0;
	float mineral_cover = 0.0;
	if (dust_amount > 0.0 || moss_amount > 0.0 || mineral_amount > 0.0) {
		float current_wet = clamp(wetness, 0.0, 1.0);
		float history = clamp(damp_history, 0.0, 1.0);
		float shelter = filtered_noise(at * 0.21 + vec2(124.7, 31.9), footprint * 0.21);
		float mottling = filtered_noise(at * 1.9 + vec2(67.1, 11.8), footprint * 1.9);
		float fine = filtered_noise(at * 18.0 + vec2(13.9, 94.3), footprint * 18.0);
		float deposition = shelter * 0.70 + mottling * 0.30;
		float detail = clamp(deposit_detail, 0.0, 1.0);
		float exposure = clamp(deposit_exposure, 0.0, 1.0);
		float grain = filtered_noise(at * 57.0 + vec2(24.8, 19.1), footprint * 57.0);
		float granularity = 1.0 - smoothstep(0.006, 0.022, footprint);
		float edge_noise = filtered_noise(at * 7.3 + vec2(38.2, 72.1), footprint * 7.3);
		float broken_deposition = deposition + (edge_noise - 0.5) * 0.19 * detail;
		float deposit_height = 0.0;
		if (dust_amount > 0.0) {
			float dust = clamp(dust_amount, 0.0, 1.0)
				* smoothstep(0.30, 0.72, broken_deposition)
				* mix(1.0, 0.28, current_wet) * mix(0.72, 1.0, ROUGHNESS);
			dust *= mix(1.28, 0.72, exposure);
			dust = clamp(dust, 0.0, 1.0);
			float powder = 1.0 + (grain - 0.5) * 0.42 * detail * granularity;
			ALBEDO = mix(ALBEDO, dust_color.rgb * mix(0.74, 1.12, fine) * powder, dust * 0.66);
			ROUGHNESS = mix(ROUGHNESS, 0.96, dust);
			NORMAL_MAP_DEPTH *= mix(1.0, 0.62, dust);
			deposit_height += dust * (grain - 0.5) * 0.16;
		}
		if (mineral_amount > 0.0) {
			// Efflorescence is most visible after drying, not under a wet film.
			// A narrow band around simulated damp zones is a visual proxy only.
			float band = 1.0 - smoothstep(0.035, 0.15, abs(deposition - 0.57));
			// Replace continuous rings with interrupted, powdery mineral crusts.
			float crust = smoothstep(0.30, 0.74, broken_deposition)
				* smoothstep(0.36, 0.74, mottling * 0.6 + edge_noise * 0.4);
			float salt_mask = mix(band * smoothstep(0.36, 0.70, mottling), crust, detail);
			mineral_cover = clamp(mineral_amount, 0.0, 1.0) * history
				* max(salt_mask, crack_retention * 0.7)
				* mix(1.0, 0.15, current_wet) * mix(1.16, 0.84, exposure);
			mineral_cover = clamp(mineral_cover, 0.0, 1.0);
			float crystals = 1.0 + (grain - 0.5) * 0.48 * detail * granularity;
			ALBEDO = mix(ALBEDO, mineral_color.rgb * mix(0.75, 1.1, fine) * crystals, mineral_cover * 0.72);
			ROUGHNESS = mix(ROUGHNESS, 0.98, mineral_cover);
			deposit_height += mineral_cover * (0.3 + grain * 0.7) * 0.45;
		}
		if (moss_amount > 0.0) {
			// Colonization follows long-term dampness, not a single rain shower.
			float colonization = smoothstep(0.48, 0.78, broken_deposition + crack_retention * 0.13);
			float tuft = smoothstep(0.22, 0.76, fine * 0.55 + grain * 0.45);
			moss_cover = clamp(moss_amount, 0.0, 1.0) * history * colonization
				* mix(1.36, 0.64, exposure) * mix(1.0, mix(0.55, 1.15, tuft), detail * granularity);
			moss_cover = clamp(moss_cover, 0.0, 1.0);
			vec3 tuft_color = moss_color.rgb * mix(0.55, 1.27, fine)
				* (1.0 + (grain - 0.5) * 0.6 * detail * granularity);
			ALBEDO = mix(ALBEDO, tuft_color, moss_cover * 0.90);
			ROUGHNESS = mix(ROUGHNESS, 0.97, moss_cover);
			NORMAL_MAP_DEPTH *= mix(1.0, 0.55, moss_cover);
			deposit_height += moss_cover * (0.15 + tuft * 0.85);
		}
		// Virtual micro-height uses screen derivatives in the uniform deposit branch.
		// Fade unresolved detail, leave the existing scan and crack normal intact.
		if (deposit_relief > 0.0 && detail > 0.0) {
			float h_deposit = deposit_height * clamp(deposit_relief, 0.0, 0.008) * detail * granularity;
			vec3 dx_p = dFdx(VERTEX);
			vec3 dy_p = dFdy(VERTEX);
			vec3 n_deposit = normalize(NORMAL);
			vec3 a_deposit = cross(dy_p, n_deposit);
			vec3 b_deposit = cross(n_deposit, dx_p);
			float det_deposit = dot(dx_p, a_deposit);
			float safe_deposit = (det_deposit < 0.0 ? -1.0 : 1.0) * max(abs(det_deposit), 0.00000001);
			vec3 slope = (a_deposit * dFdx(h_deposit) + b_deposit * dFdy(h_deposit)) / safe_deposit;
			slope /= max(1.0, length(slope) / 0.45);
			NORMAL = normalize(n_deposit - slope);
		}
	}
	// Apply moisture after weathering so the film responds to the aged substrate.
	if (wetness > 0.0) {
		// Stable world-space retention: broad drainage variation plus smaller patches.
		// No artificial water depth or geometric puddles; those belong to hydrology.
		float scale = max(wet_patch_scale, 0.1);
		float retention = filtered_noise(at * scale + vec2(23.7, 81.2), footprint * scale) * 0.72
			+ filtered_noise(at * scale * 3.1 + vec2(6.2, 43.5), footprint * scale * 3.1) * 0.28;
		float moisture = clamp(wetness, 0.0, 1.0);
		// Film forms in retentive areas first and spreads as moisture increases.
		float porosity = clamp(wet_porosity, 0.0, 1.0);
		// Rough scan regions retain a little more moisture than smooth regions.
		float dry_roughness = ROUGHNESS;
		retention = mix(retention, dry_roughness, 0.15);
		retention = mix(retention, 1.0, crack_retention * 0.55);
		float onset = mix(0.02, 0.38, porosity);
		float film = smoothstep(onset, onset + 0.38, moisture - (1.0 - retention) * 0.38);
		film *= clamp(wet_film_strength, 0.0, 1.0) * mix(1.0, 0.48, porosity);
		film *= 1.0 - moss_cover * 0.65;
		float soaked = moisture * mix(0.68, 1.0, retention);
		// A porous substrate darkens more, but holds a less continuous glossy film.
		ALBEDO *= 1.0 - clamp(wet_darkening, 0.0, 0.7) * soaked * mix(0.68, 1.0, porosity);
		// Retain a portion of scanned microstructure even at full saturation.
		float film_roughness = clamp(wet_roughness + (dry_roughness - 0.65) * 0.18 + porosity * 0.12, 0.08, 0.65);
		ROUGHNESS = mix(dry_roughness, film_roughness, film);
		NORMAL_MAP_DEPTH *= mix(1.0, 0.32, film);
		// Water/air F0 is about 0.02; Godot dielectric specular uses 0.16*s*s.
		// Use the native dielectric lobe, not metallic or emissive fake reflections.
		SPECULAR = mix(SPECULAR, 0.35, film);
	}
}
