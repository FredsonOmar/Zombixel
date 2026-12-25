shader_type spatial;
render_mode cull_back, depth_draw_never;
uniform vec3 glass_tint : source_color = vec3(0.64,0.81,0.84);
uniform float roughness_value : hint_range(0.04,0.8) = 0.14;
uniform float absorption : hint_range(0.0,0.5) = 0.045;
void fragment() {
	float cosine = clamp(abs(dot(normalize(NORMAL),normalize(VIEW))),0.0,1.0);
	// Schlick reflectance for air/glass, IOR approximately 1.5.
	float fresnel = 0.04 + 0.96 * pow(1.0-cosine,5.0);
	float transmitted = (1.0-fresnel)*exp(-absorption/max(cosine,0.10));
	ALBEDO = glass_tint;
	ROUGHNESS = roughness_value;
	METALLIC = 0.0;
	SPECULAR = 0.5;
	ALPHA = clamp(1.0-transmitted,0.06,0.98);
}
