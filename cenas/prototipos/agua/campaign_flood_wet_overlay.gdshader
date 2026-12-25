shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled;
uniform sampler2D state_field : filter_linear, repeat_disable;
uniform vec2 field_origin;
uniform vec2 field_extent;
uniform sampler2D exposure_field : filter_nearest, repeat_disable;
uniform bool natural_weather=false;
uniform bool soil_enabled=false;
uniform sampler2D soil_field : filter_linear, repeat_disable;
varying vec2 field_uv;
varying float up_facing;
void vertex() {
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	field_uv = (world.xz - field_origin) / field_extent;
	up_facing = normalize(MODEL_NORMAL_MATRIX * NORMAL).y;
	VERTEX += NORMAL * 0.001;
}
void fragment() {
	if (up_facing < 0.5 || any(lessThan(field_uv, vec2(0.0))) || any(greaterThan(field_uv, vec2(1.0)))) { discard; }
	vec4 state = texture(state_field, field_uv);
	float wet = state.g * (1.0 - smoothstep(0.25, 0.75, state.a));
	if (wet < 0.015) { discard; }
	ALBEDO = vec3(0.035, 0.029, 0.021);
	// Visual fade only: the hydraulic boundary remains closed and conservative.
	vec2 margin = min(field_uv, vec2(1.0)-field_uv)*field_extent;
	float edge = smoothstep(0.0,2.0,min(margin.x,margin.y));
	// Pavement darkens more than soil under rain; the actual water film carries specular.
	float pavement=texture(exposure_field,field_uv).g;
	float darkening=natural_weather?mix(0.30,0.42,pavement):0.30;
	float saturation=soil_enabled?texture(soil_field,field_uv).r*(1.0-pavement):0.0;
	float mud=smoothstep(0.25,0.9,saturation);
	ALBEDO=mix(ALBEDO,vec3(0.075,0.043,0.025),mud);
	ALPHA=max(darkening*wet,0.52*mud)*edge;
}
