shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D cloud_density : repeat_enable, filter_linear_mipmap;
uniform vec2 cloud_offset = vec2(0.0);
uniform float cloud_scale = 0.032;
uniform float cloud_threshold = 0.60;
varying vec2 world_xz;
void vertex() {
	world_xz = (MODEL_MATRIX * vec4(VERTEX,1.0)).xz;
}
void fragment() {
	ALPHA = texture(cloud_density, (world_xz + cloud_offset) * (cloud_scale / 16.0)).r;
	ALPHA_SCISSOR_THRESHOLD = cloud_threshold;
	ALBEDO = vec3(1.0);
}
