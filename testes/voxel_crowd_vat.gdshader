shader_type spatial;
uniform sampler2D poses : filter_nearest, repeat_disable;
void vertex() {
	int frame = clamp(int(round(INSTANCE_CUSTOM.x * 8.0)), 0, 8);
	VERTEX = texelFetch(poses, ivec2(VERTEX_ID, frame * 2), 0).xyz;
	NORMAL = normalize(texelFetch(poses, ivec2(VERTEX_ID, frame * 2 + 1), 0).xyz);
}
void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.94;
}
