shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(0.19, 0.34, 0.36, 1.0);
uniform vec4 shallow_color : source_color = vec4(0.35, 0.45, 0.37, 1.0);
uniform vec4 ripple_color : source_color = vec4(0.46, 0.64, 0.62, 1.0);
uniform float flow_speed : hint_range(0.0, 2.0) = 0.42;
uniform float ripple_strength : hint_range(0.0, 1.0) = 0.65;
uniform float bank_width : hint_range(0.1, 2.0) = 0.85;
// Full water rectangle in world XZ (min_x, min_z, max_x, max_z).
// Supply the same bounds on all meshes of a water body, not each clipped chunk.
// Zero/invalid bounds disable the shore treatment for unconfigured water bodies.
instance uniform vec4 bank_bounds = vec4(0.0);
varying vec3 world_position;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_position.xz;
	float t = TIME * flow_speed;
	float footprint = max(length(dFdx(p)), length(dFdy(p)));
	float detail = 1.0 - smoothstep(0.10, 0.38, footprint);

	// Several scales of moving water, with broken rather than repeating ribbons.
	float drift = sin(p.x * 0.83 + p.y * 0.53 - t * 0.8);
	float eddy = sin(p.x * 1.53 - p.y * 0.76 + t * 0.63);
	float phase = p.y * 4.5 + p.x * 0.64 + drift * 1.10 + eddy * 0.55 - t * 2.7;
	float wave = sin(phase);
	float cross_phase = p.y * 6.3 - p.x * 2.1 - t * 1.75;
	float cross_wave = sin(cross_phase);
	float broad = 0.5 + 0.5 * sin(p.x * 0.54 + p.y * 0.69 + eddy * 0.5 - t * 0.72);
	float broken = smoothstep(-0.25, 0.75, sin(p.x * 1.4 + p.y * 1.1 + drift - t * 0.6));
	float crest = smoothstep(0.79, 0.98, wave) * broken * detail;
	float fleck = smoothstep(0.90, 1.0, cross_wave) * smoothstep(0.2, 0.9, eddy) * detail;

	float shore = 0.0;
	float contact = 0.0;
	float edge_trace = 0.0;
	if (bank_bounds.z > bank_bounds.x && bank_bounds.w > bank_bounds.y) {
		vec2 inside = min(p - bank_bounds.xy, bank_bounds.zw - p);
		float edge = max(0.0, min(inside.x, inside.y) - 0.24);
		shore = 1.0 - smoothstep(0.06, bank_width, edge);
		contact = 1.0 - smoothstep(0.02, 0.19, edge);
		float trace_distance = abs(edge - (0.12 + 0.035 * drift));
		edge_trace = (1.0 - smoothstep(0.025, 0.09 + footprint * 0.3, trace_distance))
			* smoothstep(0.16, 0.78, eddy) * detail;
	}

	vec3 water = base_color.rgb * (0.84 + 0.24 * broad);
	water = mix(water, shallow_color.rgb, shore * 0.77);
	water *= 1.0 - contact * 0.30;
	float shimmer = (crest * 0.56 + fleck * 0.14 + edge_trace * 0.35) * ripple_strength;
	ALBEDO = mix(water, ripple_color.rgb, clamp(shimmer, 0.0, 1.0));

	// Small surface slopes produce real specular response to scene lighting.
	// Keep vertical box faces intact and fade normal detail with pixel footprint.
	vec3 up_view = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	if (dot(NORMAL, up_view) > 0.8) {
		vec3 slope = normalize(vec3(
			(cos(phase) * 0.055 - cos(cross_phase) * 0.035) * detail,
			1.0,
			(cos(phase) * 0.10 + cos(cross_phase) * 0.045) * detail));
		NORMAL = normalize((VIEW_MATRIX * vec4(slope, 0.0)).xyz);
	}
	ROUGHNESS = mix(0.38, 0.24, crest * ripple_strength);
	ROUGHNESS = mix(ROUGHNESS, 0.55, contact);
	SPECULAR = 0.42;
}
