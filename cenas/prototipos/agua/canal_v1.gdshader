shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(0.243, 0.412, 0.443, 1.0);
uniform vec4 ripple_color : source_color = vec4(0.38, 0.55, 0.54, 1.0);
uniform float flow_speed : hint_range(0.0, 2.0) = 0.42;
uniform float ripple_strength : hint_range(0.0, 1.0) = 0.48;
varying vec3 world_position;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// World coordinates keep the pattern continuous across streamed chunk meshes.
	vec2 p = world_position.xz;
	float t = TIME * flow_speed;
	float bend = sin(p.x * 1.65 + p.y * 0.42 - t * 0.67);
	float wave = sin(p.y * 4.0 + p.x * 0.48 + bend * 0.92 - t * 2.6);
	float cross_wave = sin(p.y * 2.25 - p.x * 1.15 + t * 1.35);
	float broad = 0.5 + 0.5 * sin(p.x * 0.68 + p.y * 0.85 - t * 0.64);
	float crest = smoothstep(0.68, 0.97, wave) * smoothstep(-0.55, 0.75, cross_wave);
	// Suppress subpixel details at long distances rather than shimmering.
	float footprint = max(length(dFdx(p)), length(dFdy(p)));
	crest *= 1.0 - smoothstep(0.13, 0.45, footprint);
	float surface = clamp((0.16 + 0.40 * broad + 0.44 * crest) * ripple_strength, 0.0, 1.0);
	ALBEDO = mix(base_color.rgb * (0.89 + 0.12 * broad), ripple_color.rgb, surface);
	ROUGHNESS = mix(0.52, 0.30, crest * ripple_strength);
	SPECULAR = 0.32;
}
