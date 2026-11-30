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

vec4 irregular_sample(sampler2D map, vec2 uv) {
	// Four independently shifted scans blend continuously over three-metre cells.
	// World scale, source detail and map alignment remain shared across channels.
	vec2 grid = uv / 3.7;
	vec2 cell = floor(grid);
	vec2 weight = smoothstep(vec2(0.0), vec2(1.0), fract(grid));
	vec4 a = texture(map, uv + offset_for(cell));
	vec4 b = texture(map, uv + offset_for(cell + vec2(1.0, 0.0)));
	vec4 c = texture(map, uv + offset_for(cell + vec2(0.0, 1.0)));
	vec4 d = texture(map, uv + offset_for(cell + vec2(1.0, 1.0)));
	return mix(mix(a, b, weight.x), mix(c, d, weight.x), weight.y);
}

void vertex() {
	world_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = world_at.xz / metres_per_tile;
	vec3 color = irregular_sample(color_map, uv).rgb;
	float noise = value_noise(world_at.xz * 0.65) * 0.58 + value_noise(world_at.xz * 2.8 + vec2(71.2)) * 0.29 + value_noise(world_at.xz * 11.3) * 0.13;
	float macro = 1.0 - macro_strength + macro_strength * noise * 1.4;
	float luminance = dot(color, vec3(0.2126, 0.7152, 0.0722));
	float contrasted = max(0.008, 0.08 + (luminance - 0.08) * fine_contrast);
	color *= contrasted / max(luminance, 0.008);
	ALBEDO = color * albedo_tint.rgb * macro;
	NORMAL_MAP = irregular_sample(normal_map, uv).rgb;
	NORMAL_MAP_DEPTH = normal_strength;
	ROUGHNESS = clamp(irregular_sample(rough_map, uv).r, 0.65, 1.0);
	SPECULAR = 0.25;
}
