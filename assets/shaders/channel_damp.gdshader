shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, shadows_disabled, fog_disabled;

uniform float water_y;
uniform float rise : hint_range(0.01, 0.30) = 0.16;
varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Moisture wicks unevenly above the surface. Keep the original concrete visible.
	float s = world_pos.x + world_pos.z;
	float uneven = 0.021*sin(s*4.1) + 0.012*sin(s*13.7) + 0.006*sin(s*39.0);
	float height = world_pos.y - water_y;
	float damp = 1.0 - smoothstep(0.025, max(0.035, rise + uneven), height);
	float soaked = 1.0 - smoothstep(0.008, 0.06 + uneven*0.5, height);
	if (damp <= 0.0 && soaked <= 0.0) {
		discard;
	}
	// Fade the upper fringe in broad patches, keeping the saturated base intact.
	float drying = 0.45 + 0.28*sin(s*1.37) + 0.17*sin(s*3.23 + 1.2);
	damp *= 1.0 - drying*(1.0 - damp);
	ALBEDO = vec3(1.0) - damp*vec3(0.46, 0.39, 0.33) - soaked*vec3(0.25, 0.24, 0.22);
}
